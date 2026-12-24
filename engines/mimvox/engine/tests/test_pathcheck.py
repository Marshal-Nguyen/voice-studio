import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from mimvox_engine import config, pathcheck
from mimvox_engine.registry import EngineError

posix = pytest.mark.skipif(sys.platform == "win32", reason="POSIX files")
windows = pytest.mark.skipif(sys.platform != "win32", reason="Windows names")
WINDOWS = sys.platform == "win32"


def refused(check, path):
    with pytest.raises(pathcheck.Refused) as caught:
        check(path)
    return caught.value.key


def test_a_file_to_read_is_a_file_the_system_opens(tmp_path):
    (tmp_path / "voice.wav").write_bytes(b"RIFF")
    pathcheck.existing_file(tmp_path / "voice.wav")
    assert refused(pathcheck.existing_file, tmp_path / "gone.wav") == pathcheck.MISSING
    assert refused(pathcheck.existing_file, tmp_path) == pathcheck.NOT_A_FILE
    assert refused(pathcheck.existing_file, tmp_path / "voice.wav" / "inner") == pathcheck.MISSING
    assert refused(pathcheck.existing_file, tmp_path / ("a" * 300)) == pathcheck.TOO_LONG


@windows
def test_a_file_past_the_length_limit_is_too_long_unless_long_paths_are_on(tmp_path):
    import winreg

    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
        on = winreg.QueryValueEx(key, "LongPathsEnabled")[0] == 1
    folder = Path(f"{tmp_path}\\" + "\\".join(["d" * 60] * 5))
    Path(pathcheck._Windows.exact(str(folder))).mkdir(parents=True)
    Path(pathcheck._Windows.exact(str(folder / "voice.wav"))).write_bytes(b"RIFF")
    for check, path in [(pathcheck.existing_file, folder / "voice.wav"), (pathcheck.new_file, folder / "new.wav")]:
        if on:
            check(path)
        else:
            assert refused(check, path) == pathcheck.TOO_LONG


@posix
def test_a_device_or_a_pipe_is_not_a_file_to_read(tmp_path):
    os.mkfifo(tmp_path / "pipe")
    (tmp_path / "link").symlink_to(tmp_path / "pipe")
    for path in (tmp_path / "pipe", tmp_path / "link", Path(os.devnull)):
        assert refused(pathcheck.existing_file, path) == pathcheck.NOT_A_FILE


def test_a_file_to_write_needs_its_folder_and_leaves_nothing_behind(tmp_path):
    pathcheck.new_file(tmp_path / "out.mp3")
    assert list(tmp_path.iterdir()) == []
    (tmp_path / "kept.mp3").write_bytes(b"old")
    pathcheck.new_file(tmp_path / "kept.mp3")
    assert (tmp_path / "kept.mp3").read_bytes() == b"old"
    assert refused(pathcheck.new_file, tmp_path / "missing" / "out.mp3") == pathcheck.NO_FOLDER
    assert refused(pathcheck.new_file, tmp_path / "kept.mp3" / "out.mp3") == pathcheck.NO_FOLDER
    (tmp_path / "taken").mkdir()
    assert refused(pathcheck.new_file, tmp_path / "taken") == pathcheck.NOT_A_FILE
    assert refused(pathcheck.new_file, tmp_path / ("a" * 300 + ".mp3")) == pathcheck.TOO_LONG


@windows
@pytest.mark.parametrize("name", ["Voice.", "Voice ", "a:b", "nul"])
def test_windows_refuses_a_file_it_would_name_otherwise(tmp_path, name):
    # Joined as text: pathlib reads `a:b` alone as a path on the drive A:.
    assert refused(pathcheck.new_file, Path(f"{tmp_path}\\x\\..\\{name}")) == pathcheck.RENAMED
    assert refused(pathcheck.new_file, Path(f"{tmp_path}\\{name}")) == pathcheck.RENAMED
    assert list(tmp_path.iterdir()) == []


def test_a_data_folder_is_made_by_its_names_or_refused(tmp_path):
    pathcheck.usable_folder(tmp_path / "new" / "data")
    assert list(tmp_path.iterdir()) == []
    pathcheck.usable_folder(tmp_path)
    (tmp_path / "file").write_bytes(b"")
    assert refused(pathcheck.usable_folder, tmp_path / "file" / "data") == pathcheck.NOT_A_FOLDER
    assert refused(pathcheck.usable_folder, tmp_path / "file") == pathcheck.NOT_A_FOLDER
    assert refused(pathcheck.usable_folder, tmp_path / ("a" * 300) / "data") == pathcheck.TOO_LONG
    assert sorted(p.name for p in tmp_path.iterdir()) == ["file"]


