from __future__ import annotations

import json
import re
import shutil
import threading
import time
import unicodedata
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import soundfile as sf

from . import aio, config, licence, media, pathcheck, paths, results, rvcfile
from . import audio_util as au
from .i18n import t
from .registry import Context, EngineError, method

_LOCK = threading.RLock()
_DURATIONS: dict[tuple[Path, int, int], float] = {}


# The Ukrainian national transliteration (KMU 2010), plus the letters of the other Cyrillic alphabets.
_CYR = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "h",
    "ґ": "g",
    "д": "d",
    "е": "e",
    "є": "ie",
    "ж": "zh",
    "з": "z",
    "и": "y",
    "і": "i",
    "ї": "i",
    "й": "i",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "kh",
    "ц": "ts",
    "ч": "ch",
    "ш": "sh",
    "щ": "shch",
    "ь": "",
    "ю": "iu",
    "я": "ia",
    "'": "",
    "ʼ": "",
    "’": "",
    "ё": "io",
    "ъ": "",
    "ы": "y",
    "э": "e",
    "ў": "u",
    "ђ": "dj",
    "ј": "j",
    "љ": "lj",
    "њ": "nj",
    "ћ": "c",
    "џ": "dz",
    "ѓ": "gj",
    "ќ": "kj",
    "ѕ": "dz",
    "қ": "q",
    "ғ": "gh",
    "ң": "ng",
    "ү": "u",
    "ұ": "u",
    "һ": "h",
    "ә": "a",
    "ө": "o",
    "ҙ": "z",
    "ҡ": "q",
    "ҫ": "s",
}
_CYR_FIRST = {"є": "ye", "ї": "yi", "й": "y", "ю": "yu", "я": "ya", "ё": "yo"}
_GREEK = {
    "α": "a",
    "β": "v",
    "γ": "g",
    "δ": "d",
    "ε": "e",
    "ζ": "z",
    "η": "i",
    "θ": "th",
    "ι": "i",
    "κ": "k",
    "λ": "l",
    "μ": "m",
    "ν": "n",
    "ξ": "x",
    "ο": "o",
    "π": "p",
    "ρ": "r",
    "σ": "s",
    "ς": "s",
    "τ": "t",
    "υ": "y",
    "φ": "f",
    "χ": "ch",
    "ψ": "ps",
    "ω": "o",
}
_LATIN = {"ß": "ss", "æ": "ae", "œ": "oe", "ø": "o", "ł": "l", "đ": "d", "ð": "d", "þ": "th", "ı": "i"}


def transliterate(text: str) -> str:
    low = text.lower()
    out: list[str] = []
    prev_letter = False
    for i, ch in enumerate(low):
        if ch == "г" and i > 0 and low[i - 1] == "з":
            out.append("gh")  # KMU 2010: "зг" is "zgh", so it is not read as "zh"
        elif ch in _CYR or ch in _GREEK or ch in _LATIN:
            if not prev_letter and ch in _CYR_FIRST:
                out.append(_CYR_FIRST[ch])
            else:
                out.append(_CYR.get(ch) or _GREEK.get(ch) or _LATIN.get(ch, ""))
        else:
            base = "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
            out.append(_GREEK.get(base) or "".join(c for c in base if c.isascii()))
        prev_letter = ch.isalpha() or ch in "'ʼ’"
    return "".join(out)


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", transliterate(name)).strip("-")
    return slug[:48].strip("-") or "voice"


