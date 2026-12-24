import asyncio
import hashlib
import json
import sys
import types
import zipfile
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from mimvox_engine import (
    audio_util,
    backends,
    components,
    config,
    design,
    i18n,
    licence,
    pathcheck,
    reflang,
    server,
    tts,
    voices,
    workerproc,
)
from mimvox_engine.backends import SynthParams, clone, holos, native
from mimvox_engine.backends.holos import HOLOS
from mimvox_engine.backends.omnivoice import OMNIVOICE
from mimvox_engine.dataset import reference
from mimvox_engine.redub import handlers
from mimvox_engine.registry import EngineError
from test_media_language import speech_like
from test_speech_models import install

NUMBER = 427193
BLOCKED = {"omnivoice", "holos"}


@pytest.fixture
def all_installed(tmp_path, monkeypatch):
    """Every voice model's files on disk, and each model as after the engine's start in Personal mode."""
    runtime = install(tmp_path, *(b.name for b in clone._ALL))
    for name, files in (("omnivoice", ("model.safetensors",)), ("holos", (*holos.REQUIRED, holos.STAMP))):
        folder = tmp_path / "models" / name
        folder.mkdir(parents=True)
        for f in files:
            (folder / f).write_bytes(b"x")
        py = tmp_path / name / "python"
        py.parent.mkdir()
        py.write_bytes(b"")
        runtime["python"][name], runtime["paths"][f"{name}_model"] = str(py), str(folder)
    for b in clone._ALL:
        monkeypatch.setattr(b, "_status", "idle")
        monkeypatch.setattr(b, "_runtime", runtime)
        monkeypatch.setattr(b, "ran_short", False)
    for b, status in ((OMNIVOICE, "ready"), (HOLOS, "idle")):
        monkeypatch.setattr(b, "_status", status)
        monkeypatch.setattr(b, "_runtime", runtime)
        monkeypatch.setattr(b, "_client", None)
    for attr, value in (("_absent", False), ("_paused", False), ("ran_short", False)):
        monkeypatch.setattr(OMNIVOICE, attr, value)
    monkeypatch.setattr(HOLOS, "_loaded_once", True)
    monkeypatch.setattr(components, "_off", set())
    return runtime


@pytest.fixture
def ctx(tmp_path, all_installed):
    data = config.DataDir(tmp_path / "data")
    data.ensure()
    return types.SimpleNamespace(
        data_dir=data.root,
        runtime=all_installed,
        device={"backend": "cpu", "name": "CPU", "vram_gb": 0.0},
        emit=lambda *a, **k: None,
    )


def only(monkeypatch, *names):
    for b in clone._ALL:
        monkeypatch.setattr(b, "_status", "idle" if b.name in names else "missing")


def refusal(fn, *args):
    async def call():
        out = fn(*args)
        return await out if asyncio.iscoroutine(out) else out

    with pytest.raises(EngineError) as e:
        asyncio.run(call())
    return e.value


def is_about(error, label):
    return (error.reason, error.message) == ("commercial", i18n.t("licence.model", model=label))


def test_commercial_never_picks_a_blocked_model(all_installed):
    spoken = backends.languages()
    licence.load(NUMBER)
    for lang in spoken:
        picked = backends.for_language(lang)
        assert picked is None or picked.name not in BLOCKED
        assert tts.speech_language({"language": lang})[1].name not in BLOCKED
    assert "omnivoice" not in [b.name for b in backends.selectable()]


def test_personal_mode_picks_as_before(all_installed):
    assert backends.for_language("uk") is HOLOS
    assert backends.for_language("en") is OMNIVOICE
    assert tts.speech_language({"language": "uk", "model": "omnivoice"})[1] is HOLOS


def test_asking_for_omnivoice_by_name_says_why(all_installed, ctx):
    licence.load(NUMBER)
    for error in (
        refusal(tts.speech_language, {"language": "en", "model": "omnivoice"}),
        refusal(tts.speech_language, {"language": "uk", "model": "omnivoice"}),
        refusal(handlers._model, {"model": "omnivoice"}),
        refusal(design.voices_design, ctx, {"model": "omnivoice", "language": "en", "text": "Hi"}),
    ):
        assert error.code == "bad_request" and is_about(error, "OmniVoice")
        assert "not installed" not in error.message


def test_omnivoice_refuses_to_speak_even_when_called_directly(all_installed, tmp_path, monkeypatch):
    class Client:
        async def call(self, *a, **k):
            raise AssertionError("the worker was asked")

    for b in (OMNIVOICE, HOLOS):
        monkeypatch.setattr(b, "_client", Client())
    licence.load(NUMBER)
    params = SynthParams(out_path=tmp_path / "a.wav")
    assert is_about(refusal(OMNIVOICE.synthesize, "Hi", "en", "ref.wav", params), "OmniVoice")
    assert is_about(refusal(OMNIVOICE.design, "Hi", "en", "male", tmp_path / "a.wav"), "OmniVoice")
    asyncio.run(OMNIVOICE.warm("ref.wav"))
    assert is_about(refusal(HOLOS.synthesize, "Привіт", "uk", "ref.wav", params), "HolosTTS")
    assert is_about(refusal(HOLOS.stress, "Привіт"), "HolosTTS")
    asyncio.run(HOLOS.warm("ref.wav"))


def test_a_blocked_model_is_not_loaded_at_start(all_installed, monkeypatch):
    async def loaded(*a, **k):
        raise AssertionError("the model was loaded")

    monkeypatch.setattr(OMNIVOICE, "_call", loaded)
    licence.load(NUMBER)
    asyncio.run(OMNIVOICE.load(all_installed))
    asyncio.run(HOLOS.load(all_installed))
    assert (OMNIVOICE.status(), HOLOS.status()) == ("missing", "missing")


def test_a_blocked_model_is_not_warmed_up(ctx, monkeypatch):
    async def warmed(*a, **k):
        raise AssertionError("the model was warmed up")

    for b in (OMNIVOICE, HOLOS):
        for op in ("_call", "warm", "synthesize"):
            monkeypatch.setattr(b, op, warmed)
    monkeypatch.setattr(tts, "_warm_up", warmed)
    monkeypatch.setattr(tts, "_prewarm_redub", lambda: None)
    heard = []

    async def inspect(ref, detect=True):
        heard.append(Path(ref).name)
        return "uk"

    monkeypatch.setattr(OMNIVOICE, "inspect", inspect)
    data = config.data_dir(ctx)
    data.voice("anna").mkdir(parents=True)
    (data.voice("anna") / "voice.json").write_text('{"id": "anna", "name": "Anna", "language": "uk"}')
    sf.write(data.reference("anna"), np.zeros(24000, np.float32), 24000)
    licence.load(NUMBER)

    async def run():
        monkeypatch.setattr(tts, "_SETTLED", None)
        await tts.load_models(ctx)
        assert tts.models_status()["tts"] == "ready"
        assert (await tts.voices_warm(ctx, {"id": "anna"}))["warming"] is True
        while tts._WARMING:
            await asyncio.sleep(0)

    asyncio.run(run())
    assert heard == ["reference.wav"]


