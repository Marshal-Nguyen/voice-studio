import json
import types

import numpy as np
import pytest
from mimvox_engine import audio_util as au
from mimvox_engine import results, tts
from mimvox_engine.redub import handlers


def test_speak_timeline_leaves_out_the_pause_after_each_segment(tmp_path):
    sizes = [(1.0, False, 200), (0.5, False, 480), (0.25, True, 480)]
    chunks, spoken = [], []
    for i, (seconds, last, pause) in enumerate(sizes):
        src = tmp_path / f"s{i}_tts.wav"
        au.write_wav(src, np.full(int(seconds * au.OUT_SR), 0.1, np.float32), au.OUT_SR)
        x, _, _, n = tts._chunk_from(src, i, last, pause, tmp_path)
        chunks.append(x)
        spoken.append(n)
    lines = tts._timeline(["One.", "Two.", "Three."], chunks, spoken)
    assert results.segments(lines) == [
        {"start": 0.0, "end": 1.0, "text": "One."},
        {"start": 1.2, "end": 1.7, "text": "Two."},
        {"start": 2.18, "end": 2.43, "text": "Three."},
    ]
    assert lines[-1][1] == pytest.approx(au.duration_s(np.concatenate(chunks)))


def test_segments_are_kept_in_the_sidecar_and_left_out_of_the_list(tmp_path):
    data = types.SimpleNamespace(outputs=tmp_path / "outputs", tmp=tmp_path / "tmp")
    data.outputs.mkdir()
    path = data.outputs / "20260101_120000.wav"
    au.write_wav(path, np.zeros(au.OUT_SR, np.float32), au.OUT_SR)
    segs = results.segments([(0.12345, 0.98765, "Hello there.")])
    results.record({"path": path, "format": "wav"}, {"kind": "speak", "text": "Hello there.", "segments": segs})
    side = json.loads(results.sidecar_path(path).read_text(encoding="utf-8"))
    assert side["segments"] == [{"start": 0.123, "end": 0.988, "text": "Hello there."}]
    (entry,) = results.list_results(data)["results"]
    assert entry["text"] == "Hello there."
    assert "segments" not in entry


def _redub_sidecar(tmp_path, mode, lines):
    path = tmp_path / "redub_20260101_120000.wav"
    au.write_wav(path, np.zeros(au.OUT_SR, np.float32), 44100)
    voice = types.SimpleNamespace(voice_id="v1", name="Voice")
    handlers._record(
        {"path": path, "format": "wav"}, voice, tmp_path / "talk.mp4", mode, 1.0, 2.0, {}, "en", "en", None, lines
    )
    return json.loads(results.sidecar_path(path).read_text(encoding="utf-8"))


def test_redub_sidecar_records_the_placed_lines(tmp_path):
    side = _redub_sidecar(tmp_path, "respeak", [(0.5, 2.50004, "First one."), (2.55, 3.05, "Second.")])
    assert side["mode"] == "respeak"
    assert side["segments"] == [
        {"start": 0.5, "end": 2.5, "text": "First one."},
        {"start": 2.55, "end": 3.05, "text": "Second."},
    ]


def test_convert_sidecar_has_no_segments(tmp_path):
    assert "segments" not in _redub_sidecar(tmp_path, "convert", None)
