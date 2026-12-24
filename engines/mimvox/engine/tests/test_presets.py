import re

import pytest
from mimvox_engine.dataset import lang, presets, text

# Parts, then the shortest and longest estimated reading time in minutes.
SHAPE = {"quick": (1, 0.6, 1.8), "standard": (5, 4.5, 9.0), "pro": (13, 12.0, 24.0)}


@pytest.mark.parametrize("code", sorted(lang.LANGUAGES))
def test_every_language_has_the_three_reading_texts(code):
    found = {p["id"]: p for p in presets.load_presets(code)}
    assert sorted(found) == sorted(SHAPE)
    for pid, (parts, shortest, longest) in SHAPE.items():
        preset = found[pid]
        assert len(preset["parts"]) == parts
        minutes = sum(p["est_seconds"] for p in preset["parts"]) / 60
        assert shortest <= minutes <= longest, f"{code}/{pid}: {minutes:.1f} min"
        digits = [m.group() for p in preset["parts"] for m in re.finditer(r"\S*\d\S*", p["text"])]
        assert not digits, f"{code}/{pid} has numbers in digits: {digits[:5]}"


def test_the_list_names_every_language():
    listed = presets.presets_list(None, {"language": "ja"})
    assert listed["language"] == "ja"
    assert {entry["code"] for entry in listed["languages"]} == set(lang.LANGUAGES)


def test_text_without_spaces_is_counted_in_letters():
    sample = "今天天气很好。我们去公园散步吧！" * 40
    got = text.analyze(sample, "zh")
    assert (got["unit"], got["words"]) == ("characters", 14 * 40)
    assert got["est_minutes"] == round(14 * 40 / lang.get("zh").wpm, 2)
    assert got["phoneme_coverage"] is None
    assert got["missing_phonemes"] == []
    assert len(got["parts"]) > 1


def test_a_language_without_phonemes_still_gets_a_level():
    got = text.analyze("Questa è una frase italiana abbastanza lunga da leggere ad alta voce. " * 60, "it")
    assert got["unit"] == "words"
    assert got["phoneme_coverage"] is None
    assert got["level"] == "trainable"
