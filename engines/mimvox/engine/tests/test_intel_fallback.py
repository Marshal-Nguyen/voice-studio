import asyncio
from types import SimpleNamespace

import numpy as np
import pytest
from mimvox_engine import gpu_fallback, rvc, server, speech, worker_kit
from mimvox_engine.backends import clone, holos, omnivoice
from mimvox_engine.training import handlers
from mimvox_engine.workerproc import WorkerDied, WorkerError

XPU = {"device": {"backend": "xpu", "vendor": "intel", "name": "Intel Arc A770", "vram_gb": 16.0}}
DEVICE_LOST = "RuntimeError: level_zero backend failed with error: 20 (UR_RESULT_ERROR_DEVICE_LOST)"


@pytest.fixture
def events():
    """The session starts on the Intel GPU; what the engine tells the app is collected."""
    sent = []
    gpu_fallback.configure(XPU, lambda event, data: sent.append((event, data)))
    yield sent
    gpu_fallback.configure({}, None)


@pytest.mark.parametrize(
    ("text", "device"),
    [
        (DEVICE_LOST, True),
        ("NotImplementedError: Could not run 'aten::_fft_r2c' with arguments from the 'XPU' backend.", True),
        ("RuntimeError: Required aspect fp64 is not supported on the device", True),
        ("RuntimeError: Native API failed. Native API returns: -5 (PI_ERROR_OUT_OF_RESOURCES)", True),
        ("torch.OutOfMemoryError: XPU out of memory. Tried to allocate 2.00 GiB", False),
        ("RuntimeError: UR_RESULT_ERROR_OUT_OF_DEVICE_MEMORY", False),
        ("CUDA error: an illegal memory access was encountered", False),
        ("FileNotFoundError: no such file: clip.wav", False),
    ],
)
def test_an_intel_gpu_failing_is_told_from_other_errors(text, device):
    assert worker_kit.is_device_error(RuntimeError(text)) is device


class Torch:
    """Just what ``probe_device`` compares with, over numpy arrays."""

    isfinite = staticmethod(np.isfinite)
    allclose = staticmethod(np.allclose)


def ops_giving(gpu):
    def ops(torch, device):
        cpu = [("conv1d", np.ones((1, 4, 64))), ("stft", np.arange(6.0).reshape(2, 3))]
        return cpu if device == "cpu" else gpu(cpu)

    return ops


def test_the_probe_passes_when_the_gpu_gives_the_processors_results():
    assert worker_kit.probe_device(Torch, "xpu:0", ops_giving(lambda cpu: [(n, a * 1.001) for n, a in cpu])) is None


def _nan(cpu):
    (name, a), rest = cpu[0], cpu[1:]
    a = a.copy()
    a[0, 0, 0] = np.nan
    return [(name, a), *rest]


def _off(cpu):
    return [cpu[0], ("stft", cpu[1][1][1] * 2)]


def _raises(cpu):
    raise RuntimeError(DEVICE_LOST)


@pytest.mark.parametrize(
    ("gpu", "problem"),
    [
        (_nan, "conv1d: not a finite number"),
        (_off, "stft: shape (3,) instead of (2, 3)"),
        (lambda cpu: [cpu[0], ("stft", cpu[1][1] + 1.0)], "stft: differs from the processor's result"),
        (lambda cpu: cpu[:1], "the probe returned other results"),
        (_raises, f"RuntimeError: {DEVICE_LOST}"),
    ],
)
def test_the_probe_fails_on_a_wrong_result_or_any_exception(gpu, problem):
    assert worker_kit.probe_device(Torch, "xpu:0", ops_giving(gpu)) == problem


def test_runtime_toml_parts_are_on_the_processor_from_the_start():
    gpu_fallback.configure({"device": {"backend": "cpu", "cpu_fallback": ["all"]}}, None)
    try:
        assert gpu_fallback.parts() == ["all"]
        assert gpu_fallback.on_cpu("speech") and gpu_fallback.on_cpu("voice_training")
        assert not gpu_fallback.on_xpu("speech")
    finally:
        gpu_fallback.configure({}, None)


def test_a_part_moves_to_the_processor_once_and_the_app_is_told(events):
    assert gpu_fallback.on_xpu("voice_training")
    gpu_fallback.fall_back("voice_training", DEVICE_LOST)
    gpu_fallback.fall_back("voice_training", DEVICE_LOST)
    gpu_fallback.fall_back("speech", DEVICE_LOST)
    assert events == [
        ("device.cpu_fallback", {"parts": ["voice_training"]}),
        ("device.cpu_fallback", {"parts": ["voice_training", "speech"]}),
    ]
    assert not gpu_fallback.on_xpu("voice_training")


