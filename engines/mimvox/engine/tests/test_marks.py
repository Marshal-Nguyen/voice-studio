import unicodedata

import pytest
from mimvox_engine import marks, narration, tts
from mimvox_engine.backends import SynthParams
from mimvox_engine.backends.clone import CHATTERBOX, DOTS, QWEN, VOXCPM, ZONOS
from mimvox_engine.backends.holos import HOLOS
from mimvox_engine.backends.omnivoice import OMNIVOICE, SOUND_TAGS


def tokens(s):
    return max(1, len(s) // 4)


ALL = frozenset(marks.ALL)


def test_found_lists_each_mark_once_in_list_order():
    text = "[Slow] Well [laugh] then. [whisper] Quiet [laugh] now [sad]."
    assert marks.found(text) == ["laugh", "whisper", "sad", "slow"]


def test_other_brackets_stay_text():
    text = "Say [B EY1 S] and [laughter] (softly) [whispering] [ laugh ]."
    assert marks.found(text) == []
    assert marks.keep(text, frozenset()) == text
    assert marks.sounds(text, {}) == text
    assert marks.runs(text) == [marks.Run(text)]


def test_dropped_and_keep():
    text = "Hi [laugh] there, [whisper] a secret [slow] slowly."
    assert marks.dropped(text, VOXCPM.marks) == ["laugh"]
    assert marks.dropped(text, OMNIVOICE.marks) == ["whisper"]
    assert marks.dropped(text, CHATTERBOX.marks) == ["laugh", "whisper"]
    assert marks.keep(text, CHATTERBOX.marks) == "Hi there, a secret [slow] slowly."
    assert marks.keep("[LAUGH] Ha.", OMNIVOICE.marks) == "[laugh] Ha."
    assert marks.keep("Ha [laugh].", frozenset()) == "Ha."


def test_sounds_become_the_models_own_tags_or_go():
    text = "Oh [oh] really [laugh] [sigh] [ah] [hmm] fine."
    assert marks.sounds(text, SOUND_TAGS) == (
        "Oh [surprise-oh] really [laughter] [sigh] [surprise-ah] [dissatisfaction-hnn] fine."
    )
    assert marks.sounds(text, {}) == "Oh really fine."
    assert marks.sounds("[whisper] Quiet [slow] now.", SOUND_TAGS) == "Quiet now."


def test_runs_cut_at_style_and_speed_marks():
    assert marks.runs("I told you [whisper] it is a secret [slow] for now.") == [
        marks.Run("I told you"),
        marks.Run("it is a secret", "whisper"),
        marks.Run("for now.", "whisper", "slow"),
    ]
    assert marks.runs("[shout] Stop [laugh] it!") == [marks.Run("Stop [laugh] it!", "shout")]
    assert marks.runs("[sad][fast] Gone.") == [marks.Run("Gone.", "sad", "fast")]


def test_a_run_of_punctuation_joins_the_one_before():
    assert marks.runs("Hello [whisper].") == [marks.Run("Hello.")]
    assert marks.runs("[happy]") == []


def test_style_lasts_to_the_end_of_its_sentence():
    segs = tts.segment_text("Plain start. [whisper] Quiet part. Plain again.", tokens)
    assert [(s.text, s.style) for s in segs] == [
        ("Plain start.", None),
        ("Quiet part.", "whisper"),
        ("Plain again.", None),
    ]


def test_a_mark_mid_sentence_cuts_the_segment_there():
    segs = tts.segment_text("Listen, [slow] this is the part that matters most.", tokens, fixed=200)
    assert [(s.text, s.speed, s.pause) for s in segs] == [
        ("Listen,", None, tts.PAUSE_SENTENCE_MS),
        ("this is the part that matters most.", "slow", tts.PAUSE_PARAGRAPH_MS),
    ]


def test_unmarked_text_segments_as_before():
    text = "One sentence here. Another one follows it. And a third to finish the paragraph."
    segs = tts.segment_text(text, tokens)
    assert all(s.style is None and s.speed is None for s in segs)
    assert " ".join(s.text for s in segs) == text


def test_marks_a_model_does_not_use_are_dropped():
    text = "[whisper] A secret [laugh]. [fast] Quick now."
    segs = tts.segment_text(text, tokens, fixed=200, supported=CHATTERBOX.marks)
    assert [(s.text, s.style, s.speed) for s in segs] == [("A secret.", None, None), ("Quick now.", None, "fast")]
    assert tts.segment_text("[laugh]", tokens, supported=CHATTERBOX.marks) == []
    assert [s.text for s in tts.segment_text("[laugh]", tokens, supported=OMNIVOICE.marks)] == ["[laugh]"]


def test_narration_carries_style_and_speed():
    segs = narration.voiced_segments(None, "Calm words. [angry] Get out!", tokens, supported=VOXCPM.marks)
    assert [s[4:] for s in segs] == [(None, None), ("angry", None)]
    assert segs[-1][2] == "end"
    segs = narration.voiced_segments(None, "Calm words. [angry] Get out!", tokens, supported=OMNIVOICE.marks)
    assert [s[4:] for s in segs] == [(None, None)]


def test_speed_factor():
    assert marks.speed_factor(None) == 1.0
    assert marks.speed_factor("slow") > 1.0 > marks.speed_factor("fast")


@pytest.mark.parametrize(
    ("backend", "expected"),
    [
        (OMNIVOICE, {"laugh", "sigh", "oh", "ah", "hmm", "slow", "fast"}),
        (VOXCPM, {"whisper", "shout", "sad", "happy", "angry", "slow", "fast"}),
        (CHATTERBOX, {"slow", "fast"}),
        (ZONOS, {"whisper", "shout", "sad", "happy", "angry", "slow", "fast"}),
        (DOTS, {"slow", "fast"}),
        (QWEN, {"slow", "fast"}),
        (HOLOS, {"slow", "fast"}),
    ],
)
def test_each_model_lists_the_marks_it_uses(backend, expected):
    assert backend.marks == expected
    assert backend.marks <= ALL


def test_voxcpm_styles_are_its_own_words():
    assert set(VOXCPM.styles) == set(marks.STYLES)
    assert SynthParams(out_path="x.wav", style="whisper").style == "whisper"


def test_text_in_decomposed_form_is_cut_into_the_same_sentences():
    text = "Navštivte města, např. Prahu nebo Brno, která jsou krásná."
    assert tts.segment_text(unicodedata.normalize("NFD", text), tokens) == tts.segment_text(text, tokens)
