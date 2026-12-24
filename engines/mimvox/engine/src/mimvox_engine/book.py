"""Audiobook jobs. Each segment is appended to the chapter PCM, then recorded in state.json; a resume truncates the PCM
to the recorded length, so a crash between the two writes neither loses nor repeats audio."""

from __future__ import annotations

import asyncio
import contextlib
import gc
import hashlib
import json
import logging
import os
import re
import subprocess
import threading
import time
import unicodedata
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePath, PurePosixPath
from typing import Any

import numpy as np

from . import (
    accent,
    aio,
    backends,
    cast,
    config,
    licence,
    marks,
    media,
    narration,
    pathcheck,
    paths,
    reflang,
    rvc,
    speech,
    tts,
    voices,
    watermark,
    zsvc,
)
from . import audio_util as au
from .backends import SynthParams
from .i18n import t
from .registry import Context, EngineError, failure, method
from .workerproc import WorkerDied

log = logging.getLogger("mimvox.book")

SR = au.OUT_SR
BYTES_PER_S = SR * 2
QUALITY_CHECKS = True
ENCODE_QUALITY = "standard"
M4B_BITRATE = "96k"
MAX_CHARS = 20_000_000
WAV_LIMIT = 0xFFFFFFFF - 1024  # a RIFF WAV cannot pass 4 GB: RF64 above that
ROLES = ("men", "women")
CAST_LIST = 30
EMPTY_S = 0.05  # OmniVoice now and then gives no audio for a two-word piece such as "he said."
EMPTY_TRIES = 2
_CASTING: list[str | None] = [None]  # loop thread only: the job of a running book.cast
MEMORY_RETRY_WAIT_S = (20.0, 60.0, 180.0, 300.0)

_RUNNING: dict[str, str] = {}  # loop thread only
_STOP: dict[str, str] = {}
_STARTING: set[str] = set()  # loop thread only: refs whose book.start is under way
_REREADING: set[str] = set()  # loop thread only
# Changed on IO threads (the producer cuts the next chapter while the consumer appends to this one) and read on the
# loop: every change and save holds this lock.
_LOCK = threading.RLock()


def books_dir(data: config.DataDir) -> Path:
    return data.root / "books"


def book_dir(data: config.DataDir, book_id: str) -> Path:
    if not isinstance(book_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", book_id):
        raise EngineError("bad_request", f"invalid book id {book_id!r}")
    return books_dir(data) / book_id


def _read_json(path: str | Path) -> dict[str, Any] | None:
    try:
        obj = json.loads(Path(path).read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else None
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        log.warning("cannot read %s: %s", path, exc)
        return None


def _write_json(path: str | Path, obj: Any) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1, default=paths.json_default)
        fh.flush()
        os.fsync(fh.fileno())
    for attempt in range(5):  # Windows: a reader (an antivirus) may hold the target for a moment
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.05 * (attempt + 1))


def _load(data: config.DataDir, book_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    d = book_dir(data, book_id)
    book = _read_json(d / "book.json")
    if book is None:
        raise EngineError("not_found", t("book.not_found"), f"book {book_id!r} does not exist")
    state = _read_json(d / "state.json") or _new_state(book)
    n = len(book.get("chapters") or [])
    chs = state.setdefault("chapters", [])
    while len(chs) < n:
        chs.append(_new_chapter_state())
    book["folder"] = _found(data, book.get("folder"), book_id)
    state["m4b"] = _found(data, state.get("m4b"), book_id)
    for cs in chs:
        for key in _CHAPTER_PATHS:
            cs[key] = _found(data, cs.get(key), book_id)
    return book, state


_CHAPTER_PATHS = ("path", "segments_path")


def _stored(data: config.DataDir, value: Any) -> Any:
    """A path in the data folder as its names below it: the book reads on after the data folder moved."""
    if not isinstance(value, (str, PurePath)) or not Path(value).is_absolute():
        return value
    path = Path(value)
    return path.relative_to(data.root).as_posix() if path.is_relative_to(data.root) else str(path)


def _found(data: config.DataDir, value: Any, book_id: str) -> Any:
    """A stored path as it is in the data folder now. 0.10.5 and earlier stored full paths: one is taken by its names
    from ``outputs/books`` or ``books/<id>`` on, never by the text of a folder that may have moved."""
    if not isinstance(value, str) or not value:
        return value
    path = Path(value)
    names = PurePosixPath(value).parts
    if path.is_absolute():
        parts = path.parts
        starts = [i for i in range(len(parts) - 1) if parts[i : i + 2] in (("outputs", "books"), ("books", book_id))]
        if not starts:
            return value
        names = parts[starts[-1] :]
    found = data.root
    for name in names:
        found /= name
    return str(found)


def _write_book(data: config.DataDir, book_id: str, book: dict[str, Any]) -> None:
    _write_json(book_dir(data, book_id) / "book.json", {**book, "folder": _stored(data, book.get("folder"))})


def _new_chapter_state() -> dict[str, Any]:
    return {
        "status": "waiting",
        "segment": 0,
        "segments": 0,
        "bytes": 0,
        "chars_done": 0,
        "audio_s": 0.0,
        "elapsed_s": 0.0,
        "path": None,
    }


def _new_state(book: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "new",
        "current": 0,
        "audio_s": 0.0,
        "elapsed_s": 0.0,
        "chapters": [_new_chapter_state() for _ in book.get("chapters") or []],
        "m4b": None,
        "error": None,
        "updated": time.time(),
    }


def _save_state(data: config.DataDir, book_id: str, state: dict[str, Any]) -> None:
    with _LOCK:
        state["updated"] = time.time()
        chapters = [
            {**cs, **{key: _stored(data, cs[key]) for key in _CHAPTER_PATHS if key in cs}}
            for cs in state.get("chapters") or []
        ]
        stored = {**state, "m4b": _stored(data, state.get("m4b")), "chapters": chapters}
        _write_json(book_dir(data, book_id) / "state.json", stored)


_BAD_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


def safe_name(name: str, limit: int = 80) -> str:
    """No characters Windows forbids, no trailing dots or spaces, not a reserved device name."""
    s = re.sub(r"\s+", " ", _BAD_NAME.sub(" ", name or "")).strip(" .")
    s = s[:limit].rstrip(" .")
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", s):
        s = f"_{s}"
    return s


def _work(data: config.DataDir, book_id: str) -> Path:
    return book_dir(data, book_id) / "work"


def _pcm_path(data: config.DataDir, book_id: str, k: int) -> Path:
    return _work(data, book_id) / f"{k + 1:03d}.pcm"


def _segs_path(data: config.DataDir, book_id: str, k: int) -> Path:
    return _work(data, book_id) / f"{k + 1:03d}.segments.json"


def _timing_path(data: config.DataDir, book_id: str, k: int) -> Path:
    return book_dir(data, book_id) / "segments" / f"{k + 1:03d}.json"


# Cyrillic and Greek letters typed in place of Latin ones in Roman numerals ("РОЗДІЛ І" for "РОЗДІЛ I").
_ROMAN_LOOKALIKE = str.maketrans("\u0456\u0445\u0441\u043c\u03b9\u03c7\u03bc", "ixcmixm")
_ROMAN = re.compile(r"m{0,3}(cm|cd|d?c{0,3})(xc|xl|l?x{0,3})(ix|iv|v?i{0,3})")
_ROMAN_VALUES = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}


def _heading_token(token: str) -> str:
    if token.isdigit():
        return str(int(token))
    r = token.translate(_ROMAN_LOOKALIKE)
    if _ROMAN.fullmatch(r):
        v = [_ROMAN_VALUES[ch] for ch in r]
        return str(sum(-a if a < b else a for a, b in zip(v, [*v[1:], 0])))
    return token