def _write_json(path: str | Path, obj: dict[str, Any]) -> None:
    path = Path(path)
    tmp = path.with_name(f"{path.name}.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, default=paths.json_default)
    tmp.replace(path)


def read_meta(data: config.DataDir, voice_id: str) -> dict[str, Any]:
    path = data.voice(voice_id) / "voice.json"
    try:
        with path.open(encoding="utf-8") as fh:
            meta = json.load(fh)
    except FileNotFoundError:
        raise EngineError("not_found", t("voices.gone"), f"voice {voice_id!r} does not exist") from None
    except (OSError, ValueError) as exc:
        raise EngineError("internal", t("voices.unreadable"), f"cannot read {path}: {exc}") from exc
    meta.setdefault("id", voice_id)
    return meta


def update_meta(data: config.DataDir, voice_id: str, mutate: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
    """``mutate`` changes the dict in place; written back atomically under the module lock."""
    with _LOCK:
        meta = read_meta(data, voice_id)
        mutate(meta)
        _write_json(data.voice(voice_id) / "voice.json", meta)
        return meta


def has_recordings(data: config.DataDir, voice_id: str) -> bool:
    return any((data.voice(voice_id) / "dataset").glob("part*.wav")) or data.rvc_model(voice_id)[0].is_file()


def adopt_language(data: config.DataDir, voice_id: str, code: str) -> bool:
    """A voice without recordings takes ``code``, the language heard in its media; True when it did."""
    with _LOCK:
        read_meta(data, voice_id)
        if has_recordings(data, voice_id):
            return False
        update_meta(data, voice_id, lambda meta: meta.update(language=code))
        return True


# What ``voice.json`` says about: the sample, the recordings of an imported voice, and what the model learned from.
SAMPLE, RECORDINGS, MODEL = "reference.wav", "dataset", "rvc/model.pth"
_ORIGIN_KEYS = {SAMPLE: "designed_by", RECORDINGS: "recordings_designed_by", MODEL: "trained_on"}
_LANGUAGE_CLIP = re.compile(r"reference_([a-z]{2,3})\.wav")
_PART_COPY = re.compile(r"(?:dataset|original|clean)/part(\d+)\.wav")


def origin(data: config.DataDir, path: str | Path) -> str | None:
    """Blocking. The ``designed_by`` of a voice made from the file ``path``; None when nothing readable tells it."""
    from . import design

    path = Path(path).resolve()
    if (model := design.designer(data, path)) is not None:
        return model
    kept, known = _kept_origin(data, path)
    if licence.not_commercial(known):
        return known
    comments = media._comments(path)
    tag = next((c for c in comments or [] if au.is_ai_tag(c)), None)
    personal = not au.tag_licences(tag) if tag else results.made_personal(path)
    if personal:
        return licence.UNKNOWN
    if kept and not (known is None and tag):
        return known
    unread = not tag and (comments is None or personal is None or au.UNREAD_TAG in comments)
    return None if unread else licence.RECORDED


def _kept_origin(data: config.DataDir, path: Path) -> tuple[bool, str | None]:
    """Whether ``path`` is a voice's own file, and what the voice knows of it."""
    from .dataset import store

    root = data.voices
    vdir = next((p for p in path.parents if pathcheck.same(p.parent, root)), None) if root.is_dir() else None
    if vdir is None:
        return False, None
    name = path.relative_to(vdir).as_posix().lower()
    vid = next((p.name for p in root.iterdir() if pathcheck.same(p, vdir)), vdir.name)  # as the disk spells it
    try:
        meta = read_meta(data, vid)
    except EngineError:
        return True, None
    recordings = store._load_meta(vdir)
    if part := _PART_COPY.fullmatch(name):
        return True, part_origin(recordings["parts"].get(part[1], {}))
    if name == store.MEDIA_POOL:
        pool = recordings.get("media")
        return True, _text(pool.get("designed_by")) if isinstance(pool, dict) else None
    if name not in (SAMPLE, MODEL) and not _LANGUAGE_CLIP.fullmatch(name):
        return False, None
    if name in _names(meta, "origin_unread"):
        return True, None
    if clip := _LANGUAGE_CLIP.fullmatch(name):
        return True, _text(_clip_origins(meta).get(clip[1]))
    known = _text(meta.get(_ORIGIN_KEYS[name]))
    if known is None and name == SAMPLE:
        reference = recordings.get("reference")
        from_media = isinstance(reference, dict) and reference.get("source") == "media"
        if from_media or origin_unknown(data, vid, meta):
            return True, None
    return True, known or licence.RECORDED


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _names(meta: dict[str, Any], key: str) -> list[str]:
    names = meta.get(key)
    return [n for n in names if isinstance(n, str)] if isinstance(names, list) else []


def copy_tag(designed_by: str | None) -> str | None:
    """The comment of a file cut or copied from speech of this origin, so that it is still known after an upload."""
    if designed_by is None:
        return au.UNREAD_TAG
    return au.AI_TAG if licence.not_commercial(designed_by) else None


def shared_origin(origins: Iterable[str | None]) -> str | None:
    """The one that matters most: not commercial, not known, then any model."""

    def weight(o: str | None) -> int:
        return 3 if licence.not_commercial(o) else 2 if o is None else int(o != licence.RECORDED)

    return max(origins, key=weight, default=licence.RECORDED)


def _put_origin(meta: dict[str, Any], name: str, designed_by: str | None) -> None:
    clip = _LANGUAGE_CLIP.fullmatch(name)
    where = _clip_origins(meta) if clip else meta
    key = clip[1] if clip else _ORIGIN_KEYS[name]
    where.pop(key, None)
    if designed_by is not None and (clip or name == SAMPLE or designed_by != licence.RECORDED):
        where[key] = designed_by
    if clip:
        meta.pop("clips_designed_by", None)
        if where:
            meta["clips_designed_by"] = where


def _list_name(meta: dict[str, Any], key: str, name: str, listed: bool) -> None:
    names = {*_names(meta, key)} - {name} | ({name} if listed else set())
    meta.pop(key, None)
    if names:
        meta[key] = sorted(names)


def set_origin(vdir: Path, name: str, designed_by: str | None, unread: bool = True) -> None:
    """Where ``name`` in the voice's folder, or its :data:`MODEL`, comes from. None: its source could not be read, or
    without ``unread`` there is nothing to say (the file is gone, or from before this was kept)."""
    with _LOCK:
        try:
            meta = json.loads((vdir / "voice.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        before = json.dumps(meta)
        # A new sample leaves nothing of the recordings an imported voice was made from.
        for gone in (name, RECORDINGS) if name == SAMPLE else (name,):
            _put_origin(meta, gone, None)
            _list_name(meta, "origin_unread", gone, False)
            _list_name(meta, "designed_by_user", gone, False)
        _put_origin(meta, name, designed_by)
        _list_name(meta, "origin_unread", name, designed_by is None and unread)
        if json.dumps(meta) != before:
            _write_json(vdir / "voice.json", meta)


def _clip_origins(meta: dict[str, Any]) -> dict[str, Any]:
    clips = meta.get("clips_designed_by")
    return dict(clips) if isinstance(clips, dict) else {}


def part_origin(info: dict[str, Any]) -> str | None:
    return None if info.get("origin_unread") else _text(info.get("designed_by")) or licence.RECORDED


def part_fields(designed_by: str | None) -> dict[str, Any]:
    """:func:`part_origin` as a recording keeps it."""
    if designed_by is None:
        return {"origin_unread": True}
    return {"designed_by": designed_by} if designed_by != licence.RECORDED else {}


def part_origins(vdir: Path) -> list[str | None]:
    """Blocking."""
    from .dataset import store

    parts = store._load_meta(vdir)["parts"]
    return [part_origin(parts.get(str(n), {})) for n in store._existing_parts(vdir)]


def not_commercial(data: config.DataDir, voice_id: str, meta: dict[str, Any]) -> bool:
    """Blocking. Its sample, a language clip, a recording or what its model learned from is known not to be."""
    made_by = [
        *(meta.get(key) for key in _ORIGIN_KEYS.values()),
        *_clip_origins(meta).values(),
        *part_origins(data.voice(voice_id)),
    ]
    return any(licence.not_commercial(o) for o in made_by)


def origin_unknown(data: config.DataDir, voice_id: str, meta: dict[str, Any]) -> bool:
    """Blocking. The tags of something it is made from could not be read, or it is from before ``designed_by`` and
    nothing shows that the user recorded it."""
    from .dataset import store

    vdir = data.voice(voice_id)
    if _names(meta, "origin_unread") or None in part_origins(vdir):
        return True
    return (
        _text(meta.get("designed_by")) is None
        and not _recorded(meta)
        and data.reference(voice_id).is_file()
        and not store._existing_parts(vdir)
        and not isinstance(store._load_meta(vdir).get("reference"), dict)
    )


def _recorded(meta: dict[str, Any]) -> bool:
    """Its own ``voice.json`` shows that the user recorded it."""
    return bool(meta.get("preset") or (meta.get("trained") and not meta.get("imported")))


def exported_origin(data: config.DataDir, voice_id: str, meta: dict[str, Any]) -> None:
    """Blocking. Adds to the ``voice.json`` of a bundle what only the recordings tell, which stay here."""
    origins = part_origins(data.voice(voice_id))
    found = shared_origin(origins)
    if found is None:
        _list_name(meta, "origin_unread", RECORDINGS, True)
    elif licence.not_commercial(found):
        meta[_ORIGIN_KEYS[RECORDINGS]] = found
    if origins and "designed_by" not in meta and not _recorded(meta):
        kept = _kept_origin(data, data.reference(voice_id))[1]
        if kept == licence.RECORDED:
            meta["designed_by"] = kept


def _answer_origin(data: config.DataDir, meta: dict[str, Any], designed_by: str) -> None:
    """The user's answer for all that is not known about the voice, and all that an earlier answer told."""
    from .dataset import store

    vdir = data.voice(meta["id"])
    recordings = store._load_meta(vdir)
    media_pool = recordings.get("media")
    sources = [*recordings["parts"].values(), *([media_pool] if isinstance(media_pool, dict) else [])]
    told = _names(meta, "designed_by_user")
    if not told and not any(x.get("designed_by_user") for x in sources) and not origin_unknown(data, meta["id"], meta):
        raise EngineError("bad_request", "'designed_by' is only for a voice with origin_unknown")
    clips = [p for p in vdir.glob("reference*.wav") if p.name == SAMPLE or _LANGUAGE_CLIP.fullmatch(p.name)]
    unknown = [p.name for p in clips if _kept_origin(data, p)[1] is None]
    names = {*told, *_names(meta, "origin_unread"), *unknown}
    for name in names:
        if name in _ORIGIN_KEYS or _LANGUAGE_CLIP.fullmatch(name):
            _put_origin(meta, name, designed_by)
            _list_name(meta, "designed_by_user", name, True)
    meta.pop("origin_unread", None)
    for x in sources:
        if x.get("designed_by_user") or x.get("origin_unread") or (x is media_pool and not x.get("designed_by")):
            x.pop("origin_unread", None)
            x.update(designed_by=designed_by, designed_by_user=True)
    if sources:
        store._save_meta(vdir, recordings)


async def check_commercial(data: config.DataDir, voice_id: str) -> None:
    """Refuses, in Commercial mode, a voice known not to be commercial, and one whose origin nobody has told."""

    def check() -> None:
        meta = read_meta(data, voice_id)
        if not_commercial(data, voice_id, meta):
            raise EngineError("bad_request", t("licence.voice"), reason="personal_voice")
        if origin_unknown(data, voice_id, meta):
            said = t("voices.origin_unknown", voice=meta.get("name") or voice_id)
            raise EngineError("bad_request", said, voice_id, reason="voice_origin_unknown")

    if licence.commercial():
        await aio.run_io(check)


def paused_training(meta: dict[str, Any]) -> dict[str, Any] | None:
    p = meta.get("training_paused")
    if not isinstance(p, dict) or not isinstance(p.get("epoch"), int) or not isinstance(p.get("total_epochs"), int):
        return None
    return {
        "epoch": p["epoch"],
        "total_epochs": p["total_epochs"],
        "paused_at": p.get("paused_at"),
        "interrupted": bool(p.get("interrupted", False)),
    }


def _wav_seconds(path: Path) -> float:
    try:
        st = path.stat()
    except OSError:
        return 0.0
    key = (path, st.st_mtime_ns, st.st_size)
    if key not in _DURATIONS:
        try:
            _DURATIONS[key] = float(sf.info(path).duration)
        except Exception:
            _DURATIONS[key] = 0.0
    return _DURATIONS[key]


def _trained_epochs(vdir: Path, meta: dict[str, Any]) -> int | None:
    if isinstance(meta.get("trained_epochs"), int):
        return meta["trained_epochs"]
    for name in ("meta.json", "train.json"):
        try:
            with (vdir / "rvc" / name).open(encoding="utf-8") as fh:
                value = json.load(fh).get("epochs")
            if isinstance(value, int):
                return value
        except (OSError, ValueError, AttributeError):
            continue
    return None


def describe(data: config.DataDir, voice_id: str) -> dict[str, Any]:
    meta = read_meta(data, voice_id)
    vdir = data.voice(voice_id)
    parts = sorted((vdir / "dataset").glob("part*.wav"))
    pth, _ = data.rvc_model(voice_id)
    trained = pth.is_file()
    return {
        "id": meta["id"],
        "name": meta.get("name", voice_id),
        "created": meta.get("created"),
        "preset": meta.get("preset"),
        "language": meta.get("language") or "en",
        "dataset_minutes": round(sum(_wav_seconds(p) for p in parts) / 60.0, 2),
        "parts": len(parts),
        "trained": trained,
        "trained_epochs": _trained_epochs(vdir, meta) if trained else None,
        "trained_at": meta.get("trained_at") if trained else None,
        "training_paused": paused_training(meta),
        "references": _language_references(vdir),
        "book": meta.get("book"),
        "book_role": meta.get("book_role"),
        "not_commercial": not_commercial(data, voice_id, meta),
        "origin_unknown": origin_unknown(data, voice_id, meta),
        **_reference_languages(vdir),
    }


def _language_references(vdir: str | Path) -> list[str]:
    from .dataset.reference import language_references

    return language_references(vdir)


def _reference_languages(vdir: str | Path) -> dict[str, Any]:
    from . import reflang

    try:
        return reflang.describe(vdir)
    except Exception:
        return {"reference_language": None, "reference_languages": {}}


def list_voice_ids(data: config.DataDir) -> list[str]:
    try:
        dirs = list(data.voices.iterdir())
    except FileNotFoundError:
        return []
    return sorted(d.name for d in dirs if (d / "voice.json").is_file())


def _clean_name(params: dict[str, Any]) -> str:
    name = params.get("name")
    if not isinstance(name, str) or not name.strip():
        raise EngineError("bad_request", "'name' must be a non-empty string")
    return name.strip()[:80]


def _clean_language(params: dict[str, Any]) -> str:
    """A reading preset's language, or any other a speech model speaks (a voice made in Design)."""
    from . import backends
    from .dataset import lang

    try:
        return lang.normalize_code(params.get("language")) or lang.DEFAULT
    except ValueError as exc:
        code = str(params.get("language")).strip().lower().replace("_", "-").split("-", 1)[0]
        if code in backends.languages():
            return code
        raise EngineError("bad_request", str(exc)) from None


@method("voices.list")
def voices_list(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)
    out = []
    for vid in list_voice_ids(data):
        try:
            out.append(describe(data, vid))
        except EngineError:
            continue
    out.sort(key=lambda v: v.get("created") or "")
    return {"voices": out}


@method("voices.create")
def voices_create(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)
    name = _clean_name(params)
    preset = params.get("preset")
    language = _clean_language(params)
    with _LOCK:
        base = slugify(name)
        vid, n = base, 2
        while data.voice(vid).exists():
            vid, n = f"{base}-{n}", n + 1
        vdir = data.voice(vid)
        (vdir / "dataset").mkdir(parents=True)
        _write_json(
            vdir / "voice.json",
            {
                "id": vid,
                "name": name,
                "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "preset": preset if isinstance(preset, str) else None,
                "language": language,
                "reference": "reference.wav",
            },
        )
    return {"voice": describe(data, vid)}


@method("voices.rename")
def voices_rename(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    """``{"id", "name"}`` renames; ``{"id", "language"}`` (name optional) changes the recording language;
    ``{"id", "book_role"}`` changes the role a book voice reads (``narrator``, ``men``, ``women``);
    ``{"id", "designed_by"}`` answers for a voice with ``origin_unknown``: ``unknown`` (a model made it) or ``none``."""
    from .dataset import store

    data = config.data_dir(ctx)
    vid = params.get("id")
    role = params.get("book_role")
    if role is not None and role not in ("narrator", "men", "women"):
        raise EngineError("bad_request", "'book_role' must be narrator, men or women")
    designed_by = params.get("designed_by")
    if designed_by not in (None, licence.UNKNOWN, licence.RECORDED):
        raise EngineError("bad_request", "'designed_by' must be unknown or none")
    other = "language" in params or role is not None or designed_by is not None
    name = _clean_name(params) if "name" in params or not other else None
    language = _clean_language(params) if params.get("language") not in (None, "") else None
    with store._LOCK, _LOCK:  # in the order of the dataset's methods
        meta = read_meta(data, str(vid))
        if name is not None:
            meta["name"] = name
        if language is not None:
            meta["language"] = language
        if role is not None:
            meta["book_role"] = role
        if designed_by is not None:
            _answer_origin(data, meta, designed_by)
        _write_json(data.voice(meta["id"]) / "voice.json", meta)
    return {"voice": describe(data, meta["id"])}


@method("voices.delete")
def voices_delete(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    data = config.data_dir(ctx)
    vid = str(params.get("id"))
    with _LOCK:
        read_meta(data, vid)  # not_found if missing
        folder = data.voice(vid)
        # A file the system holds stops the delete: the voice stays listed, to be deleted again, until the rest is gone.
        for entry in folder.iterdir():
            if entry.name == "voice.json":
                continue
            if entry.is_dir(follow_symlinks=False):
                pathcheck.remove_tree(entry)
            else:
                entry.unlink()
        pathcheck.remove_tree(folder)
    try:  # a paused training keeps GBs of features and checkpoints in Applio's log folder
        from .training.resume import discard_logdir

        discard_logdir(ctx.runtime, vid)
    except Exception:
        pass
    return {}


_PART_FILE = re.compile(
    r"^part(\d+)\.(?:wav|mp3|m4a|aac|flac|ogg|oga|opus|wma|aif|aiff|mp4|mkv|mov|webm|avi)$", re.IGNORECASE
)
_EPOCHS_IN_NAME = re.compile(r"_(\d+)e(?:_|\.)")


def _existing_file(params: dict[str, Any], key: str, required: bool = False) -> Path | None:
    value = params.get(key)
    if value is None or value == "":
        if required:
            raise EngineError("bad_request", f"'{key}' is required")
        return None
    if not isinstance(value, str):
        raise EngineError("bad_request", f"'{key}' must be a path string")
    return config.input_file(value, key, t("voices.file_gone"))


def _atomic_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f"{dst.name}.tmp")
    shutil.copyfile(src, tmp)
    tmp.replace(dst)


def _write_sample(data: config.DataDir, vid: str, y: Any, sr: int, designed_by: str | None) -> None:
    au.write_wav(data.reference(vid), y, sr, copy_tag(designed_by) or False)
    set_origin(data.voice(vid), SAMPLE, designed_by)


def _replace_reference(data: config.DataDir, vid: str, ref_src: Path | None) -> dict[str, Any]:
    """A voice made anew from another clip keeps its id, so the books that read with it keep it too."""
    if ref_src is None:
        raise EngineError("bad_request", "'into' needs a 'reference_path'")
    made_by = origin(data, ref_src)
    with _LOCK:
        read_meta(data, vid)
        y, sr = media.read_audio(ref_src)
        _write_sample(data, vid, y, sr, made_by)
        for cached in data.voice(vid).glob("reference.*.json"):
            cached.unlink(missing_ok=True)
    return {"voice": describe(data, vid)}


def import_voice(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    """A failure removes the half-made voice again."""
    data = config.data_dir(ctx)
    ref_src = _existing_file(params, "reference_path")
    pth_src = _existing_file(params, "rvc_model")
    idx_src = _existing_file(params, "rvc_index")
    if idx_src and not pth_src:
        raise EngineError("bad_request", "'rvc_index' needs 'rvc_model'")
    if pth_src and (problem := rvcfile.model_problem(pth_src)):
        raise EngineError("bad_request", problem)
    ds_dir = params.get("dataset_dir")
    parts: list[tuple[int, Path]] = []
    if ds_dir not in (None, ""):
        if not isinstance(ds_dir, str):
            raise EngineError("not_found", t("voices.folder_gone"), f"dataset_dir: not a folder: {ds_dir!r}")
        for entry in config.input_folder(ds_dir, "dataset_dir", t("voices.folder_gone")).iterdir():
            m = _PART_FILE.match(entry.name)
            if m:
                parts.append((int(m.group(1)), entry))
        parts.sort()
        if not parts:
            raise EngineError("bad_request", t("voices.folder_no_recordings"), "dataset_dir has no part<N> audio files")
    if not (ref_src or parts):
        raise EngineError("bad_request", "give a 'reference_path' and/or a 'dataset_dir' with part<N>.wav files")
    if params.get("into") not in (None, ""):
        return _replace_reference(data, str(params["into"]), ref_src)

    created = voices_create(
        ctx, {"name": params.get("name"), "preset": params.get("preset"), "language": params.get("language")}
    )["voice"]
    vid = created["id"]
    vdir = data.voice(vid)
    try:
        if parts:
            from .registry import methods

            add = methods().get("dataset.add")
            if add is None:
                raise EngineError(
                    "not_ready",
                    t("voices.dataset_missing"),
                    "the dataset module is not available",
                )
            for n, path in parts:
                add(ctx, {"voice_id": vid, "part_index": n, "path": str(path)})
        if ref_src:
            y, sr = media.read_audio(ref_src)
            _write_sample(data, vid, y, sr, origin(data, ref_src))
        if not data.reference(vid).is_file():
            raise EngineError("bad_request", t("voices.no_usable_voice"))
        if pth_src:
            pth, idx = data.rvc_model(vid)
            _atomic_copy(pth_src, pth)
            if idx_src:
                _atomic_copy(idx_src, idx)
            with _LOCK:
                meta = read_meta(data, vid)
                m = _EPOCHS_IN_NAME.search(pth_src.name)
                meta.update(trained=True, trained_at=time.strftime("%Y-%m-%dT%H:%M:%S"), imported=True)
                if m:
                    meta["trained_epochs"] = int(m.group(1))
                _write_json(vdir / "voice.json", meta)
                kept = _kept_origin(data, pth_src.resolve())
                set_origin(vdir, MODEL, shared_origin([*part_origins(vdir), *([kept[1]] if kept[0] else [])]))
        book = {
            k: params[k].strip() for k in ("book", "book_role") if isinstance(params.get(k), str) and params[k].strip()
        }
        if book:
            with _LOCK:
                meta = read_meta(data, vid)
                meta.update(book)
                _write_json(vdir / "voice.json", meta)
    except BaseException:
        pathcheck.remove_tree(vdir, ignore_errors=True)
        raise
    return {"voice": describe(data, vid)}


@method("voices.import")
def voices_import(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    if params.get("bundle") not in (None, ""):
        from . import voicebundle

        return voicebundle.import_bundle(ctx, params)
    return import_voice(ctx, params)


@method("voices.export")
def voices_export(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    from . import voicebundle

    vid = params.get("id")
    if not isinstance(vid, str) or not vid:
        raise EngineError("bad_request", "'id' is required")
    return voicebundle.export_voice(config.data_dir(ctx), vid, params.get("dest"))
