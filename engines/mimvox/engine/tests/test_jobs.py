import asyncio
import contextlib
import inspect
import io
import json
import os
import subprocess
import sys
import threading
import time
import types
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from mimvox_engine import aio, book, config, i18n, server, speech, tts, videoexport, watermark
from mimvox_engine.dataset import media_ref
from mimvox_engine.redub import handlers as redub
from mimvox_engine.registry import EngineError
from mimvox_engine.training import handlers as training
from test_book import Backend, make, voice

TABLE = json.loads((Path(__file__).parents[2] / "crates/api/openapi/methods.json").read_text(encoding="utf-8"))
ON_THE_WAY = {"tts.chunk", "book.chapter", "voice.warm"}


class Engine(server.Server):
    def __init__(self, root):
        self.lines = io.BytesIO()
        super().__init__(self.lines, {}, root)
        self.at_work = asyncio.Event()

    async def block(self, *_args, **_kwargs):
        self.at_work.set()
        await asyncio.Event().wait()

    async def end(self):
        if self._jobs:
            await asyncio.wait(list(self._jobs.values()), timeout=10)
        return [(e["event"], e["data"]) for e in await self.said() if e.get("job") and ends(e["event"])]

    async def said(self):
        await self.flush()
        said = [json.loads(line) for line in self.lines.getvalue().decode().splitlines()]
        json.dumps(said, ensure_ascii=False).encode()  # the app's parser refuses half of a surrogate pair, escaped too
        return said


def ends(event):
    return event not in ON_THE_WAY and not event.endswith("progress")


def codes(ended):
    return [(event, data.get("code")) for event, data in ended]


@pytest.fixture
def root(tmp_path):
    config.DataDir(tmp_path / "data").ensure()
    return tmp_path / "data"


@pytest.fixture(autouse=True)
def idle(monkeypatch):
    monkeypatch.setattr(tts, "_ACTIVE", [None])
    monkeypatch.setattr(tts, "_HOLDER", [None])
    monkeypatch.setattr(book, "_CASTING", [None])
    monkeypatch.setattr(training, "_active", None)
    for module, name in ((book, "_RUNNING"), (book, "_STOP"), (videoexport, "_running"), (watermark, "_running")):
        monkeypatch.setattr(module, name, type(getattr(module, name))())


async def nothing(*_args, **_kwargs):
    return None


def tts_generate(srv, monkeypatch):
    backend = Backend()
    backend.synthesize = srv.block
    segs = [types.SimpleNamespace(text="Hello.", speed=None, style=None, pause=0)]
    data = config.data_dir(srv)

    def body(job):
        return tts._generate(srv, job, data, backend, "en", "", segs, 0.8, "fast", "", "", 0.0, None, 1.0, "wav")

    return tts.start_exclusive(srv, body)


def book_start(srv, monkeypatch):
    backend = Backend()
    backend.synthesize = srv.block
    data = config.data_dir(srv)
    return book._start(srv, data, make(data), {"narrator": voice(backend)})


def book_cast(srv, monkeypatch):
    monkeypatch.setattr(book, "_search", srv.block)
    data = config.data_dir(srv)
    return tts.start_exclusive(srv, lambda j: book._cast_job(srv, j, data, [], [], {}, "key", False))


def redub_job(srv, monkeypatch):
    return redub._reg_job(srv, srv.block)


def redub_subtitles(srv, monkeypatch):
    return redub._reg_job(srv, srv.block, speech_job=True, exclusive=False)


def train_start(srv, monkeypatch):
    monkeypatch.setattr(training, "_train", srv.block)
    monkeypatch.setattr(training, "_active", "v")

    async def body(job):
        gpu = contextlib.AsyncExitStack()
        await training._job(srv, job, training._Run(), "v", Path(srv.data_dir), 1, 1.0, gpu, None)

    return srv.start_job(body)


def video_export(srv, monkeypatch):
    monkeypatch.setattr(videoexport, "make", srv.block)
    req = types.SimpleNamespace(dest=Path(srv.data_dir) / "a.mp4", fmt="mp4", position=None)
    job = srv.start_job(_async(lambda j: videoexport._run(srv, j, req)))
    videoexport._running.add(job)
    return job