def _heading_key(s: str) -> str:
    """Case, punctuation, compatibility forms (Ⅻ, ｉ) and how a number is written (1, I, Ⅰ) do not count."""
    return " ".join(_heading_token(w) for w in re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", s).casefold()))


def heading_in_text(title: str, text: str) -> bool:
    """The chapter's text opens with its own heading (often after the book's title and author)."""
    key = _heading_key(title)
    if not key:
        return False
    for para in re.split(r"\n\s*\n|\n", text.strip())[:5]:
        if len(para) > 80:
            return False
        if _heading_key(para) == key:
            return True
    return False


def spoken_text(chapter: dict[str, Any], read_titles: bool) -> str:
    title = re.sub(r"\s+", " ", str(chapter.get("title") or "")).strip()
    text = str(chapter.get("text") or "").strip()
    if not read_titles or not title or heading_in_text(title, text):
        return text
    if not re.search(r"[.!?…:;]$", title):
        title += "."
    return f"{title}\n\n{text}" if text else title


def _flat_chars(text: str) -> int:
    return len(re.sub(r"\s+", " ", text).strip())


def _status(book_id: str, state: dict[str, Any]) -> tuple[str, bool]:
    """A book recorded as running whose job is not (the engine stopped mid-book) is paused and interrupted."""
    st = str(state.get("status") or "new")
    if st == "running" and book_id not in _RUNNING:
        return "paused", True
    return st, False


def _totals(book: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    chapters = book.get("chapters") or []
    chs = state.get("chapters") or []
    total = sum(int(c.get("chars") or 0) for c in chapters) or 1
    done_chars = 0
    for i, c in enumerate(chapters):
        cs = chs[i] if i < len(chs) else {}
        done_chars += int(c.get("chars") or 0) if cs.get("status") == "done" else int(cs.get("chars_done") or 0)
    audio = float(state.get("audio_s") or 0.0)
    elapsed = float(state.get("elapsed_s") or 0.0)
    eta = None
    if done_chars > 0 and elapsed > 0:
        eta = round((total - done_chars) * elapsed / done_chars, 1)
    est_audio = audio * total / done_chars if done_chars > 0 and audio > 0 else None
    return {
        "percent": round(100.0 * min(done_chars, total) / total, 2),
        "audio_s": round(audio, 2),
        "elapsed_s": round(elapsed, 1),
        "rtf": round(elapsed / audio, 3) if audio > 0 else None,
        "eta_s": eta,
        "est_audio_s": round(est_audio, 1) if est_audio else None,
        "chars": total,
        "chars_done": done_chars,
    }


def summary(data: config.DataDir, book: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    bid = str(book["id"])
    status, interrupted = _status(bid, state)
    chs = state.get("chapters") or []
    out = {
        "id": bid,
        "title": book.get("title"),
        "source": book.get("source"),
        "format": book.get("format"),
        "language": (book.get("settings") or {}).get("language"),
        "voice_id": (book.get("settings") or {}).get("voice_id"),
        "voices": (book.get("settings") or {}).get("voices"),
        "status": status,
        "interrupted": interrupted,
        "job": _RUNNING.get(bid),
        "chapters": len(book.get("chapters") or []),
        "chapters_done": sum(1 for c in chs if c.get("status") == "done"),
        "current": int(state.get("current") or 0),
        "folder": book.get("folder"),
        "m4b": state.get("m4b"),
        "output_format": (book.get("settings") or {}).get("output_format"),
        "words": book.get("words"),
        "ref": book.get("ref"),
        "licence": licence.read_label(book.get("licence")),
        "created": book.get("created"),
        "updated": state.get("updated"),
        "error": state.get("error"),
    }
    out.update(_totals(book, state))
    return out


def _chapter_rows(book: dict[str, Any], state: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    chs = state.get("chapters") or []
    for i, c in enumerate(book.get("chapters") or []):
        cs = chs[i] if i < len(chs) else _new_chapter_state()
        audio, el = float(cs.get("audio_s") or 0.0), float(cs.get("elapsed_s") or 0.0)
        rows.append(
            {
                "index": i,
                "title": c.get("title"),
                "words": c.get("words"),
                "chars": c.get("chars"),
                "status": cs.get("status") or "waiting",
                "segment": int(cs.get("segment") or 0),
                "segments": int(cs.get("segments") or 0),
                "audio_s": round(audio, 2),
                "elapsed_s": round(el, 1),
                "rtf": round(el / audio, 3) if audio > 0 else None,
                "path": cs.get("path"),
                "segments_path": cs.get("segments_path"),
            }
        )
    return rows


@dataclass
class _Voice:
    backend: backends.TtsBackend
    lang: str
    ref: str | Path
    pth: str | Path
    idx: str | Path
    rvc_rate: float
    worker: rvc.RvcWorker | None
    choice: accent.Choice
    zs: zsvc.Bound | None
    voice_match: float
    temperature: float
    quality: str
    duration_factor: float
    out_fmt: str
    ref_fields: dict[str, Any]


def _settings(params: dict[str, Any]) -> dict[str, Any]:
    voice_id = params.get("voice_id")
    if not isinstance(voice_id, str) or not voice_id:
        raise EngineError("bad_request", "'voice_id' is required")
    quality = params.get("quality") or "best"
    if quality not in ("best", "fast"):
        raise EngineError("bad_request", '\'quality\' must be "best" or "fast"')
    lang, _ = tts.speech_language(params)
    m4b = params.get("m4b", False)
    titles = params.get("read_titles", True)
    if not isinstance(m4b, bool) or not isinstance(titles, bool):
        raise EngineError("bad_request", "'m4b' and 'read_titles' must be true or false")
    chosen = params.get("voices") or {}
    if (
        not isinstance(chosen, dict)
        or any(k not in ROLES for k in chosen)
        or any(v is not None and (not isinstance(v, str) or not v) for v in chosen.values())
    ):
        raise EngineError("bad_request", '\'voices\' must be {"men"?: voice id, "women"?: voice id}')
    mode = _cast_mode(params)
    roles = {r: chosen.get(r) for r in ROLES}
    return {
        "voice_id": voice_id,
        "language": lang,
        "exact_stress": params.get("exact_stress", True),
        "model": params.get("model") or "auto",
        "expressiveness": tts._num(params, "expressiveness", narration.EXPRESSIVENESS, 0.1, 1.5),
        "voice_match": tts._num(params, "voice_match", 1.0, 0.0, 1.0),
        "speed": tts._num(params, "speed", 1.0, tts.SPEED_MIN, tts.SPEED_MAX),
        "quality": quality,
        "accent": accent.parse(params),
        "native_voice": accent.parse_voice(params),
        "output_format": params.get("output_format") or "wav",
        "m4b": m4b,
        "read_titles": titles,
        "voices": roles,
        "cast": mode if any(roles.values()) else None,
    }


def _cast_mode(params: dict[str, Any]) -> str:
    mode = params.get("cast") or "fast"
    if mode not in cast.MODES:
        raise EngineError("bad_request", f"'cast' must be one of {', '.join(cast.MODES)}")
    return str(mode)


async def _voices(ctx: Context, data: config.DataDir, st: dict[str, Any]) -> dict[str, _Voice]:
    """The narrator (the book's voice) and the character voices its settings name."""
    out = {"narrator": await _voice(ctx, data, st)}
    for role, vid in (st.get("voices") or {}).items():
        if vid:
            out[role] = await _voice(ctx, data, st, vid)
    return out


async def _voice(ctx: Context, data: config.DataDir, st: dict[str, Any], voice_id: str | None = None) -> _Voice:
    lang, backend = tts.speech_language(st)
    tts.check_backend_ready(backend)
    voice_id = voice_id or st["voice_id"]
    meta = await aio.run_io(voices.read_meta, data, voice_id)
    await voices.check_commercial(data, voice_id)
    out_fmt = await aio.run_io(media.output_format, st)
    voice_match = float(st["voice_match"])
    rvc_rate = rvc.index_rate_for(voice_match, lang, meta.get("language"))
    ref = data.reference(voice_id)
    pth, idx = data.rvc_model(voice_id)
    has_ref, has_pth = await aio.run_io(lambda: (ref.is_file(), pth.is_file()))
    if not has_ref:
        raise EngineError("not_found", t("book.no_recording"))
    use_rvc = has_pth and voice_match > 0
    worker = rvc.get(ctx.runtime) if use_rvc else None
    if use_rvc and (worker is None or tts.models_status()["rvc"] != "ready"):
        raise EngineError("not_ready", t("book.trained_voice_loading"), reason="loading")
    requested = (st.get("accent") or "own") if backend.copies_accent else "own"
    zs_worker = await aio.run_io(zsvc.get, ctx.runtime, data.root) if requested == "native-us" else None
    choice = accent.choose(
        requested, st.get("native_voice") or "auto", lang, has_pth, voice_match, zs_worker is not None
    )
    zs = tts.zero_shot(ctx, choice, zs_worker, ref, st["quality"])
    ref_fields = await aio.run_io(reflang.fields, ref, lang, choice.accent == "native-us", backend.copies_accent)
    return _Voice(
        backend,
        lang,
        ref,
        pth,
        idx,
        rvc_rate,
        worker,
        choice,
        zs,
        voice_match,
        float(st["expressiveness"]),
        st["quality"],
        tts.duration_factor_for(st["speed"]),
        out_fmt,
        ref_fields,
    )


def _clean_chapters(raw: Any) -> list[dict[str, Any]]:
    from .dataset.text import count_words

    if not isinstance(raw, list) or not raw:
        raise EngineError("bad_request", '\'chapters\' must be a non-empty list of {"title", "text"}')
    out, total = [], 0
    for i, c in enumerate(raw):
        if not isinstance(c, dict) or not isinstance(c.get("text", ""), str) or not isinstance(c.get("title", ""), str):
            raise EngineError("bad_request", f"chapter {i + 1}: need a string 'title' and 'text'")
        text = str(c.get("text") or "").strip()
        title = re.sub(r"\s+", " ", str(c.get("title") or "")).strip() or f"Chapter {i + 1}"
        if not count_words(text):
            continue
        total += len(text)
        row: dict[str, Any] = {"title": title, "text": text, "words": count_words(text)}
        if isinstance(c.get("number"), int) and not isinstance(c.get("number"), bool) and c["number"] > 0:
            row["number"] = c["number"]
        out.append(row)
    if not out:
        raise EngineError("bad_request", t("book.nothing_to_read"))
    if total > MAX_CHARS:
        raise EngineError("bad_request", t("book.too_long", total=f"{total:,}", limit=f"{MAX_CHARS:,}"))
    return out


def _create(
    data: config.DataDir,
    title: str,
    source: str | None,
    fmt: str | None,
    chapters: list[dict[str, Any]],
    settings: dict[str, Any],
    ref: str | None = None,
) -> dict[str, Any]:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    base = f"{voices.slugify(title)[:32].strip('-') or 'book'}-{stamp}"
    bid, n = base, 1
    while (books_dir(data) / bid).exists():
        n += 1
        bid = f"{base}-{n}"
    name = safe_name(title) or "Book"
    root = data.outputs / "books"
    folder, n = root / name, 1
    while folder.exists() or any(_folder_taken(data, folder)):
        n += 1
        folder = root / f"{name} ({n})"
    _name_files(chapters, settings, len(chapters))
    book = {
        "id": bid,
        "title": title,
        "source": source,
        "format": fmt,
        "created": time.time(),
        "folder": str(folder),
        "settings": settings,
        "licence": licence.label(licence.number()) if licence.commercial() else None,
        "words": sum(int(c["words"]) for c in chapters),
        "chapters": chapters,
    }
    if ref is not None:
        book["ref"] = ref
    (books_dir(data) / bid / "work").mkdir(parents=True, exist_ok=True)
    _write_book(data, bid, book)
    _save_state(data, bid, _new_state(book))
    return book


def _name_files(chapters: list[dict[str, Any]], settings: dict[str, Any], total: int) -> None:
    """Files numbered by the chapter's place in the source (`number`), else by its place among those read."""
    width = max(2, len(str(total)))
    for i, c in enumerate(chapters):
        n = c.get("number") or i + 1
        c["file"] = f"{n:0{width}d} - {safe_name(c['title'], 60) or 'Chapter'}"
        c["chars"] = _flat_chars(spoken_text(c, settings["read_titles"]))


def _add_chapters(
    data: config.DataDir, bid: str, chapters: list[dict[str, Any]], overrides: dict[str, Any] | None = None
) -> int:
    """Appends the chapters the book lacks (by text), read on with the voices in ``overrides`` from now on."""
    with _LOCK:
        book, state = _load(data, bid)
        licence.check_book(book.get("licence"))
        _apply(book, overrides or {})
        have = {str(c.get("text") or "") for c in book["chapters"]}
        new = [c for c in chapters if c["text"] not in have]
        if not new:
            return 0
        numbers = [int(c.get("number") or 0) for c in book["chapters"] + new]
        _name_files(new, book["settings"], max([len(book["chapters"]) + len(new), *numbers]))
        start = len(book["chapters"])
        for i, c in enumerate(new):
            c.setdefault("number", start + i + 1)
        book["chapters"] += new
        book["words"] = sum(int(c["words"]) for c in book["chapters"])
        state["chapters"] += [_new_chapter_state() for _ in new]
        state["status"] = "paused" if state.get("status") == "done" else state.get("status")
        _write_book(data, bid, book)
        _save_state(data, bid, state)
        return len(new)


def _folder_taken(data: config.DataDir, folder: Path) -> list[bool]:
    out = []
    try:
        dirs = list(books_dir(data).iterdir())
    except OSError:
        return out
    for d in dirs:
        b = _read_json(d / "book.json")
        out.append(bool(b) and pathcheck.same(str(_found(data, b.get("folder"), d.name)), folder))
    return out


def find_ref(data: config.DataDir, ref: str) -> str | None:
    """The id of the oldest project whose book.json has this ref."""
    try:
        dirs = list(books_dir(data).iterdir())
    except OSError:
        return None
    found = []
    for d in dirs:
        b = _read_json(d / "book.json")
        if b and b.get("ref") == ref and b.get("id") == d.name:
            found.append((float(b.get("created") or 0.0), d.name))
    return min(found)[1] if found else None


@method("book.start")
async def book_start(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)
    ref = params.get("ref")
    if ref is None:
        return await _start_new(ctx, data, params, None)
    if not isinstance(ref, str) or not ref.strip():
        raise EngineError("bad_request", "'ref' must be a non-empty string")
    if ref in _STARTING:
        raise EngineError("busy", t("book.being_started"))
    _STARTING.add(ref)
    try:
        bid = await aio.run_io(find_ref, data, ref)
        if bid is None:
            return await _start_new(ctx, data, params, ref)
        running = bid in _RUNNING
        book, state = await aio.run_io(_load, data, bid)
        if running and bid not in _RUNNING:  # the job ended during the read, which may hold its state from before
            book, state = await aio.run_io(_load, data, bid)
        out = {
            "id": bid,
            "folder": book["folder"],
            "chapters": len(book["chapters"]),
            "words": book.get("words"),
            "ref": ref,
            "licence": licence.read_label(book.get("licence")),
            "existing": True,
        }
        if bid in _RUNNING:
            return {**out, "job": _RUNNING[bid], "status": "running"}
        if state.get("status") == "done":
            return {**out, "job": None, "status": "done"}
        return {**out, **await _resume(ctx, data, bid, book), "status": "running"}
    finally:
        _STARTING.discard(ref)


async def _start_new(ctx: Context, data: config.DataDir, params: dict[str, Any], ref: str | None) -> dict[str, Any]:
    settings = _settings(params)
    chapters = _clean_chapters(params.get("chapters"))
    title = re.sub(r"\s+", " ", str(params.get("title") or "")).strip() or "Book"
    if settings["cast"] and not cast.installed(data.root):
        raise EngineError("not_ready", t("cast.not_installed"))
    vs = await _voices(ctx, data, settings)
    v = vs["narrator"]
    if tts.is_busy():
        raise tts.busy_error(t("busy.another_generation"))
    settings["output_format"] = v.out_fmt
    source = params.get("source") if isinstance(params.get("source"), str) else None
    fmt = params.get("format") if isinstance(params.get("format"), str) else None
    book = await aio.run_io(_create, data, title, source, fmt, chapters, settings, ref)
    try:
        job = _start(ctx, data, book["id"], vs)
    except EngineError:  # another job took the slot while the project was written
        await aio.run_io(pathcheck.remove_tree, book_dir(data, book["id"]), ignore_errors=True)
        raise
    return {
        "id": book["id"],
        "job": job,
        "folder": book["folder"],
        "chapters": len(chapters),
        "words": book["words"],
        "ref": ref,
        "licence": licence.read_label(book.get("licence")),
        "existing": False,
        "status": "running",
        **v.choice.fields(),
        **v.ref_fields,
    }


def _cast_summary(found: dict[str, Any]) -> dict[str, Any]:
    return {
        "mode": found.get("mode"),
        "narrator": found.get("narrator"),
        "characters": (found.get("characters") or [])[:CAST_LIST],
        "lines": found.get("lines"),
        "voices": found.get("voices"),
    }


@method("book.cast")
async def book_cast(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    """Finds who speaks in a book before it is read: the result is kept, and book.start of the same chapters, language
    and mode uses it. ``"again": true`` reads every chapter with speech again, kept results or not."""
    data = config.data_dir(ctx)
    chapters = _clean_chapters(params.get("chapters"))
    lang, _ = tts.speech_language(params)
    mode = _cast_mode(params)
    again = params.get("again", False)
    if not isinstance(again, bool):
        raise EngineError("bad_request", "'again' must be true or false")
    texts = [c["text"] for c in chapters]
    key = cast.key(texts, lang, mode)
    found = None if again else await aio.run_io(_cached_cast, data, texts, lang, mode)
    if found is not None:
        return {"key": key, "job": None, **_cast_summary(found)}
    if not cast.installed(data.root):
        raise EngineError("not_ready", t("cast.not_installed"))
    book = {"settings": {"language": lang, "cast": mode}}
    if again:
        todo = [tx for tx in texts if any(cast.has_speech(p) for p in cast.paragraphs(tx))]
    else:
        todo = await aio.run_io(_unsearched, data, texts, lang, mode)
    job = tts.start_exclusive(
        ctx,
        lambda j: _cast_job(ctx, j, data, texts, todo, book, key, again),
        t("busy.another_generation"),
        "cast",
    )
    _CASTING[0] = job
    return {"key": key, "job": job}


async def _cast_job(
    ctx: Context,
    job: str,
    data: config.DataDir,
    texts: list[str],
    todo: list[str],
    book: dict[str, Any],
    key: str,
    again: bool,
) -> None:
    def progress(pct: float) -> None:
        ctx.emit("book.cast_progress", {"key": key, "pct": round(pct * 100, 1)}, job=job)

    def end(event: str, payload: dict[str, Any]) -> None:
        _CASTING[0] = None
        tts.release_job(job)
        ctx.emit(event, {"key": key, **payload}, job=job)

    try:
        progress(0.0)
        found = await _search(ctx, data, texts, todo, book, progress, job, again=again)
        end("book.cast_done", _cast_summary(found))
    except asyncio.CancelledError:
        end("book.cast_error", {"code": "cancelled", "message": t("cast.cancelled")})
    except Exception as exc:
        end("book.cast_error", failure(exc, t("cast.failed_error")))
    finally:
        _CASTING[0] = None
        tts.release_job(job)


@method("book.cast_status")
async def book_cast_status(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    """``{"chapters": [{"title","text"}], "language", "cast"}`` -> ``{"searched": [bool, ...]}``: which chapters need no
    new search, one per chapter given (an empty one or one without speech needs none)."""
    data = config.data_dir(ctx)
    raw = params.get("chapters")
    if not isinstance(raw, list):
        raise EngineError("bad_request", '\'chapters\' must be a list of {"title", "text"}')
    lang, _ = tts.speech_language(params)
    mode = _cast_mode(params)
    texts = [str(c.get("text") or "").strip() if isinstance(c, dict) else "" for c in raw]
    index = await aio.run_io(_load_index, data, lang, mode)
    speech = [any(cast.has_speech(p) for p in cast.paragraphs(tx)) for tx in texts]
    return {"searched": [_chapter_cast(index, tx) is not None for tx in texts], "speech": speech}


@method("book.cast_cancel")
async def book_cast_cancel(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    job = _CASTING[0]
    if job is None:
        return {"cancelled": False}
    ctx.cancel(job)
    return {"cancelled": True}


async def _overrides(data: config.DataDir, params: dict[str, Any]) -> dict[str, Any]:
    """The settings a request changes for the chapters read from now on: ``voice_id``, ``voices`` (the roles given),
    ``cast`` and the flags; each voice named must have a recording."""
    out: dict[str, Any] = {}
    voice_id = params.get("voice_id")
    if voice_id is not None:
        if not isinstance(voice_id, str) or not voice_id:
            raise EngineError("bad_request", "'voice_id' must be a voice id")
        out["voice_id"] = voice_id
    roles = params.get("voices")
    if roles is not None:
        if not isinstance(roles, dict) or any(r not in ("men", "women") for r in roles):
            raise EngineError("bad_request", '\'voices\' must be {"men"?, "women"?}')
        out["voices"] = {r: v for r, v in roles.items() if v is None or isinstance(v, str)}
    if params.get("cast") is not None:
        out["cast"] = _cast_mode(params)
    for flag in ("m4b", "read_titles", "exact_stress"):
        if params.get(flag) is not None:
            if not isinstance(params[flag], bool):
                raise EngineError("bad_request", f"'{flag}' must be true or false")
            out[flag] = params[flag]
    for vid in [out.get("voice_id"), *(out.get("voices") or {}).values()]:
        if vid:
            await aio.run_io(voices.read_meta, data, vid)
            await voices.check_commercial(data, vid)
            if not await aio.run_io(data.reference(vid).is_file):
                raise EngineError("not_found", t("book.no_recording"))
    return out


def _apply(book: dict[str, Any], overrides: dict[str, Any]) -> bool:
    """Puts ``overrides`` in the book's settings; whether one changed."""
    st, changed = book["settings"], False
    for key, given in overrides.items():
        value = {**(st.get("voices") or {}), **given} if key == "voices" else given
        if st.get(key) != value:
            st[key] = value
            changed = True
    return changed


def _set_settings(data: config.DataDir, bid: str, overrides: dict[str, Any]) -> dict[str, Any]:
    with _LOCK:
        book, _ = _load(data, bid)
        if _apply(book, overrides):
            _write_book(data, bid, book)
        return book


@method("book.add")
async def book_add(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    """``{"id", "chapters": [{"title","text","number"?}], "voice_id"?, "voices"?, "cast"?}`` -> as ``book.get``: adds
    the chapters the book lacks, read into its folder by ``book.resume`` (with the voices given, from now on)."""
    data = config.data_dir(ctx)
    bid = str(params.get("id") or "")
    if bid in _RUNNING or bid in _REREADING:
        raise EngineError("busy", t("book.reading_pause_first"))
    chapters = _clean_chapters(params.get("chapters"))
    overrides = await _overrides(data, params)
    added = await aio.run_io(_add_chapters, data, bid, chapters, overrides)
    if not added:
        raise EngineError("bad_request", t("book.chapters_already_in"))
    book, state = await aio.run_io(_load, data, bid)
    return {**summary(data, book, state), "settings": book.get("settings"), "chapter_list": _chapter_rows(book, state)}


@method("book.settings")
async def book_settings(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    """``{"id", ...}`` -> ``{}``: the settings of ``book.add`` for what the book reads from now on, also while it is
    read (an M4B ticked then is made when the reading ends)."""
    data = config.data_dir(ctx)
    bid = str(params.get("id") or "")
    overrides = await _overrides(data, params)
    if overrides:
        await aio.run_io(_set_settings, data, bid, overrides)
    return {}


@method("book.resume")
async def book_resume(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)
    bid = str(params.get("id") or "")
    book, state = await aio.run_io(_load, data, bid)
    if bid in _RUNNING:
        raise EngineError("busy", t("book.reading_already"))
    if state.get("status") == "done":
        raise EngineError("bad_request", t("book.finished"))
    licence.check_book(book.get("licence"))
    overrides = await _overrides(data, params)
    if overrides:
        book = await aio.run_io(_set_settings, data, bid, overrides)
    return {
        "id": bid,
        "folder": book["folder"],
        "chapters": len(book["chapters"]),
        **await _resume(ctx, data, bid, book),
    }


async def _resume(ctx: Context, data: config.DataDir, bid: str, book: dict[str, Any]) -> dict[str, Any]:
    licence.check_book(book.get("licence"))
    vs = await _voices(ctx, data, book["settings"])
    v = vs["narrator"]
    return {"job": _start(ctx, data, bid, vs), **v.choice.fields(), **v.ref_fields}


def _start(ctx: Context, data: config.DataDir, bid: str, vs: dict[str, _Voice]) -> str:
    """Loop thread, with no await since the busy checks."""
    if bid in _RUNNING:
        raise EngineError("busy", t("book.reading_already"))
    if bid in _REREADING:
        raise EngineError("busy", t("book.reading_again"))
    job = tts.start_exclusive(ctx, lambda j: _run(ctx, j, data, bid, vs), t("busy.another_generation"), "book")
    _RUNNING[bid] = job
    _STOP.pop(bid, None)
    return job


@method("book.pause")
async def book_pause(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    bid = str(params.get("id") or "")
    job = _RUNNING.get(bid)
    if job is None:
        raise EngineError("bad_request", t("book.not_reading"))
    _STOP[bid] = "pause"
    ctx.cancel(job)
    return {}


@method("book.cancel")
async def book_cancel(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)
    bid = str(params.get("id") or "")
    job = _RUNNING.get(bid)
    if job is not None:
        _STOP[bid] = "cancel"
        ctx.cancel(job)
        return {}
    _book, state = await aio.run_io(_load, data, bid)
    if state.get("status") != "done":
        await aio.run_io(_drop_partial, data, bid, state, "cancelled")
    return {}


def _drop_partial(data: config.DataDir, bid: str, state: dict[str, Any], status: str) -> None:
    for k, cs in enumerate(state.get("chapters") or []):
        if cs.get("status") != "done":
            cs.clear()
            cs.update(_new_chapter_state())
            with contextlib.suppress(OSError):
                _timing_path(data, bid, k).unlink()
    pathcheck.remove_tree(_work(data, bid), ignore_errors=True)
    _work(data, bid).mkdir(parents=True, exist_ok=True)
    state["status"] = status
    _save_state(data, bid, state)


@method("book.list")
async def book_list(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)

    def scan() -> list[dict[str, Any]]:
        out = []
        try:
            names = sorted(p.name for p in books_dir(data).iterdir())
        except FileNotFoundError:
            return out
        for n in names:
            try:
                book, state = _load(data, n)
            except EngineError:
                continue
            out.append(summary(data, book, state))
        out.sort(key=lambda b: -float(b.get("updated") or 0.0))
        return out

    return {"books": await aio.run_io(scan)}


@method("book.get")
async def book_get(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)
    bid = str(params.get("id") or "")
    book, state = await aio.run_io(_load, data, bid)
    rows = _chapter_rows(book, state)
    if params.get("text") is True:
        for r, c in zip(rows, book["chapters"]):
            r["text"] = c.get("text")
    return {**summary(data, book, state), "settings": book.get("settings"), "chapter_list": rows}


@method("book.delete")
async def book_delete(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)
    bid = str(params.get("id") or "")
    d = book_dir(data, bid)
    if bid in _RUNNING:
        raise EngineError("busy", t("book.reading_pause_or_cancel"))
    if not await aio.run_io(d.is_dir):
        raise EngineError("not_found", t("book.not_found"), f"book {bid!r} does not exist")
    await aio.run_io(pathcheck.remove_tree, d, ignore_errors=True)
    return {}


@method("book.reread")
async def book_reread(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)
    bid = str(params.get("id") or "")
    if bid in _RUNNING:
        raise EngineError("busy", t("book.reading_pause_first"))
    if bid in _REREADING:
        raise EngineError("busy", t("book.reading_again"))
    _REREADING.add(bid)
    try:
        return await _reread_checked(data, bid, params)
    finally:
        _REREADING.discard(bid)


async def _reread_checked(data: config.DataDir, bid: str, params: dict[str, Any]) -> dict[str, Any]:
    book, state = await aio.run_io(_load, data, bid)
    licence.check_book(book.get("licence"))
    n = len(book["chapters"])
    raw = params.get("chapters")
    if raw is None:
        chapters = list(range(n))
    elif isinstance(raw, list) and all(isinstance(k, int) and not isinstance(k, bool) and 0 <= k < n for k in raw):
        chapters = sorted(set(raw))
    else:
        raise EngineError("bad_request", f"'chapters' must be chapter indexes from 0 to {n - 1}")
    overrides = await _overrides(data, params)
    await aio.run_io(_reread, data, bid, book, state, overrides, chapters)
    return {**summary(data, book, state), "settings": book.get("settings"), "chapter_list": _chapter_rows(book, state)}


def _reread(
    data: config.DataDir,
    bid: str,
    book: dict[str, Any],
    state: dict[str, Any],
    overrides: dict[str, Any],
    chapters: list[int],
) -> None:
    with _LOCK:
        if _apply(book, overrides):
            _write_book(data, bid, book)
        for k in chapters:
            cs = state["chapters"][k]
            state["audio_s"] = max(0.0, float(state.get("audio_s") or 0.0) - float(cs.get("audio_s") or 0.0))
            state["elapsed_s"] = max(0.0, float(state.get("elapsed_s") or 0.0) - float(cs.get("elapsed_s") or 0.0))
            old = [
                cs.get("path"),
                _pcm_path(data, bid, k),
                _segs_path(data, bid, k),
                _timing_path(data, bid, k),
                book_dir(data, bid) / "stats" / f"{k + 1:03d}.json",
            ]
            for path in filter(None, old):
                with contextlib.suppress(OSError):
                    Path(path).unlink()
            cs.clear()
            cs.update(_new_chapter_state())
        if chapters and state.get("m4b"):
            with contextlib.suppress(OSError):
                Path(state["m4b"]).unlink()
            state["m4b"] = None
        chs = state["chapters"]
        if not all(cs.get("status") == "done" for cs in chs):
            started = any(cs.get("status") in ("done", "partial") for cs in chs)
            state["status"] = "paused" if started else "new"
            state["error"] = None
        state["current"] = next((k for k, cs in enumerate(chs) if cs.get("status") != "done"), 0)
        _save_state(data, bid, state)


@method("book.play")
async def book_play(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    """The app plays WAV only: another format is decoded to ``<data>/tmp/play``."""
    data = config.data_dir(ctx)
    bid = str(params.get("id") or "")
    k = params.get("index")
    if isinstance(k, bool) or not isinstance(k, int):
        raise EngineError("bad_request", "'index' must be a chapter index")
    _book, state = await aio.run_io(_load, data, bid)
    chs = state.get("chapters") or []
    if not 0 <= k < len(chs) or chs[k].get("status") != "done" or not chs[k].get("path"):
        raise EngineError("not_found", t("book.chapter_not_finished"))
    path = str(chs[k]["path"])
    return {"path": path, "path_play": await aio.run_io(_playable, data, bid, k, path)}


def _playable(data: config.DataDir, bid: str, k: int, path: str | Path) -> Path:
    path = Path(path)
    if not path.is_file():
        raise EngineError("not_found", t("book.chapter_audio_gone"))
    if path.name.lower().endswith(".wav"):
        return path
    dst = data.tmp / media.PLAY_DIR / f"book-{bid}-{k + 1:03d}.wav"
    if dst.is_file() and dst.stat().st_mtime >= path.stat().st_mtime:
        return dst
    return Path(media.play_wav(path, dst, SR, channels=1))


def _pcm(x: np.ndarray) -> bytes:
    return (np.clip(x, -1.0, 1.0) * 32767.0).round().astype("<i2").tobytes()


Seg = tuple[str, int, str, str, str | None, str | None]  # text, pause, kind, voice, style mark, speed mark


def _prepare_chapter(
    data: config.DataDir,
    bid: str,
    k: int,
    book: dict[str, Any],
    state: dict[str, Any],
    count: Any,
    roles: dict[str, Any] | None = None,
    supported: frozenset[str] | None = None,
) -> list[Seg]:
    with _LOCK:
        return _prepare_chapter_locked(data, bid, k, book, state, count, roles, supported)


def _prepare_chapter_locked(
    data: config.DataDir,
    bid: str,
    k: int,
    book: dict[str, Any],
    state: dict[str, Any],
    count: Any,
    roles: dict[str, Any] | None,
    supported: frozenset[str] | None = None,
) -> list[Seg]:
    """roles: the chapter in the cast, its "roles" and "remarks" by paragraph; supported: the speech marks the model
    uses."""
    path = _segs_path(data, bid, k)
    cs = state["chapters"][k]
    saved = _read_json(path)
    segs: list[Seg] | None = None
    if saved and cs.get("status") == "partial":
        segs = [
            (
                str(s[0]),
                int(s[1]),
                str(s[2]),
                str(s[3]) if len(s) > 3 else "narrator",
                s[4] if len(s) > 4 else None,
                s[5] if len(s) > 5 else None,
            )
            for s in saved.get("segments") or []
        ]
    if not segs:
        ch = book["chapters"][k]
        text = str(ch.get("text") or "")
        title = ch.get("title") if book["settings"].get("read_titles", True) else None
        if title and heading_in_text(str(title), text):
            title = None
        found = roles or {}
        said, cut = dict(found.get("roles") or {}), dict(found.get("remarks") or {})
        lang = str(book["settings"].get("language") or "")
        split = (
            None
            if roles is None
            else (lambda j, par: cast.pieces(par, said.get(str(j), "n"), cut.get(str(j), ()), lang))
        )
        segs = narration.voiced_segments(title, text, count, split, supported)
        if not segs:
            segs = [(".", narration.PAUSES["end"], "end", "narrator", None, None)]
        path.parent.mkdir(parents=True, exist_ok=True)
        _write_json(path, {"segments": [list(s) for s in segs]})
        cs.clear()
        cs.update(_new_chapter_state())
        cs["status"] = "partial"
        cs["segments"] = len(segs)
        for p in (_pcm_path(data, bid, k), _timing_path(data, bid, k)):
            with contextlib.suppress(OSError):
                p.unlink()
    pcm = _pcm_path(data, bid, k)
    keep = int(cs.get("bytes") or 0)
    if pcm.exists() or keep:
        with pcm.open("ab"):  # creates it when missing
            pass
        size = pcm.stat().st_size
        if size < keep:
            log.warning("book %s chapter %d: %d bytes on disk, %d recorded; starting it again", bid, k + 1, size, keep)
            cs.update({"segment": 0, "bytes": 0, "chars_done": 0, "audio_s": 0.0, "stats": []})
            keep = 0
        if size != keep:
            with pcm.open("r+b") as fh:
                fh.truncate(keep)
    cs["status"] = "partial"
    cs["segments"] = len(segs)
    _save_state(data, bid, state)
    return segs


def _segment_audio(src: str | Path, chars: int) -> tuple[np.ndarray, dict[str, Any]]:
    x, sr = au.read_mono(src)
    x = narration.trim(au.resample(x, sr, SR), SR)
    return x, narration.measure(x, SR, chars)


def _commit(
    data: config.DataDir,
    bid: str,
    state: dict[str, Any],
    k: int,
    i: int,
    x: np.ndarray,
    pause_ms: int,
    chars: int,
    dt: float,
    stat: dict[str, Any],
) -> float:
    parts = [au.silence(narration.LEAD_MS)] if i == 0 else []
    parts += [x, au.silence(narration.gap(pause_ms))]
    data_bytes = _pcm(np.concatenate(parts))
    pcm = _pcm_path(data, bid, k)
    with _LOCK:
        return _append(data, bid, state, k, i, pcm, data_bytes, chars, dt, stat)


def _append(
    data: config.DataDir,
    bid: str,
    state: dict[str, Any],
    k: int,
    i: int,
    pcm: Path,
    data_bytes: bytes,
    chars: int,
    dt: float,
    stat: dict[str, Any],
) -> float:
    cs = state["chapters"][k]
    stats = cs.setdefault("stats", [])
    del stats[i:]
    lead = narration.LEAD_MS / 1000.0 if i == 0 else 0.0
    stats.append({**stat, "at": round(int(cs.get("bytes") or 0) / BYTES_PER_S + lead, 3), "licence": licence.number()})
    with pcm.open("ab") as fh:
        if fh.tell() != int(cs.get("bytes") or 0):
            fh.truncate(int(cs.get("bytes") or 0))
            fh.seek(int(cs.get("bytes") or 0))
        fh.write(data_bytes)
        fh.flush()
        os.fsync(fh.fileno())
        size = fh.tell()
    added = len(data_bytes) / BYTES_PER_S
    cs.update(
        {
            "segment": i + 1,
            "bytes": size,
            "chars_done": int(cs.get("chars_done") or 0) + chars,
            "audio_s": round(float(cs.get("audio_s") or 0.0) + added, 3),
            "elapsed_s": round(float(cs.get("elapsed_s") or 0.0) + dt, 3),
        }
    )
    state["audio_s"] = round(float(state.get("audio_s") or 0.0) + added, 3)
    state["elapsed_s"] = round(float(state.get("elapsed_s") or 0.0) + dt, 3)
    state["current"] = k
    _save_state(data, bid, state)
    return added


def _finish_chapter(
    data: config.DataDir, bid: str, book: dict[str, Any], state: dict[str, Any], k: int, fmt: str
) -> Path:
    import soundfile as sf

    pcm = _pcm_path(data, bid, k)
    made_under = licence.joined(s.get("licence") for s in state["chapters"][k].get("stats") or [])
    folder = Path(book["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    stem = book["chapters"][k]["file"]
    wav = folder / f"{stem}.wav" if fmt == "wav" else _work(data, bid) / f"{k + 1:03d}.wav"
    part = wav.with_name(wav.name + ".part")
    size = pcm.stat().st_size
    block_bytes = 1 << 22

    def blocks() -> Iterator[bytes]:
        with pcm.open("rb") as src:
            while True:
                b = src.read(block_bytes)
                if not b:
                    return
                yield np.frombuffer(b[: len(b) // 2 * 2], dtype="<i2").astype(np.float32) / 32767.0

    meter = narration.ChapterMeter(SR)
    for x in blocks():
        meter.feed(x)
    gain = meter.gain()
    try:
        with sf.SoundFile(part, "w", SR, 1, "PCM_16", format="RF64" if size > WAV_LIMIT else "WAV") as out:
            out.comment = au.ai_tag(made_under)
            for x in blocks():
                out.write(np.clip(x * gain, -1.0, 1.0))
        part.replace(wav)
    except sf.LibsndfileError as exc:
        au.no_room(wav, size, exc)
        raise
    finally:
        part.unlink(missing_ok=True)
    loud_in = meter.loudness()
    level = {
        "lufs_in": round(loud_in, 2) if loud_in is not None else None,
        "gain_db": round(20 * np.log10(gain), 2),
        "peak_dbfs": round(20 * np.log10(max(meter.peak * gain, 1e-9)), 2),
    }
    path = wav
    if fmt != "wav":
        ext = media._EXPORT[fmt]["ext"]
        dest = folder / f"{stem}.{ext}"
        try:
            media.export(wav, fmt, dest, ENCODE_QUALITY, ai_generated=au.ai_tag(made_under))
            wav.unlink()
            path = dest
        except EngineError as exc:
            log.warning("book %s chapter %d: saving as %s failed (%s); keeping it as WAV", bid, k + 1, fmt, exc.message)
            path = folder / f"{stem}.wav"
            wav.replace(path)
    with _LOCK:
        cs = state["chapters"][k]
        stats = cs.pop("stats", [])
        title = book["chapters"][k]["title"]
        duration_s = round(size / BYTES_PER_S, 3)
        (book_dir(data, bid) / "stats").mkdir(parents=True, exist_ok=True)
        _write_json(
            book_dir(data, bid) / "stats" / f"{k + 1:03d}.json",
            {"title": title, "level": level, "segments": stats},
        )
        saved = _read_json(_segs_path(data, bid, k)) or {}
        timed = timeline(saved.get("segments") or [], stats, duration_s, title)
        timing = None
        if timed is None:
            log.warning("book %s chapter %d: segment records incomplete, no segment timing", bid, k + 1)
        else:
            timing = _timing_path(data, bid, k)
            timing.parent.mkdir(parents=True, exist_ok=True)
            _write_json(
                timing, {"chapter": k, "title": title, "path": path, "duration_s": duration_s, "segments": timed}
            )
        cs.update(
            {
                "status": "done",
                "path": str(path),
                "duration_s": duration_s,
                "level": level,
                "licence": licence.read_label(made_under),
                "segments_path": str(timing) if timing else None,
            }
        )
        _save_state(data, bid, state)
    for p in (pcm, _segs_path(data, bid, k)):
        with contextlib.suppress(OSError):
            p.unlink()
    return path


def timeline(
    segs: list[Any], stats: list[dict[str, Any]], duration_s: float, title: str | None = None
) -> list[dict[str, Any]] | None:
    """Each segment's speech in the chapter file, from ``_commit``'s layout: LEAD_MS of silence, then per segment its
    trimmed audio (starting at its stat's ``at``, ``dur`` long) and the gap after it. None when a stat is missing."""
    by_i = {m.get("i"): m for m in stats}
    if not segs or any(i not in by_i or by_i[i].get("at") is None for i in range(len(segs))):
        return None
    kinds = [str(s[2]) for s in segs]
    n_title = kinds.index("title") + 1 if "title" in kinds else 0
    out = []
    for i, s in enumerate(segs):
        m = by_i[i]
        start = float(m["at"])
        row: dict[str, Any] = {
            "text": str(s[0]),
            "start": round(start, 3),
            "end": round(min(start + float(m.get("dur") or 0.0), duration_s), 3),
        }
        if i < n_title:
            row["kind"] = "title"
            if n_title == 1 and title:
                row["text"] = title
        out.append(row)
    return out


def _ffmeta(s: str) -> str:
    return re.sub(r"([=;#\\\n])", r"\\\1", s)


def _chapters_licences(state: dict[str, Any]) -> tuple[int, ...]:
    """The licences the finished chapters were made under, none when one is Personal: so is one without the field."""
    done = (cs for cs in state["chapters"] if cs.get("status") == "done" and cs.get("path"))
    return licence.joined(cs.get("licence") for cs in done)


def _make_m4b(
    data: config.DataDir,
    bid: str,
    book: dict[str, Any],
    state: dict[str, Any],
    on_progress: Any = None,
    stop: threading.Event | None = None,
) -> Path | None:
    exe = media.ffmpeg_path()
    if not exe:
        log.info("book %s: no ffmpeg, no M4B", bid)
        return None
    _, _, encoders, _ = media._ffmpeg_lists()
    if "aac" not in encoders:
        log.info("book %s: this ffmpeg has no AAC encoder, no M4B", bid)
        return None
    work = _work(data, bid)
    work.mkdir(parents=True, exist_ok=True)
    lst, meta = work / "m4b.txt", work / "m4b.meta"
    rows, at_ms = [], 0
    lines: list[str] = []
    for c, cs in sorted(zip(book["chapters"], state["chapters"]), key=lambda p: str(p[0].get("file") or "")):
        if cs.get("status") != "done" or not cs.get("path"):
            continue
        rows.append("file '" + str(cs["path"]).replace("'", "'\\''") + "'")
        dur = round(float(cs.get("duration_s") or cs.get("audio_s") or 0.0) * 1000)
        lines += [
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={at_ms}",
            f"END={at_ms + dur}",
            f"title={_ffmeta(str(c['title']))}",
        ]
        at_ms += dur
    if not rows:
        return None
    head = [
        ";FFMETADATA1",
        f"title={_ffmeta(str(book.get('title') or 'Book'))}",
        "genre=Audiobook",
        f"comment={_ffmeta(au.ai_tag(_chapters_licences(state)))}",
    ]
    lst.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    meta.write_text("\n".join([*head, *lines]) + "\n", encoding="utf-8", newline="\n")
    dest = Path(book["folder"]) / f"{safe_name(str(book.get('title') or 'Book')) or 'Book'}.m4b"
    part = dest.with_name(dest.name + ".part.m4b")
    cmd = [
        exe,
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        lst,
        "-i",
        meta,
        "-map",
        "0:a",
        "-map_metadata",
        "1",
        "-map_chapters",
        "1",
        "-c:a",
        "aac",
        "-b:a",
        M4B_BITRATE,
        "-ac",
        "1",
        "-movflags",
        "+faststart",
        "-progress",
        "pipe:1",
        "-nostats",
        "-f",
        "mp4",
        part,
    ]
    code, err = _ffmpeg_with_progress(cmd, at_ms / 1000.0, on_progress, stop)
    if code != 0 or not part.is_file():
        with contextlib.suppress(OSError):
            part.unlink()
        if not (stop and stop.is_set()):
            log.warning("book %s: the M4B failed: %s", bid, media._tail(err))
        return None
    part.replace(dest)
    for p in (lst, meta):
        with contextlib.suppress(OSError):
            p.unlink()
    state["m4b"] = str(dest)
    _save_state(data, bid, state)
    return dest


def _ffmpeg_with_progress(
    cmd: list[str | Path], total_s: float, on_progress: Any, stop: threading.Event | None
) -> tuple[int, bytes]:
    """Runs ffmpeg with ``-progress pipe:1``: ``on_progress(pct, eta_s)`` about once a second; ``stop`` kills it."""
    cmd = config.arguments(cmd)
    try:
        proc = subprocess.Popen(
            cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=media._FLAGS
        )
    except OSError as exc:
        return -1, str(exc).encode()
    err: list[bytes] = []
    reader = threading.Thread(target=lambda: err.append(proc.stderr.read()), daemon=True)  # type: ignore[union-attr]
    reader.start()
    t0, last = time.time(), 0.0
    for line in proc.stdout:  # type: ignore[union-attr]
        if stop is not None and stop.is_set():
            proc.kill()
            break
        key, _, value = line.decode("ascii", errors="replace").strip().partition("=")
        if key != "out_time_us" or not value.isdigit() or on_progress is None or total_s <= 0:
            continue
        done = int(value) / 1e6
        now = time.time()
        if done > 0 and now - last >= 1.0:
            last = now
            on_progress(min(100.0, 100.0 * done / total_s), (now - t0) * max(0.0, total_s - done) / done)
    proc.wait()
    reader.join(timeout=5)
    return proc.returncode, b"".join(err)


def _progress(book: dict[str, Any], state: dict[str, Any], k: int) -> dict[str, Any]:
    with _LOCK:
        return _progress_locked(book, state, k)


def _progress_locked(book: dict[str, Any], state: dict[str, Any], k: int) -> dict[str, Any]:
    cs = state["chapters"][k]
    return {
        "id": book["id"],
        "chapter": k,
        "chapters": len(book["chapters"]),
        "title": book["chapters"][k]["title"],
        "segment": int(cs.get("segment") or 0),
        "segments": int(cs.get("segments") or 0),
        "chapter_audio_s": round(float(cs.get("audio_s") or 0.0), 2),
        **_totals(book, state),
    }


@dataclass
class _Live:
    """A voice as a running book uses it: the reference it is spoken from and how it is converted."""

    v: _Voice
    choice: accent.Choice
    zs: zsvc.Bound | None
    index_rate: float
    synth_ref: str | Path
    ref_text: str | None
    pitch: int


async def _live(v: _Voice) -> _Live:
    choice, zs, index_rate = v.choice, v.zs, v.rvc_rate
    native = await aio.run_io(accent.prepare, choice, v.ref, v.voice_match) if choice.accent == "native-us" else None
    if choice.accent == "native-us" and native is None:
        choice = accent.Choice("own", choice.native_voice, "unavailable")
    if native is None and choice.converter == "zero-shot":
        zs = None
    if native is not None:
        return _Live(v, choice, zs, native.index_rate, native.ref.path, native.ref.text, native.pitch)
    return _Live(v, choice, zs, index_rate, v.ref, None, 0)


def _cast_path(data: config.DataDir, key: str) -> Path:
    return data.root / "cast" / f"{key}.json"


def _index_path(data: config.DataDir, language: str, mode: str) -> Path:
    return data.root / "cast" / f"lines-{language}-{mode}.json"


def _line_keys(paras: list[str], i: int) -> list[str]:
    """With both neighbours, with one, then alone: a line keeps its result when chapters are joined or split."""
    prev = paras[i - 1] if i else ""
    nxt = paras[i + 1] if i + 1 < len(paras) else ""

    def h(*parts: str) -> str:
        return hashlib.sha256("\x1f".join(parts).encode()).hexdigest()[:20]

    return [h("c", prev, paras[i], nxt), h("l", prev, paras[i]), h("r", paras[i], nxt), h("p", paras[i])]


def _load_index(data: config.DataDir, language: str, mode: str) -> dict[str, Any]:
    return _read_json(_index_path(data, language, mode)) or {"entries": [], "keys": {}}


def _save_cast(data: config.DataDir, key: str, found: dict[str, Any], texts: list[str]) -> None:
    """The book's result, and each speech line's in an index by its text: any part of the book, joined or split
    differently, is read later without a new search."""
    path = _cast_path(data, key)
    path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(path, found)
    lang, mode = str(found.get("language")), str(found.get("mode"))
    index = _load_index(data, lang, mode)
    entries, keys = index["entries"], index["keys"]
    for text, ch in zip(texts, found.get("chapters") or [], strict=False):
        paras = cast.paragraphs(text)
        for i, par in enumerate(paras):
            if not cast.has_speech(par):
                continue
            n = str(i)
            entries.append(
                {
                    "r": (ch.get("roles") or {}).get(n),
                    "s": (ch.get("speakers") or {}).get(n),
                    "m": (ch.get("remarks") or {}).get(n),
                    "b": key,
                }
            )
            *exact, alone = _line_keys(paras, i)
            for k in exact:
                keys[k] = len(entries) - 1
            keys[alone] = len(entries) - 1 if keys.get(alone, len(entries) - 1) == len(entries) - 1 else -1
    _write_json(_index_path(data, lang, mode), index)


def _chapter_cast(index: dict[str, Any], text: str) -> dict[str, Any] | None:
    """A chapter's result put together from its lines found before; None while one of them was never searched."""
    entries, keys = index["entries"], index["keys"]
    paras = cast.paragraphs(text)
    chapter: dict[str, dict[str, Any]] = {"roles": {}, "speakers": {}, "remarks": {}}
    books: Counter[str] = Counter()
    for i, par in enumerate(paras):
        if not cast.has_speech(par):
            continue
        at = next((keys[k] for k in _line_keys(paras, i) if keys.get(k, -1) >= 0), None)
        if at is None:
            return None
        e = entries[at]
        books[e["b"]] += 1
        for field, name in (("r", "roles"), ("s", "speakers"), ("m", "remarks")):
            if e.get(field) is not None:
                chapter[name][str(i)] = e[field]
    return {"book": books.most_common(1)[0][0] if books else None, "chapter": chapter}


def _unsearched(data: config.DataDir, texts: list[str], language: str, mode: str) -> list[str]:
    index = _load_index(data, language, mode)
    return [tx for tx in texts if _chapter_cast(index, tx) is None]


def _merged_characters(books: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lines: Counter[str] = Counter()
    gender: dict[str, str] = {}
    for b in books:
        for c in b.get("characters") or []:
            lines[c["name"]] += int(c.get("lines") or 0)
            gender.setdefault(c["name"], c.get("gender", ""))
    return [{"name": n, "gender": gender[n], "lines": k} for n, k in lines.most_common()]


def _cached_cast(data: config.DataDir, texts: list[str], language: str, mode: str) -> dict[str, Any] | None:
    """The result for these chapters, put together from the chapters found before; None if one was never searched."""
    key = cast.key(texts, language, mode)
    found = _read_json(_cast_path(data, key))
    if found is not None:
        return found
    index = _load_index(data, language, mode)
    parts = [_chapter_cast(index, text) for text in texts]
    if any(p is None for p in parts):
        return None
    keys = Counter(str(p["book"]) for p in parts if p.get("book"))
    books = [b for k, _ in keys.most_common() if (b := _read_json(_cast_path(data, k)))]
    if not books:  # no speech in any of them: nothing to search, every line is the narrator's
        books = [{"version": cast.VERSION, "mode": mode, "language": language, "narrator": {}, "characters": []}]
    chapters = [p["chapter"] for p in parts]
    counts = Counter(r for ch in chapters for r in (ch.get("roles") or {}).values())
    found = {
        **books[0],
        "characters": _merged_characters(books),
        "lines": {"men": counts["m"], "women": counts["f"], "narrator": counts["n"] + counts["e"]},
        "chapters": chapters,
    }
    _cast_path(data, key).parent.mkdir(parents=True, exist_ok=True)
    _write_json(_cast_path(data, key), found)  # its chapters keep pointing at the search that found them
    return found


def _cast_key(book: dict[str, Any]) -> str:
    st = book["settings"]
    return cast.key([str(c.get("text") or "") for c in book["chapters"]], str(st.get("language")), str(st["cast"]))


async def _cast_stage(
    ctx: Context, job: str, data: config.DataDir, bid: str, book: dict[str, Any], state: dict[str, Any]
) -> list[dict[str, Any]]:
    """Each chapter's speech paragraphs, their roles and remarks, found once per book (and kept from book.cast)."""
    texts = [str(c.get("text") or "") for c in book["chapters"]]
    st = book["settings"]
    found = await aio.run_io(_cached_cast, data, texts, str(st.get("language")), str(st["cast"]))
    if found is None:
        k = next((k for k, cs in enumerate(state["chapters"]) if cs.get("status") != "done"), 0)

        def progress(pct: float) -> None:
            ctx.emit(
                "book.progress",
                {**_progress(book, state, k), "stage": "cast", "stage_pct": round(pct * 100, 1)},
                job=job,
            )

        progress(0.0)
        todo = await aio.run_io(_unsearched, data, texts, str(st.get("language")), str(st["cast"]))
        found = await _search(ctx, data, texts, todo, book, progress, job)
    return list(found.get("chapters") or [])


async def _search(
    ctx: Context,
    data: config.DataDir,
    texts: list[str],
    todo: list[str],
    book: dict[str, Any],
    progress: cast.Progress,
    job: str,
    again: bool = False,
) -> dict[str, Any]:
    """Searches only the chapters never searched (`todo`), then puts the result for `texts` together. With `again`
    the result kept for `texts` goes only once the new search is saved, so a refused or cancelled one keeps it."""
    st = book["settings"]
    lang, mode = str(st.get("language")), str(st["cast"])
    if todo:
        found = await _analyze(ctx, data, todo, book, progress, job)
        await aio.run_io(_save_cast, data, cast.key(todo, lang, mode), found, todo)
        if again and cast.key(todo, lang, mode) != cast.key(texts, lang, mode):
            await aio.run_io(lambda: _cast_path(data, cast.key(texts, lang, mode)).unlink(missing_ok=True))
    whole = await aio.run_io(_cached_cast, data, texts, lang, mode)
    if whole is None:
        raise EngineError("internal", t("cast.merge_failed"))
    return whole


async def _analyze(
    ctx: Context,
    data: config.DataDir,
    texts: list[str],
    book: dict[str, Any],
    progress: cast.Progress,
    job: str,
) -> dict[str, Any]:
    """The analysis with the speech models out of the GPU's way, loaded again after."""
    st = book["settings"]
    await tts.release_gpu(ctx, job)
    try:
        return await cast.analyze(data.root, texts, str(st.get("language")), str(st["cast"]), progress)
    finally:
        await tts.load_models(ctx)


async def _run(ctx: Context, job: str, data: config.DataDir, bid: str, vs: dict[str, _Voice]) -> None:
    v = vs["narrator"]
    t_start = time.time()
    jobdir = data.tmp / job
    book: dict[str, Any] | None = None
    state: dict[str, Any] | None = None

    def end(event: str, payload: dict[str, Any]) -> None:
        _RUNNING.pop(bid, None)
        tts.release_job(job)  # free the slot before the app sees the end (it may start the next job)
        ctx.emit(event, {"id": bid, **payload}, job=job)

    try:
        book, state = await aio.run_io(_load, data, bid)
        state["status"], state["error"] = "running", None
        await aio.run_io(_save_state, data, bid, state)
        await aio.run_io(jobdir.mkdir, parents=True, exist_ok=True)
        roles = await _cast_stage(ctx, job, data, bid, book, state) if book["settings"].get("cast") else None
        lives = {name: await _live(vv) for name, vv in vs.items()}
        choice = lives["narrator"].choice
        await speech.yield_gpu()
        todo_ch = [k for k, cs in enumerate(state["chapters"]) if cs.get("status") != "done"]
        log.info(
            "book %s (%s): %d of %d chapter(s) to read, %s, accent %s, voices %s",
            bid,
            job,
            len(todo_ch),
            len(book["chapters"]),
            v.lang,
            choice.accent,
            ", ".join(lives),
        )
        todo: asyncio.Queue[tuple[int, int, int, str | None, Seg] | None] = asyncio.Queue(maxsize=2)
        last_at = [time.time()]
        session = {"audio_s": 0.0, "elapsed_s": 0.0, "retries": 0}
        judges: dict[str, narration.Judge] = {}
        for cs in state["chapters"]:
            for m in cs.get("stats") or []:
                if m.get("spc") is not None and m.get("kind") != "title" and not m.get("marked"):
                    judges.setdefault(str(m.get("voice") or "narrator"), narration.Judge()).accept(m)

        def who(voice: str) -> tuple[_Live, float, str]:
            """The voice that reads a segment, its expressiveness, and the judge it is measured against."""
            if voice in lives:
                return lives[voice], max(v.temperature, narration.CHARACTER_EXPRESSIVENESS), voice
            if voice == "expressive":
                return lives["narrator"], narration.EXPRESSIVE_NARRATOR, voice
            return lives["narrator"], v.temperature, "narrator"

        async def synth(k: int, i: int, s: Seg, tag: str = "tts") -> str:
            seg, voice, style, speed = s[0], s[3], s[4], s[5]
            lv, temperature, _ = who(voice)
            async with zsvc.gpu_turn(lv.zs.turn if lv.zs is not None else None):
                return await v.backend.synthesize(
                    seg,
                    v.lang,
                    lv.synth_ref,
                    SynthParams(
                        out_path=jobdir / f"c{k}_s{i}_{tag}.wav",
                        temperature=temperature,
                        quality=v.quality,
                        duration_factor=v.duration_factor * marks.speed_factor(speed),
                        reference_text=lv.ref_text,
                        style=style,
                    ),
                )

        async def convert(k: int, i: int, path: str, voice: str, tag: str = "") -> str | Path:
            """The segment's final speech, watermarked."""
            lv = who(voice)[0]
            dst: str | Path = path
            if lv.zs is not None:
                dst = jobdir / f"c{k}_s{i}_vc{tag}.wav"
                await lv.zs.convert(path, dst)
            elif lv.v.worker is not None:
                dst = jobdir / f"c{k}_s{i}_rvc{tag}.wav"
                await lv.v.worker.convert(path, dst, lv.v.pth, lv.v.idx, lv.index_rate, pitch=lv.pitch)
            await watermark.mark(dst)
            return dst

        async def produce() -> None:
            for k in todo_ch:
                parts = None if roles is None else roles[k]
                segs = await aio.run_io(
                    _prepare_chapter, data, bid, k, book, state, v.backend.count_tokens, parts, v.backend.marks
                )
                start = int(state["chapters"][k].get("segment") or 0)
                ctx.emit("book.progress", _progress(book, state, k), job=job)
                for i in range(start, len(segs)):
                    kind, voice = segs[i][2:4]
                    t0 = time.time()
                    path = await synth(k, i, segs[i])
                    log.info(
                        "book %s ch %d seg %d/%d (%s, %s): %.2fs",
                        bid,
                        k + 1,
                        i + 1,
                        len(segs),
                        kind,
                        voice,
                        time.time() - t0,
                    )
                    await todo.put((k, i, len(segs), path, segs[i]))
                if start >= len(segs):  # every segment was committed before a stop: only the chapter file is missing
                    await todo.put((k, len(segs) - 1, len(segs), None, ("", 0, "", "narrator", None, None)))
            await todo.put(None)

        async def add_segment(k: int, i: int, path: str, s: Seg) -> None:
            seg, pause, kind, voice = s[:4]
            marked = s[4] is not None or s[5] is not None
            files = [path]
            src = await convert(k, i, path, voice)
            files.append(src)
            x, m = await aio.run_io(_segment_audio, src, len(seg))
            for again in range(EMPTY_TRIES):
                if m["dur"] >= EMPTY_S:
                    break
                log.warning("book %s ch %d seg %d: no speech in %r, made again", bid, k + 1, i + 1, seg)
                p_again = await synth(k, i, s, f"empty{again}")
                s_again = await convert(k, i, p_again, voice, f"e{again}")
                files += [p_again, s_again]
                x, m = await aio.run_io(_segment_audio, s_again, len(seg))
            silent = m["dur"] < EMPTY_S
            if silent:
                x = au.silence(narration.PAUSES["voice"])
                m = {**m, "dur": round(len(x) / SR, 3)}
            judged_by = who(voice)[2]
            judge = judges.setdefault(judged_by, narration.Judge())
            # a title or a marked segment differs on purpose: it neither judges nor is judged
            checked = QUALITY_CHECKS and kind != "title" and not silent and not marked
            score, why = judge.deviation(m) if checked else (0.0, [])
            retried = None
            if score > 1.0:
                session["retries"] += 1
                p2 = await synth(k, i, s, "tts2")
                s2 = await convert(k, i, p2, voice, "2")
                files += [p2, s2]
                x2, m2 = await aio.run_io(_segment_audio, s2, len(seg))
                score2, _why2 = judge.deviation(m2)
                retried = {
                    "why": why,
                    "score": round(score, 2),
                    "score2": round(score2, 2),
                    "kept": "second" if score2 < score else "first",
                }
                log.info(
                    "book %s ch %d seg %d: outlier (%s), made again: %s (%.2f -> %.2f)",
                    bid,
                    k + 1,
                    i + 1,
                    ", ".join(why),
                    retried["kept"],
                    score,
                    score2,
                )
                if score2 < score:
                    x, m = x2, m2
            fix_db = judge.level_fix_db(m) if checked else 0.0
            if fix_db:
                x = x * np.float32(10 ** (fix_db / 20.0))
            if kind != "title" and not silent and not marked:
                judge.accept(m)
            stat = {
                "i": i,
                "kind": kind,
                **({"marked": True} if marked else {}),
                "voice": judged_by,
                "pause_ms": pause,
                "chars": len(seg),
                "dur": m["dur"],
                "spc": round(m["spc"], 5),
                "lufs": None if m["lufs"] is None else round(m["lufs"], 2),
                "f0": None if m["f0"] is None else round(m["f0"], 1),
                "fix_db": round(fix_db, 2),
                "retried": retried,
            }
            now = time.time()
            dt, last_at[0] = now - last_at[0], now
            # The commit finishes even when the job is stopped meanwhile: the PCM and its record stay together.
            fut = asyncio.ensure_future(aio.run_io(_commit, data, bid, state, k, i, x, pause, len(seg), dt, stat))
            try:
                added = await asyncio.shield(fut)
            except asyncio.CancelledError:
                with contextlib.suppress(Exception):
                    await fut
                raise
            session["audio_s"] += added
            session["elapsed_s"] += dt
            for p in {Path(f) for f in files}:
                with contextlib.suppress(OSError):
                    await aio.run_io(p.unlink)
            ctx.emit(
                "book.progress",
                {**_progress(book, state, k), "segment_rtf": round(dt / added, 3) if added else None},
                job=job,
            )

        async def consume() -> None:
            async for k, i, n, path, s in aio.queue_items(todo):
                if path is not None:
                    await add_segment(k, i, path, s)
                if i == n - 1:
                    # Shielded like the commit; a stop meanwhile takes effect once the chapter is reported.
                    fut = asyncio.ensure_future(aio.run_io(_finish_chapter, data, bid, book, state, k, v.out_fmt))
                    stop: asyncio.CancelledError | None = None
                    try:
                        out = await asyncio.shield(fut)
                    except asyncio.CancelledError as exc:
                        stop = exc
                        out = await fut
                    cs = state["chapters"][k]
                    audio, el = float(cs.get("audio_s") or 0.0), float(cs.get("elapsed_s") or 0.0)
                    log.info(
                        "book %s chapter %d done: %.1fs of audio in %.1fs (RTF %.2f), level %s",
                        bid,
                        k + 1,
                        audio,
                        el,
                        el / audio if audio else 0.0,
                        cs.get("level"),
                    )
                    ctx.emit(
                        "book.chapter",
                        {
                            "id": bid,
                            "index": k,
                            "title": book["chapters"][k]["title"],
                            "path": out,
                            "segments_path": cs.get("segments_path"),
                            "duration_s": cs.get("duration_s"),
                            "audio_s": audio,
                            "elapsed_s": round(el, 1),
                            "rtf": round(el / audio, 3) if audio else None,
                            "level": cs.get("level"),
                            **_totals(book, state),
                        },
                        job=job,
                    )
                    last_at[0] = time.time()
                    if stop is not None:
                        raise stop

        attempt, audio_at_failure = 0, 0.0
        while True:
            try:
                await aio.gather_or_cancel(produce(), consume())
                break
            except Exception as exc:
                if not _short_of_memory(exc):
                    raise
                if session["audio_s"] > audio_at_failure:
                    attempt = 0
                if attempt >= len(MEMORY_RETRY_WAIT_S):
                    raise
                wait, audio_at_failure = MEMORY_RETRY_WAIT_S[attempt], session["audio_s"]
                attempt += 1
                log.warning(
                    "book %s: short of memory (%s: %s); trying again in %.0fs (%d of %d)",
                    bid,
                    type(exc).__name__,
                    exc,
                    wait,
                    attempt,
                    len(MEMORY_RETRY_WAIT_S),
                )
                k = next((k for k, cs in enumerate(state["chapters"]) if cs.get("status") != "done"), 0)
                ctx.emit("book.progress", {**_progress(book, state, k), "stage": "memory", "retry_in_s": wait}, job=job)
                gc.collect()
                await asyncio.sleep(wait)
                todo_ch = [k for k, cs in enumerate(state["chapters"]) if cs.get("status") != "done"]
                todo = asyncio.Queue(maxsize=2)
                last_at[0] = time.time()
        m4b = None
        latest = await aio.run_io(_read_json, book_dir(data, bid) / "book.json")  # M4B may be ticked while it reads
        if (latest or book)["settings"].get("m4b"):
            last_k = len(book["chapters"]) - 1
            ctx.emit("book.progress", {**_progress(book, state, last_k), "stage": "m4b", "stage_pct": 0.0}, job=job)

            def m4b_progress(pct: float, eta_s: float) -> None:
                ctx.emit(
                    "book.progress",
                    {
                        **_progress(book, state, last_k),
                        "stage": "m4b",
                        "stage_pct": round(pct, 1),
                        "stage_eta_s": round(eta_s),
                    },
                    job=job,
                )

            stop_m4b = threading.Event()
            try:
                m4b = await aio.run_io(_make_m4b, data, bid, book, state, m4b_progress, stop_m4b)
            except asyncio.CancelledError:
                stop_m4b.set()
                raise
        state["status"] = "done"
        await aio.run_io(_save_state, data, bid, state)
        await aio.run_io(pathcheck.remove_tree, _work(data, bid), ignore_errors=True)
        log.info("book %s done in %.1fs (this session: %.1fs of audio)", bid, time.time() - t_start, session["audio_s"])
        end(
            "book.done",
            {
                "folder": book["folder"],
                "m4b": m4b,
                "m4b_requested": bool(book["settings"].get("m4b")),
                "chapters": len(book["chapters"]),
                **_totals(book, state),
                "session_elapsed_s": round(time.time() - t_start, 1),
                "session_audio_s": round(session["audio_s"], 2),
                "retries": session["retries"],
                **choice.fields(),
                **v.ref_fields,
            },
        )
    except asyncio.CancelledError:
        if bid not in _STOP and aio.closing():  # state.json still says "running": the next engine offers a resume
            raise
        if book is None or state is None:
            book, state = await aio.run_io(_load, data, bid)
        if _STOP.get(bid) != "cancel":
            state["status"] = "paused"
            await aio.run_io(_save_state, data, bid, state)
        if _STOP.get(bid) == "cancel":  # asked for, maybe while the pause was saved
            await aio.run_io(_drop_partial, data, bid, state, "cancelled")
            end("book.error", {"code": "cancelled", "message": t("book.cancelled")})
        else:
            _RUNNING.pop(bid, None)
            end("book.paused", summary(data, book, state))
    except Exception as exc:
        error = failure(exc, t("book.failed_error"))
        await _failed(data, bid, state, error)
        end("book.error", error)
    finally:
        _RUNNING.pop(bid, None)
        _STOP.pop(bid, None)
        tts.release_job(job)
        await aio.run_io(pathcheck.remove_tree, jobdir, ignore_errors=True)


def _short_of_memory(exc: BaseException | None) -> bool:
    """Worth waiting for: not when the worker says retrying cannot help (too little RAM in all)."""
    chain = []
    while exc is not None:
        chain.append(exc)
        exc = exc.__cause__
    if any(getattr(e, "permanent", False) for e in chain):
        return False
    return any(
        isinstance(e, (MemoryError, WorkerDied)) or getattr(e, "code", None) in ("no_memory", "no_vram") for e in chain
    )


async def _failed(data: config.DataDir, bid: str, state: dict[str, Any] | None, error: dict[str, str]) -> None:
    if state is None:
        return
    state["status"] = "error"
    state["error"] = error
    with contextlib.suppress(Exception):
        await aio.run_io(_save_state, data, bid, state)
