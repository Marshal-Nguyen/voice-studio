import asyncio
import collections
import itertools
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from mimvox_engine import cast, llama, memguard, registry, training, worker_kit, workerproc
from mimvox_engine.backends import SynthParams, omnivoice
from mimvox_engine.training import handlers
from mimvox_engine.workerproc import WorkerClient, WorkerError

FAKE = """
import json, os, sys, time
mode = sys.argv[1]
print(json.dumps({"event": "ready"}), flush=True)
for line in sys.stdin:
    req = json.loads(line)
    if req["op"] in ("quit", "release"):
        print(json.dumps({"id": req["id"], "ok": True, "result": {}}), flush=True)
        if req["op"] == "quit":
            break
        continue
    if mode == "die":
        os._exit(137)
    if mode == "grow":
        held = [bytearray(os.urandom(2**27)) for _ in range(16)]
        time.sleep(60)
    print(json.dumps({"id": req["id"], "ok": False, "code": "no_vram", "error": "CUDA out of memory"}), flush=True)
"""


def _client(mode: str) -> WorkerClient:
    return WorkerClient("chatterbox", [sys.executable, "-c", FAKE, mode], {}, start_timeout=30.0)


def test_a_worker_stopped_for_want_of_ram_says_so_and_is_not_restarted_again(monkeypatch):
    monkeypatch.setattr(memguard, "ran_out", lambda since, code: True)

    async def main():
        client = _client("die")
        try:
            with pytest.raises(WorkerError) as info:
                await client.call("synth", {})
            return info.value, client.alive()
        finally:
            await client.close()

    err, alive = asyncio.run(main())
    assert err.code == "no_memory" and not alive
    assert err.message == (
        "Chatterbox cannot run now: there is not enough free RAM for it. Close other programs, or pick another model."
    )


def test_a_worker_short_of_graphics_memory_is_unloaded_and_names_the_numbers(monkeypatch):
    monkeypatch.setattr(workerproc, "gpu_memory", lambda: (1.5, 4.0))
    monkeypatch.setattr(workerproc, "GPU_FIGURES", True)
    monkeypatch.setattr(workerproc, "SHARED_MEMORY", False)

    async def main():
        client = _client("no_vram")
        try:
            with pytest.raises(WorkerError) as info:
                await client.call("synth", {})
            return info.value, client.alive()
        finally:
            await client.close()

    err, alive = asyncio.run(main())
    assert err.code == "no_vram" and not alive
    assert "Chatterbox cannot run now" in err.message and "(1.5 of the card's 4.0 GB were free)" in err.message
    assert err.engine_error("x").code == "no_memory"


def test_a_crash_that_was_not_for_memory_is_still_retried_once(monkeypatch):
    monkeypatch.setattr(memguard, "ran_out", lambda since, code: False)

    async def main():
        client = _client("die")
        try:
            with pytest.raises(workerproc.WorkerDied) as info:
                await client.call("synth", {})
            return info.value
        finally:
            await client.close()

    assert not asyncio.run(main()).memory


def test_an_out_of_memory_cause_anywhere_in_the_chain_reaches_the_person():
    wrapped = RuntimeError("rvc failed")
    wrapped.__cause__ = WorkerError("no_vram", "Voice matching (RVC) cannot run now.")
    assert registry.failure(wrapped, "x") == {"code": "no_memory", "message": "Voice matching (RVC) cannot run now."}


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="a cgroup and SIGKILL")
def test_linux_counts_only_a_kill_the_cgroup_recorded(monkeypatch):
    monkeypatch.setitem(memguard._job, "cgroup", "/nonexistent")
    kills = [3]
    monkeypatch.setattr(memguard, "_oom_kills", lambda: kills[0])
    assert not memguard.ran_out(3, -9)
    kills[0] = 4
    assert memguard.ran_out(3, -9)
    assert not memguard.ran_out(3, 1)


