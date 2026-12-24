"""The system fails at a path in the middle of real work: the person reads a sentence, and nothing half done looks
finished or replaces what was there."""

import asyncio
import contextlib
import errno
import io
import json
import os
import shutil
import signal
import subprocess
import sys

import numpy as np
import pytest
import soundfile as sf
from factories import disk_fills, h264_encoder
from mimvox_engine import audio_util as au
from mimvox_engine import config, media, results, server, videoexport, voices  # noqa: F401 - register their methods
from mimvox_engine.i18n import t
from mimvox_engine.registry import failure
from mimvox_engine.worker_kit import Worker, write_audio
from mimvox_engine.workerproc import WorkerError

if sys.platform != "win32":
    import resource

SR = 44100
posix = pytest.mark.skipif(sys.platform == "win32", reason="a file size limit of the process")
windows = pytest.mark.skipif(sys.platform != "win32", reason="Windows locks a file another program has open")
read_only = pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="POSIX permissions, not root")
needs_ffmpeg = pytest.mark.skipif(media.ffmpeg_path() is None, reason="needs ffmpeg")
needs_x264 = pytest.mark.skipif(h264_encoder() is None, reason="needs ffmpeg with an H.264 encoder and aac")


def tone(seconds=1.0):
    return (0.3 * np.sin(np.linspace(0, 440 * 2 * np.pi * seconds, int(SR * seconds)))).astype(np.float32)


@pytest.fixture
def data(tmp_path):
    folder = config.DataDir(tmp_path / "data")
    folder.ensure()
    return folder


def talk(root, method, params=None):
    """The answer to one request through the engine's dispatcher, and the events of the job it started."""

    async def run():
        out = io.BytesIO()
        srv = server.Server(out, {}, root)
        srv.on_line(json.dumps({"id": "1", "method": method, "params": params or {}}).encode())
        await asyncio.gather(*list(srv._requests))
        for _ in range(3):
            await asyncio.sleep(0)
        await asyncio.gather(*list(srv._jobs.values()))
        await srv.flush()
        said = [json.loads(line) for line in out.getvalue().decode().splitlines()]
        return next(m for m in said if m.get("id") == "1"), [m for m in said if "event" in m]

    return asyncio.run(run())


def refused(answer):
    error = answer["error"]
    assert "Traceback" not in json.dumps(error)
    return error["message"]


def past(size):
    """Writes past ``size`` bytes fail as they do on a full disk; the system's signal for them is not sent."""
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (size, resource.getrlimit(resource.RLIMIT_FSIZE)[1]))


@contextlib.contextmanager
def file_limit(size):
    """:func:`past` in this process while the block runs."""
    limit = resource.getrlimit(resource.RLIMIT_FSIZE)
    previous = signal.getsignal(signal.SIGXFSZ)
    past(size)
    try:
        yield
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, limit)
        signal.signal(signal.SIGXFSZ, previous)


def no_room(monkeypatch, path):
    """``shutil.disk_usage`` as a full disk answers it."""
    full = shutil.disk_usage(path)._replace(free=0)
    monkeypatch.setattr(shutil, "disk_usage", lambda _path: full)


@posix
def test_a_result_the_full_disk_cuts_short_is_not_left_as_a_result(data, monkeypatch):
    no_room(monkeypatch, data.root)
    with file_limit(16_000), pytest.raises(OSError, match=f"Errno {errno.ENOSPC}") as cut:
        media.save_result(data, tone(), SR, "", "wav")
    assert failure(cut.value, t("tts.failed"))["message"] == t("path.disk_full")
    assert list(data.outputs.iterdir()) == []
    assert results.list_results(data, None, 50, None)["results"] == []


@read_only
def test_a_read_only_data_folder_refuses_the_result_and_keeps_the_others(data):
    kept = data.outputs / "earlier.wav"
    au.write_wav(kept, tone(), SR)
    data.outputs.chmod(0o555)
    try:
        with pytest.raises(PermissionError) as refusal:
            media.save_result(data, tone(), SR, "", "wav")
        assert failure(refusal.value, t("tts.failed"))["message"] == t("path.denied")
        message = refused(talk(data.root, "outputs.delete", {"path": str(kept)})[0])
    finally:
        data.outputs.chmod(0o755)
    assert message == t("media.delete_failed")
    assert [p.name for p in data.outputs.iterdir()] == ["earlier.wav"]


