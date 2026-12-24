"""Voice-cloning models beside OmniVoice, each in its own venv and worker process. A model loads on its first use, so
an installed one costs no memory until it speaks."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

from .. import aio, components, config, gpu_fallback, marks, media, reflang, worker_kit
from .. import audio_util as au
from ..i18n import t
from ..registry import EngineError
from ..workerproc import WorkerCancelled, WorkerClient, WorkerDied, WorkerError, child_env, isolated, stop_idle
from . import SynthParams, TtsBackend, native

log = logging.getLogger("mimvox.clone")

HERE = Path(__file__).absolute().parent
STAMP = ".mimvox-setup-ok"
LOAD_TIMEOUT_S = 600.0
SYNTH_TIMEOUT_S = 600.0
CPU_STALL_S = 900.0


class WorkerBackend(TtsBackend):
    """``missing`` (not installed), ``idle`` (installed, loads when it first speaks), ``ready`` or ``paused``."""

    def __init__(
        self,
        name: str,
        label: str,
        languages: frozenset[str],
        required: tuple[str, ...],
        transcript: bool,
        designs: bool = False,
        styles: dict[str, str] | None = None,
        copies_accent: bool = True,
        metal: bool = True,
    ) -> None:
        self.name, self.label, self.languages = name, label, languages
        self.required = required
        self.transcript = transcript
        self.designs = designs
        self.styles = styles or {}
        self.copies_accent = copies_accent
        self.metal = metal
        self.marks = frozenset(marks.SPEEDS) | frozenset(self.styles)
        self._client: WorkerClient | None = None
        self._runtime: dict[str, Any] = {}
        self._status = "missing"
        self._loaded = False
        self._cpu = False
        self._client_device = ""
        self.last_load: dict[str, Any] = {}

    def python(self, runtime: dict[str, Any]) -> Path | None:
        return config.runtime_path(runtime, "python", self.name)

    def model_dir(self, runtime: dict[str, Any]) -> Path | None:
        d = config.runtime_path(runtime, "paths", f"{self.name}_model")
        if d:
            return d
        root = config.runtime_root(runtime)
        return root / "models" / self.name if root else None

    def code_dir(self, runtime: dict[str, Any]) -> Path | None:
        """``[paths] <name>_code``: the model's own Python code, inside the App Store app rather than beside its
        weights."""
        return config.runtime_path(runtime, "paths", f"{self.name}_code")

    def installed(self, runtime: dict[str, Any], honour_off: bool = True) -> bool:
        if honour_off and components.off(self.name):
            return False
        py, model, code = self.python(runtime), self.model_dir(runtime), self.code_dir(runtime)
        return bool(
            py
            and model
            and py.is_file()
            and (model / STAMP).is_file()
            and all(((code if code and f.endswith(".py") else model) / f).is_file() for f in self.required)
        )

    def status(self) -> str:
        return "missing" if self.blocked() else self._status

    def _state(self, runtime: dict[str, Any]) -> str:
        if not self.installed(runtime):
            return "missing"
        return "idle"

    def available(self) -> bool:
        return self.status() in ("idle", "ready")

    def _device(self) -> str:
        if self._cpu or gpu_fallback.on_cpu(gpu_fallback.SPEECH):
            return "cpu"
        device = config.torch_device(self._runtime)
        return device if self.metal or device != "mps" else "cpu"

    def _ensure_client(self) -> WorkerClient:
        if self._client is None:
            model_dir = self.model_dir(self._runtime)
            python = self.python(self._runtime)
            code = self.code_dir(self._runtime)
            argv = [
                python,
                *isolated(),
                HERE / f"{self.name}_worker.py",
                "--model-dir",
                model_dir,
                *(["--code-dir", code] if code else []),
                "--device",
                self._device(),
            ]
            # The App Store app carries Chatterbox's word lists beside its Python; setup puts them with the weights.
            bundled = python.parent.parent / "pkuseg" if python else None
            env = child_env(
                HF_HUB_OFFLINE="1",
                TRANSFORMERS_OFFLINE="1",
                HF_HOME=str(model_dir / "hf-home"),
                PKUSEG_HOME=str(bundled if bundled and bundled.is_dir() else model_dir / "pkuseg"),
            )
            self._client = WorkerClient(self.name, argv, env, start_timeout=240.0)
            self._client.on_release.append(self._unloaded)
            self._client_device = argv[-1]
        return self._client

    def _unloaded(self) -> None:
        self._loaded = False

    def probe(self, runtime: dict[str, Any]) -> None:
        """Before the models load (the ``hello`` at start): installed or not, from the files alone."""
        if self._status == "missing":
            self._runtime = runtime
            self._status = self._state(runtime)

    async def load(self, runtime: dict[str, Any]) -> None:
        self._runtime = runtime
        self._status = self._state(runtime)

    async def release(self) -> None:
        if self._status in ("idle", "ready"):
            self._status = "paused"
        self._loaded = False
        if self._client is not None:
            await self._client.stop()

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()

    def _limits(self) -> dict[str, float | None]:
        return {"timeout": None, "stall": CPU_STALL_S} if self._device() == "cpu" else {"timeout": SYNTH_TIMEOUT_S}

    async def _call(self, op: str, params: dict[str, Any], **limits: Any) -> dict[str, Any]:
        client = self._ensure_client()
        try:
            try:
                return await client.call(op, params, **limits)
            except WorkerError as exc:
                if gpu_fallback.speech_failed(self._client_device, exc):
                    gpu_fallback.fall_back(gpu_fallback.SPEECH, f"{self.label} {op}: {exc.english}")
                elif exc.code != "no_vram" or self._device() not in worker_kit.GPUS:
                    raise
                return await self._on_cpu(op, params)
        except WorkerCancelled as exc:
            raise EngineError("cancelled", t("tts.cancelled")) from exc
        except WorkerError as exc:
            self.ran_short = exc.code in ("no_memory", "no_vram")
            raise exc.engine_error(t("backends.could_not_speak", model=self.label)) from exc
        except WorkerDied as exc:
            raise EngineError("internal", t("backends.stopped_speaking", model=self.label), str(exc)) from exc

    async def _on_cpu(self, op: str, params: dict[str, Any]) -> dict[str, Any]:
        log.warning("%s does not fit on the GPU: running it on the processor (much slower)", self.label)
        if self._client is not None:
            await self._client.stop()
        self._client, self._cpu, self._loaded = None, True, False
        client = self._ensure_client()
        try:
            if op != "load":
                self.last_load = await client.call("load", {}, timeout=LOAD_TIMEOUT_S)
                self._loaded = True
            return await client.call(op, params, **self._limits())
        except WorkerError as exc:
            if exc.code != "no_memory" or exc.permanent:
                raise
            raise WorkerError(
                "no_memory",
                f"{self.label} cannot run now: neither the graphics card nor the RAM has enough free memory for it. "
                "Close other programs, or pick another model.",
            ) from exc

    async def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        for other in _ALL:  # one of these models at a time: two of them do not fit beside OmniVoice on 12 GB
            if other is not self and other._client is not None and other._client.alive() and not other._client.busy():
                await other._client.stop()
                other._loaded = False
        t0 = time.time()
        self.last_load = await self._call("load", {}, timeout=LOAD_TIMEOUT_S)
        self._loaded, self._status = True, "ready"
        log.info("%s loaded in %.1fs: %s", self.label, time.time() - t0, self.last_load)

    async def _prompt(self, reference: str, lang: str, params: SynthParams) -> dict[str, Any]:
        """The clip and, when known, the stretch of it Whisper transcribed (start, end, text)."""
        if params.reference_text:
            return {"ref": reference, "ref_text": params.reference_text}
        from .omnivoice import OMNIVOICE, reference_for

        ref = reference_for(reference, lang)
        side = reflang.read_sidecar(ref)
        if self.transcript and side is None:
            await OMNIVOICE.inspect(str(ref), detect=False)
            side = reflang.read_sidecar(ref)
            if side is None:
                log.warning("%s: no transcript of %s; cloning from the audio only", self.label, ref)
        prompt: dict[str, Any] = {"ref": ref}
        if side and side.get("text") and side.get("end"):
            prompt.update(ref_text=str(side["text"]), start=float(side.get("start") or 0.0), end=float(side["end"]))
        return prompt

    def designers(self, lang: str) -> tuple[TtsBackend, ...]:
        own = super().designers(lang)
        return (self, DOTS) if self.designs and not own and lang in native.clips() else own

    def _check_ready(self, lang: str, params: SynthParams | None = None) -> None:
        self.check_allowed()
        if lang not in self.languages and not (params and params.timbre):
            raise EngineError("bad_request", f"{self.label} does not speak {lang!r}")
        if self._status in ("missing", "paused"):
            raise EngineError("not_ready", f"{self.label} is not available")

    async def design(self, text: str, lang: str, description: str, out_path: str | Path) -> str:
        if not self.designs:
            return await super().design(text, lang, description, out_path)
        lang = (lang or "").lower()
        self._check_ready(lang)
        if not self._loaded and self._device() in worker_kit.GPUS:
            # Loading beside OmniVoice, HolosTTS and RVC ran out of VRAM twice before it freed them (37 s on 12 GB).
            await stop_idle(self._ensure_client())
        await self._ensure_loaded()
        t0 = time.time()
        res = await self._call(
            "design", {"text": text, "lang": lang, "description": description, "out": str(out_path)}, **self._limits()
        )
        log.info("%s designed a voice in %s: %.2fs (%r)", self.label, lang, time.time() - t0, description)
        return str(res.get("out") or out_path)

    async def synthesize(self, text: str, lang: str, reference: str, params: SynthParams) -> str:
        lang = (lang or "").lower()
        self._check_ready(lang, params)
        await self._ensure_loaded()
        prompt = await self._prompt(reference, lang, params)
        style = self.styles.get(params.style or "")
        t0 = time.time()
        res = await self._call(
            "synth",
            {
                "text": marks.sounds(text, {}),
                "lang": lang,
                "out": params.out_path,
                **prompt,
                **({"style": style} if style else {}),
                **({"timbre": params.timbre} if params.timbre else {}),
                "quality": params.quality,
                "expressiveness": params.temperature,
            },
            **self._limits(),
        )
        out = str(res.get("out") or params.out_path)
        if abs(float(params.duration_factor or 1.0) - 1.0) > 0.01:
            await aio.run_io(_stretch, out, 1.0 / float(params.duration_factor))
        log.info(
            "%s %s: %.2fs for %.2fs of audio", self.label, lang, time.time() - t0, float(res.get("duration_s", 0.0))
        )
        return out


def _stretch(path: str, rate: float) -> None:
    x, sr = au.read_mono(path)
    done = media.time_stretch(x, sr, rate)
    if done is not None:
        au.write_wav(path, done[0], sr)


VOXCPM_LANGS = frozenset(
    {
        "ar",
        "my",
        "zh",
        "da",
        "nl",
        "en",
        "fi",
        "fr",
        "de",
        "el",
        "he",
        "hi",
        "id",
        "it",
        "ja",
        "km",
        "ko",
        "lo",
        "ms",
        "no",
        "pl",
        "pt",
        "ru",
        "es",
        "sw",
        "sv",
        "tl",
        "th",
        "tr",
        "vi",
    }
)
CHATTERBOX_LANGS = frozenset(
    {
        "ar",
        "da",
        "de",
        "el",
        "en",
        "es",
        "fi",
        "fr",
        "he",
        "hi",
        "it",
        "ja",
        "ko",
        "ms",
        "nl",
        "no",
        "pl",
        "pt",
        "ru",
        "sv",
        "sw",
        "tr",
        "zh",
    }
)
ZONOS_LANGS = frozenset(
    {
        "ar",
        "bg",
        "bn",
        "zh",
        "cs",
        "da",
        "de",
        "el",
        "en",
        "es",
        "fi",
        "fr",
        "gu",
        "he",
        "hi",
        "hu",
        "id",
        "it",
        "ja",
        "ka",
        "kn",
        "ko",
        "ml",
        "mr",
        "ms",
        "nl",
        "no",
        "or",
        "pa",
        "pl",
        "pt",
        "ro",
        "ru",
        "sk",
        "sv",
        "ta",
        "te",
        "th",
        "tl",
        "tr",
        "uk",
        "ur",
        "vi",
    }
)
DOTS_LANGS = frozenset(
    [
        "cs",
        "de",
        "el",
        "en",
        "es",
        "fi",
        "fr",
        "id",
        "it",
        "ja",
        "ko",
        "nl",
        "pl",
        "pt",
        "ro",
        "ru",
        "th",
        "tr",
        "uk",
        "vi",
        "zh",
        # Not in its authors' tests: no other model but OmniVoice speaks them, or not as clearly.
        "as",
        "ba",
        "be",
        "bs",
        "ca",
        "cy",
        "et",
        "eu",
        "fa",
        "gl",
        "gu",
        "hr",
        "is",
        "ka",
        "kk",
        "kn",
        "lt",
        "lv",
        "mk",
        "ml",
        "mn",
        "mr",
        "mt",
        "ne",
        "or",
        "pa",
        "sk",
        "sl",
        "sr",
        "ur",
        "uz",
        "yue",
    ]
)

QWEN_LANGS = frozenset({"de", "en", "es", "fr", "it", "ja", "ko", "pt", "ru", "zh"})

_ALL: list[WorkerBackend] = []

VOXCPM = WorkerBackend(
    "voxcpm",
    "VoxCPM2",
    VOXCPM_LANGS,
    ("model.safetensors", "audiovae.pth", "config.json"),
    transcript=True,
    designs=True,
    styles={"whisper": "whispering", "shout": "shouting", "sad": "sad", "happy": "happy", "angry": "angry"},
    # Measured: 5.7 GB of weights did not fit a 4 GB GTX 1650, and on the processor 8 GB of RAM was not enough.
)
CHATTERBOX = WorkerBackend(
    "chatterbox",
    "Chatterbox",
    CHATTERBOX_LANGS,
    ("t3_mtl23ls_v2.safetensors", "s3gen.pt", "ve.pt", "conds.pt"),
    transcript=False,
)
ZONOS = WorkerBackend(
    "zonos",
    "ZONOS3-Mini",
    ZONOS_LANGS,
    ("model.safetensors", "modeling_zonos3.py", "config.json"),
    transcript=False,
    styles={mark: mark for mark in ("whisper", "shout", "sad", "happy", "angry")},
    copies_accent=False,
    metal=False,  # on an M5 Pro the GPU took 0.6-1.8 s for a second of speech, the processor 0.17 s
)
DOTS = WorkerBackend(
    "dots",
    "dots.tts",
    DOTS_LANGS,
    ("model.safetensors", "vocoder.safetensors", "speaker_encoder.safetensors", "latent_stats.pt", "config.json"),
    transcript=True,
)
QWEN = WorkerBackend(
    "qwen",
    "Qwen3-TTS",
    QWEN_LANGS,
    (
        "model.safetensors",
        "config.json",
        "speech_tokenizer/model.safetensors",
        "design/model.safetensors",
        "design/config.json",
    ),
    transcript=True,
    designs=True,
)
_ALL += [VOXCPM, CHATTERBOX, ZONOS, DOTS, QWEN]
