"""OmniVoice in a worker process: a native crash cannot take the engine down, and ending it frees the GPU at once."""

from __future__ import annotations

import logging
import os
import sys
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any

from .. import aio, components, config, gpu_fallback, marks
from ..i18n import t
from ..registry import EngineError
from ..workerproc import WorkerCancelled, WorkerClient, WorkerDied, WorkerError, child_env, isolated
from . import SynthParams, TtsBackend

log = logging.getLogger("mimvox.omnivoice")

WORKER = Path(__file__).absolute().parent / "omnivoice_worker.py"

BEST_STEPS = int(os.environ.get("MIMVOX_OMNIVOICE_STEPS", "32"))
FAST_STEPS = int(os.environ.get("MIMVOX_OMNIVOICE_FAST_STEPS", "16"))
FIRST_STEPS = int(os.environ.get("MIMVOX_OMNIVOICE_FIRST_STEPS", "16"))  # segment 0: ~1.1 s instead of ~2.2 s
UNLOAD_AFTER_S = float(os.environ.get("MIMVOX_OMNIVOICE_UNLOAD_S", "0"))
PROMPT_CACHE = 3  # the user's reference plus the two native-accent clips

# Expressiveness 0.8 gives OmniVoice's defaults (position_temperature 5.0, class_temperature 0 = greedy);
# above ~1.2 words may start to slur.
EXPR_DEFAULT = 0.8
POS_TEMP_DEFAULT = 5.0


def sampling_for(expressiveness: float) -> dict[str, float]:
    e = max(0.1, min(1.5, float(expressiveness)))
    return {
        "position_temperature": round(POS_TEMP_DEFAULT * e / EXPR_DEFAULT, 3),
        "class_temperature": round(max(0.0, e - EXPR_DEFAULT), 3),
    }


SYNTH_TIMEOUT_S = 300.0  # includes a first-time reference transcription and a cold model load
LOAD_TIMEOUT_S = 300.0
# On the CPU a segment took 190-213 s and a first reference transcription 125 s on an 8 GB laptop: no fixed limit, the
# worker reports each model pass and only a silence this long ends it.
CPU_STALL_S = 600.0

# Languages with at least ~100 h of OmniVoice training data (its docs/languages.md): quality drops below that.
LANGS: dict[str, str] = {
    "en": "en",
    "zh": "zh",
    "ja": "ja",
    "es": "es",
    "fr": "fr",
    "de": "de",
    "ru": "ru",
    "pt": "pt",
    "yue": "yue",
    "th": "th",
    "it": "it",
    "ko": "ko",
    "vi": "vi",
    "id": "id",
    "no": "no",
    "ca": "ca",
    "hr": "hr",
    "lt": "lt",
    "sk": "sk",
    "sv": "sv",
    "el": "el",
    "nl": "nl",
    "bg": "bg",
    "sr": "sr",
    "uk": "uk",
    "be": "be",
    "da": "da",
    "kk": "kk",
    "lv": "lv",
    "sl": "sl",
    "ar": "arb",
    "et": "et",
    "pl": "pl",
    "bs": "bs",
    "is": "is",
    "mt": "mt",
    "eu": "eu",
    "fi": "fi",
    "ta": "ta",
    "sw": "sw",
    "fa": "fa",
    "bn": "bn",
    "as": "as",
    "mn": "mn",
    "hu": "hu",
    "ba": "ba",
    "te": "te",
    "ur": "ur",
    "gl": "gl",
    "ml": "ml",
    "ka": "ka",
    "mr": "mr",
    "cs": "cs",
    "pa": "pa",
    "cy": "cy",
    "kn": "kn",
    "tr": "tr",
    "hi": "hi",
    "uz": "uz",
    "ne": "npi",
    "or": "ory",
    "gu": "gu",
    # Under 100 h but tested: 13 % of words wrong, against 22 % for Polish and 39 % for Hungarian.
    "ro": "ro",
    # Under 100 h, characters wrong (VoxCPM2 in brackets): ms 0.3 % (1.7), tl 0.4 % (0), he 13 % (0), lo 12 % (5),
    # km 23 % (5), my 36 % (14), mk 0.4 %.
    "ms": "ms",
    "tl": "fil",
    "he": "he",
    "lo": "lo",
    "km": "km",
    "my": "my",
    "mk": "mk",
}