def test_a_blocked_model_is_no_fallback_when_the_others_run_short(all_installed, monkeypatch):
    for b in clone._ALL:
        monkeypatch.setattr(b, "ran_short", True)
    assert backends.for_language("en") is OMNIVOICE
    licence.load(NUMBER)
    assert backends.for_language("en") in clone._ALL


def test_turned_off_parts_are_remembered_across_modes(tmp_path, monkeypatch):
    monkeypatch.setattr(components, "_off", set())
    file = tmp_path / components.FILE
    file.write_text('{"off": ["training"]}')
    before = file.read_bytes()
    licence.load(NUMBER)
    components.load(tmp_path)
    assert components.off("training") and components.off("omnivoice") and components.off("ukrainian")
    assert components.turned_off() == ["training"]
    assert components.blocked("omnivoice") and not components.blocked("training")
    licence.load(None)
    components.load(tmp_path)
    assert components.off("training") and not components.off("omnivoice") and not components.blocked("omnivoice")
    assert file.read_bytes() == before


def test_components_set_still_keeps_one_usable_model(ctx, monkeypatch):
    only(monkeypatch, "voxcpm")
    licence.load(NUMBER)
    error = refusal(components.components_set, ctx, {"id": "voxcpm", "on": False})
    assert error.message == i18n.t("components.one_model_stays")
    assert not (ctx.data_dir / components.FILE).exists()
    asyncio.run(components.components_set(ctx, {"id": "training", "on": False}))
    assert json.loads((ctx.data_dir / components.FILE).read_text()) == {"off": ["training"]}
    licence.load(None)
    assert asyncio.run(components.components_set(ctx, {"id": "voxcpm", "on": False}))["off"] == ["training", "voxcpm"]


def test_whisper_still_hears_a_clip(all_installed, monkeypatch):
    asked = []

    class Client:
        async def call(self, op, params, **kw):
            asked.append(op)
            return {"language": "en"}

    monkeypatch.setattr(OMNIVOICE, "_ensure_client", lambda runtime: Client())
    licence.load(NUMBER)
    asyncio.run(OMNIVOICE.load(all_installed))
    assert asyncio.run(OMNIVOICE.inspect("clip.wav")) == "en"
    assert asked == ["inspect"]


def test_workers_get_no_ukrainian_stress_dictionary(monkeypatch):
    monkeypatch.setenv("MIMVOX_STRESS_AUTO", "all")
    assert workerproc.child_env()["MIMVOX_STRESS_AUTO"] == "all"
    licence.load(NUMBER)
    assert workerproc.child_env()["MIMVOX_STRESS_AUTO"] == ""


def test_stress_marks_are_refused_with_the_reason(ctx):
    licence.load(NUMBER)
    assert is_about(refusal(tts.text_stress, ctx, {"text": "Привіт"}), "HolosTTS")


def test_a_design_take_is_not_read_again_by_a_blocked_model(ctx, tmp_path):
    licence.load(NUMBER)
    stressed = design._exact_stress(ctx, config.data_dir(ctx), "Привіт", tmp_path / "a.wav", tmp_path / "b.wav")
    assert asyncio.run(stressed) is False


def test_a_missing_model_is_answered_with_one_that_can_be_used(ctx, monkeypatch):
    only(monkeypatch)
    licence.load(NUMBER)
    errors = {
        lang: refusal(tts.speech_language, {"language": lang, "model": "auto"}).message for lang in ("uk", "he", "be")
    }
    assert "dots.tts" in errors["be"] and "Belarusian" in errors["be"]
    assert any(b.label in errors["uk"] for b in (clone.ZONOS, clone.DOTS))
    assert "VoxCPM2" in errors["he"]
    voice = handlers._Voice.__new__(handlers._Voice)
    voice.model = "auto"
    errors["redub"] = refusal(voice.backend, "be").message
    errors["respeak"] = refusal(handlers._speak_language, {"language": "be"}, []).message
    errors["target"] = refusal(handlers.target_language, "uk", "translate_to").message
    errors["reference"] = refusal(reference._speech_language, "be").message
    errors["design"] = refusal(design._designer, "auto", "en").message
    assert all("Settings > Modules" in m and "OmniVoice" not in m for m in errors.values())
    assert "VoxCPM2" in errors["design"]


def test_the_answer_is_in_the_language_of_the_client(ctx, monkeypatch):
    only(monkeypatch)
    licence.load(NUMBER)

    async def ask():
        i18n.set_language("uk")
        tts.speech_language({"language": "be"})

    message = refusal(ask).message
    assert "dots.tts" in message and "Налаштування > Модулі" in message


def test_no_model_is_advised_where_none_may_be_used(ctx, monkeypatch):
    monkeypatch.setattr(native, "clips", dict)
    licence.load(NUMBER)
    error = refusal(design._designer, "auto", "uk")
    assert "Ukrainian" in error.message and "Modules" not in error.message and "OmniVoice" not in error.message


def test_a_model_that_cannot_design_is_answered_without_blocked_ones(ctx):
    licence.load(NUMBER)
    message = refusal(design._designer, "chatterbox", "en").message
    assert "VoxCPM2" in message and "OmniVoice" not in message


def test_warming_a_voice_without_a_usable_model_names_one(ctx, monkeypatch):
    only(monkeypatch)
    data = config.data_dir(ctx)
    data.voice("anna").mkdir(parents=True)
    (data.voice("anna") / "voice.json").write_text('{"id": "anna", "name": "Anna", "language": "be"}')
    sf.write(data.reference("anna"), np.zeros(24000, np.float32), 24000)
    licence.load(NUMBER)
    error = refusal(tts.voices_warm, ctx, {"id": "anna"})
    assert error.code == "not_ready" and "dots.tts" in error.message


def test_hello_says_the_mode_and_what_it_leaves_out(ctx, monkeypatch):
    monkeypatch.setattr(components, "_off", {"ukrainian", "zonos"})
    personal = server.hello_info(ctx)
    assert (personal["commercial"], personal["licence"]) == (False, None)
    assert personal["components_blocked"] == [] and personal["speech_models_blocked"] == []
    assert personal["components_off"] == ["ukrainian", "zonos"]
    was = next(m for m in personal["speech_models"] if m["id"] == "omnivoice")

    licence.load(NUMBER)
    hello = server.hello_info(ctx)
    assert (hello["commercial"], hello["licence"]) == (True, "MVX-0427193")
    assert hello["components_blocked"] == ["omnivoice", "ukrainian"]
    assert hello["components_off"] == ["zonos"]
    assert not {"omnivoice", "ukrainian", "zonos"} & set(hello["components"])
    assert hello["speech_models_blocked"] == [{**was, "auto": []}]
    assert "omnivoice" not in [m["id"] for m in hello["speech_models"]]
    assert {lang for m in hello["speech_models"] for lang in m["auto"]} == {x["code"] for x in hello["languages"]}


