import asyncio
import io
import json
import re
from pathlib import Path

import pytest
from mimvox_engine import aio, i18n, server
from mimvox_engine.i18n import t, tn

ENGINE = Path(i18n.__file__).parent
SETUP = ENGINE.parents[2] / "tools" / "setup" / "setup.py"
CALL = re.compile(r"(?<![\w])(tn?)\(\s*\"([^\"]+)\"")


@pytest.fixture
def texts(tmp_path, monkeypatch):
    english = {
        "errors.unknown_request": "The voice engine does not know this request.",
        "test.only_english": "Only in English.",
        "test.hello": "Hello, {name}.",
        "test.files.one": "{n} file was left out.",
        "test.files.other": "{n} files were left out.",
    }
    ukrainian = {
        "errors.unknown_request": "Рушій не знає цього запиту.",
        "test.hello": "Привіт, {name}.",
        "test.files.one": "Пропущено {n} файл.",
        "test.files.few": "Пропущено {n} файли.",
        "test.files.many": "Пропущено {n} файлів.",
    }
    folder = tmp_path / "locales"
    folder.mkdir()
    (folder / "en.json").write_text(json.dumps(english), encoding="utf-8")
    (folder / "uk.json").write_text(json.dumps(ukrainian), encoding="utf-8")
    monkeypatch.setattr(i18n, "LOCALES", folder)
    i18n._table.cache_clear()
    yield
    i18n._table.cache_clear()


def in_language(code, fn):
    async def run():
        i18n.set_language(code)
        return fn()

    return asyncio.run(run())


def test_a_missing_text_falls_back_to_english_and_an_unknown_key_to_itself(texts):
    assert in_language("uk", lambda: t("test.only_english")) == "Only in English."
    assert in_language("uk", lambda: t("test.nowhere")) == "test.nowhere"
    assert in_language("de", lambda: t("test.hello", name="Anna")) == "Hello, Anna."


def test_placeholders_are_filled(texts):
    assert in_language("uk", lambda: t("test.hello", name="Анна")) == "Привіт, Анна."
    assert t("test.hello") == "Hello, {name}."


def test_counts_take_the_language_s_plural_form(texts):
    assert [in_language("uk", lambda n=n: tn("test.files", n)) for n in (1, 3, 5, 11, 21)] == [
        "Пропущено 1 файл.",
        "Пропущено 3 файли.",
        "Пропущено 5 файлів.",
        "Пропущено 11 файлів.",
        "Пропущено 21 файл.",
    ]
    assert [tn("test.files", n) for n in (0, 1, 2)] == [
        "0 files were left out.",
        "1 file was left out.",
        "2 files were left out.",
    ]
    assert in_language("ja", lambda: tn("test.files", 1)) == "1 file was left out."


def test_plural_rules_match_the_app():
    assert [i18n.plural("uk", n) for n in (1, 2, 5, 11, 21, 22, 25)] == [
        "one",
        "few",
        "many",
        "many",
        "one",
        "few",
        "many",
    ]
    assert [i18n.plural("pl", n) for n in (1, 2, 5, 12, 22, 0)] == ["one", "few", "many", "many", "few", "many"]
    assert [i18n.plural("cs", n) for n in (1, 2, 5, 12, 22, 0)] == ["one", "few", "other", "other", "other", "other"]
    assert [i18n.plural("fr", n) for n in (0, 1, 2)] == ["one", "one", "other"]
    assert [i18n.plural("en", n) for n in (0, 1, 2)] == ["other", "one", "other"]
    assert [i18n.plural("ja", n) for n in (1, 2)] == ["other", "other"]


def test_codes_are_one_of_the_sixteen_or_english():
    assert i18n.normalize("uk") == "uk"
    assert i18n.normalize("pt-br") == "pt-BR"
    assert i18n.normalize("zh_Hans") == "zh-Hans"
    assert i18n.normalize("uk_UA.UTF-8") == "uk"
    assert i18n.normalize("pt-PT") == "pt-BR"
    assert i18n.normalize("xx") == "en"
    assert i18n.normalize(None) == "en"