async def watermark_read(srv, monkeypatch):
    def find(_sound, _seconds, tick):
        aio.call_soon(srv.at_work.set)
        for _ in range(10_000):
            tick("read", 0.5)
            time.sleep(0.001)

    monkeypatch.setattr(watermark.loudmark, "find", find)
    path = Path(srv.data_dir) / "a.wav"
    sf.write(path, np.zeros(48_000, np.float32), 48_000)
    return (await watermark.watermark_read(srv, {"path": str(path)}))["job"]


def reference_from_media(srv, monkeypatch):
    monkeypatch.setattr(media_ref, "_clean", srv.block)
    vdir = Path(srv.data_dir) / "voices" / "v"
    vdir.mkdir(parents=True)
    return srv.start_job(_async(lambda j: media_ref._job(srv, j, "v", vdir, [Path("a.wav")], None, False)))


def _async(fn):
    async def body(job):
        await fn(job)

    return body


JOBS = {
    "tts.generate": (tts_generate, "tts.error"),
    "book.start": (book_start, "book.paused"),
    "book.resume": (book_start, "book.paused"),
    "book.cast": (book_cast, "book.cast_error"),
    "redub.transcribe": (redub_job, "redub.error"),
    "redub.dub": (redub_job, "redub.error"),
    "redub.render": (redub_subtitles, "redub.error"),
    "train.start": (train_start, "train.error"),
    "train.resume": (train_start, "train.error"),
    "video.export": (video_export, "video.error"),
    "watermark.read": (watermark_read, "watermark.error"),
    "voices.reference_from_media": (reference_from_media, "voices.media.error"),
}


def test_every_kind_of_job_is_tested_here():
    starts = {m["name"] for m in TABLE["methods"] if m.get("job")}
    assert starts - {"train.pause"} == set(JOBS)  # train.pause names a job that runs


@pytest.mark.parametrize("cancels", ["at once", "at work", "twice"])
@pytest.mark.parametrize("method", JOBS)
def test_a_cancelled_job_says_so_once(root, monkeypatch, method, cancels):
    start, event = JOBS[method]
    monkeypatch.setattr(speech, "yield_gpu", nothing)

    async def run():
        srv = Engine(root)
        job = start(srv, monkeypatch)
        if inspect.isawaitable(job):
            job = await job
        if cancels != "at once":
            await asyncio.wait_for(srv.at_work.wait(), 10)
        srv.cancel(job)  # what tts.cancel, redub.cancel, train.cancel and voices.media_cancel do with any job id
        if cancels == "twice":
            await asyncio.sleep(0)
            srv.cancel(job)
        return await srv.end()

    ended = asyncio.run(run())
    assert [e for e, _ in ended] == [event]
    assert event == "book.paused" or ended[0][1]["code"] == "cancelled"
    assert not tts.is_busy() and training._active is None
    assert not (book._RUNNING or book._STOP or videoexport._running or watermark._running)


@pytest.mark.parametrize("at_work", [False, True], ids=["at once", "at work"])
@pytest.mark.parametrize(
    ("ask", "event", "status"),
    [
        (None, "book.paused", "paused"),
        (book.book_pause, "book.paused", "paused"),
        (book.book_cancel, "book.error", "cancelled"),
    ],
    ids=["by job id", "pause", "cancel"],
)
def test_a_stopped_book_can_be_continued(root, monkeypatch, at_work, ask, event, status):
    data = config.DataDir(root)
    monkeypatch.setattr(book, "QUALITY_CHECKS", False)

    async def stop():
        srv = Engine(root)
        job = book_start(srv, monkeypatch)
        (bid,) = book._RUNNING
        if at_work:
            await srv.at_work.wait()
        await (ask(srv, {"id": bid}) if ask else tts.tts_cancel(srv, {"job": job}))
        return bid, await srv.end()

    async def go_on(bid):
        srv = Engine(root)
        book._start(srv, data, bid, {"narrator": voice()})
        return await srv.end()

    bid, ended = asyncio.run(stop())
    assert [e for e, _ in ended] == [event] and ended[0][1]["id"] == bid
    assert json.loads((book.book_dir(data, bid) / "state.json").read_text(encoding="utf-8"))["status"] == status
    assert [e for e, _ in asyncio.run(go_on(bid))] == ["book.done"]


