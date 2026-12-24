"""Redub methods. Job-starting handlers are ``async`` so taking the one GPU slot on the engine loop is atomic."""

from __future__ import annotations

import asyncio
import importlib.util
import logging
import re
import shutil
import time
from pathlib import Path
from typing import Any

import numpy as np

from .. import (
    accent,
    aio,
    backends,
    config,
    dubmix,
    licence,
    media,
    pathcheck,
    reflang,
    results,
    rvc,
    speech,
    translator,
    tts,
    videoexport,
    voices,
    zsvc,
)
from .. import audio_util as au
from ..backends import names
from ..i18n import t
from ..registry import Context, EngineError, failure, method
from . import langs, render, subtitles, transcribe, video

log = logging.getLogger("mimvox.redub")

_LANG = re.compile(r"^[a-z]{2,3}$")
MAX_SEGMENTS = 5000


def _path(params: dict[str, Any]) -> Path:
    p = params.get("path")
    if not isinstance(p, str) or not p:
        raise EngineError("bad_request", "'path' must be a file path")
    return config.input_file(p, "path", t("redub.file_gone"))


def _num(params: dict[str, Any], key: str, default: float, lo: float, hi: float) -> float:
    v = params.get(key, default)
    if v is None:
        v = default
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise EngineError("bad_request", f"'{key}' must be a number")
    return min(hi, max(lo, float(v)))


def _models_not_loading() -> None:
    st = tts.models_status()
    if "loading" in st.values() or "paused" in st.values():
        raise EngineError("not_ready", t("redub.models_loading"), reason="loading")


def _reg_job(
    ctx: Context, fn: Any, error_event: str = "redub.error", speech_job: bool = False, exclusive: bool = True
) -> str:
    """A job that does not use the speech worker (``speech_job=False``) first has it hand its GPU memory back; one that
    is not ``exclusive`` runs beside a book or a generation (ffmpeg only)."""

    async def run(job: str) -> None:
        def finish(event: str, payload: dict[str, Any]) -> None:
            tts.release_job(job)  # free the slot before the app can see the end of this job
            ctx.emit(event, payload, job=job)

        try:
            if not speech_job:
                await speech.yield_gpu()
            await fn(job, finish)
        except (asyncio.CancelledError, transcribe.Cancelled):
            finish(error_event, {"code": "cancelled", "message": t("redub.cancelled")})
        except speech.SpeechError as exc:
            finish(error_event, exc.engine_error().payload())
        except Exception as exc:
            finish(error_event, failure(exc, t("redub.failed")))
        finally:
            tts.release_job(job)

    return tts.start_exclusive(ctx, run) if exclusive else ctx.start_job(run)