def test_a_blocked_model_the_user_turned_off_is_not_offered(ctx, monkeypatch):
    monkeypatch.setattr(components, "_off", {"omnivoice"})
    licence.load(NUMBER)
    hello = server.hello_info(ctx)
    assert hello["components_blocked"] == ["omnivoice", "ukrainian"] and hello["components_off"] == []
    assert hello["speech_models_blocked"] == []


SERVE = ["serve", "--runtime", "r.toml", "--data-dir", "d"]


@pytest.mark.parametrize("number", ["0", "-5", "1048576", "abc", "", "1_000", "4.2", "４２"])
def test_an_invalid_licence_number_ends_serve(number, capsys, monkeypatch):
    monkeypatch.setattr(server.memguard, "enter_scope", lambda: pytest.fail("the engine started"))
    with pytest.raises(SystemExit) as e:
        server.main([*SERVE, f"--commercial={number}"])
    assert e.value.code == 2 and "1048575" in capsys.readouterr().err
    assert not licence.commercial()


@pytest.mark.parametrize(
    ("args", "number"), [([], 0), (["--commercial", "1"], 1), (["--commercial", "1048575"], 1048575)]
)
def test_serve_takes_the_licence_number(args, number, monkeypatch):
    class Started(Exception):
        pass

    def started():
        raise Started

    monkeypatch.setattr(server.memguard, "enter_scope", started)
    with pytest.raises(Started):
        server.main([*SERVE, *args])
    assert licence.number() == number


# Where a voice comes from


def clip(path, seconds=8.0, **tag):
    path.parent.mkdir(parents=True, exist_ok=True)
    rate = 44100
    speech_like(path, seconds, rate)
    if tag:
        audio_util.write_wav(path, sf.read(path, dtype="float32")[0], rate, **tag)
    return path


LONG_S = 20.0  # a recording gives the voice its sample only with 15 s of speech


def personal_result(path, seconds=8.0):
    return clip(path, seconds, ai_generated=audio_util.ai_tag(0))


def take(ctx, model, name="20261216-101010-000000001"):
    folder = design.folder(config.data_dir(ctx)) / name
    clip(folder / "voice.wav", ai_generated=audio_util.ai_tag(0))
    meta = {"path": "voice.wav", "reference": "voice.wav", "model": model, "exact_stress": False}
    (folder / "take.json").write_text(json.dumps(meta))
    return folder / "voice.wav"


def voice_from(ctx, path, **params):
    params = {"name": "Anna", "reference_path": str(path), **params}
    return voices.voices_import(ctx, params)["voice"]


def check(ctx, voice):
    asyncio.run(voices.check_commercial(config.data_dir(ctx), voice["id"]))


def is_refused(ctx, voice):
    error = refusal(voices.check_commercial, config.data_dir(ctx), voice["id"])
    return (error.code, error.reason, error.message) == ("bad_request", "personal_voice", i18n.t("licence.voice"))


def described(ctx, voice):
    return voices.describe(config.data_dir(ctx), voice["id"])


def meta_of(ctx, voice):
    return voices.read_meta(config.data_dir(ctx), voice["id"])


def test_a_voice_designed_with_omnivoice_is_refused(ctx):
    voice = voice_from(ctx, take(ctx, "omnivoice"))
    assert voice["not_commercial"] is True and voice["origin_unknown"] is False
    assert meta_of(ctx, voice)["designed_by"] == "omnivoice"
    check(ctx, voice)
    licence.load(NUMBER)
    assert is_refused(ctx, voice)


def test_a_voice_designed_with_voxcpm_is_allowed(ctx):
    voice = voice_from(ctx, take(ctx, "voxcpm"))
    assert voice["not_commercial"] is False and voice["origin_unknown"] is False
    assert meta_of(ctx, voice)["designed_by"] == "voxcpm"
    licence.load(NUMBER)
    check(ctx, voice)


def test_a_recorded_voice_is_allowed(ctx, tmp_path):
    by_clip = voice_from(ctx, clip(tmp_path / "me.wav"))
    recorded = voices.voices_create(ctx, {"name": "Me"})["voice"]
    assert recorded["origin_unknown"] is False
    add(ctx, recorded, 1, clip(tmp_path / "part.wav"))
    licence.load(NUMBER)
    for voice in (by_clip, recorded):
        assert described(ctx, voice)["not_commercial"] is False and described(ctx, voice)["origin_unknown"] is False
        check(ctx, voice)


def test_a_personal_result_used_as_a_sample_is_refused(ctx, tmp_path):
    voice = voice_from(ctx, personal_result(tmp_path / "result.wav"))
    assert voice["not_commercial"] is True and meta_of(ctx, voice)["designed_by"] == "unknown"
    licence.load(NUMBER)
    assert is_refused(ctx, voice)


def test_a_result_made_under_a_licence_is_allowed_as_a_sample(ctx, tmp_path):
    voice = voice_from(ctx, clip(tmp_path / "result.wav", ai_generated=audio_util.ai_tag(NUMBER)))
    licence.load(NUMBER)
    check(ctx, voice)


@pytest.mark.parametrize(
    ("side", "refused"),
    [
        ({"kind": "speak"}, True),
        ({"kind": "speak", "ai_generated": True, "licence": None}, True),
        ({"kind": "speak", "ai_generated": True, "licence": "MVX-0427193"}, False),
        ({"kind": "redub", "ai_generated": False}, False),
        ({"kind": "redub", "mode": "subtitles"}, False),
    ],
)
def test_the_sidecar_of_an_untagged_result_counts(ctx, tmp_path, side, refused):
    (tmp_path / "out.result.json").write_text(json.dumps(side))
    assert voice_from(ctx, clip(tmp_path / "out.wav"))["not_commercial"] is refused


def test_a_designed_sample_put_into_a_voice_is_refused(ctx, tmp_path):
    voice = voice_from(ctx, clip(tmp_path / "me.wav"), book="Novel", book_role="men")
    assert voice_from(ctx, take(ctx, "omnivoice"), into=voice["id"])["not_commercial"] is True
    assert voice_from(ctx, clip(tmp_path / "me2.wav"), into=voice["id"])["not_commercial"] is False


def add(ctx, voice, n, path):
    from mimvox_engine.dataset import store

    return store.dataset_add(ctx, {"voice_id": voice["id"], "part_index": n, "path": str(path)})


