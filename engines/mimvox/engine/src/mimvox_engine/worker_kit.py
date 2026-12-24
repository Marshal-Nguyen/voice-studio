"""Event loop shared by the standalone workers. They load this file by path with ``-I`` in other interpreters, so it
uses the standard library only. Protocol: one JSON object per line each way; ``cancel`` and ``quit`` get no reply.
"""

import asyncio
import concurrent.futures
import contextlib
import errno
import json
import os
import re
import shutil
import sys
import threading
import traceback
from pathlib import Path


class Cancelled(Exception):
    """Raised inside an op by :meth:`Worker.check_cancel` after the engine cancelled it."""


class OpError(Exception):
    """``permanent``: trying again later cannot help (a computer with too little RAM in all)."""

    def __init__(self, code, message, permanent=False, reason=None):
        super().__init__(message)
        self.code = code
        self.permanent = permanent
        self.reason = reason


def write_audio(sf, path, data, sr, **kw):
    """``sf.write`` of ``soundfile`` that leaves no file at ``path`` when it fails. libsndfile names no cause: a write
    that failed where the disk has less room than the audio takes ran out of space."""
    try:
        sf.write(path, data, sr, **kw)
    except Exception as exc:
        path = Path(path)
        with contextlib.suppress(OSError):
            path.unlink(missing_ok=True)
        if shutil.disk_usage(path.absolute().parent).free < getattr(data, "nbytes", 0):
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC), str(path)) from exc
        raise


def no_room(exc):
    """A full disk anywhere in the chain of causes."""
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        if isinstance(exc, OSError) and exc.errno == errno.ENOSPC:
            return True
        exc = exc.__cause__ or exc.__context__
    return False


# On Windows the NVIDIA "CUDA sysmem fallback" (default since driver 536.40) moves an allocation that does not fit
# into system RAM instead of failing, starving the desktop; so every worker caps its PyTorch allocator itself.

# Measured: an idle Mimvox that kept its workers held 19 GB of commit and 6.6 GB of RAM. 0 keeps workers forever.
IDLE_EXIT_S = float(os.environ.get("MIMVOX_IDLE_EXIT_S", "600"))
NO_VRAM = "not enough free GPU memory: close programs that use the graphics card (games, video, browsers) and try again"
NO_RAM = "not enough free memory (RAM): close other programs and try again"
NO_COMMIT = (
    "not enough free memory: the graphics card has room, but Windows has no memory left to back it; close "
    "other programs and try again"
)


GPUS = ("cuda", "xpu")  # torch devices with memory of their own; ROCm builds use "cuda"


def torch_device(backend):
    """The torch device of a runtime.toml backend (a torch device name gives itself)."""
    name = str(backend or "").lower()
    if name in ("cuda", "rocm"):
        return "cuda"
    return name if name in ("xpu", "mps") else "cpu"


def accel(torch):
    """``torch.cuda`` (NVIDIA and ROCm builds) or ``torch.xpu`` (Intel), whichever has a device, else None."""
    for name in GPUS:
        api = getattr(torch, name, None)
        try:
            if api is not None and api.is_available():
                return api
        except Exception:
            pass
    return None


def gpu_device(torch):
    """The torch device of :func:`accel`: ``"cuda"``, ``"xpu"`` or None."""
    api = accel(torch)
    if api is None:
        return None
    return "xpu" if api is getattr(torch, "xpu", None) else "cuda"


def pick_device(torch, want):
    """``want`` (a backend or a torch device) when this torch can use it, else ``"cpu"``."""
    dev = torch_device(want)
    if dev == "mps":
        mps = getattr(torch.backends, "mps", None)
        return dev if mps is not None and mps.is_available() else "cpu"
    return dev if dev in GPUS and gpu_device(torch) == dev else "cpu"


def _gpu_api(start=False):
    torch = sys.modules.get("torch")
    if torch is None:
        return None
    try:
        api = accel(torch)
        if api is None or (not start and not api.is_initialized()):
            return None
    except Exception:
        return None
    return api


def disable_windows_miopen():
    torch = sys.modules.get("torch")
    # Windows ROCm: MIOpen JIT-compiles BatchNorm via hiprtc against MSVC headers and fails (miopenStatusUnknownError).
    if sys.platform == "win32" and torch is not None and getattr(getattr(torch, "version", None), "hip", None):
        with contextlib.suppress(Exception):
            torch.backends.cudnn.enabled = False


