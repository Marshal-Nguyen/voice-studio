import asyncio
import json

import numpy as np
import pytest
import soundfile as sf
from mimvox_engine import denoise, speech, tts, voices
from mimvox_engine.audio_util import AI_TAG, write_wav
from mimvox_engine.dataset import store
from mimvox_engine.dataset._audio import read_audio
from mimvox_engine.registry import EngineError
from mimvox_engine.training.plan import dataset_parts

SR = 48000


class Ctx:
    def __init__(self, path):
        self.data_dir = str(path)
        self.runtime = {}


def bursts(path, noise: float, seconds=12.0):
    """Tone bursts with pauses, over steady noise of the given level."""
    t = np.arange(int(SR * seconds)) / SR
    on = (t % 0.8) < 0.5
    rng = np.random.default_rng(1)
    y = 0.2 * np.sin(2 * np.pi * 220 * t) * on + noise * rng.standard_normal(len(t))
    write_wav(path, y.astype(np.float32), SR)
    return path


class FakeWorker:
    def __init__(self):
        self.calls = []

    async def denoise(self, audio, out, seconds, gpu):
        self.calls.append((audio, gpu))
        bursts(out, 0.0001, sf.info(audio).duration)
        return {"device": gpu or "cpu", "mode": "offline"}


@pytest.fixture
def worker(tmp_path, monkeypatch):
    w = FakeWorker()
    monkeypatch.setattr(speech, "get", lambda runtime, root: w)
    model = tmp_path / "data" / "runtime" / "models" / speech.DENOISE_FILE
    model.parent.mkdir(parents=True)
    model.write_bytes(b"weights")
    return w


def voice(tmp_path):
    ctx = Ctx(tmp_path / "data")
    vid = voices.voices_create(ctx, {"name": "Test", "language": "en"})["voice"]["id"]
    return ctx, vid, store._voice_dir(ctx, {"voice_id": vid})


def clean(ctx, vid, n, on=True):
    return asyncio.run(store.dataset_clean(ctx, {"voice_id": vid, "part_index": n, "clean": on}))


def test_the_copy_without_noise_takes_the_part_and_the_recording_comes_back(tmp_path, worker):
    ctx, vid, vdir = voice(tmp_path)
    added = store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": str(bursts(tmp_path / "t.wav", 0.01))})
    assert added["part"]["clean"] is False
    recorded = store._part_path(vdir, 1).read_bytes()

    cleaned = clean(ctx, vid, 1)
    assert worker.calls == [(store._part_path(vdir, 1), "cuda")]
    assert cleaned["part"]["clean"] is True
    assert cleaned["summary"]["parts"][0]["clean"] is True
    assert store._original_path(vdir, 1).read_bytes() == recorded
    assert dataset_parts(vdir / "dataset") == [store._part_path(vdir, 1)]
    assert not list((tmp_path / "data" / "tmp").glob("clean-*"))
    with sf.SoundFile(store._part_path(vdir, 1)) as f:
        assert AI_TAG not in (f.comment or "")
    meta = store._load_meta(vdir)["parts"]["1"]
    assert meta["snr_db"] > meta["original"]["snr_db"]
    assert "some_noise" in meta["original"]["issues"] or "noisy" in meta["original"]["issues"]
    assert not {"some_noise", "noisy"} & set(meta["issues"])

    again = clean(ctx, vid, 1)
    assert len(worker.calls) == 1
    assert again["part"] == cleaned["part"]
    assert store._original_path(vdir, 1).read_bytes() == recorded

    without_noise = store._part_path(vdir, 1).read_bytes()
    back = clean(ctx, vid, 1, on=False)
    assert back["part"]["clean"] is False
    assert store._part_path(vdir, 1).read_bytes() == recorded
    assert not store._original_path(vdir, 1).exists()
    assert "original" not in store._load_meta(vdir)["parts"]["1"]
    assert dataset_parts(vdir / "dataset") == [store._part_path(vdir, 1)]

    again = clean(ctx, vid, 1)
    assert len(worker.calls) == 1
    assert again["part"] == cleaned["part"]
    assert store._part_path(vdir, 1).read_bytes() == without_noise
    assert not store._clean_path(vdir, 1).exists()


