"""Host memory guard. Mimvox does not decide how much memory there is or how much a model needs: the operating system
does. Linux: while the kernel's pressure stall information says tasks wait for memory, the system reads memory back from
disk (major page faults) and Mimvox's workers grow, the largest worker is stopped and reported as out of memory; a
systemd scope without swap is the kernel's backstop.
Windows has no such information, and its low-memory notification fires on ordinary paging (measured on an 8 GB laptop,
where Chatterbox and Whisper still finished at that point); so the watcher keeps a ring of small buffers, touching one
per cycle, and when Windows has evicted the one touched a ring ago, it is evicting memory in use, which is the computer
starting to freeze. A Job Object caps the engine and its workers at the commit the other programs leave (under WDDM GPU
memory is charged to commit too). macOS: while Mimvox's footprint grows and the system's memory pressure is "warning"
with the system reading memory back from swap, or "critical", the worker that grew most is stopped; there is no kernel
limit an unprivileged process could set instead.
"""

from __future__ import annotations

import atexit
import collections
import functools
import logging
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .pathcheck import SANDBOXED

log = logging.getLogger("mimvox.memory")

WATCH_S = 0.2
# Share of the last second in which some task waited for memory (PSI). Measured on Debian with 13 GB: a normal 5 GB
# model load peaked at 0.12, a real shortage stayed at 0.7-0.9 while 5.5 GB went to swap.
# Measured on the 4070 machine: a training checkpoint save stalled 0.37 with 16 GB available and no major fault; on
# Debian every crossing of 0.3 while memory filled up came with major faults in the same second.
# In its scope only Mimvox's own wait counts: on Debian another program thrashing in a 1 GB limit stalled the system
# 0.31 while Mimvox loaded a model with 6 GB free; a real shortage stalled Mimvox 0.41 in the same second as the system.
STALL_WINDOW_S, STALL_SHARE = 1.0, 0.3
# Measured on an 8 GB laptop: memory used 2 s before and trimmed took at most 10x as long to touch again while Windows
# kept it in RAM, and 21-870x once it came back from disk, before the computer stalled.
RING_S, SLICE_BYTES, EVICTED_SHARE, SLOW_RATIO = 2.0, 2**20, 0.5, 20
PAGE = 4096
WIN_KILL_CODE = 0xC0000017  # STATUS_NO_MEMORY
LINUX_OOM_SCORE_ADJ = 500  # raising it needs no privileges
SCOPED = "MIMVOX_MEMORY_SCOPE"
FOOTPRINTS = "MIMVOX_FOOTPRINTS"  # read by scripts/build/sandbox_sitecustomize.py
# Exit codes of a Windows process whose allocation failed in native code (measured: VoxCPM2 under the job cap).
WIN_ALLOC_CRASH = {0xC0000005, 0xC0000017, 0xC0000409}
MAC_PRESSURE_WARN = 2
MAC_PRESSURE_CRITICAL = 4
# Measured: memory copied at 12 GB/s went from the pressure warning to critical in 0.25 s.
MAC_WATCH_FAST_S = 0.02
MAC_WATCH_S = 0.2
# Measured: after a stop the pressure was normal again in 0.15 s when the stopped worker had held most of the memory,
# and stayed at warning 2.6 s when idle models held it until the engine released them.
MAC_SETTLE_S = 2.0
# Measured: the swapper woke up to 2.2 s after Mimvox's footprint stopped growing (VoxCPM2 reading its weights).
MAC_GROWN_S = 5.0
# Measured on a 24 GB Mac during a request: beside idle memory of other programs the system swapped up to 3 GB out and
# read back at most 3.5% of Mimvox's footprint; beside a program that kept using 13 GB, 60% or more.
MAC_READ_BACK_SHARE = 0.25

# A Python that starts in the sandbox is not listed until it reports: for that long a new worker is looked for.
MAC_REPORTS_S = 20.0

_job: dict[str, object] = {"kills": 0}
_wake = threading.Event()
_psi: collections.deque[tuple[float, int, int]] = collections.deque()
_stopped: set[int] = set()  # stopped by the watcher and not gone yet
_ring: list[int] = []
_turn = [0]