def test_hello_names_the_parts_on_the_processor(events, monkeypatch, tmp_path):
    for name, value in (
        ("_zero_shot_vc", False),
        ("speech_models", []),
        ("_components", []),
        ("_models", {}),
        ("speech_languages", []),
    ):
        monkeypatch.setattr(server, name, lambda *args, v=value, **kw: v)
    ctx = SimpleNamespace(device={"backend": "xpu", "name": "Intel Arc A770", "vram_gb": 16.0}, data_dir=tmp_path)
    assert server.hello_info(ctx)["device"]["cpu_fallback"] == []
    gpu_fallback.fall_back("speech", DEVICE_LOST)
    assert server.hello_info(ctx)["device"] == {**ctx.device, "cpu_fallback": ["speech"]}


class RvcClient:
    """The RVC worker: ``probe`` and ``convert`` answer from ``answers`` while it runs on the Intel GPU."""

    def __init__(self, probe=None, convert=None):
        self.env, self.calls, self.stops = {}, [], 0
        self.answers = {"probe": probe or {"device": "xpu:0", "problem": None}, "convert": convert}
        self.last_error = None

    def on_cpu(self):
        return self.env.get(rvc.DEVICE_ENV) == "cpu"

    async def call(self, op, params=None, **limits):
        self.calls.append((op, "cpu" if self.on_cpu() else "xpu"))
        answer = self.answers.get(op)
        if isinstance(answer, Exception) and not self.on_cpu():
            raise answer
        if op == "probe" and not self.on_cpu():
            return answer
        return {"elapsed": 1.0}

    async def stop(self):
        self.stops += 1


def _rvc(client):
    worker = rvc.RvcWorker.__new__(rvc.RvcWorker)
    worker.client, worker.loaded_model, worker.checked = client, None, False
    return worker


def test_rvc_stays_on_an_intel_gpu_that_passes_the_probe(events, tmp_path):
    client = RvcClient()
    worker = _rvc(client)
    asyncio.run(worker.convert("in.wav", "out.wav", str(tmp_path / "m.pth"), "", 1.0))
    asyncio.run(worker.convert("in.wav", "out.wav", str(tmp_path / "m.pth"), "", 1.0))
    assert client.calls == [("probe", "xpu"), ("convert", "xpu"), ("convert", "xpu")]
    assert events == [] and not client.on_cpu()


@pytest.mark.parametrize(
    "probe",
    [
        {"device": "xpu:0", "problem": "gru: differs from the processor's result"},
        {"device": "cpu", "problem": None},
        WorkerError("internal", DEVICE_LOST),
        WorkerDied("the rvc worker exited (code -11)"),
    ],
)
def test_rvc_moves_to_the_processor_when_the_probe_fails(events, probe, tmp_path):
    client = RvcClient(probe=probe)
    worker = _rvc(client)
    asyncio.run(worker.convert("in.wav", "out.wav", str(tmp_path / "m.pth"), "", 1.0))
    assert client.calls == [("probe", "xpu"), ("convert", "cpu")]
    assert client.on_cpu() and client.stops == 1
    assert events == [("device.cpu_fallback", {"parts": ["voice_training"]})]


def test_a_conversion_the_intel_gpu_fails_is_done_again_on_the_processor(events, tmp_path):
    client = RvcClient(convert=WorkerError("internal", DEVICE_LOST))
    worker = _rvc(client)
    elapsed = asyncio.run(worker.convert("in.wav", "out.wav", str(tmp_path / "m.pth"), "", 1.0))
    assert elapsed == 1.0
    assert client.calls == [("probe", "xpu"), ("convert", "xpu"), ("convert", "cpu")]
    assert gpu_fallback.parts() == ["voice_training"]


class DiesOnce(RvcClient):
    """The worker dies in its first conversion; the probes after it answer ``probes`` in turn."""

    def __init__(self, probes):
        super().__init__()
        self.died, self.probes = False, list(probes)

    async def call(self, op, params=None, **limits):
        if op == "convert" and not self.died:
            self.calls.append((op, "xpu"))
            self.died = True
            raise WorkerDied("the rvc worker exited (code -1073741819)")
        if op == "probe" and self.died:
            self.answers["probe"] = self.probes.pop(0)
        return await super().call(op, params, **limits)


def test_a_worker_that_died_stays_on_the_intel_gpu_that_still_passes_the_probe(events, tmp_path):
    client = DiesOnce([{"device": "xpu:0", "problem": None}])
    asyncio.run(_rvc(client).convert("in.wav", "out.wav", str(tmp_path / "m.pth"), "", 1.0))
    assert client.calls == [("probe", "xpu"), ("convert", "xpu"), ("probe", "xpu"), ("convert", "xpu")]
    assert events == [] and not client.on_cpu()