def answers(lines):
    async def run():
        out = io.BytesIO()
        srv = server.Server(out, {}, Path())
        for line in lines:
            srv.on_line(json.dumps(line).encode())
            await asyncio.gather(*list(srv._requests))
        await srv.flush()
        return {
            msg["id"]: msg for msg in map(json.loads, out.getvalue().decode().splitlines()) if msg.get("id") is not None
        }

    return asyncio.run(run())


def test_the_language_belongs_to_the_client_that_set_it(texts):
    got = answers(
        [
            {"id": "1", "method": "engine.language", "params": {"language": "uk"}},
            {"id": "2", "method": "no.such.method"},
            {"id": "3", "client": "api", "method": "no.such.method"},
            {"id": "4", "client": "api", "method": "engine.language", "params": {"language": "klingon"}},
            {"id": "5", "client": "api", "method": "no.such.method"},
        ]
    )
    assert got["1"]["result"] == {}
    assert got["2"]["error"]["message"] == "Рушій не знає цього запиту."
    assert got["3"]["error"]["message"] == "The voice engine does not know this request."
    assert got["5"]["error"]["message"] == "The voice engine does not know this request."


def test_a_client_that_never_sets_it_reads_english(texts):
    got = answers([{"id": "1", "method": "no.such.method"}])
    assert got["1"]["error"]["message"] == "The voice engine does not know this request."


def test_jobs_and_the_threads_they_use_keep_the_language_of_the_request(texts):
    async def run():
        srv = server.Server(io.BytesIO(), {}, Path())
        seen = []

        def blocking(job):
            seen.append(("thread", i18n.language()))

        async def on_loop(job):
            seen.append(("loop", i18n.language()))
            seen.append(("io", await aio.run_io(i18n.language)))
            seen.append(("gpu", await aio.run_gpu(i18n.language)))

        i18n.set_language("uk")
        srv.start_job(blocking)
        srv.start_job(on_loop)
        i18n.set_language("en")
        await asyncio.gather(*list(srv._jobs.values()))
        await srv.flush()
        return sorted(seen)

    assert asyncio.run(run()) == [("gpu", "uk"), ("io", "uk"), ("loop", "uk"), ("thread", "uk")]


def used_keys():
    sources = [*ENGINE.rglob("*.py"), SETUP]
    found = set()
    for path in sources:
        for call, key in CALL.findall(path.read_text(encoding="utf-8")):
            if "." in key and " " not in key:
                found.add((key, call == "tn"))
    return found


def base(key):
    head, _, form = key.rpartition(".")
    return head if form in ("one", "few", "many", "other") else None


def test_every_key_in_the_code_has_english_text_and_every_text_is_used():
    english = json.loads((ENGINE / "locales" / "en.json").read_text(encoding="utf-8"))
    used = used_keys()
    assert len(used) > 300, "the scan found too few keys"
    for key, plural in used:
        assert (f"{key}.one" in english and f"{key}.other" in english) if plural else key in english, key
    names = {key for key, _ in used}
    for key, text in english.items():
        assert isinstance(text, str) and text.strip(), key
        assert (base(key) or key) in names, f"{key} is never used"
        if base(key):
            assert key.endswith((".one", ".other")), f"English has only one and other: {key}"


PLURAL_FORMS = {"uk": "one few many", "ru": "one few many", "pl": "one few many", "ja": "other", "zh-Hans": "other"}
PLURAL_FORMS |= {"ko": "other", "id": "other", "cs": "one few other"}
PLACEHOLDER = re.compile(r"\{(\w+)\}")


@pytest.mark.parametrize("lang", [lang for lang in i18n.LANGUAGES if lang != "en"])
def test_every_language_has_every_text_with_its_plural_forms_and_placeholders(lang):
    english = json.loads((ENGINE / "locales" / "en.json").read_text(encoding="utf-8"))
    texts = json.loads((ENGINE / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
    forms = PLURAL_FORMS.get(lang, "one other").split()
    wanted = {key for key in english if not base(key)}
    wanted |= {f"{base(key)}.{form}" for key in english if base(key) for form in forms}
    assert sorted(wanted - texts.keys()) == [], "missing"
    assert sorted(texts.keys() - wanted) == [], "not used"
    for key, text in texts.items():
        source = english[key] if key in english else english[f"{base(key)}.other"]
        names = set(PLACEHOLDER.findall(source)) - {"n"}
        assert set(PLACEHOLDER.findall(text)) - {"n"} == names, key