def enter_scope() -> None:
    """Linux: run the engine again inside its own systemd scope, before anything else starts (the pipes are kept)."""
    if not sys.platform.startswith("linux") or os.environ.get(SCOPED):
        return
    run = shutil.which("systemd-run")
    if run is None:
        return
    base = [run, "--user", "--scope", "--quiet", "--collect"]
    try:
        subprocess.run([*base, "true"], check=True, timeout=15, capture_output=True, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return
    argv = [*base, "-p", "MemorySwapMax=0", "-p", "OOMPolicy=continue", "--", sys.executable, *sys.orig_argv[1:]]
    os.execve(run, argv, {**os.environ, SCOPED: "1"})  # noqa: S606


def setup() -> None:
    """Call before any worker starts: the workers inherit the job and the OOM score."""
    try:
        if sys.platform == "win32":
            _setup_windows()
            _ring.extend(_alloc(SLICE_BYTES) for _ in range(round(RING_S / WATCH_S)))
        elif sys.platform.startswith("linux"):
            _setup_linux()
        elif sys.platform == "darwin":
            _setup_darwin()
            return
        else:
            return
        threading.Thread(target=_watch, name="memory-watch", daemon=True).start()
    except Exception:
        log.exception("could not set up the memory guard")


def refresh() -> None:
    """Before each worker request: growth from here on counts for the watcher."""
    if "mac" in _job:
        _refresh_darwin()
        return
    try:
        _job["base"] = sum(_size(p) for p in _children())
    except Exception:
        log.debug("could not read the workers' memory", exc_info=True)
    if "handle" not in _job or os.environ.get("MIMVOX_RAM_LIMIT_GB"):
        return
    try:
        commit_limit, committed = _system_commit()
        ours = _job_commit()
        old, new = int(_job["limit"]), _limit_bytes(commit_limit, committed - ours)
        _set_limit(new)
        if abs(new - old) >= 2**30:
            log.info(
                "memory cap now %.1f GB (Mimvox uses %.1f GB, other programs %.1f GB of the %.1f GB limit)",
                new / 2**30,
                ours / 2**30,
                (committed - ours) / 2**30,
                commit_limit / 2**30,
            )
    except Exception:
        log.debug("could not refresh the memory cap", exc_info=True)


def peak_gb() -> float | None:
    if "mac" in _job:
        return float(_job.get("peak", 0)) / 2**30
    info = _query()
    return None if info is None else info.PeakJobMemoryUsed / 2**30


def mark() -> int:
    """Taken when a worker starts; ``ran_out`` compares against it."""
    _job["started"] = time.monotonic()
    _wake.set()
    return _stops()


def ran_out(since: int, code: int | None) -> bool:
    """Whether a worker that exited with ``code`` was stopped for want of memory: by the watcher, by the kernel's OOM
    killer, or (Windows) at the job's cap."""
    if sys.platform.startswith("linux"):
        if code != -signal.SIGKILL:
            return False
        return _stops() > since if "cgroup" in _job else True
    if sys.platform == "win32":
        if code is not None and code & 0xFFFFFFFF == WIN_KILL_CODE and _stops() > since:
            return True
        peak = peak_gb()
        return (
            "limit" in _job
            and peak is not None
            and peak * 2**30 >= 0.97 * float(_job["limit"])
            and code is not None
            and code & 0xFFFFFFFF in WIN_ALLOC_CRASH
        )
    if "mac" in _job:
        return code == -signal.SIGKILL and (_stops() > since or _pressure() >= MAC_PRESSURE_WARN)
    return False


def _stops() -> int:
    return int(_job["kills"]) + (_oom_kills() if "cgroup" in _job else 0)


def over(ours: int, base: int, short: bool) -> bool:
    """Whether the largest worker must stop: the system is short of memory while Mimvox grows."""
    return short and ours > base


def _watch() -> None:
    while True:
        _wake.clear()
        pids = _children()
        _stopped.intersection_update(pids)
        if not pids:
            _wake.wait()
            _refresh()  # pages of an idle ring may be out; a pause is not memory pressure
            continue
        try:
            sizes = {p: _size(p) for p in pids if p not in _stopped}
            ours = sum(sizes.values())
            if sizes and over(ours, int(_job.get("base", ours)), _short()):
                pid = max(sizes, key=lambda p: sizes[p])
                _job["kills"] = int(_job["kills"]) + 1
                _stopped.add(pid)
                _kill(pid)
                _job["base"] = ours - sizes[pid]
                _refresh()  # pages evicted before the stop would stop the next worker too
                log.warning(
                    "stopped pid %d (%.1f GB) for want of memory: the computer ran short while Mimvox grew to %.1f GB",
                    pid,
                    sizes[pid] / 2**30,
                    ours / 2**30,
                )
        except Exception:
            log.debug("memory watch failed", exc_info=True)
        time.sleep(WATCH_S)


def _short() -> bool:
    """The operating system's sign that memory runs short: Linux's pressure stall information, or on Windows memory
    used RING_S ago coming back from disk."""
    if sys.platform == "win32":
        return _ring_slow()
    return _stall() >= STALL_SHARE and _faulted()


def _ring_slow() -> bool:
    """Whether the slice touched a ring ago is out of the working set and came back from disk: touching it takes
    SLOW_RATIO times longer than touching it again. A trimmed page that is still in memory comes back at little cost."""
    if not _ring:
        return False
    addr = _ring[_turn[0] % len(_ring)]
    _turn[0] += 1
    if _nonresident(addr, SLICE_BYTES) < EVICTED_SHARE:
        _touch(addr)
        return False
    aged, fresh = _touch(addr), _touch(addr)
    return aged > SLOW_RATIO * fresh


def _refresh() -> None:
    for addr in _ring:
        _touch(addr)


def _alloc(size: int) -> int:
    ctypes, _, _, _ = _structs()
    addr = _k32().VirtualAlloc(None, size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
    if not addr:
        raise OSError(ctypes.get_last_error(), "VirtualAlloc failed")
    _touch(addr, size)
    return int(addr)


def _touch(addr: int, size: int = SLICE_BYTES) -> float:
    """Writes every page, without the GIL so no other thread's turn counts; returns the seconds it took."""
    ctypes, _, _, _ = _structs()
    start = time.perf_counter()
    ctypes.memset(addr, _turn[0] & 0xFF, size)
    return time.perf_counter() - start


def _nonresident(addr: int, size: int) -> float:
    ctypes, _, _, _ = _structs()

    class Entry(ctypes.Structure):
        _fields_ = [("va", ctypes.c_void_p), ("attributes", ctypes.c_size_t)]  # noqa: RUF012

    n = size // PAGE
    entries = (Entry * n)()
    for i in range(n):
        entries[i].va = addr + i * PAGE
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.QueryWorkingSetEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    if not psapi.QueryWorkingSetEx(_k32().GetCurrentProcess(), entries, ctypes.sizeof(entries)):
        return 0.0
    return sum(1 for e in entries if not e.attributes & 1) / n


def _kill(pid: int) -> None:
    if sys.platform != "win32":
        os.kill(pid, signal.SIGKILL)
        return
    k32 = _k32()
    h = k32.OpenProcess(PROCESS_TERMINATE, False, pid)
    if h:
        try:
            k32.TerminateProcess(h, WIN_KILL_CODE)
        finally:
            k32.CloseHandle(h)


def _children() -> list[int]:
    """The engine's worker processes (and theirs)."""
    if sys.platform == "win32":
        return [p for p in _job_pids() if p != os.getpid()] if "handle" in _job else []
    out, todo = [], [os.getpid()]
    while todo:
        for task in Path(f"/proc/{todo.pop()}/task").glob("*/children"):
            try:
                kids = [int(c) for c in task.read_text(encoding="ascii").split()]
            except OSError:
                continue
            out += kids
            todo += kids
    return out


def _size(pid: int) -> int:
    """RAM held by ``pid`` (Linux: resident; Windows: private commit); 0 once it has gone."""
    if sys.platform == "win32":
        return _private(pid)
    try:
        for line in Path(f"/proc/{pid}/status").read_text(encoding="ascii").splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass
    return 0


def _stall() -> float:
    """Share of the last STALL_WINDOW_S in which some task waited for memory (PSI), in the engine's scope if it has one;
    0 until a window has passed."""
    cgroup = _job.get("cgroup")
    try:
        line = Path(f"{cgroup}/memory.pressure" if cgroup else "/proc/pressure/memory").read_text(encoding="ascii")
        line = line.splitlines()[0]
        total = int(line.rsplit("total=", 1)[1])
    except (OSError, IndexError, ValueError):
        return 0.0
    now = time.monotonic()
    seen = _psi
    seen.append((now, total, _read_back()))
    while len(seen) > 2 and now - seen[1][0] >= STALL_WINDOW_S:
        seen.popleft()
    then, before, _ = seen[0]
    if now - then < STALL_WINDOW_S:
        return 0.0
    return (total - before) / 1e6 / (now - then)


def _faulted() -> bool:
    """Whether memory came back from disk during the stall's window."""
    return len(_psi) > 1 and _psi[-1][2] > _psi[0][2]


def _read_back() -> int:
    """In a scope: Mimvox's own evicted pages read back, and any swap read back. Without one, every major fault, which
    counts a model file's first read too."""
    cgroup = _job.get("cgroup")
    if cgroup:
        own = _counters(f"{cgroup}/memory.stat", "workingset_refault_anon", "workingset_refault_file")
        return own + _counters("/proc/vmstat", "pswpin")
    return _counters("/proc/vmstat", "pgmajfault")


def _counters(path: str, *keys: str) -> int:
    try:
        values = dict(line.split()[:2] for line in Path(path).read_text(encoding="ascii").splitlines())
        return sum(int(values.get(key, 0)) for key in keys)
    except (OSError, ValueError):
        return 0


def report(when: str) -> None:
    peak = peak_gb()
    if peak is None:
        return
    if "limit" in _job:
        log.info("memory %s: peak %.1f GB of the %.1f GB cap", when, peak, float(_job["limit"]) / 2**30)
    else:
        log.info("memory %s: peak %.1f GB", when, peak)


@functools.cache
def _structs() -> Any:
    import ctypes
    from ctypes import wintypes

    class Basic(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class Io(ctypes.Structure):
        _fields_ = [
            (n, ctypes.c_uint64)
            for n in (
                "ReadOperationCount",
                "WriteOperationCount",
                "OtherOperationCount",
                "ReadTransferCount",
                "WriteTransferCount",
                "OtherTransferCount",
            )
        ]

    class Extended(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", Basic),
            ("IoInfo", Io),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    class PerfInfo(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("CommitTotal", ctypes.c_size_t),
            ("CommitLimit", ctypes.c_size_t),
            ("CommitPeak", ctypes.c_size_t),
            ("PhysicalTotal", ctypes.c_size_t),
            ("PhysicalAvailable", ctypes.c_size_t),
            ("SystemCache", ctypes.c_size_t),
            ("KernelTotal", ctypes.c_size_t),
            ("KernelPaged", ctypes.c_size_t),
            ("KernelNonpaged", ctypes.c_size_t),
            ("PageSize", ctypes.c_size_t),
            ("HandleCount", wintypes.DWORD),
            ("ProcessCount", wintypes.DWORD),
            ("ThreadCount", wintypes.DWORD),
        ]

    return ctypes, wintypes, Extended, PerfInfo


JOB_OBJECT_BASIC_PROCESS_ID_LIST = 3
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
JOB_OBJECT_LIMIT_JOB_MEMORY = 0x200
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
PROCESS_TERMINATE = 0x0001
MEM_COMMIT, MEM_RESERVE, PAGE_READWRITE = 0x1000, 0x2000, 0x04


@functools.cache
def _k32() -> Any:
    ctypes, wintypes, _, _ = _structs()
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k32.QueryInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.c_void_p,
    ]
    k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    k32.VirtualAlloc.restype = ctypes.c_void_p
    k32.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
    return k32


def _system_commit() -> tuple[int, int]:
    """(commit limit, committed now) in bytes. The limit counts page file growth: Windows enlarges them near it."""
    ctypes, wintypes, _, perf_info = _structs()
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetPerformanceInfo.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    pi = perf_info()
    pi.cb = ctypes.sizeof(pi)
    if not psapi.GetPerformanceInfo(ctypes.byref(pi), pi.cb):
        raise OSError(ctypes.get_last_error(), "GetPerformanceInfo failed")
    growth = 0
    try:
        growth = page_file_growth(_paging_files(), pi.PhysicalTotal * pi.PageSize, _file_size, _disk_usage)
    except Exception:
        log.debug("could not read the page file settings", exc_info=True)
    return pi.CommitLimit * pi.PageSize + growth, pi.CommitTotal * pi.PageSize


def page_file_growth(
    entries: list[str], phys_total: int, file_size: Callable[[str], int], disk_usage: Callable[[str], tuple[int, int]]
) -> int:
    """``entries``: ``PagingFiles`` registry lines, "path initial_mb max_mb"; ``0 0``, no numbers or a ``?:`` path
    mean system-managed: three times the RAM (4 GB at least), but no more than an eighth of its disk."""
    total = 0
    for entry in entries:
        parts = entry.split()
        if not parts:
            continue
        path = parts[0]
        if path.startswith("?"):
            path = os.environ.get("SYSTEMDRIVE", "C:") + path[2:]
        nums = [int(n) for n in parts[1:3] if n.isdigit()]
        disk_total, disk_free = disk_usage(path)
        if len(nums) == 2 and nums[1] > 0:
            maximum = nums[1] * 2**20
        else:  # learn.microsoft.com: "how to determine the appropriate page file size"
            maximum = min(max(3 * phys_total, 4 * 2**30), disk_total // 8)
        current = file_size(path)
        total += max(0, min(maximum, current + disk_free) - current)
    return total


def _paging_files() -> list[str]:
    import winreg

    with winreg.OpenKey(
        winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management"
    ) as key:
        value, _ = winreg.QueryValueEx(key, "PagingFiles")
    return [v for v in (value if isinstance(value, list) else [value]) if v.strip()]


def _file_size(path: str) -> int:
    try:
        return Path(path).stat().st_size
    except OSError:
        return 0


def _disk_usage(path: str) -> tuple[int, int]:
    import shutil

    try:
        usage = shutil.disk_usage(Path(path).drive + "\\")
    except OSError:
        return 0, 0
    return usage.total, usage.free


def _job_pids() -> list[int]:
    ctypes, wintypes, _, _ = _structs()

    class PidList(ctypes.Structure):
        _fields_ = [  # noqa: RUF012
            ("NumberOfAssignedProcesses", wintypes.DWORD),
            ("NumberOfProcessIdsInList", wintypes.DWORD),
            ("ProcessIdList", ctypes.c_size_t * 256),
        ]

    ids = PidList()
    if not _k32().QueryInformationJobObject(
        _job["handle"], JOB_OBJECT_BASIC_PROCESS_ID_LIST, ctypes.byref(ids), ctypes.sizeof(ids), None
    ):
        raise OSError(ctypes.get_last_error(), "QueryInformationJobObject failed")
    return [int(p) for p in ids.ProcessIdList[: ids.NumberOfProcessIdsInList]]


def _job_commit() -> int:
    return sum(_private(p) for p in _job_pids())


def _private(pid: int) -> int:
    ctypes, wintypes, _, _ = _structs()
    k32 = _k32()
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]

    class Counters(ctypes.Structure):
        _fields_ = [  # noqa: RUF012
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            *[
                (n, ctypes.c_size_t)
                for n in (
                    "PeakWorkingSetSize",
                    "WorkingSetSize",
                    "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage",
                    "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage",
                    "PagefileUsage",
                    "PeakPagefileUsage",
                    "PrivateUsage",
                )
            ],
        ]

    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return 0
    try:
        c = Counters()
        c.cb = ctypes.sizeof(c)
        return int(c.PrivateUsage) if psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb) else 0
    finally:
        k32.CloseHandle(h)


def _set_limit(limit: int) -> None:
    ctypes, _, extended, _ = _structs()
    info = extended()
    info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_JOB_MEMORY | JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    info.JobMemoryLimit = limit
    if not _k32().SetInformationJobObject(
        _job["handle"], JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, ctypes.byref(info), ctypes.sizeof(info)
    ):
        raise OSError(ctypes.get_last_error(), "SetInformationJobObject failed")
    _job["limit"] = limit


def _setup_windows() -> None:
    ctypes, _, _, _ = _structs()
    k32 = _k32()
    commit_limit, committed = _system_commit()
    job = k32.CreateJobObjectW(None, None)
    if not job:
        raise OSError(ctypes.get_last_error(), "CreateJobObjectW failed")
    _job["handle"] = job  # never closed: closing it kills the job's processes
    limit = _limit_bytes(commit_limit, committed)
    _set_limit(limit)
    if not k32.AssignProcessToJobObject(job, k32.GetCurrentProcess()):
        _job.clear()
        raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject failed")
    log.info(
        "memory cap for the engine and its workers: %.1f GB (system commit limit %.1f GB, %.1f GB in use at start)",
        limit / 2**30,
        commit_limit / 2**30,
        committed / 2**30,
    )


def _limit_bytes(commit_limit: int, others: int) -> int:
    override = os.environ.get("MIMVOX_RAM_LIMIT_GB")
    if override:
        return int(float(override) * 2**30)
    return max(0, commit_limit - others)


def _query() -> Any:
    if "handle" not in _job:
        return None
    try:
        ctypes, _, extended, _ = _structs()
        info = extended()
        if not _k32().QueryInformationJobObject(
            _job["handle"], JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, ctypes.byref(info), ctypes.sizeof(info), None
        ):
            return None
        return info
    except Exception:
        return None


def _own_cgroup() -> Path | None:
    for line in Path("/proc/self/cgroup").read_text(encoding="ascii").splitlines():
        if line.startswith("0::"):
            path = Path("/sys/fs/cgroup") / line[3:].lstrip("/")
            return path if path.name.startswith("run-") and (path / "memory.max").is_file() else None
    return None


def _oom_kills() -> int:
    try:
        for line in (Path(str(_job["cgroup"])) / "memory.events").read_text(encoding="ascii").splitlines():
            if line.startswith("oom_kill "):
                return int(line.split()[1])
    except OSError:
        pass
    return 0


def _setup_linux() -> None:
    cgroup = _own_cgroup() if os.environ.get(SCOPED) else None
    if cgroup is not None:
        _job["cgroup"] = str(cgroup)
        override = os.environ.get("MIMVOX_RAM_LIMIT_GB")
        if override:
            (cgroup / "memory.max").write_text(str(int(float(override) * 2**30)), encoding="ascii")
            log.info("memory cap %s GB (MIMVOX_RAM_LIMIT_GB)", override)
    else:
        log.warning("no systemd scope for the engine: its memory is watched, but nothing stops it swapping")
    path = Path("/proc/self/oom_score_adj")
    current = int(path.read_text(encoding="ascii").strip() or 0)
    if current >= LINUX_OOM_SCORE_ADJ:
        return
    path.write_text(str(LINUX_OOM_SCORE_ADJ), encoding="ascii")
    log.info("OOM score raised to %d: Mimvox is stopped first if memory runs out", LINUX_OOM_SCORE_ADJ)


@functools.cache
def _darwin() -> Any:
    import ctypes

    libc = ctypes.CDLL(None, use_errno=True)
    libc.sysctlbyname.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
    libc.mach_host_self.restype = ctypes.c_uint32
    proc = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    proc.proc_listchildpids.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    proc.proc_pid_rusage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    return ctypes, libc, proc


def _sysctl_int(name: bytes, default: int) -> int:
    ctypes, libc, _ = _darwin()
    value = ctypes.c_uint64(0)
    size = ctypes.c_size_t(ctypes.sizeof(value))
    if libc.sysctlbyname(name, ctypes.byref(value), ctypes.byref(size), None, 0):
        return default
    return value.value & 0xFFFFFFFF if size.value == 4 else value.value


def _pressure() -> int:
    """The system's memory pressure level: 1 normal, 2 warning, 4 critical."""
    return _sysctl_int(b"kern.memorystatus_vm_pressure_level", 1)


def _free_level() -> int:
    """The share of memory the system counts as available, 0-100, for the log."""
    return _sysctl_int(b"kern.memorystatus_level", 100)


def _swapins() -> int:
    """Bytes the system has read back from swap since it started (``vm_statistics64.swapins``, in pages)."""
    ctypes, libc, _ = _darwin()
    stats = (ctypes.c_uint64 * 40)()
    count = ctypes.c_uint32(ctypes.sizeof(stats) // 4)
    if libc.host_statistics64(libc.mach_host_self(), 4, ctypes.byref(stats), ctypes.byref(count)):  # HOST_VM_INFO64
        return 0
    return int(stats[14]) * os.sysconf("SC_PAGESIZE")  # vm_statistics64.swapins: 64-bit slot 14


def _told(folder: str, pid: int) -> int:
    """What the Python process ``pid`` last wrote about itself."""
    try:
        return int.from_bytes(Path(folder, str(pid)).read_bytes(), "little")
    except OSError:
        return 0


def _mac_reporting(folder: str) -> list[int]:
    """Every live process that reports; the sandbox refuses the list of children."""
    pids = [int(file.name) for file in Path(folder).iterdir() if file.name.isdecimal()]
    for pid in pids[:]:
        try:
            os.kill(pid, 0)
        except OSError:  # gone, or its number now belongs to a process outside the sandbox
            pids.remove(pid)
            Path(folder, str(pid)).unlink(missing_ok=True)
    return pids


def _mac_children() -> list[int]:
    if folder := _job.get("reports"):
        return _mac_reporting(str(folder))
    ctypes, _, proc = _darwin()
    pids = (ctypes.c_int * 256)()
    n = proc.proc_listchildpids(os.getpid(), pids, ctypes.sizeof(pids))
    return [p for p in pids[: max(0, n)] if p > 0]


def _footprint(pid: int) -> int:
    """The memory the system charges to ``pid``, GPU buffers and compressed pages included; 0 once it has gone."""
    if pid != os.getpid() and (folder := _job.get("reports")):
        return _told(str(folder), pid)
    ctypes, _, proc = _darwin()
    info = (ctypes.c_uint64 * 32)()  # rusage_info_v0: the 16-byte uuid, then phys_footprint at index 9
    if proc.proc_pid_rusage(pid, 0, info) != 0:
        return 0
    return int(info[9])


def _refresh_darwin() -> None:
    pids = _mac_children()
    _job["sizes"] = sizes = {p: _footprint(p) for p in pids}
    _job["start"] = _footprint(os.getpid()) + sum(sizes.values())
    _job["ins"] = _swapins()


def pressing(
    pressure: int,
    ours: int,
    start: int,
    still_s: float,
    read_back: int,
    reading: bool,
    free: int = 0,
) -> bool:
    """The system runs short of memory because Mimvox grows: above its size when the request began and grown in the
    last MAC_GROWN_S (``still_s`` ago), while the pressure is critical with genuinely low free memory (<=10%) or swap
    thrashing, or a warning with the system reading memory back from swap (``reading``), ``read_back`` since the
    request began, at least MAC_READ_BACK_SHARE of Mimvox's footprint. On 16 GB Apple Silicon Macs, rapid safetensors
    loading can briefly spike vm_pressure_level=4 with 0 GB swap-in and >20% memory still available while macOS
    reclaims file cache; requiring either low free level or actual swap read-back avoids false-positive SIGKILLs."""
    if ours <= start or still_s > MAC_GROWN_S:
        return False
    thrashing = reading and read_back >= MAC_READ_BACK_SHARE * ours
    if pressure >= MAC_PRESSURE_CRITICAL:
        return free <= 10 or thrashing
    return pressure >= MAC_PRESSURE_WARN and thrashing


def settled(pressure: int, since: float) -> bool:
    """After a stop: the pressure is normal again, or the engine had MAC_SETTLE_S to release the idle models."""
    return pressure < MAC_PRESSURE_WARN or since >= MAC_SETTLE_S


def grower(sizes: dict[int, int], start: dict[int, int]) -> int:
    """The worker that grew most since the request began: the one a retry will start again after the idle ones made
    room."""
    return max(sizes, key=lambda p: (sizes[p] - start.get(p, 0), sizes[p]))


def _watch_darwin() -> None:
    # Neither a kqueue EVFILT_MEMORYSTATUS nor a dispatch memory pressure source ever fired in the engine (measured),
    # so the level is read, and only while a worker runs.
    before = 0
    while True:
        _wake.clear()
        pids = _mac_children()
        if not pids:
            before = 0
            coming = "reports" in _job and time.monotonic() - float(_job.get("started", 0)) < MAC_REPORTS_S  # type: ignore[arg-type]
            _wake.wait(MAC_WATCH_S if coming else None)
            continue
        rising = False
        try:
            ours = _tick_darwin(pids, before)
            rising, before = ours > before, ours
        except Exception:
            log.debug("memory watch failed", exc_info=True)
        time.sleep(MAC_WATCH_FAST_S if rising else MAC_WATCH_S)


def _tick_darwin(pids: list[int], before: int) -> int:
    """One look at the workers; returns Mimvox's footprint. After a stop nothing is decided until the stopped worker
    has gone and the system has settled, so that the request's retry runs once the idle models have released theirs."""
    sizes = {p: size for p in pids if (size := _footprint(p))}  # 0: ended, not reaped yet
    ours = _footprint(os.getpid()) + sum(sizes.values())
    _job["peak"] = max(ours, int(_job.get("peak", 0)))
    now = time.monotonic()
    if ours > before:
        _job["grew"] = now
    ins = _swapins()
    reading = ins > int(_job.get("last_ins", ins))
    _job["last_ins"] = ins
    _stopped.intersection_update(sizes)
    if _stopped:
        return ours
    pressure, free = _pressure(), _free_level()
    if "stop" in _job:
        if not settled(pressure, now - float(_job["stop"])):  # type: ignore[arg-type]
            return ours
        del _job["stop"]
        _job["start"], _job["ins"] = ours, ins
        return ours
    start = int(_job.get("start", 0))
    read_back = ins - int(_job.get("ins", ins))
    if not sizes or not pressing(pressure, ours, start, now - float(_job.get("grew", now)), read_back, reading, free):
        return ours
    pid = grower(sizes, _job.get("sizes", {}))
    _job["kills"] = int(_job["kills"]) + 1
    _job["stop"] = now
    _stopped.add(pid)
    os.kill(pid, signal.SIGKILL)
    log.warning(
        "stopped pid %d (%.1f GB) for want of memory: memory pressure %d, %.1f GB read back from swap (%d%% available) "
        "while Mimvox grew from %.1f to %.1f GB",
        pid,
        sizes[pid] / 2**30,
        pressure,
        read_back / 2**30,
        free,
        start / 2**30,
        ours / 2**30,
    )
    return ours


def _setup_darwin() -> None:
    if "mac" in _job:
        return
    _job["mac"] = True
    if SANDBOXED:
        _job["reports"] = os.environ[FOOTPRINTS] = tempfile.mkdtemp(prefix="mimvox-memory-")
        atexit.register(shutil.rmtree, _job["reports"], ignore_errors=True)
    _refresh_darwin()
    threading.Thread(target=_watch_darwin, name="memory-watch", daemon=True).start()
    log.info("memory watch: a worker is stopped when the system reads memory back from swap while Mimvox grows")
