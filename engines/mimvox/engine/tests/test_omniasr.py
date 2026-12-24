import re
from pathlib import Path

from mimvox_engine import components, omniasr, speech

ROOT = Path(__file__).resolve().parents[2]


def test_the_app_offers_it_for_the_same_languages():
    rust = (ROOT / "crates" / "desktop" / "src" / "ui" / "setuprun.rs").read_text(encoding="utf-8")
    listed = rust.split("pub const OMNIASR_LANGUAGES", 1)[1].split("];", 1)[0].split("=", 1)[1]
    assert set(re.findall(r'"([a-z]{2,3})"', listed)) == omniasr.LANGUAGES


def test_frames_become_words_with_their_times():
    pieces = {0: "<blank>", 1: "▁ab".replace("▁", " "), 2: "c", 3: " d"}
    ids = [0, 1, 1, 0, 2, 0, 0, 3, 3, 0]
    words = omniasr._words(ids, 0.02, pieces, 0, 10.0)
    assert words == [[10.02, 10.1, "abc"], [10.14, 10.18, "d"]]


def test_a_pause_starts_a_new_line():
    words = [[0.0, 0.4, "a"], [0.5, 0.9, "b"], [2.0, 2.3, "c"]]
    segs = omniasr._segments(words)
    assert [(s["start"], s["end"], s["text"]) for s in segs] == [(0.0, 0.9, "a b"), (2.0, 2.3, "c")]


def test_a_long_line_is_cut():
    words = [[float(i), i + 0.9, "w"] for i in range(40)]
    assert all(s["end"] - s["start"] <= omniasr.MAX_SEGMENT_S for s in omniasr._segments(words))


def test_it_is_used_only_where_whisper_is_weak_and_it_is_installed(tmp_path, monkeypatch):
    monkeypatch.setattr(components, "_off", set())
    assert not speech.omniasr_ready(tmp_path, "ka")
    model = speech.omniasr_path(tmp_path)
    model.parent.mkdir(parents=True)
    model.write_bytes(b"")
    assert speech.omniasr_ready(tmp_path, "ka")
    assert not speech.omniasr_ready(tmp_path, "en")
    assert not speech.omniasr_ready(tmp_path, None)
    monkeypatch.setattr(components, "_off", {"omniasr"})
    assert not speech.omniasr_ready(tmp_path, "ka")
