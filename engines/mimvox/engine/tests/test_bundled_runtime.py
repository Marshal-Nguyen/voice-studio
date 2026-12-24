"""The runtime.toml keys of the App Store build, whose programs sit in the read-only app and whose weights in its
container: ``[paths] root``, ``llama``, ``ffmpeg`` and ``<model>_code``."""

import importlib.util
import json
import sys
from pathlib import Path
from typing import ClassVar

from mimvox_engine import config, llama, media, pathcheck
from mimvox_engine.backends import clone

WORKER = Path(clone.__file__).with_name("clone_worker.py")
EXE = ".exe" if sys.platform == "win32" else ""


def clone_worker():
    spec = importlib.util.spec_from_file_location("mimvox_clone_worker_test", WORKER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_runtime_root_is_the_given_root(tmp_path):
    runtime = {"paths": {"root": str(tmp_path / "data" / "runtime"), "applio": str(tmp_path / "elsewhere" / "applio")}}
    assert config.runtime_root(runtime) == tmp_path / "data" / "runtime"


def test_without_a_root_it_is_found_as_before(tmp_path):
    assert config.runtime_root({"paths": {"applio": str(tmp_path / "rt" / "applio")}}) == tmp_path / "rt"
    engine = tmp_path / "rt" / "engine" / ".venv" / "bin" / "python"
    assert config.runtime_root({"python": {"engine": str(engine)}}) == tmp_path / "rt"


def test_llama_server_is_the_given_one(tmp_path):
    given = tmp_path / "app" / "llama" / "llama-server"
    try:
        llama.configure({"paths": {"llama": str(given)}})
        assert llama.server_path(tmp_path / "data") == given
        llama.configure({})
        assert llama.server_path(tmp_path / "data") == tmp_path / "data" / "runtime" / "llama" / f"llama-server{EXE}"
    finally:
        llama.configure({})


def test_ffmpeg_is_the_given_one(tmp_path, monkeypatch):
    folder = tmp_path / "app" / "ffmpeg"
    folder.mkdir(parents=True)
    (folder / f"ffmpeg{EXE}").write_bytes(b"")
    monkeypatch.delenv("MIMVOX_FFMPEG", raising=False)
    try:
        media.configure({"paths": {"ffmpeg": str(folder)}})
        assert media.ffmpeg_path() == folder / f"ffmpeg{EXE}"
    finally:
        media.configure({})


def test_with_a_given_ffmpeg_folder_nothing_else_is_looked_at(tmp_path, monkeypatch):
    monkeypatch.delenv("MIMVOX_FFMPEG", raising=False)
    looked: list[str] = []
    monkeypatch.setattr(pathcheck, "program", looked.append)
    try:
        media.configure({"paths": {"ffmpeg": str(tmp_path / "empty")}})
        assert media.ffprobe_path() is None
        assert looked == []
    finally:
        media.configure({})


def write_code(folder: Path) -> None:
    folder.mkdir(parents=True)
    (folder / "configuration_toy.py").write_text("class ToyConfig:\n    name = 'toy'\n", encoding="utf-8")
    (folder / "modeling_toy.py").write_text(
        "from .configuration_toy import ToyConfig\n\n"
        "class ToyModel:\n"
        "    config_class = ToyConfig\n"
        "    @classmethod\n"
        "    def from_pretrained(cls, path, **kw):\n"
        "        return ('bundled', str(path), kw)\n",
        encoding="utf-8",
    )


class AutoModel:
    calls: ClassVar[list[dict]] = []

    @classmethod
    def from_pretrained(cls, path, **kw):
        cls.calls.append(kw)
        return ("auto", str(path), kw)


def test_a_bundled_model_code_is_loaded_without_remote_code(tmp_path):
    code, weights = tmp_path / "code", tmp_path / "weights"
    write_code(code)
    weights.mkdir()
    (weights / "config.json").write_text(json.dumps({"auto_map": {"AutoModel": "modeling_toy.ToyModel"}}), "utf-8")
    AutoModel.calls = []
    how, path, kw = clone_worker().pretrained(AutoModel, weights, code, dtype="f32")
    assert (how, path) == ("bundled", str(weights))
    assert kw == {"local_files_only": True, "dtype": "f32"}
    assert AutoModel.calls == []


def test_without_bundled_code_the_code_beside_the_weights_is_used(tmp_path):
    AutoModel.calls = []
    how, _path, kw = clone_worker().pretrained(AutoModel, tmp_path, None, dtype="f32")
    assert how == "auto"
    assert kw == {"trust_remote_code": True, "local_files_only": True, "dtype": "f32"}


def test_a_model_with_bundled_code_needs_only_its_weights(tmp_path, monkeypatch):
    weights, code, python = tmp_path / "models" / "zonos", tmp_path / "code", tmp_path / "python"
    weights.mkdir(parents=True)
    code.mkdir()
    python.write_bytes(b"")
    for name in ("model.safetensors", "config.json", clone.STAMP):
        (weights / name).write_bytes(b"")
    runtime = {"python": {"zonos": str(python)}, "paths": {"zonos_model": str(weights)}}
    monkeypatch.setattr(clone.components, "off", lambda _name: False)
    assert not clone.ZONOS.installed(runtime)
    runtime["paths"]["zonos_code"] = str(code)
    assert not clone.ZONOS.installed(runtime)
    (code / "modeling_zonos3.py").write_bytes(b"")
    assert clone.ZONOS.installed(runtime)
    assert clone.ZONOS.code_dir(runtime) == code


def test_only_zonos_has_its_code_elsewhere(tmp_path):
    runtime = {"paths": {"zonos_code": str(tmp_path)}}
    assert clone.ZONOS.code_dir(runtime) == tmp_path
    assert clone.CHATTERBOX.code_dir(runtime) is None