@read_only
def test_saving_into_a_read_only_folder_is_refused_before_the_work(data, tmp_path):
    src = data.outputs / "take.wav"
    au.write_wav(src, tone(), SR)
    folder = tmp_path / "locked"
    folder.mkdir()
    folder.chmod(0o555)
    try:
        answer, _ = talk(
            data.root, "audio.export", {"path": str(src), "format": "flac", "dest": str(folder / "a.flac")}
        )
    finally:
        folder.chmod(0o755)
    assert refused(answer) == t("path.denied")
    assert list(folder.iterdir()) == []


@posix
@needs_ffmpeg
def test_an_export_the_full_disk_cuts_short_keeps_the_earlier_file(data, tmp_path, monkeypatch):
    src = data.outputs / "take.wav"
    au.write_wav(src, tone(3.0), SR)
    dest = tmp_path / "take.flac"
    dest.write_bytes(b"the export from yesterday")
    real = subprocess.run

    def run(cmd, **kwargs):
        if any(".part-" in str(arg) for arg in cmd):
            kwargs["preexec_fn"] = lambda: past(4096)
        return real(cmd, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)
    answer, _ = talk(data.root, "audio.export", {"path": str(src), "format": "flac", "dest": str(dest)})
    assert refused(answer) == t("media.save_failed", format="FLAC")
    assert dest.read_bytes() == b"the export from yesterday"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["data", "take.flac"]


def test_subtitles_the_full_disk_cuts_short_leave_no_part_file(data, tmp_path, monkeypatch):
    dest = tmp_path / "talk.srt"
    disk_fills(monkeypatch, ".part-")
    segments = [{"start": 0.0, "end": 1.5, "text": "Hello there."}, {"start": 2.0, "end": 3.0, "text": "Bye."}]
    answer, _ = talk(data.root, "subtitles.export", {"format": "srt", "dest": str(dest), "segments": segments})
    assert refused(answer) == t("path.disk_full")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["data"]


FFMPEG_FULL = b"[out#0/wav @ 0x5c99] Error closing file: No space left on device\n"


@needs_ffmpeg
def test_an_export_ffmpeg_finds_no_room_for_says_the_disk_is_full(data, tmp_path, monkeypatch):
    src = data.outputs / "take.wav"
    au.write_wav(src, tone(), SR)
    real = media._run

    def run(cmd, *args, **kwargs):
        if any(".part-" in str(arg) for arg in cmd):
            cmd[-1].write_bytes(b"half")
            return subprocess.CompletedProcess(cmd, 1, b"", FFMPEG_FULL)
        return real(cmd, *args, **kwargs)

    monkeypatch.setattr(media, "_run", run)
    answer, _ = talk(data.root, "audio.export", {"path": str(src), "format": "wav", "dest": str(tmp_path / "a.wav")})
    assert refused(answer) == t("path.disk_full")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["data"]


def test_a_video_ffmpeg_finds_no_room_for_says_the_disk_is_full(tmp_path, monkeypatch):
    tried = []

    async def ffmpeg(cmd, total_s, on_pct):
        tried.append(cmd)
        return 1, FFMPEG_FULL

    monkeypatch.setattr(videoexport, "_ffmpeg", ffmpeg)
    pictures = [("h264_nvenc", []), ("libx264", [])]
    write = videoexport._write(
        lambda picture: [picture[0]], pictures, tmp_path / "a.part", tmp_path / "a.mp4", 1.0, print
    )
    with pytest.raises(OSError, match=os.strerror(errno.ENOSPC)) as cut:
        asyncio.run(write)
    assert failure(cut.value, t("video.failed"))["message"] == t("path.disk_full")
    assert len(tried) == 1


def test_speech_a_worker_finds_no_room_for_says_the_disk_is_full_and_leaves_no_file(tmp_path, monkeypatch):
    out = tmp_path / "s0_tts.wav"

    class Writer:
        @staticmethod
        def write(path, *_args, **_kwargs):
            path.write_bytes(b"")
            raise sf.LibsndfileError(0, "Error opening: System error.")

    def synth(req):
        write_audio(Writer, out, tone(), SR, subtype="PCM_16")

    no_room(monkeypatch, tmp_path)
    sent = io.StringIO()
    Worker("omnivoice", io.StringIO(), sent, {"synth": synth})._run_op({"id": 1, "op": "synth"})
    reply = json.loads(sent.getvalue())
    error = WorkerError(reply["code"], reply["error"], reason=reply.get("reason"))
    assert error.engine_error(t("backends.could_not_speak", model="OmniVoice")).message == t("path.disk_full")
    assert failure(error, t("tts.failed"))["message"] == t("path.disk_full")
    assert not out.exists()


