"""Saved Speak and Redub results: their ``.result.json`` sidecars, ``outputs.list`` and ``outputs.play``.

``outputs.play`` always returns a WAV: the app plays WAV only.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import threading
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from . import config, licence, media, pathcheck, paths
from .i18n import t
from .registry import EngineError, method

log = logging.getLogger("mimvox.results")

SIDECAR = ".result.json"
KINDS = ("speak", "redub")
LIMIT_DEFAULT, LIMIT_MAX = 50, 500
PLAY_SR = 44100
_AUDIO = {"wav", "mp3", "flac", "ogg", "opus", "m4a", "aiff"}
# Saved before sidecars: "<stamp>" or "redub_<stamp>", "_<n>" when the second was taken.
_LEGACY = re.compile(r"^(redub_)?\d{8}_\d{6}(_\d+)?$")
_FIELDS = ("voice_id", "voice_name", "text", "language", "accent", "mode", "source_name", "to")

_durations: dict[tuple[Path, int, int], float] = {}
_dur_lock = threading.Lock()


def sidecar_path(result_path: str | Path) -> Path:
    p = Path(result_path)
    return p.with_name(p.stem + SIDECAR)


def segments(lines: Iterable[tuple[float, float, str]]) -> list[dict[str, Any]]:
    return [{"start": round(start, 3), "end": round(end, 3), "text": text} for start, end, text in lines]


def record(saved: dict[str, Any], fields: dict[str, Any]) -> None:
    """IO thread. Never raises: the result itself is already saved."""
    if not saved.get("path"):
        return
    path = Path(saved["path"])
    out: dict[str, Any] = {
        "version": 1,
        "created": round(time.time(), 3),
        "licence": licence.label(licence.number()) if fields.get("ai_generated") and licence.commercial() else None,
        **fields,
        "format": saved.get("format") or path.suffix.lstrip(".").lower(),
        "path": path,
    }
    if fields.get("video_path") in (None, ""):
        out["video_path"] = None
    dest = sidecar_path(path)
    tmp = dest.with_name(f"{dest.name}.{os.getpid()}.tmp")
    try:
        with tmp.open("w", encoding="utf-8", newline="\n") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1, default=paths.json_default)
        for attempt in range(5):  # Windows: a reader (an antivirus) may hold the target for a moment
            try:
                tmp.replace(dest)
                return
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.05 * (attempt + 1))
    except OSError as exc:
        log.warning("could not write %s: %s", dest, exc)
        with contextlib.suppress(OSError):
            tmp.unlink()


def ai_generated(result_path: str | Path) -> bool:
    """Blocking. Whether the sidecar of ``result_path`` (or of the video with its name) says it is generated speech."""
    side = sidecar_path(result_path)
    return side.is_file() and bool((_read_sidecar(side) or {}).get("ai_generated"))


def made_under(result_path: str | Path) -> tuple[int, ...]:
    """Blocking. The licences its sidecar names: none for Personal, also for a sidecar without the field."""
    side = sidecar_path(result_path)
    return licence.numbers((_read_sidecar(side) or {}).get("licence")) if side.is_file() else ()


def _ai_generated(sidecar: dict[str, Any]) -> bool:
    """Also of a sidecar from before ``ai_generated``."""
    return bool(sidecar.get("ai_generated", sidecar.get("mode") != "subtitles"))


def book_in(folder: Path) -> tuple[set[str], bool] | None:
    """Blocking, reads every book. The names of the files Mimvox made for the book in ``folder``, and whether it was
    started under a licence."""
    from . import book

    if folder.parent.name != "books" or folder.parent.parent.name != "outputs":
        return None
    data = config.DataDir(folder.parents[2])
    for d in book.books_dir(data).glob("*/"):
        made = book._read_json(d / "book.json") or {}
        if pathcheck.same(str(book._found(data, made.get("folder"), d.name)), folder):
            names = {str(c.get("file")) for c in made.get("chapters") or []}
            names.add(book.safe_name(str(made.get("title") or "")) or "Book")
            return names, bool(licence.numbers(made.get("licence")))
    return None


BookIn = Callable[[Path], tuple[set[str], bool] | None]


def made_personal(result_path: str | Path, book_in: BookIn = book_in) -> bool | None:
    """Blocking. Its sidecar says Mimvox made its speech without a licence, or it is a result from before there were
    tags and sidecars. None for a sidecar that cannot be read."""
    side = sidecar_path(result_path)
    if not side.is_file():
        return before_sidecars(result_path, book_in)
    found = _read_sidecar(side)
    if found is None:
        return None
    if not _ai_generated(found):
        return False
    return not licence.numbers(found.get("licence"))


def before_sidecars(path: str | Path, book_in: BookIn = book_in) -> bool:
    """Blocking. Mimvox's Personal speech from before there were tags and sidecars."""
    path = Path(path).resolve()
    if sidecar_path(path).is_file():
        return False
    if _old_result(path):
        return True
    names, licensed = book_in(path.parent) or ((), False)
    return _stem(path) in names and not licensed


