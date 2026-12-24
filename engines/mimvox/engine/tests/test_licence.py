import asyncio
import json
import re
import types
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from mimvox_engine import audio_util as au
from mimvox_engine import book, config, licence, media, results, videoexport, voices
from mimvox_engine.i18n import t
from mimvox_engine.redub import handlers
from mimvox_engine.registry import EngineError

LABEL = "AI-generated with Mimvox, licence MVX-0427193"
TONE = np.full(24000, 0.1, np.float32)


@pytest.fixture(autouse=True)
def no_ffmpeg(monkeypatch):
    monkeypatch.setattr(media, "ffmpeg_path", lambda: None)
    monkeypatch.setattr(media, "ffprobe_path", lambda: None)


def comment(path):
    with sf.SoundFile(path) as f:
        return f.comment


def made(path, number):
    licence.load(number)
    au.write_wav(path, TONE, ai_generated=True)
    licence.load(None)
    return path


def test_the_tag_names_the_licence():
    licence.load(427193)
    assert au.ai_tag() == LABEL
    assert au.tag_licences(au.ai_tag()) == (427193,)
    assert au.tag_licences("AI-generated with Mimvox") == ()
    licence.load(None)
    assert au.ai_tag() == "AI-generated with Mimvox"


BOTH_LABEL = "MVX-0000011, MVX-0427193"
BOTH = f"AI-generated with Mimvox, licences {BOTH_LABEL}"


def test_the_tag_names_every_licence_of_work_made_under_several():
    assert au.ai_tag([427193, 11, 427193]) == BOTH
    assert au.is_ai_tag(BOTH)
    assert au.tag_licences(BOTH) == au.tag_licences(BOTH + ", edited") == (11, 427193)
    assert au.tag_licences(BOTH + "1") == ()
    assert au.ai_tag([11, 11]) == "AI-generated with Mimvox, licence MVX-0000011"
    assert au.ai_tag([]) == au.ai_tag(0) == au.AI_TAG


def test_an_older_mimvox_reads_the_tag_of_several_licences_as_its_own_and_personal():
    assert BOTH.startswith("AI-generated with Mimvox,")
    assert re.search(r", licence (MVX-\d{7})(?!\d)", BOTH) is None


def test_a_tag_with_a_licence_still_counts_as_ai_made(tmp_path):
    licence.load(427193)
    au.write_wav(tmp_path / "a.wav", np.zeros(24000, np.float32), ai_generated=True)
    licence.load(None)
    assert media.is_ai_generated(tmp_path / "a.wav")


def test_a_tag_that_only_starts_alike_is_not_ours(tmp_path):
    sf.write(tmp_path / "a.wav", TONE, 24000)
    with sf.SoundFile(tmp_path / "b.wav", "w", 24000, 1, "PCM_16", format="WAV") as f:
        f.comment = "AI-generated with MimvoxPro"
        f.write(TONE)
    assert not media.is_ai_generated(tmp_path / "b.wav")
    assert au.tag_licences("AI-generated with MimvoxPro, licence MVX-0000001") == ()


def test_exporting_keeps_the_sources_licence(tmp_path):
    src = made(tmp_path / "a.wav", 427193)
    out = media.export(src, "flac", tmp_path / "a.flac")
    assert comment(out["path"]) == LABEL
    licence.load(11)
    assert comment(media.export(src, "flac", tmp_path / "b.flac")["path"]) == LABEL


def test_a_personal_file_stays_personal_in_commercial_mode(tmp_path):
    src = made(tmp_path / "a.wav", None)
    licence.load(427193)
    assert comment(media.export(src, "flac", tmp_path / "a.flac")["path"]) == au.AI_TAG


def test_the_sidecar_names_the_licence_of_a_file_without_a_tag(tmp_path):
    src = tmp_path / "a.wav"
    sf.write(src, TONE, 24000)
    licence.load(427193)
    results.record({"path": src, "format": "wav"}, {"kind": "speak", "ai_generated": True})
    licence.load(None)
    assert comment(media.export(src, "flac", tmp_path / "a.flac")["path"]) == LABEL


def test_every_sidecar_names_its_licence(tmp_path):
    def sidecar(name, fields):
        path = tmp_path / name
        results.record({"path": path, "format": "wav"}, fields)
        return json.loads(results.sidecar_path(path).read_text(encoding="utf-8"))

    assert sidecar("a.wav", {"kind": "speak", "ai_generated": True})["licence"] is None
    licence.load(427193)
    assert sidecar("b.wav", {"kind": "speak", "ai_generated": True})["licence"] == "MVX-0427193"
    assert sidecar("c.wav", {"kind": "redub", "ai_generated": False})["licence"] is None


