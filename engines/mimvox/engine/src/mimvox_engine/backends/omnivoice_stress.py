"""Word stress for OmniVoice, given to the model as an upper-case vowel.

Measured: an upper-case vowel put a final stress on it 63 % of the time (52 % unmarked); U+0301 there pulled it a
syllable earlier. ``omnivoice_text.py`` loads this file by path, so it imports only the standard library.
"""

import difflib
import os
import re
from pathlib import Path

ACUTE = "\u0301"
_GRAVE = "\u0300"
KEEP = {"uk", "ru", "be"}
_VOWELS = "аеєиіїоуюяыэёАЕЄИІЇОУЮЯЫЭЁ"
_CYR = "а-яёіїєґўА-ЯЁІЇЄҐЎ"
_APOS = "'’ʼ"
_PLUS = re.compile(r"(?:(?<=[" + _CYR + _APOS + r"])|(?<![\w+]))\+(?=[" + _VOWELS + r"])")
_SPACING_ACUTE = re.compile(r"(?<=[" + _VOWELS + r"])[´ˊ]")
_RUN = re.compile(r"[" + _CYR + _APOS + r"\0\u0301]+")
_SENTENCE_START = re.compile(r"(?:^|[.!?…:\n])[^\w.!?…:]*$")
_CAPITAL = "[А-ЯЁІЇЄҐЎ]"
_BESIDE_DIGIT = re.compile(rf"(?<=\d)(?={_CAPITAL})|(?<={_CAPITAL})(?=\d)")
_WORD = re.compile(r"[" + _CYR + r"\u0301]+(?:[" + _APOS + r"][" + _CYR + r"\u0301]+)*")

_dict = None


def _mark(word, i, acute=False):
    if acute or not any(c.isalpha() for c in word[:i]):
        return word[: i + 1] + ACUTE + word[i + 1 :]  # a word-initial vowel: a capital there means nothing
    return word[:i] + word[i].upper() + word[i + 1 :]


def _read(run, starts_sentence):
    r"""The word without its marks, U+0301 after a vowel or "\\0" before one, and the indexes of the stressed vowels."""
    plain, stressed = [], set()
    for i, c in enumerate(run):
        if c == "\0":
            if run[i + 1 : i + 2] in _VOWELS:
                stressed.add(len(plain))
        elif c == ACUTE:
            if plain and plain[-1] in _VOWELS:
                stressed.add(len(plain) - 1)
        else:
            plain.append(c)
    word = "".join(plain)
    first = next((i for i, c in enumerate(word) if c.isalpha()), 0)
    if stressed:
        if word.isupper():  # an upper-case mark would not show
            return (word, set()) if sum(map(str.isalpha, word)) == 1 else (word.lower(), stressed)
        return word[: first + 1] + word[first + 1 :].lower(), stressed
    capitals = [i for i, c in enumerate(word) if c.isupper() and i > first]
    if len(capitals) != 1 or word[capitals[0]] not in _VOWELS or not any(map(str.islower, word)):
        return word, stressed
    if word[first].isupper() and not starts_sentence:  # МінОборони is a name, замОк a stress
        return word, stressed
    return word[: first + 1] + word[first + 1 :].lower(), set(capitals)


def take_marks(text, lang):
    """``text`` without its stress marks, its words and {the number of a word: the indexes of its stressed vowels}."""
    text = text.replace(_GRAVE, "")
    if lang not in KEEP:
        return _PLUS.sub("", text.replace(ACUTE, "")), [], {}
    text = _PLUS.sub("\0", text)
    text = _SPACING_ACUTE.sub(ACUTE, text).replace("´", "'").replace("ˊ", "'")
    words, marks = [], {}

    def one(m):
        word, stressed = _read(m.group(), _SENTENCE_START.search(text, max(0, m.start() - 20), m.start()) is not None)
        if word:
            if stressed:
                marks[len(words)] = stressed
            words.append(word.lower())
        return word

    return _RUN.sub(one, text), words, marks


def put_marks(text, words, marks, *, acute=False):
    """The marks of ``take_marks`` back on the same words of ``text``, where numbers are in words by now."""
    if not marks:
        return text
    runs = list(_RUN.finditer(text))
    same = difflib.SequenceMatcher(None, words, [m.group().lower() for m in runs], autojunk=False)
    found = {}
    for block in same.get_matching_blocks():
        for k in range(block.size):
            if block.a + k in marks:
                found[block.b + k] = marks[block.a + k]
    out, at = [], 0
    for n, stressed in sorted(found.items()):
        word = runs[n].group()
        for i in sorted(stressed, reverse=True):
            word = _mark(word, i, acute)
        out += (text[at : runs[n].start()], word)
        at = runs[n].end()
    return "".join((*out, text[at:]))


def part_numbers(text, lang):
    """``5А`` -> ``5 А``: once the number is in words, the capital would be a stress mark (``пятьА``)."""
    return _BESIDE_DIGIT.sub(" ", text) if lang in KEEP else text


def _load():
    global _dict
    if _dict is None:
        _dict = False
        try:
            import marisa_trie
            import ukrainian_word_stress

            trie = marisa_trie.BytesTrie()
            trie.load(Path(ukrainian_word_stress.__file__).parent / "data" / "stress.trie")
            _dict = trie
        except (ImportError, OSError, RuntimeError):
            pass
    return _dict


def _stress_of(trie, word):
    """Letter index of the stressed vowel, or None unless the dictionary has exactly one.

    Trie value: accent positions (index after the stressed letter) as bytes; readings split by 0xFF, tags after 0xFE.
    """
    key = re.sub("[" + _APOS + "]", "'", word)
    for cand in (key.lower(), key, key.capitalize()):
        if cand in trie:
            value = trie[cand][0]
            break
    else:
        return None
    readings = {tuple(item.partition(b"\xfe")[0]) for item in value.split(b"\xff") if item}
    if len(readings) != 1:
        return None  # a heteronym: the model decides
    accents = next(iter(readings))
    if len(accents) != 1:
        return None  # two accepted stresses (по́ми́лка), or a compound
    i = accents[0] - 1
    return i if 0 <= i < len(word) and word[i] in _VOWELS else None


def auto(text, lang):
    # Off by default: measured, marked words improved (57 % -> 61 %) but the rest got worse (65 % -> 50 %).
    scope = os.environ.get("MIMVOX_STRESS_AUTO", "").strip().lower()
    if lang != "uk" or scope not in ("last", "all"):
        return text
    trie = _load()
    if not trie:
        return text

    def one(m):
        w = m.group()
        vowels = [i for i, c in enumerate(w) if c in _VOWELS]
        if len(vowels) < 2 or ACUTE in w or any(c.isupper() for c in w[1:]):
            return w
        i = _stress_of(trie, w)
        if i is None or (scope == "last" and i != vowels[-1]):
            return w
        return _mark(w, i)

    return _WORD.sub(one, text)