def _stem(path: Path) -> str:
    return path.stem.removesuffix("_export")


def _old_result(path: Path) -> bool:
    """By its name, and only in the results folder of a data folder: cameras and recorders name files alike."""
    stem, root = _stem(path), path.parent.parent
    if path.parent.name != "outputs" or not all((root / name).is_dir() for name in ("voices", "tmp")):
        return False
    return bool(_LEGACY.match(stem)) and (stem.startswith("redub_") or path.suffix.lower().lstrip(".") in _AUDIO)


def _read_sidecar(path: Path) -> dict[str, Any] | None:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        log.warning("ignoring %s: %s", path, exc)
        return None
    return obj if isinstance(obj, dict) and obj.get("kind") in KINDS else None


class _Group:
    def __init__(self) -> None:
        self.audio: list[tuple[Path, os.stat_result]] = []
        self.video: list[tuple[Path, os.stat_result]] = []
        self.sidecar: Path | None = None


def _scan(outputs: Path) -> dict[str, _Group]:
    groups: dict[str, _Group] = {}
    try:
        entries = list(outputs.iterdir())
    except FileNotFoundError:
        return groups
    for e in entries:
        name = e.name
        if name.startswith(".") or name.endswith(".tmp") or ".part" in name:
            continue
        try:
            if not e.is_file():
                continue
            st = e.stat()
        except OSError:
            continue
        if name.endswith(SIDECAR):
            groups.setdefault(name[: -len(SIDECAR)], _Group()).sidecar = e
            continue
        ext = e.suffix.lower().lstrip(".")
        if ext in _AUDIO:
            groups.setdefault(e.stem, _Group()).audio.append((e, st))
        elif media.is_video(name):
            groups.setdefault(e.stem, _Group()).video.append((e, st))
    return groups


def _pick(files: list[tuple[Path, os.stat_result]], name: str | None = None) -> tuple[Path, os.stat_result] | None:
    """``name`` when present, else the oldest: an export saved next to a result is newer."""
    if not files:
        return None
    if name:
        for f in files:
            if pathcheck.same(f[0], Path(f[0].parent, name)):
                return f
    return min(files, key=lambda f: (f[1].st_mtime, f[0]))


def _entry(stem: str, g: _Group) -> dict[str, Any] | None:
    side = _read_sidecar(g.sidecar) if g.sidecar else None
    if side is not None:
        audio = _pick(g.audio, Path(str(side.get("path") or "")).name)
        video = _pick(g.video, Path(str(side.get("video_path") or "")).name)
        main = audio or video
        if main is None:
            return None
        e: dict[str, Any] = {
            "id": stem,
            "kind": side["kind"],
            "legacy": False,
            "name": main[0].name,
            "created": _num(side.get("created")) or main[1].st_mtime,
            "path": main[0],
            "video_path": video[0] if video else None,
            "duration_s": _num(side.get("duration_s")),
            "elapsed_s": _num(side.get("elapsed_s")),
            "format": side.get("format") or main[0].suffix.lstrip(".").lower(),
            "licence": licence.read_label(side.get("licence")),
            "ai_generated": _ai_generated(side),
            "_stat": main[1],
        }
        for k in _FIELDS:
            if side.get(k) not in (None, ""):
                e[k] = side[k]
        return e
    legacy = bool(_LEGACY.match(stem))
    audio, video = _pick(g.audio), _pick(g.video)
    main = audio or video
    if main is None:
        return None
    kind = ("redub" if stem.startswith("redub_") else "speak") if legacy else ("redub" if audio is None else "speak")
    return {
        "id": stem,
        "kind": kind,
        "legacy": True,
        "external": not legacy,
        "name": main[0].name,
        "created": main[1].st_mtime,
        "path": main[0],
        "video_path": video[0] if video else None,
        "duration_s": None,
        "elapsed_s": None,
        "format": main[0].suffix.lstrip(".").lower(),
        "licence": None,
        "ai_generated": before_sidecars(main[0]) or None,
        "_stat": main[1],
    }


