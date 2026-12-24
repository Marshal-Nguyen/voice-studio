"""Which clip is ``reference.wav``: the speech model copies its tempo and manner."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from .. import config, pathcheck, voices
from ..i18n import t
from ..registry import EngineError, method
from . import pace, store
from ._audio import read_audio, write_wav

N_CANDIDATES = 5
MAX_PER_PART = 2
SET_MIN_S, SET_MAX_S = 3.0, 40.0


def _vdir(ctx: Any, params: dict[str, Any]) -> tuple[str, Path]:
    vid = params.get("id", params.get("voice_id"))
    vdir = store._voice_dir(ctx, {"voice_id": vid})
    return str(vid), vdir


def _ensure_meta(vdir: str | Path, meta: dict[str, Any]) -> bool:
    changed = False
    for n in store._existing_parts(vdir):
        if str(n) not in meta["parts"]:
            meta["parts"][str(n)] = store._analyse_stored(vdir, n)
            changed = True
    return store._ensure_analysed(vdir, meta) or changed


def _public(c: dict[str, Any], title: str | None, median: float) -> dict[str, Any]:
    return {
        "source": c.get("source") or "part",
        "file": c.get("file"),
        "part": c.get("part"),
        "title": title,
        "start_s": round(float(c["start_s"]), 2),
        "end_s": round(float(c["end_s"]), 2),
        "duration_s": round(float(c["duration_s"]), 1),
        "rate": round(float(c["rate"]), 2),
        "pauses": round(float(c["pauses"]), 3),
        "snr_db": round(float(c["snr_db"]), 1),
        "hint": pace.hint(float(c["rate"]), median),
    }


def _current(vdir: str | Path, meta: dict[str, Any], titles: dict[int, str], median: float) -> dict[str, Any] | None:
    ref_path = Path(vdir) / "reference.wav"
    if not ref_path.is_file():
        return None
    cur = meta.get("reference") if isinstance(meta.get("reference"), dict) else None
    media = cur is not None and cur.get("source") == "media"
    try:
        if media:
            y, sr = read_audio(ref_path)
            an = pace.PartAnalysis(y, sr)
            a, b, part = 0, len(an.fdb), None
        elif cur and isinstance(cur.get("part"), int) and store._part_path(vdir, int(cur["part"])).is_file():
            y, sr = read_audio(store._part_path(vdir, int(cur["part"])))
            an = pace.PartAnalysis(y, sr)
            a = int(float(cur["start_s"]) / pace.HOP_S)
            b = min(int(float(cur["end_s"]) / pace.HOP_S), len(an.fdb))
            part: int | None = int(cur["part"])
        else:
            y, sr = read_audio(ref_path)
            an = pace.PartAnalysis(y, sr)
            a, b, part = 0, len(an.fdb), None
        m = (
            an.measure(a, b)
            if an.ok and b > a
            else {
                "start_s": 0.0,
                "end_s": len(y) / sr,
                "duration_s": len(y) / sr,
                "rate": 0.0,
                "pauses": 0.0,
                "snr_db": 0.0,
            }
        )
    except Exception:
        return None
    if media:
        assert cur is not None
        m = {**m, "start_s": float(cur["start_s"]), "end_s": float(cur["end_s"])}
        out = _public({"source": "media", "file": cur.get("file"), "part": None, **m}, cur.get("title"), median)
    else:
        out = _public({"part": part, **m}, titles.get(part) if part else None, median)
    out["manual"] = bool(cur and cur.get("manual"))
    out["preview_path"] = ref_path
    return out


def _is_current(c: dict[str, Any], cur: dict[str, Any] | None) -> bool:
    return bool(
        cur
        and cur.get("source", "part") == c.get("source", "part")
        and cur.get("part") == c.get("part")
        and pace._overlap(cur, c) > 0.8
    )


def _media_candidates(
    vdir: str | Path, meta: dict[str, Any], current: dict[str, Any] | None, pdir: Path, start: int
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    from . import media_ref

    vdir = Path(vdir)
    mm = meta.get("media")
    if not isinstance(mm, dict) or not (vdir / store.MEDIA_POOL).is_file():
        return [], None
    code = mm.get("language") or None
    target = media_ref.target_name(code)
    in_use = None
    if code is None:
        ref = meta.get("reference") if isinstance(meta.get("reference"), dict) else None
        if current is not None and ref and ref.get("source") == "media" and ref.get("pool") == mm.get("pool"):
            in_use = {"source": "media", "part": None, "start_s": ref["start_s"], "end_s": ref["end_s"]}
    elif isinstance(mm.get("current"), dict) and (vdir / target).is_file():
        in_use = {"source": "media", "part": None, **mm["current"]}
    median = float(mm.get("rate_median") or 0.0)
    out = []
    for k, c in enumerate(media_ref.show_candidates(mm)):
        f = media_ref.file_at(mm, float(c["start_s"]), float(c["end_s"])) or {}
        clip, sr = store.cut_media(vdir, float(c["start_s"]), float(c["end_s"]))
        path = pdir / f"cand{start + k + 1}_media.wav"
        write_wav(path, clip, sr, voices.copy_tag(mm.get("designed_by")))
        item = _public({**c, "source": "media", "part": None, "file": f.get("index")}, f.get("name"), median)
        item.update(
            recommended=(k == 0),
            is_current=_is_current({**c, "source": "media", "part": None}, in_use),
            preview_path=path,
        )
        out.append(item)
    summary = {
        "files": len(mm.get("files") or []),
        "duration_s": mm.get("duration_s"),
        "language": code,
        "target": target,
        "created": mm.get("created"),
        "skipped": len(mm.get("skipped") or []),
    }
    return out, summary


@method("voices.reference_candidates")
def reference_candidates(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    vid, vdir = _vdir(ctx, params)
    with store._LOCK:
        meta = store._load_meta(vdir)
        if _ensure_meta(vdir, meta):
            store._save_meta(vdir, meta)
        ranked, median = store.rank_candidates(vdir, meta)
    titles = store._titles(vdir)
    chosen = pace.pick_distinct(ranked, N_CANDIDATES, MAX_PER_PART)
    current = _current(vdir, meta, titles, median)

    pdir = Path(ctx.data_dir) / "tmp" / "refcand" / vid
    pathcheck.remove_tree(pdir, ignore_errors=True)
    pdir.mkdir(parents=True, exist_ok=True)
    audio: dict[int, tuple[np.ndarray, int]] = {}
    out = []
    for k, c in enumerate(chosen):
        n = int(c["part"])
        if n not in audio:
            audio[n] = read_audio(store._part_path(vdir, n))
        y, sr = audio[n]
        clip = store._fade(y[int(c["start_s"] * sr) : int(c["end_s"] * sr)], sr)
        path = pdir / f"cand{k + 1}_part{n}.wav"
        write_wav(path, clip, sr, voices.copy_tag(voices.part_origin(meta["parts"].get(str(n), {}))))
        item = _public(c, titles.get(n), median)
        item.update(recommended=(k == 0), is_current=_is_current(c, current), preview_path=path)
        out.append(item)
    try:
        media, pool = _media_candidates(vdir, meta, current, pdir, len(out))
    except EngineError:
        media, pool = [], None
    from .. import reflang

    # None until the speech worker transcribes this clip (the next warm-up or generation).
    return {
        "candidates": out + media,
        "current": current,
        "rate_median": round(median, 2),
        "media": pool,
        "reference_language": reflang.detected(vdir / "reference.wav")[0],
    }


@method("voices.set_reference")
def set_reference(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    from .. import tts

    vid, vdir = _vdir(ctx, params)
    if params.get("source") == "media":
        return _set_from_media(ctx, vid, vdir, params)
    part = params.get("part")
    if isinstance(part, bool) or not isinstance(part, int) or part < 1:
        raise EngineError("bad_request", "'part' must be an integer starting at 1")
    nums = []
    for key in ("start_s", "end_s"):
        v = params.get(key)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise EngineError("bad_request", f"'{key}' must be a number of seconds")
        nums.append(float(v))
    start_s, end_s = nums
    if not store._part_path(vdir, part).is_file():
        raise EngineError("not_found", t("reference.recording_gone", part=part))
    if tts.is_busy():
        raise tts.busy_error(t("busy.change_reference"))
    with store._LOCK:
        meta = store._load_meta(vdir)
        y, sr = read_audio(store._part_path(vdir, part))
        total = len(y) / sr
        start_s, end_s = max(0.0, start_s), min(total, end_s)
        if not SET_MIN_S <= end_s - start_s <= SET_MAX_S:
            raise EngineError("bad_request", t("reference.clip_length", min=f"{SET_MIN_S:g}", max=f"{SET_MAX_S:g}"))
        an = pace.PartAnalysis(y, sr)
        a, b = int(start_s / pace.HOP_S), min(int(end_s / pace.HOP_S), len(an.fdb))
        m = an.measure(a, b) if an.ok and b > a else {"rate": 0.0, "pauses": 0.0}
        store.write_reference(
            vdir, meta, part, start_s, end_s, manual=True, rate=round(m["rate"], 3), pauses=round(m["pauses"], 3)
        )
        store._save_meta(vdir, meta)
        ref = dict(meta["reference"])
    tts.forget_reference()
    return {"reference": ref, "warming": _warm(ctx, vid)}


def _warm(ctx: Any, vid: str) -> bool:
    try:
        from ..registry import methods

        warm = methods().get("voices.warm")
        if warm is not None:
            return bool(warm(ctx, {"id": vid}).get("warming"))
    except EngineError:
        pass  # not ready / busy: the next generation conditions on the new clip itself
    return False


def _times(params: dict[str, Any]) -> tuple[float, float]:
    nums = []
    for key in ("start_s", "end_s"):
        v = params.get(key)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise EngineError("bad_request", f"'{key}' must be a number of seconds")
        nums.append(float(v))
    return nums[0], nums[1]


def _set_from_media(ctx: Any, vid: str, vdir: Path, params: dict[str, Any]) -> dict[str, Any]:
    from .. import tts
    from . import media_ref

    start_s, end_s = _times(params)
    pool = vdir / store.MEDIA_POOL
    if tts.is_busy():
        raise tts.busy_error(t("busy.change_reference"))
    with store._LOCK:
        meta = store._load_meta(vdir)
        mm = meta.get("media")
        if not isinstance(mm, dict) or not pool.is_file():
            raise EngineError("not_found", t("dataset.no_media"))
        total = float(sf.info(pool).duration)
        start_s, end_s = max(0.0, start_s), min(total, end_s)
        if not SET_MIN_S <= end_s - start_s <= SET_MAX_S:
            raise EngineError("bad_request", t("reference.clip_length", min=f"{SET_MIN_S:g}", max=f"{SET_MAX_S:g}"))
        code = mm.get("language") or None
        clip, sr = store.cut_media(vdir, start_s, end_s)
        an = pace.PartAnalysis(clip, sr)
        m = an.measure(0, len(an.fdb)) if an.ok else {"rate": 0.0, "pauses": 0.0, "snr_db": 0.0}
        f = media_ref.file_at(mm, start_s, end_s) or {}
        info = {
            "file": f.get("index"),
            "title": f.get("name"),
            "rate": round(m["rate"], 3),
            "pauses": round(m["pauses"], 3),
            "snr_db": round(m["snr_db"], 2),
        }
        ref = media_ref.write_target(vdir, meta, start_s, end_s, code, info)
        store._save_meta(vdir, meta)
    tts.forget_reference()
    return {
        "reference": ref,
        "target": media_ref.target_name(code),
        "language": code,
        "warming": _warm(ctx, vid) if code is None else False,
    }


LANG_REF_MIN_S, LANG_REF_MAX_S = 3.0, 40.0


def _speech_language(value: Any) -> str:
    from .. import backends
    from ..redub import langs

    code = langs.norm(value) if isinstance(value, str) else ""
    if not code or backends.for_language(code) is None:
        raise EngineError(
            "bad_request",
            (code and backends.commercial_advice(code)) or t("reference.no_model_for_language"),
        )
    return code


def language_references(vdir: str | Path) -> list[str]:
    try:
        names = [p.name for p in Path(vdir).iterdir()]
    except OSError:
        return []
    out = []
    for n in names:
        if n.startswith("reference_") and n.endswith(".wav") and not n.endswith(".tmp.wav"):
            code = n[len("reference_") : -len(".wav")]  # (reference_media.wav is the media pool, not a language)
            if code.isascii() and code.isalpha() and code.islower() and 2 <= len(code) <= 3:
                out.append(code)
    return sorted(out)


@method("voices.add_reference")
def add_reference(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    from .. import tts
    from . import quality

    _vid, vdir = _vdir(ctx, params)
    code = _speech_language(params.get("language"))
    path = params.get("path")
    if not isinstance(path, str) or not path:
        raise EngineError("bad_request", "'path' must be an audio file path")
    if tts.is_busy():
        raise tts.busy_error(t("busy.add_reference"))
    y, sr = read_audio(Path(path).absolute())
    origin = voices.origin(config.data_dir(ctx), path)
    if len(y) == 0:
        raise EngineError("bad_request", t("dataset.audio_empty"))
    if sr > store.MAX_RATE:
        y, sr = store.resample(y, sr, 44100), 44100
    y = y - float(np.mean(y))
    trimmed = store.trim_silence(y, sr, quality.measure(y, sr))
    clip = store.normalise(trimmed, quality.measure(trimmed, sr))
    duration = len(clip) / float(sr)
    if duration < LANG_REF_MIN_S:
        raise EngineError(
            "bad_request",
            t("reference.too_short", seconds=f"{duration:.1f}", min=f"{LANG_REF_MIN_S:g}"),
        )
    if duration > LANG_REF_MAX_S:
        raise EngineError("bad_request", t("reference.too_long", seconds=f"{duration:.0f}", max=f"{LANG_REF_MAX_S:g}"))
    write_wav(vdir / f"reference_{code}.wav", store._fade(clip, sr), sr, voices.copy_tag(origin))
    voices.set_origin(vdir, f"reference_{code}.wav", origin)
    tts.forget_reference()
    return {"language": code, "duration_s": round(duration, 2), "references": language_references(vdir)}


@method("voices.remove_reference")
def remove_reference(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    from .. import tts

    _vid, vdir = _vdir(ctx, params)
    code = _speech_language(params.get("language"))
    path = vdir / f"reference_{code}.wav"
    if not path.is_file():
        raise EngineError("not_found", t("reference.no_clip_for_language"), f"no reference for {code!r}")
    if tts.is_busy():
        raise tts.busy_error(t("busy.remove_reference"))
    path.unlink()
    voices.set_origin(vdir, path.name, None, unread=False)
    sidecar = vdir / f"reference_{code}.omnivoice.json"
    if sidecar.is_file():
        sidecar.unlink()
    tts.forget_reference()
    return {"references": language_references(vdir)}
