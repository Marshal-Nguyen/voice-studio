import asyncio
import logging
import os
import sys
import textwrap

import numpy as np
import pytest
import soundfile as sf
from mimvox_engine import aio, backends, book, config, speech, tts
from mimvox_engine.backends import SynthParams, omnivoice
from mimvox_engine.registry import EngineError
from mimvox_engine.workerproc import WorkerClient, WorkerDied, WorkerError

FAKE_WORKER = textwrap.dedent("""
    import json, os, sys, time
    print(json.dumps({"event": "ready"}), flush=True)
    for line in iter(sys.stdin.readline, ""):
        req = json.loads(line)
        if req.get("op") == "quit":
            break
        if req.get("op") == "cancel":
            continue
        if req.get("exit_once") and not os.path.exists(req["exit_once"]):
            open(req["exit_once"], "w").close()
            sys.exit(0)
        for _ in range(req.get("beats", 0)):
            time.sleep(req["every"])
            print(json.dumps({"id": req["id"], "progress": {"alive": True}}), flush=True)
        time.sleep(req.get("sleep", 0))
        print(json.dumps({"id": req["id"], "ok": True, "result": {"op": req["op"]}}), flush=True)
""")


def _run(tmp_path, body):
    script = tmp_path / "fake_worker.py"
    script.write_text(FAKE_WORKER, encoding="utf-8")

    async def main():
        client = WorkerClient("fake", [sys.executable, "-I", str(script)], {}, start_timeout=30.0)
        try:
            return await body(client)
        finally:
            await client.close()

    return asyncio.run(main())


def test_progress_keeps_a_slow_call_alive_past_the_stall_limit(tmp_path):
    async def body(client):
        return await client.call("synth", {"beats": 8, "every": 0.1}, stall=0.5)

    assert _run(tmp_path, body) == {"op": "synth"}


def test_silence_ends_the_call_and_a_new_worker_takes_the_next(tmp_path):
    async def body(client):
        pid = None
        call = asyncio.ensure_future(client.call("synth", {"sleep": 5}, stall=0.3))
        await asyncio.sleep(0.1)
        pid = client.pid
        with pytest.raises(WorkerError, match="made no progress for 0 s in synth"):
            await call
        return pid, await client.call("synth", {}, stall=0.3), client.pid

    old, res, new = _run(tmp_path, body)
    assert res == {"op": "synth"} and old != new


def test_timeout_caps_a_call_that_reports_progress(tmp_path):
    async def body(client):
        with pytest.raises(WorkerError, match="timed out in synth"):
            await client.call("synth", {"beats": 20, "every": 0.1}, timeout=0.5, stall=5.0)

    _run(tmp_path, body)


def test_a_fixed_timeout_alone_still_works(tmp_path):
    async def body(client):
        return await client.call("synth", {"sleep": 0.2}, timeout=5.0)

    assert _run(tmp_path, body) == {"op": "synth"}


class StubClient:
    def __init__(self, error=None):
        self.error = error
        self.calls = []

    async def call(self, op, params=None, progress=None, timeout=None, start=True, retry=True, stall=None):
        self.calls.append((op, timeout, stall))
        if self.error is not None:
            raise self.error
        return {"out": (params or {}).get("out"), "duration_s": 1.0}


def _backend(device, loaded=None, error=None):
    b = omnivoice.OmniVoiceBackend()
    b._client, b._device, b._status, b._runtime = StubClient(error), device, "ready", {}
    if loaded:
        b.last_load = {"device": loaded}
    return b


def _synth(b, tmp_path):
    ref = tmp_path / "reference.wav"
    ref.write_bytes(b"")
    params = SynthParams(out_path=str(tmp_path / "out.wav"), reference_text="hello")
    return asyncio.run(b.synthesize("Hello there.", "en", str(ref), params))


def test_gpu_keeps_the_fixed_limit(tmp_path):
    b = _backend("cuda")
    _synth(b, tmp_path)
    assert b._client.calls == [("synth", omnivoice.SYNTH_TIMEOUT_S, None)]


@pytest.mark.parametrize(("device", "loaded"), [("cpu", None), ("cuda", "cpu")])
def test_cpu_has_no_fixed_limit_only_the_stall_watchdog(tmp_path, device, loaded):
    b = _backend(device, loaded)
    _synth(b, tmp_path)
    assert b._client.calls == [("synth", None, omnivoice.CPU_STALL_S)]


