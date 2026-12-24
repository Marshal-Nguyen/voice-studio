import asyncio

import numpy as np
import pytest
from mimvox_engine import components, denoise, speech, voices
from mimvox_engine.audio_util import write_wav
from mimvox_engine.dataset import live, store
from mimvox_engine.dataset._audio import read_audio
from mimvox_engine.registry import EngineError

SR = 44100


class Ctx:
    def __init__(self, path):
        self.data_dir = str(path)
        self.runtime = {}


class Passthrough:
    """The model's shape with a network that changes nothing and answers at once."""

    def __init__(self):
        self.win, self.hop, self.delay = 960, 480, 0
        s = np.sin(0.5 * np.pi * (np.arange(960) + 0.5) / 480)
        self.window = np.sin(0.5 * np.pi * s * s).astype(np.float32)
        self.init_state = np.zeros(1, dtype=np.float32)
        self.names = ("spec", "state", "spec_out", "state_out")
        self.session = self

    def run(self, _outputs, feed):
        return feed["spec"], feed["state"]


class Quieter:
    """Stands in for DPDFNet2: what it returns is the input at 48 kHz, ten times quieter."""

    def __init__(self, _model, rate):
        self.rate, self.got = rate, []

    def push(self, x):
        self.got.append(np.asarray(x, dtype=np.float32))

    def finish(self):
        y = np.concatenate(self.got) if self.got else np.zeros(0, dtype=np.float32)
        return store.resample(y, self.rate, denoise.RATE) * 0.1


def take(seconds=6.0, rate=SR):
    t = np.arange(int(rate * seconds)) / rate
    rng = np.random.default_rng(3)
    return (0.2 * np.sin(2 * np.pi * 220 * t) * ((t % 0.8) < 0.5) + 0.01 * rng.standard_normal(len(t))).astype(
        np.float32
    )


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(denoise, "Stream", Quieter)
    monkeypatch.setattr(live, "_streams", {})
    monkeypatch.setattr(live, "_finished", set())
    model = tmp_path / "data" / "runtime" / "models" / denoise.MODEL_FILE
    model.parent.mkdir(parents=True)
    model.write_bytes(b"weights")
    (tmp_path / "data" / "tmp").mkdir()
    return tmp_path / "data"


def voice(data):
    ctx = Ctx(data)
    vid = voices.voices_create(ctx, {"name": "Test", "language": "en"})["voice"]["id"]
    return ctx, vid, store._voice_dir(ctx, {"voice_id": vid})


def record(ctx, data, y, key="rec-1"):
    """What the app does while recording: append each second to the file and tell the engine."""
    raw = data / "tmp" / f"live-{key}.f32"
    answers = []
    for i in range(0, len(y), SR):
        with raw.open("ab") as f:
            f.write(y[i : i + SR].astype("<f4").tobytes())
        params = {"id": key, "path": str(raw), "sample_rate": SR, "frames": min(i + SR, len(y))}
        answers.append(asyncio.run(live.recording_live(ctx, params)))
    wav = data / "tmp" / f"{key}.wav"
    write_wav(wav, y, SR)
    return wav, answers


def test_a_take_recorded_live_has_its_copy_without_noise_ready_when_saved(data, monkeypatch):
    ctx, vid, vdir = voice(data)
    wav, answers = record(ctx, data, take())
    assert answers == [{"live": True}] * 6
    store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": str(wav), "live_id": "rec-1"})
    assert not list((data / "tmp").glob("live-*"))
    copy, sr = read_audio(store._clean_path(vdir, 1))
    part, _ = read_audio(store._part_path(vdir, 1))
    assert (sr, len(copy)) == (SR, len(part))

    monkeypatch.setattr(denoise, "clean", lambda *a: pytest.fail("the model ran again"))
    cleaned = asyncio.run(store.dataset_clean(ctx, {"voice_id": vid, "part_index": 1, "clean": True}))
    assert cleaned["part"]["clean"] is True
    assert np.array_equal(read_audio(store._part_path(vdir, 1))[0], copy)


