"""Translation with Hy-MT3: which model runs where, whole sentences across segments, nothing dropped."""

from __future__ import annotations

import asyncio
from typing import ClassVar

import pytest
from mimvox_engine import backends, components, llama, translator
from mimvox_engine.redub import langs
from mimvox_engine.registry import EngineError


class FakeServer:
    """Answers with the text in capitals; ``room``: what starts on the graphics card."""

    room: tuple[str, ...] = ("7B", "1.8B")
    answers: ClassVar[dict[str, str]] = {}
    started: ClassVar[list[tuple[str, bool]]] = []
    running = 0

    def __init__(self, binary, model, ctx, slots=1, gpu=True):
        self.model, self.slots, self.gpu = model, slots, gpu

    async def start(self):
        self.started.append((self.model.name, self.gpu))
        if self.gpu and not any(size in self.model.name for size in self.room):
            raise llama.LlmError("failed to allocate", "no_vram")
        FakeServer.running += 1

    async def stop(self):
        FakeServer.running -= 1

    async def ask(self, messages, max_tokens, **extra):
        ask = messages[0]["content"]
        text = ask.split("\n\n", 1)[1]
        answer = self.answers.get(text, text.upper())
        if answer == "broken":
            raise llama.LlmError("the language model did not answer")
        return answer


@pytest.fixture
def root(tmp_path, monkeypatch):
    for path in [llama.server_path(tmp_path), *(translator.model_path(tmp_path, n) for n in translator.MODELS)]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")
    monkeypatch.setattr(translator, "Server", FakeServer)
    monkeypatch.setattr(components, "off", lambda name: False)
    monkeypatch.setattr(FakeServer, "started", [])
    monkeypatch.setattr(FakeServer, "answers", {})
    monkeypatch.setattr(FakeServer, "running", 0)
    return tmp_path


def run(root, texts, source="de", **more):
    out = asyncio.run(translator.translate(root, texts, source, "English", lambda stage, pct: None, **more))
    assert FakeServer.running == 0
    return out


def test_the_best_model_translates_and_the_server_stops(root):
    out = run(root, ["Guten Tag.", "Bis morgen."])
    assert out["texts"] == ["GUTEN TAG.", "BIS MORGEN."]
    assert (out["model"], out["device"]) == ("hy-mt3-7b", "gpu")


def test_the_asked_model_comes_first(root):
    assert run(root, ["Ja."], want="hy-mt3-1.8b")["model"] == "hy-mt3-1.8b"


def test_a_small_card_gets_the_small_model_and_no_card_the_processor(root, monkeypatch):
    monkeypatch.setattr(FakeServer, "room", ("1.8B",))
    assert (run(root, ["Ja."])["model"], FakeServer.started[-1][1]) == ("hy-mt3-1.8b", True)
    monkeypatch.setattr(FakeServer, "room", ())
    out = run(root, ["Ja."], want="hy-mt3-7b")
    assert (out["model"], out["device"]) == ("hy-mt3-1.8b", "cpu")
    FakeServer.started.clear()
    run(root, ["Ja."], gpu=False)
    assert FakeServer.started == [("Hy-MT3-1.8B-Q4_K_M.gguf", False)]


def test_one_sentence_over_several_segments_is_translated_whole(root):
    FakeServer.answers["Ich gehe heute mit dir nach Hause."] = "Today I am going home with you."
    out = run(root, ["Ich gehe heute", "mit dir nach Hause.", "Gut."], gaps=[0.2, 0.2])
    assert out["joined"] == [[0, 1]]
    assert " ".join(out["texts"][:2]) == "Today I am going home with you."
    assert all(out["texts"])


def test_segments_too_many_for_the_translation_are_translated_alone(root):
    FakeServer.answers["Ja also gut."] = "Okay"
    assert run(root, ["Ja", "also", "gut."], gaps=[0.0, 0.0])["texts"] == ["JA", "ALSO", "GUT."]


def test_an_empty_answer_keeps_the_source(root):
    FakeServer.answers["Hm."] = " "
    out = run(root, ["Hm.", "", "Ja."])
    assert (out["texts"], out["untranslated"]) == (["Hm.", "", "JA."], [0])


def test_a_failed_request_stops_the_server_and_is_told_plainly(root):
    FakeServer.answers["Ja."] = "broken"
    with pytest.raises(EngineError) as stopped:
        run(root, ["Ja.", "Nein."])
    assert stopped.value.code == "internal" and "language model" not in stopped.value.message
    assert FakeServer.running == 0


def test_no_model_is_not_ready(tmp_path):
    with pytest.raises(EngineError) as stopped:
        asyncio.run(translator.translate(tmp_path, ["Ja."], "de", "English", lambda stage, pct: None))
    assert stopped.value.code == "not_ready"


def test_ukrainian_slang_and_times_are_put_plainly_first(root):
    assert run(root, ["Перс прийде о пів на восьму."], "uk")["texts"] == ["ПЕРСОНАЖ ПРИЙДЕ О 7:30."]


def test_a_long_text_is_split_at_sentences():
    text = " ".join(f"This is sentence number {i}." for i in range(60))
    pieces = translator.split_pieces(text)
    assert len(pieces) > 1 and " ".join(pieces) == text
    assert all(len(p) < 2 * translator.MERGE_MIN_CHARS for p in pieces)


def test_every_spoken_language_can_be_translated_and_tagged():
    spoken = backends.languages()
    assert not [c for c in spoken if langs.translated(c) is None]
    assert not [c for c in spoken if langs.ISO639_2.get(langs.norm(c)) is None]