def test_an_old_sidecar_reads_as_personal(tmp_path):
    src = tmp_path / "a.wav"
    sf.write(src, TONE, 24000)
    old = {"version": 1, "kind": "speak", "ai_generated": True}
    results.sidecar_path(src).write_text(json.dumps(old), encoding="utf-8")
    assert media.ai_comment(src) == au.AI_TAG


def test_a_join_names_the_licences_of_its_parts_unless_one_has_none(tmp_path):
    a, b = made(tmp_path / "a.wav", 427193), made(tmp_path / "b.wav", 427193)
    other, personal = made(tmp_path / "c.wav", 11), made(tmp_path / "d.wav", None)
    own = tmp_path / "own.wav"
    sf.write(own, TONE, 24000)
    assert media.joined_tag([a, b]) == LABEL
    assert media.joined_tag([a, other]) == BOTH
    assert media.joined_tag([a, other, personal]) == au.AI_TAG
    assert media.joined_tag([a, personal]) == au.AI_TAG
    assert media.joined_tag([a, own]) == LABEL
    assert media.joined_tag([own]) is None


def test_a_saved_result_carries_the_current_licence(tmp_path):
    licence.load(427193)
    saved = media.save_result(config.DataDir(tmp_path / "data"), TONE, au.OUT_SR, "", "wav")
    assert comment(saved["path"]) == LABEL


def test_text_after_the_number_does_not_hide_it():
    assert au.tag_licences(LABEL + ", edited") == (427193,)
    assert au.tag_licences(LABEL + "1") == ()


def test_an_edited_tag_is_not_passed_on(tmp_path):
    def edited(name, text):
        with sf.SoundFile(tmp_path / name, "w", 24000, 1, "PCM_16", format="WAV") as f:
            f.comment = text
            f.write(TONE)
        return tmp_path / name

    forged = edited("f.wav", LABEL + ", granted to someone else")
    plain = edited("p.wav", au.AI_TAG + ", MVX-0000011")
    real = made(tmp_path / "r.wav", 427193)
    assert media.ai_comment(forged) == LABEL
    assert media.joined_tag([forged, real]) == LABEL
    assert media.joined_tag([real, forged]) == LABEL
    assert media.joined_tag([forged, plain]) == au.AI_TAG
    assert media.joined_tag([plain, real]) == au.AI_TAG
    assert media.joined_tag([real, plain]) == au.AI_TAG


def test_a_books_m4b_names_the_licence_its_chapters_share(tmp_path, monkeypatch):
    metas = []

    def ffmpeg(cmd, *args):
        metas.append(cmd[cmd.index("-i", cmd.index("-i") + 1) + 1].read_text(encoding="utf-8"))
        return 1, b""

    monkeypatch.setattr(media, "ffmpeg_path", lambda: "ffmpeg")
    monkeypatch.setattr(media, "_ffmpeg_lists", lambda: (set(), set(), {"aac"}, "8"))
    monkeypatch.setattr(book, "_ffmpeg_with_progress", ffmpeg)
    data = config.DataDir(tmp_path / "data")
    gone = str(tmp_path / "gone.wav")  # the tag of a chapter file does not matter: the book's state does
    for numbers, tag in (
        ([427193, 427193], LABEL),
        ([427193, 11], BOTH),
        ([BOTH_LABEL, 427193], BOTH),
        ([BOTH_LABEL, None], au.AI_TAG),
        ([427193, 0], au.AI_TAG),
        ([427193, None], au.AI_TAG),
    ):
        chapters = [
            {"status": "done", "path": gone, "duration_s": 1, **({} if n is None else {"licence": n})} for n in numbers
        ]
        meta = {"title": "T", "folder": str(tmp_path), "chapters": [{"title": "A"}, {"title": "B"}]}
        book._make_m4b(data, "b", meta, {"chapters": chapters})
        assert f"comment={tag}\n" in metas[-1]


# Personal and Commercial things in the other mode

NUMBER = 427193
CHAPTERS = [{"title": "One", "text": "The first chapter. " * 9}, {"title": "Two", "text": "The second chapter. " * 9}]


def ask(handler, data, **params):
    async def call():
        out = handler(types.SimpleNamespace(data_dir=data.root, runtime={}), params)
        return await out if asyncio.iscoroutine(out) else out

    return asyncio.run(call())


def refused(handler, data, **params):
    with pytest.raises(EngineError) as e:
        ask(handler, data, **params)
    return e.value.code, e.value.reason, e.value.message


