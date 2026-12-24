import asyncio
import gc
import inspect
import itertools
import json
import subprocess
import threading
import time
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from mimvox_engine import accent, config, licence, loudmark, media, results, tts, videoexport, watermark
from mimvox_engine import audio_util as au
from mimvox_engine.backends import TtsBackend
from mimvox_engine.i18n import t
from mimvox_engine.redub import render, video
from mimvox_engine.registry import EngineError
from scipy.signal import resample_poly
from test_loudmark import NUMBER, voice

MODELS = ["omnivoice", "voxcpm", "chatterbox", "zonos", "dots", "qwen"]
MARK = watermark.mark  # the real one: a fixture replaces it


@pytest.fixture
def real_mark(marked, monkeypatch):
    monkeypatch.setattr(watermark, "mark", MARK)


def comment(path):
    with sf.SoundFile(path) as f:
        return f.comment


class Backend(TtsBackend):
    def __init__(self, name):
        self.name = name

    def count_tokens(self, s):
        return len(s)

    async def synthesize(self, text, lang, ref, params):
        t = np.arange(int(0.5 * 24000)) / 24000
        sf.write(params.out_path, (0.3 * np.sin(2 * np.pi * 200 * t)).astype(np.float32), 24000)
        return params.out_path


class Ctx:
    def __init__(self):
        self.events = []

    def emit(self, event, data, job=None):
        self.events.append((event, data))


def speak(tmp_path, name):
    data = config.DataDir(tmp_path / "data")
    segs = [tts.Segment("One.", 100), tts.Segment("Two.", 0)]
    ctx = Ctx()
    args = (ctx, "job", data, Backend(name), "en", tmp_path / "ref.wav", segs, 0.8, "best", "", "", 0.0, None, 1.0)
    asyncio.run(tts._generate(*args, "wav", accent.Choice("own")))
    return ctx.events


def test_speak_marks_each_segment_and_tags_the_result(tmp_path, marked):
    events = speak(tmp_path, "omnivoice")
    done = next(d for e, d in events if e == "tts.done")
    assert [p.name for p in marked] == ["s0_tts.wav", "s1_tts.wav"]
    assert comment(done["path"]) == au.AI_TAG
    assert all(comment(d["path"]) == au.AI_TAG for e, d in events if e == "tts.chunk")
    side = json.loads(results.sidecar_path(done["path"]).read_text(encoding="utf-8"))
    assert side["ai_generated"] is True
    assert results.ai_generated(done["path"])