def test_a_result_deleted_after_it_was_picked(data, tmp_path):
    src = data.outputs / "take.wav"
    au.write_wav(src, tone(), SR)
    src.unlink()
    answer, _ = talk(data.root, "audio.export", {"path": str(src), "format": "flac", "dest": str(tmp_path / "a.flac")})
    assert answer["error"]["code"] == "not_found"
    assert refused(answer) == t("media.file_gone")


@needs_x264
def test_a_sound_deleted_while_its_video_is_made(data, tmp_path, monkeypatch):
    src = tmp_path / "take.wav"
    sf.write(src, tone(), SR)
    dest = tmp_path / "take.mp4"
    real = subprocess.Popen

    def popen(cmd, *args, **kwargs):
        if "-progress" in cmd:
            src.unlink()
        return real(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", popen)
    answer, events = talk(data.root, "video.export", {"path": str(src), "format": "mp4", "dest": str(dest)})
    assert "job" in answer["result"]
    assert [e["event"] for e in events if e["event"].startswith("video.") and e["event"] != "video.progress"] == [
        "video.error"
    ]
    assert events[-1]["data"]["message"] == t("video.write_failed")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["data"]


@needs_x264
def test_the_data_folder_gone_while_a_video_is_made_and_at_the_next_request(data, tmp_path, monkeypatch):
    src = tmp_path / "take.wav"
    sf.write(src, tone(), SR)
    dest = tmp_path / "take.mp4"
    real = subprocess.Popen

    def popen(cmd, *args, **kwargs):
        if "-progress" in cmd:
            shutil.rmtree(data.root)
        return real(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", popen)
    _, events = talk(data.root, "video.export", {"path": str(src), "format": "mp4", "dest": str(dest)})
    assert events[-1]["event"] == "video.error"
    assert "Traceback" not in json.dumps(events[-1])
    assert not dest.exists()
    assert not data.root.exists()
    for method in ("voices.list", "outputs.list"):
        answer, _ = talk(data.root, method)
        assert answer["error"]["code"] == "not_ready"
        assert refused(answer) == t("path.data_folder")
    assert not data.root.exists()


def a_voice(data, name="anna"):
    folder = data.voice(name)
    (folder / "dataset").mkdir(parents=True)
    (folder / "voice.json").write_text(json.dumps({"id": name, "name": "Anna"}), encoding="utf-8")
    au.write_wav(folder / "reference.wav", tone(), SR)
    au.write_wav(folder / "dataset" / "part1.wav", tone(), SR)
    return folder


@read_only
def test_a_voice_the_system_will_not_let_go_is_told_and_goes_on_the_next_try(data):
    folder = a_voice(data)
    (folder / "dataset").chmod(0o555)
    try:
        answer, _ = talk(data.root, "voices.delete", {"id": "anna"})
    finally:
        (folder / "dataset").chmod(0o755)
    assert refused(answer) == t("path.denied")
    assert talk(data.root, "voices.delete", {"id": "anna"})[0] == {"id": "1", "result": {}}
    assert not folder.exists()


@windows
def test_a_voice_file_another_program_holds_is_told_and_goes_on_the_next_try(data):
    folder = a_voice(data)
    with (folder / "reference.wav").open("rb"):
        answer, _ = talk(data.root, "voices.delete", {"id": "anna"})
    assert refused(answer) == t("path.denied")
    assert talk(data.root, "voices.delete", {"id": "anna"})[0] == {"id": "1", "result": {}}
    assert not folder.exists()


@windows
def test_a_result_another_program_holds_is_kept_with_a_sentence(data):
    held = data.outputs / "take.wav"
    au.write_wav(held, tone(), SR)
    with held.open("rb"):
        answer, _ = talk(data.root, "outputs.delete", {"path": str(held)})
    assert refused(answer) == t("media.delete_failed")
    assert held.is_file()


@windows
def test_an_export_over_a_file_another_program_holds_keeps_that_file(data, tmp_path, monkeypatch):
    monkeypatch.setattr(media, "ffmpeg_path", lambda: None)
    src = data.outputs / "take.wav"
    au.write_wav(src, tone(), SR)
    dest = tmp_path / "take.flac"
    dest.write_bytes(b"the export from yesterday")
    with dest.open("rb"):
        answer, _ = talk(data.root, "audio.export", {"path": str(src), "format": "flac", "dest": str(dest)})
    assert refused(answer) == t("path.denied")
    assert dest.read_bytes() == b"the export from yesterday"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["data", "take.flac"]