def test_a_book_cancelled_while_it_pauses_is_cancelled(root, monkeypatch):
    data = config.DataDir(root)
    saving, go = threading.Event(), threading.Event()
    real = book._save_state

    def save(d, bid, state):
        if state["status"] == "paused":
            saving.set()
            go.wait(10)
        real(d, bid, state)

    monkeypatch.setattr(book, "_save_state", save)

    async def run():
        srv = Engine(root)
        book_start(srv, monkeypatch)
        (bid,) = book._RUNNING
        await srv.at_work.wait()
        await book.book_pause(srv, {"id": bid})
        await aio.run_io(saving.wait, 10)
        await book.book_cancel(srv, {"id": bid})
        go.set()
        return bid, await srv.end()

    bid, ended = asyncio.run(run())
    assert codes(ended) == [("book.error", "cancelled")]
    assert book._load(data, bid)[1]["status"] == "cancelled"


def test_a_book_the_closing_engine_stops_stays_recorded_as_running(root, monkeypatch):
    async def run():
        srv = Engine(root)
        job = book_start(srv, monkeypatch)
        (bid,) = book._RUNNING
        await srv.at_work.wait()
        srv._closing = True
        monkeypatch.setattr(aio, "_closing", [True])
        srv.cancel(job)
        return bid, await srv.end()

    bid, ended = asyncio.run(run())
    assert ended == []
    assert book._load(config.DataDir(root), bid)[1]["status"] == "running"


def test_media_cancelled_while_the_voice_warms_is_done(root, monkeypatch):
    """The reference is in place by then."""
    monkeypatch.setattr(media_ref, "_install", lambda *_args: {"start_s": 0.0})
    monkeypatch.setattr(media_ref, "_write_pool", lambda *_args: None)

    async def clean(*_args):
        flags = {"truncated": False, "music_removed": False}
        return {"y": np.zeros(10), "rate": 0, "windows": [], "clip_pen": 0, **flags}

    async def run():
        srv = Engine(root)
        job = reference_from_media(srv, monkeypatch)
        monkeypatch.setattr(media_ref, "_clean", clean)
        monkeypatch.setattr(tts, "voices_warm", srv.block)
        await asyncio.wait_for(srv.at_work.wait(), 10)
        srv.cancel(job)
        return await srv.end()

    ((event, data),) = asyncio.run(run())
    assert event == "voices.media.done" and data["applied"] is True and data["warming"] is False


def told(root, body, cancel_after=None, closing=False):
    """The end events of one job, cancelled after so many turns of the loop."""

    async def run():
        srv = Engine(root)
        srv._closing = closing
        job = srv.start_job(body(srv))
        if cancel_after is not None:
            for _ in range(cancel_after):
                await asyncio.sleep(0)
            srv.cancel(job)
        return await srv.end()

    return codes(asyncio.run(run()))


def test_the_engine_speaks_for_a_job_that_says_nothing(root):
    def waits(_srv):
        return _async(lambda _job: asyncio.Event().wait())

    def returns(_srv):
        return _async(nothing)

    def fails(_srv):
        return _async(lambda _job: aio.run_io(int, "x"))

    for after in range(3):
        assert told(root, waits, after) == [("job.error", "cancelled")]
    assert told(root, waits, 2, closing=True) == []
    assert told(root, returns) == [("job.error", "internal")]
    assert told(root, returns, closing=True) == []
    assert told(root, fails) == [("job.error", "internal")]


def test_a_cancelled_job_of_any_kind_is_told_in_neutral_words(root):
    async def run():
        srv = Engine(root)
        job = srv.start_job(_async(lambda _job: asyncio.Event().wait()))
        await asyncio.sleep(0)
        srv.cancel(job)
        return await srv.end()

    assert asyncio.run(run()) == [("job.error", {"code": "cancelled", "message": i18n.t("errors.task_cancelled")})]
    for code in i18n.LANGUAGES:
        said = i18n._table(code)
        assert said["errors.task_cancelled"] not in ("", said["tts.cancelled"]), code


STARTS = """
from mimvox_engine import server
from mimvox_engine.registry import EngineError
server._data_folder = lambda text: EngineError("not_ready", "No folder caf\\udce9.", reason="path.missing")
server.memguard.enter_scope = server.memguard.setup = lambda: None
server.main(["serve", "--runtime", "r.toml", "--data-dir", "d"])
"""


