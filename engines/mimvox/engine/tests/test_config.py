import subprocess

import pytest
from mimvox_engine import config, server, workerproc

AMD = {"device": {"backend": "cuda", "vendor": "amd"}}
ROCM = {"device": {"backend": "rocm", "vendor": "amd"}}
NVIDIA = {"device": {"backend": "cuda", "vendor": "nvidia"}}
INTEL = {"device": {"backend": "xpu", "vendor": "intel"}}
AMD_ON_CPU = {"device": {"backend": "cpu", "vendor": "amd"}}


@pytest.mark.parametrize(
    ("device", "backend"),
    [
        ({"backend": "cuda", "vendor": "nvidia"}, "cuda"),
        ({"backend": "cuda"}, "cuda"),
        ({"backend": "cuda", "vendor": "amd"}, "rocm"),
        ({"backend": "CUDA", "vendor": "AMD"}, "rocm"),
        ({"backend": "rocm", "vendor": "amd"}, "rocm"),
        ({"backend": "xpu", "vendor": "intel"}, "xpu"),
        ({"backend": "mps", "vendor": "apple"}, "mps"),
        ({"backend": "cpu", "vendor": "amd"}, "cpu"),
        ({}, "cuda"),
    ],
)
def test_the_backend_of_old_and_new_runtime_files(device, backend):
    assert config.backend({"device": device}) == backend


@pytest.mark.parametrize(
    ("runtime", "device", "gpu"),
    [
        (NVIDIA, "cuda", True),
        (AMD, "cuda", True),
        (ROCM, "cuda", True),
        (INTEL, "xpu", True),
        ({"device": {"backend": "mps", "vendor": "apple"}}, "mps", False),
        ({"device": {"backend": "cpu"}}, "cpu", False),
    ],
)
def test_the_torch_device_and_whether_it_is_a_graphics_card(runtime, device, gpu):
    assert config.torch_device(runtime) == device
    assert config.gpu(runtime) is gpu


@pytest.mark.parametrize("runtime", [AMD, ROCM])
def test_an_amd_gpu_skips_miopen_timing(runtime):
    environ = {}
    config.skip_miopen_timing(runtime, environ)
    assert environ == {"MIOPEN_FIND_MODE": "FAST"}


def test_a_find_mode_already_set_is_kept():
    environ = {"MIOPEN_FIND_MODE": "NORMAL"}
    config.skip_miopen_timing(AMD, environ)
    assert environ == {"MIOPEN_FIND_MODE": "NORMAL"}


def _kfd(tmp_path, *versions):
    for i, version in enumerate(versions):
        (tmp_path / str(i)).mkdir()
        (tmp_path / str(i) / "properties").write_text(f"cpu_cores_count 0\ngfx_target_version {version}\n", "ascii")
    return tmp_path


@pytest.mark.parametrize(
    ("versions", "environ", "after"),
    [
        ((0, 100302), {}, {"HSA_OVERRIDE_GFX_VERSION": "10.3.0"}),
        ((0, 100301, 100300), {}, {"HSA_OVERRIDE_GFX_VERSION": "10.3.0"}),
        ((0, 100300), {}, {}),
        ((0, 110000), {}, {}),
        ((0, 100302, 110000), {}, {}),
        ((0, 100302), {"HSA_OVERRIDE_GFX_VERSION": "10.3.1"}, {"HSA_OVERRIDE_GFX_VERSION": "10.3.1"}),
        ((), {}, {}),
    ],
    ids=["RX 6600", "RX 6700 beside RX 6800", "RX 6800", "RX 7900", "RX 6600 beside RX 7900", "set already", "none"],
)
def test_an_rx_6000_card_runs_the_gfx1030_code_on_linux(tmp_path, monkeypatch, versions, environ, after):
    monkeypatch.setattr(config.sys, "platform", "linux")
    config.run_rdna2_as_gfx1030(ROCM, environ, _kfd(tmp_path, *versions))
    assert environ == after


def test_the_rx_6000_override_is_only_for_amd_on_linux(tmp_path, monkeypatch):
    nodes = _kfd(tmp_path, 0, 100302)
    for platform, runtime in (("linux", NVIDIA), ("linux", AMD_ON_CPU), ("win32", ROCM)):
        monkeypatch.setattr(config.sys, "platform", platform)
        environ = {}
        config.run_rdna2_as_gfx1030(runtime, environ, nodes)
        assert environ == {}


def test_other_devices_leave_the_environment_alone():
    for runtime in (NVIDIA, INTEL, AMD_ON_CPU, {}):
        environ = {}
        config.skip_miopen_timing(runtime, environ)
        assert environ == {}


@pytest.mark.parametrize(
    ("device", "info"),
    [
        (
            {"backend": "cuda", "vendor": "amd", "name": "AMD Radeon RX 9070 XT", "vram_gb": 15.93},
            {"backend": "rocm", "vendor": "amd", "name": "AMD Radeon RX 9070 XT", "vram_gb": 15.9},
        ),
        (
            {"backend": "rocm", "vendor": "amd"},
            {"backend": "rocm", "vendor": "amd", "name": "AMD GPU", "vram_gb": 0.0},
        ),
        (
            {"backend": "xpu", "vendor": "intel", "name": "Intel(R) Arc(TM) B580 Graphics", "vram_gb": 11.6},
            {"backend": "xpu", "vendor": "intel", "name": "Intel(R) Arc(TM) B580 Graphics", "vram_gb": 11.6},
        ),
        (
            {"backend": "xpu", "vendor": "intel"},
            {"backend": "xpu", "vendor": "intel", "name": "Intel GPU", "vram_gb": 0.0},
        ),
        (
            {"backend": "mps", "vendor": "apple"},
            {"backend": "mps", "vendor": "apple", "name": "Apple Silicon GPU", "vram_gb": 0.0},
        ),
        ({"backend": "cpu"}, {"backend": "cpu", "name": "CPU", "vram_gb": 0.0}),
    ],
)
def test_hello_names_the_device_of_each_backend(monkeypatch, device, info):
    def no_smi(*_args, **_kwargs):
        raise AssertionError("nvidia-smi asked off the cuda backend")

    monkeypatch.setattr(server.subprocess, "run", no_smi)
    assert server._device_info({"device": device}) == info


def test_hello_reads_an_nvidia_card_from_nvidia_smi(monkeypatch):
    def smi(*args, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout="NVIDIA GeForce RTX 4070, 12282\n")

    monkeypatch.setattr(server.subprocess, "run", smi)
    assert server._device_info({"device": {"backend": "cuda", "vendor": "nvidia"}}) == {
        "backend": "cuda",
        "vendor": "nvidia",
        "name": "NVIDIA GeForce RTX 4070",
        "vram_gb": 12.0,
    }


def test_graphics_memory_figures_come_from_nvidia_smi_only_on_cuda(monkeypatch):
    def smi(*args, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout="2048, 4096\n")

    monkeypatch.setattr(workerproc.subprocess, "run", smi)
    monkeypatch.setattr(workerproc, "NVIDIA", True)
    assert workerproc.gpu_memory() == (2.0, 4.0)
    monkeypatch.setattr(workerproc, "NVIDIA", False)
    assert workerproc.gpu_memory() == (None, None)