def test_one_recording_that_is_not_commercial_refuses_the_voice_until_it_is_removed(ctx, tmp_path):
    from mimvox_engine.dataset import store

    voice = voices.voices_create(ctx, {"name": "Me"})["voice"]
    add(ctx, voice, 1, clip(tmp_path / "me.wav"))
    add(ctx, voice, 2, personal_result(tmp_path / "result.wav"))
    assert described(ctx, voice)["not_commercial"] is True
    licence.load(NUMBER)
    assert is_refused(ctx, voice)
    store.dataset_remove(ctx, {"voice_id": voice["id"], "part_index": 2})
    assert described(ctx, voice)["not_commercial"] is False


def test_an_import_of_mixed_recordings_is_refused(ctx, tmp_path):
    folder = tmp_path / "parts"
    clip(folder / "part1.wav", LONG_S)
    personal_result(folder / "part2.wav")
    voice = voices.voices_import(ctx, {"name": "Mixed", "dataset_dir": str(folder)})["voice"]
    assert voice["not_commercial"] is True


def test_own_recordings_replace_a_designed_sample(ctx, tmp_path):
    voice = voice_from(ctx, take(ctx, "omnivoice"))
    add(ctx, voice, 1, clip(tmp_path / "me.wav", LONG_S))
    assert config.data_dir(ctx).reference(voice["id"]).is_file()
    assert meta_of(ctx, voice)["designed_by"] == "none" and described(ctx, voice)["not_commercial"] is False


def test_recording_over_a_voice_forgets_where_it_came_from(ctx, tmp_path):
    from mimvox_engine.dataset import store

    voice = voice_from(ctx, take(ctx, "omnivoice"))
    params = {"voice_id": voice["id"], "part_index": 1, "path": str(clip(tmp_path / "me.wav")), "start_over": True}
    store.dataset_add(ctx, params)
    assert described(ctx, voice)["not_commercial"] is False


def test_a_language_clip_that_is_not_commercial_refuses_the_voice_until_it_is_removed(ctx, tmp_path):
    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    path = str(personal_result(tmp_path / "result.wav"))
    reference.add_reference(ctx, {"id": voice["id"], "language": "pl", "path": path})
    assert described(ctx, voice)["not_commercial"] is True
    reference.remove_reference(ctx, {"id": voice["id"], "language": "pl"})
    assert described(ctx, voice)["not_commercial"] is False


def test_a_reference_from_media_takes_the_origin_of_its_files(ctx, tmp_path):
    from mimvox_engine.dataset import media_ref

    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    vdir = config.data_dir(ctx).voice(voice["id"])
    jobs = []
    job_ctx = types.SimpleNamespace(
        **{**vars(ctx), "emit": lambda event, data, job=None: jobs.append((event, data))},
    )

    def combine(*paths):
        jobs.clear()
        asyncio.run(media_ref._job(job_ctx, "job-1", voice["id"], vdir, list(paths), None, False))
        assert [d["applied"] for event, d in jobs if event == "voices.media.done"] == [True], jobs
        return described(ctx, voice)["not_commercial"]

    own, made = clip(tmp_path / "long.wav", 12.0), personal_result(tmp_path / "made.wav")
    assert combine(own, made) is True
    assert combine(own) is False


def test_combined_files_say_when_one_is_not_commercial(ctx, tmp_path):
    from mimvox_engine.dataset import media_ref

    own, made = clip(tmp_path / "me.wav"), personal_result(tmp_path / "made.wav")
    data = config.data_dir(ctx)
    for paths, origin in (([own, made], "unknown"), ([own], "none")):
        params = {"paths": [str(p) for p in paths], "remove_music": False}
        out = asyncio.run(media_ref.combine(ctx, params))
        assert voices.origin(data, out["path"]) == origin


def test_training_notes_what_the_model_learned_from(ctx, tmp_path):
    voice = voices.voices_create(ctx, {"name": "Me"})["voice"]
    vdir = config.data_dir(ctx).voice(voice["id"])
    add(ctx, voice, 1, clip(tmp_path / "me.wav"))
    assert voices.shared_origin(voices.part_origins(vdir)) == "none"
    add(ctx, voice, 2, personal_result(tmp_path / "result.wav"))
    assert voices.shared_origin(voices.part_origins(vdir)) == "unknown"


def test_a_model_trained_on_a_result_stays_refused(ctx, tmp_path):
    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    data = config.data_dir(ctx)
    voices.update_meta(data, voice["id"], lambda m: m.update(trained_on="unknown"))
    assert described(ctx, voice)["not_commercial"] is True


def old_voice(ctx, vid="old", **meta):
    """As a version before ``designed_by`` left it."""
    data = config.data_dir(ctx)
    data.voice(vid).mkdir(parents=True)
    (data.voice(vid) / "voice.json").write_text(json.dumps({"id": vid, "name": "Old", "language": "en", **meta}))
    clip(data.reference(vid))
    return {"id": vid}


def test_an_older_voice_is_refused_in_commercial_mode_until_its_origin_is_told(ctx):
    voice = old_voice(ctx)
    assert described(ctx, voice)["origin_unknown"] is True and described(ctx, voice)["not_commercial"] is False
    assert "designed_by" not in meta_of(ctx, voice)
    check(ctx, voice)
    licence.load(NUMBER)
    error = refusal(voices.check_commercial, config.data_dir(ctx), "old")
    assert (error.code, error.reason, error.detail) == ("bad_request", "voice_origin_unknown", "old")
    assert error.message == i18n.t("voices.origin_unknown", voice="Old")
    voices.voices_rename(ctx, {"id": "old", "designed_by": "none"})
    check(ctx, voice)
    voices.voices_rename(ctx, {"id": "old", "designed_by": "unknown"})
    assert is_refused(ctx, voice)


def test_the_refusal_says_in_every_language_how_to_answer():
    for code in i18n.LANGUAGES:
        said = i18n._table(code)["voices.origin_unknown"]
        assert all(word in said for word in ("{voice}", "voices.rename", "designed_by", '"none"', '"unknown"')), code


def test_a_voice_known_to_be_personal_is_not_asked_about(ctx, tmp_path, unreadable_tags):
    voice = voice_from(ctx, take(ctx, "omnivoice"))
    unreadable_tags(True)
    reference.add_reference(ctx, {"id": voice["id"], "language": "pl", "path": str(clip(tmp_path / "pl.wav"))})
    unreadable_tags(False)
    assert described(ctx, voice)["origin_unknown"] is True
    licence.load(NUMBER)
    assert is_refused(ctx, voice)