def test_a_take_without_a_live_copy_is_cleaned_on_the_cpu(data, monkeypatch):
    ctx, vid, vdir = voice(data)
    wav = data / "tmp" / "t.wav"
    write_wav(wav, take(), SR)
    store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": str(wav), "live_id": "never-sent"})
    assert not store._clean_path(vdir, 1).exists()
    ran = []
    monkeypatch.setattr(denoise, "clean", lambda model, y, sr: ran.append(sr) or store.resample(y, sr, 48000) * 0.1)
    monkeypatch.setattr(speech, "get", lambda *a: pytest.fail("the speech worker was asked"))
    cleaned = asyncio.run(store.dataset_clean(ctx, {"voice_id": vid, "part_index": 1, "clean": True}))
    assert (ran, cleaned["part"]["clean"]) == ([SR], True)
    assert not list((data / "tmp").glob("clean-*"))


def test_better_noise_removal_turns_live_cleaning_off(data, monkeypatch):
    ctx, _, _ = voice(data)
    inworld = data / "runtime" / "models" / speech.DENOISE_FILE
    inworld.parent.mkdir(parents=True)
    inworld.write_bytes(b"weights")
    _, answers = record(ctx, data, take(2.0))
    assert answers == [{"live": False}] * 2
    monkeypatch.setattr(components, "off", lambda c: c == "better_noise_removal")
    _, answers = record(ctx, data, take(1.0), key="rec-2")
    assert answers == [{"live": True}]


def test_without_any_model_noise_is_not_removed(data):
    ctx, vid, _ = voice(data)
    (data / "runtime" / "models" / denoise.MODEL_FILE).unlink()
    wav, answers = record(ctx, data, take(1.0))
    assert answers == [{"live": False}]
    store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": str(wav)})
    with pytest.raises(EngineError) as err:
        asyncio.run(store.dataset_clean(ctx, {"voice_id": vid, "part_index": 1, "clean": True}))
    assert err.value.code == "not_ready"


@pytest.mark.parametrize("rate", [48000, 44100])
def test_pieces_give_the_same_sound_as_the_whole_take(monkeypatch, rate):
    monkeypatch.setattr(denoise, "_load", lambda path: Passthrough())
    y = take(2.0, rate)
    whole = denoise.clean(None, y, rate)
    s = denoise.Stream(None, rate)
    for i in range(0, len(y), 7001):
        s.push(y[i : i + 7001])
    pieces = s.finish()
    assert len(whole) == len(pieces) == round(len(y) * 48000 / rate)
    assert np.allclose(whole, pieces, atol=1e-5)
    expected = store.resample(y, rate, 48000)[960:-960]
    error = np.sum((whole[960:-960] - expected) ** 2) / np.sum(expected**2)
    assert 10 * np.log10(error) < -35


def test_a_copy_with_silent_pauses_has_no_noise_note(data, monkeypatch):
    ctx, vid, vdir = voice(data)
    wav = data / "tmp" / "t.wav"
    write_wav(wav, take(), SR)
    store.dataset_add(ctx, {"voice_id": vid, "part_index": 1, "path": str(wav)})

    def silent_pauses(model, y, sr):
        """Words fading from loud to quiet, digital silence between them."""
        t = np.arange(round(len(y) * 48000 / sr)) / 48000
        word = t % 0.8
        fade = np.where(word < 0.5, 10 ** (-1.5 * word / 0.5), 0.0)
        return (0.3 * np.sin(2 * np.pi * 220 * t) * fade).astype(np.float32)

    monkeypatch.setattr(denoise, "clean", silent_pauses)
    cleaned = asyncio.run(store.dataset_clean(ctx, {"voice_id": vid, "part_index": 1, "clean": True}))
    assert not {"some_noise", "noisy"} & set(store._load_meta(vdir)["parts"]["1"]["issues"])
    assert cleaned["part"]["clean"] is True
