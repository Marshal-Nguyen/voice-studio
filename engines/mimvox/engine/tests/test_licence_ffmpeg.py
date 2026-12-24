import asyncio
import json
import subprocess

import numpy as np
import pytest
from factories import h264_encoder
from mimvox_engine import audio_util as au
from mimvox_engine import licence, media, videoexport

LABEL = "AI-generated with Mimvox, licence MVX-0427193"
TONE = np.full(24000, 0.1, np.float32)


def real_ffmpeg():
    return media.ffmpeg_path() is not None and media.ffprobe_path() is not None


needs_ffmpeg = pytest.mark.skipif(not real_ffmpeg(), reason="needs ffmpeg and ffprobe")


def made(path, number):
    licence.load(number)
    au.write_wav(path, TONE, ai_generated=True)
    licence.load(None)
    return path


def ff(*args):
    subprocess.run([str(media.ffmpeg_path()), "-v", "error", "-y", *map(str, args)], check=True)


class Ctx:
    def __init__(self, tmp_path):
        self.data_dir = str(tmp_path / "data")
        self.runtime = {}
        self.events, self.jobs = [], {}

    def emit(self, event, data, job=None):
        self.events.append((event, data))

    def start_job(self, fn):
        self.jobs["j"] = fn
        return "j"


def export_video(tmp_path, dest, **params):
    ctx = Ctx(tmp_path)
    asyncio.run(videoexport.video_export(ctx, {"dest": str(dest), "format": "mp4", **params}))
    asyncio.run(ctx.jobs["j"]("j"))
    assert ctx.events[-1][0] == "video.done", ctx.events[-1]
    return ctx.events[-1][1]


def tags(path):
    return media._comments(path)


@needs_ffmpeg
def test_an_mp3_export_keeps_the_licence_with_the_real_ffmpeg(tmp_path):
    if "libmp3lame" not in media._ffmpeg_lists()[2]:
        pytest.skip("needs the MP3 encoder")
    src = made(tmp_path / "a.wav", 427193)
    out = media.export(src, "mp3", tmp_path / "a.mp3")
    assert tags(out["path"]) == [LABEL]


@needs_ffmpeg
def test_a_joined_video_names_a_licence_only_when_its_parts_share_it(tmp_path):
    if h264_encoder() is None:
        pytest.skip("needs an H.264 encoder and aac")

    def join(*numbers):
        parts = [{"path": str(made(tmp_path / f"{n}-{i}.wav", n))} for i, n in enumerate(numbers)]
        dest = tmp_path / f"{'-'.join(map(str, numbers))}.mp4"
        export_video(tmp_path, dest, parts=parts)
        return tags(dest)

    assert join(427193, 427193) == [LABEL]
    assert join(427193, None) == [au.AI_TAG]


@needs_ffmpeg
def test_a_copy_of_a_video_gets_the_tag_only_its_sidecar_knows(tmp_path):
    if h264_encoder() is None:
        pytest.skip("needs an H.264 encoder and aac")
    src = tmp_path / "v.mp4"
    ff(
        "-f",
        "lavfi",
        "-i",
        "testsrc=s=96x64:r=25:d=1",
        "-f",
        "lavfi",
        "-i",
        "sine=d=1",
        "-c:v",
        h264_encoder(),
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        src,
    )
    side = {"kind": "redub", "ai_generated": True, "licence": "MVX-0427193"}
    (tmp_path / "v.result.json").write_text(json.dumps(side), encoding="utf-8")
    data = export_video(tmp_path, tmp_path / "copy.mp4", path=str(src))
    assert data["copied"] is False
    assert tags(tmp_path / "copy.mp4") == [LABEL]
    (tmp_path / "v.result.json").unlink()
    assert export_video(tmp_path, tmp_path / "plain.mp4", path=str(src))["copied"] is True
