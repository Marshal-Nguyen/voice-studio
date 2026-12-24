"""Redub transcription (Whisper, in the persistent speech worker) and translation (``translator.py``)."""

from __future__ import annotations

import itertools
import logging
import time
from pathlib import Path
from typing import Any

import numpy as np

from .. import aio, config, media, speech, translator
from ..backends import names
from ..i18n import t
from ..registry import EngineError
from . import langs

log = logging.getLogger("mimvox.redub.transcribe")

MODEL_TRANSCRIBE = speech.ASR_MODEL

Cancelled = speech.Cancelled


class Emit:
    """Stage-local percents as one monotonic ``redub.progress`` stream; ``ranges``: stage -> its (lo, hi) of 0-100."""

    def __init__(self, ctx: Any, job: str, ranges: dict[str, tuple[float, float]]) -> None:
        self.ctx, self.job, self.ranges = ctx, job, ranges
        self.last = 0.0
        self.first: dict[str, float] = {}

    def timings(self) -> dict[str, float]:
        order = sorted(self.first.items(), key=lambda kv: kv[1])
        now = time.time()
        return {
            name: round((order[k + 1][1] if k + 1 < len(order) else now) - start, 2)
            for k, (name, start) in enumerate(order)
        }

    def stage(self, name: str, pct: float, **extra: Any) -> None:
        self.first.setdefault(name, time.time())
        lo, hi = self.ranges[name]
        overall = lo + (hi - lo) * min(100.0, max(0.0, pct)) / 100.0
        self.last = max(self.last, overall)
        self.ctx.emit("redub.progress", {"stage": name, "pct": round(self.last, 1), **extra}, job=self.job)


def decode_16k(path: str | Path) -> tuple[np.ndarray, float]:
    audio, sr = media.read_audio(path, sr=16000)
    if len(audio) < 1600:
        raise EngineError("bad_request", t("redub.no_audible_audio"))
    return audio, len(audio) / float(sr)


def _save_npy(workdir: str | Path, audio: np.ndarray) -> Path:
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    npy = workdir / "audio16k.npy"
    np.save(npy, audio.astype(np.float32, copy=False))
    return npy


async def transcribe(
    worker: speech.SpeechWorker,
    audio: np.ndarray,
    language: str | None,
    workdir: str | Path,
    emit: Emit,
    use_omniasr: bool = False,
) -> dict[str, Any]:
    """-> ``{language, segments: [{start, end, text}], device, model}``, untrimmed."""
    npy = await aio.run_io(_save_npy, workdir, audio)
    t0 = time.time()
    try:
        res = await worker.transcribe(npy, language, emit.stage, use_omniasr)
    except speech.SpeechError as exc:
        raise exc.engine_error() from exc
    log.info(
        "%s on %s: %.1fs of audio, %d segment(s), %.1fs total",
        res.get("model") or MODEL_TRANSCRIBE,
        res.get("device"),
        len(audio) / 16000.0,
        len(res["segments"]),
        time.time() - t0,
    )
    return res


def clean_segments(raw: list[dict[str, Any]], duration: float) -> list[dict[str, Any]]:
    segments = []
    for seg in raw:
        text = str(seg["text"]).strip()
        if not text:
            continue
        segments.append(
            {
                "index": len(segments),
                "start": round(float(seg["start"]), 2),
                "end": round(min(float(seg["end"]), duration), 2),
                "text": text,
                "words": [w for w in seg.get("words") or [] if isinstance(w, list | tuple) and len(w) == 3],
            }
        )
    return segments


async def translate(
    ctx: Any,
    segments: list[dict[str, Any]],
    source_language: str,
    emit: Emit,
    target_language: str = "en",
    want: str | None = None,
) -> tuple[list[str], str]:
    """(the text of every segment in ``target_language``, the model). ``want`` None: the best installed."""
    if langs.translated(source_language) is None:
        raise EngineError("bad_request", t("redub.translation_from_unsupported", language=names.name(source_language)))
    language = langs.translated(target_language)
    if language is None:
        raise EngineError("bad_request", t("redub.translation_to_unsupported", language=names.name(target_language)))
    gaps = [max(0.0, float(b["start"]) - float(a["end"])) for a, b in itertools.pairwise(segments)]
    res = await translator.translate(
        config.data_dir(ctx).root,
        [s["text"] for s in segments],
        source_language,
        language,
        emit.stage,
        want=want,
        gaps=gaps,
        gpu=config.backend(ctx.runtime) != "cpu",
    )
    if res["untranslated"]:
        log.warning("segment(s) %s came back empty from the translator: the source text is kept", res["untranslated"])
    log.info(
        "%s %s->%s on the %s: %d segment(s), %d joined sentence(s), in %.1fs",
        res["model"],
        source_language,
        target_language,
        res["device"],
        len(segments),
        len(res["joined"]),
        res["elapsed_s"],
    )
    return res["texts"], res["model"]


async def run(
    ctx: Any,
    path: str | Path,
    language: str | None,
    translate_to: str | None,
    workdir: str | Path,
    emit: Emit,
    worker: speech.SpeechWorker,
    want: str | None = None,
) -> dict[str, Any]:
    emit.stage("decode", 0)
    audio, duration = await aio.run_io(decode_16k, path)
    emit.stage("decode", 100)
    use_omniasr = speech.omniasr_ready(config.data_dir(ctx).root, language)
    res = await transcribe(worker, audio, language, workdir, emit, use_omniasr)
    detected = langs.norm(res.get("language") or language or "")
    segments = clean_segments(res["segments"], duration)
    out: dict[str, Any] = {
        "language": detected,
        "duration_s": round(duration, 3),
        "segments": segments,
        "model": res.get("model") or MODEL_TRANSCRIBE,
        "translated": False,
        "source_language": detected,
    }
    if translate_to and detected != translate_to and segments:
        texts, model = await translate(ctx, segments, detected, emit, translate_to, want)
        for seg, text in zip(segments, texts):
            seg["source_text"] = seg["text"]
            seg["text"] = text
        out.update(translated=True, target_language=translate_to, translation_model=model)
    if "translate" in emit.ranges:
        emit.stage("translate", 100)
    return out