def test_a_worker_that_died_moves_when_the_probe_fails_after_it(events, tmp_path):
    client = DiesOnce([WorkerError("internal", DEVICE_LOST)])
    asyncio.run(_rvc(client).convert("in.wav", "out.wav", str(tmp_path / "m.pth"), "", 1.0))
    assert client.calls[-1] == ("convert", "cpu")
    assert events == [("device.cpu_fallback", {"parts": ["voice_training"]})]


def test_a_probe_that_timed_out_is_tried_again(events):
    class Slow(RvcClient):
        async def call(self, op, params=None, **limits):
            if op == "probe" and not self.calls:
                self.calls.append((op, "xpu"))
                raise TimeoutError
            return await super().call(op, params, **limits)

    worker = _rvc(Slow())
    with pytest.raises(TimeoutError):
        asyncio.run(worker.check_device())
    assert not worker.checked
    asyncio.run(worker.check_device())
    assert worker.checked


def test_other_conversion_errors_are_not_blamed_on_the_intel_gpu(events, tmp_path):
    client = RvcClient(convert=WorkerError("internal", "ValueError: the model file is broken"))
    with pytest.raises(rvc.RvcError):
        asyncio.run(_rvc(client).convert("in.wav", "out.wav", str(tmp_path / "m.pth"), "", 1.0))
    assert events == [] and not client.on_cpu()


def test_other_graphics_cards_get_no_probe(tmp_path):
    gpu_fallback.configure({"device": {"backend": "cuda"}}, None)
    client = RvcClient(convert=WorkerError("internal", DEVICE_LOST))
    with pytest.raises(rvc.RvcError):
        asyncio.run(_rvc(client).convert("in.wav", "out.wav", str(tmp_path / "m.pth"), "", 1.0))
    assert client.calls == [("convert", "xpu")] and not client.on_cpu()


def test_once_on_the_processor_rvc_starts_there_without_a_probe(events, monkeypatch, tmp_path):
    gpu_fallback.fall_back("voice_training", DEVICE_LOST)
    worker = _rvc(RvcClient())
    monkeypatch.setattr(rvc, "get", lambda runtime: worker)
    asyncio.run(rvc.check_device(XPU))
    assert worker.client.calls == []
    assert rvc.RvcWorker(tmp_path / "python", tmp_path / "applio").client.env[rvc.DEVICE_ENV] == "cpu"


@pytest.mark.parametrize(
    ("lines", "found"),
    [
        (["Starting pitch extraction on xpu:0 using rmvpe...", "Training on an Intel GPU (XPU)."], None),
        ([f"An error occurred extracting file a.wav on xpu:0: {DEVICE_LOST}"], 0),
        (["An error occurred extracting file a.wav on xpu:0: could not read the file"], None),
        (["Traceback (most recent call last):", DEVICE_LOST, "Error: Training worker process failed"], 1),
        (["    loss_disc.backward()", "RuntimeError: could not create a primitive"], 1),
        (["torch.OutOfMemoryError: XPU out of memory. Tried to allocate 1.00 GiB"], None),
        (["UserWarning: oneDNN primitive creation failed for this layout, falling back to the reference one"], None),
        (["[W] SYCL kernel compile failed: falling back to a generic kernel"], None),
    ],
)
def test_applio_output_shows_when_the_intel_gpu_failed(lines, found):
    assert handlers._device_failure(lines) == (None if found is None else lines[found])


@pytest.mark.parametrize(
    "line",
    [
        "torch.OutOfMemoryError: XPU out of memory. Tried to allocate 1.00 GiB",
        "RuntimeError: level_zero backend failed with error: 39 (UR_RESULT_ERROR_OUT_OF_DEVICE_MEMORY)",
    ],
)
def test_a_full_intel_gpu_gets_a_smaller_batch_not_the_processor(line):
    assert handlers._is_oom([line]) and handlers._device_failure([line]) is None


def test_a_training_goes_on_from_its_last_checkpoint(tmp_path, monkeypatch):
    monkeypatch.setattr(handlers, "repair", lambda logdir: 400)
    watch = SimpleNamespace(saved=(10, 400), spe=40)
    assert handlers._resume_point(tmp_path, watch, 0, None) == (10, (10, 400))
    watch = SimpleNamespace(saved=(5, 200), spe=40)
    assert handlers._resume_point(tmp_path, watch, 0, None) == (10, (10, 400))
    monkeypatch.setattr(handlers, "repair", lambda logdir: None)
    assert handlers._resume_point(tmp_path, watch, 7, (7, 280)) == (0, None)


class SpeechClient:
    def __init__(self, device, error):
        self.device, self.error, self.calls, self.stopped = device, error, [], False

    async def call(self, op, params=None, **limits):
        self.calls.append(op)
        if self.device == "xpu":
            raise self.error
        return {"op": op, "device": self.device}

    async def stop(self):
        self.stopped = True