def test_a_request_gets_a_sentence_and_a_stable_reason(tmp_path):
    with pytest.raises(EngineError) as gone:
        config.input_file(str(tmp_path / "gone.wav"), "path", "media.file_gone")
    assert (gone.value.code, gone.value.reason) == ("not_found", None)
    with pytest.raises(EngineError) as folder:
        config.input_file(str(tmp_path), "path", "media.file_gone")
    assert (folder.value.code, folder.value.reason) == ("bad_request", pathcheck.NOT_A_FILE)
    assert str(tmp_path) not in folder.value.message
    assert str(tmp_path) in folder.value.detail
    with pytest.raises(EngineError) as nowhere:
        config.output_file(str(tmp_path / "missing" / "out.mp3"), "dest")
    assert nowhere.value.reason == pathcheck.NO_FOLDER
    with pytest.raises(EngineError):
        config.output_file("out.mp3", "dest")
    assert config.output_file(str(tmp_path / "out.mp3"), "dest") == tmp_path / "out.mp3"


def test_a_list_takes_the_folders_first_and_keeps_what_was_there(tmp_path):
    sep = os.pathsep
    there = f"/opt/x{sep}{sep} odd {sep}"
    listed = pathcheck.env_list([tmp_path / "a", str(tmp_path / "b")], there)
    assert listed == f"{tmp_path / 'a'}{sep}{tmp_path / 'b'}{sep}{there}"
    assert pathcheck.env_list([tmp_path], None) == str(tmp_path)
    assert refused(lambda p: pathcheck.env_list([p], there), tmp_path / f"a{sep}b") == pathcheck.LISTED
    assert refused(pathcheck.listable, tmp_path / f"a{sep}b") == pathcheck.LISTED
    pathcheck.listable(tmp_path)


def test_a_file_uri_is_encoded_from_the_path_others_read(tmp_path):
    path = tmp_path / "a b%#?.txt"
    assert pathcheck.uri(path) == path.as_uri()
    assert "%25" in pathcheck.uri(path) and " " not in pathcheck.uri(path)


@posix
def test_inside_a_folder_is_asked_of_the_system(tmp_path):
    root, outside = tmp_path / "outputs", tmp_path / "elsewhere"
    (root / "sub").mkdir(parents=True)
    outside.mkdir()
    (outside / "keep.wav").write_bytes(b"k")
    (root / "out").symlink_to(outside, target_is_directory=True)
    (root / "take.wav").write_bytes(b"t")
    os.link(root / "take.wav", tmp_path / "hard.wav")
    assert pathcheck.within(root / "sub" / "gone.wav", root)
    assert pathcheck.within(root, root)
    assert not pathcheck.within(root / "out" / "keep.wav", root)
    assert not pathcheck.within(root / "sub" / ".." / ".." / "elsewhere", root)
    assert not pathcheck.within(root / "x", tmp_path / "missing")
    assert pathcheck.same(root / "take.wav", tmp_path / "hard.wav")
    assert pathcheck.same(root / "sub" / ".." / "take.wav", root / "take.wav")
    assert not pathcheck.same(root / "take.wav", outside / "keep.wav")
    assert pathcheck.same(root / "new.wav", root / "new.wav")


@posix
def test_deleting_a_result_never_follows_a_link_out_of_the_outputs(tmp_path):
    from mimvox_engine import media

    data = config.DataDir(tmp_path / "data")
    data.outputs.mkdir(parents=True)
    (tmp_path / "mine.wav").write_bytes(b"m")
    (data.outputs / "link.wav").symlink_to(tmp_path / "mine.wav")
    (data.outputs / "take.wav").write_bytes(b"t")
    with pytest.raises(EngineError):
        media.delete_outputs(data, [str(data.outputs / "link.wav")])
    with pytest.raises(EngineError):
        media.delete_outputs(data, [f"{data.outputs}/../../mine.wav"])
    assert media.delete_outputs(data, [str(data.outputs / "take.wav")])["deleted"] == [data.outputs / "take.wav"]
    assert (tmp_path / "mine.wav").read_bytes() == b"m"


def test_a_library_folder_with_the_list_separator_is_refused(tmp_path, monkeypatch):
    from mimvox_engine import llama

    key = "PATH" if sys.platform == "win32" else "DYLD_LIBRARY_PATH" if sys.platform == "darwin" else "LD_LIBRARY_PATH"
    monkeypatch.setenv(key, "kept")
    monkeypatch.setattr(llama, "_library_dirs", lambda: [str(tmp_path)])
    assert llama._env()[key] == f"{tmp_path}{os.pathsep}kept"
    monkeypatch.setattr(llama, "_library_dirs", lambda: [str(tmp_path / f"a{os.pathsep}b")])
    with pytest.raises(EngineError) as stopped:
        llama._env()
    assert stopped.value.reason == pathcheck.LISTED