@pytest.mark.parametrize(("make", "reason"), [("old", "voice_origin_unknown"), ("designed", "personal_voice")])
def test_every_use_of_a_voice_is_refused_in_commercial_mode(ctx, tmp_path, make, reason):
    from mimvox_engine import book
    from mimvox_engine.training import handlers as training

    vid = old_voice(ctx)["id"] if make == "old" else voice_from(ctx, take(ctx, "omnivoice"))["id"]
    own = voice_from(ctx, clip(tmp_path / "me.wav"))["id"]
    data = config.data_dir(ctx)
    paused = {"epoch": 1, "total_epochs": 9}
    voices.update_meta(data, vid, lambda m: m.update(training_paused=paused))
    media = str(clip(tmp_path / "talk.wav"))
    licence.load(NUMBER)

    def a_book(**voices_of_it):
        settings = book._settings({"voice_id": own, "language": "en", **voices_of_it})
        return book._create(data, "Novel", None, None, [{"title": "One", "text": "Hi.", "words": 1}], settings)["id"]

    chapters = [{"title": "Two", "text": "Hello there."}]
    by_narrator, by_role, by_own = a_book(voice_id=vid), a_book(voices={"men": vid}), a_book()
    speech = {"voice_id": vid, "path": media, "target_language": "pl"}
    lines = [{"start": 0.0, "end": 1.0, "text": "Hi."}]
    for name, fn, params in (
        ("speak", tts.tts_generate, {"text": "Hi", "voice_id": vid, "language": "en"}),
        ("book", book.book_start, {"title": "New", "chapters": chapters, "voice_id": vid, "language": "en"}),
        ("resume", book.book_resume, {"id": by_narrator}),
        ("resume, role", book.book_resume, {"id": by_role}),
        ("resume with", book.book_resume, {"id": by_own, "voice_id": vid}),
        ("add", book.book_add, {"id": by_own, "chapters": chapters, "voice_id": vid}),
        ("reread", book.book_reread, {"id": by_own, "voices": {"women": vid}}),
        ("settings", book.book_settings, {"id": by_own, "voice_id": vid}),
        ("dub", handlers.redub_dub, speech),
        ("convert", handlers.redub_render, {"voice_id": vid, "path": media, "mode": "convert"}),
        ("respeak", handlers.redub_render, {"voice_id": vid, "path": media, "mode": "respeak", "segments": lines}),
        ("train", training.train_start, {"voice_id": vid, "restart": True}),
        ("train on", training.train_resume, {"voice_id": vid}),
    ):
        assert refusal(fn, ctx, params).reason == reason, name


def test_an_older_voice_with_recordings_is_the_users_own(ctx):
    voice = old_voice(ctx)
    clip(config.data_dir(ctx).voice("old") / "dataset" / "part1.wav")
    assert described(ctx, voice)["origin_unknown"] is False
    trained = old_voice(ctx, "trained", trained=True, trained_at="2026-01-03T10:00:00")
    preset = old_voice(ctx, "read", preset="quick")
    imported = old_voice(ctx, "imported", trained=True, imported=True)
    assert [described(ctx, v)["origin_unknown"] for v in (trained, preset, imported)] == [False, False, True]


def test_an_export_keeps_that_the_voice_was_recorded(ctx):
    voice = old_voice(ctx)
    part = clip(config.data_dir(ctx).voice("old") / "dataset" / "part1.wav")
    for known in (True, False):
        bundle = voices.voices_export(ctx, {"id": voice["id"]})["path"]
        assert voices.voices_import(ctx, {"bundle": str(bundle)})["voice"]["origin_unknown"] is not known
        part.unlink(missing_ok=True)


def test_a_bundle_carries_the_origin(ctx):
    bundle = voices.voices_export(ctx, {"id": voice_from(ctx, take(ctx, "omnivoice"))["id"]})["path"]
    assert voices.voices_import(ctx, {"bundle": str(bundle)})["voice"]["not_commercial"] is True


@pytest.mark.parametrize("strange", [5, ["omnivoice"], {"a": 1}, None])
def test_a_strange_origin_in_voice_json_breaks_nothing(ctx, strange):
    voice = old_voice(ctx, designed_by=strange, clips_designed_by=strange, trained_on=strange)
    assert described(ctx, voice)["not_commercial"] is False


def test_the_user_can_answer_where_an_older_voice_came_from(ctx):
    voice = old_voice(ctx)

    def answer(value):
        return voices.voices_rename(ctx, {"id": voice["id"], "designed_by": value})["voice"]

    yes = answer("unknown")
    assert yes["name"] == "Old" and yes["not_commercial"] is True and yes["origin_unknown"] is False
    no = answer("none")
    assert no["not_commercial"] is False and no["origin_unknown"] is False
    assert refusal(answer, "omnivoice").code == "bad_request"


def test_an_answer_does_not_replace_what_the_engine_knows(ctx):
    voice = voice_from(ctx, take(ctx, "omnivoice"))
    error = refusal(voices.voices_rename, ctx, {"id": voice["id"], "designed_by": "none"})
    assert error.code == "bad_request"
    assert described(ctx, voice)["not_commercial"] is True


def test_takes_say_whether_they_can_be_used(ctx):
    take(ctx, "voxcpm", "20261216-101010-000000001")
    take(ctx, "omnivoice", "20261216-101011-000000001")
    takes = design.voices_design_takes(ctx, {})["takes"]
    assert [(t["model"], t["not_commercial"]) for t in takes] == [("omnivoice", True), ("voxcpm", False)]


@pytest.mark.parametrize(
    ("stored", "said"), [({}, None), ({"licence": None}, None), ({"licence": "MVX-0427193"}, "MVX-0427193")]
)
def test_takes_say_under_which_licence_they_were_made(ctx, stored, said):
    file = take(ctx, "voxcpm").with_name("take.json")
    file.write_text(json.dumps(json.loads(file.read_text()) | stored))
    assert [t["licence"] for t in design.voices_design_takes(ctx, {})["takes"]] == [said]


def test_the_transcript_sidecar_name_is_no_origin(ctx, tmp_path):
    path = clip(tmp_path / "me.wav")
    path.with_suffix(reflang.SIDECAR_SUFFIX).write_text("{}")
    assert voices.origin(config.data_dir(ctx), path) == "none"


# Copies of a voice's speech


def uploaded(tmp_path, path, name="copy.wav"):
    """The file as a client downloads and uploads it: nothing but its bytes."""
    out = tmp_path / "uploads" / name
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(Path(path).read_bytes())
    return out


def origin(ctx, path):
    return voices.origin(config.data_dir(ctx), path)


def untagged(path):
    """As a version that wrote no tag left it."""
    y, sr = sf.read(path, dtype="float32")
    sf.write(path, y, sr, subtype="PCM_16")
    return path