def test_a_speech_model_the_intel_gpu_fails_runs_on_the_processor(events, monkeypatch):
    b = omnivoice.OmniVoiceBackend()
    made = []

    def ensure(runtime):
        if b._client is None:
            b._device = "cpu" if b._cpu or gpu_fallback.on_cpu("speech") else "xpu"
            b._client = SpeechClient(b._device, WorkerError("internal", DEVICE_LOST))
            made.append(b._client)
        return b._client

    monkeypatch.setattr(b, "_ensure_client", ensure)
    monkeypatch.setattr(omnivoice, "installed", lambda runtime: True)
    b._runtime = XPU
    asyncio.run(b.load(XPU))
    gpu, cpu = made
    assert b.status() == "ready" and gpu.stopped and cpu.calls == ["load"] and b._cpu
    assert events == [("device.cpu_fallback", {"parts": ["speech"]})]


def test_other_speech_errors_on_the_intel_gpu_stay_errors(events, monkeypatch):
    b = omnivoice.OmniVoiceBackend()
    client = SpeechClient("xpu", WorkerError("internal", "ValueError: the text is empty"))
    b._client, b._device, b._runtime = client, "xpu", XPU
    with pytest.raises(WorkerError):
        asyncio.run(b._call("synth", {}))
    assert events == [] and not b._cpu


def test_voxcpm_moves_to_the_processor_when_the_intel_gpu_fails(events, monkeypatch):
    b = clone.VOXCPM
    monkeypatch.setattr(b, "_client", None)
    monkeypatch.setattr(b, "_cpu", False)
    monkeypatch.setattr(b, "_runtime", XPU)
    made = []

    def ensure():
        if b._client is None:
            b._client = SpeechClient(b._device(), WorkerError("internal", DEVICE_LOST))
            b._client_device = b._device()
            made.append(b._client)
        return b._client

    monkeypatch.setattr(b, "_ensure_client", ensure)
    assert asyncio.run(b._call("synth", {}))["device"] == "cpu"
    assert [c.device for c in made] == ["xpu", "cpu"] and gpu_fallback.parts() == ["speech"]


def test_holos_on_an_intel_gpu_gets_the_drivers_float64_emulation(events, monkeypatch, tmp_path):
    b = holos.HolosBackend()
    monkeypatch.setattr(holos, "holos_python", lambda runtime: tmp_path / "python")
    monkeypatch.setattr(holos, "holos_model_dir", lambda runtime: tmp_path / "holos")
    client = b._ensure_client(XPU)
    assert b._device == "xpu" and client.env["IGC_EnableDPEmulation"] == "1"
    assert client.env["OverrideDefaultFP64Settings"] == "1"
    gpu_fallback.fall_back("speech", DEVICE_LOST)
    b._client = None
    client = b._ensure_client(XPU)
    assert b._device == "cpu" and "IGC_EnableDPEmulation" not in client.env


class SpeechWorkerClient:
    """The speech worker: every op on the GPU fails with ``error``; on the processor it works."""

    def __init__(self, error):
        self.error, self.calls, self.stops = error, [], 0

    async def call(self, op, params, cb=None, timeout=None, start=True):
        on_gpu = bool(params.get("allow_cuda") or params.get("gpu"))
        self.calls.append((op, on_gpu))
        if on_gpu:
            raise self.error
        return {"device": "cpu"}

    async def stop(self):
        self.stops += 1


def _speech(error):
    worker = speech.SpeechWorker.__new__(speech.SpeechWorker)
    worker.allow_cuda, worker.client = True, SpeechWorkerClient(error)
    return worker


def test_whisper_and_the_rest_move_to_the_processor_when_the_intel_gpu_fails(events):
    worker = _speech(WorkerError("internal", DEVICE_LOST))
    assert asyncio.run(worker.request("transcribe", {"audio": "a.npy"})) == {"device": "cpu"}
    asyncio.run(worker.request("denoise", {"audio": "a.wav", "gpu": "xpu"}))
    assert worker.client.calls == [("transcribe", True), ("transcribe", False), ("denoise", False)]
    assert worker.client.stops == 1
    assert events == [("device.cpu_fallback", {"parts": ["speech"]})]


def test_other_speech_errors_stay_errors(events):
    worker = _speech(WorkerError("internal", "ValueError: the audio is empty"))
    with pytest.raises(speech.SpeechError):
        asyncio.run(worker.request("transcribe", {"audio": "a.npy"}))
    assert events == [] and worker.client.stops == 0


def test_speech_on_other_graphics_cards_never_falls_back():
    gpu_fallback.configure({"device": {"backend": "cuda"}}, None)
    worker = _speech(WorkerError("internal", DEVICE_LOST))
    try:
        with pytest.raises(speech.SpeechError):
            asyncio.run(worker.request("transcribe", {"audio": "a"}))
    finally:
        gpu_fallback.configure({}, None)
    assert worker.client.calls == [("transcribe", True)]
