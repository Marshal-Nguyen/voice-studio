import io
import json
import sys
from types import SimpleNamespace

import pytest
from mimvox_engine import worker_kit


class Api:
    """``torch.cuda`` or ``torch.xpu`` with a card of 12 GiB, 8 of them free."""

    def __init__(self, available):
        self.available, self.fraction, self.emptied = available, None, 0

    def is_available(self):
        return self.available

    def is_initialized(self):
        return self.available

    def mem_get_info(self):
        return 8 * 2**30, 12 * 2**30

    def memory_reserved(self):
        return 1 * 2**30

    def set_per_process_memory_fraction(self, fraction):
        self.fraction = fraction

    def empty_cache(self):
        self.emptied += 1


def fake_torch(kind):
    """A torch build for ``kind``: cuda (NVIDIA or ROCm), xpu, mps or cpu."""
    torch = SimpleNamespace(
        cuda=Api(kind == "cuda"),
        backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: kind == "mps")),
    )
    if kind != "mps":
        torch.xpu = Api(kind == "xpu")
    return torch


@pytest.mark.parametrize(
    ("backend", "device"),
    [
        ("cuda", "cuda"),
        ("rocm", "cuda"),
        ("xpu", "xpu"),
        ("mps", "mps"),
        ("cpu", "cpu"),
        ("ROCm", "cuda"),
        (None, "cpu"),
    ],
)
def test_the_torch_device_of_each_backend(backend, device):
    assert worker_kit.torch_device(backend) == device


@pytest.mark.parametrize(("kind", "api"), [("cuda", "cuda"), ("xpu", "xpu"), ("mps", None), ("cpu", None)])
def test_accel_is_the_api_of_the_card_this_torch_has(kind, api):
    torch = fake_torch(kind)
    assert worker_kit.accel(torch) is (getattr(torch, api) if api else None)
    assert worker_kit.gpu_device(torch) == api


@pytest.mark.parametrize(
    ("kind", "want", "device"),
    [
        ("cuda", "cuda", "cuda"),
        ("cuda", "rocm", "cuda"),
        ("cuda", "xpu", "cpu"),
        ("xpu", "xpu", "xpu"),
        ("xpu", "cuda", "cpu"),
        ("mps", "mps", "mps"),
        ("mps", "cuda", "cpu"),
        ("cpu", "cuda", "cpu"),
        ("cpu", "mps", "cpu"),
        ("cuda", "cpu", "cpu"),
    ],
)
def test_a_worker_uses_the_device_asked_for_only_when_torch_has_it(kind, want, device):
    assert worker_kit.pick_device(fake_torch(kind), want) == device


def test_a_torch_without_xpu_still_finds_cuda():
    torch = fake_torch("cuda")
    del torch.xpu
    assert worker_kit.gpu_device(torch) == "cuda"


@pytest.mark.parametrize("kind", ["cuda", "xpu"])
def test_the_fence_and_the_cache_release_use_the_card_of_this_torch(monkeypatch, kind):
    torch = fake_torch(kind)
    monkeypatch.setitem(sys.modules, "torch", torch)
    assert worker_kit.gpu_fence(start=True) == 9.0
    api = getattr(torch, kind)
    assert api.fraction == 0.75
    worker_kit.gpu_release_cache()
    assert api.emptied == 1


@pytest.mark.parametrize("kind", ["mps", "cpu"])
def test_no_fence_without_a_card(monkeypatch, kind):
    monkeypatch.setitem(sys.modules, "torch", fake_torch(kind))
    assert worker_kit.gpu_fence(start=True) is None
    worker_kit.gpu_release_cache()


@pytest.mark.parametrize(
    "text",
    [
        "CUDA out of memory. Tried to allocate 20.00 MiB",
        "HIP out of memory. Tried to allocate 2.00 GiB",
        "XPU out of memory. Tried to allocate 1.50 GiB",
        "MPS backend out of memory",
        "CUBLAS_STATUS_ALLOC_FAILED when calling cublasCreate(handle)",
    ],
)
def test_out_of_graphics_memory_on_every_backend(text):
    assert worker_kit.is_vram_error(RuntimeError(text))


def torch_with_miopen(hip):
    return SimpleNamespace(
        version=SimpleNamespace(hip=hip),
        backends=SimpleNamespace(cudnn=SimpleNamespace(enabled=True)),
        cuda=Api(available=False),
    )


@pytest.mark.parametrize(
    ("platform", "hip", "enabled"),
    [("win32", "7.15", False), ("linux", "7.15", True), ("win32", None, True)],
)
def test_miopen_is_off_only_on_windows_rocm(monkeypatch, platform, hip, enabled):
    torch = torch_with_miopen(hip)
    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setitem(sys.modules, "torch", torch)
    worker_kit.disable_windows_miopen()
    assert torch.backends.cudnn.enabled is enabled


def test_every_op_turns_miopen_off_on_windows_rocm(monkeypatch):
    torch = torch_with_miopen("7.15")
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setitem(sys.modules, "torch", torch)
    worker_kit.gpu_fence()
    assert torch.backends.cudnn.enabled is False


def test_other_errors_are_not_out_of_graphics_memory():
    assert not worker_kit.is_vram_error(RuntimeError("Expected all tensors to be on the same device"))


class WinError(OSError):
    winerror = 1450


@pytest.mark.parametrize(
    ("platform", "exc", "commit"),
    [
        ("win32", OSError("The paging file is too small for this operation to complete. (os error 1455)"), True),
        ("win32", WinError("Not enough memory resources are available to complete this operation"), True),
        ("win32", OSError("The system cannot find the file specified. (os error 2)"), False),
        ("linux", OSError("Exec format error (os error 8)"), False),
        ("win32", RuntimeError("(os error 1455)"), False),
    ],
)
def test_a_windows_commit_shortage_is_told_apart(monkeypatch, platform, exc, commit):
    monkeypatch.setattr(sys, "platform", platform)
    assert worker_kit.is_commit_error(exc) is commit


def test_an_op_that_runs_out_of_commit_answers_no_memory(monkeypatch):
    def load(req):
        raise OSError("The paging file is too small for this operation to complete. (os error 1455)")

    monkeypatch.setattr(sys, "platform", "win32")
    sent = io.StringIO()
    worker_kit.Worker("speech", io.StringIO(), sent, {"load": load})._run_op({"id": 1, "op": "load"})
    reply = json.loads(sent.getvalue())
    assert (reply["code"], reply["reason"]) == ("no_memory", "no_ram")
