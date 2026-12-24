from __future__ import annotations

import errno
import math
import os
import re
import shutil
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from . import licence

OUT_SR = 44100
AI_TAG = "AI-generated with Mimvox"  # the start of every tag: a licence follows after a comma
UNREAD_TAG = "Mimvox: the origin of this sound is not known"  # of a copy made from a file whose tags were not read
# Several have a word of their own: 0.12 and older read such a tag as Personal, never as one licence's.
_LICENCE = re.compile(r", (?:licence (MVX-\d{7})|licences (MVX-\d{7}(?:, MVX-\d{7})++))(?!\d)")


def ai_tag(made_under: int | Iterable[int] | None = None) -> str:
    """The tag for the licence or licences ``made_under`` (0 or none: Personal), None for the one in use now."""
    found = licence.numbers(licence.number() if made_under is None else made_under)
    return f"{AI_TAG}, licence{'s' * (len(found) > 1)} {licence.label(*found)}" if found else AI_TAG


def is_ai_tag(comment: str | None) -> bool:
    return comment == AI_TAG or str(comment).startswith(AI_TAG + ",")


def tag_licences(comment: str | None) -> tuple[int, ...]:
    """Empty: Personal, or not a tag."""
    found = _LICENCE.search(comment or "") if is_ai_tag(comment) else None
    return licence.numbers(found[1] or found[2]) if found else ()


def tag_text(ai_generated: bool | str) -> str | None:
    """True: the tag of the licence in use. A string: that tag, kept from a file."""
    return ai_generated if isinstance(ai_generated, str) else ai_tag() if ai_generated else None


def resample(x: np.ndarray, sr_from: int, sr_to: int = OUT_SR) -> np.ndarray:
    if sr_from == sr_to:
        return x
    g = math.gcd(int(sr_from), int(sr_to))
    return resample_poly(x, sr_to // g, sr_from // g).astype(np.float32, copy=False)


def int16_to_float(x: np.ndarray) -> np.ndarray:
    return (np.asarray(x, dtype=np.float32).reshape(-1)) / 32768.0


def read_mono(path: str | Path) -> tuple[np.ndarray, int]:
    data, sr = sf.read(path, dtype="float32", always_2d=True)
    return data.mean(axis=1) if data.shape[1] > 1 else data[:, 0], sr


def silence(ms: float, sr: int = OUT_SR) -> np.ndarray:
    return np.zeros(int(sr * ms / 1000.0), dtype=np.float32)


def concat(parts: list[np.ndarray], gap_ms: float = 0.0, sr: int = OUT_SR) -> np.ndarray:
    if not parts:
        return np.zeros(0, dtype=np.float32)
    if gap_ms <= 0:
        return np.concatenate(parts)
    gap = silence(gap_ms, sr)
    out: list[np.ndarray] = []
    for i, p in enumerate(parts):
        if i:
            out.append(gap)
        out.append(p)
    return np.concatenate(out)


def write_wav(
    path: str | Path, data: np.ndarray, sr: int = OUT_SR, ai_generated: bool | str = False, subtype: str = "PCM_16"
) -> None:
    """``ai_generated``: the file carries a tag as its comment (:func:`tag_text`). A write that fails leaves no file at
    ``path``."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = data.T if data.ndim == 2 else data
    channels = 1 if frames.ndim == 1 else frames.shape[1]
    part = path.with_name(f"{path.name}.part-{os.getpid()}")
    # libsndfile names no cause: Python's own open tells a refused folder, the free space a full disk.
    part.open("wb").close()
    try:
        with sf.SoundFile(part, "w", sr, channels, subtype, format="WAV") as out:
            if tag := tag_text(ai_generated):
                out.comment = tag
            out.write(np.clip(frames, -1.0, 1.0))
        part.replace(path)
    except sf.LibsndfileError as exc:
        no_room(path, frames.size * 2, exc)
        raise
    finally:
        part.unlink(missing_ok=True)


def no_room(path: Path, size: int, exc: BaseException) -> None:
    """Libsndfile names no cause: a write that failed where the disk has less room than its ``size`` bytes ran out of
    space."""
    if shutil.disk_usage(path.parent).free < size:
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC), str(path)) from exc


def duration_s(data: np.ndarray, sr: int = OUT_SR) -> float:
    return round(data.shape[-1] / float(sr), 3)