def omnivoice_python(runtime: dict[str, Any]) -> Path:
    return config.runtime_path(runtime, "python", "omnivoice") or Path(sys.executable)


def omnivoice_model_dir(runtime: dict[str, Any]) -> Path | None:
    d = config.runtime_path(runtime, "paths", "omnivoice_model")
    if d:
        return d
    root = _runtime_root(runtime)
    return root / "models" / "omnivoice" if root else None


def _runtime_root(runtime: dict[str, Any]) -> Path | None:
    return config.runtime_root(runtime)


def core_installed(runtime: dict[str, Any]) -> bool:
    return omnivoice_python(runtime).is_file()


def installed(runtime: dict[str, Any], honour_off: bool = True) -> bool:
    if honour_off and components.off("omnivoice"):
        return False
    model = omnivoice_model_dir(runtime)
    return bool(model and core_installed(runtime) and (model / "model.safetensors").is_file())


SOUND_TAGS = {
    "laugh": "laughter",
    "sigh": "sigh",
    "oh": "surprise-oh",
    "ah": "surprise-ah",
    "hmm": "dissatisfaction-hnn",
}


class OmniVoiceBackend(TtsBackend):
    name = "omnivoice"
    label = "OmniVoice"
    languages = frozenset(LANGS)
    designs = True
    marks = frozenset(marks.SOUNDS + marks.SPEEDS)

    def __init__(self, unload_after_s: float = UNLOAD_AFTER_S) -> None:
        self._client: WorkerClient | None = None
        self._device = ""
        self._cpu = False  # moved to the processor after the graphics card ran out of memory
        self._status = "loading"
        self._warm: OrderedDict[tuple, None] = OrderedDict()
        self.unload_after_s = unload_after_s
        self.last_load: dict[str, Any] = {}
        self._runtime: dict[str, Any] | None = None
        self._absent = False
        self._paused = False

    def status(self) -> str:
        return "missing" if self.blocked() else self._status

    def available(self) -> bool:
        return self.status() != "missing"

    def probe(self, runtime: dict[str, Any]) -> None:
        self._runtime = runtime
        if not installed(runtime):
            self._absent, self._status = True, "missing"

    def set_status(self, status: str) -> None:
        if not self._absent:
            self._status = status

    def _ensure_client(self, runtime: dict[str, Any]) -> WorkerClient:
        if self._client is None:
            py, model = omnivoice_python(runtime), omnivoice_model_dir(runtime)
            whisper_dir = model.parent / "whisper" if model else ""
            omniasr_dir = model.parent / "omniasr" if model and not components.off("omniasr") else ""
            self._device = (
                "cpu" if self._cpu or gpu_fallback.on_cpu(gpu_fallback.SPEECH) else config.torch_device(runtime)
            )
            argv = [
                py,
                *isolated(),
                WORKER,
                "--model-dir",
                model,
                "--whisper-dir",
                whisper_dir,
                "--omniasr-dir",
                omniasr_dir,
                "--device",
                self._device,
                "--prompt-cache",
                str(PROMPT_CACHE),
            ]
            if self.unload_after_s > 0:
                argv += ["--unload-after", str(self.unload_after_s)]
            self._client = WorkerClient(
                "omnivoice", argv, child_env(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1"), start_timeout=240.0
            )
            self._client.on_release.append(self._warm.clear)
        return self._client

    async def load(self, runtime: dict[str, Any]) -> None:
        """``ready`` or ``missing``. A model that did not fit now is left unloaded: it loads with its next request."""
        self._runtime, self._paused = runtime, False
        self._absent = not installed(runtime)
        if self._absent:
            self._status = "missing"
            if self.blocked():
                log.info("OmniVoice is left out: its licence is for non-commercial use only")
                return
            log.warning(
                "OmniVoice is not installed (venv %s, model %s); run setup",
                omnivoice_python(runtime),
                omnivoice_model_dir(runtime),
            )
            return
        self._status = "loading"
        try:
            self.last_load = await self._call("load", {}, fallback=False, timeout=LOAD_TIMEOUT_S)
        except WorkerError as exc:
            if exc.code in ("no_memory", "no_vram"):
                self.ran_short, self._status = True, "ready"
                log.warning("OmniVoice not loaded at start: %s", exc.message)
                return
            self._status = "missing"
            log.error("OmniVoice failed to load: %s", exc)
            return
        except (WorkerDied, WorkerCancelled) as exc:
            self._status = "missing"
            if aio.closing():
                log.info("OmniVoice stopped while loading: the engine is shutting down")
            else:
                log.error("OmniVoice failed to load: %s", exc)
            return
        self._status = "ready"
        log.info("OmniVoice ready: %s", self.last_load)

    async def _call(self, op: str, params: dict[str, Any], fallback: bool = True, **limits: Any) -> dict[str, Any]:
        """On the GPU while it has room after the other models made theirs, else on the processor. Without
        ``fallback`` (a start-up load or warm-up, which would take minutes there) it ends the worker instead."""
        assert self._runtime is not None
        client = self._ensure_client(self._runtime)
        try:
            return await client.call(op, params, **limits)
        except WorkerError as exc:
            if gpu_fallback.speech_failed(self._device, exc):
                gpu_fallback.fall_back(gpu_fallback.SPEECH, f"OmniVoice {op}: {exc.english}")
            elif exc.code != "no_vram" or self._cpu:
                raise
            elif not fallback:
                await client.stop()
                raise
            else:
                log.warning("OmniVoice does not fit on the GPU: running it on the processor (much slower)")
        await client.stop()
        self._client, self._cpu = None, True
        self._warm.clear()
        client = self._ensure_client(self._runtime)
        try:
            if op != "load":
                self.last_load = await client.call("load", {}, timeout=LOAD_TIMEOUT_S)
            return await client.call(op, params, **self.limits())
        except WorkerError as exc:
            if exc.code != "no_memory" or exc.permanent:
                raise
            raise WorkerError(
                "no_memory",
                t("worker.oom.neither", label="OmniVoice"),
            ) from exc

    async def release(self) -> None:
        """Ending the worker frees its VRAM and host RAM at once."""
        self._paused = True
        self.set_status("paused")
        self._warm.clear()
        if self._client is not None:
            await self._client.stop()

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()

    def on_cpu(self) -> bool:
        return (self.last_load.get("device") or self._device) == "cpu"

    def limits(self) -> dict[str, float | None]:
        """``WorkerClient.call`` limits of a synth, warm or inspect call."""
        return {"timeout": None, "stall": CPU_STALL_S} if self.on_cpu() else {"timeout": SYNTH_TIMEOUT_S}

    def _ready_for(self, lang: str) -> str:
        """OmniVoice's own name of ``lang``; refuses while it cannot speak."""
        self.check_allowed()
        model_lang = LANGS.get(lang)
        if model_lang is None:
            raise EngineError("bad_request", f"OmniVoice does not speak {lang!r}")
        if self._client is None or self._status in ("missing", "paused"):
            raise EngineError("not_ready", "the OmniVoice speech model is not loaded")
        return model_lang

    async def _op(self, op: str, params: dict[str, Any], fallback: bool = True) -> dict[str, Any]:
        assert self._client is not None
        try:
            return await self._call(op, params, fallback, **self.limits())
        except WorkerCancelled as exc:
            raise EngineError("cancelled", t("tts.cancelled")) from exc
        except WorkerError as exc:
            self._forget_on_refusal(exc)
            self.ran_short = exc.code in ("no_memory", "no_vram")
            raise exc.engine_error(t("backends.could_not_speak", model="OmniVoice")) from exc
        except WorkerDied as exc:
            raise EngineError("internal", t("backends.stopped_speaking", model="OmniVoice"), str(exc)) from exc

    async def design(self, text: str, lang: str, description: str, out_path: str | Path) -> str:
        lang = (lang or "").lower()
        model_lang = self._ready_for(lang)
        t0 = time.time()
        res = await self._op(
            "design",
            {
                "text": text,
                "lang": lang,
                "model_lang": model_lang,
                "instruct": description,
                "out": str(out_path),
                "steps": BEST_STEPS,
            },
        )
        log.info("OmniVoice designed a voice in %s: %.2fs (%r)", lang, time.time() - t0, description)
        return str(res.get("out") or out_path)

    async def synthesize(self, text: str, lang: str, reference: str, params: SynthParams) -> str:
        lang = (lang or "").lower()
        model_lang = self._ready_for(lang)
        text = marks.sounds(text, SOUND_TAGS)
        ref = reference if params.reference_text else reference_for(reference, lang)
        steps = FAST_STEPS if params.quality == "fast" else BEST_STEPS
        if params.first:
            steps = min(steps, FIRST_STEPS)
        speed = 1.0 / max(0.5, min(2.0, float(params.duration_factor or 1.0)))
        t0 = time.time()
        res = await self._op(
            "synth",
            {
                "text": text,
                "lang": lang,
                "model_lang": model_lang,
                "ref": ref,
                "out": params.out_path,
                "steps": steps,
                "speed": round(speed, 4),
                **sampling_for(params.temperature),
                **({"ref_text": params.reference_text} if params.reference_text else {}),
            },
            fallback=not params.warm_up,
        )
        self._mark_warm(ref)
        log.info(
            "OmniVoice %s: %.2fs for %.2fs of audio (%d steps)",
            lang,
            time.time() - t0,
            float(res.get("duration_s", 0.0)),
            steps,
        )
        return str(res.get("out") or params.out_path)

    async def warm(self, reference: str, lang: str = "en", reference_text: str | None = None) -> None:
        if self._client is None or self.status() != "ready":
            return
        ref = reference if reference_text else reference_for(reference, lang)
        try:
            await self._call(
                "warm", {"ref": ref, **({"ref_text": reference_text} if reference_text else {})}, **self.limits()
            )
        except WorkerCancelled as exc:
            raise EngineError("cancelled", t("backends.prepare_cancelled")) from exc
        except WorkerError as exc:
            self._forget_on_refusal(exc)
            if exc.code == "no_memory":
                raise EngineError("no_memory", exc.message) from exc
            raise EngineError("internal", t("backends.could_not_prepare", model="OmniVoice"), exc.message) from exc
        except WorkerDied as exc:
            raise EngineError("internal", t("backends.stopped_preparing", model="OmniVoice"), str(exc)) from exc
        self._mark_warm(ref)

    async def inspect(self, reference: str, detect: bool = True) -> str | None:
        """Whisper's language of the clip itself (no per-language swap), or None; never raises. Writes the clip's
        transcript too, without the OmniVoice model."""
        if self._paused or self._runtime is None or not core_installed(self._runtime):
            return None
        client = self._ensure_client(self._runtime)
        try:
            res = await client.call("inspect", {"ref": reference, "detect": detect}, **self.limits())
        except (WorkerError, WorkerDied, WorkerCancelled) as exc:
            log.warning("OmniVoice could not inspect %s: %s", reference, exc)
            return None
        return str(res.get("language") or "") or None

    def _forget_on_refusal(self, exc: WorkerError) -> None:
        """On the CPU the worker releases the model (and its prompts) when it refuses for lack of RAM."""
        if exc.code == "no_memory" and self.on_cpu():
            self._warm.clear()

    def _mark_warm(self, ref: str | Path) -> None:
        sig = _sig(ref)
        if sig is None:
            return
        self._warm[sig] = None
        self._warm.move_to_end(sig)
        while len(self._warm) > PROMPT_CACHE:
            self._warm.popitem(last=False)

    def count_tokens(self, text: str) -> int:
        return max(1, len(text) // 3)

    def is_warm(self, reference: str) -> bool:
        sig = _sig(reference)
        return sig is not None and sig in self._warm

    def forget_reference(self) -> None:
        self._warm = OrderedDict()


def reference_for(reference: str | Path, lang: str) -> Path:
    reference = Path(reference)
    alt = reference.parent / f"reference_{(lang or '').lower()}.wav"
    return alt if lang and alt.is_file() else reference


def _sig(path: str | Path) -> tuple | None:
    path = Path(path)
    try:
        st = path.stat()
    except OSError:
        return None
    return (path.absolute(), st.st_mtime_ns, st.st_size)


OMNIVOICE = OmniVoiceBackend()
