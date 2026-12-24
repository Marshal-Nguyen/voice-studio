import ast
import errno
import gzip
import http.server
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import urllib.error
import zipfile
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import ClassVar
from urllib.parse import urlparse
from urllib.request import url2pathname

import pytest
from factories import disk_fills

TOOLS = Path(__file__).resolve().parents[2] / "tools" / "setup"
TORCH_CPU = json.dumps(
    {"torch": "2.11.0+cpu", "cuda": False, "xpu": False, "mps": False, "name": "", "memory_gb": 0.0, "hip": False}
)


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, TOOLS / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # setup.run_move imports move_runtime by this name
    spec.loader.exec_module(module)
    return module


setup = _load("mimvox_setup", "setup.py")
move_runtime = _load("move_runtime", "move_runtime.py")


@pytest.fixture(autouse=True)
def no_sizes_from_the_internet(monkeypatch):
    monkeypatch.setattr(setup.Setup, "step_bytes", lambda *_: 0)
    monkeypatch.setattr(setup.StepMeter, "current", None)


@pytest.fixture(autouse=True)
def own_user_folders(tmp_path, monkeypatch):
    """No test reads or writes the real location.toml or data folder."""
    for name in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "LOCALAPPDATA"):
        monkeypatch.setenv(name, str(tmp_path / "user" / name))
    monkeypatch.delenv(setup.DATA_ENV, raising=False)


def make(data_dir, plat="linux", **kw):
    return setup.Setup(root=data_dir.parent / "repo", plat=plat, arch="x86_64", data_dir=data_dir, uv_path="uv", **kw)


def write_runtime(s, backend="cpu", components=("speech",)):
    s.data_dir.mkdir(parents=True, exist_ok=True)
    listed = ", ".join(f'"{c}"' for c in components)
    s.runtime_toml.write_text(
        f"[python]\nengine = {setup.toml_str(s.engine_python())}\n\n[device]\n"
        f'backend = "{backend}"\n\n[setup]\ncomponents = [{listed}]\n',
        encoding="utf-8",
    )


def fake_runtime(s, components=("speech",)):
    """The files a speech-only quick check looks at; the interpreters answer through a stubbed ``Setup.read``."""
    py = s.engine_python()
    if not py.exists():
        py.parent.mkdir(parents=True, exist_ok=True)
        py.write_bytes(b"")
    for name in setup.OMNIVOICE_REQUIRED:
        (s.omnivoice_model / name).parent.mkdir(parents=True, exist_ok=True)
        (s.omnivoice_model / name).write_bytes(b"x")
    s.ffmpeg_dir().mkdir(parents=True, exist_ok=True)
    for name in ("ffmpeg", "ffprobe"):
        (s.ffmpeg_dir() / (name + (".exe" if s.plat == "windows" else ""))).write_bytes(b"x")
    write_runtime(s, components=components)


@pytest.fixture
def nvidia(monkeypatch):
    monkeypatch.setattr(setup.Setup, "_detect_gpu", lambda self: setup.Gpu("cuda", "GeForce GTX 1650", 4.0, "nvidia"))


@pytest.fixture
def interpreters(monkeypatch):
    def read(self, command, cwd=None):
        return TORCH_CPU if "import json, torch" in str(command[-1]) else "1.0\n"

    monkeypatch.setattr(setup.Setup, "read", read)