def book_made_under(data, number, field=True):
    licence.load(number)
    settings = {"voice_id": "v", "language": "en", "read_titles": False, "output_format": "wav", "m4b": False}
    bid = book._create(data, "Test", None, None, book._clean_chapters(CHAPTERS[:1]), settings, f"ref-{number}")["id"]
    state = book._load(data, bid)[1]
    chapter = data.outputs / "books" / "Test" / "01 - One.wav"
    au.write_wav(chapter, TONE, ai_generated=True)
    state["chapters"][0].update(status="partial", path=str(chapter), segment=1, segments=3)
    state["status"] = "paused"
    book._save_state(data, bid, state)
    if not field:
        path = book.book_dir(data, bid) / "book.json"
        path.write_text(json.dumps({k: v for k, v in book._read_json(path).items() if k != "licence"}))
    return bid


def on_disk(data):
    return {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in data.root.rglob("*") if p.is_file()}


@pytest.fixture
def data(tmp_path):
    data = config.DataDir(tmp_path / "data")
    data.ensure()
    return data


@pytest.fixture
def reads_on(monkeypatch):
    """The book jobs that were started, without reading."""
    started = []

    async def some_voices(*args):
        choice = types.SimpleNamespace(fields=dict)
        return {"narrator": types.SimpleNamespace(choice=choice, ref_fields={}, out_fmt="wav")}

    def start(ctx, fn, *args):
        started.append(fn)
        return f"job-{len(started)}"

    monkeypatch.setattr(book, "_voices", some_voices)
    monkeypatch.setattr(book.tts, "start_exclusive", start)
    monkeypatch.setattr(book, "_RUNNING", {})
    return started


def goes_on(data, bid, ref):
    """Each way a book goes on, with its parameters."""
    return (
        (book.book_resume, {"id": bid, "read_titles": True}),
        (book.book_add, {"id": bid, "chapters": CHAPTERS, "read_titles": True}),
        (book.book_reread, {"id": bid, "read_titles": True}),
        (book.book_start, {"ref": ref}),
    )


@pytest.mark.parametrize("field", [True, False])
def test_a_personal_book_does_not_go_on_in_commercial(data, reads_on, field):
    bid = book_made_under(data, None, field)
    before = on_disk(data)
    licence.load(NUMBER)
    for handler, params in goes_on(data, bid, "ref-None"):
        error = ("bad_request", "personal_book", t("licence.book_personal"))
        assert refused(handler, data, **params) == error, handler.__name__
    assert on_disk(data) == before and not reads_on


def test_a_commercial_book_does_not_go_on_in_personal(data, reads_on):
    bid = book_made_under(data, NUMBER)
    before = on_disk(data)
    licence.load(None)
    for handler, params in goes_on(data, bid, f"ref-{NUMBER}"):
        error = ("bad_request", "commercial_book", t("licence.book_commercial"))
        assert refused(handler, data, **params) == error, handler.__name__
    assert on_disk(data) == before and not reads_on


def test_a_book_from_another_licence_goes_on(data, reads_on):
    bid = book_made_under(data, 11)
    licence.load(NUMBER)
    ask(book.book_add, data, id=bid, chapters=CHAPTERS)
    ask(book.book_reread, data, id=bid, chapters=[0])
    assert ask(book.book_resume, data, id=bid)["job"] == "job-1"
    assert len(reads_on) == 1


def test_old_books_without_the_field_are_personal(data, reads_on):
    bid = book_made_under(data, None, field=False)
    assert ask(book.book_list, data)["books"][0]["licence"] is None
    assert ask(book.book_resume, data, id=bid)["job"] == "job-1"


def test_a_book_says_whose_licence_it_is_read_under(data):
    bid = book_made_under(data, NUMBER)
    licence.load(None)
    assert ask(book.book_list, data)["books"][0]["licence"] == "MVX-0427193"
    assert ask(book.book_get, data, id=bid)["licence"] == "MVX-0427193"


@pytest.mark.parametrize(("made_in", "now"), [(None, NUMBER), (NUMBER, None)])
def test_a_book_of_the_other_mode_is_still_shown_played_and_deleted(data, made_in, now):
    bid = book_made_under(data, made_in)
    state = book._load(data, bid)[1]
    state["chapters"][0]["status"] = state["status"] = "done"
    book._save_state(data, bid, state)
    licence.load(now)
    assert ask(book.book_start, data, ref=f"ref-{made_in}")["status"] == "done"
    assert Path(ask(book.book_play, data, id=bid, index=0)["path_play"]).is_file()
    ask(book.book_delete, data, id=bid)
    assert ask(book.book_list, data)["books"] == []