def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _duration(path: Path, st: os.stat_result) -> float | None:
    key = (path, st.st_mtime_ns, st.st_size)
    with _dur_lock:
        if key in _durations:
            return _durations[key]
    d: float | None = None
    try:
        import soundfile as sf

        d = float(sf.info(path).duration)
    except Exception:
        try:
            d = float(media.probe(path)["duration_s"])
        except EngineError as exc:
            log.warning("could not read the length of %s: %s", path, exc.message)
    if d is not None:
        d = round(d, 3)
        with _dur_lock:
            _durations[key] = d
    return d


def _play_cached(data: config.DataDir, path: Path) -> Path | None:
    """Without decoding: the WAV itself, or its copy in tmp (emptied at every engine start)."""
    if path.name.lower().endswith(".wav"):
        return path
    dst = _play_dst(data, path)
    return dst if dst.is_file() else None


def _play_dst(data: config.DataDir, path: Path) -> Path:
    return data.tmp / media.PLAY_DIR / (path.stem + ".wav")


def list_results(
    data: config.DataDir, kind: str | None = None, limit: int = LIMIT_DEFAULT, before: float | None = None
) -> dict[str, Any]:
    entries = []
    groups = _scan(data.outputs)
    for stem, g in groups.items():
        if stem.endswith("_export") and stem[: -len("_export")] in groups and not g.sidecar:
            continue  # media.export's default name for an export of that result
        e = _entry(stem, g)
        if e is None or (kind and e["kind"] != kind) or (before is not None and e["created"] >= before):
            continue
        entries.append(e)
    entries.sort(key=lambda e: (e["created"], e["id"]), reverse=True)
    page, more = entries[:limit], len(entries) > limit
    for e in page:
        st = e.pop("_stat", None)
        if e["duration_s"] is None and st is not None:
            e["duration_s"] = _duration(e["path"], st)
        e["path_play"] = _play_cached(data, e["path"])
    return {"results": page, "more": more}


@method("outputs.list")
def outputs_list(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    kind = params.get("kind")
    if kind not in (None, "", *KINDS):
        raise EngineError("bad_request", '\'kind\' must be "speak" or "redub"')
    limit = params.get("limit", LIMIT_DEFAULT)
    if limit is None:
        limit = LIMIT_DEFAULT
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise EngineError("bad_request", "'limit' must be a positive integer")
    before = params.get("before")
    if before is not None and (isinstance(before, bool) or not isinstance(before, (int, float))):
        raise EngineError("bad_request", "'before' must be a time in seconds (the 'created' of an entry)")
    return list_results(
        config.data_dir(ctx), kind or None, min(limit, LIMIT_MAX), float(before) if before is not None else None
    )


def playable(data: config.DataDir, path: Any) -> dict[str, str]:
    if not isinstance(path, str) or not path or not Path(path).is_absolute():
        raise EngineError("bad_request", "'path' must be an absolute file path")
    real = pathcheck.full(path)
    if not media._inside(real, data.outputs):
        raise EngineError("bad_request", "only results in the outputs folder can be played this way")
    if not real.is_file():
        raise EngineError("not_found", t("results.gone"))
    cached = _play_cached(data, real)
    if cached:
        return {"path": path, "path_play": cached if cached != real else path}
    dst = _play_dst(data, real)
    media.play_wav(real, dst, PLAY_SR)
    return {"path": path, "path_play": dst}


@method("outputs.play")
def outputs_play(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    return playable(config.data_dir(ctx), params.get("path"))
