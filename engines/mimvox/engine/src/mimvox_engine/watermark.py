"""The mark in the sound and the ``AI_TAG`` comment on generated speech."""

from __future__ import annotations

import asyncio
import threading
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from . import aio, licence, loudmark, media
from . import audio_util as au
from .i18n import t
from .registry import Context, EngineError, failure, method, system_error

MIN_S = 0.1
_running: dict[str, threading.Event] = {}  # set: the job is to stop


class _Stopped(Exception):
    pass


def _mark_clip(x: np.ndarray, sr: int, number: int) -> np.ndarray:
    return loudmark.add(x, sr, number) if len(x) >= MIN_S * sr else x


def _mark(path: Path, number: int) -> None:
    info = sf.info(path)
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    au.write_wav(path, _mark_clip(x, sr, number).T, sr, ai_generated=True, subtype=info.subtype)


def _failed(exc: Exception) -> EngineError:
    detail = f"{type(exc).__name__}: {exc}"
    return system_error(exc) or EngineError("internal", t("watermark.failed"), detail)


async def mark(path: str | Path) -> None:
    """Marks and tags the WAV ``path`` in place."""
    try:
        await aio.run_io(_mark, Path(path), licence.number())
    except Exception as exc:
        raise _failed(exc) from exc


async def mark_clip(x: np.ndarray, sr: int) -> np.ndarray:
    """``x`` marked, without a file."""
    try:
        return await aio.run_io(_mark_clip, x, sr, licence.number())
    except Exception as exc:
        raise _failed(exc) from exc


def _check(path: Path, stop: threading.Event, tick: loudmark.Tick) -> dict[str, Any]:
    def go_on() -> None:
        if stop.is_set():
            raise _Stopped

    def ticked(stage: str, done: float) -> None:
        go_on()
        tick(stage, done)

    def label(number: int) -> str | None:
        return licence.label(number) if number else None

    with media.Stretches(path, loudmark.SR, go_on) as sound:
        marks, seconds = loudmark.find(lambda *at: loudmark.mono(sound.read(*at)), sound.duration_s, ticked)
    numbers = {m.number for m in marks}
    tag = media.own_tag(path)
    return {
        "found": bool(marks) or tag is not None,
        "readable": bool(marks),
        "licence": label(*numbers) if len(numbers) == 1 else None,
        "tag": licence.read_label(au.tag_licences(tag)),
        "marks": [{"licence": label(m.number), "start": m.start, "end": m.end} for m in marks],
        "seconds": round(seconds, 3),
    }


async def _run(ctx: Context, job: str, path: Path, stop: threading.Event) -> None:
    shown, searched = (-1, ""), False

    def tick(stage: str, done: float) -> None:
        nonlocal shown, searched
        searched = searched or stage == "search"
        low, high = (50, 90) if stage == "search" else (90, 100) if searched else (0, 50)
        now = (max(shown[0], int(low + (high - low) * done)), stage)
        if now != shown:
            shown = now
            ctx.emit("watermark.progress", {"stage": stage, "pct": now[0]}, job=job)

    def end(event: str, data: dict[str, Any]) -> None:
        _running.pop(job, None)  # free before the app can see the end and start the next one
        ctx.emit(event, data, job=job)

    work = asyncio.ensure_future(aio.run_io(_check, path, stop, tick))
    try:
        await asyncio.wait([work])  # unlike awaiting it, leaves the thread alone when this job is cancelled
        if stop.is_set():
            raise _Stopped
        end("watermark.done", work.result())
    except (_Stopped, asyncio.CancelledError):  # watermark.cancel, or the engine closing
        stop.set()
        await asyncio.gather(work, return_exceptions=True)
        end("watermark.error", {"code": "cancelled", "message": t("watermark.cancelled")})
    except Exception as exc:
        end("watermark.error", failure(exc, t("watermark.not_checked")))


@method("watermark.read")
async def watermark_read(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    path = await aio.run_io(media._check_file, params.get("path"))
    if _running:
        raise EngineError("busy", t("watermark.busy"))

    stop = threading.Event()

    async def run(job: str) -> None:
        await _run(ctx, job, path, stop)

    job = ctx.start_job(run)
    _running[job] = stop
    return {"job": job}


@method("watermark.cancel")
async def watermark_cancel(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    job = params.get("job")
    if job is not None and not isinstance(job, str):
        raise EngineError("bad_request", "'job' must be a job id")
    hit = [stop for j, stop in _running.items() if job in (None, j)]
    for stop in hit:
        stop.set()  # not ctx.cancel, which ends a job that has not begun without an event
    return {"cancelled": bool(hit)}
