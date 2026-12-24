"""HolosTTS backend for Ukrainian with exact word stress.

Runs in its own venv: its fork of ``ukrainian-word-stress`` has the same package name as the one the engine venv uses.
"""

from __future__ import annotations

import logging
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any

from .. import components, config, gpu_fallback, marks
from ..i18n import t
from ..registry import EngineError
from ..workerproc import WorkerCancelled, WorkerClient, WorkerDied, WorkerError, child_env, isolated
from . import SynthParams, TtsBackend

log = logging.getLogger("mimvox.holos")

WORKER = Path(__file__).absolute().parent / "holos_worker.py"
STAMP = ".mimvox-setup-ok"
REQUIRED = ("holos.pt", "voice_encoder.pt", "voices.pt")
VOICE_CACHE = 4
LOAD_TIMEOUT_S = 300.0
SYNTH_TIMEOUT_S = 600.0
# The decoder sums its phase in float64, which Arc cards lack in hardware; the driver emulates it (one cumsum a chunk).
XPU_FP64 = {"IGC_EnableDPEmulation": "1", "OverrideDefaultFP64Settings": "1"}


def holos_python(runtime: dict[str, Any]) -> Path | None:
    return config.runtime_path(runtime, "python", "holos")


def holos_model_dir(runtime: dict[str, Any]) -> Path | None:
    d = config.runtime_path(runtime, "paths", "holos_model")
    if d:
        return d
    root = config.runtime_root(runtime)
    return root / "models" / "holos" if root else None


def installed(runtime: dict[str, Any], honour_off: bool = True) -> bool:
    if honour_off and components.off("ukrainian"):
        return False
    py, model = holos_python(runtime), holos_model_dir(runtime)
    return bool(
        py and model and py.is_file() and (model / STAMP).is_file() and all((model / f).is_file() for f in REQUIRED)
    )