def gpu_fence(start=False):
    """Call it with ``start=True`` right before a model is first loaded onto the GPU, and before every op (the worker
    loop does). Returns the cap in GB."""
    disable_windows_miopen()
    api = _gpu_api(start)
    if api is None:
        return None
    try:
        free, total = api.mem_get_info()
        held = api.memory_reserved()
        allow = held + free
        api.set_per_process_memory_fraction(max(0.01, min(1.0, allow / total)))
        return allow / 2**30
    except Exception as exc:
        if not _FENCE_FAILED:
            _FENCE_FAILED.append(exc)
            print(f"the GPU memory cap could not be set, the card is used without it: {exc!r}", file=sys.stderr)
        return None


_FENCE_FAILED = []


def vram_message(exc):
    """On Windows a GPU allocation is charged to the system commit too: CUDA reports it as out of memory while the card
    still has room, and then the RAM is what has to be freed."""
    m = re.search(r"of which ([\d.]+) GiB is free", str(exc))
    return NO_COMMIT if sys.platform == "win32" and m and float(m.group(1)) >= 1.0 else NO_VRAM


def is_vram_error(exc):
    if type(exc).__name__ == "OutOfMemoryError":
        return True
    text = str(exc)
    return any(
        m in text
        for m in (
            "CUDA out of memory",
            "HIP out of memory",
            "XPU out of memory",
            "CUBLAS_STATUS_ALLOC_FAILED",
            "cudaErrorMemoryAllocation",
            "MPS backend out of memory",
            "OUT_OF_DEVICE_MEMORY",
        )
    )


# Windows ran out of commit: not enough memory or resources, the paging file is too small. Rust code (safetensors) gives
# only the text, so the code is looked for there too.
COMMIT_ERRORS = (8, 14, 1450, 1455)


def is_commit_error(exc):
    return (
        sys.platform == "win32"
        and isinstance(exc, OSError)
        and (
            getattr(exc, "winerror", None) in COMMIT_ERRORS or any(f"(os error {c})" in str(exc) for c in COMMIT_ERRORS)
        )
    )


DEVICE_ERRORS = (
    "xpu",
    "sycl",
    "level zero",
    "level_zero",
    "ze_result",
    "ur_result",
    "pi_error",
    "native api",
    "onednn",
    "dnnl",
    "could not create a primitive",
    "fp64",
    "device lost",
)


def is_device_error(exc):
    """An Intel GPU (XPU) failing at something, not running out of memory: the processor can do it instead."""
    return not is_vram_error(exc) and any(m in str(exc).lower() for m in DEVICE_ERRORS)


PROBE_TOLERANCE = 1e-2


def _probe_ops(torch, device):
    """Small versions of what RVC runs, on ``device``; the results and gradients come back on the CPU."""
    torch.manual_seed(0)
    conv1 = torch.nn.Conv1d(4, 4, 3, padding=1)
    conv2 = torch.nn.Conv2d(2, 2, 3, padding=1)
    gru = torch.nn.GRU(8, 8, batch_first=True, bidirectional=True)
    x1, x2, x3, wave = torch.randn(1, 4, 64), torch.randn(1, 2, 16, 16), torch.randn(1, 10, 8), torch.randn(2048)
    window = torch.hann_window(256)
    layers = [m.to(device) for m in (conv1, conv2, gru)]
    out1 = layers[0](x1.to(device))
    out2 = layers[1](x2.to(device))
    out3, _ = layers[2](x3.to(device))
    spec = torch.stft(wave.to(device), 256, hop_length=64, window=window.to(device), return_complex=True).abs()
    (out1.square().mean() + out2.square().mean() + out3.square().mean() + spec.mean()).backward()
    grads = [p.grad for m in layers for p in m.parameters()]
    found = [("conv1d", out1), ("conv2d", out2), ("gru", out3), ("stft", spec)]
    found += [(f"gradient {i}", g) for i, g in enumerate(grads)]
    return [(name, t.detach().cpu()) for name, t in found]


def probe_device(torch, device, ops=_probe_ops):
    """None when ``device`` gives the processor's results on :func:`_probe_ops`, else what went wrong."""
    try:
        want = ops(torch, "cpu")
        got = ops(torch, device)
        if [n for n, _ in want] != [n for n, _ in got]:
            return "the probe returned other results"
        for (name, a), (_, b) in zip(want, got):
            if tuple(a.shape) != tuple(b.shape):
                return f"{name}: shape {tuple(b.shape)} instead of {tuple(a.shape)}"
            if not bool(torch.isfinite(b).all()):
                return f"{name}: not a finite number"
            if not bool(torch.allclose(a, b, rtol=PROBE_TOLERANCE, atol=PROBE_TOLERANCE)):
                return f"{name}: differs from the processor's result"
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"
    return None


