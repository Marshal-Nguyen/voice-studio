from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("name", ["COMMERCIAL-LICENSE.md", "site/commercial.html"])
def test_every_open_place_is_filled(name):
    lines = (REPO / name).read_text(encoding="utf-8").splitlines()
    assert [f"{name}:{n}" for n, line in enumerate(lines, 1) if "[[" in line] == []


@pytest.mark.parametrize("name", ["COMMERCIAL-LICENSE.md", "site/commercial.html"])
def test_the_licence_texts_are_no_drafts(name):
    assert "draft" not in (REPO / name).read_text(encoding="utf-8").lower()