def test_windows_counts_a_crash_at_the_job_cap(monkeypatch):
    monkeypatch.setattr(memguard, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setitem(memguard._job, "limit", 10 * 2**30)
    monkeypatch.setattr(memguard, "peak_gb", lambda: 9.9)
    assert memguard.ran_out(0, 3221225477)
    assert not memguard.ran_out(0, 1)
    monkeypatch.setattr(memguard, "peak_gb", lambda: 6.0)
    assert not memguard.ran_out(0, 3221225477)


@pytest.mark.skipif(sys.platform == "win32", reason="no SIGKILL")
def test_macos_counts_only_a_kill_for_want_of_memory(monkeypatch):
    monkeypatch.setattr(memguard, "sys", SimpleNamespace(platform="darwin"))
    monkeypatch.setitem(memguard._job, "kills", 2)
    monkeypatch.setitem(memguard._job, "mac", True)
    pressure = [1]
    monkeypatch.setattr(memguard, "_pressure", lambda: pressure[0])
    assert not memguard.ran_out(2, -9)
    assert memguard.ran_out(1, -9)
    pressure[0] = 4
    assert memguard.ran_out(2, -9)
    assert not memguard.ran_out(1, 1)


def test_macos_stops_a_worker_only_while_the_system_reads_swap_back_and_mimvox_grows():
    gb = 2**30
    assert memguard.pressing(2, 6 * gb, 2 * gb, 0.0, 2 * gb, True)
    assert memguard.pressing(2, 6 * gb, 2 * gb, 2.2, 2 * gb, True)
    assert memguard.pressing(4, 6 * gb, 2 * gb, 0.0, 0, False)
    assert not memguard.pressing(2, 6 * gb, 2 * gb, 0.0, 2 * gb, False)
    assert not memguard.pressing(1, 6 * gb, 2 * gb, 0.0, 2 * gb, True)
    assert not memguard.pressing(4, 6 * gb, 6 * gb, 0.0, 2 * gb, True)
    assert not memguard.pressing(4, 6 * gb, 2 * gb, memguard.MAC_GROWN_S + 1, 2 * gb, True)


def test_macos_lets_a_busy_mac_swap_out_what_nothing_uses():
    gb = 2**30
    assert not memguard.pressing(2, 5 * gb, gb, 0.0, gb // 10, True)
    assert memguard.pressing(2, 5 * gb, gb, 0.0, 2 * gb, True)


def test_macos_waits_after_a_stop_until_the_memory_is_back():
    assert not memguard.settled(2, 0.1)
    assert memguard.settled(1, 0.1)
    assert memguard.settled(2, memguard.MAC_SETTLE_S)


@pytest.mark.skipif(sys.platform == "win32", reason="no SIGKILL")
def test_macos_stops_one_worker_and_decides_nothing_until_its_memory_is_back(monkeypatch):
    gb = 2**30
    sizes = {os.getpid(): gb // 10, 10: 46 * gb // 10, 11: gb // 10}
    state = {"ins": 0, "now": 0.0}
    killed = []

    def tick(before):
        state["ins"] += 4 * gb
        return memguard._tick_darwin([10, 11], before)

    monkeypatch.setattr(memguard, "_job", {"kills": 0, "mac": True, "sizes": {10: sizes[10], 11: sizes[11]}})
    monkeypatch.setattr(memguard, "_stopped", set())
    monkeypatch.setattr(memguard, "_footprint", lambda pid: sizes.get(pid, 0))
    monkeypatch.setattr(memguard, "_pressure", lambda: 2)
    monkeypatch.setattr(memguard, "_free_level", lambda: 35)
    monkeypatch.setattr(memguard, "_swapins", lambda: state["ins"])
    monkeypatch.setattr(memguard.time, "monotonic", lambda: state["now"])
    monkeypatch.setattr(memguard.os, "kill", lambda pid, sig: killed.append(pid))
    memguard._job["start"] = sum(sizes.values())
    memguard._job["ins"] = memguard._job["last_ins"] = 0

    sizes[11] = 4 * gb
    before = tick(sum(sizes.values()) - gb)
    assert killed == [11]
    for _ in range(3):
        sizes[10] += 2**20
        before = tick(before)
    sizes.pop(11)
    state["now"] = 0.1
    for _ in range(3):
        sizes[10] += 2**20
        before = tick(before)
    assert killed == [11]
    state["now"] = memguard.MAC_SETTLE_S
    ours = tick(before)
    assert killed == [11] and memguard._job["start"] == ours
    sizes[10] -= 4 * gb
    tick(ours)
    assert killed == [11]


def test_macos_stops_the_worker_that_grew_not_the_largest_idle_one():
    gb = 2**30
    assert memguard.grower({1: 12 * gb, 2: 3 * gb}, {1: 12 * gb}) == 2
    assert memguard.grower({1: 12 * gb, 2: 3 * gb}, {1: 10 * gb, 2: 2 * gb}) == 1


def test_mps_out_of_memory_is_named_as_ram(monkeypatch):
    exc = RuntimeError(
        "MPS backend out of memory (MPS allocated: 1.80 GiB, other allocations: 448.00 KiB, max allowed: 1.78 GiB). "
        "Tried to allocate 4.00 MiB on private pool."
    )
    assert worker_kit.is_vram_error(exc)
    monkeypatch.setattr(workerproc, "SHARED_MEMORY", True)
    assert workerproc.out_of_memory("VoxCPM2", "no_vram") == (
        "VoxCPM2 cannot run now: there is not enough free RAM for it. Close other programs, or pick another model."
    )


@pytest.mark.skipif(sys.platform != "darwin", reason="the macOS memory watch")
def test_macos_stops_a_worker_that_grows_under_memory_pressure(monkeypatch):
    memguard.setup()
    ins = itertools.count(0, 2**40)
    monkeypatch.setattr(memguard, "_pressure", lambda: 2)
    monkeypatch.setattr(memguard, "_swapins", lambda: next(ins))
    monkeypatch.delitem(memguard._job, "stop", raising=False)

    async def main():
        client = _client("grow")
        try:
            with pytest.raises(WorkerError) as info:
                await client.call("synth", {})
            return info.value, client.alive()
        finally:
            await client.close()

    err, alive = asyncio.run(main())
    assert err.code == "no_memory" and not alive
    assert err.message == (
        "Chatterbox cannot run now: there is not enough free RAM for it. Close other programs, or pick another model."
    )


@pytest.mark.skipif(sys.platform != "darwin", reason="the macOS sandbox")
def test_the_sandbox_learns_the_size_of_a_worker_from_the_worker(monkeypatch, tmp_path):
    """There macOS refuses the list of children and their memory; the build's sitecustomize.py tells it instead."""
    site = Path(__file__).parents[2] / "scripts/build/sandbox_sitecustomize.py"
    (tmp_path / "sitecustomize.py").write_bytes(site.read_bytes())
    monkeypatch.setattr(memguard, "SANDBOXED", True)
    monkeypatch.setattr(memguard, "_job", {"kills": 0})
    monkeypatch.setattr(memguard, "_watch_darwin", lambda: None)
    monkeypatch.setenv(memguard.FOOTPRINTS, "")
    memguard.setup()
    code = "held = bytearray(b'x') * 300_000_000; print(flush=True); input()"
    with subprocess.Popen(
        [sys.executable, "-c", code],
        env={**os.environ, "PYTHONPATH": str(tmp_path)},
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as worker:
        worker.stdout.readline()
        end = time.monotonic() + 10
        while not (told := memguard._footprint(worker.pid)) > 300_000_000:
            assert time.monotonic() < end, told
            time.sleep(0.05)
        assert memguard._mac_children() == [worker.pid]
        worker.kill()
        worker.wait()
        assert memguard._mac_children() == [] and memguard._footprint(worker.pid) == 0


def test_no_systemd_run_leaves_the_engine_as_it_is(monkeypatch):
    monkeypatch.delenv(memguard.SCOPED, raising=False)
    monkeypatch.setattr(memguard.shutil, "which", lambda name: None)
    memguard.enter_scope()


def test_the_language_model_short_of_graphics_memory_is_recognised():
    line = "common_init_: failed to create context with model 'gemma-4-12b-it-Q4_K_M.gguf'"
    assert llama.NO_ROOM.search(line)
    assert not llama.NO_ROOM.search("main: server is listening on http://127.0.0.1:8080")


def test_training_short_of_graphics_memory_says_so(monkeypatch):
    monkeypatch.setattr(memguard, "ran_out", lambda since, code: False)
    monkeypatch.setattr(workerproc, "gpu_memory", lambda: (None, None))
    monkeypatch.setattr(workerproc, "SHARED_MEMORY", False)
    failed = SimpleNamespace(code=1, tail=["torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 20.00 MiB."])
    code, message = handlers._explain(failed)
    assert code == "no_memory"
    assert message.startswith("Voice training cannot run now: the graphics card does not have enough free memory")


def test_auto_tries_the_other_models_after_one_ran_out_of_memory(monkeypatch):
    from mimvox_engine import backends, tts
    from mimvox_engine.backends import clone

    for b in (clone.VOXCPM, clone.CHATTERBOX):
        monkeypatch.setattr(b, "available", lambda: True)
        monkeypatch.setattr(b, "status", lambda: "idle")
    monkeypatch.setattr(backends, "all_backends", lambda: [clone.VOXCPM, clone.CHATTERBOX])
    monkeypatch.setattr(clone.CHATTERBOX, "ran_short", True)
    assert backends.for_language("en") is clone.VOXCPM
    monkeypatch.setattr(clone.VOXCPM, "ran_short", True)
    assert backends.for_language("en") is clone.CHATTERBOX
    assert tts.named_model("chatterbox", "en") is clone.CHATTERBOX and not clone.CHATTERBOX.ran_short
    assert backends.for_language("en") is clone.CHATTERBOX


@pytest.mark.parametrize(
    ("ours", "base", "short", "stop"),
    [(6, 5, True, True), (5, 5, True, False), (4, 5, True, False), (6, 5, False, False)],
)
def test_a_worker_stops_only_when_memory_runs_short_while_mimvox_grows(ours, base, short, stop):
    assert memguard.over(ours * 2**30, base * 2**30, short) is stop


def test_the_stall_is_the_share_of_the_last_second_spent_waiting(tmp_path, monkeypatch):
    psi = tmp_path / "memory"
    clock = [0.0]
    monkeypatch.setattr(memguard, "Path", lambda *_: psi)
    monkeypatch.setattr(memguard.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(memguard, "_psi", collections.deque())

    def stall(at, total_us):
        clock[0] = at
        psi.write_text(f"some avg10=0.00 avg60=0.00 avg300=0.00 total={total_us}\nfull total=0\n", encoding="ascii")
        return memguard._stall()

    assert stall(0.0, 0) == 0.0
    assert stall(0.5, 100_000) == 0.0
    assert stall(1.0, 500_000) == pytest.approx(0.5)
    assert stall(2.0, 600_000) == pytest.approx(0.1)
    psi.unlink()
    assert memguard._stall() == 0.0


@pytest.mark.parametrize(
    ("stall_us", "faults", "short"),
    [(500_000, 3, True), (500_000, 0, False), (100_000, 3, False)],
    ids=["stall and read back", "stall, nothing read back", "read back, little stall"],
)
def test_linux_is_short_only_while_it_stalls_and_reads_memory_back(tmp_path, monkeypatch, stall_us, faults, short):
    files = {"/proc/pressure/memory": tmp_path / "memory", "/proc/vmstat": tmp_path / "vmstat"}
    clock = [0.0]
    monkeypatch.setattr(memguard, "sys", SimpleNamespace(platform="linux"))
    monkeypatch.setattr(memguard, "Path", lambda p: files[p])
    monkeypatch.setattr(memguard.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(memguard, "_psi", collections.deque())

    def sample(at, total_us, majflt):
        clock[0] = at
        files["/proc/pressure/memory"].write_text(f"some total={total_us}\nfull total=0\n", encoding="ascii")
        files["/proc/vmstat"].write_text(f"pswpin 0\npgmajfault {majflt}\n", encoding="ascii")
        return memguard._short()

    assert sample(0.0, 0, 100) is False
    assert sample(1.0, stall_us, 100 + faults) is short


@pytest.mark.parametrize(
    ("own_us", "swapin", "refaults", "short"),
    [(0, 50, 0, False), (500_000, 50, 0, True), (500_000, 0, 7, True), (500_000, 0, 0, False)],
    ids=["another program thrashes", "mimvox waits, swap read back", "mimvox waits, own pages read back", "first read"],
)
def test_in_its_scope_only_mimvox_waiting_for_memory_counts(tmp_path, monkeypatch, own_us, swapin, refaults, short):
    scope = tmp_path / "scope"
    scope.mkdir()
    files = {"/proc/pressure/memory": tmp_path / "memory", "/proc/vmstat": tmp_path / "vmstat"}
    clock = [0.0]
    monkeypatch.setattr(memguard, "sys", SimpleNamespace(platform="linux"))
    monkeypatch.setattr(memguard, "Path", lambda p: files.get(p) or Path(p))
    monkeypatch.setattr(memguard.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(memguard, "_psi", collections.deque())
    monkeypatch.setitem(memguard._job, "cgroup", str(scope))

    def sample(at, own, swap, own_refaults):
        clock[0] = at
        files["/proc/pressure/memory"].write_text(f"some total={int(at * 900_000)}\nfull total=0\n", encoding="ascii")
        files["/proc/vmstat"].write_text(f"pswpin {swap}\npgmajfault {int(at * 5000)}\n", encoding="ascii")
        (scope / "memory.pressure").write_text(f"some total={own}\nfull total=0\n", encoding="ascii")
        (scope / "memory.stat").write_text(
            f"workingset_refault_anon 0\nworkingset_refault_file {own_refaults}\n", encoding="ascii"
        )
        return memguard._short()

    assert sample(0.0, 0, 100, 10) is False
    assert sample(1.0, own_us, 100 + swapin, 10 + refaults) is short


def test_training_starts_with_the_full_batch_on_a_graphics_card_only():
    assert training.first_batch("cuda") == training.first_batch("rocm") == (8, True)
    assert training.first_batch("xpu") == (16, True)
    assert training.first_batch("cpu") == training.first_batch("mps") == (4, False)


class DeviceClient:
    """The GPU worker is out of graphics memory; the processor's has room unless ``cpu_error``."""

    def __init__(self, device, cpu_error=None):
        self.device, self.cpu_error, self.calls, self.stopped = device, cpu_error, [], False

    async def call(self, op, params=None, **limits):
        self.calls.append(op)
        if self.device == "cuda":
            raise WorkerError("no_vram", "CUDA out of memory")
        if self.cpu_error is not None:
            raise self.cpu_error
        return {"op": op, "device": self.device}

    async def stop(self):
        self.stopped = True


def _omnivoice(monkeypatch, cpu_error=None):
    b = omnivoice.OmniVoiceBackend()
    made = []

    def ensure(runtime):
        if b._client is None:
            b._client = DeviceClient("cpu" if b._cpu else "cuda", cpu_error)
            b._device = b._client.device
            made.append(b._client)
        return b._client

    monkeypatch.setattr(omnivoice, "installed", lambda runtime: True)
    monkeypatch.setattr(b, "_ensure_client", ensure)
    b._runtime = {"device": {"backend": "cuda"}}
    return b, made


def test_omnivoice_moves_to_the_processor_when_the_card_is_full(monkeypatch):
    b, made = _omnivoice(monkeypatch)
    result = asyncio.run(b._call("synth", {}))
    gpu, cpu = made
    assert gpu.stopped and gpu.calls == ["synth"] and cpu.calls == ["load", "synth"]
    assert result == {"op": "synth", "device": "cpu"} and b.last_load["device"] == "cpu" and b._cpu


def test_omnivoice_short_on_both_says_so_and_loads_later(monkeypatch):
    b, _ = _omnivoice(monkeypatch, cpu_error=WorkerError("no_memory", "out of RAM"))
    with pytest.raises(WorkerError) as info:
        asyncio.run(b._call("synth", {}))
    assert info.value.code == "no_memory" and "neither the graphics card nor the RAM" in info.value.message


def test_omnivoice_that_does_not_fit_the_card_at_start_stays_off_the_processor(monkeypatch):
    b, made = _omnivoice(monkeypatch)
    asyncio.run(b.load(b._runtime))
    assert b.status() == "ready" and b.ran_short and not b._cpu
    assert [c.calls for c in made] == [["load"]] and made[0].stopped


def test_omnivoice_warm_up_that_does_not_fit_the_card_stays_off_the_processor(monkeypatch, tmp_path):
    b, made = _omnivoice(monkeypatch)
    b._ensure_client(b._runtime)
    b._status = "ready"
    ref = tmp_path / "ref.wav"
    ref.write_bytes(b"")
    params = SynthParams(out_path=tmp_path / "warm.wav", first=True, warm_up=True, reference_text="hi")
    with pytest.raises(registry.EngineError) as info:
        asyncio.run(b.synthesize("Hello.", "en", str(ref), params))
    assert info.value.code == "no_memory" and not b._cpu and len(made) == 1 and made[0].stopped


def test_omnivoice_request_that_does_not_fit_the_card_moves_to_the_processor(monkeypatch, tmp_path):
    b, made = _omnivoice(monkeypatch)
    b._ensure_client(b._runtime)
    b._status = "ready"
    ref = tmp_path / "ref.wav"
    ref.write_bytes(b"")
    params = SynthParams(out_path=tmp_path / "s0.wav", first=True, reference_text="hi")
    asyncio.run(b.synthesize("Hello.", "en", str(ref), params))
    assert b._cpu and len(made) == 2 and made[0].stopped and made[1].calls == ["load", "synth"]


def test_a_model_that_comes_back_after_training_is_waited_for_not_missing(monkeypatch):
    from mimvox_engine import backends, tts
    from mimvox_engine.backends import clone

    monkeypatch.setattr(backends, "all_backends", lambda: [clone.CHATTERBOX])
    monkeypatch.setattr(clone.CHATTERBOX, "status", lambda: "paused")
    monkeypatch.setattr(clone.CHATTERBOX, "available", lambda: False)
    with pytest.raises(registry.EngineError) as e:
        tts.speech_language({"language": "en"})
    assert e.value.code == "not_ready"


def test_a_worker_windows_cannot_start_for_want_of_memory_is_out_of_memory(monkeypatch):
    async def no_commit(*args, **kwargs):
        exc = OSError(22, "The paging file is too small for this operation to complete")
        exc.winerror = 1455
        raise exc

    monkeypatch.setattr(workerproc.asyncio, "create_subprocess_exec", no_commit)

    async def main():
        client = _client("die")
        try:
            with pytest.raises(WorkerError) as info:
                await client.call("synth", {})
            return info.value
        finally:
            await client.close()

    err = asyncio.run(main())
    assert err.code == "no_memory" and "not enough free RAM" in err.message


@pytest.mark.parametrize(
    ("out", "times", "short"),
    [(0.0, [], False), (1.0, [0.0002, 0.0001], False), (1.0, [0.01, 0.0001], True)],
    ids=["in memory", "trimmed, back from memory", "back from disk"],
)
def test_windows_is_short_when_recently_used_memory_comes_back_from_disk(monkeypatch, out, times, short):
    monkeypatch.setattr(memguard, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(memguard, "_ring", [4096])
    monkeypatch.setattr(memguard, "_nonresident", lambda addr, size: out)
    took = iter([*times, 0.0])
    monkeypatch.setattr(memguard, "_touch", lambda addr, size=0: next(took))
    assert memguard._short() is short


@pytest.mark.skipif(sys.platform != "win32", reason="the Windows working set")
def test_a_fresh_ring_slice_is_in_the_working_set():
    addr = memguard._alloc(memguard.SLICE_BYTES)
    assert memguard._nonresident(addr, memguard.SLICE_BYTES) == 0.0


def test_windows_counts_only_the_worker_the_watcher_stopped(monkeypatch):
    monkeypatch.setattr(memguard, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(memguard, "peak_gb", lambda: None)
    monkeypatch.setitem(memguard._job, "kills", 1)
    assert memguard.ran_out(0, memguard.WIN_KILL_CODE)
    assert not memguard.ran_out(0, 0)


def test_the_language_model_log_loses_its_colour_codes():
    assert llama._plain(b"\x1b[0;31mllama_model_load: error loading model\x1b[0m\r\n") == (
        "llama_model_load: error loading model"
    )


def _server_that_runs_out(monkeypatch, tmp_path, card_gb):
    model = tmp_path / "model.gguf"
    model.write_bytes(b"\0" * 3000)
    monkeypatch.setattr(workerproc, "SHARED_MEMORY", False)
    monkeypatch.setattr(workerproc, "gpu_memory", lambda: (0.5, card_gb))
    stopped = []

    async def stop_idle(keep):
        stopped.append(keep)
        return []

    monkeypatch.setattr(workerproc, "stop_idle", stop_idle)
    server = llama.Server(tmp_path / "llama-server", model, 2048)

    async def start_once():
        raise llama.LlmError("the language model stopped while loading (failed to allocate CUDA0 buffer)", "no_vram")

    monkeypatch.setattr(server, "_start_once", start_once)
    return server, stopped


def test_a_language_model_larger_than_the_card_says_it_never_fits(monkeypatch, tmp_path):
    server, stopped = _server_that_runs_out(monkeypatch, tmp_path, card_gb=2000 / 2**30)
    with pytest.raises(llama.LlmError) as info:
        asyncio.run(server.start())
    assert info.value.code == "too_large" and not stopped


def test_a_language_model_that_fits_the_card_asks_to_close_programs(monkeypatch, tmp_path):
    server, stopped = _server_that_runs_out(monkeypatch, tmp_path, card_gb=4.0)
    with pytest.raises(llama.LlmError) as info:
        asyncio.run(server.start())
    assert info.value.code == "no_vram" and stopped == [None]


def test_finding_the_speakers_with_a_model_larger_than_the_card(monkeypatch, tmp_path):
    class TooLarge:
        def __init__(self, binary, model, ctx):
            self.model = model

        async def start(self):
            raise llama.LlmError("failed to allocate", "too_large")

        async def stop(self):
            pass

    monkeypatch.setattr(cast, "Server", TooLarge)
    monkeypatch.setattr(cast, "installed", lambda root: True)
    with pytest.raises(registry.EngineError) as info:
        asyncio.run(cast.analyze(tmp_path, ["“Hello,” said Ruth."], "en", "fast", lambda p: None))
    assert info.value.code == "no_memory"
    assert info.value.message == (
        "Character voices (Gemma) cannot run on this computer: its language model is larger than the graphics card's "
        "memory. Read the book in one voice."
    )


GB = 2**30


def _growth(entry, ram, disk_total, disk_free, current=0):
    return memguard.page_file_growth(
        [entry], ram * GB, lambda _p: current * GB, lambda _p: (disk_total * GB, disk_free * GB)
    )


def test_a_system_managed_page_file_grows_no_further_than_an_eighth_of_its_disk():
    # 64 GB of RAM on a 1 TB disk with 600 GB free: three times the RAM would be 192 GB, Windows stops at 125
    assert _growth("?:\\pagefile.sys", 64, 1000, 600, current=10) == 115 * GB


def test_a_system_managed_page_file_on_a_big_disk_stops_at_three_times_the_ram():
    assert _growth("C:\\pagefile.sys 0 0", 32, 4000, 3000) == 96 * GB


def test_a_page_file_grows_no_further_than_the_free_disk_or_its_own_maximum():
    assert _growth("?:\\pagefile.sys", 64, 1000, 20, current=10) == 20 * GB
    assert _growth("C:\\pagefile.sys 4096 16384", 64, 1000, 600, current=4) == 12 * GB