def test_a_cpu_worker_short_of_ram_is_short_of_memory_for_a_book(tmp_path):
    b = _backend("cpu", error=WorkerError("no_memory", "not enough free memory (RAM)"))
    with pytest.raises(EngineError, match="not enough free memory") as info:
        _synth(b, tmp_path)
    assert info.value.code == "no_memory"
    assert book._short_of_memory(info.value)


@pytest.mark.parametrize(("device", "forgets"), [("cpu", True), ("cuda", False)])
def test_a_refusal_on_the_cpu_forgets_the_warm_references(tmp_path, device, forgets):
    ref = tmp_path / "reference.wav"
    ref.write_bytes(b"")
    b = _backend(device, error=WorkerError("no_memory", "full"))
    b._mark_warm(str(ref))
    with pytest.raises(EngineError):
        asyncio.run(
            b.synthesize("Hi.", "en", str(ref), SynthParams(out_path=str(tmp_path / "o.wav"), reference_text="hello"))
        )
    assert b.is_warm(str(ref)) is not forgets


def test_no_memory_keeps_its_code_from_warm_and_the_speech_worker(tmp_path):
    b = _backend("cpu", error=WorkerError("no_memory", "not enough memory (RAM)"))
    with pytest.raises(EngineError) as info:
        asyncio.run(b.warm(str(tmp_path / "reference.wav"), reference_text="hello"))
    assert info.value.code == "no_memory"
    b = _backend("cpu", error=WorkerError("internal", "boom"))
    with pytest.raises(EngineError) as info:
        asyncio.run(b.warm(str(tmp_path / "reference.wav"), reference_text="hello"))
    assert info.value.code == "internal"
    assert speech.SpeechError("no_memory", "full").engine_error().code == "no_memory"
    assert speech.SpeechError("weird", "x").engine_error().code == "internal"


def test_a_worker_that_dies_is_retried_once(tmp_path):
    async def body(client):
        res = await client.call("synth", {"exit_once": str(tmp_path / "died")})
        return res, client.alive()

    assert _run(tmp_path, body) == ({"op": "synth"}, True)


def test_no_retry_or_restart_while_the_engine_shuts_down(tmp_path, monkeypatch):
    starts = []

    async def body(client):
        spawn = client._spawn

        async def counted():
            starts.append(1)
            await spawn()

        client._spawn = counted
        await client.call("ping", {})
        monkeypatch.setattr(aio, "_closing", [True])
        with pytest.raises(WorkerDied, match="exited"):
            await client.call("synth", {"exit_once": str(tmp_path / "died")})
        with pytest.raises(WorkerDied, match="shutting down"):
            await client.call("synth", {})
        return client.alive()

    assert _run(tmp_path, body) is False
    assert len(starts) == 1


STUB_TORCH = textwrap.dedent("""
    import os, types
    float16, float32 = "float16", "float32"
    _CUDA = os.environ.get("FAKE_CUDA") == "1"

    class _Cuda:
        def is_available(self):
            return _CUDA

        def is_initialized(self):
            return _CUDA

        def mem_get_info(self):
            return 8 << 30, 12 << 30

        def memory_reserved(self):
            return 0

        def __getattr__(self, name):
            return lambda *a, **k: None

    cuda = _Cuda()
    backends = types.SimpleNamespace(mps=types.SimpleNamespace(is_available=lambda: False))
    nn = types.SimpleNamespace(modules=types.SimpleNamespace(module=types.SimpleNamespace(
        register_module_forward_pre_hook=lambda hook: None)))

    def from_numpy(x):
        return x

    _dtype = [float32]

    def get_default_dtype():
        return _dtype[0]

    def set_default_dtype(dtype):
        _dtype[0] = dtype

    class device:
        current = None

        def __init__(self, name):
            self.name = name

        def __enter__(self):
            device.current = self.name

        def __exit__(self, *exc):
            device.current = None

    def load(path, **kw):
        return {"dims": {}, "model_state_dict": {}}
""")

STUB_WHISPER = textwrap.dedent("""
    import os, types
    import torch

    _MODELS = {"turbo": "turbo.pt"}

    def _download(url, root, in_memory):
        return url

    class Whisper:
        def __init__(self, dims):
            self.built = (torch.device.current, torch.get_default_dtype())

        def load_state_dict(self, state):
            pass

        def modules(self):
            return []

        def set_alignment_heads(self, heads):
            pass

        def eval(self):
            return self

        def transcribe(self, audio, fp16=True, **kw):
            with open(os.environ["FAKE_WHISPER"], "a") as fh:
                fh.write(f"{self.built[0]} {self.built[1]} fp16={fp16}\\n")
            if self.built[1] == torch.float16:
                raise ValueError("Expected parameter logits to satisfy the constraint, but found invalid values")
            return {"language": "en", "segments": [{"start": 0.0, "end": 1.0, "text": "hello"}]}

    model = types.SimpleNamespace(ModelDimensions=lambda **dims: dims, Whisper=Whisper, LayerNorm=type(None))
""")

