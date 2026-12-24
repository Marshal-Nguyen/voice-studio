"""Zero-shot voice-conversion worker on the converter of Chatterbox (MIT). Standalone: it imports nothing from
``mimvox_engine`` and loads ``worker_kit.py`` by its file path."""

import argparse
import collections
import gc
import importlib.util
import os
import sys
import time
import types
from pathlib import Path


def _load_kit():
    path = Path(__file__).absolute().parent / "worker_kit.py"
    spec = importlib.util.spec_from_file_location("mimvox_worker_kit", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Hosted: the OmniVoice worker loads this file into its own process (about 1.5 GB of commit and 1 GB of RAM less) and
# first sets ``__hosted__`` = {"kit", "worker", "argv"}; it then serves ``OPS`` itself.
HOST = globals().get("__hosted__")
kit = HOST["kit"] if HOST else _load_kit()
if not HOST:
    INP, OUT = kit.open_channels()

ap = argparse.ArgumentParser()
ap.add_argument("--model-dir", required=True)
ap.add_argument("--device", default="cuda")
ap.add_argument(
    "--unload-after", type=float, default=float(os.environ.get("MIMVOX_ZSVC_UNLOAD_S", "0"))
)  # 0: exit instead
args = ap.parse_args(HOST["argv"] if HOST else None)

MODEL = Path(args.model_dir).absolute() / "s3gen.pt"
SR = 24000
TOKEN_SR = 16000
TOKENS_PER_S = 25
REF_MAX_S = 10.0  # as Chatterbox itself uses it
WINDOW_S = 20.0  # the content encoder takes 30 s at most
CUT_S = (15.0, 19.0)  # where in a window a longer recording is cut, at the quietest moment
OVERLAP = SR // 25 * 4  # crossfade between windows
STEPS = 10
WARM_STEPS = 2  # the warm-up conversion (its output is thrown away)
PROMPT_CACHE = 2

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
import torchaudio  # noqa: E402

_state = {"model": None, "ran": False}  # ran: one conversion has run since the models were loaded
_prompts = collections.OrderedDict()  # (path, mtime, size) -> (condition, loudness)


def _device():
    return torch.device(kit.pick_device(torch, args.device))


def _vram_gb():
    api = kit.accel(torch)
    return round(api.memory_reserved() / 2**30, 2) if api is not None else 0.0


def _missing(what):
    print(f"[zsvc] {what} is missing", file=sys.stderr, flush=True)
    return kit.OpError(
        "model_missing",
        "Native accent is missing a file. Install it again in Settings > Modules.",
        reason="native_accent_missing",
    )


def _converter_class():
    """The package's own ``__init__`` imports the whole speech model, whose packages the engine's environment does not
    have."""
    if "chatterbox" not in sys.modules:
        spec = importlib.util.find_spec("chatterbox")
        if spec is None:
            raise _missing("the chatterbox package")
        package = types.ModuleType("chatterbox")
        package.__path__ = list(spec.submodule_search_locations)
        sys.modules["chatterbox"] = package
    from chatterbox.models.s3gen import S3Gen

    return S3Gen


def op_load(_req=None):
    if _state["model"] is not None:
        return {"load_s": 0.0, "device": str(_state["model"].device), "vram_gb": _vram_gb()}
    t0 = time.time()
    if not MODEL.is_file():
        raise _missing(MODEL)
    dev = _device()
    if dev.type in kit.GPUS:
        kit.gpu_fence(start=True)
    model = _converter_class()()
    model.load_state_dict(torch.load(MODEL, map_location="cpu", weights_only=True), strict=False)
    _state["model"] = model.to(dev).eval()
    worker.log(f"voice converter loaded on {dev} in {time.time() - t0:.1f}s ({_vram_gb()} GB VRAM reserved)")
    return {"load_s": round(time.time() - t0, 2), "device": str(dev), "vram_gb": _vram_gb()}


def _load(path, max_s=None):
    import librosa

    x, _ = librosa.load(path, sr=SR, mono=True, duration=max_s)
    if len(x) < SR // 4:
        raise kit.OpError("bad_request", "The recording is too short to convert.", reason="too_short_to_convert")
    return x


def _loudness(x):
    """In LUFS; a clip shorter than its 0.4 s blocks is repeated."""
    x = torch.tensor(np.resize(x, max(len(x), SR // 2)))[None]
    return float(torchaudio.functional.loudness(x, SR))


def _leveled(y, loudness):
    """No louder than the recording it copies, and no peak over the limit."""
    peak = float(np.abs(y).max())
    return y if peak == 0 else y * min(1.0, 10 ** ((loudness - _loudness(y)) / 20), 0.99 / peak)


def _prompt(m, ref):
    st = Path(ref).stat()
    key = (Path(ref).absolute(), st.st_mtime_ns, st.st_size)
    if key in _prompts:
        _prompts.move_to_end(key)
        return _prompts[key]
    x = _load(ref, REF_MAX_S)
    whole = x[: len(x) - len(x) % (SR // TOKENS_PER_S)]
    _prompts[key] = (m.embed_ref(whole, SR, device=m.device), _loudness(x))
    while len(_prompts) > PROMPT_CACHE:
        _prompts.popitem(last=False)
    return _prompts[key]


def _crossfade(a, b, n):
    fade_out = np.cos(np.linspace(0, np.pi / 2, n)) ** 2
    fade_in = np.cos(np.linspace(np.pi / 2, 0, n)) ** 2
    k = min(len(b), n)
    b = b.copy()
    b[:k] = b[:k] * fade_in[:k] + (a[-n:] * fade_out)[:k]
    return b


def _windows(x):
    a, found, block = 0, [], SR // 20
    while len(x) - a > int(WINDOW_S * SR):
        first, last = (a + int(t * SR) for t in CUT_S)
        energy = np.square(x[first:last]).reshape(-1, block).sum(axis=1)
        b = first + int(np.argmin(energy)) * block
        found.append((a, b))
        a = b
    return [*found, (a, len(x))]


def _convert(m, x, prompt, steps):
    """``x`` (24 kHz float32 numpy) in the timbre of ``prompt`` (``_prompt``): float32 numpy of the same length."""
    condition, loudness = prompt
    out = np.zeros(0, np.float32)
    for a, b in _windows(x):
        worker.check_cancel()
        piece = x[a : b + OVERLAP]
        speech = torchaudio.functional.resample(torch.tensor(piece)[None].to(m.device), SR, TOKEN_SR)
        tokens, _ = m.tokenizer(speech)
        wav, _ = m.inference(speech_tokens=tokens, ref_dict=dict(condition), n_cfm_timesteps=steps)
        w = wav.squeeze().float().cpu().numpy()[: len(piece)]
        w = np.pad(w, (0, len(piece) - len(w)))
        if a:
            w = _crossfade(out, w, len(out) - a)
        out = np.concatenate([out[:a], w])
    _state["ran"] = True
    return _leveled(out, loudness).astype(np.float32)


@torch.no_grad()
def op_convert(req):
    t0 = time.time()
    src, out, ref = req.get("in"), req.get("out"), req.get("ref")
    if not (src and out and ref):
        raise kit.OpError("bad_request", "'in', 'out' and 'ref' are required")
    for p in (src, ref):
        if not Path(p).is_file():
            raise kit.OpError("bad_request", f"{p} does not exist")
    steps = int(req.get("steps") or STEPS)
    op_load()
    m = _state["model"]
    prompt = _prompt(m, ref)
    worker.check_cancel()
    y = _convert(m, _load(src), prompt, steps)
    Path(out).absolute().parent.mkdir(parents=True, exist_ok=True)
    kit.write_audio(sf, out, y, SR, subtype="PCM_16")
    return {"elapsed": round(time.time() - t0, 3), "duration_s": round(len(y) / SR, 3), "sr": SR}


@torch.no_grad()
def op_warm(req):
    t0 = time.time()
    ref = req.get("ref")
    if not ref or not Path(ref).is_file():
        raise kit.OpError("bad_request", "'ref' must be an existing file")
    op_load()
    m = _state["model"]
    prompt = _prompt(m, ref)
    if not _state["ran"]:  # the first run after loading is slower
        _convert(m, _load(ref, 1.5), prompt, WARM_STEPS)
    return {"elapsed_s": round(time.time() - t0, 2)}


def op_release(_req=None):
    had = _state["model"] is not None
    _state["model"] = None
    _state["ran"] = False
    _prompts.clear()
    gc.collect()
    kit.gpu_release_cache()
    if had:
        worker.log(f"models released ({_vram_gb()} GB VRAM still reserved)")
    return {}


def op_status(_req=None):
    return {"loaded": _state["model"] is not None, "vram_gb": _vram_gb()}


def _idle_unload():
    if _state["model"] is None:
        return None
    op_release()
    return {"event": "unloaded", "reason": "idle"}


OPS = {"load": op_load, "convert": op_convert, "warm": op_warm, "release": op_release, "status": op_status}
if HOST:
    worker = HOST["worker"]
else:
    idle = [(args.unload_after, _idle_unload)] if args.unload_after > 0 else []
    if kit.IDLE_EXIT_S > 0:
        idle.append((kit.IDLE_EXIT_S, "exit"))
    worker = kit.Worker("zsvc", INP, OUT, {**OPS, "ping": lambda _req: {}}, idle=idle)
    try:
        worker.run()
    except BaseException as exc:
        worker.send({"event": "fatal", "error": f"{type(exc).__name__}: {exc}"})
        sys.stderr.flush()
        os._exit(1)
    sys.stderr.flush()
    os._exit(0)  # do not wait for CUDA teardown or the stdin reader thread