@method("redub.probe")
def redub_probe(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    path = _path(params)
    info = media.probe(path)
    out = {k: info[k] for k in ("duration_s", "sample_rate", "channels", "has_audio", "has_video", "format")}
    out["preview_path"] = _preview(config.data_dir(ctx), path) if info["has_audio"] else None
    return out


def _preview(data: config.DataDir, path: Path) -> Path | None:
    """The app plays only WAV: the source decoded to 16-bit WAV in <data>/tmp, cached per file state."""
    dst = data.tmp / f"redub_preview_{video.file_key(path)}.wav"
    if not dst.is_file():
        part = dst.with_name(dst.name + ".part.wav")
        try:
            media.decode_to_wav(path, part, render.SR)
            part.replace(dst)
        except EngineError:
            return None
        finally:
            part.unlink(missing_ok=True)
    return dst


@method("redub.cancel")
async def redub_cancel(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    job = params.get("job")
    if not isinstance(job, str):
        raise EngineError("bad_request", "'job' is required")
    ctx.cancel(job)
    return {}


def _language(params: dict[str, Any], key: str, default: str = "auto") -> str | None:
    lang = params.get(key, default)
    lang = default if lang in (None, "") else lang
    if not isinstance(lang, str) or (lang != "auto" and not _LANG.match(lang.lower())):
        raise EngineError("bad_request", f'\'{key}\' must be "auto" or a language code such as "en"')
    return None if lang == "auto" else langs.norm(lang)


def target_language(value: Any, key: str) -> str:
    if not isinstance(value, str) or not _LANG.match(langs.norm(value)):
        raise EngineError("bad_request", f"'{key}' must be a language code such as \"en\"")
    code = langs.norm(value)
    speaks = backends.for_language(code) is not None
    if langs.translated(code) and not speaks and (advice := backends.commercial_advice(code)):
        raise EngineError("bad_request", advice)
    if langs.translated(code) is None or not speaks:
        ok = ", ".join(sorted(c for c in backends.languages() if langs.translated(c)))
        raise EngineError("bad_request", f"'{key}': cannot translate to {code!r} (targets: {ok})")
    return code


def _translate_to(params: dict[str, Any]) -> str | None:
    to = params.get("translate_to")
    legacy = params.get("translate_to_en", False)
    if not isinstance(legacy, bool):
        raise EngineError("bad_request", "'translate_to_en' must be true or false")
    if to in (None, ""):
        return "en" if legacy else None
    return target_language(to, "translate_to")


def _translator(params: dict[str, Any]) -> str | None:
    tr = params.get("translator")
    if tr in (None, ""):
        return None
    if tr not in translator.MODELS:
        raise EngineError("bad_request", f"'translator' must be one of {', '.join(translator.MODELS)}")
    return str(tr)


def _check_speech_ready(data: config.DataDir, translate: bool) -> None:
    _models_not_loading()
    if importlib.util.find_spec("whisper") is None:
        raise EngineError("not_ready", t("redub.whisper_missing"), "openai-whisper is not installed")
    if translate and not translator.installed(data.root):
        raise EngineError("not_ready", t("redub.translation_missing"))


@method("redub.prepare")
async def redub_prepare(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    path = await aio.run_io(_path, params)
    data = config.data_dir(ctx)
    sep = params.get("separate")
    if sep is not None and not isinstance(sep, bool):
        raise EngineError("bad_request", "'separate' must be true or false")
    if sep is None:
        sep = await aio.run_io(lambda: bool(media.probe(path).get("has_video")))
    sep = sep and await aio.run_io(video.installed, data)
    warm = importlib.util.find_spec("whisper") is not None
    if "paused" in tts.models_status().values():
        return {"warming": False, "separating": False, "reason": "paused"}
    if tts.is_busy():
        return {"warming": False, "separating": False, "reason": "busy"}
    if not warm and not sep:
        return {"warming": False, "separating": False, "reason": "unavailable"}
    warm = warm and not _PREPARING[0]  # one Whisper preload at a time
    if warm:
        _PREPARING[0] = True
    aio.spawn(_prepare(ctx, data, path, sep, warm), name="redub-prepare")
    return {"warming": True, "separating": sep}


async def _prepare(ctx: Context, data: config.DataDir, path: Path, separate: bool, warm: bool) -> None:
    t0 = time.time()
    out: dict[str, Any] = {"ok": True}
    try:
        # The speech model may still be loading at engine start: do not compete with it.
        await tts.wait_settled(180.0)
        if "paused" in tts.models_status().values():
            ctx.emit("redub.prepared", {"ok": False, "message": t("redub.gpu_training")})
            return
        if separate:
            try:
                stems = await video.separate(ctx, data, path, background=True)
                out.update(separated=True, separation_s=stems.total_s, separation_device=stems.device)
            except speech.Cancelled:
                out.update(separated=False, separation_note=t("redub.separation_gave_way"))
            except speech.SpeechError as exc:
                log.warning("preload separation failed: %s", exc.message)
                out.update(separated=False, separation_note=exc.engine_error().message)
        if warm:
            res = await speech.get(ctx.runtime, data.root).prepare()
            out.update(device=res.get("device"), model=res.get("model"))
        out["elapsed_s"] = round(time.time() - t0, 2)
        ctx.emit("redub.prepared", out)
    except speech.Cancelled:
        ctx.emit("redub.prepared", {**out, "ok": False, "message": t("redub.prepare_gave_way")})
    except Exception as exc:
        log.warning("prepare failed: %s", exc)
        ctx.emit("redub.prepared", {**out, "ok": False, **failure(exc, t("redub.prepare_failed"))})
    finally:
        if warm:
            _PREPARING[0] = False


_PREPARING = [False]  # loop-thread state


@method("redub.transcribe")
async def redub_transcribe(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    path = await aio.run_io(_path, params)
    lang = _language(params, "language")
    translate_to = _translate_to(params)
    want = _translator(params)
    if translate_to and lang == translate_to:
        translate_to = None
    data = config.data_dir(ctx)
    await aio.run_io(_check_speech_ready, data, translate_to is not None)

    async def work(job: str, finish: Any) -> None:
        ranges = (
            {"decode": (0, 5), "load_model": (5, 25), "transcribe": (25, 80), "translate": (80, 100)}
            if translate_to
            else {"decode": (0, 5), "load_model": (5, 30), "transcribe": (30, 100)}
        )
        emit = transcribe.Emit(ctx, job, ranges)
        t0 = time.time()
        workdir = data.tmp / job
        try:
            result = await transcribe.run(
                ctx, path, lang, translate_to, workdir, emit, speech.get(ctx.runtime, data.root), want
            )
        finally:
            await aio.run_io(pathcheck.remove_tree, workdir, ignore_errors=True)
        log.info("job %s: transcript with %d segment(s) in %.1fs", job, len(result["segments"]), time.time() - t0)
        finish("redub.transcript", result)

    return {"job": _reg_job(ctx, work, speech_job=True)}


def _segments(params: dict[str, Any], mode: str = "respeak") -> list[dict[str, Any]]:
    raw = params.get("segments")
    if not isinstance(raw, list) or not raw:
        raise EngineError("bad_request", f"{mode} needs 'segments' (run redub.transcribe first)")
    if len(raw) > MAX_SEGMENTS:
        raise EngineError("bad_request", f"too many segments (limit {MAX_SEGMENTS})")
    out = []
    for k, s in enumerate(raw):
        if not isinstance(s, dict):
            raise EngineError("bad_request", f"segments[{k}] must be an object")
        try:
            start, end = float(s["start"]), float(s["end"])
        except (KeyError, TypeError, ValueError):
            raise EngineError("bad_request", f"segments[{k}] needs numeric 'start' and 'end'") from None
        text = s.get("text")
        if not isinstance(text, str):
            raise EngineError("bad_request", f"segments[{k}] needs a 'text' string")
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        if start < 0 or end < start:
            raise EngineError("bad_request", f"segments[{k}]: need 0 <= start <= end")
        heard = [w for w in s.get("words") or [] if isinstance(w, list | tuple) and len(w) == 3]
        out.append({"start": start, "end": end, "text": text, "words": heard})
    if not out:
        raise EngineError("bad_request", t("redub.lines_empty"))
    out.sort(key=lambda s: s["start"])
    return out


_LANG_NAMES = {
    "uk": "Ukrainian",
    "ru": "Russian",
    "de": "German",
    "fr": "French",
    "pl": "Polish",
    "it": "Italian",
    "pt": "Portuguese",
    "tr": "Turkish",
    "ko": "Korean",
    "nl": "Dutch",
}


def _speak_language(params: dict[str, Any], segs: list[dict[str, Any]]) -> str:
    translated = params.get("translated", False)
    if not isinstance(translated, bool):
        raise EngineError("bad_request", "'translated' must be true or false")
    if translated:
        target = params.get("target_language")
        return "en" if target in (None, "") else target_language(target, "target_language")
    code = _language(params, "language")
    if code is None:
        code = langs.script_language_guess(" ".join(s["text"] for s in segs)) or "en"
    if backends.for_language(code) is None:
        name = _LANG_NAMES.get(code, f"the language {code!r}")
        spoken = ", ".join(sorted(backends.languages()))
        advice = backends.commercial_advice(code)
        raise EngineError("bad_request", advice or t("redub.cannot_speak", language=name, spoken=spoken))
    return code


_STATS = ("timing", "stretched", "overrun", "pushed", "drift_s", "max_push_s")


def _no_separator() -> str:
    return t("redub.no_separator")


def ranges(parts: list[tuple[str, float]]) -> dict[str, tuple[float, float]]:
    total = sum(w for _, w in parts) or 1.0
    out, acc = {}, 0.0
    for name, w in parts:
        out[name] = (100.0 * acc / total, 100.0 * (acc + w) / total)
        acc += w
    return out


def _out_stages(out: video.Output, separate: bool) -> tuple[list[tuple[str, float]], list[tuple[str, float]]]:
    before = [("separate", 7.0)] if separate else []
    mux = [("mux", 12.0 if out.subtitles else 4.0)] if out.video else []
    after = ([("mix", 2.0)] if out.mixes else []) + [("save", 2.0)] + mux
    return before, after


async def _stems(
    ctx: Context, data: config.DataDir, path: Path, emit: transcribe.Emit, need: bool
) -> tuple[video.Stems | None, str | None]:
    """A missing model or a failed separation gives a note instead of an error: the job goes on without the stems."""
    if not need:
        return None, None
    emit.stage("separate", 0)
    if not await aio.run_io(video.installed, data):
        return None, _no_separator()
    try:
        stems = await video.separate(
            ctx, data, path, lambda st, pct: emit.stage("separate", pct if st == "separate" else 0)
        )
    except speech.SpeechError as exc:
        log.warning("separation failed: %s", exc.message)
        return None, t("redub.separation_failed")
    emit.stage("separate", 100)
    return stems, None


def _mix(track: np.ndarray, stems: video.Stems | None, keep_background: bool) -> tuple[np.ndarray, dict[str, Any]]:
    background = np.asarray(stems.background()) if stems is not None and keep_background else None
    vocals = np.asarray(stems.vocals()) if stems is not None else None
    return dubmix.mix(track, render.SR, background, vocals)


async def _finish(
    data: config.DataDir,
    path: Path,
    track: np.ndarray,
    stems: video.Stems | None,
    out: video.Output,
    out_fmt: str,
    emit: transcribe.Emit,
    workdir: Path,
    language: str | None,
    note: str | None,
    lines: list[subtitles.Line] | None = None,
) -> tuple[dict[str, Any], np.ndarray, dict[str, Any]]:
    """Returns (the saved audio's fields, the final audio, the video fields of ``redub.done``)."""
    fields: dict[str, Any] = {
        "output": out.output,
        "video_path": None,
        "keep_background": stems is not None and out.keep_background,
    }
    if note:
        fields["background_note"] = note
    if stems is not None:
        fields.update(separation_s=stems.wait_s, separation_cached=stems.cached, separation_device=stems.device)
    final = track
    if out.mixes:
        emit.stage("mix", 0)
        t0 = time.time()
        final, report = await aio.run_io(_mix, track, stems, out.keep_background)
        fields.update(mix_s=round(time.time() - t0, 2), mix=report)
    emit.stage("save", 0)
    saved = await aio.run_io(
        media.save_result, data, final, render.SR, "redub_", out_fmt, (out.container,) if out.video else ()
    )
    if out.video:
        emit.stage("mux", 0)
        t0 = time.time()
        wav = await aio.run_io(video.write_mix_wav, workdir / "mix.wav", final)
        dest = Path(saved["path"]).with_suffix("." + out.container)
        subs = (
            subtitles.Plan(lines, language, out.subtitle_position, workdir / "subtitles.ass") if out.subtitles else None
        )
        info = await aio.run_io(video.mux, path, wav, dest, out.container, video.language_tag(language), subs)
        fields.update(video_path=dest, mux_s=round(time.time() - t0, 2), video_audio_codec=info["audio_codec"])
        fields.update(info["subtitles"])
        emit.stage("mux", 100)
    else:
        emit.stage("save", 100)
    return saved, final, fields


def _record(
    saved: dict[str, Any],
    voice: _Voice,
    source: Path,
    mode: str,
    duration_s: float,
    elapsed_s: float,
    vfields: dict[str, Any],
    language: str | None = None,
    to: str | None = None,
    accent_name: str | None = None,
    lines: list[subtitles.Line] | None = None,
) -> None:
    results.record(
        saved,
        {
            "kind": "redub",
            "voice_id": voice.voice_id,
            "voice_name": voice.name,
            "mode": mode,
            "source_name": source.name,
            "language": language,
            "to": to,
            "accent": accent_name,
            "duration_s": duration_s,
            "elapsed_s": elapsed_s,
            "video_path": vfields.get("video_path"),
            **({"segments": results.segments(lines)} if lines is not None else {}),
            "ai_generated": True,
        },
    )


def _model(params: dict[str, Any]) -> str:
    model = params.get("model") or "auto"
    if model != "auto" and not any(b.name == model for b in backends.selectable()):
        tts.named_model(model, "")
    return model


class _Voice:
    def __init__(self, ctx: Context, data: config.DataDir, params: dict[str, Any]) -> None:
        self.voice_id = str(params.get("voice_id") or "")
        meta = voices.read_meta(data, self.voice_id)
        self.language = meta.get("language") or "en"
        self.name = str(meta.get("name") or self.voice_id)
        quality = params.get("quality") or "best"
        if quality not in ("best", "fast"):
            raise EngineError("bad_request", '\'quality\' must be "best" or "fast"')
        self.temperature = _num(params, "expressiveness", 0.8, 0.1, 1.5)
        self.index_rate = _num(params, "voice_match", 1.0, 0.0, 1.0)
        self.speed = _num(params, "speed", 1.0, tts.SPEED_MIN, tts.SPEED_MAX)
        self.timing = params.get("timing") or "keep"
        if self.timing not in render.TIMINGS:
            raise EngineError("bad_request", '\'timing\' must be "keep" or "natural"')
        self.model = _model(params)
        self.pth, self.idx = data.rvc_model(self.voice_id)
        self.trained = self.pth.is_file()
        self.ref = data.reference(self.voice_id)
        self.quality = quality
        self.ctx = ctx
        self.accent = accent.parse(params)
        self.native_voice = accent.parse_voice(params)
        self.zs_worker = zsvc.get(ctx.runtime, data.root) if self.accent == "native-us" else None

    def index_rate_for(self, lang: str) -> float:
        return rvc.index_rate_for(self.index_rate, lang, self.language)

    def accent_for(self, lang: str) -> accent.Choice:
        requested = self.accent if self.backend(lang).copies_accent else "own"
        return accent.choose(
            requested, self.native_voice, lang, self.trained, self.index_rate, self.zs_worker is not None
        )

    async def ref_fields(self, choice: accent.Choice, lang: str) -> dict[str, Any]:
        return await aio.run_io(
            reflang.fields, self.ref, lang, choice.accent == "native-us", self.backend(lang).copies_accent
        )

    async def speak_setup(self, choice: accent.Choice, lang: str) -> tuple[dict[str, Any], dict[str, Any]]:
        """(extra ``redub.done`` fields, ``render.respeak`` keyword arguments)."""
        native = (
            await aio.run_io(accent.prepare, choice, self.ref, self.index_rate)
            if choice.accent == "native-us"
            else None
        )
        if native is None:
            if choice.accent == "native-us":
                choice = accent.Choice("own", choice.native_voice, "unavailable")
            return choice.fields(), {"ref": self.ref, "index_rate": self.index_rate_for(lang)}
        how: dict[str, Any] = {
            "ref": native.ref.path,
            "ref_text": native.ref.text,
            "pitch": native.pitch,
            "index_rate": native.index_rate,
        }
        if native.converter == "zero-shot":
            how["zs"] = tts.zero_shot(self.ctx, choice, self.zs_worker, self.ref, self.quality)
        return {**choice.fields(), **native.fields()}, how

    def backend(self, lang: str) -> backends.TtsBackend:
        if self.model != "auto":
            return tts.named_model(self.model, lang)
        backend = backends.for_language(lang)
        if backend is None:
            raise EngineError(
                "bad_request",
                backends.commercial_advice(lang) or t("redub.no_model_for_language", language=names.name(lang)),
                f"no voice model speaks {lang!r}",
            )
        return backend

    def respeak_worker(self, lang: str = "en") -> rvc.RvcWorker | None:
        st = tts.models_status()
        if not self.ref.is_file():
            raise EngineError("not_found", t("redub.no_recording"))
        backend = self.backend(lang)
        try:
            tts.check_backend_ready(backend)
        except EngineError as exc:
            if exc.code == "no_memory":
                raise
            raise EngineError("not_ready", t("redub.speech_model_loading"), reason="loading") from None
        if self.trained and self.index_rate > 0:
            worker = rvc.get(self.ctx.runtime)
            if worker is None or st["rvc"] != "ready":
                raise EngineError("not_ready", t("redub.trained_voice_still_loading"), reason="loading")
            return worker
        return None


async def _voice(ctx: Context, data: config.DataDir, params: dict[str, Any]) -> _Voice:
    voice = await aio.run_io(_Voice, ctx, data, params)
    await voices.check_commercial(data, voice.voice_id)
    return voice


@method("redub.dub")
async def redub_dub(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    path = await aio.run_io(_path, params)
    await aio.run_io(licence.check_file, path)
    data = config.data_dir(ctx)
    lang = _language(params, "source_language")
    target = params.get("target_language")
    target = "en" if target in (None, "") else target_language(target, "target_language")
    review = params.get("review", False)
    if not isinstance(review, bool):
        raise EngineError("bad_request", "'review' must be true or false")
    want = _translator(params)
    voice = await _voice(ctx, data, params)
    out_fmt = await aio.run_io(media.output_format, params)
    out = await aio.run_io(video.options, params, path)
    forced = out.video and voice.timing != "keep"  # the picture does not wait
    if out.video:
        voice.timing = "keep"
    voice.backend(target)
    worker = None if review else voice.respeak_worker(target)
    choice = voice.accent_for(target)
    await aio.run_io(_check_speech_ready, data, lang != target)

    async def work(job: str, finish: Any) -> None:
        t0 = time.time()
        separate = not review and out.keep_background
        before, after = _out_stages(out, separate)
        stages = (
            {"decode": (0, 5), "load_model": (5, 25), "transcribe": (25, 80), "translate": (80, 100)}
            if review
            else ranges(
                [
                    ("decode", 3.0),
                    ("load_model", 5.0),
                    ("transcribe", 16.0),
                    ("translate", 6.0),
                    *before,
                    ("speak", 58.0),
                    *after,
                ]
            )
        )
        emit = transcribe.Emit(ctx, job, stages)
        sp = speech.get(ctx.runtime, data.root)
        workdir = data.tmp / job
        await aio.run_io(workdir.mkdir, parents=True, exist_ok=True)
        try:
            res = await transcribe.run(ctx, path, lang, target, workdir, emit, sp, want)
            segs = res["segments"]
            if not segs:
                raise EngineError("bad_request", t("redub.no_speech"))
            res["review"] = review
            res.setdefault("target_language", target)
            if review:
                res["timings_s"] = emit.timings()
                log.info(
                    "job %s: review transcript, %d segment(s) in %.1fs %s",
                    job,
                    len(segs),
                    time.time() - t0,
                    res["timings_s"],
                )
                finish("redub.transcript", res)
                return
            stems, note = await _stems(ctx, data, path, emit, separate)
            await sp.release_gpu()

            def progress(stage: str, pct: float, **extra: Any) -> None:
                if stage == "speak":
                    emit.stage("speak", (pct - 5.0) / 0.9, **extra)  # render reports speak as 5-95

            emit.stage("speak", 0)
            speak_segs = [{"start": s["start"], "end": s["end"], "text": s["text"]} for s in segs]
            accent_fields, how = await voice.speak_setup(choice, target)
            track, stats = await render.respeak(
                speak_segs,
                float(res["duration_s"]),
                how["ref"],
                voice.temperature,
                voice.quality,
                worker,
                voice.pth,
                voice.idx,
                how["index_rate"],
                workdir,
                progress,
                voice.speed,
                lang=target,
                ref_text=how.get("ref_text"),
                pitch=how.get("pitch", 0),
                zs=how.get("zs"),
                timing=voice.timing,
                backend=voice.backend(target),
            )
            accent_fields.update(await voice.ref_fields(accent.Choice(accent_fields["accent"]), target))
            saved, final, vfields = await _finish(
                data, path, track, stems, out, out_fmt, emit, workdir, target, note, stats["lines"]
            )
            timings = emit.timings()
            elapsed = round(time.time() - t0, 2)
            log.info(
                "job %s (dub): %.1fs of audio in %.1fs %s%s",
                job,
                res["duration_s"],
                elapsed,
                timings,
                f" -> {vfields['video_path']}" if vfields["video_path"] else "",
            )
            await aio.run_io(
                _record,
                saved,
                voice,
                path,
                "dub",
                au.duration_s(final, render.SR),
                elapsed,
                vfields,
                res["language"],
                target,
                accent_fields.get("accent"),
                stats["lines"],
            )
            finish(
                "redub.done",
                {
                    **saved,
                    "duration_s": au.duration_s(final, render.SR),
                    "elapsed_s": elapsed,
                    "mode": "dub",
                    "language": res["language"],
                    "target_language": target,
                    "translated": res["translated"],
                    "segments": segs,
                    "timings_s": timings,
                    **accent_fields,
                    **{k: stats[k] for k in _STATS},
                    **vfields,
                    "timing_forced": forced,
                },
            )
        finally:
            await aio.run_io(pathcheck.remove_tree, workdir, ignore_errors=True)

    start = {} if review else {**choice.fields(), **await voice.ref_fields(choice, target)}
    return {"job": _reg_job(ctx, work, speech_job=True), **start}


@method("redub.render")
async def redub_render(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    path = await aio.run_io(_path, params)
    await aio.run_io(licence.check_file, path)
    data = config.data_dir(ctx)
    mode = params.get("mode")
    if mode == "subtitles":
        return await _subtitles_only(ctx, data, path, params)
    if mode not in ("convert", "respeak"):
        raise EngineError("bad_request", '\'mode\' must be "convert", "respeak" or "subtitles"')
    # A reviewed Translate & dub finishes as a respeak that the app still calls a dub.
    result_mode = "dub" if mode == "respeak" and params.get("result_mode") == "dub" else mode
    voice = await _voice(ctx, data, params)
    out_fmt = await aio.run_io(media.output_format, params)
    out = await aio.run_io(video.options, params, path)
    forced = mode == "respeak" and out.video and voice.timing != "keep"
    if out.video:
        voice.timing = "keep"
    # RVC over music garbles it: convert runs on the voice alone for a video or a kept background.
    separate = out.keep_background or (mode == "convert" and out.video)
    pth, idx, trained, index_rate = voice.pth, voice.idx, voice.trained, voice.index_rate
    segs = _segments(params) if mode == "respeak" else []
    lang = _speak_language(params, segs) if mode == "respeak" else "en"
    st = tts.models_status()
    worker: rvc.RvcWorker | None = None
    clip: render.ClipConverter | None = None
    if mode == "convert":
        if trained:
            worker = rvc.get(ctx.runtime)
            if worker is None or st["rvc"] != "ready":
                raise EngineError("not_ready", t("redub.trained_voice_loading"), reason="loading")
            clip = render.trained_converter(worker, pth, idx, index_rate)
        else:
            if not voice.ref.is_file():
                raise EngineError("not_found", t("redub.no_recording"))
            zs_worker = await aio.run_io(zsvc.get, ctx.runtime, data.root)
            if zs_worker is None:
                raise EngineError("bad_request", t("redub.not_trained"), reason="not_trained")
            clip = render.zero_shot_converter(tts.bind_zero_shot(ctx, zs_worker, voice.ref))
    else:
        worker = voice.respeak_worker(lang)
    choice = voice.accent_for(lang) if mode == "respeak" else accent.Choice("own")

    async def work(job: str, finish: Any) -> None:
        t0 = time.time()
        workdir = data.tmp / job
        await aio.run_io(workdir.mkdir, parents=True, exist_ok=True)
        before, after = _out_stages(out, separate)
        emit = transcribe.Emit(
            ctx, job, ranges([("decode", 3.0), *before, (mode if mode == "convert" else "speak", 80.0), *after])
        )

        def progress(stage: str, pct: float, **extra: Any) -> None:
            if stage in ("convert", "speak"):
                emit.stage(stage, (pct - 5.0) / 0.9, **extra)  # render reports these as 5-95

        try:
            emit.stage("decode", 0)
            source, _ = await aio.run_io(media.read_audio, path, sr=render.SR)
            if len(source) < render.SR * 0.2:
                raise EngineError("bad_request", t("redub.no_usable_audio"))
            total_s = len(source) / float(render.SR)
            emit.stage("decode", 100)
            stems, note = await _stems(ctx, data, path, emit, separate)
            if separate:
                await speech.yield_gpu()
            if mode == "convert":
                assert clip is not None
                if stems is not None:
                    source = await aio.run_io(lambda: np.asarray(stems.vocals(), dtype=np.float32).mean(axis=0))
                elif separate:
                    note = (
                        t("redub.converted_whole_track_no_model")
                        if note == _no_separator()
                        else t("redub.converted_whole_track")
                    )
                track = await render.convert(source, workdir, clip, progress)
                extra: dict[str, Any] = {}
                lines = None
            else:
                accent_fields, how = await voice.speak_setup(choice, lang)
                track, stats = await render.respeak(
                    segs,
                    total_s,
                    how["ref"],
                    voice.temperature,
                    voice.quality,
                    worker,
                    pth,
                    idx,
                    how["index_rate"],
                    workdir,
                    progress,
                    voice.speed,
                    lang=lang,
                    ref_text=how.get("ref_text"),
                    pitch=how.get("pitch", 0),
                    zs=how.get("zs"),
                    timing=voice.timing,
                    backend=voice.backend(lang),
                )
                extra = {k: stats[k] for k in _STATS}
                lines = stats["lines"]
                extra["language"] = lang
                extra.update(accent_fields)
                extra.update(await voice.ref_fields(accent.Choice(accent_fields["accent"]), lang))
                extra["timing_forced"] = forced
            saved, final, vfields = await _finish(
                data, path, track, stems, out, out_fmt, emit, workdir, lang if mode == "respeak" else None, note, lines
            )
            elapsed = round(time.time() - t0, 2)
            timings = emit.timings()
            log.info(
                "job %s (%s): %.1fs of audio in %.1fs %s%s",
                job,
                mode,
                total_s,
                elapsed,
                timings,
                f" -> {vfields['video_path']}" if vfields["video_path"] else "",
            )
            spoken = lang if mode == "respeak" else None
            await aio.run_io(
                _record,
                saved,
                voice,
                path,
                result_mode,
                au.duration_s(final, render.SR),
                elapsed,
                vfields,
                spoken,
                spoken,
                extra.get("accent"),
                lines,
            )
            finish(
                "redub.done",
                {
                    **saved,
                    "duration_s": au.duration_s(final, render.SR),
                    "elapsed_s": elapsed,
                    "mode": mode,
                    "timings_s": timings,
                    **extra,
                    **vfields,
                },
            )
        finally:
            await aio.run_io(pathcheck.remove_tree, workdir, ignore_errors=True)

    start = {**choice.fields(), **await voice.ref_fields(choice, lang)} if mode == "respeak" else {}
    return {"job": _reg_job(ctx, work, speech_job=separate), **start}


def _source(path: Path) -> tuple[dict[str, Any], str]:
    """Blocking: (the probe, the video container)."""
    info = media.probe(path)
    if not info["has_audio"] or float(info["duration_s"] or 0) < 0.2:
        raise EngineError("bad_request", t("redub.no_usable_audio"))
    return info, videoexport.own_format(path, bool(info["has_video"]))


def _decode_source(path: Path, channels: int) -> np.ndarray:
    track = media.decode_pcm(path, render.SR, channels=1 if channels == 1 else 2)
    if track.shape[-1] < render.SR * 0.2:
        raise EngineError("bad_request", t("redub.no_usable_audio"))
    return track


async def _subtitles_only(ctx: Context, data: config.DataDir, path: Path, params: dict[str, Any]) -> dict[str, Any]:
    segs = _segments(params, "subtitles")
    position = params.get("subtitle_position") or "bottom"
    if position not in video.POSITIONS:
        raise EngineError("bad_request", '\'subtitle_position\' must be "bottom" or "top"')
    lang = _language(params, "language") or langs.script_language_guess(" ".join(s["text"] for s in segs))
    out_fmt = await aio.run_io(media.output_format, params)
    images, starts = await aio.run_io(videoexport.parse_images, params.get("images"))
    fade = videoexport.transitions(params)
    picture = params.get("picture", "own")
    if picture not in ("own", "black"):
        raise EngineError("bad_request", '\'picture\' must be "own" or "black"')
    info, fmt = await aio.run_io(_source, path)
    lines = [(s["start"], s["end"], s["text"]) for s in segs]
    # Photos, or black when asked, take the place of a video's own picture.
    is_video = bool(info["has_video"]) and not images and picture == "own"
    duration_s = float(info["duration_s"])
    spans = [] if is_video else videoexport.schedule(len(images), starts, duration_s)
    shown: list[Path | None] = [] if is_video else list(images)
    tag = await aio.run_io(media.ai_comment, path)  # the source's own: its speech keeps the licence it was made under
    made_under = au.tag_licences(tag)

    async def work(job: str, finish: Any) -> None:
        t0 = time.time()
        workdir = data.tmp / job
        await aio.run_io(workdir.mkdir, parents=True, exist_ok=True)
        emit = transcribe.Emit(ctx, job, ranges([("subtitles", 3.0), ("encode", 85.0), ("save", 12.0)]))

        def progress(stage: str, pct: float) -> None:
            emit.stage("subtitles" if stage == "prepare" else "encode", pct)

        try:
            emit.stage("subtitles", 0)
            shift = await aio.run_io(videoexport.audio_offset, path) if is_video else 0.0
            shifted = [(a + shift, b + shift, text) for a, b, text in lines]
            heard = [[(float(ws) + shift, float(we) + shift, str(w)) for ws, we, w in s["words"]] for s in segs]
            subs = await aio.run_io(videoexport.given_cues, shifted, lang, heard)
            req = videoexport.Request(
                path,
                workdir / f"video.{fmt}",
                fmt,
                position,
                shown,
                spans,
                None,
                duration_s,
                is_video,
                str(info["codec"]),
                fade=fade,
                ai_generated=tag or False,
            )
            await videoexport.make(req, workdir, workdir / f"video.part.{fmt}", subs, progress)
            emit.stage("save", 0)
            track = await aio.run_io(_decode_source, path, int(info.get("channels") or 0))
            saved = await aio.run_io(media.save_result, data, track, render.SR, "redub_", out_fmt, (fmt,), tag or False)
            dest = Path(saved["path"]).with_suffix("." + fmt)
            await aio.run_io(shutil.move, req.dest, dest)
            emit.stage("save", 100)
            duration = au.duration_s(track, render.SR)
            elapsed = round(time.time() - t0, 2)
            log.info("job %s (subtitles): %.1fs in %.1fs -> %s", job, duration, elapsed, dest)
            await aio.run_io(
                results.record,
                saved,
                {
                    "kind": "redub",
                    "mode": "subtitles",
                    "source_name": path.name,
                    "language": lang,
                    "duration_s": duration,
                    "elapsed_s": elapsed,
                    "video_path": dest,
                    "segments": results.segments(lines),
                    "ai_generated": tag is not None,
                    "licence": licence.read_label(made_under),
                },
            )
            done = {
                **saved,
                "duration_s": duration,
                "elapsed_s": elapsed,
                "mode": "subtitles",
                "language": lang,
                "timings_s": emit.timings(),
                "output": "video",
                "video_path": dest,
                "subtitles_burned": bool(subs.cues),
                "subtitle_lines": len(subs.cues),
                "segments": segs,
            }
            if subs.note:
                done["subtitle_note"] = subs.note
            finish("redub.done", done)
        finally:
            await aio.run_io(pathcheck.remove_tree, workdir, ignore_errors=True)

    # ffmpeg only: the speech worker keeps its GPU memory, and a book being read goes on.
    return {"job": _reg_job(ctx, work, speech_job=True, exclusive=False)}
