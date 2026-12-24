import asyncio
import importlib.util
import itertools
import logging
import sys
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest
from mimvox_engine import audio_util as au
from mimvox_engine import zsvc
from mimvox_engine.redub import render
from mimvox_engine.workerproc import WorkerDied, WorkerError


class FakeClient:
    def __init__(self, exc):
        self.exc = exc
        self.on_release = []

    def alive(self):
        return True

    async def call(self, *args, **kwargs):
        raise self.exc


def release(exc):
    asyncio.run(zsvc.ZsvcWorker("model", FakeClient(exc)).release_gpu())


def test_a_converter_whose_process_ended_has_nothing_to_release(caplog):
    with caplog.at_level(logging.ERROR):
        release(WorkerDied("the omnivoice worker exited (code 0)"))
    assert "could not release" not in caplog.text


def test_a_failed_release_is_logged(caplog):
    with caplog.at_level(logging.ERROR):
        release(WorkerError("internal", "out of memory"))
    assert "could not release" in caplog.text


@pytest.fixture
def worker(monkeypatch):
    monkeypatch.setitem(sys.modules, "torch", MagicMock())
    monkeypatch.setitem(sys.modules, "torchaudio", MagicMock())
    monkeypatch.setattr(sys, "path", [*sys.path])
    path = Path(zsvc.__file__).with_name("zsvc_worker.py")
    spec = importlib.util.spec_from_file_location("mimvox_zsvc_test", path)
    worker = importlib.util.module_from_spec(spec)
    worker.__hosted__ = {"kit": None, "worker": None, "argv": ["--model-dir", "model"]}
    spec.loader.exec_module(worker)
    return worker


def test_a_long_recording_is_cut_at_its_pauses(worker):
    rate = worker.SR
    recording = np.ones(rate * 41, np.float32)
    recording[rate * 17 : rate * 17 + rate // 5] = 0
    windows = worker._windows(recording)
    assert windows[0][0] == 0 and windows[-1][1] == len(recording)
    assert all(end == start for (_, end), (start, _) in itertools.pairwise(windows))
    assert all(rate <= end - start <= worker.WINDOW_S * rate for start, end in windows)
    assert 17 <= windows[0][1] / rate <= 17.2
    assert worker._windows(recording[: rate * 5]) == [(0, rate * 5)]


def test_converted_speech_is_no_louder_than_the_recording(worker, monkeypatch):
    monkeypatch.setattr(worker, "_loudness", lambda x: 20 * np.log10(np.sqrt((x**2).mean())))
    recording = 0.2 * np.sin(np.arange(worker.SR) * 0.1)
    loudness = worker._loudness(recording)
    assert np.allclose(worker._leveled(recording * 6, loudness), recording)
    assert np.allclose(worker._leveled(recording / 2, loudness), recording / 2)
    assert np.abs(worker._leveled(recording * 6, 0)).max() <= 0.99
    assert not worker._leveled(np.zeros(worker.SR), loudness).any()


def test_a_converted_recording_keeps_its_length_and_loudness(tmp_path):
    t = np.arange(render.SR * 2) / render.SR
    quiet = (0.02 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)

    class Loud:
        async def convert(self, src, dst, timeout):
            x, sr = au.read_mono(src)
            au.write_wav(dst, au.resample(x * 20, sr, 24000), 24000)

    clip = render.zero_shot_converter(Loud())
    out = asyncio.run(render.convert(quiet, tmp_path, clip, lambda *a, **k: None))
    assert len(out) == len(quiet)
    assert abs(np.sqrt(np.mean(out**2)) / np.sqrt(np.mean(quiet**2)) - 1) < 0.02


def test_the_converter_counts_as_installed_only_with_setups_stamp(tmp_path):
    folder = tmp_path / "runtime" / zsvc.MODEL_DIR
    folder.mkdir(parents=True)
    (folder / zsvc.MODEL).write_bytes(b"x")
    assert not zsvc.installed({}, tmp_path)
    (folder / zsvc.STAMP).write_text("ok", encoding="utf-8")
    assert zsvc.installed({}, tmp_path)