def test_setup_run_by_hand_takes_the_uv_of_the_package(tmp_path, monkeypatch):
    package = tmp_path / "package"
    (package / "bin").mkdir(parents=True)
    monkeypatch.setattr(setup._pathcheck(), "program", lambda name: None)
    monkeypatch.setattr(setup, "__file__", str(package / "tools" / "setup" / "setup.py"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    with pytest.raises(setup.SetupError):
        setup.find_uv()
    (package / "bin" / "uv.gz").write_bytes(gzip.compress(b"the program"))
    found = Path(setup.find_uv())
    assert found.read_bytes() == b"the program" and found.is_relative_to(tmp_path / "cache")
    if os.name != "nt":
        assert os.access(found, os.X_OK)
    assert setup.find_uv() == str(found)
    plain = package / "bin" / ("uv.exe" if os.name == "nt" else "uv")
    plain.write_bytes(b"")
    assert setup.find_uv() == str(plain)


def test_a_cpu_runtime_stays_on_the_cpu(tmp_path, nvidia, capsys):
    s = make(tmp_path / "data")
    write_runtime(s, "cpu")
    s.detect()
    out = capsys.readouterr().out
    assert s.gpu.backend == "cpu"
    assert "--gpu switches" in out
    assert "No supported GPU" not in out


def test_gpu_flag_leaves_the_cpu(tmp_path, nvidia):
    s = make(tmp_path / "data", force_gpu=True)
    write_runtime(s, "cpu")
    s.detect()
    assert (s.gpu.backend, s.gpu.vendor) == ("cuda", "nvidia")


def test_cpu_flag_without_the_no_gpu_warning(tmp_path, nvidia, capsys):
    s = make(tmp_path / "data", force_cpu=True)
    s.detect()
    assert s.gpu.backend == "cpu"
    assert "No supported GPU" not in capsys.readouterr().out


def test_a_new_install_uses_the_gpu(tmp_path, nvidia):
    s = make(tmp_path / "data")
    s.detect()
    assert s.gpu.backend == "cuda"


@pytest.mark.parametrize(
    ("plat", "gpu"),
    [
        ("windows", setup.Gpu("rocm", "AMD Radeon RX 9060 XT", 16.0, "amd", "gfx1200")),
        ("linux", setup.Gpu("xpu", "Intel Arc A770", 0.0, "intel")),
    ],
)
def test_a_cpu_runtime_from_before_amd_on_windows_and_intel_moves_to_that_gpu(tmp_path, monkeypatch, capsys, plat, gpu):
    monkeypatch.setattr(setup.Setup, "_detect_gpu", lambda self: gpu)
    s = make(tmp_path / "data", plat=plat)
    write_runtime(s, "cpu")
    s.detect()
    assert s.gpu == gpu
    assert "--cpu keeps the CPU" in capsys.readouterr().out

    later = make(tmp_path / "later", plat=plat)
    write_runtime(later, "cpu")
    with later.runtime_toml.open("a", encoding="utf-8") as f:
        f.write(f"runtime_version = {setup.NEW_GPUS_VERSION}\n")
    later.detect()
    assert later.gpu.backend == "cpu"


def test_cpu_and_gpu_flags_exclude_each_other():
    with pytest.raises(SystemExit):
        setup.parse_args(["--cpu", "--gpu"])


def test_an_amd_runtime_of_an_older_setup_is_read_as_rocm(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "runtime.toml").write_text(
        '[device]\nbackend = "cuda"\nvendor = "amd"\nname = "AMD Radeon RX 7900 XTX"\nvram_gb = 24.0\n', "utf-8"
    )
    assert setup.recorded_gpu(data) == setup.Gpu("rocm", "AMD Radeon RX 7900 XTX", 24.0, "amd")


@pytest.mark.parametrize(
    "gpu",
    [
        setup.Gpu("cuda", "GeForce RTX 4070", 12.0, "nvidia"),
        setup.Gpu("rocm", "AMD Radeon RX 7900 XTX", 24.0, "amd"),
        setup.Gpu("rocm", "AMD Radeon RX 9060 XT", 16.0, "amd", "gfx1200"),
        setup.Gpu("xpu", "Intel(R) Arc(TM) B580 Graphics", 12.0, "intel"),
        setup.Gpu("mps", vendor="apple"),
        setup.Gpu("cpu"),
    ],
)
def test_runtime_toml_records_the_backend_and_reads_it_back(tmp_path, gpu):
    s = make(tmp_path / "data", gpu=gpu)
    s.engine_python().parent.mkdir(parents=True)
    s.engine_python().write_bytes(b"")
    s.write_runtime_toml()
    device = s.runtime_toml.read_text(encoding="utf-8").split("[device]")[1].split("[setup]")[0]
    assert f'backend = "{gpu.backend}"' in device
    assert ("vendor" in device) == (gpu.backend != "cpu")
    assert ("vram_gb" in device) == (gpu.backend in ("cuda", "rocm", "xpu"))
    assert ("arch" in device) == bool(gpu.arch)
    assert setup.recorded_gpu(s.data_dir) == gpu


@pytest.mark.parametrize(("gpu", "build"), [(setup.Gpu("cuda", vendor="nvidia"), "cuda"), (setup.Gpu("rocm"), "rocm")])
def test_nvidia_and_linux_amd_venvs_keep_their_stamps(tmp_path, monkeypatch, gpu, build):
    monkeypatch.setattr(setup, "lock_stamp", lambda env: "lock")
    s = make(tmp_path / "data", gpu=gpu)
    assert s._stamp_value("abc") == f"abc {build} linux"
    assert s._build_note().startswith(build.upper() if build == "cuda" else "ROCm")
    seen = []
    monkeypatch.setattr(s, "_venv_step", lambda label, venv, version, stamp, install, cwd: seen.append(stamp))
    monkeypatch.setattr(s, "nltk_data", lambda: None)
    s.engine_env()
    s.holos_env()
    s.clone_env("voxcpm")
    assert all(stamp.endswith(f" {build} linux lock") for stamp in seen)


@pytest.mark.parametrize(
    ("backend", "offered"), [("cuda", True), ("rocm", True), ("xpu", True), ("mps", False), ("cpu", False)]
)
def test_better_translation_comes_with_a_gpu(tmp_path, backend, offered):
    s = make(tmp_path / "data", gpu=setup.Gpu(backend))
    s.resolve_components(setup.parse_args([]))
    assert ("better_translation" in s.components) == offered


def test_quick_check_of_a_speech_only_runtime(tmp_path, interpreters):
    s = make(tmp_path / "data", components={"speech"})
    fake_runtime(s)
    assert s.quick_check() == []


def test_a_runtime_from_before_hy_mt3_passes_the_quick_check_and_is_told_to_update(tmp_path, interpreters, capsys):
    s = make(tmp_path / "data", components={"speech", "translation"})
    fake_runtime(s, ("speech", "translation"))
    assert s.quick_check() == []
    assert "Translation model: not downloaded yet" in capsys.readouterr().out


def test_the_llama_runtime_goes_with_the_last_part_that_uses_it(tmp_path):
    s = make(tmp_path / "data", components={"speech", "omnivoice", "translation", "cast"})
    fake_runtime(s, ("speech", "omnivoice", "translation", "cast"))
    model = s.translation_file("translation")
    for path in (model, s.llama_dir / "llama-server", s.models_dir / setup.CAST_DIR / setup.CAST_FILE):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")
    assert setup.remove_components(s, "cast") == 0
    assert s.llama_dir.is_dir() and model.is_file()
    assert setup.remove_components(s, "translation") == 0
    assert not s.llama_dir.exists() and not model.exists()


def converter_runtime(tmp_path, *components):
    s = make(tmp_path / "data", components={"speech", "omnivoice", *components})
    fake_runtime(s, ("speech", "omnivoice", *components))
    models = s.clone_models_dir("chatterbox")
    files = (setup.CONVERTER_FILE, setup.CONVERTER_STAMP, "ve.pt", setup.CLONE_STAMP)
    for path in (*(models / name for name in files), s.clone_python("chatterbox")):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")
    return s, models


def test_the_voice_converter_stays_when_chatterbox_is_removed(tmp_path):
    s, models = converter_runtime(tmp_path, "chatterbox", "native_accent")
    assert setup.remove_components(s, "chatterbox") == 0
    assert {path.name for path in models.iterdir()} == {setup.CONVERTER_FILE, setup.CONVERTER_STAMP}
    assert s.has_zero_shot_vc() and not s.clone_python("chatterbox").exists()
    assert setup.remove_components(s, "native_accent") == 0
    assert not models.exists()


def test_chatterbox_stays_when_the_native_accent_is_removed(tmp_path):
    s, models = converter_runtime(tmp_path, "chatterbox", "native_accent")
    assert setup.remove_components(s, "native_accent") == 0
    assert {path.name for path in models.iterdir()} == {setup.CONVERTER_FILE, "ve.pt", setup.CLONE_STAMP}
    assert not s.has_zero_shot_vc()
    assert setup.remove_components(s, "chatterbox") == 0
    assert not models.exists()


def test_the_file_of_the_voice_converter_counts_once(tmp_path, monkeypatch):
    s = make(tmp_path / "data", components={"speech", "chatterbox", "native_accent"})
    monkeypatch.setattr(setup.shutil, "disk_usage", lambda _path: SimpleNamespace(free=100 * 10**9))
    monkeypatch.setattr(
        setup.Setup, "missing_gb", lambda self, components: {"zero_shot_vc": 1.0, "chatterbox_models": 3.0}
    )
    s.announce()
    assert s.sizes == {"zero_shot_vc": 1.0, "chatterbox_models": 2.0}


def test_uv_pythons_go_into_the_runtime(tmp_path, monkeypatch):
    monkeypatch.delenv("UV_PYTHON_INSTALL_DIR", raising=False)
    s = make(tmp_path / "data")
    assert s.env()["UV_PYTHON_INSTALL_DIR"] == str(s.runtime / "python")


class FakeUv:
    """``uv venv`` makes a venv on a Python in <runtime>/python; ``fail`` makes the commands it matches fail."""

    def __init__(self, s):
        self.s, self.calls, self.fail = s, [], lambda argv: False
        self.freeze = {}
        self.python = True

    def run(self, command, cwd=None, extra_env=None):
        argv = [str(part) for part in command]
        self.calls.append(argv)
        if self.fail(argv):
            return 1
        if argv[1:3] == ["python", "find"]:
            return 0 if self.python else 2
        if argv[1:3] == ["python", "install"]:
            self.python = True
        if argv[1:2] == ["venv"]:
            if not self.python and "--offline" in argv:
                return 2  # "No interpreter found for Python 3.14 in managed installations"
            venv = Path(argv[-1])
            venv_python = setup.venv_python(venv, self.s.plat)
            venv_python.parent.mkdir(parents=True, exist_ok=True)
            venv_python.write_bytes(b"")
            version = argv[argv.index("--python") + 1]
            home = self.s.python_dir / f"cpython-{version}-linux-x86_64-gnu" / "bin"
            home.mkdir(parents=True, exist_ok=True)
            (venv / "pyvenv.cfg").write_text(f"home = {home}\nversion_info = {version}.0\n", encoding="utf-8")
        return 0

    def read(self, command, cwd=None):
        return self.freeze.get(Path(str(command[command.index("--python") + 1])).parents[1].name, "")

    def venv_calls(self):
        return [argv for argv in self.calls if argv[1:2] == ["venv"]]


@pytest.fixture
def fake_uv(tmp_path, monkeypatch):
    s = make(tmp_path / "data")
    uv = FakeUv(s)
    monkeypatch.setattr(setup.Setup, "run", lambda self, command, cwd=None, extra_env=None, retry="": uv.run(command))
    monkeypatch.setattr(setup.Setup, "quiet", lambda self, command, cwd=None: uv.run(command))
    monkeypatch.setattr(setup.Setup, "read", lambda self, command, cwd=None: uv.read(command))
    s.engine_env()
    uv.calls.clear()
    return s, uv


def old_python(s, tmp_path):
    r"""The engine venv as setup made it before <runtime>/python: from uv's default folder (%APPDATA%\\uv\\python)."""
    home = tmp_path / "Roaming" / "uv" / "python" / "cpython-3.11-windows-x86_64-none"
    (s.engine_venv / "pyvenv.cfg").write_text(f"home = {home}\nversion_info = 3.11\n", encoding="utf-8")
    (s.engine_venv / "old-file").write_bytes(b"")
    return home


def test_which_venvs_are_on_a_python_in_the_runtime(tmp_path, fake_uv):
    s, _uv = fake_uv
    assert s.on_runtime_python(s.engine_venv)
    old_python(s, tmp_path)
    assert not s.on_runtime_python(s.engine_venv)
    assert s.on_runtime_python(tmp_path / "no-venv")


def test_a_ready_venv_in_the_runtime_is_left_alone(fake_uv, capsys):
    s, uv = fake_uv
    s.engine_env()
    assert uv.venv_calls() == []
    assert "Engine environment: ready." in capsys.readouterr().out


def test_a_venv_from_outside_the_runtime_is_made_again_with_its_packages(tmp_path, fake_uv, capsys):
    s, uv = fake_uv
    old_python(s, tmp_path)
    uv.freeze[".venv"] = "torch==2.8.0+cpu\nomnivoice==0.2.1\nipa-uk @ https://example.com/a.zip\nold-thing==1.0\n"
    uv.freeze[".venv.new"] = "torch==2.8.0+cpu\nomnivoice==0.2.1\n"
    s.engine_env()
    (venv_call,) = uv.venv_calls()
    assert {"--offline", "--relocatable", "--managed-python"} <= set(venv_call)
    install = next(argv for argv in uv.calls if argv[1:3] == ["pip", "install"])
    assert "--offline" in install
    files = [Path(url2pathname(urlparse(install[i + 1]).path)) for i, a in enumerate(install) if a == "-c"]
    assert files[0] == setup.LOCKS / "engine.txt"
    assert files[1].read_text(encoding="utf-8").split() == ["old-thing==1.0"]
    assert s.on_runtime_python(s.engine_venv)
    assert not (s.engine_venv / "old-file").exists()
    assert (s.engine_venv / ".mimvox-setup-ok").is_file()
    assert sorted(p.name for p in s.engine_venv.parent.iterdir()) == [".venv"]
    assert "no longer installed: old-thing==1.0" in capsys.readouterr().out
    uv.calls.clear()
    s.engine_env()
    assert uv.venv_calls() == []


def on_older_python(s, version="3.11"):
    """The engine venv as an earlier version of setup made it: in <runtime>/python, on an older Python."""
    home = s.python_dir / f"cpython-{version}-linux-x86_64-gnu" / "bin"
    home.mkdir(parents=True, exist_ok=True)
    (s.engine_venv / "pyvenv.cfg").write_text(f"home = {home}\nversion_info = {version}.15\n", encoding="utf-8")
    (s.engine_venv / ".mimvox-setup-ok").write_text("torch==2.8.0 torchaudio==2.8.0 cpu linux", encoding="utf-8")
    (s.engine_venv / "old-file").write_bytes(b"")


def test_a_long_data_folder_is_refused_on_windows_without_long_paths(monkeypatch):
    long = Path("C:\\" + "x" * setup.LONG_DATA_DIR)
    monkeypatch.setattr(setup, "long_paths_enabled", lambda: False)
    with pytest.raises(setup.SetupError) as refused:
        setup.check_path_length(long, "windows")
    assert refused.value.kind == "path_long"
    assert setup.failure_kind(refused.value, float("inf")) == "path_long"
    setup.check_path_length(long, "linux")
    setup.check_path_length(Path("C:\\Mimvox"), "windows")
    monkeypatch.setattr(setup, "long_paths_enabled", lambda: True)
    setup.check_path_length(long, "windows")


def test_a_quoted_data_folder_is_taken_without_its_quotes(tmp_path, monkeypatch):
    monkeypatch.delenv("MIMVOX_DATA", raising=False)
    args = setup.parse_args(["--data-dir", f'"{tmp_path / "data"}"', "--yes"])
    assert setup.choose_data_dir(args, "linux") == (tmp_path / "data").resolve()


def test_a_data_folder_the_system_cannot_make_stops_setup(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("MIMVOX_DATA", raising=False)
    monkeypatch.setattr(setup, "location_file", lambda plat: tmp_path / "config" / "location.toml")
    (tmp_path / "file").write_bytes(b"")
    inside = str(tmp_path / "file" / "data")
    with pytest.raises(setup.SetupError) as stopped:
        setup.choose_data_dir(setup.parse_args(["--data-dir", inside, "--yes"]), "linux")
    assert stopped.value.kind == "path"
    assert setup.main(["--data-dir", inside, "--yes"]) == 1
    assert setup.main(["--data-dir", str(tmp_path / "old"), "--move-to", inside]) == 1
    out = capsys.readouterr().out
    assert "Failed: " in out
    assert "failed: " in out
    assert "Traceback" not in out
    assert sorted(p.name for p in tmp_path.iterdir()) == ["file"]


def test_a_location_file_that_names_no_folder_stops_setup(tmp_path, monkeypatch):
    monkeypatch.delenv("MIMVOX_DATA", raising=False)
    pointer = tmp_path / "location.toml"
    monkeypatch.setattr(setup, "location_file", lambda plat: pointer)
    monkeypatch.setattr(setup, "default_data_dir", lambda plat: tmp_path / "default")
    args = setup.parse_args(["--quick-check"])
    assert setup.choose_data_dir(args, "linux") == (tmp_path / "default").resolve()
    for text in ("data_dir = [", 'other = "x"', 'data_dir = ""'):
        pointer.write_text(text, encoding="utf-8")
        with pytest.raises(setup.SetupError):
            setup.choose_data_dir(args, "linux")
    pointer.write_text(f"data_dir = {setup.toml_str(tmp_path / 'chosen')}", encoding="utf-8")
    assert setup.choose_data_dir(args, "linux") == (tmp_path / "chosen").resolve()


def test_the_windows_verbatim_prefix_comes_off_every_form():
    assert setup.plain(Path("\\\\?\\D:\\Program Files\\Mimvox")) == "D:\\Program Files\\Mimvox"
    assert setup.plain(Path("\\\\?\\UNC\\srv\\share\\x")) == "\\\\srv\\share\\x"
    assert setup.plain(Path("/opt/mimvox")) == str(Path("/opt/mimvox"))


@pytest.mark.skipif(sys.platform != "win32", reason="Windows paths")
def test_a_constraint_file_in_a_verbatim_windows_folder_is_a_plain_file_uri(tmp_path):
    lock = tmp_path / "Program Files" / "chatterbox.txt"
    assert setup.constraint_args(Path("\\\\?\\" + str(lock))) == ["-c", lock.as_uri()]
    assert lock.as_uri().startswith("file:///")
    assert setup.file_uri(Path("\\\\?\\UNC\\srv\\share\\a b.txt")) == "file://srv/share/a%20b.txt"
    assert str(setup.real(Path("\\\\?\\" + str(lock)))) == str(lock)


def test_a_venv_on_an_older_python_is_made_again_on_the_new_one(fake_uv, capsys):
    s, uv = fake_uv
    on_older_python(s)
    s.engine_env()
    (venv_call,) = uv.venv_calls()
    assert venv_call[venv_call.index("--python") + 1] == setup.ENGINE_PYTHON
    install = next(argv for argv in uv.calls if argv[1:3] == ["pip", "install"])
    assert [install[i + 1] for i, a in enumerate(install) if a == "-c"] == [(setup.LOCKS / "engine.txt").as_uri()]
    assert setup.venv_version(s.engine_venv) == setup.ENGINE_PYTHON
    assert not (s.engine_venv / "old-file").exists()
    assert sorted(p.name for p in s.engine_venv.parent.iterdir()) == [".venv"]
    assert f"on Python 3.11, needs {setup.ENGINE_PYTHON}" in capsys.readouterr().out
    uv.calls.clear()
    s.engine_env()
    assert uv.venv_calls() == []


def test_a_failed_python_upgrade_keeps_the_old_venv(fake_uv):
    s, uv = fake_uv
    on_older_python(s)
    uv.fail = lambda argv: argv[1:3] == ["pip", "install"]
    with pytest.raises(setup.SetupError):
        s.engine_env()
    assert setup.venv_version(s.engine_venv) == "3.11"
    assert (s.engine_venv / "old-file").exists()
    assert sorted(p.name for p in s.engine_venv.parent.iterdir()) == [".venv"]


def test_runtime_toml_names_an_installed_clone_model(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "location_file", lambda plat: tmp_path / "location.toml")
    s = make(tmp_path / "data")
    s.components = {"speech", "voxcpm", "chatterbox"}
    for py in (s.engine_python(), s.clone_python("voxcpm")):
        py.parent.mkdir(parents=True, exist_ok=True)
        py.write_bytes(b"")
    s.write_runtime_toml()
    text = s.runtime_toml.read_text(encoding="utf-8")
    assert f"voxcpm = {setup.toml_str(s.clone_python('voxcpm'))}" in text
    assert f"voxcpm_model = {setup.toml_str(s.clone_models_dir('voxcpm'))}" in text
    assert "chatterbox" not in text.split("[setup]")[0]
    assert s.component_paths("voxcpm") == [s.runtime / "voxcpm", s.runtime / "models" / "voxcpm"]


def test_a_clone_model_an_older_setup_left_out_is_kept(tmp_path):
    s = make(tmp_path / "data")
    write_runtime(s, components=("speech", "ukrainian"))
    (s.clone_models_dir("chatterbox")).mkdir(parents=True)
    (s.clone_models_dir("chatterbox") / setup.CLONE_STAMP).write_text("x", encoding="utf-8")
    (s.clone_models_dir("voxcpm")).mkdir(parents=True)
    s.resolve_components(setup.parse_args([]))
    assert s.components == {"speech", "ukrainian", "chatterbox"}


def test_pythons_no_environment_uses_are_removed(fake_uv, capsys):
    s, _uv = fake_uv
    running = f"{sys.version_info.major}.{sys.version_info.minor}"
    names = [
        "cpython-3.11.15-linux-x86_64-gnu",
        "cpython-3.11-linux-x86_64-gnu",
        f"cpython-{running}.1-linux-x86_64-gnu",
        f"cpython-{setup.ENGINE_PYTHON}.7-linux-x86_64-gnu",
        ".lock",
    ]
    for name in names:
        if name != "cpython-3.11-linux-x86_64-gnu":
            (s.python_dir / name).mkdir(parents=True, exist_ok=True)
    minor = s.python_dir / "cpython-3.11-linux-x86_64-gnu"
    if os.name == "nt":
        minor.mkdir()
    else:
        minor.symlink_to(s.python_dir / "cpython-3.11.15-linux-x86_64-gnu")
    s.remove_unused_pythons()
    left = {p.name for p in s.python_dir.iterdir()}
    kept = {f"cpython-{running}.1-linux-x86_64-gnu", f"cpython-{setup.ENGINE_PYTHON}.7-linux-x86_64-gnu", ".lock"}
    assert left >= kept
    assert not left & {"cpython-3.11.15-linux-x86_64-gnu", "cpython-3.11-linux-x86_64-gnu"}
    assert "Removing Python 3.11" in capsys.readouterr().out


def test_a_python_a_venv_still_uses_is_kept(fake_uv):
    s, _uv = fake_uv
    on_older_python(s)
    (s.python_dir / "cpython-3.11.15-linux-x86_64-gnu").mkdir(parents=True)
    s.remove_unused_pythons()
    assert (s.python_dir / "cpython-3.11.15-linux-x86_64-gnu").is_dir()


def test_a_rebuild_downloads_what_the_cache_lacks(tmp_path, fake_uv, capsys):
    s, uv = fake_uv
    old_python(s, tmp_path)
    uv.fail = lambda argv: "--offline" in argv and argv[1:3] == ["pip", "install"]
    s.engine_env()
    assert all("--offline" in argv for argv in uv.venv_calls())
    offline = ["--offline" in argv for argv in uv.calls if argv[1:3] == ["pip", "install"]]
    assert offline[0] and not offline[-1]
    assert s.on_runtime_python(s.engine_venv)
    out = capsys.readouterr().out
    assert "not every package is in the cache" in out and "downloading the missing ones" in out
    assert "downloading Python" not in out


def test_a_rebuild_fetches_the_python_first_and_the_packages_from_the_cache(tmp_path, fake_uv, capsys):
    s, uv = fake_uv
    old_python(s, tmp_path)
    uv.python = False
    s.engine_env()
    python_install = [i for i, argv in enumerate(uv.calls) if argv[1:3] == ["python", "install"]]
    assert len(python_install) == 1
    install = uv.calls[python_install[0]]
    assert install[-1] == setup.ENGINE_PYTHON and {"--no-bin", "--no-registry"} <= set(install)
    later = uv.calls[python_install[0] + 1 :]
    assert all("--offline" in argv for argv in later if argv[1:2] == ["venv"] or argv[1:3] == ["pip", "install"])
    assert len(uv.venv_calls()) == 1
    assert s.on_runtime_python(s.engine_venv)
    out = capsys.readouterr().out
    assert f"Engine environment: downloading Python {setup.ENGINE_PYTHON} into {s.python_dir}..." in out
    assert "not every package is in the cache" not in out


def test_without_the_python_the_old_venv_is_kept(tmp_path, fake_uv, capsys):
    s, uv = fake_uv
    home = old_python(s, tmp_path)
    uv.python = False
    uv.fail = lambda argv: argv[1:3] == ["python", "install"]
    s.engine_env()
    assert uv.venv_calls() == [] and setup.venv_home(s.engine_venv) == home
    out = capsys.readouterr().out
    assert "could not be downloaded" in out and "the old environment is kept" in out


def test_a_failed_rebuild_keeps_the_old_venv(tmp_path, fake_uv, capsys):
    s, uv = fake_uv
    home = old_python(s, tmp_path)
    uv.fail = lambda argv: argv[1:3] == ["pip", "install"]
    s.engine_env()
    assert setup.venv_home(s.engine_venv) == home
    assert (s.engine_venv / "old-file").exists()
    assert (s.engine_venv / ".mimvox-setup-ok").is_file()
    assert sorted(p.name for p in s.engine_venv.parent.iterdir()) == [".venv"]
    assert "the old environment is kept" in capsys.readouterr().out


def test_an_interrupted_swap_puts_the_old_venv_back(tmp_path, fake_uv):
    s, _uv = fake_uv
    old_python(s, tmp_path)
    s.engine_venv.rename(s.engine_venv.with_name(".venv.old"))
    s.engine_venv.with_name(".venv.new").mkdir()
    setup.restore_swapped(s.engine_venv)
    assert (s.engine_venv / "old-file").exists()
    assert sorted(p.name for p in s.engine_venv.parent.iterdir()) == [".venv"]


def test_nltk_data_goes_into_the_engine_venv(fake_uv):
    s, uv = fake_uv
    target = s.engine_venv / "nltk_data"
    s.engine_env()
    (download,) = [argv for argv in uv.calls if "download_dir" in " ".join(argv)]
    assert download[download.index("-c") + 2] == str(target)
    assert download[download.index("-c") + 3 :] == [name for _kind, name in setup.NLTK_PACKAGES]
    for kind, name in setup.NLTK_PACKAGES:
        (target / kind).mkdir(parents=True, exist_ok=True)
        (target / kind / f"{name}.zip").write_bytes(b"")
    uv.calls.clear()
    s.engine_env()
    assert not [argv for argv in uv.calls if "download_dir" in " ".join(argv)]


def _link(target, link):
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


def test_move_of_a_speech_only_runtime_with_its_pythons(tmp_path, monkeypatch, interpreters):
    """Uv links a Python's minor version to its patch release with an absolute link, which a rename leaves dangling."""
    monkeypatch.setattr(setup, "location_file", lambda plat: tmp_path / "config" / "location.toml")
    monkeypatch.setattr(move_runtime, "running_processes", lambda old, windows: [])
    monkeypatch.setattr(setup.Setup, "refresh_venv_launchers", lambda self: [])
    old, new = (tmp_path / "old").resolve(), (tmp_path / "new").resolve()
    s = make(old, plat=setup.host_platform(), components={"speech"})
    pythons = s.runtime / "python"
    release = pythons / "cpython-3.11.15"
    (release / "bin").mkdir(parents=True)
    (release / "bin" / "python3.11").write_bytes(b"")
    _link(release, pythons / "cpython-3.11")
    if os.name != "nt":
        s.engine_python().parent.mkdir(parents=True)
        s.engine_python().symlink_to(pythons / "cpython-3.11" / "bin" / "python3.11")
    fake_runtime(s)
    assert setup.run_move(setup.parse_args(["--data-dir", str(old), "--move-to", str(new)])) == 0
    assert not old.exists()
    moved = make(new, plat=setup.host_platform())
    pythons = new / "runtime" / "python"
    assert (pythons / "cpython-3.11").resolve() == pythons / "cpython-3.11.15"
    assert moved.engine_python().resolve().is_relative_to(new)
    assert setup.toml_str(moved.engine_python()) in moved.runtime_toml.read_text(encoding="utf-8")


def test_refresh_venv_launchers_makes_each_venv_again_over_itself(tmp_path, monkeypatch):
    s = make(tmp_path / "data", plat="windows")
    plain, relocatable = s.runtime / "engine" / ".venv", s.runtime / "applio" / ".venv"
    for venv, cfg in ((plain, "version_info = 3.14.7\n"), (relocatable, "version_info = 3.12.9\nrelocatable = true\n")):
        venv.mkdir(parents=True)
        (venv / "pyvenv.cfg").write_text(cfg, encoding="utf-8")
    (s.runtime / "no-cfg" / ".venv").mkdir(parents=True)
    calls = []
    monkeypatch.setattr(
        s, "quiet", lambda argv, cwd=None: calls.append([str(a) for a in argv]) or (1 if "3.12" in argv else 0)
    )
    assert s.refresh_venv_launchers() == [relocatable]
    assert calls == [
        [
            "uv",
            "venv",
            "--python",
            "3.12",
            "--managed-python",
            "--allow-existing",
            "--relocatable",
            "--offline",
            str(relocatable),
        ],
        ["uv", "venv", "--python", "3.14", "--managed-python", "--allow-existing", "--offline", str(plain)],
    ]


def test_an_older_runtime_keeps_its_omnivoice(tmp_path):
    s = make(tmp_path / "data")
    fake_runtime(s, components=("speech", "training"))
    s.resolve_components(setup.parse_args([]))
    assert "omnivoice" in s.components


def test_better_noise_removal_is_installed_only_when_asked(tmp_path):
    s = make(tmp_path / "data", gpu=setup.Gpu("cuda"))
    s.resolve_components(setup.parse_args([]))
    assert "better_noise_removal" not in s.components
    s.resolve_components(setup.parse_args(["--add", "better_noise_removal"]))
    assert "better_noise_removal" in s.components
    write_runtime(s, components=("speech", "omnivoice", "better_noise_removal"))
    s.resolve_components(setup.parse_args([]))
    assert "better_noise_removal" in s.components


def test_better_noise_removal_needs_a_graphics_card(tmp_path):
    s = make(tmp_path / "data", gpu=setup.Gpu("cpu"))
    s.resolve_components(setup.parse_args(["--add", "better_noise_removal"]))
    assert "better_noise_removal" not in s.components
    write_runtime(s, components=("speech", "omnivoice", "better_noise_removal"))
    s.resolve_components(setup.parse_args([]))
    assert "better_noise_removal" not in s.components


def test_omnivoice_is_installed_when_no_voice_model_is_chosen(tmp_path):
    s = make(tmp_path / "data")
    s.resolve_components(setup.parse_args(["--components", "speech,training"]))
    assert {"speech", "omnivoice", "training"} <= s.components
    s.resolve_components(setup.parse_args(["--components", "speech,chatterbox"]))
    assert s.components == {"speech", "chatterbox"}


def test_the_last_voice_model_is_not_removed(tmp_path):
    s = make(tmp_path / "data")
    fake_runtime(s, components=("speech", "omnivoice"))
    s.components = {"speech", "omnivoice"}
    assert setup.remove_components(s, "omnivoice") == 1
    assert (s.omnivoice_model / "model.safetensors").is_file()


def test_a_step_reports_progress_from_what_it_writes(tmp_path, monkeypatch, capsys):
    used = [10 * 10**9]
    monkeypatch.setattr(setup, "GUI", True)
    monkeypatch.setattr(setup.shutil, "disk_usage", lambda _path: SimpleNamespace(used=used[0]))
    meter = setup.StepMeter(tmp_path, "omnivoice", 2.0)
    used[0] += 10**9
    time.sleep(1.3)
    used[0] += 5 * 10**9
    time.sleep(1.1)
    assert meter.stop() == pytest.approx(6.0)
    sent = [json.loads(line.removeprefix("@@mimvox ")) for line in capsys.readouterr().out.splitlines()]
    assert sent[0] == {"event": "progress", "id": "omnivoice", "done": 0.5, "gb": 1.0}
    assert sent[-1]["done"] == 0.97


def test_a_step_past_its_size_still_reports_what_it_writes(tmp_path, monkeypatch, capsys):
    used = [10 * 10**9]
    monkeypatch.setattr(setup, "GUI", True)
    monkeypatch.setattr(setup.shutil, "disk_usage", lambda _path: SimpleNamespace(used=used[0]))
    meter = setup.StepMeter(tmp_path, "zonos_env", 1.0)
    for _ in range(2):
        used[0] += 2 * 10**9
        time.sleep(1.2)
    meter.stop()
    sent = [json.loads(line.removeprefix("@@mimvox ")) for line in capsys.readouterr().out.splitlines()]
    assert [e["gb"] for e in sent] == [2.0, 4.0]


def test_a_model_download_is_counted_in_its_folder_not_by_what_else_fills_the_drive(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(setup, "GUI", True)
    monkeypatch.setattr(setup.shutil, "disk_usage", lambda _path: SimpleNamespace(used=10**12))
    models = tmp_path / "models"
    (models / "old").mkdir(parents=True)
    with (models / "old" / "a.bin").open("wb") as f:
        f.truncate(3 * 10**9)
    meter = setup.StepMeter(tmp_path, "qwen_models", 0.08, own=models)
    (models / "new" / ".cache").mkdir(parents=True)
    with (models / "new" / ".cache" / "b.incomplete").open("wb") as f:
        f.truncate(2 * 10**7)
    time.sleep(1.2)
    assert meter.stop() == pytest.approx(0.02)
    sent = [json.loads(line.removeprefix("@@mimvox ")) for line in capsys.readouterr().out.splitlines()]
    assert sent[-1]["done"] == 0.25
    assert {"omnivoice", "whisper", "dots_models"} <= setup.MODEL_STEPS
    assert not setup.MODEL_STEPS & {"engine_env", "dots_env", "llama", "applio_models", "zero_shot_vc"}


def a_wheel(**files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as wheel:
        for name, size in files.items():
            wheel.writestr(name.replace("_", "."), b"x" * size)
    return data.getvalue()


class Ranges(http.server.BaseHTTPRequestHandler):
    files: ClassVar[dict[str, bytes]] = {}

    def do_GET(self):
        data = self.files[self.path]
        first, last = self.headers["Range"].removeprefix("bytes=").split("-")
        if not first and int(last) > len(data):
            self.send_error(416)
            return
        start = int(first) if first else len(data) - int(last)
        part = data[start : int(last) + 1 if first and last else None]
        self.send_response(206)
        self.send_header("Content-Range", f"bytes {start}-{start + len(part) - 1}/{len(data)}")
        self.send_header("Content-Length", str(len(part)))
        self.end_headers()
        self.wfile.write(part)

    def log_message(self, *_):
        pass


@pytest.fixture
def package_server():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Ranges)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_a_wheel_is_measured_without_downloading_it(package_server, monkeypatch):
    Ranges.files = {"/a.whl": a_wheel(a_so=1_000_000, b_py=5000, c_py=1)}
    assert setup.wheel_bytes(f"{package_server}/a.whl") == (1_003_520 + 8192 + 4096, 8192 + 4096)
    monkeypatch.setattr(setup.RemoteFile, "TAIL", 64)  # the list of files does not fit in the first answer
    assert setup.wheel_bytes(f"{package_server}/a.whl") == (1_003_520 + 8192 + 4096, 8192 + 4096)


def package_server_says(monkeypatch, s, server, cached=()):
    """Uv's answers for a chatterbox environment of two wheels, "big" also in the engine's."""
    wheels = {"chatterbox": ("big", "small"), "engine": ("big",)}

    def uv_says(command, _cwd, stdin=""):
        out = err = ""
        command = [str(c) for c in command]
        if "compile" in command:
            names = wheels["chatterbox" if "chatterbox-tts==0.1.7" in stdin.splitlines() else "engine"]
            out = "".join(f"{n}==1.0\n" for n in (*names, "source-only"))
            err = "".join(
                f"DEBUG Selecting: {n}==1.0 [preference] ({n}-1.0.whl)\n"
                f"DEBUG No cache entry for: {server}/{n}-1.0.whl.metadata\n"
                for n in names
            )
            err += "DEBUG Selecting: source-only==1.0 [preference] (source-only-1.0.tar.gz)\n"
        else:
            pins = [c.partition("==")[0] for c in command if c.endswith("==1.0")]
            missing = [n for n in pins if n not in cached]
            err = f"Would download {len(missing)} packages\n" if missing else "Would install 2 packages\n"
        return SimpleNamespace(stdout=out, stderr=err)

    monkeypatch.setattr(s, "_uv_says", uv_says)


@pytest.mark.parametrize(
    ("cached", "expected"),
    [((), 1_003_520 + 401_408), (("big",), 401_408), (("big", "small"), 0)],
)
def test_only_packages_not_in_the_cache_count(tmp_path, monkeypatch, package_server, cached, expected):
    Ranges.files = {"/big-1.0.whl": a_wheel(a_so=1_000_000), "/small-1.0.whl": a_wheel(a_so=400_000)}
    s = make(tmp_path / "data")
    package_server_says(monkeypatch, s, package_server, cached)
    assert s._packages_bytes("chatterbox") == expected


def test_packages_the_engine_brings_count_once(tmp_path, monkeypatch, package_server):
    Ranges.files = {"/big-1.0.whl": a_wheel(a_so=1_000_000), "/small-1.0.whl": a_wheel(a_so=400_000)}
    s = make(tmp_path / "data")
    package_server_says(monkeypatch, s, package_server)
    assert s._packages_bytes("chatterbox", with_engine=True) == 401_408


def test_packages_install_when_their_size_is_unknown(tmp_path, monkeypatch):
    s = make(tmp_path / "data")
    ran, sizes = [], []

    def offline(*_):
        raise OSError("no network")

    monkeypatch.setattr(setup.StepMeter, "current", SimpleNamespace(expect=sizes.append))
    monkeypatch.setattr(s, "_packages_bytes", offline)
    monkeypatch.setattr(s, "must", lambda command, what, cwd: ran.append((command[:3], what, cwd)))
    s._install_packages("zonos", tmp_path / "python", [], "Installing", tmp_path)
    assert (ran, sizes) == ([(["uv", "pip", "install"], "Installing", tmp_path)], [])


def test_the_size_of_a_component_is_what_the_servers_say(tmp_path, monkeypatch):
    s = make(tmp_path / "data")
    write_runtime(s, components=("speech", "omnivoice"))
    s.omnivoice_model.mkdir(parents=True)
    (s.omnivoice_model / "model.safetensors").write_bytes(b"x" * 3_000_000)
    sizes = {"zonos_env": 300_000_000, "zonos_models": 2_400_000_000, "chatterbox_env": None, "llama": 200_000_000}
    monkeypatch.setattr(s, "step_bytes", lambda step, _with_engine: sizes.get(step, 0))
    gb = s.component_gb()
    assert gb["zonos"] == 2.7
    assert gb["cast"] == gb["translation"] == 0.2
    assert gb["omnivoice"] == 0.003
    assert "chatterbox" not in gb
    assert "speech" not in gb


def test_the_space_check_uses_the_real_size(tmp_path, monkeypatch):
    s = make(tmp_path / "data", components={"speech", "omnivoice"})
    monkeypatch.setattr(s, "step_bytes", lambda step, _with_engine: 20_000_000_000 if step == "engine_env" else 0)
    monkeypatch.setattr(s, "free_gb", lambda: 23.0)
    with pytest.raises(setup.SetupError, match="at least 24 GB"):
        s.announce()
    monkeypatch.setattr(s, "free_gb", lambda: 25.0)
    s.announce()
    assert s.sizes["engine_env"] == 20.0


def test_a_cancelled_environment_is_not_in_place(tmp_path):
    s = make(tmp_path / "data")
    py = s.clone_python("zonos")
    py.parent.mkdir(parents=True)
    py.write_bytes(b"")
    assert not s.step_present("zonos_env")
    s._stamp(s.clone_venv("zonos")).write_text("ok")
    assert s.step_present("zonos_env")


def fetch_names(monkeypatch):
    fetched = []

    def fetch(url, target, sha, label):
        fetched.append(url.rsplit("/", 1)[1])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"x")

    monkeypatch.setattr(setup, "fetch_checked", fetch)
    return fetched


def test_the_noise_removal_model_is_the_same_on_every_device(tmp_path, monkeypatch):
    fetched = fetch_names(monkeypatch)
    s = make(tmp_path / "data")
    assert not s.step_present("denoise")
    s.denoise_model()
    s.gpu = setup.Gpu("cuda")
    assert s.step_present("denoise")
    s.denoise_model()
    assert fetched == ["dpdfnet2_48khz_hr.onnx"]


def test_omniasr_is_installed_only_when_asked(tmp_path):
    s = make(tmp_path / "data", gpu=setup.Gpu("cuda"))
    s.resolve_components(setup.parse_args([]))
    assert "omniasr" not in s.components
    s.resolve_components(setup.parse_args(["--add", "omniasr"]))
    assert "omniasr" in s.components


def test_the_omniasr_model_is_fetched_whole(tmp_path, monkeypatch):
    fetched = fetch_names(monkeypatch)
    s = make(tmp_path / "data")
    assert not s.step_present("omniasr")
    s.omniasr_model()
    assert s.step_present("omniasr")
    assert sorted(fetched) == sorted(name for name, _size, _sha in setup.OMNIASR_FILES)


def test_the_better_noise_removal_model_is_the_gpu_checkpoint_only(tmp_path, monkeypatch):
    fetched = fetch_names(monkeypatch)
    s = make(tmp_path / "data", gpu=setup.Gpu("cuda"))
    old = s.models_dir / setup.ISOLATOR_DIR / setup.ISOLATOR_REALTIME
    old.parent.mkdir(parents=True)
    old.write_bytes(b"")
    assert not s.step_present("better_denoise")
    s.better_denoise_model()
    assert s.step_present("better_denoise")
    assert fetched == ["denoiser.safetensors"]
    assert [p.name for p in old.parent.iterdir()] == ["denoiser.safetensors"]


def test_a_step_already_in_place_is_known_before_the_run(tmp_path):
    s = make(tmp_path / "data")
    assert not s.step_present("whisper")
    whisper = s.models_dir / "whisper" / setup.WHISPER_FILE
    whisper.parent.mkdir(parents=True)
    whisper.write_bytes(b"x")
    assert s.step_present("whisper")
    assert not s.step_present("chatterbox_models")
    stamp = s.clone_models_dir("chatterbox") / setup.CLONE_STAMP
    stamp.parent.mkdir(parents=True)
    stamp.write_text("ok")
    assert s.step_present("chatterbox_models")
    assert not s.step_present("runtime_toml")


def test_a_mac_without_ffmpeg_gets_a_portable_copy(tmp_path, monkeypatch):
    s = make(tmp_path / "data", plat="macos")
    monkeypatch.setattr(setup.shutil, "which", lambda _name: None)
    archives = {}
    for name in ("ffmpeg", "ffprobe"):
        packed = io.BytesIO()
        with zipfile.ZipFile(packed, "w") as z:
            z.writestr(name, f"{name} program")
        archives[name] = packed.getvalue()
    sums = {name: setup.hashlib.sha256(data).hexdigest() for name, data in archives.items()}
    monkeypatch.setitem(setup.FFMPEG_MAC, "x86_64", ("amd64/build", sums))

    class Response(io.BytesIO):
        status = 200
        headers = MappingProxyType({})

    monkeypatch.setattr(
        setup.urllib.request, "urlopen", lambda request, **_k: Response(archives[Path(request.full_url).stem])
    )
    s._ffmpeg()
    for name in archives:
        program = s.ffmpeg_dir() / name
        assert program.read_text() == f"{name} program"
        assert sys.platform == "win32" or os.access(program, os.X_OK)


@pytest.mark.parametrize(("plat", "build"), [("linux", "linux64"), ("windows", "win64")])
def test_the_portable_ffmpeg_is_checked_before_it_is_unpacked(tmp_path, monkeypatch, plat, build):
    s = make(tmp_path / "data", plat=plat)
    s.components = {"speech"}
    monkeypatch.setattr(setup.shutil, "which", lambda _name: None)
    exe = ".exe" if plat == "windows" else ""
    packed = io.BytesIO()
    if plat == "windows":
        with zipfile.ZipFile(packed, "w") as z:
            for name in ("ffmpeg", "ffprobe"):
                z.writestr(f"build/bin/{name}.exe", f"{name} program")
    else:
        with tarfile.open(fileobj=packed, mode="w:xz") as tar:
            for name in ("ffmpeg", "ffprobe"):
                member = tarfile.TarInfo(f"build/bin/{name}")
                data = f"{name} program".encode()
                member.size = len(data)
                tar.addfile(member, io.BytesIO(data))

    class Response(io.BytesIO):
        status = 200
        headers = MappingProxyType({})

    monkeypatch.setattr(setup.urllib.request, "urlopen", lambda *_a, **_k: Response(packed.getvalue()))
    with pytest.raises(setup.SetupError, match="checksum"):
        s._portable_ffmpeg()
    assert not (s.ffmpeg_dir() / f"ffmpeg{exe}").exists()
    monkeypatch.setitem(setup.FFMPEG_SHA256, build, setup.hashlib.sha256(packed.getvalue()).hexdigest())
    s._portable_ffmpeg()
    for name in ("ffmpeg", "ffprobe"):
        assert (s.ffmpeg_dir() / f"{name}{exe}").read_text() == f"{name} program"


def test_a_download_still_to_fetch_counts_what_is_missing(tmp_path, monkeypatch):
    listing = [
        {"type": "file", "path": "model.safetensors", "size": 135, "lfs": {"size": 3_000_000}},
        {"type": "file", "path": "config.json", "size": 20},
        {"type": "directory", "path": "sub"},
    ]

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self, *_):
            return json.dumps(listing).encode()

    monkeypatch.setattr(setup.urllib.request, "urlopen", lambda *_a, **_k: Response())
    assert setup.hf_bytes("a/b", tmp_path) == 3_000_020
    (tmp_path / "config.json").write_text("x" * 20)
    assert setup.hf_bytes("a/b", tmp_path) == 3_000_000
    assert setup.hf_bytes("a/b", tmp_path, ("config.json",)) == 0


def test_character_voices_take_the_gemma_file_sing_left(tmp_path, monkeypatch):
    s = make(tmp_path / "data")
    old = s.models_dir / setup.CAST_OLD_DIR / setup.CAST_FILE
    old.parent.mkdir(parents=True)
    old.write_bytes(b"gemma")
    monkeypatch.setattr(setup, "CAST_SIZE", 5)
    monkeypatch.setattr(setup, "CAST_SHA256", setup.sha256_of(old))
    monkeypatch.setattr(setup, "fetch_checked", lambda *a: pytest.fail("downloaded again"))
    s.cast_model()
    assert (s.models_dir / setup.CAST_DIR / setup.CAST_FILE).read_bytes() == b"gemma"
    assert not old.parent.exists()


@pytest.mark.parametrize(
    ("plat", "name", "top"),
    [("windows", "llama-win.zip", ""), ("linux", "llama-linux.tar.gz", "llama-b1/")],
)
def test_the_language_model_runtime_installs_on_a_fresh_runtime(tmp_path, monkeypatch, plat, name, top):
    exe = "llama-server.exe" if plat == "windows" else "llama-server"
    built = tmp_path / name
    if name.endswith(".zip"):
        with zipfile.ZipFile(built, "w") as z:
            z.writestr(f"{top}{exe}", b"server")
    else:
        with tarfile.open(built, "w:gz") as tar:
            info = tarfile.TarInfo(f"{top}{exe}")
            info.size = 6
            tar.addfile(info, io.BytesIO(b"server"))
    s = setup.Setup(root=tmp_path / "root", plat=plat, arch="x64", data_dir=tmp_path / "data", uv_path="uv")
    monkeypatch.setattr(setup.Setup, "llama_build", lambda self: (name, "sha"))
    monkeypatch.setattr(setup, "url_bytes", lambda url: 6)
    monkeypatch.setattr(setup, "expect_download", lambda size: None)
    monkeypatch.setattr(setup, "fetch_checked", lambda url, dest, sha, label: shutil.copy(built, dest))
    s.llama_runtime()
    assert (s.llama_dir / exe).read_bytes() == b"server"
    assert s.has_llama()
    assert not (s.temp_dir() / "llama-unpack").exists()


def test_llama_build_follows_the_gpu(tmp_path, nvidia):
    s = make(tmp_path / "a")
    s.detect()
    assert "cuda" in s.llama_build()[0]
    assert (
        "macos-arm64"
        in setup.Setup(root=tmp_path, plat="macos", arch="arm64", data_dir=tmp_path / "b", uv_path="uv").llama_build()[
            0
        ]
    )


def test_the_vendored_applio_is_copied_over_what_is_there(tmp_path, monkeypatch):
    s, source = make(tmp_path / "data"), tmp_path / "vendor"
    files = {"core.py": b"core", "rvc/configs/config.py": b"config"}
    for name, data in files.items():
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_bytes(data)
    monkeypatch.setattr(setup, "APPLIO_SOURCE", source)
    venv = s.applio / ".venv" / "pyvenv.cfg"
    venv.parent.mkdir(parents=True)
    venv.write_bytes(b"venv")
    (s.applio / "core.py").write_bytes(b"patched by an older setup")
    assert not s.step_present("applio_source")
    s.applio_source()
    assert {name: (s.applio / name).read_bytes() for name in files} == files
    assert venv.read_bytes() == b"venv"
    assert s.step_present("applio_source")


def test_rmtree_skips_a_missing_path_and_leaves_a_links_target(tmp_path):
    setup._rmtree(tmp_path / "never-made")
    target = tmp_path / "models-on-another-drive"
    (target / "omnivoice").mkdir(parents=True)
    (target / "omnivoice" / "model.safetensors").write_bytes(b"w")
    link = tmp_path / "runtime" / "models"
    link.parent.mkdir()
    link.symlink_to(target, target_is_directory=True)
    setup._rmtree(link)
    assert not link.exists() and not link.is_symlink()
    assert (target / "omnivoice" / "model.safetensors").read_bytes() == b"w"
    assert (target.stat().st_mode & 0o777) != 0o700 or os.name == "nt"
    setup._rmtree(target)
    assert not target.exists()


@pytest.fixture
def run_steps(tmp_path, monkeypatch):
    """``main`` with every step stubbed: the engine step makes its interpreter, the steps named fail."""
    monkeypatch.setattr(setup, "location_file", lambda plat: tmp_path / "config" / "location.toml")
    monkeypatch.setattr(setup, "GUI", True)
    s = make(tmp_path / "data")
    s.gpu = setup.Gpu("cuda", "GeForce RTX 4070", 12.0, "nvidia")  # runs every part: these tests are about failures
    monkeypatch.setattr(setup, "build_setup", lambda args: s)
    monkeypatch.setattr(setup.Setup, "detect", lambda self: None)
    monkeypatch.setattr(setup.Setup, "confirm", lambda self: None)
    monkeypatch.setattr(setup.StepMeter, "stop", lambda self: self._stop.set() or 0.0)
    monkeypatch.setattr(setup.Setup, "remove_unused_pythons", lambda self: None)

    def run(components, failing):
        def step(name):
            def go(self, *args):
                if name in failing:
                    raise setup.SetupError(f"{name} broke")
                if name == "engine_env":
                    self.engine_python().parent.mkdir(parents=True, exist_ok=True)
                    self.engine_python().write_bytes(b"")
                if name == "clone_env":
                    self.clone_python(args[0]).parent.mkdir(parents=True, exist_ok=True)
                    self.clone_python(args[0]).write_bytes(b"")

            return go

        for name in (
            "toolchains",
            "engine_env",
            "omnivoice_models",
            "whisper_model",
            "denoise_model",
            "better_denoise_model",
            "omniasr_model",
            "llama_runtime",
            "translation_model",
            "cast_model",
            "holos_env",
            "holos_models_step",
            "clone_env",
            "clone_models_step",
        ):
            monkeypatch.setattr(setup.Setup, name, step(name))
        return setup.main(["--gui", "--components", components])

    return s, run


def done_event(out):
    return next(
        json.loads(line[9:]) for line in out.splitlines() if line.startswith("@@mimvox ") and '"event": "done"' in line
    )


def test_a_failed_optional_part_leaves_it_out_of_runtime_toml(run_steps, capsys):
    s, run = run_steps
    assert run("omnivoice,cast,ukrainian", {"llama_runtime"}) == 1
    done = done_event(capsys.readouterr().out)
    assert done == {
        "event": "done",
        "ok": True,
        "missing": [{"id": "cast", "kind": "other", "message": "llama_runtime broke"}],
    }
    text = s.runtime_toml.read_text(encoding="utf-8")
    assert 'components = ["speech", "omnivoice", "ukrainian"]' in text


def test_a_failed_llama_runtime_leaves_out_every_part_that_needs_it(run_steps, capsys):
    s, run = run_steps
    assert run("omnivoice,translation,cast", {"llama_runtime"}) == 1
    assert [m["id"] for m in done_event(capsys.readouterr().out)["missing"]] == ["translation", "cast"]
    assert 'components = ["speech", "omnivoice"]' in s.runtime_toml.read_text(encoding="utf-8")


def test_an_update_deletes_the_old_models_once_everything_is_in_place(run_steps):
    s, run = run_steps
    old = s.models_dir / setup.OLD_MODEL_DIRS[0]
    old.mkdir(parents=True)
    (old / "pytorch_model.bin").write_bytes(b"x")
    assert run("omnivoice,translation", {"translation_model"}) == 1
    assert old.is_dir()
    assert run("omnivoice,translation", set()) == 0
    assert not old.exists()


def test_an_update_deletes_seed_vc_only_after_the_new_converter_is_in_place(run_steps, monkeypatch):
    s, run = run_steps
    old = (s.runtime / "seed-vc", s.models_dir / "seed-vc")
    for folder in old:
        folder.mkdir(parents=True)

    def broken(self):
        raise setup.SetupError("no network")

    monkeypatch.setattr(setup.Setup, "zero_shot_vc_runtime", broken)
    assert run("omnivoice,native_accent", set()) == 1
    assert all(folder.is_dir() for folder in old)
    monkeypatch.setattr(setup.Setup, "zero_shot_vc_runtime", lambda self: None)
    assert run("omnivoice,native_accent", set()) == 0
    assert not any(folder.exists() for folder in old)


def test_a_failed_better_noise_removal_leaves_only_it_out(run_steps, capsys):
    s, run = run_steps
    assert run("omnivoice,better_noise_removal", {"better_denoise_model"}) == 1
    missing = done_event(capsys.readouterr().out)["missing"]
    assert [m["id"] for m in missing] == ["better_noise_removal"]
    assert 'components = ["speech", "omnivoice"]' in s.runtime_toml.read_text(encoding="utf-8")


def test_a_failed_speech_model_is_optional_while_another_installs(run_steps, capsys):
    s, run = run_steps
    run("omnivoice,voxcpm", {"omnivoice_models"})
    assert done_event(capsys.readouterr().out)["missing"] == [
        {"id": "omnivoice", "kind": "other", "message": "omnivoice_models broke"}
    ]
    text = s.runtime_toml.read_text(encoding="utf-8")
    assert 'components = ["speech", "voxcpm"]' in text
    assert "omnivoice_model" not in text


@pytest.mark.parametrize(
    ("components", "failing"),
    [
        ("omnivoice,cast", {"whisper_model"}),
        ("omnivoice,cast", {"denoise_model"}),
        ("omnivoice,cast", {"engine_env"}),
        ("omnivoice,voxcpm", {"omnivoice_models", "clone_env"}),
    ],
)
def test_a_failed_core_part_fails_setup_without_runtime_toml(run_steps, capsys, components, failing):
    s, run = run_steps
    assert run(components, failing) == 1
    done = done_event(capsys.readouterr().out)
    assert done["ok"] is False
    assert "missing" not in done
    assert not s.runtime_toml.exists()


def _wrapped(cause):
    try:
        raise setup.SetupError("Downloading x failed; run setup again to resume.") from cause
    except setup.SetupError as error:
        return error


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (_wrapped(urllib.error.HTTPError("u", 503, "Service Unavailable", None, None)), "server"),
        (_wrapped(urllib.error.HTTPError("u", 404, "Not Found", None, None)), "other"),
        (_wrapped(urllib.error.URLError(TimeoutError("timed out"))), "server"),
        (_wrapped(ConnectionResetError()), "server"),
        (OSError(errno.ENOSPC, "No space left on device"), "disk"),
        (PermissionError(errno.EACCES, "Permission denied"), "busy"),
        (setup.SetupError("The OmniVoice download finished but files are missing.", kind="incomplete"), "incomplete"),
        (setup.SetupError("uv pip install failed (exit 1)."), "other"),
    ],
)
def test_a_failed_step_is_told_in_plain_words(error, kind):
    assert setup.failure_kind(error, free_gb=100.0) == kind