STUB_OMNIVOICE = textwrap.dedent("""
    import os
    import numpy as np

    class OmniVoice:
        sampling_rate = 24000

        @classmethod
        def from_pretrained(cls, path, device_map=None, dtype=None):
            import time
            open(os.environ["FAKE_LOADED"], "w").close()
            time.sleep(float(os.environ.get("FAKE_LOAD_S", "0")))
            return cls()

        def parameters(self):
            return []

        def create_voice_clone_prompt(self, audio, ref_text=None):
            with open(os.environ["FAKE_PROMPTS"], "a") as fh:
                fh.write("p")
            return "prompt"

        def generate(self, **kw):
            return [np.zeros(2400, dtype=np.float32)]
""")

LAUNCH = (
    "import runpy, sys; sys.path.insert(0, sys.argv[1]); sys.argv = sys.argv[2:]; runpy.run_path(sys.argv[0], "
    "run_name='__main__')"
)


def _stub_worker(tmp_path, device, load_s=0.0):
    """A client of the real OmniVoice worker script over stub torch and omnivoice modules, and the params of an op."""
    stubs = tmp_path / "stubs"
    (stubs / "torch").mkdir(parents=True, exist_ok=True)
    (stubs / "omnivoice").mkdir(exist_ok=True)
    (stubs / "torch" / "__init__.py").write_text(STUB_TORCH, encoding="utf-8")
    (stubs / "omnivoice" / "__init__.py").write_text(STUB_OMNIVOICE, encoding="utf-8")
    (stubs / "whisper.py").write_text(STUB_WHISPER, encoding="utf-8")
    (stubs / "torchaudio.py").write_text("", encoding="utf-8")
    ref = tmp_path / "reference.wav"
    sf.write(str(ref), np.zeros(24000, dtype=np.float32), 24000)
    env = dict(
        os.environ,
        MIMVOX_OMNIVOICE_FAST="0",
        FAKE_CUDA="1" if device == "cuda" else "0",
        FAKE_LOADED=str(tmp_path / "loaded"),
        FAKE_LOAD_S=str(load_s),
        FAKE_PROMPTS=str(tmp_path / "prompts"),
        FAKE_WHISPER=str(tmp_path / "whisper"),
    )
    argv = [
        sys.executable,
        "-c",
        LAUNCH,
        str(stubs),
        omnivoice.WORKER,
        "--model-dir",
        str(tmp_path / "model"),
        "--device",
        device,
    ]
    params = {
        "ref": str(ref),
        "ref_text": "hello",
        "text": "Hello there.",
        "out": str(tmp_path / "out.wav"),
        "normalize": False,
    }
    return WorkerClient("omnivoice", argv, env, start_timeout=60.0), params


def _omnivoice_worker(tmp_path, device, ops, **kw):
    """The result or the error code per op."""

    async def main():
        client, params = _stub_worker(tmp_path, device, **kw)
        answers = []
        try:
            for op in ops:
                try:
                    answers.append(await client.call(op, params, timeout=60.0, retry=False))
                except WorkerError as exc:
                    answers.append((exc.code, exc.permanent))
        finally:
            await client.close()
        return answers

    return asyncio.run(main())


def test_cpu_speaks(tmp_path):
    load, warm, synth = _omnivoice_worker(tmp_path, "cpu", ["load", "warm", "synth"])
    assert load["device"] == "cpu" and "elapsed_s" in warm and synth["out"] == str(tmp_path / "out.wav")


def test_whisper_failing_in_fp16_on_the_gpu_retries_in_fp32_and_stays_fp32(tmp_path):
    async def main():
        client, _ = _stub_worker(tmp_path, "cuda")
        try:
            for name in ("first.wav", "second.wav"):
                sf.write(str(tmp_path / name), np.zeros(16000, dtype=np.float32), 16000)
                await client.call("warm", {"ref": str(tmp_path / name)}, timeout=60.0, retry=False)
        finally:
            await client.close()

    asyncio.run(main())
    assert (tmp_path / "whisper").read_text().splitlines() == [
        "cuda float16 fp16=True",
        "cuda float32 fp16=False",
        "cuda float32 fp16=False",
    ]


