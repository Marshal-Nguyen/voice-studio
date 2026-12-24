"""crates/desktop/appstore/weights.json, the App Store app's downloads, names what tools/setup/setup.py pins."""

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HUB = "https://huggingface.co"


def load_setup():
    spec = importlib.util.spec_from_file_location("mimvox_setup_weights_test", ROOT / "tools" / "setup" / "setup.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


setup = load_setup()
FILES = json.loads((ROOT / "crates/desktop/appstore/weights.json").read_text(encoding="utf-8"))["files"]
LISTED = {(f["url"], f["size"], f["sha256"]) for f in FILES}


def test_every_file_with_a_hash_in_setup_is_listed_with_it():
    pinned = [
        *(
            (url.format(name), size, sha256)
            for url, (name, size, sha256) in (
                (setup.DPDFNET_URL, setup.DPDFNET),
                (setup.ROFORMER_URL, setup.ROFORMER),
                (setup.ISOLATOR_URL, setup.ISOLATOR_GPU),
                *((setup.OMNIASR_URL, f) for f in setup.OMNIASR_FILES),
            )
        ),
        *(
            (f"{HUB}/{repo}/resolve/{rev}/{name}", size, sha256)
            for repo, rev, name, size, sha256 in setup.HYMT.values()
        ),
        (
            f"{HUB}/{setup.CAST_REPO}/resolve/{setup.CAST_REVISION}/{setup.CAST_FILE}",
            setup.CAST_SIZE,
            setup.CAST_SHA256,
        ),
    ]
    assert [p for p in pinned if p not in LISTED] == []
    by_url = {f["url"]: f["sha256"] for f in FILES}
    assert by_url[setup.WHISPER_URL] == setup.WHISPER_SHA256
    assert by_url[setup.LID_URL] == setup.LID_SHA256


def test_every_voice_model_comes_from_the_commit_setup_names():
    for name, spec in setup.CLONE_MODELS.items():
        urls = [f["url"] for f in FILES if f["component"] == name]
        assert urls, name
        starts = tuple(f"{HUB}/{p['repo']}/resolve/{p['revision']}/" for p in setup.clone_downloads(spec))
        assert [u for u in urls if not u.startswith(starts)] == [], name


def test_every_component_of_setup_has_files():
    assert {f["component"] for f in FILES} == set(setup.COMPONENTS)