def mixed_voice(ctx, tmp_path):
    """Part 1 is the user's own, part 2 a Personal result."""
    voice = voices.voices_create(ctx, {"name": "Mixed"})["voice"]
    add(ctx, voice, 1, clip(tmp_path / "me.wav", LONG_S))
    add(ctx, voice, 2, personal_result(tmp_path / "result.wav", LONG_S))
    return voice, config.data_dir(ctx).voice(voice["id"])


def test_a_copy_of_a_designed_sample_is_refused_on_disk_and_uploaded(ctx, tmp_path):
    voice = voice_from(ctx, take(ctx, "omnivoice"))
    ref = config.data_dir(ctx).reference(voice["id"])
    assert voice_from(ctx, uploaded(tmp_path, ref))["not_commercial"] is True
    assert origin(ctx, untagged(ref)) == "omnivoice"
    assert voice_from(ctx, ref)["not_commercial"] is True
    other = voice_from(ctx, clip(tmp_path / "me.wav"))
    voice_from(ctx, ref, into=other["id"])
    assert origin(ctx, uploaded(tmp_path, config.data_dir(ctx).reference(other["id"]))) == "unknown"


def test_a_copy_of_the_users_own_sample_carries_no_tag(ctx, tmp_path):
    for path in (clip(tmp_path / "me.wav"), take(ctx, "voxcpm")):
        ref = config.data_dir(ctx).reference(voice_from(ctx, path)["id"])
        assert voices.media.own_tag(ref) is None
        assert voice_from(ctx, ref)["not_commercial"] is False


def test_copies_of_recordings_keep_their_own_origin(ctx, tmp_path):
    _voice, vdir = mixed_voice(ctx, tmp_path)
    for n, made_by, refused in ((1, "none", False), (2, "unknown", True)):
        part = vdir / "dataset" / f"part{n}.wav"
        assert origin(ctx, uploaded(tmp_path, part)) == made_by
        assert origin(ctx, untagged(part)) == made_by
        assert voice_from(ctx, part)["not_commercial"] is refused


def test_a_recording_without_its_noise_keeps_its_origin(ctx, tmp_path):
    from mimvox_engine.dataset import store

    _voice, vdir = mixed_voice(ctx, tmp_path)
    store._swap_clean(vdir, 2, clip(tmp_path / "denoised.wav", LONG_S))
    for folder in ("dataset", "original"):
        part = vdir / folder / "part2.wav"
        assert origin(ctx, uploaded(tmp_path, part)) == "unknown"
        assert origin(ctx, untagged(part)) == "unknown"


def test_a_sample_cut_from_a_recording_keeps_its_origin(ctx, tmp_path):
    voice, vdir = mixed_voice(ctx, tmp_path)
    for n, made_by in ((2, "unknown"), (1, "none")):
        reference.set_reference(ctx, {"id": voice["id"], "part": n, "start_s": 1.0, "end_s": 17.0})
        assert meta_of(ctx, voice)["designed_by"] == made_by
        assert origin(ctx, uploaded(tmp_path, vdir / "reference.wav")) == made_by


def test_a_preview_of_a_sample_keeps_its_origin(ctx, tmp_path):
    voice, _vdir = mixed_voice(ctx, tmp_path)
    found = reference.reference_candidates(ctx, {"id": voice["id"]})["candidates"]
    by_part = {c["part"]: c["preview_path"] for c in found}
    assert origin(ctx, by_part[1]) == "none"
    assert origin(ctx, by_part[2]) == "unknown"
    assert origin(ctx, uploaded(tmp_path, by_part[2])) == "unknown"


def test_a_language_clip_keeps_its_origin(ctx, tmp_path):
    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    result = personal_result(tmp_path / "result.wav")
    for code, path in (("pl", result), ("de", tmp_path / "me.wav")):
        reference.add_reference(ctx, {"id": voice["id"], "language": code, "path": str(path)})
    vdir = config.data_dir(ctx).voice(voice["id"])
    for code, made_by in (("pl", "unknown"), ("de", "none")):
        ref = vdir / f"reference_{code}.wav"
        assert origin(ctx, uploaded(tmp_path, ref)) == made_by
        assert origin(ctx, untagged(ref)) == made_by


def from_media(ctx, voice, *paths, language=None):
    from mimvox_engine.dataset import media_ref

    said = []
    job_ctx = types.SimpleNamespace(**{**vars(ctx), "emit": lambda event, data, job=None: said.append((event, data))})
    vdir = config.data_dir(ctx).voice(voice["id"])
    asyncio.run(media_ref._job(job_ctx, "job-1", voice["id"], vdir, list(paths), language, False))
    assert [d["applied"] for event, d in said if event == "voices.media.done"] == [True], said
    return vdir


def test_the_media_pool_and_what_is_cut_from_it_keep_their_origin(ctx, tmp_path):
    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    vdir = from_media(ctx, voice, personal_result(tmp_path / "made.wav", 12.0))
    found = reference.reference_candidates(ctx, {"id": voice["id"]})["candidates"]
    previews = [c["preview_path"] for c in found if c["source"] == "media"]
    assert previews
    for path in (vdir / "reference_media.wav", vdir / "reference.wav", previews[0]):
        assert origin(ctx, uploaded(tmp_path, path)) == "unknown"
    assert origin(ctx, untagged(vdir / "reference_media.wav")) == "unknown"


def test_an_older_media_pool_is_not_called_a_recording(ctx, tmp_path):
    from mimvox_engine.dataset import store

    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    vdir = from_media(ctx, voice, clip(tmp_path / "long.wav", 12.0))
    assert meta_of(ctx, voice)["designed_by"] == "none"
    meta = store._load_meta(vdir)
    del meta["media"]["designed_by"]
    store._save_meta(vdir, meta)
    cut = {"id": voice["id"], "source": "media", "start_s": 1.0, "end_s": 9.0}
    reference.set_reference(ctx, cut)
    assert "designed_by" not in meta_of(ctx, voice)
    assert origin(ctx, vdir / "reference_media.wav") is None
    assert origin(ctx, vdir / "reference.wav") is None


def test_a_model_taken_from_a_voice_keeps_what_it_learned_from(ctx, tmp_path):
    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    data = config.data_dir(ctx)
    pth = data.rvc_model(voice["id"])[0]
    pth.parent.mkdir(parents=True, exist_ok=True)
    pth.write_bytes(b"x")
    voices.update_meta(data, voice["id"], lambda m: m.update(trained=True, trained_on="unknown"))
    assert origin(ctx, pth) == "unknown"


def stressed_take(ctx, model="voxcpm"):
    ref = take(ctx, model)
    speech = clip(ref.parent / "speech.wav", ai_generated=audio_util.ai_tag(0))
    meta = json.loads((ref.parent / "take.json").read_text())
    (ref.parent / "take.json").write_text(json.dumps({**meta, "path": "speech.wav", "exact_stress": True}))
    return ref, speech