def _installed(monkeypatch):
    monkeypatch.setattr(omnivoice, "installed", lambda runtime: True)


def test_the_cpu_loads(monkeypatch):
    _installed(monkeypatch)
    b = omnivoice.OmniVoiceBackend()
    b._client = StubClient()
    asyncio.run(b.load({"device": {"backend": "cpu"}}))
    assert b._client.calls == [("load", omnivoice.LOAD_TIMEOUT_S, None)]
    assert b.status() == "ready"


def test_stopping_while_the_model_loads_is_not_an_error(tmp_path, monkeypatch, caplog):
    _installed(monkeypatch)

    async def main():
        b = omnivoice.OmniVoiceBackend()
        b._client, _ = _stub_worker(tmp_path, "cpu", load_s=30.0)
        loading = asyncio.ensure_future(b.load({"device": {"backend": "cpu"}}))
        while not (tmp_path / "loaded").exists():
            await asyncio.sleep(0.05)
        monkeypatch.setattr(aio, "_closing", [True])
        await b._client.close()
        await loading
        return b.status()

    with caplog.at_level(logging.INFO, logger="mimvox.omnivoice"):
        assert asyncio.run(main()) == "missing"
    assert [r.levelname for r in caplog.records if r.name == "mimvox.omnivoice"] == ["INFO"]
    assert "stopped while loading" in caplog.records[-1].getMessage()


class FakeCtx:
    def __init__(self, root):
        self.data_dir, self.runtime, self.events = str(root), {}, []

    def emit(self, event, data, job=None):
        self.events.append((event, dict(data)))


def _patch_start_up(tmp_path, monkeypatch, b):
    monkeypatch.setattr(tts, "OMNIVOICE", b)
    monkeypatch.setattr(backends, "all_backends", lambda: [b])
    monkeypatch.setattr(tts, "_pick_warm_voice", lambda data: (str(tmp_path / "reference.wav"), None))
    monkeypatch.setattr(tts, "_prewarm_redub", lambda: None)
    monkeypatch.setattr(tts, "_SETTLED", None)
    ctx = FakeCtx(tmp_path / "data")
    config.data_dir(ctx).ensure()
    return ctx


def _models_events(ctx):
    return [data for event, data in ctx.events if event == "models"]


def _start_up(tmp_path, monkeypatch, device="cuda", load=None, synth=None):
    """``tts.load_models`` over a stub backend: the ``models`` events, and the last one before each warm-up synth."""
    b = omnivoice.OmniVoiceBackend()
    ctx = _patch_start_up(tmp_path, monkeypatch, b)
    seen = []

    async def fake_load(runtime):
        b._status, b.last_load = "ready", {"device": device}
        if load is not None:
            load(b)

    async def fake_synth(text, lang, ref, params):
        seen.append(_models_events(ctx)[-1])
        tts.check_backend_ready(b)  # a request is accepted meanwhile
        if synth is not None:
            raise synth
        return params.out_path

    b.load, b.synthesize = fake_load, fake_synth
    asyncio.run(tts.load_models(ctx))
    return _models_events(ctx), seen


def test_the_gpu_warms_up_before_the_models_event_says_ready(tmp_path, monkeypatch):
    events, seen = _start_up(tmp_path, monkeypatch, "cuda")
    assert seen == [{"tts": "loading", "rvc": "loading"}]
    assert events == [{"tts": "loading", "rvc": "loading"}, {"tts": "ready", "rvc": "missing"}]


class GatedClient:
    """One call at a time, as in the worker; the first one waits for ``gate``."""

    def __init__(self):
        self.lock, self.gate, self.texts = asyncio.Lock(), asyncio.Event(), []

    async def call(self, op, params=None, progress=None, timeout=None, start=True, retry=True, stall=None):
        if op == "load":
            return {"device": "cuda", "load_s": 0.0}
        async with self.lock:
            if not self.texts:
                await self.gate.wait()
            self.texts.append(params["text"])
            return {"out": params["out"], "duration_s": 1.0}


