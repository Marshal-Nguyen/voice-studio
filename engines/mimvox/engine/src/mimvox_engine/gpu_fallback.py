"""The parts that run on the processor for this session although an Intel GPU was found (``hello``'s
``device.cpu_fallback``)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from . import config, worker_kit

log = logging.getLogger("mimvox.gpu_fallback")

ALL = "all"
SPEECH = "speech"
VOICE_TRAINING = "voice_training"
PARTS = (ALL, SPEECH, VOICE_TRAINING)

_parts: list[str] = []
_xpu = False
_emit: Callable[[str, dict[str, Any]], None] | None = None


def configure(runtime: dict[str, Any], emit: Callable[[str, dict[str, Any]], None] | None) -> None:
    global _xpu, _emit
    _xpu = config.backend(runtime) == "xpu"
    _emit = emit
    _parts[:] = [p for p in PARTS if p in config.cpu_fallback(runtime)]


def parts() -> list[str]:
    return list(_parts)


def on_cpu(part: str) -> bool:
    return ALL in _parts or part in _parts


def on_xpu(part: str) -> bool:
    """The part is meant to run on the Intel GPU this session."""
    return _xpu and not on_cpu(part)


def device_failed(part: str, error: BaseException | str) -> bool:
    """True when ``error`` is the Intel GPU failing while ``part`` runs on it, not running out of memory."""
    return on_xpu(part) and worker_kit.is_device_error(error)


def speech_failed(device: str, exc: Exception) -> bool:
    """A speech model's worker on the Intel GPU failed a request there (``WorkerError`` ``internal``); each model
    moves by itself, so this holds also after another one moved."""
    english = getattr(exc, "english", str(exc))
    return _xpu and device == "xpu" and getattr(exc, "code", "") == "internal" and worker_kit.is_device_error(english)


def fall_back(part: str, why: str) -> None:
    """``part`` runs on the processor for the rest of the session; the app is told, the reason goes to the log."""
    if on_cpu(part):
        return
    log.error("the Intel GPU failed for %s, which runs on the processor from now on: %s", part, why)
    _parts.append(part)
    if _emit is not None:
        _emit("device.cpu_fallback", {"parts": parts()})
