"""Client of the speech worker (Whisper, Mel-Band RoFormer, Inworld Voice Isolator); its requests run one at a
time in a queue."""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import components, gpu_fallback, omniasr
from .i18n import t
from .registry import EngineError
from .workerproc import WorkerCancelled, WorkerClient, WorkerDied, WorkerError, child_env, isolated

log = logging.getLogger("mimvox.speech")

WORKER = Path(__file__).absolute().parent / "speech_worker.py"
ASR_MODEL = "turbo"
START_TIMEOUT_S = 120.0
OP_TIMEOUT_S = 900.0
SEPARATOR_FILE = Path("mel-band-roformer") / "MelBandRoformer.ckpt"
ASR_FILE = Path("whisper") / "large-v3-turbo.pt"
DENOISE_FILE = Path("voice-isolator") / "denoiser.safetensors"


def separator_path(data_root: str | Path) -> Path:
    return Path(data_root) / "runtime" / "models" / SEPARATOR_FILE


def asr_path(data_root: str | Path) -> Path:
    return Path(data_root) / "runtime" / "models" / ASR_FILE


def omniasr_path(data_root: str | Path) -> Path:
    return Path(data_root) / "runtime" / "models" / omniasr.DIR / "model.safetensors"


def omniasr_ready(data_root: str | Path, language: str | None) -> bool:
    """Omnilingual writes ``language`` down instead of Whisper: one of its languages, installed and turned on."""
    return language in omniasr.LANGUAGES and not components.off("omniasr") and omniasr_path(data_root).is_file()


def denoiser_path(data_root: str | Path) -> Path | None:
    path = Path(data_root) / "runtime" / "models" / DENOISE_FILE
    return path if path.is_file() else None


class Cancelled(Exception):
    pass


class SpeechError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def engine_error(self) -> EngineError:
        if self.code in ("no_memory", "no_vram"):
            return EngineError("no_memory", self.message)
        if self.code == "disk_full":
            return EngineError("internal", self.message)
        if self.code in ("model_missing", "bad_request"):
            return EngineError("not_ready" if self.code == "model_missing" else self.code, self.message)
        return EngineError("internal", t("speech.unprocessable"), self.message)


Progress = Callable[[str, float], None]


def _on_cpu(params: dict[str, Any]) -> dict[str, Any]:
    return {"allow_cuda": False, **({"gpu": None} if "gpu" in params else {})}