def test_what_holostts_read_in_a_take_is_not_the_designers(ctx):
    ref, speech = stressed_take(ctx)
    assert origin(ctx, ref) == "voxcpm"
    for tagged in (True, False):
        path = speech if tagged else untagged(speech)
        assert licence.not_commercial(origin(ctx, path))
        assert voice_from(ctx, path)["not_commercial"] is True


def test_another_file_in_a_take_keeps_its_own_tag(ctx):
    ref = take(ctx, "voxcpm")
    assert origin(ctx, personal_result(ref.parent / "other.wav")) == "unknown"
    assert origin(ctx, clip(ref.parent / "mine.wav")) == "none"


def test_a_tag_is_not_overridden_by_the_voice_it_lies_in(ctx, tmp_path):
    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    ref = config.data_dir(ctx).reference(voice["id"])
    personal_result(ref)
    assert origin(ctx, ref) == "unknown"


# Bundles


def through_a_bundle(ctx, voice):
    bundle = voices.voices_export(ctx, {"id": voice["id"]})["path"]
    return voices.voices_import(ctx, {"bundle": str(bundle)})["voice"]


def test_a_bundle_keeps_that_a_recording_was_not_commercial(ctx, tmp_path):
    voice, _vdir = mixed_voice(ctx, tmp_path)
    reference.set_reference(ctx, {"id": voice["id"], "part": 1, "start_s": 1.0, "end_s": 17.0})
    assert meta_of(ctx, voice)["designed_by"] == "none" and described(ctx, voice)["not_commercial"] is True
    again = through_a_bundle(ctx, through_a_bundle(ctx, voice))
    assert again["not_commercial"] is True
    licence.load(NUMBER)
    assert is_refused(ctx, again)
    assert voice_from(ctx, clip(tmp_path / "new.wav"), into=again["id"])["not_commercial"] is False


