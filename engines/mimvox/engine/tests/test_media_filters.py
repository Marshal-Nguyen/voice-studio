from types import SimpleNamespace

import pytest
from mimvox_engine import media

FFMPEG_7 = """Filters:
  T.. = Timeline support
 ..C atempo            A->A       Adjust audio tempo.
 T.C rubberband        A->A       Apply time-stretching and pitch-shifting.
 ... anullsrc          |->A       Null audio source, return empty audio frames.
"""
FFMPEG_8 = """Filters:
  T.. = Timeline support
 .. atempo            A->A       Adjust audio tempo.
 .. rubberband        A->A       Apply time-stretching and pitch-shifting.
 .. anullsrc          |->A       Null audio source, return empty audio frames.
"""


@pytest.mark.parametrize("listing", [FFMPEG_7, FFMPEG_8])
def test_stretch_filters_read_from_both_listings(monkeypatch, listing):
    monkeypatch.setattr(media, "ffmpeg_path", lambda: "ffmpeg")
    monkeypatch.setattr(media, "_run", lambda cmd, timeout: SimpleNamespace(stdout=listing.encode()))
    monkeypatch.setattr(media, "_cache", {})
    assert media.stretch_filters() == ["rubberband", "atempo"]
    assert "anullsrc" in media._ffmpeg_filters()


def test_mimvox_ffmpeg_is_the_only_place_looked_at_when_set(monkeypatch, tmp_path):
    on_path = tmp_path / "bin"
    on_path.mkdir()
    for folder in (tmp_path, on_path):
        exe = folder / f"ffmpeg{media._EXE}"
        exe.write_bytes(b"")
        exe.chmod(0o755)
    monkeypatch.setenv("PATH", str(on_path))
    monkeypatch.setenv("MIMVOX_FFMPEG", str(tmp_path))
    assert media._find("ffmpeg") == tmp_path / f"ffmpeg{media._EXE}"
    (tmp_path / "empty").mkdir()
    monkeypatch.setenv("MIMVOX_FFMPEG", str(tmp_path / "empty"))
    assert media._find("ffmpeg") is None


def test_ffmpeg_is_found_in_homebrews_folder_when_path_lacks_it(tmp_path, monkeypatch):
    exe = tmp_path / ("ffmpeg" + media._EXE)
    exe.write_bytes(b"x")
    exe.chmod(0o755)
    monkeypatch.delenv("MIMVOX_FFMPEG", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    monkeypatch.setattr(media, "_runtime", {})
    assert media._find("ffmpeg") is None
    monkeypatch.setattr(media, "_HOMEBREW", (str(tmp_path),))
    assert media._find("ffmpeg") == exe