def result_made_under(data, number, name="r.wav", **fields):
    licence.load(number)
    path = made(data.outputs / name, number)
    licence.load(number)
    results.record({"path": path, "format": "wav"}, {"kind": "speak", "ai_generated": True, **fields})
    return path


PERSONAL = ("bad_request", "personal_file", t("licence.file_personal"))


@pytest.fixture
def audio_only(monkeypatch):
    """Videos are refused before anything asks ffmpeg to make one."""

    def no_video(*args):
        raise AssertionError("went on")

    monkeypatch.setattr(media, "require_ffmpeg", no_video)


def test_exporting_a_personal_result_is_refused_in_commercial(data, tmp_path, audio_only):
    path = result_made_under(data, None)
    mine = result_made_under(data, NUMBER, "c.wav")
    dest = tmp_path / "new"
    dest.mkdir()
    for number in (None, NUMBER):
        licence.load(number)
        asks = (
            (media.audio_export, {"path": str(path), "format": "flac", "dest": str(dest / "a.flac")}),
            (videoexport.video_export, {"path": str(path), "format": "mp4", "dest": str(dest / "a.mp4")}),
            (
                videoexport.video_export,
                {"parts": [{"path": str(mine)}, {"path": str(path)}], "format": "mp4", "dest": str(dest / "a.mp4")},
            ),
            (videoexport.subtitles_export, {"path": str(path), "format": "srt", "dest": str(dest / "a.srt")}),
        )
        for handler, params in asks:
            if number:
                assert refused(handler, data, **params) == PERSONAL, params
                assert list(dest.iterdir()) == []
            elif handler is videoexport.video_export:
                with pytest.raises(AssertionError, match="went on"):
                    ask(handler, data, **params)
            elif handler is media.audio_export:
                assert ask(handler, data, **params)["path"].is_file()
                (dest / "a.flac").unlink()


def test_a_commercial_result_is_exported_in_both_modes(data, tmp_path):
    path = result_made_under(data, 11)
    for number in (NUMBER, None):
        licence.load(number)
        out = ask(media.audio_export, data, path=str(path), format="flac", dest=str(tmp_path / f"{number}.flac"))
        assert comment(out["path"]) == "AI-generated with Mimvox, licence MVX-0000011"


@pytest.mark.parametrize("method", ["dub", "convert", "respeak", "subtitles"])
def test_redub_takes_no_personal_result_in_commercial(data, method):
    path = result_made_under(data, None)
    before = on_disk(data)
    licence.load(NUMBER)
    segments = [{"start": 0, "end": 1, "text": "Hi"}]
    handler = handlers.redub_dub if method == "dub" else handlers.redub_render
    assert refused(handler, data, path=str(path), mode=method, segments=segments) == PERSONAL
    assert on_disk(data) == before


def test_a_personal_result_is_still_shown_played_and_deleted_in_commercial(data):
    path = result_made_under(data, None)
    licence.load(NUMBER)
    assert ask(results.outputs_list, data)["results"][0]["licence"] is None
    assert ask(results.outputs_play, data, path=str(path))["path_play"]
    assert ask(handlers.redub_probe, data, path=str(path))["has_audio"]
    ask(media.outputs_delete, data, path=str(path))
    assert list(data.outputs.iterdir()) == []


def test_exporting_the_users_own_recording_is_allowed(data, tmp_path):
    own = tmp_path / "own.wav"
    sf.write(own, TONE, 24000)
    licence.load(NUMBER)
    assert ask(media.audio_export, data, path=str(own), format="flac")["path"].is_file()
    # A video of the user's own with subtitles is a result that Mimvox's speech is not in.
    subtitled = data.outputs / "s.wav"
    sf.write(subtitled, TONE, 24000)
    results.record({"path": subtitled, "format": "wav"}, {"kind": "redub", "mode": "subtitles", "ai_generated": False})
    licence.check_file(own, subtitled)


def test_a_file_whose_tags_cannot_be_read_passes_and_is_logged(tmp_path, caplog):
    broken = tmp_path / "broken.wav"
    broken.write_bytes(b"not a sound")
    licence.load(NUMBER)
    licence.check_file(broken)
    assert "broken.wav" in caplog.text


def test_only_the_sidecar_tells_where_a_file_without_a_tag_came_from(data):
    path = result_made_under(data, None)
    sf.write(path, TONE, 24000)
    licence.load(NUMBER)
    with pytest.raises(EngineError):
        licence.check_file(path)
    result_made_under(data, 11)
    sf.write(path, TONE, 24000)
    licence.check_file(path)


