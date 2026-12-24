from __future__ import annotations

import re
import sys
import unicodedata
from typing import Any

from ..i18n import t, tn
from ..registry import EngineError, method
from ..textlang import ORDINAL
from . import lang
from .levels import level_for, message_for

WPM = 145.0  # English; other languages: ``lang.LANGUAGES[code].wpm``
PART_MIN_S = 60.0
PART_TARGET_S = 75.0
PART_MAX_S = 90.0
MERGE_TAIL_S = 35.0


def _mark_class() -> str:
    """Combining marks, which a word character class leaves out: Indic vowel signs, Hebrew and Arabic vowel points."""
    out, start = [], None
    for cp in range(0x300, sys.maxunicode + 2):
        mark = cp <= sys.maxunicode and unicodedata.category(chr(cp)).startswith("M")
        if mark and start is None:
            start = cp
        elif not mark and start is not None:
            out.append(re.escape(chr(start)) + "-" + re.escape(chr(cp - 1)))
            start = None
    return "".join(out)


_LETTERS = rf"[^\W_](?:[^\W_]|[{_mark_class()}])*"
# Letters of any script with their marks, and digits, joined by apostrophes or hyphens (don't, п'ять, well-known).
_WORD_RE = re.compile(rf"{_LETTERS}(?:['’ʼ\-]{_LETTERS})*")
_LETTER_RE = re.compile(r"[^\W\d_]")
# Sentence end; the next sentence must start with an opening quote, bracket, ¿, ¡, dash, capital or digit
# (checked in ``_split_sentences``).
_SENT_END = re.compile(rf"(?<=[.!?…]){ORDINAL}[\"'”’»)\]]*\s+|(?<=[。！？])[」』”）]*\s*")
_SENT_OPENERS = "\"'“„«([¿¡—–-"


def count_words(text: str) -> int:
    return len(_WORD_RE.findall(text))


def count_units(text: str, code: str | None) -> int:
    """Words, or letters in a language written without spaces: what ``lang.get(code).wpm`` counts per minute."""
    return len(_LETTER_RE.findall(text)) if lang.get(code).chars else count_words(text)


def est_seconds(words: int, wpm: float = WPM) -> int:
    return round(words / wpm * 60.0)


def _split_sentences(text: str) -> list[str]:
    out: list[str] = []
    pos = 0
    for m in _SENT_END.finditer(text):
        nxt = text[m.end() : m.end() + 1]
        if nxt and (nxt in _SENT_OPENERS or nxt.isupper() or nxt.isdigit() or text[m.start() - 1] in "。！？"):
            out.append(text[pos : m.end()].strip())
            pos = m.end()
    out.append(text[pos:].strip())
    return [s for s in out if s]


def _units(text: str, code: str | None) -> list[tuple[str, int, bool]]:
    out = []
    for raw in re.split(r"\n+", text.replace("\r\n", "\n").replace("\r", "\n")):
        para = raw.strip()
        if para:
            out.append((para, count_units(para, code), True))
    return out


def _sentences(unit: tuple[str, int, bool], code: str | None) -> list[tuple[str, int, bool]]:
    text, _, _ = unit
    sents = _split_sentences(text)
    res = [(s, count_units(s, code), False) for s in sents]
    if res:
        res[-1] = (res[-1][0], res[-1][1], True)
    return res


def split_parts(
    text: str,
    target_s: float = PART_TARGET_S,
    min_s: float = PART_MIN_S,
    max_s: float = PART_MAX_S,
    code: str | None = None,
) -> list[dict[str, Any]]:
    wpm = lang.get(code).wpm
    per_s = wpm / 60.0
    target_w, min_w, max_w = target_s * per_s, min_s * per_s, max_s * per_s
    queue = _units(text, code)
    groups: list[list[tuple[str, int, bool]]] = []
    cur: list[tuple[str, int, bool]] = []
    curw = 0
    while queue:
        u = queue.pop(0)
        if cur and curw + u[1] > max_w:
            if curw < min_w and u[2] and u[1] > per_s * 15:
                sents = _sentences(u, code)
                if len(sents) > 1:
                    queue = sents + queue
                    continue
            groups.append(cur)
            cur, curw = [], 0
        if not cur and u[1] > max_w and u[2]:
            sents = _sentences(u, code)
            if len(sents) > 1:
                queue = sents + queue
                continue
        cur.append(u)
        curw += u[1]
        if curw >= target_w or (curw >= min_w and u[2]):
            groups.append(cur)
            cur, curw = [], 0
    if cur:
        tail_w = curw
        if groups and tail_w < MERGE_TAIL_S * per_s and sum(x[1] for x in groups[-1]) + tail_w <= max_w * 1.25:
            groups[-1].extend(cur)
        else:
            groups.append(cur)
    parts = []
    for i, g in enumerate(groups, 1):
        text_out = ""
        for j, (piece, _, para_end) in enumerate(g):
            text_out += piece
            if j < len(g) - 1:
                text_out += "\n\n" if para_end else " "
        words = sum(x[1] for x in g)
        parts.append(
            {
                "index": i,
                "title": t("dataset.part_title", n=i),
                "text": text_out,
                "words": words,
                "est_seconds": est_seconds(words, wpm),
            }
        )
    return parts


def _coverage_note(missing: list[str], code: str) -> str:
    if not missing:
        return ""
    shown = ", ".join(t("dataset.sound_example", sound=p, example=lang.example(code, p)) for p in missing[:4])
    if len(missing) > 4:
        return tn("dataset.missing_sounds_more", len(missing) - 4, sounds=shown)
    return t("dataset.missing_sounds", sounds=shown)


def analyze(text: str, language: str | None = None) -> dict[str, Any]:
    detected = language is None
    code = lang.detect(text) if detected else language
    info = lang.get(code)
    inv = lang.inventory(code) if code in lang.PHONEMIZED else []
    base = {
        "language": code,
        "language_detected": detected,
        "phonemes_total": len(inv),
        "unit": "characters" if info.chars else "words",
    }
    words = count_units(text, code)
    if not words:
        return {
            **base,
            "words": 0,
            "est_minutes": 0.0,
            "phoneme_coverage": 0.0 if inv else None,
            "missing_phonemes": inv,
            "level": "too_short",
            "message": t("dataset.empty_text"),
            "parts": [],
        }
    minutes = words / info.wpm
    cov, missing = lang.coverage(text, code)[:2] if inv else (None, [])
    level = level_for(minutes, cov, info.low_coverage)
    note = _coverage_note(missing, code) if cov is not None and cov < info.hint_coverage else ""
    if note and cov is not None and cov < info.low_coverage:
        note = t("dataset.low_variety", note=note)
    parts = [{k: v for k, v in p.items() if k != "words"} for p in split_parts(text, code=code)]
    return {
        **base,
        "words": words,
        "est_minutes": round(minutes, 2),
        "phoneme_coverage": None if cov is None else round(cov, 3),
        "missing_phonemes": missing,
        "level": level,
        "message": message_for(minutes, level, note, info.wpm, base["unit"]),
        "parts": parts,
    }


@method("text.analyze")
def text_analyze(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    text = params.get("text")
    if not isinstance(text, str):
        raise EngineError("bad_request", "text.analyze needs a string 'text'.")
    try:
        code = lang.normalize_code(params.get("language"))
    except ValueError as exc:
        raise EngineError("bad_request", str(exc)) from None
    return analyze(text, code)
