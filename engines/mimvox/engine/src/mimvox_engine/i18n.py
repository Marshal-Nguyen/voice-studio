"""Sentences a person reads, in the language of the client that asked (``engine.language``); English by default.
Standard library only: setup.py loads this file by path."""

from __future__ import annotations

import contextvars
import functools
import json
from pathlib import Path

LANGUAGES = ("en", "uk", "ru", "de", "fr", "es", "it", "ja", "zh-Hans", "pt-BR", "ko", "hi", "tr", "pl", "id", "cs")
DEFAULT = "en"
LOCALES = Path(__file__).absolute().parent / "locales"

_LANGUAGE: contextvars.ContextVar[str] = contextvars.ContextVar("mimvox_language", default=DEFAULT)


def normalize(code: object) -> str:
    """One of :data:`LANGUAGES` for a code such as ``uk``, ``pt-br`` or ``uk_UA.UTF-8``; English for any other."""
    if not isinstance(code, str):
        return DEFAULT
    wanted = code.strip().replace("_", "-").split(".")[0].lower()
    for lang in LANGUAGES:
        if lang.lower() == wanted:
            return lang
    base = wanted.split("-")[0]
    return next((lang for lang in LANGUAGES if lang.split("-")[0].lower() == base), DEFAULT)


def language() -> str:
    return _LANGUAGE.get()


def set_language(code: object) -> contextvars.Token[str]:
    """For the current context only: a request, the job it starts and the threads they run on."""
    return _LANGUAGE.set(normalize(code))


@functools.cache
def _table(lang: str) -> dict[str, str]:
    try:
        data = json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, str)} if isinstance(data, dict) else {}


def plural(lang: str, n: int) -> str:
    """The CLDR cardinal category of a whole ``n``, as the app's ``i18n.rs`` picks it."""
    n = abs(int(n))
    n10, n100 = n % 10, n % 100
    few = 2 <= n10 <= 4 and not 12 <= n100 <= 14
    if lang in ("uk", "ru"):
        return "one" if n10 == 1 and n100 != 11 else "few" if few else "many"
    if lang == "pl":
        return "one" if n == 1 else "few" if few else "many"
    if lang == "cs":
        return "one" if n == 1 else "few" if 2 <= n <= 4 else "other"
    if lang in ("fr", "pt-BR", "hi"):
        return "one" if n <= 1 else "other"
    if lang in ("en", "de", "es", "it", "tr"):
        return "one" if n == 1 else "other"
    return "other"


def _text(key: str) -> str:
    return _table(language()).get(key) or _table(DEFAULT).get(key) or key


def _fill(text: str, values: dict[str, object]) -> str:
    for name, value in values.items():
        text = text.replace("{" + name + "}", str(value))
    return text


def t(key: str, **values: object) -> str:
    """``key``'s text with each ``{name}`` filled from ``values``."""
    return _fill(_text(key), values)


def tn(key: str, n: int, **values: object) -> str:
    """The form of ``key`` for the count ``n`` (``key.one``, ``.few``, ``.many`` or ``.other``), ``{n}`` filled too."""
    lang = language()
    own = _table(lang).get(f"{key}.{plural(lang, n)}")
    text = own or _table(DEFAULT).get(f"{key}.{plural(DEFAULT, n)}") or _text(f"{key}.other")
    return _fill(text, {"n": n, **values})
