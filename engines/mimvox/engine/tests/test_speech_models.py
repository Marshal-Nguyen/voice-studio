import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest
from mimvox_engine import backends, tts
from mimvox_engine.backends import clone
from mimvox_engine.redub import handlers
from mimvox_engine.registry import EngineError

TOOLS = Path(__file__).resolve().parents[2] / "tools" / "setup"


def _setup_module():
    spec = importlib.util.spec_from_file_location("mimvox_setup_models", TOOLS / "setup.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["mimvox_setup_models"] = module
    spec.loader.exec_module(module)
    return module


def install(tmp_path, *names):
    """A runtime.toml dict with the given clone models' interpreters and weights on disk."""
    runtime = {"python": {}, "paths": {}}
    for name in names:
        model = backends.by_name(name)
        py = tmp_path / name / "python"
        py.parent.mkdir(parents=True)
        py.write_bytes(b"")
        weights = tmp_path / "models" / name
        weights.mkdir(parents=True)
        for f in (*model.required, clone.STAMP):
            (weights / f).parent.mkdir(exist_ok=True)
            (weights / f).write_bytes(b"x")
        runtime["python"][name] = str(py)
        runtime["paths"][f"{name}_model"] = str(weights)
    return runtime


@pytest.fixture(autouse=True)
def fresh():
    for b in clone._ALL:
        b._status, b._runtime = "missing", {}
    yield
    for b in clone._ALL:
        b._status, b._runtime = "missing", {}


def probe(runtime):
    for b in clone._ALL:
        b.probe(runtime)


def test_a_named_model_speaks(tmp_path):
    probe(install(tmp_path, "voxcpm"))
    lang, backend = tts.speech_language({"language": "pl", "model": "voxcpm"})
    assert (lang, backend) == ("pl", clone.VOXCPM)
    tts.check_backend_ready(backend)  # "idle": it loads when it first speaks


def test_a_model_that_does_not_speak_the_language_is_refused(tmp_path):
    probe(install(tmp_path, "chatterbox"))
    with pytest.raises(EngineError) as e:
        tts.speech_language({"language": "uk", "model": "chatterbox"})
    assert e.value.code == "bad_request" and "Ukrainian" in e.value.message


def test_omnivoice_with_exact_stress_reads_ukrainian_with_holos(monkeypatch):
    holos = backends.by_name("holos")
    monkeypatch.setattr(holos, "available", lambda: True)
    assert tts.speech_language({"language": "uk", "model": "omnivoice"})[1] is holos
    assert tts.speech_language({"language": "uk", "model": "omnivoice", "exact_stress": False})[1] is not holos


def test_an_unknown_or_missing_model(tmp_path):
    probe(install(tmp_path))
    with pytest.raises(EngineError) as e:
        tts.speech_language({"language": "en", "model": "holos"})
    assert e.value.code == "bad_request"
    with pytest.raises(EngineError) as e:
        tts.speech_language({"language": "en", "model": "voxcpm"})
    assert e.value.code == "not_ready"


def test_auto_keeps_omnivoice_but_takes_voxcpm2_where_it_speaks_more_clearly(tmp_path):
    assert tts.speech_language({"language": "he"})[1].name == "omnivoice"
    probe(install(tmp_path, "voxcpm", "chatterbox"))
    assert tts.speech_language({"language": "en"})[1].name == "omnivoice"
    assert tts.speech_language({"language": "ms"})[1].name == "omnivoice"
    for lang in ("he", "km", "lo", "my"):
        assert tts.speech_language({"language": lang})[1] is clone.VOXCPM
    assert tts.speech_language({"language": "he", "model": "omnivoice"})[1].name == "omnivoice"
    assert [b.name for b in backends.selectable()][-2:] == ["voxcpm", "chatterbox"]


@pytest.mark.parametrize("name", ["zonos", "dots"])
def test_a_machine_with_one_of_the_small_models_speaks_with_it(tmp_path, monkeypatch, name):
    monkeypatch.setattr(backends.by_name("omnivoice"), "status", lambda: "missing")
    monkeypatch.setattr(backends.by_name("omnivoice"), "available", lambda: False)
    probe(install(tmp_path, name))
    assert tts.speech_language({"language": "cs"})[1].name == name
    assert [b.name for b in backends.selectable()] == [name]


def test_omnivoice_calls_some_languages_by_its_own_codes():
    from mimvox_engine.backends import omnivoice

    assert omnivoice.LANGS["tl"] == "fil"
    assert omnivoice.LANGS["or"] == "ory"


def test_every_language_is_spoken_without_omnivoice():
    from mimvox_engine.backends.omnivoice import OMNIVOICE

    assert OMNIVOICE.languages == frozenset().union(*(b.languages for b in clone._ALL))


def test_every_language_a_model_speaks_has_a_measured_status():
    from mimvox_engine.backends.omnivoice import OMNIVOICE

    quality = json.loads((Path(clone.__file__).parent / "voice_quality.json").read_text(encoding="utf-8"))
    models = {b.name: b for b in (OMNIVOICE, *clone._ALL)}
    assert set(quality["speed"]) == set(models) and set(quality["languages"]) == set(OMNIVOICE.languages)
    for lang, by_model in quality["languages"].items():
        assert set(by_model) == set(models)
        for name, q in by_model.items():
            wrong, meaning = q["wrong_letters"], q["meaning_kept"]
            if wrong is None:
                assert q["status"] == "not_measured" and lang not in models[name].languages
            elif wrong <= 5 and meaning >= 90:
                assert q["status"] == "good"
            else:
                assert q["status"] == ("fair" if wrong <= 10 and meaning >= 80 else "weak")


def test_hello_gives_the_measured_quality_and_speed(tmp_path, monkeypatch):
    from mimvox_engine import server
    from mimvox_engine.backends.omnivoice import OMNIVOICE

    monkeypatch.setattr(OMNIVOICE, "probe", lambda runtime: None)
    probe(install(tmp_path, "voxcpm"))
    models = {m["id"]: m for m in server.speech_models(types.SimpleNamespace(runtime={}))}
    for m in models.values():
        assert set(m["quality"]) == set(m["languages"]) and m["speed"] > 0
    assert models["voxcpm"]["quality"]["he"] == "fair"
    assert models["omnivoice"]["quality"]["he"] == "weak"


def test_auto_takes_the_clearest_installed_model(monkeypatch):
    from mimvox_engine.backends.omnivoice import OMNIVOICE

    quality = json.loads((Path(clone.__file__).parent / "voice_quality.json").read_text(encoding="utf-8"))
    rank = ["good", "fair", "weak"]
    for installed in ([OMNIVOICE, *clone._ALL], clone._ALL):
        monkeypatch.setattr(backends, "_BACKENDS", list(installed))
        for b in installed:
            monkeypatch.setattr(type(b), "available", lambda self: True)
        for lang, measured in quality["languages"].items():
            found = [b.name for b in installed if lang in b.languages]
            best = min(rank.index(measured[name]["status"]) for name in found)
            equals = [name for name in found if rank.index(measured[name]["status"]) == best]
            picked = backends.for_language(lang).name
            assert picked == ("omnivoice" if "omnivoice" in equals else max(equals, key=quality["speed"].get)), lang


def test_every_spoken_language_has_a_name():
    from mimvox_engine.backends import names

    assert not {lang for b in backends.all_backends() for lang in b.languages} - set(names.NAMES)


def test_setup_installs_what_the_engine_looks_for():
    setup = _setup_module()
    for b in clone._ALL:
        spec = setup.CLONE_MODELS[b.name]
        assert set(spec["required"]) == set(b.required)
        assert setup.CLONE_STAMP == clone.STAMP
        assert b.name in setup.COMPONENTS
        assert spec["revision"] and len(spec["revision"]) == 40


@pytest.fixture
def no_omnivoice(monkeypatch):
    from mimvox_engine.backends.omnivoice import OMNIVOICE

    monkeypatch.setattr(OMNIVOICE, "_status", "missing")
    monkeypatch.setattr(OMNIVOICE, "_absent", True)


def test_without_omnivoice_another_model_speaks_its_own_languages(tmp_path, no_omnivoice):
    assert tts.speech_status() == "missing"
    probe(install(tmp_path, "chatterbox"))
    assert tts.speech_status() == "ready"
    assert backends.languages() == set(clone.CHATTERBOX.languages)
    assert tts.speech_language({"language": "en"}) == ("en", clone.CHATTERBOX)
    with pytest.raises(EngineError):
        tts.speech_language({"language": "uk"})


def test_the_last_voice_model_stays_on(tmp_path, no_omnivoice):
    import asyncio
    from types import SimpleNamespace

    from mimvox_engine import components

    probe(install(tmp_path, "chatterbox", "voxcpm"))
    ctx = SimpleNamespace(data_dir=tmp_path)
    asyncio.run(components.components_set(ctx, {"id": "voxcpm", "on": False}))
    with pytest.raises(EngineError) as e:
        asyncio.run(components.components_set(ctx, {"id": "chatterbox", "on": False}))
    assert e.value.code == "bad_request"


def test_the_runtime_folder_is_found_without_applio_or_omnivoice(tmp_path):
    from mimvox_engine import config

    py = tmp_path / "runtime" / "engine" / ".venv" / "bin" / "python"
    assert config.runtime_root({"python": {"engine": str(py)}, "paths": {}}) == tmp_path / "runtime"


def test_a_model_that_does_not_fit_on_the_gpu_moves_to_the_processor(tmp_path, monkeypatch):
    import asyncio

    from mimvox_engine.workerproc import WorkerError

    b = clone.CHATTERBOX
    runtime = install(tmp_path, "chatterbox")
    runtime["device"] = {"backend": "cuda"}
    b.probe(runtime)
    monkeypatch.setattr(b, "_cpu", False)
    monkeypatch.setattr(b, "_client", None)
    made = []

    class Client:
        def __init__(self, device):
            self.device, self.calls = device, []

        async def call(self, op, params, **kw):
            self.calls.append(op)
            if self.device == "cuda":
                raise WorkerError("no_vram", "no room")
            return {"op": op}

        async def stop(self):
            pass

    def ensure(self):
        if self._client is None:
            self._client = Client(self._device())
            made.append(self._client)
        return self._client

    async def nothing_to_stop(_client):
        return []

    monkeypatch.setattr(clone.WorkerBackend, "_ensure_client", ensure)
    monkeypatch.setattr(clone, "stop_idle", nothing_to_stop)
    assert asyncio.run(b._call("synth", {})) == {"op": "synth"}
    assert [c.device for c in made] == ["cuda", "cpu"]
    assert made[1].calls == ["load", "synth"]


@pytest.mark.parametrize(
    ("backend", "zonos", "chatterbox"), [("mps", "cpu", "mps"), ("cuda", "cuda", "cuda"), ("cpu", "cpu", "cpu")]
)
def test_zonos_runs_on_the_processor_of_a_mac(monkeypatch, backend, zonos, chatterbox):
    for b in (clone.ZONOS, clone.CHATTERBOX):
        monkeypatch.setattr(b, "_cpu", False)
        monkeypatch.setattr(b, "_runtime", {"device": {"backend": backend}})
    assert (clone.ZONOS._device(), clone.CHATTERBOX._device()) == (zonos, chatterbox)


def redub_voice(model):
    voice = handlers._Voice.__new__(handlers._Voice)
    voice.model = model
    return voice


def test_redub_speaks_with_the_model_picked(tmp_path):
    probe(install(tmp_path, "voxcpm", "chatterbox"))
    assert handlers._model({"model": "chatterbox"}) == "chatterbox"
    assert redub_voice("voxcpm").backend("pl") is clone.VOXCPM
    with pytest.raises(EngineError) as e:
        redub_voice("chatterbox").backend("uk")
    assert e.value.code == "bad_request"
    assert redub_voice("auto").backend("pl") is backends.for_language("pl")


def test_redub_refuses_an_unknown_or_missing_model(tmp_path):
    probe(install(tmp_path, "chatterbox"))
    with pytest.raises(EngineError) as e:
        handlers._model({"model": "voxcpm"})
    assert e.value.code == "not_ready"
    with pytest.raises(EngineError) as e:
        handlers._model({"model": "holos"})
    assert e.value.code == "bad_request"


def test_every_speech_environment_pins_transformers_and_the_hub():
    setup = _setup_module()
    for packages in ((*setup.ENGINE_PACKAGES, setup.ONNXRUNTIME), setup.CLONE_MODELS["voxcpm"]["packages"]):
        names = {p.split("==")[0] for p in packages if "==" in p}
        assert {"transformers", "huggingface-hub"} <= names, packages


def test_workers_run_without_hub_kernels(monkeypatch):
    from mimvox_engine import workerproc

    monkeypatch.setenv("USE_HUB_KERNELS", "1")
    assert workerproc.child_env()["USE_HUB_KERNELS"] == "0"


def test_every_environment_has_a_lock_that_agrees_with_setup():
    setup = _setup_module()
    envs = {
        "engine": (
            *setup.ENGINE_TORCH,
            *setup.ENGINE_PACKAGES,
            setup.ONNXRUNTIME,
            *setup.ENGINE_NO_DEPS,
            *setup.CONVERTER_NO_DEPS,
        ),
        "holos": (*setup.ENGINE_TORCH, *setup.HOLOS_PACKAGES, *setup.HOLOS_NO_DEPS),
        "applio": (),
        **{name: (*setup.ENGINE_TORCH, *spec["packages"]) for name, spec in setup.CLONE_MODELS.items()},
    }
    for env, packages in envs.items():
        lines = (setup.LOCKS / f"{env}.txt").read_text(encoding="utf-8").splitlines()
        locked = dict(line.split("==", 1) for line in lines)
        assert list(locked) == sorted(locked) and all("==" in line for line in lines), env
        for pin in (p for p in packages if "==" in p):
            name, version = pin.split("==", 1)
            assert locked.get(name.lower().replace("_", "-")) == version, (env, pin)


def test_holos_loads_with_the_first_request_and_moves_to_the_processor_without_room(tmp_path, monkeypatch):
    import asyncio

    from mimvox_engine.backends import SynthParams, holos
    from mimvox_engine.workerproc import WorkerError

    b = holos.HolosBackend()
    monkeypatch.setattr(holos, "installed", lambda runtime, honour_off=True: True)
    made = []

    class Client:
        def __init__(self, device):
            self.device, self.calls = device, []

        async def call(self, op, params=None, **kw):
            self.calls.append(op)
            if self.device == "cuda":
                raise WorkerError("no_vram", "no room")
            return {"op": op, "out": "x.wav"}

        def alive(self):
            return True

        async def stop(self):
            pass

    def ensure(self, runtime):
        if self._client is None:
            self._client = Client("cpu" if self._cpu else "cuda")
            made.append(self._client)
        return self._client

    monkeypatch.setattr(holos.HolosBackend, "_ensure_client", ensure)
    asyncio.run(b.load({"device": {"backend": "cuda"}}))
    assert b.status() == "idle" and b.available() and made == []
    out = asyncio.run(b.synthesize("Привіт", "uk", str(tmp_path / "ref.wav"), SynthParams(out_path="x.wav")))
    assert out == "x.wav" and b.status() == "ready"
    assert [c.device for c in made] == ["cuda", "cpu"]
    assert made[0].calls == ["load"] and made[1].calls == ["load", "synth"]


@pytest.mark.parametrize("code", ["no_memory", "no_vram"])
def test_a_worker_short_of_memory_makes_room_then_stops_idle_workers(monkeypatch, code):
    import asyncio

    from mimvox_engine import workerproc
    from mimvox_engine.workerproc import WorkerClient, WorkerError

    client = WorkerClient.__new__(WorkerClient)
    client.name, client.last_error = "speech", None
    answers = [WorkerError(code, "short"), WorkerError(code, "short"), {"text": "ok"}]
    steps = []

    async def once(op, *a):
        reply = answers.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    async def released(asking):
        steps.append("release")
        return ["chatterbox"]

    async def stopped(asking):
        steps.append("stop")
        return ["chatterbox"]

    monkeypatch.setattr(client, "_call_once", once)
    monkeypatch.setattr(workerproc, "make_room", released)
    monkeypatch.setattr(workerproc, "stop_idle", stopped)
    assert asyncio.run(client.call("transcribe", {})) == {"text": "ok"}
    assert steps == ["release", "stop"]

    answers[:] = [WorkerError(code, "too small", permanent=True)]
    with pytest.raises(WorkerError):
        asyncio.run(client.call("transcribe", {}))
    answers[:] = [WorkerError(code, "short")]
    with pytest.raises(WorkerError):
        asyncio.run(client.call("transcribe", {}, retry=False))
    assert steps == ["release", "stop"]


def test_the_memory_of_an_nvidia_card_is_read(monkeypatch):
    import subprocess

    from mimvox_engine import server

    def smi(*args, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout="NVIDIA GeForce GTX 1650, 4096\n")

    monkeypatch.setattr(server.subprocess, "run", smi)
    assert server._device_info({"device": {"backend": "cuda", "vendor": "nvidia"}})["vram_gb"] == 4.0


def test_the_nvidia_card_in_the_computer_wins_over_the_one_setup_saw(monkeypatch):
    import subprocess

    from mimvox_engine import server

    def smi(*args, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout="NVIDIA GeForce RTX 4090, 24564\n")

    monkeypatch.setattr(server.subprocess, "run", smi)
    runtime = {"device": {"backend": "cuda", "vendor": "nvidia", "vram_gb": 12.0}}
    assert server._device_info(runtime)["vram_gb"] == 24.0
    assert runtime["device"]["vram_gb"] == 24.0