def gpu_release_cache():
    """Under WDDM cached GPU blocks still count against the system commit limit (measured: a freed 2 GB block still
    committed 2 GB)."""
    api = _gpu_api()
    if api is not None:
        with contextlib.suppress(Exception):
            api.empty_cache()


# Loading a model leaves pages in the working set that are not used again (measured: the RVC worker holds 2.0 GB after
# its first conversion and touches 0.4 GB per conversion). Windows keeps them unless the process trims itself.

TRIM_ABOVE_STEADY = 512 * 2**20


def _working_set():
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                *[(f"f{i}", ctypes.c_size_t) for i in range(6)],
            ]

        k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        c = Counters()
        c.cb = ctypes.sizeof(c)
        if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
            return None
        return c.WorkingSetSize
    except Exception:
        return None


def trim_working_set():
    if os.name != "nt":
        return
    try:
        import ctypes
        from ctypes import wintypes

        k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
        psapi.EmptyWorkingSet(k32.GetCurrentProcess())
    except Exception:
        pass


class _Trimmer:
    """The steady size is the working set after the op that follows a trim."""

    def __init__(self):
        self.steady = 0  # 0: nothing measured yet, so the first load is trimmed
        self.just_trimmed = False

    def after_op(self):
        now = _working_set()
        if now is None:
            return
        if self.just_trimmed:
            self.steady, self.just_trimmed = max(self.steady, now), False
            return
        if now <= self.steady + TRIM_ABOVE_STEADY:
            self.steady = max(self.steady, now)  # a small op after a trim must not set the bar low for the next one
            return
        import gc

        gc.collect()
        trim_working_set()
        self.just_trimmed = True


def gpu_cleanup():
    import gc

    gc.collect()
    gpu_release_cache()


def open_channels():
    """Call first, before importing anything chatty: library prints (also from C code) go to stderr.

    stdin points at NUL: on Windows a thread blocked in ``ReadFile`` on a synchronous pipe blocks every other request on
    that handle, and loading DLLs (``import torch``) makes one, so the op hung until the next line arrived.
    """
    out = os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\n")
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    fd = os.dup(0)
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    os.close(null)
    if os.name == "nt":
        import ctypes
        import msvcrt

        k32 = ctypes.windll.kernel32
        k32.SetStdHandle.argtypes = [ctypes.c_ulong, ctypes.c_void_p]
        k32.SetStdHandle(ctypes.c_ulong(-10 & 0xFFFFFFFF), ctypes.c_void_p(msvcrt.get_osfhandle(0)))
    with contextlib.suppress(AttributeError, ValueError):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    return os.fdopen(fd, "rb"), out


def _thread_lock_for_tqdm():
    # tqdm's default lock holds a multiprocessing semaphore; workers end with os._exit, so on Python 3.14 (forkserver)
    # the resource tracker reports it as leaked at every exit.
    try:
        from tqdm import tqdm
    except ImportError:
        return
    tqdm.set_lock(threading.RLock())