@pytest.mark.parametrize("name", MODELS)
def test_every_models_speech_is_marked(monkeypatch, tmp_path, marked, name):
    assert any(e == "tts.done" for e, _ in speak(tmp_path, name))
    assert [p.name for p in marked] == ["s0_tts.wav", "s1_tts.wav"]
    marked.clear()
    monkeypatch.setattr(render, "_load_trimmed", lambda path: (np.full(render.SR // 2, 0.1, np.float32), render.SR))
    monkeypatch.setattr(media, "time_stretch", lambda y, sr, rate: None)
    segs = [{"start": 0.5, "end": 1.0, "text": "First one."}, {"start": 1.2, "end": 2.0, "text": "Second."}]
    clips = []
    add = loudmark.add
    monkeypatch.setattr(loudmark, "add", lambda *a: clips.append(len(a[0])) or add(*a))
    track, _ = asyncio.run(
        render.respeak(
            segs, 3.0, "ref.wav", 0.8, "best", None, "", "", 0.0, tmp_path, lambda *a, **k: None, backend=Backend(name)
        )
    )
    assert len(clips) == 2
    assert np.abs(track).max() > 0.05
    assert not list(tmp_path.glob("*_wm.wav"))


@pytest.mark.parametrize(("rate", "channels", "subtype"), [(24000, 1, "PCM_16"), (44100, 2, "PCM_24")])
def test_a_marked_file_names_its_licence(tmp_path, real_mark, rate, channels, subtype):
    path = tmp_path / "speech.wav"
    x = voice(20, rate)
    sf.write(path, x if channels == 1 else np.stack([x, x * 0.5], 1), rate, subtype)
    before = sf.info(path)
    licence.load(NUMBER)
    asyncio.run(watermark.mark(path))
    assert read(tmp_path, path)["licence"] == licence.label(NUMBER)
    after = sf.info(path)
    for field in ("samplerate", "frames", "channels", "subtype", "format"):
        assert getattr(after, field) == getattr(before, field)
    assert comment(path) == au.ai_tag(NUMBER)
    assert [p.name for p in tmp_path.iterdir()] == ["speech.wav"]


def test_without_a_licence_the_mark_says_mimvox(tmp_path, real_mark):
    path = tmp_path / "speech.wav"
    sf.write(path, voice(20), loudmark.SR)
    asyncio.run(watermark.mark(path))
    found = read(tmp_path, path)
    assert (found["found"], found["readable"], found["licence"]) == (True, True, None)


def test_a_clip_is_marked_in_memory(tmp_path):
    licence.load(NUMBER)
    x = voice(20, 24000)
    y = asyncio.run(watermark.mark_clip(x, 24000))
    assert y.shape == x.shape and not np.array_equal(x, y)
    assert loudmark.read(au.resample(y, 24000, loudmark.SR)).number == NUMBER
    assert asyncio.run(watermark.mark_clip(x[:2000], 24000)).shape == (2000,)
    assert list(tmp_path.iterdir()) == []


def test_a_clip_that_cannot_be_marked_is_an_error(monkeypatch):
    monkeypatch.setattr(loudmark, "add", lambda *a: 1 / 0)
    with pytest.raises(EngineError, match="could not be marked"):
        asyncio.run(watermark.mark_clip(voice(1, 24000), 24000))


def test_a_clip_too_short_to_mark_is_only_tagged(tmp_path, real_mark):
    path = tmp_path / "click.wav"
    sf.write(path, voice(0.09, 24000), 24000)
    before = sf.read(path)[0]
    asyncio.run(watermark.mark(path))
    assert np.array_equal(sf.read(path)[0], before)
    assert comment(path) == au.AI_TAG


def test_speech_that_cannot_be_marked_is_an_error(tmp_path, real_mark, monkeypatch):
    def broken(*args):
        raise ValueError("no")

    monkeypatch.setattr(loudmark, "add", broken)
    path = tmp_path / "speech.wav"
    sf.write(path, voice(1), loudmark.SR)
    with pytest.raises(EngineError, match="could not be marked"):
        asyncio.run(watermark.mark(path))
    assert comment(path) == ""


class Reading:
    """The engine's side of ``watermark.read``: its job runs to the end."""

    def __init__(self, tmp_path):
        self.data_dir = tmp_path / "data"
        self.runtime, self.events, self.tasks = {}, [], {}

    def emit(self, event, data, job=None):
        assert job in (None, "job-1")
        self.events.append((event, data))

    def start_job(self, fn):
        assert inspect.iscoroutinefunction(fn)  # the server runs any other in a thread
        self.tasks["job-1"] = asyncio.ensure_future(fn("job-1"))
        return "job-1"

    def cancel(self, job):
        self.tasks[job].cancel()

    def named(self, event):
        return [d for e, d in self.events if e == event]


def read(tmp_path, path):
    ctx = Reading(tmp_path)

    async def main():
        assert await watermark.watermark_read(ctx, {"path": str(path)}) == {"job": "job-1"}
        await ctx.tasks["job-1"]

    asyncio.run(main())
    (event, data), *more = [(e, d) for e, d in ctx.events if e != "watermark.progress"]
    assert (event, more) == ("watermark.done", []), data
    pct = [d["pct"] for d in ctx.named("watermark.progress")]
    assert pct == sorted(pct) and pct[0] >= 0 and pct[-1] <= 100
    return data


@pytest.fixture
def one_speed(monkeypatch):
    monkeypatch.setattr(loudmark, "_TEMPOS", [])


def sound(path, *parts, tag=False):
    x = np.concatenate(
        [
            voice(s, seed=i) if n is None else loudmark.add(voice(s, seed=i), loudmark.SR, n)
            for i, (s, n) in enumerate(parts)
        ]
    )
    au.write_wav(path, x, loudmark.SR, tag)
    return path


def test_a_file_of_one_licence_names_it(tmp_path):
    path = sound(tmp_path / "a.wav", (30, NUMBER), tag=au.ai_tag(NUMBER))
    label = licence.label(NUMBER)
    mark = {"licence": label, "start": 0, "end": pytest.approx(30, abs=3)}
    for number in (None, 11):  # whatever licence the engine runs under
        licence.load(number)
        assert read(tmp_path, path) == {
            "found": True,
            "readable": True,
            "licence": label,
            "tag": label,
            "marks": [mark],
            "seconds": 30,
        }


def test_a_file_of_several_licences_names_each_and_none_as_its_own(tmp_path):
    path = sound(tmp_path / "a.wav", (40, NUMBER), (40, 11), tag=au.ai_tag(11))
    found = read(tmp_path, path)
    assert (found["found"], found["readable"], found["licence"]) == (True, True, None)
    assert [m["licence"] for m in found["marks"]] == [licence.label(NUMBER), licence.label(11)]


def test_a_personal_mark_is_mimvox_without_a_licence(tmp_path):
    found = read(tmp_path, sound(tmp_path / "a.wav", (30, 0)))
    assert (found["found"], found["readable"], found["licence"], found["tag"]) == (True, True, None, None)
    assert [m["licence"] for m in found["marks"]] == [None]


@pytest.mark.parametrize("number", [0, NUMBER])
def test_a_tag_without_a_mark_is_told_apart_and_proves_no_licence(tmp_path, one_speed, number):
    found = read(tmp_path, sound(tmp_path / "a.wav", (20, None), tag=au.ai_tag(number)))
    tag = licence.label(number) if number else None
    assert found == {"found": True, "readable": False, "licence": None, "tag": tag, "marks": [], "seconds": 20}


def test_the_tag_of_work_under_two_licences_names_both(tmp_path, one_speed):
    found = read(tmp_path, sound(tmp_path / "a.wav", (20, None), tag=au.ai_tag([NUMBER, 11])))
    assert (found["found"], found["licence"], found["tag"]) == (True, None, "MVX-0000011, MVX-0427193")


def test_a_file_mimvox_did_not_make(tmp_path, one_speed):
    found = read(tmp_path, sound(tmp_path / "a.wav", (20, None)))
    assert found == {"found": False, "readable": False, "licence": None, "tag": None, "marks": [], "seconds": 20}


def test_a_long_video_is_read_in_stretches(tmp_path, monkeypatch, one_speed):
    if not (media.ffmpeg_path() and media.ffprobe_path()):
        pytest.skip("needs ffmpeg")
    wav = sound(tmp_path / "a.wav", (170, None), (60, NUMBER), (90, None))
    cmd = [media.ffmpeg_path(), "-v", "error", "-f", "lavfi", "-i", "color=s=64x64:r=5", "-i", wav, "-shortest"]
    subprocess.run([*cmd, "-c:v", "mpeg4", "-c:a", "aac", "-b:a", "128k", tmp_path / "a.mp4"], check=True)
    found = read(tmp_path, tmp_path / "a.mp4")
    assert found["marks"] == [WHERE]
    assert found["seconds"] == pytest.approx(320, abs=0.1)


WHERE = {"licence": licence.label(NUMBER), "start": pytest.approx(170, abs=8), "end": pytest.approx(230, abs=8)}


@pytest.fixture
def no_length(tmp_path):
    """A WebM written to a pipe, which does not say how long it is."""
    if not (media.ffmpeg_path() and media.ffprobe_path()):
        pytest.skip("needs ffmpeg")
    wav = sound(tmp_path / "a.wav", (170, None), (60, NUMBER), (90, None))
    args = ["-nostdin", "-v", "error", "-i", wav, "-c:a", "libopus", "-b:a", "64k", "-f", "webm", "-"]
    done = subprocess.run([media.ffmpeg_path(), *args], capture_output=True, check=False)
    if done.returncode:
        pytest.skip("this ffmpeg has no Opus encoder")
    (tmp_path / "a.webm").write_bytes(done.stdout)
    return tmp_path / "a.webm"


def test_a_file_that_does_not_say_its_length_is_never_in_memory_as_a_whole(tmp_path, monkeypatch, one_speed, no_length):
    kept = []
    real = media.Stretches.read

    def stretch(self, start, length):
        out = real(self, start, length)
        kept.append(len(self._kept) / loudmark.SR)
        return out

    monkeypatch.setattr(media.Stretches, "read", stretch)
    monkeypatch.setattr(media, "decode_pcm", lambda *a, **k: 1 / 0)
    found = read(tmp_path, no_length)
    assert found["marks"] == [WHERE]
    assert found["seconds"] == pytest.approx(320, abs=0.1)
    assert len(kept) == 3 and max(kept) < 125


def test_a_stretch_is_the_same_wherever_the_reader_was_before(no_length):
    whole = media.decode_pcm(no_length, loudmark.SR)
    with media.Stretches(no_length, loudmark.SR) as sound:
        for start, length in ((0, 10), (9, 10), (9.5, 1), (300, 10), (100, 5), (318, 10), (400, 5), (0, 1)):
            at = int(start * loudmark.SR)
            expected = whole[at : at + int(length * loudmark.SR)]
            assert np.array_equal(sound.read(start, length)[:, 0], expected), start
        process = sound._proc
    assert process.returncode is not None


def test_reading_a_file_of_unknown_length_is_cancelled_while_it_is_decoded(tmp_path, monkeypatch, no_length):
    ctx = Reading(tmp_path)
    chunks = []
    real = media.Stretches._more

    def more(self):
        chunks.append(1)
        if len(chunks) == 3:
            ctx.cancelled = asyncio.run(watermark.watermark_cancel(ctx, {}))
        return real(self)

    monkeypatch.setattr(media.Stretches, "_more", more)

    async def main():
        await watermark.watermark_read(ctx, {"path": str(no_length)})
        await asyncio.wait_for(ctx.tasks["job-1"], 5)

    asyncio.run(main())
    assert ctx.cancelled == {"cancelled": True}
    assert len(chunks) == 3
    assert [e for e, _ in ctx.events] == ["watermark.error"]


def test_a_cancel_before_the_job_begins_ends_it_and_frees_the_reader(tmp_path, one_speed):
    path = sound(tmp_path / "a.wav", (20, None))
    ctx = Reading(tmp_path)

    async def main():
        await watermark.watermark_read(ctx, {"path": str(path)})
        assert await watermark.watermark_cancel(ctx, {}) == {"cancelled": True}
        await asyncio.wait_for(asyncio.gather(*ctx.tasks.values(), return_exceptions=True), 5)

    asyncio.run(main())
    assert ctx.events == [("watermark.error", {"code": "cancelled", "message": t("watermark.cancelled")})]
    assert read(tmp_path, path)["found"] is False


@pytest.mark.parametrize("closing", [False, True])
def test_a_cancel_logs_nothing(tmp_path, monkeypatch, caplog, closing):
    path = sound(tmp_path / "a.wav", (20, None))
    going = threading.Event()

    def find(listen, seconds, tick):
        going.set()
        while True:
            tick("search", 0.5)
            time.sleep(0.001)

    monkeypatch.setattr(loudmark, "find", find)
    ctx = Reading(tmp_path)

    async def main():
        await watermark.watermark_read(ctx, {"path": str(path)})
        await asyncio.to_thread(going.wait, 5)
        if closing:
            ctx.cancel("job-1")
        else:
            await watermark.watermark_cancel(ctx, {})
        await asyncio.wait_for(asyncio.gather(*ctx.tasks.values(), return_exceptions=True), 2)
        gc.collect()

    asyncio.run(main())
    assert ctx.named("watermark.error")[0]["code"] == "cancelled"
    assert caplog.records == []


def test_a_stereo_file_with_one_channel_inverted_is_read(tmp_path, one_speed):
    x = loudmark.add(voice(30), loudmark.SR, NUMBER)
    sf.write(tmp_path / "a.wav", np.stack([x, -x], 1), loudmark.SR)
    assert read(tmp_path, tmp_path / "a.wav")["licence"] == licence.label(NUMBER)


def test_reading_is_cancelled_at_once_and_one_at_a_time(tmp_path, monkeypatch):
    path = sound(tmp_path / "a.wav", (20, None))
    stopped, going = [], threading.Event()

    def find(listen, seconds, tick):
        going.set()
        try:
            while True:
                tick("search", 0.5)
                time.sleep(0.001)
        except BaseException as exc:
            stopped.append(type(exc))
            raise

    monkeypatch.setattr(loudmark, "find", find)
    monkeypatch.setattr(tts, "is_busy", lambda: True)  # a book being read does not keep it from starting
    ctx = Reading(tmp_path)

    async def main():
        await watermark.watermark_read(ctx, {"path": str(path)})
        await asyncio.to_thread(going.wait, 5)
        with pytest.raises(EngineError) as e:
            await watermark.watermark_read(ctx, {"path": str(path)})
        assert e.value.code == "busy"
        assert await watermark.watermark_cancel(ctx, {"job": "job-2"}) == {"cancelled": False}
        assert await watermark.watermark_cancel(ctx, {}) == {"cancelled": True}
        await asyncio.wait_for(asyncio.gather(*ctx.tasks.values(), return_exceptions=True), 2)
        assert await watermark.watermark_cancel(ctx, {}) == {"cancelled": False}

    asyncio.run(main())
    assert len(stopped) == 1
    assert ctx.events[-1] == ("watermark.error", {"code": "cancelled", "message": t("watermark.cancelled")})
    assert len(ctx.named("watermark.error")) == 1


@pytest.mark.parametrize("damage", ["cut off", "a hole"])
def test_a_damaged_flac_is_read_on(tmp_path, one_speed, damage):
    if not (media.ffmpeg_path() and media.ffprobe_path()):
        pytest.skip("needs ffmpeg")
    path = tmp_path / "a.flac"
    x, sr = sf.read(sound(tmp_path / "a.wav", (60, NUMBER), (140, None), (60, NUMBER)), dtype="float32")
    sf.write(path, x, sr)
    raw = bytearray(path.read_bytes())
    if damage == "cut off":
        del raw[int(len(raw) * 0.6) :]
    else:
        at = int(len(raw) * 0.4)
        raw[at : at + 5000] = bytes(5000)
    path.write_bytes(raw)
    found = read(tmp_path, path)
    assert found["licence"] == licence.label(NUMBER)
    assert found["marks"][0]["start"] == pytest.approx(0, abs=8)
    if damage == "a hole":
        assert found["marks"][-1]["end"] == pytest.approx(260, abs=8)


@pytest.mark.parametrize("ext", ["wav", "flac"])
def test_a_file_deleted_while_it_is_read_is_gone(tmp_path, ext):
    path = tmp_path / f"a.{ext}"
    sf.write(path, voice(10), loudmark.SR)
    with media.Stretches(path, loudmark.SR) as stretches:
        assert len(stretches.read(0, 5)) == 5 * loudmark.SR
        path.unlink()
        with pytest.raises(EngineError) as e:
            stretches.read(5, 5)
    assert e.value.code == "not_found"


def test_a_file_that_cannot_be_read_is_an_error(tmp_path):
    with pytest.raises(EngineError) as e:
        asyncio.run(watermark.watermark_read(Reading(tmp_path), {"path": str(tmp_path / "gone.wav")}))
    assert e.value.code == "not_found"
    (tmp_path / "broken.wav").write_bytes(b"no")
    ctx = Reading(tmp_path)

    async def main():
        await watermark.watermark_read(ctx, {"path": str(tmp_path / "broken.wav")})
        await ctx.tasks["job-1"]

    asyncio.run(main())
    assert ctx.named("watermark.error")[0]["code"] in ("bad_request", "not_ready")


def test_a_failure_while_reading_is_the_jobs_error(tmp_path, monkeypatch):
    monkeypatch.setattr(loudmark, "find", lambda *a: 1 / 0)
    with pytest.raises(AssertionError, match="could not be checked"):
        read(tmp_path, sound(tmp_path / "a.wav", (1, None)))


@pytest.mark.parametrize("converted", [False, True])
def test_a_dub_is_marked_after_its_last_change(tmp_path, monkeypatch, real_mark, converted):
    class Long(Backend):
        async def synthesize(self, text, lang, ref, params):
            sf.write(params.out_path, voice(22, 24000), 24000)
            return params.out_path

    class Rvc:
        async def convert(self, src, dst, *args, **kwargs):
            sf.write(dst, *sf.read(src))

    monkeypatch.setattr(render, "_trim_clip", lambda y, sr: y)
    monkeypatch.setattr(
        media, "time_stretch", lambda y, sr, rate: (resample_poly(y, 100, round(100 * rate)).astype(np.float32), "fake")
    )
    licence.load(NUMBER)
    segs = [{"start": 0.0, "end": 20.0, "text": "One long line."}]
    args = (Rvc() if converted else None, "", "", 0.0, tmp_path, lambda *a, **k: None)
    track, stats = asyncio.run(render.respeak(segs, 20.0, "ref.wav", 0.8, "best", *args, backend=Long("omnivoice")))
    assert stats["stretched"] == 1
    found = loudmark.read(au.resample(track, render.SR, loudmark.SR))
    assert found.number == NUMBER and found.sure()


def test_converted_speech_is_marked_but_quiet_chunks_stay_as_they_were(tmp_path, marked):
    class Rvc:
        async def convert(self, src, dst, *args, **kwargs):
            sf.write(dst, sf.read(src)[0], render.SR)

    clip = render.trained_converter(Rvc(), "", "", 0.0)
    source = np.zeros(render.SR, np.float32)
    source[: render.SR // 2] = 0.2
    asyncio.run(render.convert(source, tmp_path, clip, lambda *a, **k: None))
    assert [p.name for p in marked] == ["c0_out.wav"]
    asyncio.run(render.convert(np.zeros(render.SR, np.float32), tmp_path, clip, lambda *a, **k: None))
    assert len(marked) == 1


class FakeFfmpeg:
    def __init__(self):
        self.cmds = []

    def __call__(self, cmd, timeout=3600.0, data=None):
        self.cmds.append(cmd)
        Path(cmd[-1]).write_bytes(b"x")
        return subprocess.CompletedProcess(cmd, 0, b"", b"")


@pytest.fixture
def ffmpeg(monkeypatch):
    fake = FakeFfmpeg()
    monkeypatch.setattr(media, "_run", fake)
    monkeypatch.setattr(media, "ffmpeg_path", lambda: Path("ffmpeg"))
    monkeypatch.setattr(media, "ffprobe_path", lambda: None)
    monkeypatch.setattr(media, "_ffmpeg_lists", lambda: (set(), set(), {"libmp3lame"}, "8"))
    return fake


def tag_in(cmd):
    return any(a == "-metadata" and b == f"comment={au.AI_TAG}" for a, b in itertools.pairwise(cmd))


def test_an_export_carries_the_tag_only_when_its_source_is_generated_speech(tmp_path, ffmpeg):
    tone = np.full(4410, 0.1, np.float32)
    made, recorded, own = tmp_path / "made.wav", tmp_path / "recorded.wav", tmp_path / "own.wav"
    au.write_wav(made, tone, ai_generated=True)
    au.write_wav(recorded, tone)
    au.write_wav(own, tone)
    results.record({"path": recorded, "format": "wav"}, {"kind": "speak", "ai_generated": True})
    for src in (made, recorded, own):
        media.export(src, "mp3")
    assert [tag_in(c) for c in ffmpeg.cmds] == [True, True, False]
    assert all(c[c.index("-map_metadata") + 1] == "-1" for c in ffmpeg.cmds)
    media.export(own, "mp3", tmp_path / "forced.mp3", ai_generated=True)
    assert tag_in(ffmpeg.cmds[-1])


def test_a_saved_result_is_tagged_unless_it_is_the_users_own_sound(tmp_path, ffmpeg):
    data = config.DataDir(tmp_path / "data")
    tone = np.full(4410, 0.1, np.float32)
    wav = media.save_result(data, tone, au.OUT_SR, "", "wav")
    assert comment(wav["path"]) == au.AI_TAG
    mp3 = media.save_result(data, tone, au.OUT_SR, "", "mp3")
    assert comment(mp3["path_play"]) == au.AI_TAG and tag_in(ffmpeg.cmds[-1])
    own = media.save_result(data, tone, au.OUT_SR, "redub_", "mp3", ai_generated=False)
    assert comment(own["path_play"]) == "" and not tag_in(ffmpeg.cmds[-1])


def test_without_ffmpeg_an_export_of_generated_speech_keeps_the_tag(tmp_path, monkeypatch):
    monkeypatch.setattr(media, "ffmpeg_path", lambda: None)
    monkeypatch.setattr(media, "ffprobe_path", lambda: None)
    src = tmp_path / "made.wav"
    au.write_wav(src, np.full(4410, 0.1, np.float32), ai_generated=True)
    out = media.export(src, "flac")
    assert comment(out["path"]) == au.AI_TAG


def test_video_commands_carry_the_tag_only_for_generated_speech(tmp_path):
    for flag in (True, False):
        remux = videoexport.remux_command("ffmpeg", tmp_path / "v.mp4", tmp_path / "o.mkv", "mkv", flag)
        assert tag_in(remux) is flag
        show = videoexport.slideshow_command(
            "ffmpeg",
            tmp_path / "l",
            tmp_path / "a.wav",
            tmp_path / "o.mp4",
            "mp4",
            videoexport._X264,
            None,
            1.0,
            None,
            flag,
        )
        assert tag_in(show) is flag
    attempt = video._Attempt(None, True, None)
    mux = video.mux_command("ffmpeg", "v.mp4", "a.wav", tmp_path / "o.mp4", "mp4", ("aac", []), 0.0, None, attempt)
    assert tag_in(mux)