class SpeechWorker:
    def __init__(self, models_root: str | Path, allow_cuda: bool, mps: bool = False) -> None:
        self.models_root = models_root
        self.allow_cuda = allow_cuda
        self.mps = mps
        env = child_env(TRANSFORMERS_OFFLINE="1", HF_HUB_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
        # -I: do not put the script directory (engine modules such as config.py) on sys.path.
        self.client = WorkerClient(
            "speech",
            [sys.executable, *isolated(), WORKER, "--models-root", models_root],
            env,
            start_timeout=START_TIMEOUT_S,
        )
        # Background separations (a Redub preload) that release_gpu may stop.
        self.background_tags: set[str] = set()

    @property
    def last_error(self) -> str | None:
        return self.client.last_error

    def alive(self) -> bool:
        return self.client.alive()

    async def request(
        self,
        op: str,
        params: dict[str, Any] | None = None,
        progress: Progress | None = None,
        timeout: float = OP_TIMEOUT_S,
        start: bool = True,
    ) -> dict[str, Any]:
        """Cancel by cancelling the awaiting task. An op the Intel GPU fails runs again on the processor, where
        speech stays for the session."""
        params = dict(params or {})
        params.setdefault("allow_cuda", self.allow_cuda)
        if gpu_fallback.on_cpu(gpu_fallback.SPEECH):
            params.update(_on_cpu(params))
        cb = None
        if progress is not None:

            def cb(p: dict[str, Any]) -> None:
                progress(str(p.get("stage")), float(p.get("pct", 0.0)))

        try:
            try:
                return await self.client.call(op, params, cb, timeout=timeout, start=start)
            except WorkerError as exc:
                on_gpu = bool(params.get("allow_cuda") or params.get("gpu"))
                if not on_gpu or not gpu_fallback.speech_failed("xpu", exc):
                    raise
                gpu_fallback.fall_back(gpu_fallback.SPEECH, f"{op}: {exc.english}")
                await self.client.stop()
                return await self.client.call(op, {**params, **_on_cpu(params)}, cb, timeout=timeout, start=start)
        except WorkerCancelled:
            raise Cancelled from None
        except WorkerError as exc:
            raise SpeechError(exc.code, exc.message) from None
        except WorkerDied as exc:
            log.error("the speech worker keeps crashing: %s", exc)
            raise SpeechError("internal", t("speech.keeps_stopping")) from None

    async def prepare(self) -> dict[str, Any]:
        return await self.request("load_asr", {"model": ASR_MODEL})

    async def transcribe(
        self, audio_npy: str, language: str | None, progress: Progress | None, use_omniasr: bool = False
    ) -> dict[str, Any]:
        params = {"audio": audio_npy, "language": language, "model": ASR_MODEL, "omniasr": use_omniasr}
        return await self.request("transcribe", params, progress)

    async def detect_language(
        self, audio_npy: str | Path, windows: list[list[float]], allow_cuda: bool | None = None
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"audio": audio_npy, "windows": windows, "model": ASR_MODEL}
        if allow_cuda is not None:
            params["allow_cuda"] = bool(allow_cuda) and self.allow_cuda
        return await self.request("detect_language", params)

    async def separate_vocals(
        self,
        audio_npy: str | Path,
        out_npy: str | Path,
        seconds: float,
        progress: Progress | None,
        allow_cuda: bool | None = None,
        background_out: str | Path | None = None,
        tag: str | None = None,
    ) -> dict[str, Any]:
        """``tag`` marks a background run that ``release_gpu`` may stop while the tag is in ``background_tags``."""
        params: dict[str, Any] = {"audio": audio_npy, "out": out_npy, "mps": self.mps}
        if background_out:
            params["background_out"] = background_out
        if tag:
            params["tag"] = tag
        if allow_cuda is not None:
            params["allow_cuda"] = bool(allow_cuda) and self.allow_cuda
        return await self.request("separate_vocals", params, progress, timeout=OP_TIMEOUT_S + 20.0 * seconds)

    async def denoise(self, audio: str | Path, out: str | Path, seconds: float, gpu: str) -> dict[str, Any]:
        """``gpu`` a torch device ("cuda", "xpu", "mps"): the voice isolator runs on a graphics card only."""
        params = {"audio": audio, "out": out, "gpu": gpu}
        return await self.request("denoise", params, timeout=OP_TIMEOUT_S + 6.0 * seconds)

    async def release_gpu(self) -> None:
        """A running background preload is asked to stop first, so the caller does not wait for it."""
        if not self.alive():
            return
        self.client.cancel_current("load_asr")
        self.client.cancel_current("separate_vocals", lambda msg: msg.get("tag") in self.background_tags)
        try:
            await self.request("release_gpu", timeout=120.0, start=False)
        except (SpeechError, Cancelled):
            log.exception("could not release the speech worker's GPU memory")

    async def status(self) -> dict[str, Any] | None:
        if not self.alive():
            return None
        try:
            return await self.request("status", timeout=30.0, start=False)
        except (SpeechError, Cancelled):
            return None

    async def stop(self) -> None:
        await self.client.stop()


_WORKER: SpeechWorker | None = None


def get(runtime: dict[str, Any], data_root: str | Path) -> SpeechWorker:
    global _WORKER
    if _WORKER is None:
        from . import config

        _WORKER = SpeechWorker(
            Path(data_root) / "runtime" / "models", config.gpu(runtime), config.torch_device(runtime) == "mps"
        )
    return _WORKER


async def yield_gpu() -> None:
    if _WORKER is not None:
        await _WORKER.release_gpu()


async def shutdown() -> None:
    if _WORKER is not None:
        await _WORKER.stop()
