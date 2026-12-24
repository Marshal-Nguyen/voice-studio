"""Noise removal while a take is being recorded: the app appends the samples to a file and calls ``recording.live``
after each piece, so the take's copy without noise is ready when it is saved."""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np

from .. import aio, components, config, denoise, speech
from ..registry import EngineError, method

log = logging.getLogger("mimvox.dataset")
IDLE_S = 600.0

_guard = threading.Lock()
_streams: dict[str, _Live] = {}
_finished: set[str] = set()


class _Live:
    def __init__(self, stream: denoise.Stream, path: Path) -> None:
        self.stream = stream
        self.path = path
        self.read = 0
        self.lock = threading.Lock()
        self.touched = time.monotonic()

    def feed(self, frames: int | None) -> None:
        """Reads the file from where the last call stopped up to ``frames`` samples, or to its end."""
        with self.path.open("rb") as f:
            f.seek(self.read * 4)
            want = -1 if frames is None else max(frames - self.read, 0) * 4
            data = f.read(want)
        x = np.frombuffer(data[: len(data) // 4 * 4], dtype="<f4")
        self.stream.push(x)
        self.read += len(x)
        self.touched = time.monotonic()


def better_on(data_root: str | Path) -> bool:
    """Inworld Voice Isolator is installed and on: it cleans takes instead of DPDFNet2."""
    return not components.off("better_noise_removal") and speech.denoiser_path(data_root) is not None


def _drop_idle() -> None:
    now = time.monotonic()
    for key in [k for k, v in _streams.items() if now - v.touched > IDLE_S]:
        _streams.pop(key).path.unlink(missing_ok=True)


def _feed(key: str, path: Path, rate: int, frames: int, model: Path) -> bool:
    """False once the take was saved: its stream and file are gone."""
    with _guard:
        _drop_idle()
        live = _streams.get(key)
        if live is None:
            if key in _finished or not path.is_file():
                return False
            live = _streams[key] = _Live(denoise.Stream(model, rate), path)
    with live.lock:
        if not live.path.is_file():
            return False
        live.feed(frames)
    return True


@method("recording.live")
async def recording_live(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    key, path, rate, frames = params.get("id"), params.get("path"), params.get("sample_rate"), params.get("frames")
    if not isinstance(key, str) or not key or not isinstance(path, str) or not path:
        raise EngineError("bad_request", "Missing 'id' or 'path'.")
    if not isinstance(rate, int) or rate < 8000 or not isinstance(frames, int) or frames < 0:
        raise EngineError("bad_request", "Missing or invalid 'sample_rate' or 'frames'.")
    data = config.data_dir(ctx)
    model = denoise.model_path(data.root)
    if model is None or better_on(data.root):
        return {"live": False}
    return {"live": await aio.run_io(_feed, key, Path(path), rate, frames, model)}


def finish(key: str) -> np.ndarray | None:
    """The whole take without noise at 48 kHz, or None when no stream has that id. The file is deleted."""
    with _guard:
        live = _streams.pop(key, None)
        _finished.add(key)
    if live is None:
        return None
    try:
        with live.lock:
            live.feed(None)
            return live.stream.finish()
    except (OSError, ValueError) as exc:
        log.warning("live noise removal of %s failed: %s", key, exc)
        return None
    finally:
        live.path.unlink(missing_ok=True)