class HolosBackend(TtsBackend):
    name = "holos"
    label = "HolosTTS"
    component = "ukrainian"
    languages = frozenset({"uk"})

    def __init__(self) -> None:
        self._client: WorkerClient | None = None
        self._runtime: dict[str, Any] = {}
        self._cpu = False
        self._device = ""
        self._status = "missing"
        self._loaded_once = False
        self._warm: OrderedDict[tuple, None] = OrderedDict()
        self.last_load: dict[str, Any] = {}

    def status(self) -> str:
        return "missing" if self.blocked() else self._status

    def available(self) -> bool:
        return self.status() in ("ready", "idle")

    def probe(self, runtime: dict[str, Any]) -> None:
        if not self._loaded_once and installed(runtime):
            self._status = "loading"

    def _ensure_client(self, runtime: dict[str, Any]) -> WorkerClient:
        if self._client is None:
            on_cpu = self._cpu or gpu_fallback.on_cpu(gpu_fallback.SPEECH)
            self._device = "cpu" if on_cpu else config.torch_device(runtime)
            argv = [
                holos_python(runtime),
                *isolated(),
                WORKER,
                "--model-dir",
                holos_model_dir(runtime),
                "--device",
                self._device,
                "--voice-cache",
                str(VOICE_CACHE),
            ]
            env = child_env(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", **(XPU_FP64 if self._device == "xpu" else {}))
            self._client = WorkerClient("holos", argv, env, start_timeout=240.0)
            self._client.on_release.append(self._warm.clear)
        return self._client

    async def load(self, runtime: dict[str, Any]) -> None:
        """Loads nothing yet: the model goes onto the GPU with the first Ukrainian request, so it does not take 2.8 GB
        beside OmniVoice on a card that has room for one of them."""
        self._loaded_once = True
        self._runtime = runtime
        if not installed(runtime):
            self._status = "missing"
            if self.blocked():
                log.info("HolosTTS is left out: its licence is for non-commercial use only")
                return
            log.info("Ukrainian speech (HolosTTS) is not installed: OmniVoice speaks Ukrainian when installed")
            return
        self._status = "idle"

    async def _ensure_loaded(self) -> None:
        self.check_allowed()
        if self._status == "ready" and self._client is not None and self._client.alive():
            return
        if not installed(self._runtime):
            self._status = "missing"
            raise EngineError("not_ready", t("tts.ukrainian_not_installed"))
        self._status = "loading"
        try:
            self.last_load = await self._call("load", {}, timeout=LOAD_TIMEOUT_S)
        except EngineError:
            self._status = "idle"
            raise
        self._status = "ready"
        log.info("HolosTTS ready: %s", self.last_load)

    async def _call(self, op: str, params: dict[str, Any], timeout: float) -> dict[str, Any]:
        """A request to the worker; with no room on the GPU after the other workers made room, it runs on the CPU."""
        client = self._ensure_client(self._runtime)
        try:
            try:
                return await client.call(op, params, timeout=timeout)
            except WorkerError as exc:
                if gpu_fallback.speech_failed(self._device, exc):
                    gpu_fallback.fall_back(gpu_fallback.SPEECH, f"HolosTTS {op}: {exc.english}")
                elif exc.code != "no_vram" or self._cpu:
                    raise
                return await self._on_cpu(op, params, timeout)
        except WorkerCancelled as exc:
            raise EngineError("cancelled", t("tts.cancelled")) from exc
        except WorkerError as exc:
            raise exc.engine_error(t("backends.ukrainian_failed")) from exc
        except WorkerDied as exc:
            raise EngineError("internal", t("backends.ukrainian_stopped"), str(exc)) from exc

    async def _on_cpu(self, op: str, params: dict[str, Any], timeout: float) -> dict[str, Any]:
        log.warning("HolosTTS does not fit on the GPU: running it on the processor (slower)")
        if self._client is not None:
            await self._client.stop()
        self._client, self._cpu = None, True
        self._warm.clear()
        client = self._ensure_client(self._runtime)
        try:
            if op != "load":
                self.last_load = await client.call("load", {}, timeout=LOAD_TIMEOUT_S)
            return await client.call(op, params, timeout=None)
        except WorkerError as exc:
            if exc.code != "no_memory" or exc.permanent:
                raise
            raise WorkerError(
                "no_memory",
                t("worker.oom.neither", label=t("worker.label.holos")),
            ) from exc

    async def release(self) -> None:
        if self._status in {"ready", "loading", "idle"}:
            self._status = "paused"
        self._warm.clear()
        if self._client is not None:
            await self._client.stop()

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()

    async def synthesize(self, text: str, lang: str, reference: str, params: SynthParams) -> str:
        if (lang or "").lower() != "uk":
            raise EngineError("bad_request", f"HolosTTS speaks Ukrainian only, not {lang!r}")
        await self._ensure_loaded()
        text = marks.sounds(text, {})
        ref = _reference_for(reference)
        speed = 1.0 / max(0.5, min(2.0, float(params.duration_factor or 1.0)))
        t0 = time.time()
        res = await self._call(
            "synth", {"text": text, "ref": ref, "out": params.out_path, "speed": round(speed, 4)}, SYNTH_TIMEOUT_S
        )
        self._mark_warm(ref)
        log.info("HolosTTS: %.2fs for %.2fs of audio", time.time() - t0, float(res.get("duration_s", 0.0)))
        return str(res.get("out") or params.out_path)

    async def warm(self, reference: str) -> None:
        if self._client is None or self.status() != "ready":
            return
        ref = _reference_for(reference)
        try:
            await self._client.call("warm", {"ref": ref}, timeout=SYNTH_TIMEOUT_S)
        except (WorkerError, WorkerDied, WorkerCancelled) as exc:
            log.warning("HolosTTS could not warm %s: %s", ref, exc)
            return
        self._mark_warm(ref)

    async def stress(self, text: str) -> dict[str, Any]:
        await self._ensure_loaded()
        try:
            return await self._call("stress", {"text": text}, SYNTH_TIMEOUT_S)
        except EngineError as exc:
            if exc.code == "cancelled":
                raise
            raise EngineError("internal", t("backends.stress_failed"), exc.message) from exc

    def _mark_warm(self, ref: str | Path) -> None:
        sig = _sig(ref)
        if sig is None:
            return
        self._warm[sig] = None
        self._warm.move_to_end(sig)
        while len(self._warm) > VOICE_CACHE:
            self._warm.popitem(last=False)

    def count_tokens(self, text: str) -> int:
        return max(1, len(text) // 3)

    def is_warm(self, reference: str) -> bool:
        sig = _sig(_reference_for(reference))
        return sig is not None and sig in self._warm

    def forget_reference(self) -> None:
        self._warm = OrderedDict()


def _reference_for(reference: str | Path) -> Path:
    reference = Path(reference)
    alt = reference.parent / "reference_uk.wav"
    return alt if alt.is_file() else reference


def _sig(path: str | Path) -> tuple | None:
    path = Path(path)
    try:
        st = path.stat()
    except OSError:
        return None
    return (path.absolute(), st.st_mtime_ns, st.st_size)


HOLOS = HolosBackend()