def test_work_made_under_two_licences_is_licensed(data, tmp_path):
    both = data.outputs / "both.wav"
    au.write_wav(both, TONE, ai_generated=BOTH)
    licence.load(12)
    out = ask(media.audio_export, data, path=str(both), format="flac", dest=str(tmp_path / "a.flac"))["path"]
    assert comment(out) == BOTH
    licence.check_file(out)
    assert voices.origin(data, both) == licence.RECORDED
    sf.write(both, TONE, 24000)
    results.record({"path": both}, {"kind": "redub", "ai_generated": True, "licence": licence.label(11, 427193)})
    licence.check_file(both)
    assert media.ai_comment(both) == BOTH
    assert ask(results.outputs_list, data)["results"][0]["licence"] == "MVX-0000011, MVX-0427193"


def test_old_results_without_a_tag_are_personal_by_their_names(data, tmp_path):
    for name in ("voices", "tmp"):
        (data.root / name).mkdir(exist_ok=True)
    mine = tmp_path / "outputs"  # the user's own folder of the same name
    mine.mkdir()
    old = ["20251111_101112.wav", "20251111_101112_2.wav", "redub_20251111_101112.mp4", "20251111_101112_export.flac"]
    own = ["20251111_101112.mp4", "interview.wav", "take 20251111_101112.wav"]
    for name in old + own:
        for folder in (data.outputs, mine, tmp_path):
            sf.write(folder / name, TONE, 24000, format="WAV")
    licence.load(NUMBER)
    for name in old:
        with pytest.raises(EngineError) as e:
            licence.check_file(data.outputs / name)
        assert e.value.reason == "personal_file"
        assert media.ai_comment(data.outputs / name) == au.AI_TAG
        licence.check_file(mine / name, tmp_path / name)
    licence.check_file(*(data.outputs / name for name in own))


@pytest.mark.parametrize("made_in", [None, NUMBER])
def test_old_chapters_without_a_tag_are_as_their_book(data, made_in):
    book_made_under(data, made_in)
    folder = data.outputs / "books" / "Test"
    ours = [folder / name for name in ("01 - One.wav", "01 - One_export.mp3", "Test.m4b")]
    own = [folder / "my song.wav", data.outputs / "books" / "Mine" / "01 - One.wav"]
    own[1].parent.mkdir()
    for path in ours + own:
        sf.write(path, TONE, 24000, format="WAV")
    licence.load(NUMBER)
    licence.check_file(*own)
    for path in ours:
        if made_in:
            licence.check_file(path)
        else:
            with pytest.raises(EngineError):
                licence.check_file(path)


@pytest.mark.parametrize("ask_for", [licence.check_file, lambda *paths: media.joined_tag(paths)])
def test_the_books_are_read_once_for_all_old_chapters(data, monkeypatch, ask_for):
    book_made_under(data, NUMBER)
    paths = [data.outputs / "books" / "Test" / f"01 - One{end}.wav" for end in ("", "_export")] * 20
    for path in paths[:2]:
        sf.write(path, TONE, 24000)
    licence.load(NUMBER)
    opened = []
    real = book._read_json
    monkeypatch.setattr(book, "_read_json", lambda path: opened.append(path) or real(path))
    ask_for(*paths)
    assert len(opened) == 1


def test_old_results_are_listed_as_the_export_judges_them(data, tmp_path):
    for name in ("voices", "tmp"):
        (data.root / name).mkdir(exist_ok=True)
    for name in ("20251111_101112.wav", "redub_20251111_101113.mp4", "20251111_101114_export.wav", "interview.wav"):
        sf.write(data.outputs / name, TONE, 24000, format="WAV")
    rows = ask(results.outputs_list, data)["results"]
    licence.load(NUMBER)
    for row in rows:
        if row["name"] == "interview.wav":
            assert row["ai_generated"] is None
            licence.check_file(row["path"])
        else:
            assert (row["ai_generated"], row["licence"]) == (True, None)
            with pytest.raises(EngineError):
                licence.check_file(row["path"])
    assert len(rows) == 4


def test_the_results_list_says_the_licence_without_opening_a_file(data, monkeypatch):
    for name, number, ai in (("a.wav", None, True), ("b.wav", NUMBER, True), ("c.wav", NUMBER, False)):
        result_made_under(data, number, name, ai_generated=ai, duration_s=1.0)
    made(data.outputs / "d.wav", NUMBER)  # put there from outside: no sidecar
    monkeypatch.setattr(media, "_comments", lambda path: 1 / 0)
    rows = {r["id"]: (r["licence"], r["ai_generated"]) for r in ask(results.outputs_list, data)["results"]}
    label = "MVX-0427193"
    assert rows == {"a": (None, True), "b": (label, True), "c": (None, False), "d": (None, None)}
