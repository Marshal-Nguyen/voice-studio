"""Client of the zero-shot voice converter, the one of Chatterbox (MIT)."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from pathlib import Path
from typing import Any

from . import components, config
from .workerproc import WorkerCancelled, WorkerClient, WorkerDied, WorkerError

log = logging.getLogger("mimvox.zsvc")

WORKER = Path(__file__).absolute().parent / "zsvc_worker.py"
MODEL_DIR = Path("models", "chatterbox")  # shared with the Chatterbox speech model
MODEL = "s3gen.pt"
STAMP = ".mimvox-converter-ok"
CONVERT_TIMEOUT_S = 180.0
STEPS = {"best": 10, "fast": 6}  # measured: 6 matched 10 in similarity and wrong letters


class ZsvcError(RuntimeError):
    pass


def model_dir(runtime: dict[str, Any], data_root: str | Path) -> Path:
    return config.runtime_path(runtime, "paths", "converter_model") or Path(data_root) / "runtime" / MODEL_DIR


def installed(runtime: dict[str, Any], data_root: str | Path, honour_off: bool = True) -> bool:
    if honour_off and components.off("native_accent"):
        return False
    model = model_dir(runtime, data_root)
    return (model / STAMP).is_file() and (model / MODEL).is_file()


class ZsvcWorker:
    """Hosted by the OmniVoice worker process: one PyTorch process for both models instead of two."""

    def __init__(self, model: str | Path, client: WorkerClient) -> None:
        self.where = {"model_dir": model}
        self.client = client
        self.warm_refs: set[tuple] = set()
        self.client.on_release.append(self.warm_refs.clear)

    def alive(self) -> bool:
        return self.client.alive()

    async def _call(self, op: str, params: dict[str, Any], timeout: float, start: bool = True) -> dict[str, Any]:
        try:
            return await self.client.call(f"zs_{op}", {**params, **self.where}, timeout=timeout, start=start)
        except (WorkerError, WorkerDied, WorkerCancelled) as exc:
            self.warm_refs.clear()
            raise ZsvcError(str(exc) or type(exc).__name__) from exc

    async def convert(
        self, src: str, dst: str, ref: str, timeout: float = CONVERT_TIMEOUT_S, steps: int = STEPS["best"]
    ) -> float:
        """``dst`` is a 24 kHz WAV of the same length. Returns the worker's elapsed seconds."""
        res = await self._call("convert", {"in": src, "out": dst, "ref": ref, "steps": int(steps)}, timeout)
        sig = ref_sig(ref)
        if sig:
            self.warm_refs.add(sig)
        return float(res.get("elapsed", 0.0))

    async def warm(self, ref: str) -> None:
        await self._call("warm", {"ref": ref}, 300.0)
        sig = ref_sig(ref)
        if sig:
            self.warm_refs.add(sig)

    def is_warm(self, ref: str) -> bool:
        return self.alive() and ref_sig(ref) in self.warm_refs

    async def release_gpu(self) -> None:
        if not self.alive():
            return
        self.warm_refs.clear()
        try:
            await self._call("release", {}, 60.0, start=False)
        except ZsvcError as exc:
            if isinstance(exc.__cause__, WorkerDied):
                return
            log.exception("could not release the converter's GPU memory")

    async def stop(self) -> None:
        """Only the models: the process is the speech model's and ends with it."""
        await self.release_gpu()


def ref_sig(path: str | Path) -> tuple | None:
    path = Path(path)
    try:
        st = path.stat()
    except OSError:
        return None
    return (path.absolute(), st.st_mtime_ns, st.st_size)


class Bound:
    def __init__(self, worker: ZsvcWorker, ref: str, turn: asyncio.Lock | None, quality: str = "best") -> None:
        self.worker = worker
        self.ref = ref
        self.turn = turn
        self.steps = STEPS.get(quality, STEPS["best"])

    async def convert(self, src: str, dst: str, timeout: float = CONVERT_TIMEOUT_S) -> float:
        async with gpu_turn(self.turn):
            return await self.worker.convert(src, dst, self.ref, timeout, self.steps)


_WORKER: ZsvcWorker | None = None
_TURN: asyncio.Lock | None = None


def get(runtime: dict[str, Any], data_root: str | Path) -> ZsvcWorker | None:
    global _WORKER
    if not installed(runtime, data_root):
        return None
    if _WORKER is None:
        from .backends.omnivoice import OMNIVOICE, core_installed

        if not core_installed(runtime):
            return None
        _WORKER = ZsvcWorker(model_dir(runtime, data_root), OMNIVOICE._ensure_client(runtime))
    return _WORKER


def turn_lock(vram_gb: float) -> asyncio.Lock | None:
    """On a graphics card the converter and the speech model take turns; ``vram_gb`` 0 (no card) means no lock. Loop
    thread."""
    global _TURN
    if not float(vram_gb or 0.0) > 0.0:
        return None
    if _TURN is None:
        _TURN = asyncio.Lock()
    return _TURN


def gpu_turn(lock: asyncio.Lock | None) -> contextlib.AbstractAsyncContextManager[Any]:
    return lock if lock is not None else contextlib.nullcontext()


async def release_gpu() -> None:
    if _WORKER is not None:
        await _WORKER.release_gpu()


async def shutdown() -> None:
    if _WORKER is not None:
        await _WORKER.stop()