class Worker:
    """``idle``: ``(seconds, action)`` pairs; an action is ``"exit"`` or a callable run on the op thread that returns an
    event dict to send or None."""

    def __init__(self, name, inp, out, ops, idle=()):
        _thread_lock_for_tqdm()
        self.name = name
        self.inp, self.out = inp, out
        self.ops = dict(ops)
        self.idle = list(idle)
        self.exec = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="op")
        self._send_lock = threading.Lock()
        self._cancelled = set()
        self.current = None  # read by check_cancel on the op thread
        self._busy = 0
        self._timers = []
        self._trimmer = _Trimmer()
        self.trim = True  # off when the working set is the model itself (weights on the CPU)
        self.loop = None
        self._finished = None

    # any thread
    def send(self, obj):
        line = json.dumps(obj, ensure_ascii=False, default=str) + "\n"
        with self._send_lock:
            try:
                self.out.write(line)
                self.out.flush()
            except (OSError, ValueError):
                pass  # the engine is gone; stdin EOF ends us

    def log(self, msg):
        print(f"[{self.name}] {msg}", file=sys.stderr, flush=True)

    # op thread
    def check_cancel(self):
        if self.current is not None and self.current in self._cancelled:
            raise Cancelled

    def progress(self, payload):
        self.send({"id": self.current, "progress": payload})

    def run(self):
        """Then the caller should ``os._exit``."""
        asyncio.run(self._main())

    async def _main(self):
        self.loop = asyncio.get_running_loop()
        self._finished = self.loop.create_future()
        threading.Thread(target=self._pump, name="stdin-reader", daemon=True).start()
        self.send({"event": "ready"})
        self._arm_idle()
        reason = await self._finished
        self.log(f"exiting ({reason})")

    def _pump(self):
        try:
            for raw in iter(self.inp.readline, b""):
                self.loop.call_soon_threadsafe(self._on_line, raw)
        except (OSError, ValueError):
            pass
        finally:
            with contextlib.suppress(RuntimeError):
                self.loop.call_soon_threadsafe(self._finish, "stdin closed")

    def _finish(self, reason):
        if not self._finished.done():
            self._finished.set_result(reason)

    def _on_line(self, raw):
        line = raw.decode("utf-8", "replace").strip()
        if not line:
            return
        try:
            req = json.loads(line)
            if not isinstance(req, dict):
                raise TypeError("not an object")
        except (ValueError, TypeError):
            self.log(f"unreadable request: {line[:200]}")
            return
        op = req.get("op")
        if op == "quit":
            self._finish("quit")
            return
        if op == "cancel":
            rid = req.get("id", self.current)
            if rid is not None:
                self._cancelled.add(rid)
            return
        self._busy += 1
        self._disarm_idle()
        fut = self.loop.run_in_executor(self.exec, self._run_op, req)
        fut.add_done_callback(self._op_done)

    def _op_done(self, _fut):
        self._busy -= 1
        if self._busy == 0:
            self._arm_idle()

    def _run_op(self, req):
        """Op thread."""
        rid = req.get("id")
        self.current = rid
        try:
            self.check_cancel()
            fn = self.ops.get(req.get("op"))
            if fn is None:
                raise OpError("bad_request", f"unknown op {req.get('op')!r}")
            gpu_fence()
            result = fn(req)
            self.send({"id": rid, "ok": True, "result": result if isinstance(result, dict) else {}})
        except Cancelled:
            self.send({"id": rid, "ok": False, "code": "cancelled", "error": "cancelled"})
        except OpError as exc:
            self.send(
                {
                    "id": rid,
                    "ok": False,
                    "code": exc.code,
                    "error": str(exc),
                    **({"permanent": True} if exc.permanent else {}),
                    **({"reason": exc.reason} if exc.reason else {}),
                }
            )
        except MemoryError:
            gpu_cleanup()
            self.log(f"op {req.get('op')} ran out of RAM: {traceback.format_exc()}")
            self.send({"id": rid, "ok": False, "code": "no_memory", "error": NO_RAM, "reason": "no_ram"})
        except BaseException as exc:
            if is_commit_error(exc):
                gpu_cleanup()
                self.log(f"op {req.get('op')} ran out of memory: {exc}")
                self.send({"id": rid, "ok": False, "code": "no_memory", "error": NO_RAM, "reason": "no_ram"})
                return
            if is_vram_error(exc):
                gpu_cleanup()
                self.log(f"op {req.get('op')} ran out of GPU memory: {exc}")
                said = vram_message(exc)
                reason = "no_commit" if said is NO_COMMIT else "no_vram"
                self.send({"id": rid, "ok": False, "code": "no_vram", "error": said, "reason": reason})
                return
            self.log(f"op {req.get('op')} failed: {traceback.format_exc()}")
            if no_room(exc):
                self.send({"id": rid, "ok": False, "code": "disk_full", "error": str(exc), "reason": "disk_full"})
                return
            self.send({"id": rid, "ok": False, "code": "internal", "error": f"{type(exc).__name__}: {exc}"})
        finally:
            gpu_release_cache()
            if self.trim:
                self._trimmer.after_op()
            self.current = None
            self._cancelled.discard(rid)

    def _disarm_idle(self):
        for t in self._timers:
            t.cancel()
        self._timers = []

    def _arm_idle(self):
        self._disarm_idle()
        for seconds, action in self.idle:
            self._timers.append(self.loop.call_later(seconds, self._idle_fire, action))

    def _idle_fire(self, action):
        if self._busy:
            return  # an op started meanwhile (its end re-arms the timers)
        if action == "exit":
            self.send({"event": "exit", "reason": "idle"})
            self._finish("idle")
            return
        fut = self.loop.run_in_executor(self.exec, action)

        def sent(f):
            if not f.cancelled() and f.exception() is None and f.result():
                self.send(f.result())

        fut.add_done_callback(sent)