@windows
def test_windows_hands_other_programs_the_plain_form(tmp_path):
    assert pathcheck.plain(Path(f"\\\\?\\{tmp_path}\\a.wav")) == f"{tmp_path}\\a.wav"
    assert pathcheck.long(tmp_path / "a.wav") == f"\\\\?\\{tmp_path}\\a.wav"
    assert refused(pathcheck.plain, Path(f"\\\\?\\{tmp_path}\\Voice.")) == pathcheck.RENAMED
    deep = Path(f"\\\\?\\{tmp_path}") / ("a" * 200) / ("b" * 200)
    deep.mkdir(parents=True)
    if not pathcheck._system().long_paths():
        assert refused(pathcheck.plain, deep) == pathcheck.TOO_LONG
    with pytest.raises(EngineError) as stopped:
        config.arguments(["ffmpeg", Path(f"\\\\?\\{tmp_path}\\Voice.")])
    assert stopped.value.reason == pathcheck.RENAMED


@posix
def test_a_data_folder_reached_through_a_link(tmp_path, monkeypatch):
    """Setup writes runtime.toml with every link followed; the app gives the engine the folder as the user has it."""
    from mimvox_engine import media, textlang

    real, link = tmp_path / "disk" / "mimvox", tmp_path / "home" / "mimvox"
    (real / "runtime" / "applio").mkdir(parents=True)
    (real / "runtime" / "ffmpeg").mkdir()
    (real / "runtime" / "ffmpeg" / "ffmpeg").write_bytes(b"")
    (real / "runtime" / "models" / textlang.FILE).parent.mkdir(parents=True)
    (real / "runtime" / "models" / textlang.FILE).write_bytes(b"not a model")
    (real / "outputs").mkdir()
    (real / "outputs" / "take.wav").write_bytes(b"t")
    (real / "runtime.toml").write_text(f"[paths]\napplio = {json.dumps(str(real / 'runtime' / 'applio'))}\n")
    link.parent.mkdir()
    link.symlink_to(real, target_is_directory=True)
    data = config.DataDir(str(link))
    runtime = config.load_runtime(data.root / "runtime.toml")

    root = config.runtime_root(runtime)
    assert pathcheck.same(root, real / "runtime")
    monkeypatch.delenv("MIMVOX_FFMPEG", raising=False)
    monkeypatch.setattr(media, "_runtime", {})
    monkeypatch.setattr(media, "_cache", {})
    media.configure(runtime)
    assert pathcheck.same(media.ffmpeg_path(), real / "runtime" / "ffmpeg" / "ffmpeg")
    monkeypatch.setattr(textlang, "_path", [None])
    monkeypatch.setattr(textlang, "_model", [False])
    textlang.configure(runtime)
    assert textlang.detect("A sentence long enough to be looked at.") is None
    ctx = SimpleNamespace(data_dir=str(link), runtime={})
    deleted = media.outputs_delete(ctx, {"path": str(link / "outputs" / "take.wav")})["deleted"]
    assert len(deleted) == 1 and not (real / "outputs" / "take.wav").exists()


@pytest.mark.parametrize("name", ["..", "a/b", "a\\b", "/etc", "C:", "a:b", ""])
def test_a_name_a_request_gives_is_refused_unless_it_is_one_plain_name(tmp_path, name):
    from mimvox_engine import book, design

    data = config.DataDir(tmp_path)
    ctx = SimpleNamespace(data_dir=str(tmp_path), runtime={})
    for ask in (
        lambda: data.voice(name),
        lambda: book.book_dir(data, name),
        lambda: design.voices_design_delete(ctx, {"id": name}),
    ):
        with pytest.raises(EngineError):
            ask()
    assert list(tmp_path.iterdir()) == []


def test_in_the_app_store_sandbox_a_denied_file_points_to_an_upload(monkeypatch):
    error = config.refused(pathcheck.Refused(pathcheck.DENIED, Path("/Users/someone/take.wav")))
    assert "POST /files" not in error.message
    monkeypatch.setattr(pathcheck, "SANDBOXED", True)
    error = config.refused(pathcheck.Refused(pathcheck.DENIED, Path("/Users/someone/take.wav")))
    assert (error.code, error.payload()["reason"]) == ("bad_request", pathcheck.DENIED)
    assert "POST /files" in error.message