def test_a_full_disk_is_told_whatever_failed():
    assert setup.failure_kind(setup.SetupError("uv pip install failed (exit 1)."), free_gb=0.2) == "disk"


def test_too_little_space_before_the_steps_tells_the_app_why(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(setup, "location_file", lambda plat: tmp_path / "config" / "location.toml")
    monkeypatch.setattr(setup, "GUI", True)
    s = make(tmp_path / "data")
    s.gpu = setup.Gpu("cuda", "GeForce RTX 4070", 12.0, "nvidia")  # runs every part: these tests are about failures
    monkeypatch.setattr(setup, "build_setup", lambda args: s)
    monkeypatch.setattr(setup.Setup, "detect", lambda self: None)
    monkeypatch.setattr(setup.Setup, "free_gb", lambda self: 3.0)
    with pytest.raises(SystemExit):
        setup.main(["--gui", "--components", "omnivoice"])
    out = capsys.readouterr().out
    assert '@@mimvox {"event": "stopped", "kind": "disk"}' in out
    assert not s.runtime_toml.exists()


def test_a_running_engine_under_a_cyrillic_path_is_found_on_windows(monkeypatch):
    old = Path("C:/Users/Андрій/AppData/Local/mimvox")
    exe = str(old / "runtime" / "engine" / ".venv" / "Scripts" / "python.exe")
    seen = {}

    def run(args, **kwargs):
        seen.update(kwargs)
        script = args[-1]
        assert script.startswith("[Console]::OutputEncoding = [Text.UTF8Encoding]::new();")
        return move_runtime.subprocess.CompletedProcess(args, 0, stdout=f"4242\t{exe}\tpython -m mimvox_engine serve\n")

    monkeypatch.setattr(move_runtime.subprocess, "run", run)
    found = move_runtime.running_processes(old, windows=True)
    assert seen["encoding"] == "utf-8" and seen["errors"] == "replace"
    assert found and found[0].startswith("pid 4242")


@pytest.mark.parametrize(
    ("system", "mac", "runs"), [("linux", "", True), ("darwin", "14.2", True), ("darwin", "13.6", False)]
)
def test_noise_removal_needs_onnxruntime_which_macos_13_lacks(monkeypatch, system, mac, runs):
    monkeypatch.setattr(setup.sys, "platform", system)
    monkeypatch.setattr(setup.platform, "mac_ver", lambda: (mac, ("", "", ""), "arm64"))
    assert setup.onnx_runs() is runs
    assert (setup.ONNXRUNTIME in setup.engine_packages()) is runs


def test_macos_13_installs_everything_but_the_noise_removal_model(run_steps, capsys, monkeypatch):
    _, run = run_steps
    monkeypatch.setattr(setup, "onnx_runs", lambda: False)
    assert run("omnivoice", {"denoise_model"}) == 0
    assert "missing" not in done_event(capsys.readouterr().out)


def test_a_data_folder_with_the_list_separator_stops_setup(tmp_path, monkeypatch):
    monkeypatch.delenv("MIMVOX_DATA", raising=False)
    inside = str(tmp_path / f"a{os.pathsep}b")
    with pytest.raises(setup.SetupError) as stopped:
        setup.choose_data_dir(setup.parse_args(["--data-dir", inside, "--yes"]), "linux")
    assert stopped.value.kind == "path"
    assert list(tmp_path.iterdir()) == []


def test_an_installed_data_folder_with_the_list_separator_keeps_working(tmp_path, monkeypatch):
    monkeypatch.delenv("MIMVOX_DATA", raising=False)
    inside = tmp_path / f"a{os.pathsep}b"
    inside.mkdir()
    (inside / "runtime.toml").write_text("", encoding="utf-8")
    for extra in (["--quick-check"], ["--yes"]):
        chosen = setup.choose_data_dir(setup.parse_args(["--data-dir", str(inside), *extra]), "linux")
        assert chosen == inside


def test_a_move_to_a_folder_with_the_list_separator_is_refused(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("MIMVOX_DATA", raising=False)
    monkeypatch.setattr(setup, "location_file", lambda plat: tmp_path / "config" / "location.toml")
    old = tmp_path / "old"
    (old / "runtime").mkdir(parents=True)
    new = tmp_path / f"a{os.pathsep}b"
    assert setup.main(["--data-dir", str(old), "--move-to", str(new)]) == 1
    assert "failed" in capsys.readouterr().out
    assert not new.exists()


def test_a_path_a_check_refuses_stops_setup_with_one_line(tmp_path, monkeypatch, capsys):
    check = setup._pathcheck()
    monkeypatch.setattr(setup, "location_file", lambda plat: tmp_path / "config" / "location.toml")

    def refused(args):
        raise check.Refused(check.DENIED, tmp_path / "given.wav", "EACCES")

    monkeypatch.setattr(setup, "run_setup", refused)
    assert setup.main(["--data-dir", str(tmp_path / "data"), "--yes"]) == 1
    out, err = capsys.readouterr()
    assert out == f"[setup] Failed: {tmp_path / 'given.wav'}: {check.said(check.DENIED, setup.t)}\n"
    assert "EACCES" in err
    assert "Traceback" not in out + err


def test_a_data_folder_with_a_space_at_an_end_or_without_its_full_path_is_refused(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("MIMVOX_DATA", raising=False)
    monkeypatch.setattr(setup, "GUI", False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(setup, "location_file", lambda plat: tmp_path / "config" / "location.toml")
    typed = tmp_path / "typed data"
    for given in (f"{typed} ", f" {typed}", "rel data"):
        with pytest.raises(setup.SetupError) as stopped:
            setup.choose_data_dir(setup.parse_args(["--data-dir", given, "--yes"]), "linux")
        assert stopped.value.kind == "path"
        assert setup.main(["--gui", "--data-dir", given]) == 1
        assert events(capsys.readouterr().out)[-1] == {"event": "stopped", "kind": "path"}
    assert setup.main(["--data-dir", str(typed), "--move-to", "rel data", "--yes"]) == 1
    assert "failed: " in capsys.readouterr().out
    answers = iter([f"{typed} ", "rel data", str(typed)])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert setup.ask_data_dir("linux", tmp_path / "default") == setup.real(typed)
    assert sorted(p.name for p in tmp_path.iterdir()) == []


@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="POSIX permissions, not root")
def test_a_data_folder_setup_cannot_write_in_stops_it_with_one_line(tmp_path, monkeypatch, capsys):
    folder = tmp_path / "data"
    folder.mkdir()
    s = make(folder)
    monkeypatch.setattr(setup, "GUI", True)
    monkeypatch.setattr(setup, "build_setup", lambda args: s)
    for name in ("detect", "resolve_components", "confirm"):
        monkeypatch.setattr(setup.Setup, name, lambda self, *args: None)
    folder.chmod(0o555)
    try:
        assert setup.run_setup(setup.parse_args(["--gui", "--data-dir", str(folder)])) == 1
    finally:
        folder.chmod(0o755)
    out = capsys.readouterr().out
    assert f"[setup] Failed: {folder}: {setup.t('path.denied')}" in out
    assert events(out)[-1] == {"event": "stopped", "kind": "path"}
    assert "Traceback" not in out
    assert list(folder.iterdir()) == []


def test_a_folder_goes_first_on_path_and_the_rest_stays(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", f"/usr/bin{os.pathsep}{os.pathsep}x")
    setup.put_on_path(tmp_path)
    assert os.environ["PATH"] == f"{tmp_path}{os.pathsep}/usr/bin{os.pathsep}{os.pathsep}x"
    with pytest.raises(setup.SetupError):
        setup.put_on_path(tmp_path / f"a{os.pathsep}b")


@pytest.mark.skipif(sys.platform == "win32", reason="a symlink needs a privilege on Windows")
def test_the_new_folder_of_a_move_inside_the_old_one_is_asked_of_the_system(tmp_path):
    old = tmp_path / "old"
    (old / "runtime").mkdir(parents=True)
    (tmp_path / "alias").symlink_to(old, target_is_directory=True)
    with pytest.raises(move_runtime.MoveError):
        move_runtime.prepare(old, tmp_path / "alias" / "new", False, False)


@pytest.fixture
def own_home(tmp_path, monkeypatch):
    """Setup's per-user folders, location.toml among them, in the test's own folder."""
    home = tmp_path / "home"
    for name in ("HOME", "USERPROFILE", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "LOCALAPPDATA", "APPDATA"):
        monkeypatch.setenv(name, str(home))
    monkeypatch.delenv(setup.DATA_ENV, raising=False)
    monkeypatch.setattr(move_runtime, "running_processes", lambda old, windows: [])
    monkeypatch.setattr(setup.Setup, "refresh_venv_launchers", lambda self: [])
    return home


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def events(out):
    return [json.loads(line[9:]) for line in out.splitlines() if line.startswith("@@mimvox ")]


def test_a_full_disk_at_runtime_toml_keeps_the_one_that_works(run_steps, capsys, monkeypatch):
    s, run = run_steps
    s.data_dir.mkdir(parents=True)
    s.runtime_toml.write_text("# the runtime that works\n", encoding="utf-8")
    disk_fills(monkeypatch, ".toml.tmp")
    assert run("omnivoice", set()) == 1
    out = capsys.readouterr().out
    failed = [e for e in events(out) if e.get("id") == "runtime_toml" and e.get("state") == "fail"]
    assert failed[0]["kind"] == "disk"
    assert done_event(out)["ok"] is False
    assert s.runtime_toml.read_text(encoding="utf-8") == "# the runtime that works\n"


def an_install(old, plat):
    s = make(old, plat=plat, components={"speech"})
    fake_runtime(s)
    voice = old / "voices" / "anna" / "reference.wav"
    voice.parent.mkdir(parents=True)
    voice.write_bytes(os.urandom(200_000))
    location = setup.location_file(plat)
    location.parent.mkdir(parents=True)
    location.write_text(f"data_dir = {setup.toml_str(old)}\n", encoding="utf-8")
    return s, location


def test_a_copy_the_full_disk_stops_leaves_the_old_folder_in_use_and_resumes(
    tmp_path, monkeypatch, own_home, interpreters, capsys
):
    monkeypatch.setenv("MIMVOX_MOVE_FORCE_COPY", "1")
    plat = setup.host_platform()
    old, new = (tmp_path / "old").resolve(), (tmp_path / "new").resolve()
    _, location = an_install(old, plat)
    before, pointer = files(old), location.read_text(encoding="utf-8")
    args = setup.parse_args(["--data-dir", str(old), "--move-to", str(new)])
    with monkeypatch.context() as full:
        disk_fills(full, ".mimvox-part", room=100_000)
        assert setup.run_move(args) == 1
    assert "[move] failed: " in capsys.readouterr().out
    assert files(old) == before
    assert location.read_text(encoding="utf-8") == pointer
    assert not (new / "voices" / "anna" / "reference.wav").exists()
    assert setup.run_move(args) == 0
    assert not old.exists()
    assert files(new)["voices/anna/reference.wav"] == before["voices/anna/reference.wav"]
    assert setup.toml_str(new) in location.read_text(encoding="utf-8")


def test_a_rename_stopped_before_the_paths_were_fixed_is_finished_by_running_it_again(
    tmp_path, monkeypatch, own_home, interpreters, capsys
):
    plat = setup.host_platform()
    old, new = (tmp_path / "old").resolve(), (tmp_path / "new").resolve()
    s, location = an_install(old, plat)
    venv = s.engine_python().parents[1]
    (venv / "pyvenv.cfg").write_text(f"home = {old / 'runtime' / 'python'}\nversion = 3.14.7\n", encoding="utf-8")
    args = setup.parse_args(["--data-dir", str(old), "--move-to", str(new)])
    with monkeypatch.context() as full:
        disk_fills(full, "pyvenv.cfg")
        assert setup.run_move(args) == 1
    assert "Run the same command again to resume." in capsys.readouterr().out
    assert setup.run_move(args) == 0
    moved = new / venv.relative_to(old) / "pyvenv.cfg"
    assert moved.read_text(encoding="utf-8") == f"home = {new / 'runtime' / 'python'}\nversion = 3.14.7\n"
    assert setup.toml_str(new) in location.read_text(encoding="utf-8")


def test_a_runtime_toml_the_system_refuses_after_a_removal_is_told(tmp_path, monkeypatch, own_home, capsys):
    monkeypatch.setattr(setup, "GUI", True)
    s = make(tmp_path / "data", components={"speech", "omnivoice", "cast"})
    fake_runtime(s, components=("speech", "omnivoice", "cast"))
    before = s.runtime_toml.read_text(encoding="utf-8")
    real = Path.open

    def opened(self, mode="r", *args, **kwargs):
        if "w" in mode and self.name.endswith(".toml.tmp"):
            raise OSError(errno.EROFS, os.strerror(errno.EROFS), str(self))
        return real(self, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", opened)
    assert setup.remove_components(s, "cast") == 1
    assert done_event(capsys.readouterr().out)["ok"] is False
    assert s.runtime_toml.read_text(encoding="utf-8") == before


@pytest.mark.skipif(os.name == "nt", reason="a link to a folder takes rights on Windows")
def test_setup_started_through_a_link_to_the_checkout_runs(tmp_path):
    link, other = tmp_path / "checkout", tmp_path / "other"
    link.symlink_to(TOOLS.parents[1], target_is_directory=True)
    other.mkdir()
    env = {k: v for k, v in os.environ.items() if k not in ("MIMVOX_DATA", "MIMVOX_LANG")}
    home = str(tmp_path / "home")
    env.update(HOME=home, XDG_CONFIG_HOME=str(tmp_path / "config"), XDG_DATA_HOME=home, TMPDIR=str(other))
    done = subprocess.run(
        [
            sys.executable,
            str(link / "tools" / "setup" / "setup.py"),
            "--quick-check",
            "--data-dir",
            str(tmp_path / "d"),
        ],
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert "Quick check found" in done.stdout
    assert "Traceback" not in done.stderr


@pytest.mark.skipif(os.name == "nt", reason="the engine's Python is a shell script here")
@pytest.mark.parametrize("copy", [False, True], ids=["rename", "copy"])
def test_the_app_moves_the_data_folder_python_keeps_its_cache_in(tmp_path, own_home, copy):
    """As the app runs it: by --move-to alone, with the bytecode cache of setup's own code in the folder it moves."""
    old, new = (tmp_path / "old").resolve(), (tmp_path / "new").resolve()
    s, location = an_install(old, setup.host_platform())
    s.engine_python().write_text(f"#!/bin/sh\ncase \"$*\" in *torch*) echo '{TORCH_CPU}' ;; *) echo 1.0 ;; esac\n")
    s.engine_python().chmod(0o755)
    reference = (old / "voices" / "anna" / "reference.wav").read_bytes()
    env = {k: v for k, v in os.environ.items() if k not in ("MIMVOX_DATA", "PYTHONDONTWRITEBYTECODE")}
    if copy:
        env["MIMVOX_MOVE_FORCE_COPY"] = "1"
    env.update(
        PYTHONPYCACHEPREFIX=str(old / "cache" / "pycache"),
        PYTHONUNBUFFERED="1",
        PYTHONIOENCODING="utf-8",
        MIMVOX_LANG="en",
    )
    done = subprocess.run(
        [sys.executable, "-u", str(TOOLS / "setup.py"), "--move-to", str(new), "--yes"],
        cwd=TOOLS.parents[1],
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert "[move] done" in done.stdout
    assert not old.exists()
    assert (new / "voices" / "anna" / "reference.wav").read_bytes() == reference
    assert setup.toml_str(new) in location.read_text(encoding="utf-8")


def an_install_through_a_link(tmp_path, plat):
    """Its environments name the folder through a link, as uv made them when the app handed setup the link."""
    real, link = (tmp_path / "real place" / "дані").resolve(), tmp_path / "link"
    s, location = an_install(real, plat)
    link.symlink_to(real, target_is_directory=True)
    pythons = link / "runtime" / "python"
    release = s.runtime / "python" / "cpython-3.14.8"
    (release / "bin").mkdir(parents=True)
    (release / "bin" / "python3.14").write_bytes(b"")
    (s.runtime / "python" / "cpython-3.14").symlink_to(pythons / "cpython-3.14.8", target_is_directory=True)
    s.engine_python().unlink()
    s.engine_python().symlink_to(pythons / "cpython-3.14.8" / "bin" / "python3.14")
    (s.engine_venv / "pyvenv.cfg").write_text(f"home = {pythons / 'cpython-3.14.8' / 'bin'}\n", encoding="utf-8")
    return s, location


@pytest.mark.skipif(os.name == "nt", reason="a symlink needs a privilege on Windows")
@pytest.mark.parametrize("copy", [False, True], ids=["rename", "copy"])
def test_a_data_folder_set_up_through_a_link_moves(tmp_path, monkeypatch, own_home, interpreters, copy):
    if copy:
        monkeypatch.setenv("MIMVOX_MOVE_FORCE_COPY", "1")
    plat = setup.host_platform()
    s, location = an_install_through_a_link(tmp_path, plat)
    old, new = s.data_dir, (tmp_path / "moved" / "mimvox").resolve()
    assert setup.run_move(setup.parse_args(["--move-to", str(new)])) == 0
    assert not old.exists()
    moved = make(new, plat=plat)
    assert moved.engine_python().resolve() == new / "runtime" / "python" / "cpython-3.14.8" / "bin" / "python3.14"
    assert (new / "runtime" / "python" / "cpython-3.14").resolve() == new / "runtime" / "python" / "cpython-3.14.8"
    home = (moved.engine_venv / "pyvenv.cfg").read_text(encoding="utf-8")
    assert home == f"home = {new / 'runtime' / 'python' / 'cpython-3.14.8' / 'bin'}\n"
    assert setup.toml_str(new) in location.read_text(encoding="utf-8")


@pytest.mark.skipif(os.name == "nt", reason="a symlink needs a privilege on Windows")
def test_a_move_an_earlier_version_left_half_done_finishes(tmp_path, monkeypatch, own_home, interpreters):
    """Renamed, while the environments still named the old folder through a link and the pointer the old folder."""
    plat = setup.host_platform()
    s, location = an_install_through_a_link(tmp_path, plat)
    old, new = s.data_dir, (tmp_path / "moved" / "mimvox").resolve()
    new.parent.mkdir()
    (old / move_runtime.MARKER).write_text(json.dumps({"from": str(old), "to": str(new)}), encoding="utf-8")
    old.rename(new)
    assert setup.run_move(setup.parse_args(["--move-to", str(new)])) == 0
    assert make(new, plat=plat).engine_python().resolve().is_relative_to(new)
    assert setup.toml_str(new) in location.read_text(encoding="utf-8")


@pytest.mark.skipif(os.name == "nt", reason="a symlink needs a privilege on Windows")
@pytest.mark.parametrize("copy", [False, True], ids=["rename", "copy"])
def test_a_move_that_fails_leaves_the_pointer_on_the_folder_that_works(
    tmp_path, monkeypatch, own_home, interpreters, capsys, copy
):
    if copy:
        monkeypatch.setenv("MIMVOX_MOVE_FORCE_COPY", "1")
    plat = setup.host_platform()
    s, location = an_install_through_a_link(tmp_path, plat)
    old, new = s.data_dir, (tmp_path / "moved" / "mimvox").resolve()
    voice, runtime_toml = (old / "voices" / "anna" / "reference.wav").read_bytes(), s.runtime_toml.read_bytes()

    def broken_check(self):
        (old / "cache" / "pycache").mkdir(parents=True, exist_ok=True)  # as the app's PYTHONPYCACHEPREFIX makes it
        return ["the engine does not start"]

    with monkeypatch.context() as broken:
        broken.setattr(setup.Setup, "quick_check", broken_check)
        assert setup.run_move(setup.parse_args(["--move-to", str(new)])) == 1
    assert "[move] undone\n[move] failed: " in capsys.readouterr().out
    assert setup.toml_str(old) in location.read_text(encoding="utf-8")
    assert (old / "voices" / "anna" / "reference.wav").read_bytes() == voice
    assert s.runtime_toml.read_bytes() == runtime_toml
    assert s.engine_python().resolve().is_relative_to(old)
    assert not (old / move_runtime.MARKER).exists()
    assert new.exists() == copy
    assert setup.run_move(setup.parse_args(["--move-to", str(new)])) == 0
    assert make(new, plat=plat).engine_python().resolve().is_relative_to(new)
    assert setup.toml_str(new) in location.read_text(encoding="utf-8")


def test_a_rename_put_back_on_windows_makes_the_launchers_again_in_the_old_folder(tmp_path, monkeypatch, own_home):
    old, new = tmp_path / "old", tmp_path / "new"
    venv = new / "runtime" / "engine" / ".venv"
    venv.mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text(f"home = {new / 'runtime' / 'python'}\n", encoding="utf-8")
    remade = []
    monkeypatch.setattr(setup.Setup, "refresh_venv_launchers", lambda self: remade.append(self) or [])
    setup.put_back("windows", old, new, True, None, "uv")
    assert [(s.data_dir, s.uv_path) for s in remade] == [(old, "uv")]
    back = old / "runtime" / "engine" / ".venv" / "pyvenv.cfg"
    assert back.read_text(encoding="utf-8") == f"home = {old / 'runtime' / 'python'}\n"


@pytest.mark.skipif(os.name != "nt", reason="uv's launchers hold the path of their Python only on Windows")
def test_a_move_undone_on_windows_makes_the_launchers_again_where_the_data_stays(
    tmp_path, monkeypatch, own_home, interpreters, capsys
):
    old, new = (tmp_path / "old").resolve(), (tmp_path / "new").resolve()
    an_install(old, "windows")
    remade = []
    monkeypatch.setattr(setup.Setup, "refresh_venv_launchers", lambda self: remade.append(self.data_dir) or [])
    monkeypatch.setattr(setup.Setup, "quick_check", lambda self: ["the engine does not start"])
    assert setup.run_move(setup.parse_args(["--data-dir", str(old), "--move-to", str(new)])) == 1
    assert "[move] undone\n" in capsys.readouterr().out
    assert remade == [new, old]


@pytest.mark.parametrize("chosen", [False, True], ids=["new-folder", "empty-folder"])
def test_a_file_held_open_at_the_start_of_a_copy_is_told_plainly_and_leaves_the_target_as_it_was(
    tmp_path, monkeypatch, own_home, interpreters, capsys, chosen
):
    monkeypatch.setenv("MIMVOX_MOVE_FORCE_COPY", "1")
    plat = setup.host_platform()
    old, new = (tmp_path / "old").resolve(), (tmp_path / "new").resolve()
    _, location = an_install(old, plat)
    if chosen:
        new.mkdir()
    before, pointer = files(old), location.read_text(encoding="utf-8")
    real = Path.open

    def opened(self, mode="r", *args, **kwargs):
        if mode == "rb" and self.name == "runtime.toml" and self.parent.name == "old":
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(self))
        return real(self, mode, *args, **kwargs)

    args = setup.parse_args(["--data-dir", str(old), "--move-to", str(new)])
    with monkeypatch.context() as held:
        held.setattr(Path, "open", opened)
        assert setup.run_move(args) == 1
    assert capsys.readouterr().out.splitlines()[-1] == f"[move] failed: {setup.t('path.denied')}"
    assert new.exists() == chosen
    assert not chosen or list(new.iterdir()) == []
    assert files(old) == before
    assert location.read_text(encoding="utf-8") == pointer
    assert setup.run_move(args) == 0
    assert files(new)["voices/anna/reference.wav"] == before["voices/anna/reference.wav"]


def test_a_runtime_kept_outside_the_data_folder_is_not_moved_away_from(tmp_path, own_home, interpreters, capsys):
    """runtime.toml names an interpreter in another folder: the moved folder has none, so the rename is undone."""
    plat = setup.host_platform()
    old, new = (tmp_path / "old").resolve(), (tmp_path / "new").resolve()
    s, location = an_install(old, plat)
    elsewhere = tmp_path / "shared" / "python"
    elsewhere.parent.mkdir()
    s.engine_python().rename(elsewhere)
    s.runtime_toml.write_text(f"[python]\nengine = {setup.toml_str(elsewhere)}\n", encoding="utf-8")
    before = files(old)
    assert setup.run_move(setup.parse_args(["--move-to", str(new)])) == 1
    assert "[move] undone\n[move] failed: " in capsys.readouterr().out
    assert not new.exists()
    assert files(old) == before
    assert setup.toml_str(old) in location.read_text(encoding="utf-8")


class FakeKey:
    def __init__(self, values=None, subkeys=None):
        self.values, self.subkeys = values or {}, subkeys or {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def fake_winreg(monkeypatch, adapters):
    """The display adapter class key: ``adapters`` maps a subkey name to its values (None: access denied)."""
    root = FakeKey(subkeys={name: values and FakeKey(values) for name, values in adapters.items()})
    opened = []

    def open_key(parent, name):
        if parent == "HKLM":
            opened.append(name)
            return root
        if parent.subkeys[name] is None:
            raise PermissionError(name)
        return parent.subkeys[name]

    def enum_key(key, index):
        names = list(key.subkeys)
        if index >= len(names):
            raise OSError("no more keys")
        return names[index]

    def query(key, name):
        if name not in key.values:
            raise FileNotFoundError(name)
        return key.values[name], 0

    module = SimpleNamespace(HKEY_LOCAL_MACHINE="HKLM", OpenKey=open_key, EnumKey=enum_key, QueryValueEx=query)
    monkeypatch.setitem(sys.modules, "winreg", module)
    return opened


def adapter(device_id, name, memory=None, key="HardwareInformation.qwMemorySize"):
    values = {"MatchingDeviceId": f"PCI\\VEN_{device_id}&REV_C0", "DriverDesc": name}
    if memory is not None:
        values[key] = memory
    return values


def test_windows_adapters_come_from_the_current_control_set(monkeypatch):
    opened = fake_winreg(
        monkeypatch,
        {
            "0000": adapter("1002&DEV_164E", "AMD Radeon(TM) Graphics", 512 * 2**20),
            "0001": adapter("1002&DEV_7590", "AMD Radeon RX 9060 XT", (16 * 2**30).to_bytes(8, "little")),
            "0002": adapter(
                "8086&DEV_56A0", "Intel(R) Arc(TM) A770 Graphics", 16 * 2**30, "HardwareInformation.MemorySize"
            ),
            "0003": adapter("10DE&DEV_2786", "NVIDIA GeForce RTX 4070"),
            "Configuration": {},
            "Properties": None,
        },
    )
    found = setup.windows_adapters()
    assert opened == [setup.DISPLAY_CLASS]
    assert "CurrentControlSet" in setup.DISPLAY_CLASS
    assert found == [
        setup.Adapter("1002", "164e", "AMD Radeon(TM) Graphics", 0.5),
        setup.Adapter("1002", "7590", "AMD Radeon RX 9060 XT", 16.0),
        setup.Adapter("8086", "56a0", "Intel(R) Arc(TM) A770 Graphics", 16.0),
        setup.Adapter("10de", "2786", "NVIDIA GeForce RTX 4070", None),
    ]


def test_windows_amd_detection_takes_the_card_next_to_an_igpu():
    adapters = [
        setup.Adapter("1002", "164e", "AMD Radeon(TM) Graphics", 0.5),
        setup.Adapter("1002", "7590", "AMD Radeon RX 9060 XT", 15.92),
    ]
    assert setup.amd_windows_gpu(adapters) == (
        setup.Gpu("rocm", "AMD Radeon RX 9060 XT", 15.9, "amd", "gfx1200"),
        "",
    )


def test_windows_amd_detection_never_counts_memory_the_registry_does_not_state():
    adapters = [
        setup.Adapter("1002", "1586", "AMD Radeon(TM) 8060S Graphics", None),
        setup.Adapter("1002", "747e", "AMD Radeon RX 7800 XT", 16.0),
    ]
    assert setup.amd_windows_gpu(adapters)[0].arch == "gfx1101"
    assert setup.amd_windows_gpu(adapters[:1]) == (None, "")


def test_an_amd_card_setup_does_not_know_is_named_and_left_on_the_cpu(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(setup.shutil, "which", lambda name: None)
    monkeypatch.setattr(
        setup, "windows_adapters", lambda: [setup.Adapter("1002", "731f", "AMD Radeon RX 5700 XT", 8.0)]
    )
    s = make(tmp_path / "data", plat="windows")
    s.detect()
    out = capsys.readouterr().out
    assert s.gpu == setup.Gpu("cpu")
    assert "AMD Radeon RX 5700 XT is not on the list" in out
    assert setup.REPORT_URL in out


def test_windows_rocm_stamps_carry_the_gfx_target(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "lock_stamp", lambda env: "lock")
    s = make(tmp_path / "data", plat="windows", gpu=setup.Gpu("rocm", "AMD Radeon RX 9060 XT", 16.0, "amd", "gfx1200"))
    seen = []
    monkeypatch.setattr(s, "_venv_step", lambda label, venv, version, stamp, install, cwd: seen.append(stamp))
    monkeypatch.setattr(s, "nltk_data", lambda: None)
    s.engine_env()
    s.holos_env()
    s.clone_env("chatterbox")
    s.applio_venv()
    assert len(seen) == 4
    assert all(" rocm gfx1200 windows " in stamp for stamp in seen)


def test_dots_tts_is_installed_without_what_its_metadata_asks_for(tmp_path, monkeypatch):
    s = make(tmp_path / "data")
    commands = []
    monkeypatch.setattr(s, "_venv_step", lambda label, venv, version, stamp, install, cwd: install(tmp_path / "py", []))
    monkeypatch.setattr(s, "must", lambda command, *_a, **_kw: commands.append([str(part) for part in command]))
    s.clone_env("dots")
    first, second = commands
    assert "--no-deps" not in first and not any(part.startswith("dots.tts") for part in first)
    assert "--no-deps" in second and "dots.tts==0.3.1" in second


def test_windows_rocm_without_a_gfx_target_says_it_installs_every_target(tmp_path, monkeypatch, capsys):
    s = make(tmp_path / "data", plat="windows")
    monkeypatch.setattr(s, "_choose_gpu", lambda: (setup.Gpu("rocm", vendor="amd"), False))
    s.detect()
    assert "every AMD target" in capsys.readouterr().out
    assert any(arg.startswith("torch[device-all]==") for arg in s._torch_args())


def torch_says(monkeypatch, **info):
    answer = json.dumps({**json.loads(TORCH_CPU), **info})
    monkeypatch.setattr(setup.Setup, "read", lambda self, command, cwd=None: answer)


def test_quick_check_fails_when_torch_uses_another_gpu_than_the_card(tmp_path, monkeypatch):
    s = make(tmp_path / "data", plat="windows", gpu=setup.Gpu("rocm", "AMD Radeon RX 9060 XT", 16.0, "amd", "gfx1200"))
    py = tmp_path / "python.exe"
    py.write_bytes(b"")
    torch_says(monkeypatch, torch="2.11.0+rocm10.0.0", cuda=True, hip=True, name="AMD Radeon RX 9060 XT")
    assert s._check_torch("Engine", py) == []
    torch_says(monkeypatch, torch="2.11.0+rocm10.0.0", cuda=True, hip=True, name="AMD Radeon(TM) Graphics")
    (problem,) = s._check_torch("Engine", py)
    assert "AMD Radeon(TM) Graphics, not AMD Radeon RX 9060 XT" in problem


@pytest.mark.parametrize(
    ("plat", "backend", "excluded"),
    [("windows", "rocm", True), ("windows", "cuda", False), ("windows", "cpu", False), ("linux", "rocm", False)],
)
def test_applio_leaves_nvidia_libraries_out_without_an_nvidia_gpu(tmp_path, monkeypatch, plat, backend, excluded):
    s = make(tmp_path / "data", plat=plat, gpu=setup.Gpu(backend, arch="gfx1200" if plat == "windows" else ""))
    commands = []
    monkeypatch.setattr(s, "must", lambda command, *args, **kw: commands.append(command))
    s._applio_install(tmp_path / "python", [])
    (command,) = commands
    assert ("--excludes" in command) == excluded
    assert (setup.ONNXRUNTIME in command) == excluded
    if excluded:
        listed = (
            Path(url2pathname(urlparse(command[command.index("--excludes") + 1]).path))
            .read_text(encoding="utf-8")
            .split()
        )
        assert "onnxruntime-gpu" in listed
        assert all(name == "onnxruntime-gpu" or name.startswith("nvidia-") for name in listed)


def test_windows_rocm_torch_args_and_runtime_toml(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "location_file", lambda _plat: tmp_path / "location.toml")
    win = make(tmp_path / "win", plat="windows")
    win.gpu = setup.Gpu("rocm", "AMD Radeon RX 9060 XT", 15.9, "amd", "gfx1200")
    win_args = win._torch_args()
    assert f"torch[device-gfx1200]=={setup.TORCH_VERSION}+{setup.TORCH_ROCM_WINDOWS_BUILD}" in win_args
    assert f"torchaudio=={setup.TORCH_VERSION}+{setup.TORCH_ROCM_WINDOWS_BUILD}" in win_args
    assert setup.TORCH_ROCM_WINDOWS_INDEX in win_args

    win.engine_python().parent.mkdir(parents=True, exist_ok=True)
    win.engine_python().write_bytes(b"")
    win.write_runtime_toml()
    assert setup.recorded_gpu(win.data_dir) == win.gpu

    lin = make(tmp_path / "lin", plat="linux")
    lin.gpu = setup.Gpu("rocm", "AMD Radeon RX 9070 XT", 16.0, "amd")
    lin_args = lin._torch_args()
    assert setup.TORCH_ROCM_INDEX in lin_args
    assert setup.TORCH_ROCM_WINDOWS_INDEX not in lin_args


def test_nvidia_comes_before_an_intel_arc_igpu(tmp_path, monkeypatch):
    monkeypatch.setattr(setup._pathcheck(), "program", lambda name: Path(name) if name == "nvidia-smi" else None)
    monkeypatch.setattr(
        setup.Setup, "read", lambda self, command, cwd=None: "NVIDIA GeForce RTX 4060 Laptop GPU, 8188\n"
    )
    monkeypatch.setattr(
        setup, "windows_adapters", lambda: [setup.Adapter("8086", "7d55", "Intel(R) Arc(TM) Graphics", 0.1)]
    )
    s = make(tmp_path / "data", plat="windows")
    assert s._detect_gpu().backend == "cuda"


@pytest.mark.parametrize(
    ("adapters", "expected"),
    [
        (
            [
                setup.Adapter("8086", "4680", "Intel(R) UHD Graphics 770", 0.1),
                setup.Adapter("8086", "56a0", "Intel(R) Arc(TM) A770 Graphics", 16.0),
            ],
            setup.Gpu("xpu", "Intel(R) Arc(TM) A770 Graphics", 16.0, "intel"),
        ),
        (
            [setup.Adapter("8086", "7d55", "Intel(R) Arc(TM) Graphics", None)],
            setup.Gpu("xpu", "Intel(R) Arc(TM) Graphics", 0.0, "intel"),
        ),
        ([setup.Adapter("8086", "9a49", "Intel(R) Iris(R) Xe Graphics", 0.1)], setup.Gpu("cpu")),
        (
            [
                setup.Adapter("8086", "7d55", "Intel(R) Arc(TM) Graphics", 0.1),
                setup.Adapter("1002", "744c", "AMD Radeon RX 7900 XTX", 24.0),
            ],
            setup.Gpu("rocm", "AMD Radeon RX 7900 XTX", 24.0, "amd", "gfx1100"),
        ),
    ],
)
def test_windows_detection_order_and_intel_arc_only(tmp_path, monkeypatch, adapters, expected):
    monkeypatch.setattr(setup.shutil, "which", lambda name: None)
    monkeypatch.setattr(setup, "windows_adapters", lambda: adapters)
    assert make(tmp_path / "data", plat="windows")._detect_gpu() == expected


def fake_drm(tmp_path, monkeypatch, cards):
    """``cards``: (vendor, driver, lspci name) per card; amdgpu cards also state their VRAM."""
    drm = tmp_path / "drm"
    names = {}
    for index, (vendor, driver, name) in enumerate(cards):
        dev = drm / f"card{index}" / "device"
        dev.mkdir(parents=True)
        (dev / "vendor").write_text(f"{vendor}\n")
        (tmp_path / "drivers" / driver).mkdir(parents=True, exist_ok=True)
        (dev / "driver").symlink_to(tmp_path / "drivers" / driver)
        if driver == "amdgpu":
            (dev / "mem_info_vram_total").write_text(str(16 * 2**30))
        names[dev] = name
    monkeypatch.setattr(setup, "DRM", drm)
    monkeypatch.setattr(setup, "pci_name", lambda dev: names[dev])
    monkeypatch.setattr(setup, "amd_gpu_name", lambda dev: f"AMD {names[dev]}")
    monkeypatch.setattr(setup.shutil, "which", lambda name: None)


@pytest.mark.parametrize(
    ("cards", "expected"),
    [
        ([("0x8086", "i915", "Arc A770")], setup.Gpu("xpu", "Intel Arc A770", 0.0, "intel")),
        ([("0x8086", "xe", "Intel Arc Graphics")], setup.Gpu("xpu", "Intel Arc Graphics", 0.0, "intel")),
        ([("0x8086", "i915", "Iris Xe Graphics")], setup.Gpu("cpu")),
        ([("0x8086", "vfio-pci", "Arc A770")], setup.Gpu("cpu")),
        (
            [("0x8086", "i915", "Arc A770"), ("0x1002", "amdgpu", "Radeon RX 7800 XT")],
            setup.Gpu("rocm", "AMD Radeon RX 7800 XT", 16.0, "amd"),
        ),
    ],
)
def test_linux_detection_finds_intel_arc_in_sysfs(tmp_path, monkeypatch, cards, expected):
    fake_drm(tmp_path, monkeypatch, cards)
    assert make(tmp_path / "data")._detect_gpu() == expected


def test_the_intel_name_comes_from_the_brackets_lspci_gives(tmp_path, monkeypatch):
    out = '00:02.0 "VGA compatible controller" "Intel Corporation" "Meteor Lake-P [Intel Arc Graphics]" -r08\n'
    monkeypatch.setattr(setup.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout=out))
    assert setup.pci_name(tmp_path) == "Intel Arc Graphics"


def test_a_missing_level_zero_driver_names_the_package(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(setup, "LEVEL_ZERO_DIRS", (str(tmp_path / "lib"),))
    monkeypatch.setattr(setup.shutil, "which", lambda name: name if name == "apt-get" else None)
    s = make(tmp_path / "data")
    monkeypatch.setattr(s, "_choose_gpu", lambda: (setup.Gpu("xpu", "Intel Arc A770", 0.0, "intel"), False))
    s.detect()
    assert "Install libze-intel-gpu1" in capsys.readouterr().out
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "libze_intel_gpu.so.1").write_bytes(b"")
    s.detect()
    assert "Level Zero" not in capsys.readouterr().out


def test_intel_installs_the_xpu_build_for_applio_too(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "lock_stamp", lambda env: "lock")
    s = make(tmp_path / "data", plat="windows", gpu=setup.Gpu("xpu", "Intel(R) Arc(TM) B580 Graphics", 12.0, "intel"))
    assert setup.TORCH_XPU_INDEX in s._torch_args()
    commands = []
    monkeypatch.setattr(s, "must", lambda command, *args, **kw: commands.append(command))
    s._applio_install(tmp_path / "python", [])
    assert setup.TORCH_XPU_INDEX in commands[0]
    assert s._stamp_value("abc") == "abc xpu windows"


def test_an_intel_gpu_torch_cannot_use_falls_back_to_the_cpu(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(setup, "lock_stamp", lambda env: "lock")
    s = make(tmp_path / "data", gpu=setup.Gpu("xpu", "Intel Arc A770", 0.0, "intel"))
    s.engine_python().parent.mkdir(parents=True)
    s.engine_python().write_bytes(b"")
    stamps = []
    monkeypatch.setattr(s, "_venv_step", lambda label, venv, version, stamp, install, cwd: stamps.append(stamp))
    monkeypatch.setattr(s, "nltk_data", lambda: None)
    torch_says(monkeypatch, torch="2.11.0+xpu")
    s.engine_env()
    assert s.gpu == setup.Gpu("cpu")
    assert [" xpu linux " in stamps[0], " cpu linux " in stamps[1]] == [True, True]
    assert "set up for the CPU instead" in capsys.readouterr().out


@pytest.mark.parametrize("from_windows", [0.0, 2.0])
def test_an_intel_gpu_gets_its_memory_from_torch(tmp_path, monkeypatch, from_windows):
    s = make(tmp_path / "data", gpu=setup.Gpu("xpu", "Intel Arc Graphics", from_windows, "intel"))
    s.engine_python().parent.mkdir(parents=True)
    s.engine_python().write_bytes(b"")
    monkeypatch.setattr(s, "_venv_step", lambda *args: None)
    monkeypatch.setattr(s, "nltk_data", lambda: None)
    torch_says(monkeypatch, torch="2.11.0+xpu", xpu=True, name="Intel(R) Arc(TM) Graphics", memory_gb=17.84)
    s.engine_env()
    assert (s.gpu.backend, s.gpu.vram_gb) == ("xpu", 17.8)


@pytest.mark.parametrize(
    ("backend", "info", "fine"),
    [
        ("cuda", {"cuda": True, "name": "NVIDIA GeForce RTX 4070"}, True),
        ("cuda", {}, False),
        ("rocm", {"cuda": True, "hip": False, "name": "AMD Radeon RX 7800 XT"}, False),
        ("rocm", {"cuda": True, "hip": True, "name": "AMD Radeon RX 7800 XT"}, True),
        ("xpu", {"xpu": True, "name": "Intel(R) Arc(TM) B580 Graphics"}, True),
        ("xpu", {}, False),
        ("mps", {"mps": True}, True),
        ("cpu", {}, True),
    ],
)
def test_the_torch_check_follows_the_backend(tmp_path, monkeypatch, backend, info, fine):
    s = make(tmp_path / "data", gpu=setup.Gpu(backend))
    py = tmp_path / "python"
    py.write_bytes(b"")
    torch_says(monkeypatch, **info)
    assert (s._check_torch("Engine", py) == []) == fine


@pytest.mark.parametrize(
    ("registry", "torch_name", "fine"),
    [
        ("Intel(R) Arc(TM) A770 Graphics", "Intel Arc A770 Graphics", True),
        ("AMD Radeon RX 9070 XT", "AMD Radeon RX 9070 XT", True),
        ("AMD Radeon RX 9070 XT", "AMD Radeon(TM) Graphics", False),
    ],
)
def test_windows_takes_the_gpu_names_without_their_marks(tmp_path, monkeypatch, registry, torch_name, fine):
    s = make(tmp_path / "data", plat="windows", gpu=setup.Gpu("xpu", registry, 16.0, "intel"))
    py = tmp_path / "python"
    py.write_bytes(b"")
    torch_says(monkeypatch, xpu=True, name=torch_name)
    assert (s._check_torch("Engine", py) == []) == fine


def test_backend_flag_excludes_cpu_and_gpu():
    for other in ("--cpu", "--gpu"):
        with pytest.raises(SystemExit):
            setup.parse_args(["--backend", "xpu", other])


@pytest.mark.parametrize(
    ("backend", "expected"),
    [
        ("xpu", setup.Gpu("xpu", vendor="intel")),
        ("cuda", setup.Gpu("cuda", "GeForce GTX 1650", 4.0, "nvidia")),
        ("rocm", setup.Gpu("rocm", vendor="amd")),
        ("cpu", setup.Gpu("cpu")),
    ],
)
def test_backend_flag_sets_up_that_build_whatever_is_found(tmp_path, nvidia, backend, expected):
    s = make(tmp_path / "data", force_backend=backend)
    write_runtime(s, "cuda")
    s.detect()
    assert s.gpu == expected


def test_backend_rocm_on_windows_keeps_the_gfx_target_of_a_known_card(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(setup.shutil, "which", lambda name: None)
    card = setup.Adapter("1002", "7550", "AMD Radeon RX 9070 XT", 16.0)
    monkeypatch.setattr(setup, "windows_adapters", lambda: [card])
    s = make(tmp_path / "data", plat="windows", force_backend="rocm")
    s.detect()
    assert s.gpu.arch == "gfx1201"
    card.device = "75ff"
    s.detect()
    out = capsys.readouterr().out
    assert s.gpu == setup.Gpu("rocm", vendor="amd")
    assert "every AMD target" in out


def test_backend_xpu_keeps_the_xpu_build_without_an_intel_gpu(tmp_path, monkeypatch, capsys):
    s = make(tmp_path / "data", gpu=setup.Gpu("xpu", vendor="intel"), force_backend="xpu")
    s.engine_python().parent.mkdir(parents=True)
    s.engine_python().write_bytes(b"")
    monkeypatch.setattr(s, "_venv_step", lambda *args: None)
    monkeypatch.setattr(s, "nltk_data", lambda: None)
    torch_says(monkeypatch, torch="2.11.0+xpu")
    s.engine_env()
    assert s.gpu.backend == "xpu"
    assert "keeps its XPU build" in capsys.readouterr().out


def test_backend_flag_for_a_gpu_is_refused_on_a_mac(monkeypatch):
    monkeypatch.setattr(setup, "host_platform", lambda: "macos")
    with pytest.raises(setup.SetupError):
        setup.build_setup(setup.parse_args(["--backend", "cuda"]))


@pytest.mark.parametrize(
    ("xpu", "env", "picked"),
    [(True, None, True), (True, "cpu", False), (True, "CPU", False), (True, "xpu", True), (False, None, False)],
)
def test_applio_takes_the_intel_gpu_unless_told_to_use_the_cpu(monkeypatch, xpu, env, picked):
    if env is None:
        monkeypatch.delenv("MIMVOX_RVC_DEVICE", raising=False)
    else:
        monkeypatch.setenv("MIMVOX_RVC_DEVICE", env)
    text = (setup.APPLIO_SOURCE / "rvc/configs/config.py").read_text(encoding="utf-8")
    function = next(
        node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef) and node.name == "xpu_available"
    )
    torch = SimpleNamespace(xpu=SimpleNamespace(is_available=lambda: xpu))
    scope = {"os": os, "torch": torch}
    exec(ast.unparse(function), scope)
    assert scope["xpu_available"]() is picked
    del torch.xpu
    assert scope["xpu_available"]() is False


def test_runtime_toml_says_when_pytorch_could_not_use_the_intel_gpu(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "lock_stamp", lambda env: "lock")
    s = make(tmp_path / "data", gpu=setup.Gpu("xpu", "Intel Arc A770", 0.0, "intel"))
    s.engine_python().parent.mkdir(parents=True)
    s.engine_python().write_bytes(b"")
    monkeypatch.setattr(s, "_venv_step", lambda *args: None)
    monkeypatch.setattr(s, "nltk_data", lambda: None)
    torch_says(monkeypatch, torch="2.11.0+xpu")
    s.engine_env()
    s.write_runtime_toml()
    device = s.runtime_toml.read_text(encoding="utf-8").split("[device]")[1].split("[setup]")[0]
    assert 'backend = "cpu"' in device
    assert 'cpu_fallback = ["all"]' in device
    assert setup.recorded_gpu(s.data_dir) is None


def test_runtime_toml_has_no_cpu_fallback_when_everything_uses_the_gpu(tmp_path):
    s = make(tmp_path / "data", gpu=setup.Gpu("xpu", "Intel Arc A770", 16.0, "intel"))
    s.engine_python().parent.mkdir(parents=True)
    s.engine_python().write_bytes(b"")
    s.write_runtime_toml()
    assert "cpu_fallback" not in s.runtime_toml.read_text(encoding="utf-8")


def test_omnivoice_revision_is_pinned_and_matches_weights_manifest():
    rev = setup.OMNIVOICE_REVISION
    assert len(rev) == 40 and all(c in "0123456789abcdef" for c in rev)
    weights = json.loads((TOOLS.parents[1] / "crates/desktop/appstore/weights.json").read_text(encoding="utf-8"))
    omnivoice_urls = [f["url"] for f in weights["files"] if f["component"] == "omnivoice"]
    assert omnivoice_urls
    assert all(f"/resolve/{rev}/" in url for url in omnivoice_urls)
