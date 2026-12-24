"""Text-to-speech backends. Auto takes the ``available()`` one with the best measured quality in the language
(``voice_quality.json``)."""

from __future__ import annotations

import abc
import functools
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .. import components, licence, marks
from ..i18n import t
from ..registry import EngineError
from . import names


@dataclass(frozen=True)
class SynthParams:
    out_path: str | Path
    temperature: float = 0.8
    quality: str = "best"
    duration_factor: float = 1.0  # 1 / speed: below 1 is faster
    first: bool = False
    warm_up: bool = False  # never moves the model to the processor
    reference_text: str | None = None
    style: str | None = None  # a style mark the model uses, for the whole text
    timbre: str | Path | None = None  # dots.tts: speak in this clip's voice, with the reference's pronunciation


class TtsBackend(abc.ABC):
    """One text-to-speech model. All methods are called on the engine's event loop."""

    name: str = "?"
    label: str = "?"
    component = ""  # setup's name of it, when that is not ``name``
    languages: frozenset[str] = frozenset()
    designs: bool = False
    copies_accent: bool = True  # False: the reference clip gives only the timbre
    marks: frozenset[str] = frozenset(marks.SPEEDS)
    ran_short = False  # ran out of memory: Auto tries the other models first until it is named again

    @abc.abstractmethod
    async def synthesize(self, text: str, lang: str, reference: str, params: SynthParams) -> str:
        """Write a WAV to ``params.out_path`` and return its path; ``EngineError("not_ready")`` when not loaded."""

    def designers(self, lang: str) -> tuple[TtsBackend, ...]:
        """The models it needs to make a voice that speaks ``lang``, itself first; empty when it cannot."""
        return (self,) if self.designs and lang in self.languages else ()

    async def design(self, text: str, lang: str, description: str, out_path: str | Path) -> str:
        """Speak ``text`` in a new voice made from ``description``, with no reference clip; returns the WAV path."""
        raise EngineError("bad_request", f"{self.label} cannot make a voice from a description")

    def blocked(self) -> bool:
        """Its own licence forbids the commercial use the engine runs for."""
        return components.blocked(self.component or self.name)

    def check_allowed(self) -> None:
        if self.blocked():
            raise EngineError("bad_request", t("licence.model", model=self.label), reason="commercial")

    def status(self) -> str:
        """``missing`` for a blocked model too."""
        return "ready"

    def available(self) -> bool:
        """While installed and not failed, so its languages fall through to another backend otherwise."""
        return True

    async def load(self, runtime: dict[str, Any]) -> None:  # noqa: B027 - optional hook, a no-op by default
        """Called at start-up and after a training gives the GPU back."""

    async def release(self) -> None:  # noqa: B027
        """Free the GPU and host RAM before a training takes the GPU."""

    async def close(self) -> None:  # noqa: B027
        """Stop any process the backend started and await its exit."""

    def count_tokens(self, text: str) -> int:
        return max(1, len(text) // 3)

    def is_warm(self, reference: str) -> bool:
        return False

    def forget_reference(self) -> None:  # noqa: B027
        """Callable from any thread."""


_BACKENDS: list[TtsBackend] = []


def register(backend: TtsBackend) -> None:
    _BACKENDS.append(backend)


def all_backends() -> list[TtsBackend]:
    if not _BACKENDS:
        _builtin()
    return list(_BACKENDS)


def by_name(name: str) -> TtsBackend | None:
    return next((b for b in all_backends() if b.name == name), None)


def selectable() -> list[TtsBackend]:
    """The voice-cloning models a request may name in ``model`` (HolosTTS is chosen by ``exact_stress`` instead)."""
    return [b for b in all_backends() if b.name != "holos" and not b.blocked() and b.status() != "missing"]


@functools.cache
def _quality() -> dict[str, Any]:
    return json.loads((Path(__file__).parent / "voice_quality.json").read_text(encoding="utf-8"))


def _statuses(readers: dict[str, TtsBackend]) -> dict[str, str]:
    measured = {
        lang: _quality()["languages"].get(lang, {}).get(b.name, {}).get("status") for lang, b in readers.items()
    }
    return {lang: status for lang, status in sorted(measured.items()) if status not in (None, "not_measured")}


def quality(backend: TtsBackend) -> dict[str, str]:
    """Language -> ``good``, ``fair`` or ``weak``; a language that was not measured is left out."""
    return _statuses(dict.fromkeys(backend.languages, backend))


def design_readers(backend: TtsBackend) -> dict[str, TtsBackend]:
    """Language -> the model that reads it in a voice ``backend`` designs, installed or not; none the licence blocks."""
    found = {lang: backend.designers(lang) for lang in sorted(names.NAMES)}
    return {lang: ms[-1] for lang, ms in found.items() if ms and not any(m.blocked() for m in ms[1:])}


def design_quality(backend: TtsBackend) -> dict[str, str]:
    return _statuses(design_readers(backend))


def speed(backend: TtsBackend) -> float:
    """Seconds of speech made in one second of work on an RTX 4070."""
    return _quality()["speed"].get(backend.name, 0.0)


def _rank(backend: TtsBackend, lang: str) -> tuple[int, bool, float]:
    """Lower is better: the measured status, then OmniVoice, then the faster model."""
    if backend.name == "holos":
        return (-1, False, 0.0)
    measured = _quality()["languages"].get(lang, {}).get(backend.name, {})
    status = ("good", "fair", "weak", "not_measured").index(measured.get("status", "not_measured"))
    return (status, backend.name != "omnivoice", -speed(backend))


def best_first(found: list[TtsBackend], lang: str) -> list[TtsBackend]:
    return sorted((b for b in found if lang in b.languages), key=lambda b: _rank(b, lang))


def missing_designers(backend: TtsBackend, lang: str, exact_stress: bool = True) -> list[TtsBackend]:
    """HolosTTS with ``exact_stress`` reads Ukrainian in place of the model that would."""
    missing = [b for b in backend.designers(lang) if b.blocked() or b.status() == "missing"]
    holos = by_name("holos") if lang == "uk" and exact_stress else None
    return [b for b in missing if b is backend] if holos and holos.status() != "missing" else missing


def design_languages(backend: TtsBackend) -> list[str]:
    """What a voice an installed model designs can speak with the other models installed now."""
    return sorted(x for x in names.NAMES if backend.designers(x) and set(missing_designers(backend, x)) <= {backend})


def best_designers(found: list[TtsBackend], lang: str) -> list[TtsBackend]:
    """Of equals the one registered first: ``speed`` was measured on cloning."""
    return sorted((b for b in found if b.designers(lang)), key=lambda b: _rank(b, lang)[:2])


def for_language(lang: str, skip: tuple[str, ...] = ()) -> TtsBackend | None:
    lang = (lang or "").lower()
    found = best_first([b for b in all_backends() if b.name not in skip and not b.blocked() and b.available()], lang)
    return next((b for b in found if not b.ran_short), found[0] if found else None)


def languages() -> set[str]:
    """What the installed models speak."""
    out: set[str] = set()
    for b in all_backends():
        if not b.blocked() and b.status() != "missing":
            out |= set(b.languages)
    return out


def commercial_advice(lang: str, design: bool = False) -> str | None:
    """In Commercial mode, the sentence for a language no model can speak now: which one to install. None in Personal
    mode."""
    if not licence.commercial():
        return None
    usable = [b for b in all_backends() if b.name != "holos" and not b.blocked()]
    best = best_designers(usable, lang) if design else best_first(usable, lang)
    language = names.name(lang)
    if not best:
        return t("licence.no_design", language=language) if design else t("licence.no_model", language=language)
    if design:
        needed = " + ".join(b.label for b in missing_designers(best[0], lang))
        return t("licence.install_design", model=needed or best[0].label, language=language)
    return t("licence.install", model=best[0].label, language=language)


def _builtin() -> None:
    from .clone import CHATTERBOX, DOTS, QWEN, VOXCPM, ZONOS
    from .holos import HOLOS
    from .omnivoice import OMNIVOICE

    register(HOLOS)
    register(OMNIVOICE)
    register(VOXCPM)
    register(CHATTERBOX)
    register(ZONOS)
    register(DOTS)
    register(QWEN)