def test_a_new_take_or_removing_the_part_drops_the_kept_recording(tmp_path, worker):
    ctx, vid, vdir = voice(tmp_path)
    take = str(bursts(tmp_path / "t.wav", 0.01))
    for n in (1, 2):
        store.dataset_add(ctx, {"voice_id": vid, "part_index": n, "path": take})
        clean(ctx, vid, n)

    clean(ctx, vid, 1, on=False)
    again = store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": take})
    assert again["part"]["clean"] is False
    assert not store._original_path(vdir, 1).exists()
    assert not store._clean_path(vdir, 1).exists()
    clean(ctx, vid, 2, on=False)
    assert store._clean_path(vdir, 2).exists()
    store.dataset_remove(ctx, {"voice_id": vid, "part_index": 2})
    assert not store._original_path(vdir, 2).exists()
    assert not store._clean_path(vdir, 2).exists()


def test_a_manual_reference_keeps_its_window_and_takes_the_copy(tmp_path, worker):
    ctx, vid, vdir = voice(tmp_path)
    store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": str(bursts(tmp_path / "t.wav", 0.01))})
    meta = store._load_meta(vdir)
    store.write_reference(vdir, meta, 1, 1.0, 9.0, manual=True)
    store._save_meta(vdir, meta)
    noisy_ref, _ = read_audio(vdir / "reference.wav")

    clean(ctx, vid, 1)
    ref = json.loads(store._meta_path(vdir).read_text(encoding="utf-8"))["reference"]
    assert (ref["part"], ref["start_s"], ref["end_s"], ref["manual"]) == (1, 1.0, 9.0, True)
    clean_ref, _ = read_audio(vdir / "reference.wav")
    assert len(clean_ref) == len(noisy_ref)
    assert not np.allclose(clean_ref, noisy_ref)


def test_without_the_model_the_part_stays_as_recorded(tmp_path, worker):
    ctx, vid, vdir = voice(tmp_path)
    store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": str(bursts(tmp_path / "t.wav", 0.01))})
    (tmp_path / "data" / "runtime" / "models" / speech.DENOISE_FILE).unlink()
    with pytest.raises(EngineError) as err:
        clean(ctx, vid, 1)
    assert err.value.code == "not_ready"
    assert not worker.calls
    assert not store._original_path(vdir, 1).exists()


@pytest.fixture
def dpdfnet(tmp_path, monkeypatch):
    """The built-in DPDFNet2 on the CPU: the takes it cleaned, by sample rate."""
    ran = []
    monkeypatch.setattr(denoise, "model_path", lambda root: tmp_path / "dpdfnet.onnx")
    monkeypatch.setattr(denoise, "clean", lambda model, y, sr: ran.append(sr) or store.resample(y, sr, 48000) * 0.1)
    return ran


def test_a_full_graphics_card_leaves_the_take_to_dpdfnet2(tmp_path, worker, dpdfnet):
    ctx, vid, _ = voice(tmp_path)
    store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": str(bursts(tmp_path / "t.wav", 0.01))})

    async def full(audio, out, seconds, gpu):
        worker.calls.append((audio, gpu))
        raise speech.SpeechError("no_vram", "The graphics card is full.")

    worker.denoise = full
    assert clean(ctx, vid, 1)["part"]["clean"] is True
    assert [gpu for _, gpu in worker.calls] == ["cuda"]
    assert dpdfnet == [SR]


@pytest.mark.parametrize("busy", ["training", "cpu"])
def test_the_voice_isolator_never_runs_on_the_processor(tmp_path, worker, dpdfnet, monkeypatch, busy):
    ctx, vid, _ = voice(tmp_path)
    store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": str(bursts(tmp_path / "t.wav", 0.01))})
    if busy == "training":
        monkeypatch.setattr(tts, "models_status", lambda: {"tts": "paused", "rvc": "paused"})
    else:
        ctx.runtime = {"device": {"backend": "cpu"}}
    assert clean(ctx, vid, 1)["part"]["clean"] is True
    assert worker.calls == [] and dpdfnet == [SR]