def test_a_start_that_fails_is_told_whatever_the_folder_is_called():
    env = {**os.environ, "PYTHONPATH": str(Path(server.__file__).parents[1])}
    command = [sys.executable, "-c", STARTS]
    done = subprocess.run(command, check=False, capture_output=True, stdin=subprocess.DEVNULL, env=env)
    failed = {"reason": "path.missing", "message": "No folder caf?."}
    assert done.returncode == 1
    assert json.loads(done.stdout) == {"event": "failed", "job": None, "data": failed}, done.stderr.decode()


def test_a_job_that_said_it_ended_is_left_to_tidy_up(root):
    tidied = []

    def tidies(srv):
        async def body(job):
            srv.emit("x.done", {}, job=job)
            await asyncio.sleep(0.01)
            tidied.append(job)
            raise EngineError("internal", "late")

        return body

    assert told(root, tidies, 3) == [("x.done", None)] and tidied == ["job-1"]


def test_only_the_first_end_is_sent(root):
    def twice(srv):
        async def body(job):
            await aio.run_io(srv.emit, "train.paused", {}, job)
            srv.emit("train.error", {"code": "cancelled"}, job=job)

        return body

    assert told(root, twice) == [("train.paused", None)]


def raises(exc):
    def start(_srv):
        async def body(_job):
            raise exc

        return body

    return start


@pytest.mark.parametrize(
    "exc",
    [
        FileNotFoundError("/tmp/\udce9"),
        ValueError("bad \udce9 name"),
        EngineError("internal", "bad \udce9 name"),
        EngineError("internal", "Stopped.", {1}),
    ],
    ids=["a file name", "a value", "a sentence", "no text"],
)
def test_a_failure_is_told_whatever_its_text(root, exc):
    assert told(root, raises(exc)) == [("job.error", "internal")]


def test_an_end_event_keeps_what_utf_8_can_hold(root):
    async def run():
        srv = Engine(root)

        async def body(job):
            srv.emit("x.done", {"path": "/tmp/caf\udce9 café"}, job=job)

        srv.start_job(body)
        return await srv.end()

    assert asyncio.run(run()) == [("x.done", {"path": "/tmp/caf? café"})]


def test_a_job_whose_last_event_cannot_be_written_still_ends(root):
    def reports(srv):
        async def body(job):
            try:
                srv.emit("x.done", {"value": {1}}, job=job)
            except TypeError:
                srv.emit("x.error", {"code": "internal"}, job=job)

        return body

    def gives_up(srv):
        async def body(job):
            srv.emit("x.done", {"value": {1}}, job=job)

        return body

    assert told(root, reports) == [("x.error", "internal")]
    assert told(root, gives_up) == [("job.error", "internal")]


@pytest.mark.parametrize("value", ["\udce9", {1}], ids=["a lone surrogate", "a set"])
def test_a_second_end_is_dropped_whatever_it_holds(root, value):
    went_on = []

    def twice(srv):
        async def body(job):
            srv.emit("x.done", {}, job=job)
            srv.emit("x.error", {"value": value}, job=job)
            went_on.append(job)

        return body

    assert told(root, twice) == [("x.done", None)] and went_on == ["job-1"]


def test_a_request_is_answered_whatever_the_text(root, monkeypatch):
    def refuses(_ctx, _params):
        raise EngineError("not_found", "no \udce9", "\udce9")

    def fails(_ctx, _params):
        raise ValueError("\udce9")

    def odd(_ctx, _params):
        raise EngineError("not_found", "Gone.", {1})

    methods = {
        "refuses": refuses,
        "odd": odd,
        "fails": fails,
        "text": lambda _ctx, _params: {"name": "caf\udce9"},
        "no text": lambda _ctx, _params: {"name": {1}},
    }
    monkeypatch.setattr(server, "handlers", lambda: methods)

    async def run():
        srv = Engine(root)
        for name in methods:
            srv.on_line(json.dumps({"id": name, "method": name}).encode())
        await asyncio.wait_for(asyncio.gather(*srv._requests, return_exceptions=True), 10)
        return {m["id"]: m for m in await srv.said()}

    got = asyncio.run(run())
    assert got["text"]["result"] == {"name": "caf?"}
    codes = {name: got[name]["error"]["code"] for name in ("refuses", "odd", "fails", "no text") if name in got}
    assert codes == {"refuses": "not_found", "odd": "internal", "fails": "bad_request", "no text": "internal"}


def test_the_engine_knows_the_events_that_end_a_job():
    for event in TABLE["events"]:
        if event.get("job"):
            assert server.ends_job(event["name"]) == ends(event["name"]), event["name"]
