"""Speech marks: ``[laugh]`` is a sound at its place, ``[whisper]`` or ``[slow]`` acts to the end of its sentence."""

from __future__ import annotations

import re
from dataclasses import dataclass

SOUNDS = ("laugh", "sigh", "oh", "ah", "hmm")
STYLES = ("whisper", "shout", "sad", "happy", "angry")
SPEEDS = ("slow", "fast")
ALL = SOUNDS + STYLES + SPEEDS

SPEED = {"slow": 0.75, "fast": 1.3}

_MARK = re.compile(r"\[(" + "|".join(ALL) + r")\]", re.IGNORECASE)
_WORD = re.compile(r"\w")


def found(text: str) -> list[str]:
    """The marks in ``text``, each once, in the order of the list."""
    seen = {m.group(1).lower() for m in _MARK.finditer(text)}
    return [m for m in ALL if m in seen]


def dropped(text: str, supported: frozenset[str]) -> list[str]:
    return [m for m in found(text) if m not in supported]


def _tidy(text: str) -> str:
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"[ \t]+([,.;:!?…])", r"\1", text)
    return re.sub(r"^[ \t]+|[ \t]+$", "", text, flags=re.MULTILINE)


def keep(text: str, supported: frozenset[str]) -> str:
    """``text`` without the marks a model does not use; the others written in lower case."""

    def one(m: re.Match[str]) -> str:
        name = m.group(1).lower()
        return f"[{name}]" if name in supported else " "

    return _tidy(_MARK.sub(one, text)) if _MARK.search(text) else text


def sounds(text: str, tags: dict[str, str]) -> str:
    """Sound marks as a model's own tags, or gone when ``tags`` has none for them; style and speed marks gone too."""

    def one(m: re.Match[str]) -> str:
        tag = tags.get(m.group(1).lower())
        return f"[{tag}]" if tag else " "

    return _tidy(_MARK.sub(one, text)).strip() if _MARK.search(text) else text


@dataclass(frozen=True)
class Run:
    text: str
    style: str | None = None
    speed: str | None = None


def runs(sentence: str) -> list[Run]:
    """``sentence`` cut at its style and speed marks; each run carries the last style and speed before it. A run with
    nothing to say (only punctuation) joins the run before it."""
    if not _MARK.search(sentence):
        return [Run(sentence.strip())] if sentence.strip() else []
    out: list[Run] = []
    style = speed = None
    at = 0

    def add(text: str) -> None:
        text = text.strip()
        if not text:
            return
        if not _WORD.search(text):
            if out:
                out[-1] = Run(f"{out[-1].text}{text}", out[-1].style, out[-1].speed)
            return
        if out and (out[-1].style, out[-1].speed) == (style, speed):
            out[-1] = Run(f"{out[-1].text} {text}", style, speed)
        else:
            out.append(Run(text, style, speed))

    for m in _MARK.finditer(sentence):
        name = m.group(1).lower()
        if name in SOUNDS:
            continue
        add(sentence[at : m.start()])
        at = m.end()
        if name in STYLES:
            style = name
        else:
            speed = name
    add(sentence[at:])
    return [Run(_tidy(r.text), r.style, r.speed) for r in out]


def speed_factor(speed: str | None) -> float:
    """Multiplies the speech's duration factor (1 / speed)."""
    return 1.0 / SPEED[speed] if speed else 1.0