def older_bundle(ctx, vid, **meta):
    """The bundle of a version before ``designed_by``: the same archive with voice.json as it is on disk."""
    from mimvox_engine import voicebundle

    voice = old_voice(ctx, vid, **meta)
    vdir = config.data_dir(ctx).voice(vid)
    clip(vdir / "dataset" / "part1.wav")
    members = {
        "reference.wav": (vdir / "reference.wav").read_bytes(),
        "voice.json": voicebundle._canonical(json.loads((vdir / "voice.json").read_text())),
    }
    files = [{"path": n, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in members.items()]
    manifest = {"format": "mimvox-voice", "version": 1, "id": vid, "name": "Old", "files": files}
    path = ctx.data_dir / f"{vid}.mimvoice"
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in {**members, "manifest.json": voicebundle._canonical(manifest)}.items():
            zf.writestr(voicebundle._zipinfo(name, len(data)), data)
    return voice, {"path": path, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


@pytest.mark.parametrize("meta", [{"trained": True, "trained_at": "2026-01-03T10:00:00"}, {"preset": "quick"}])
def test_an_older_voice_gives_the_bundle_it_gave_before(ctx, meta):
    voice, before = older_bundle(ctx, "older", **meta)
    assert voices.voices_export(ctx, {"id": "older"})["sha256"] == before["sha256"]
    pathcheck.remove_tree(config.data_dir(ctx).voice("older"))
    imported = voices.voices_import(ctx, {"bundle": str(before["path"])})["voice"]
    assert imported["id"] == voice["id"] and imported["origin_unknown"] is False
    assert voices.voices_export(ctx, {"id": "older"})["sha256"] == before["sha256"]


def test_only_recordings_change_the_bundle_of_an_older_voice(ctx):
    _voice, before = older_bundle(ctx, "older")
    now = voices.voices_export(ctx, {"id": "older"})
    assert now["sha256"] != before["sha256"]
    pathcheck.remove_tree(config.data_dir(ctx).voice("older"))
    voices.voices_import(ctx, {"bundle": str(now["path"])})
    assert voices.voices_export(ctx, {"id": "older"})["sha256"] == now["sha256"]


def test_the_recordings_do_not_tell_for_a_sample_from_older_media(ctx):
    from mimvox_engine import voicebundle
    from mimvox_engine.dataset import store

    old_voice(ctx)
    vdir = config.data_dir(ctx).voice("old")
    clip(vdir / "dataset" / "part1.wav")
    store._save_meta(vdir, {"version": 1, "parts": {}, "reference": {"source": "media", "manual": True}})
    voices.voices_export(ctx, {"id": "old", "dest": str(ctx.data_dir / "old.mimvoice")})
    with zipfile.ZipFile(ctx.data_dir / "old.mimvoice") as zf:
        assert zf.read("voice.json") == voicebundle._canonical(json.loads((vdir / "voice.json").read_text()))


# Files whose tags could not be read


@pytest.fixture
def unreadable_tags(monkeypatch):
    def broken(*a, **k):
        raise EngineError("internal", "timed out", "ffmpeg timed out")

    def switch(on):
        monkeypatch.setattr(voices.media, "ffprobe_path", lambda: Path("ffprobe"))
        monkeypatch.setattr(voices.media, "_run", broken if on else RUN)

    return switch


RUN = voices.media._run


def test_a_failed_read_of_the_tags_is_logged_and_no_evidence(ctx, tmp_path, unreadable_tags, caplog):
    path = clip(tmp_path / "me.wav")
    unreadable_tags(True)
    assert origin(ctx, path) is None
    assert "me.wav" in caplog.text
    voice = voice_from(ctx, path)
    assert "designed_by" not in meta_of(ctx, voice)
    assert voice["origin_unknown"] is True and voice["not_commercial"] is False


def test_ffprobe_that_fails_is_no_evidence(ctx, tmp_path, monkeypatch):
    failed = types.SimpleNamespace(returncode=1, stdout=b"{}", stderr=b"broken")
    path = clip(tmp_path / "me.wav")
    monkeypatch.setattr(voices.media, "ffprobe_path", lambda: Path("ffprobe"))
    monkeypatch.setattr(voices.media, "_run", lambda *a, **k: failed)
    assert origin(ctx, path) is None


def test_a_broken_sidecar_is_no_evidence(ctx, tmp_path):
    (tmp_path / "out.result.json").write_text("{")
    assert origin(ctx, clip(tmp_path / "out.wav")) is None


def test_unread_tags_of_every_source_are_asked_about_and_answered(ctx, tmp_path, unreadable_tags):
    own = clip(tmp_path / "me.wav", LONG_S)
    recorded = voices.voices_create(ctx, {"name": "Recorded"})["voice"]
    with_clip, media = voice_from(ctx, own), voice_from(ctx, own)
    unreadable_tags(True)
    add(ctx, recorded, 1, own)
    reference.add_reference(ctx, {"id": with_clip["id"], "language": "pl", "path": str(clip(tmp_path / "pl.wav"))})
    from_media(ctx, media, clip(tmp_path / "media.wav", 12.0))
    unreadable_tags(False)
    for voice in (recorded, with_clip, media):
        assert described(ctx, voice)["origin_unknown"] is True, voice["name"]
        assert through_a_bundle(ctx, voice)["origin_unknown"] is True
        for value, refused in (("unknown", True), ("none", False), ("unknown", True)):
            told = voices.voices_rename(ctx, {"id": voice["id"], "designed_by": value})["voice"]
            assert told["origin_unknown"] is False and told["not_commercial"] is refused


def test_a_copy_of_a_file_whose_tags_were_not_read_is_asked_about_too(ctx, tmp_path, unreadable_tags):
    from mimvox_engine.dataset import media_ref

    own = clip(tmp_path / "me.wav")
    unreadable_tags(True)
    voice = voice_from(ctx, own)
    out = asyncio.run(media_ref.combine(ctx, {"paths": [str(own)], "remove_music": False}))
    unreadable_tags(False)
    for path in (config.data_dir(ctx).reference(voice["id"]), out["path"]):
        assert origin(ctx, uploaded(tmp_path, path)) is None


def test_an_answer_about_one_clip_changes_nothing_the_engine_knows(ctx, tmp_path, unreadable_tags):
    voice = voice_from(ctx, take(ctx, "omnivoice"))
    unreadable_tags(True)
    reference.add_reference(ctx, {"id": voice["id"], "language": "pl", "path": str(clip(tmp_path / "pl.wav"))})
    unreadable_tags(False)
    told = voices.voices_rename(ctx, {"id": voice["id"], "designed_by": "none"})["voice"]
    assert told["not_commercial"] is True and meta_of(ctx, voice)["designed_by"] == "omnivoice"


@pytest.mark.parametrize(("value", "refused"), [("unknown", True), ("none", False)])
def test_one_answer_settles_an_older_voice_with_an_unread_clip(ctx, tmp_path, unreadable_tags, value, refused):
    voice = old_voice(ctx)
    unreadable_tags(True)
    reference.add_reference(ctx, {"id": "old", "language": "pl", "path": str(clip(tmp_path / "pl.wav"))})
    unreadable_tags(False)
    assert described(ctx, voice)["origin_unknown"] is True
    for answer, not_commercial in ((value, refused), ("none" if refused else "unknown", not refused)):
        told = voices.voices_rename(ctx, {"id": "old", "designed_by": answer})["voice"]
        assert told["origin_unknown"] is False and told["not_commercial"] is not_commercial
        for name in ("reference.wav", "reference_pl.wav"):
            assert origin(ctx, config.data_dir(ctx).voice("old") / name) == answer


def test_an_answer_covers_older_clips_and_the_media_pool(ctx, tmp_path, unreadable_tags):
    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    vdir = config.data_dir(ctx).voice(voice["id"])
    clip(vdir / "reference_de.wav")
    unreadable_tags(True)
    from_media(ctx, voice, clip(tmp_path / "media.wav", 12.0))
    unreadable_tags(False)
    voices.voices_rename(ctx, {"id": voice["id"], "designed_by": "unknown"})
    for name in ("reference_de.wav", "reference_media.wav"):
        assert origin(ctx, vdir / name) == "unknown"
    voices.voices_rename(ctx, {"id": voice["id"], "designed_by": "none"})
    cut = {"id": voice["id"], "source": "media", "start_s": 1.0, "end_s": 9.0}
    reference.set_reference(ctx, cut)
    assert described(ctx, voice)["origin_unknown"] is False and described(ctx, voice)["not_commercial"] is False


def test_an_older_language_clip_is_not_called_a_recording_and_not_asked_about(ctx, tmp_path):
    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    vdir = config.data_dir(ctx).voice(voice["id"])
    older = clip(vdir / "reference_pl.wav")
    assert origin(ctx, older) is None
    assert described(ctx, voice)["origin_unknown"] is False
    path = str(clip(tmp_path / "pl.wav"))
    reference.add_reference(ctx, {"id": voice["id"], "language": "pl", "path": path})
    assert origin(ctx, older) == "none"


def test_a_language_clip_from_an_older_media_pool_is_not_called_a_recording(ctx, tmp_path):
    from mimvox_engine.dataset import store

    voice = voice_from(ctx, clip(tmp_path / "me.wav"))
    vdir = from_media(ctx, voice, clip(tmp_path / "long.wav", 12.0), language="pl")
    assert origin(ctx, vdir / "reference_pl.wav") == "none"
    meta = store._load_meta(vdir)
    del meta["media"]["designed_by"]
    store._save_meta(vdir, meta)
    reference.set_reference(ctx, {"id": voice["id"], "source": "media", "start_s": 1.0, "end_s": 9.0})
    assert origin(ctx, vdir / "reference_pl.wav") is None
    assert described(ctx, voice)["origin_unknown"] is False


def test_a_path_in_another_case_finds_the_voice(ctx):
    voice = voice_from(ctx, take(ctx, "omnivoice"))
    ref = untagged(config.data_dir(ctx).reference(voice["id"]))
    other = ref.parent.with_name(ref.parent.name.upper()) / "Reference.wav"
    if not other.is_file():
        pytest.skip("a disk that tells upper from lower case")
    assert origin(ctx, other) == "omnivoice"


APPLIO = """import os, pathlib, sys
args = sys.argv[1:]
logs = pathlib.Path(os.environ["APPLIO_LOGS_DIR"]) / args[args.index("--model-name") + 1]
logs.mkdir(parents=True, exist_ok=True)
if args[0] == "train":
    (logs / f"{logs.name}_3e_9s.pth").write_bytes(b"x")
    (logs / f"{logs.name}.index").write_bytes(b"x")
"""


def test_a_training_stores_what_the_model_learned_from(ctx, tmp_path):
    from mimvox_engine.dataset import store
    from mimvox_engine.training import handlers as training

    voice, vdir = mixed_voice(ctx, tmp_path)
    applio = tmp_path / "applio"
    applio.mkdir()
    (applio / "core.py").write_text(APPLIO)
    ctx.runtime["paths"]["applio"], ctx.runtime["python"]["rvc"] = str(applio), sys.executable
    ctx.cancelled = lambda job: False

    def train():
        asyncio.run(training._train(ctx, "job-1", training._Run(), voice["id"], vdir, 3, 40.0, 0.0, None))
        return meta_of(ctx, voice)

    meta = train()
    assert meta["trained"] is True and meta["trained_on"] == "unknown"
    store.dataset_remove(ctx, {"voice_id": voice["id"], "part_index": 2})
    assert described(ctx, voice)["not_commercial"] is True
    assert "trained_on" not in train()
    assert described(ctx, voice)["not_commercial"] is False