def test_a_request_during_the_gpu_warm_up_waits_behind_it_and_speaks(tmp_path, monkeypatch):
    _installed(monkeypatch)
    b = omnivoice.OmniVoiceBackend()
    ctx = _patch_start_up(tmp_path, monkeypatch, b)
    ctx.runtime = {"device": {"backend": "cuda"}}
    b._client = client = GatedClient()
    out = str(tmp_path / "request.wav")

    async def main():
        start = asyncio.ensure_future(tts.load_models(ctx))
        while not client.lock.locked():
            await asyncio.sleep(0.01)
        tts.check_backend_ready(b)
        request = asyncio.ensure_future(
            b.synthesize(
                "Hello there.", "en", str(tmp_path / "reference.wav"), SynthParams(out_path=out, reference_text="hello")
            )
        )
        await asyncio.sleep(0.05)
        waiting = not request.done()
        client.gate.set()
        return waiting, await request, await start

    waiting, path, _ = asyncio.run(main())
    assert waiting and path == out
    assert client.texts == [tts._WARM_TEXT["en"], "Hello there."]
    assert _models_events(ctx)[-1] == {"tts": "ready", "rvc": "missing"}


def test_the_cpu_skips_the_start_up_warm_up(tmp_path, monkeypatch):
    events, seen = _start_up(tmp_path, monkeypatch, "cpu")
    assert seen == [] and events[-1]["tts"] == "ready"


def test_a_refused_start_up_warm_up_is_one_warning(tmp_path, monkeypatch, caplog):
    with caplog.at_level(logging.WARNING, logger="mimvox.tts"):
        events, _ = _start_up(tmp_path, monkeypatch, "cuda", synth=EngineError("no_memory", "not enough free memory"))
    assert events[-1]["tts"] == "ready"
    warm = [r for r in caplog.records if "warm-up" in r.getMessage()]
    assert [(r.levelname, r.exc_info) for r in warm] == [("WARNING", None)]
    assert warm[0].getMessage().endswith(": not enough free memory")


def test_shutdown_during_start_up_reports_nothing(tmp_path, monkeypatch, caplog):
    def stop(b):
        monkeypatch.setattr(aio, "_closing", [True])
        b._status = "missing"

    with caplog.at_level(logging.WARNING):
        events, seen = _start_up(tmp_path, monkeypatch, "cuda", load=stop)
    assert events == [{"tts": "loading", "rvc": "loading"}] and seen == [] and not caplog.records


def _voice_warm(tmp_path, monkeypatch, device, synth_error=None):
    b = omnivoice.OmniVoiceBackend()
    b._status, b.last_load = "ready", {"device": device}
    calls = []

    async def fake_synth(text, lang, ref, params):
        calls.append("synth")
        if synth_error is not None:
            raise synth_error
        return params.out_path

    async def fake_warm(ref, lang="en", reference_text=None):
        calls.append("warm")

    async def fake_inspect(ref, detect=True):
        return None

    b.synthesize, b.warm, b.inspect = fake_synth, fake_warm, fake_inspect
    monkeypatch.setattr(tts, "OMNIVOICE", b)
    ctx = FakeCtx(tmp_path / "data")
    data = config.data_dir(ctx)
    data.ensure()
    ref = tmp_path / "reference.wav"
    asyncio.run(tts._warm(ctx, data, "v", str(ref), "en", None, "", ""))
    return calls, ctx.events


def test_a_refused_voice_warm_up_sends_the_plain_message(tmp_path, monkeypatch, caplog):
    with caplog.at_level(logging.INFO, logger="mimvox.tts"):
        _calls, events = _voice_warm(tmp_path, monkeypatch, "cuda", EngineError("no_memory", "not enough free memory"))
    assert events == [
        ("voice.warm", {"id": "v", "ok": False, "code": "no_memory", "message": "not enough free memory"})
    ]
    assert [(r.levelname, r.exc_info) for r in caplog.records] == [("WARNING", None)]


def test_a_voice_warm_up_on_the_cpu_builds_only_the_prompt(tmp_path, monkeypatch):
    calls, events = _voice_warm(tmp_path, monkeypatch, "cpu")
    assert calls == ["warm"] and events[0][1]["ok"] is True


def test_a_model_that_fails_to_load_is_not_called_not_installed(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(tts, "omnivoice_installed", lambda runtime: True)

    def fail(b):
        b._status = "missing"

    with caplog.at_level(logging.WARNING, logger="mimvox.tts"):
        events, _ = _start_up(tmp_path, monkeypatch, load=fail)
    assert events[-1]["tts"] == "missing"
    problems = next(r.getMessage() for r in caplog.records if "start-up problems" in r.getMessage())
    assert "OmniVoice failed to load" in problems
    assert "not installed" not in problems
