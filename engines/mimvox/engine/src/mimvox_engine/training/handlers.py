"""RVC training through Applio's CLI, with pause and resume.

A pause stops Applio only after a checkpoint is confirmed on disk (``_Watch``), or when ``PAUSE_PATIENCE_S`` runs out.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import os
import re
import shutil
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .. import aio, config, gpu_fallback, memguard, pathcheck, paths, rvc, tts, voices, worker_kit, workerproc
from ..i18n import t, tn
from ..registry import Context, EngineError, failure, method
from .plan import (
    MIN_TRAIN_MINUTES,
    dataset_parts,
    first_batch,
    free_vram_gb,
    recommended_epochs,
    wav_seconds,
)
from .proc import Step
from .progress import Tracker
from .resume import (
    PAUSE_PATIENCE_S,
    checkpoint_every,
    discard_logdir,
    features_ready,
    kill_orphans,
    logdir_for,
    model_name,
    prune_checkpoints,
    relocate,
    repair,
)

SAMPLE_RATE = 40000
EMIT_EVERY_S = 0.5
log = logging.getLogger("mimvox.training")
_VOICE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,80}$")
_FINAL_PTH = re.compile(r"^(?P<m>.+)_(?P<e>\d+)e_(?P<s>\d+)s\.pth$")

# Only the event loop changes these, so no locks.
_runs: dict[str, _Run] = {}
_active: str | None = None


class _Cancelled(Exception):
    pass


class _Paused(Exception):
    """Applio was stopped on purpose after a checkpoint."""


class _Shutdown(Exception):
    """The run marker stays, so the next engine start sees an interrupted run."""


class _StepFailed(Exception):
    def __init__(self, stage: str, code: int, tail: list[str]) -> None:
        super().__init__(f"{stage} exited with code {code}")
        self.stage, self.code, self.tail = stage, code, tail


class _Run:
    def __init__(self) -> None:
        self.step: Step | None = None
        self.tracker: Tracker | None = None
        self.watch: _Watch | None = None
        self.pause_requested = False
        self.pause_t = 0.0
        self.pause_timer: asyncio.TimerHandle | None = None
        self.pause_stop = False
        self.kept_epoch: int | None = None

    def request_pause(self) -> None:
        if not self.pause_requested:
            self.pause_requested = True
            self.pause_t = time.monotonic()
            # if no checkpoint is confirmed within the patience, stop anyway
            self.pause_timer = asyncio.get_running_loop().call_later(PAUSE_PATIENCE_S + 0.1, self._recheck)
        self._recheck()

    def _recheck(self) -> None:
        watch = self.watch
        if watch is not None:
            watch.check()

    def stop_for_pause(self) -> None:
        if self.pause_stop:
            return
        self.pause_stop = True
        step = self.step
        if step is not None:
            aio.spawn(step.kill(), name="train-pause-kill")

    def close(self) -> None:
        if self.pause_timer is not None:
            self.pause_timer.cancel()
            self.pause_timer = None


class _Watch:
    """Applio prints the end-of-epoch line before it saves the checkpoint, so the save of epoch ``e`` is complete only
    once a line of epoch ``e + 1`` shows up; a kill in between would tear the files."""

    def __init__(
        self,
        run: _Run,
        tracker: Tracker,
        logdir: Path,
        total: int,
        saved: tuple[int, int] | None,
        spe: int | None,
        on_confirm: Callable[[int, int, int | None], None],
    ) -> None:
        self.run, self.tracker, self.logdir, self.total = run, tracker, logdir, total
        self.every = checkpoint_every(total)
        self.saved = saved  # (epoch, step) of the newest confirmed checkpoint
        self.spe = spe  # steps per epoch
        self.inflight: tuple[int, int] | None = None
        self.on_confirm = on_confirm
        self.last_done = tracker.epochs_done
        self._books: asyncio.Future[Any] | None = None  # bookkeeping writes run in order

    def feed(self) -> None:
        t = self.tracker
        if t.epochs_done != self.last_done:
            self.last_done = t.epochs_done
            if t.epochs_done and t.last_step:
                self.spe = max(1, t.last_step // t.epochs_done)
            if t.epochs_done % self.every == 0 and t.epochs_done < self.total and t.last_step:
                self.inflight = (t.epochs_done, t.last_step)
        if self.inflight is not None and t.epoch > self.inflight[0]:
            self.saved, self.inflight = self.inflight, None
            self._book(self.saved[0], self.saved[1], self.spe)
        self._maybe_stop()

    def _book(self, epoch: int, step_no: int, spe: int | None) -> None:
        prev = self._books

        async def work() -> None:
            if prev is not None:
                await asyncio.gather(prev, return_exceptions=True)
            try:
                await aio.run_io(prune_checkpoints, self.logdir, step_no)
                await aio.run_io(self.on_confirm, epoch, step_no, spe)
            except Exception:
                log.exception("checkpoint bookkeeping failed")

        self._books = aio.spawn(work(), name="train-checkpoint")

    async def settle(self) -> None:
        if self._books is not None:
            await asyncio.gather(self._books, return_exceptions=True)

    def check(self) -> None:
        self._maybe_stop()

    def _maybe_stop(self) -> None:
        run, t = self.run, self.tracker
        if not run.pause_requested or run.pause_stop or t.stage != "train":
            return
        if self.inflight is not None or t.epochs_done >= self.total:
            return  # a save is being written, or the training is about to finish by itself
        if self.saved is None:
            return  # nothing to resume from yet
        if self.saved[0] >= t.epochs_done or time.monotonic() - run.pause_t >= PAUSE_PATIENCE_S:
            run.stop_for_pause()


def _atomic_json(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=paths.json_default), encoding="utf-8")
    tmp.replace(path)


def _atomic_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    shutil.copyfile(src, tmp)
    tmp.replace(dst)


def _dataset_sig(dataset_dir: Path) -> str:
    """A paused run only resumes on the data it extracted its features from."""
    h = hashlib.sha1(usedforsecurity=False)
    for p in dataset_parts(dataset_dir):
        st = p.stat()
        h.update(f"{p.name}:{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()[:16]


def _paused_info(ctx: Context, voice_id: str) -> dict[str, Any] | None:
    meta = voices.read_meta(config.data_dir(ctx), voice_id)
    p = meta.get("training_paused")
    return p if isinstance(p, dict) and isinstance(p.get("epoch"), int) else None


def _set_meta(ctx: Context, voice_id: str, **changes: Any) -> None:
    """A value of ``None`` removes the key."""

    def mutate(meta: dict[str, Any]) -> None:
        for k, v in changes.items():
            if v is None:
                meta.pop(k, None)
            else:
                meta[k] = v

    voices.update_meta(config.data_dir(ctx), voice_id, mutate)


def _check_runtime(ctx: Context) -> tuple[str, str]:
    paths = ctx.runtime.get("paths", {})
    interp = ctx.runtime.get("python", {}).get("rvc")
    applio = paths.get("applio")
    if not interp or not applio or not Path(interp).exists() or not (Path(applio) / "core.py").is_file():
        raise EngineError("not_ready", t("training.not_installed"))
    return interp, applio


def _discard_paused(ctx: Context, voice_id: str) -> None:
    discard_logdir(ctx.runtime, voice_id)
    _set_meta(ctx, voice_id, training_paused=None, training_run=None)


@method("train.start")
async def train_start(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    voice_id = params.get("voice_id")
    if not isinstance(voice_id, str) or not _VOICE_ID.match(voice_id):
        raise EngineError("bad_request", "voice_id is missing or invalid")
    epochs = params.get("epochs")
    if epochs is not None and (isinstance(epochs, bool) or not isinstance(epochs, int) or not 1 <= epochs <= 2000):
        raise EngineError("bad_request", "epochs must be an integer from 1 to 2000, or null for auto")
    restart = params.get("restart", False)
    if not isinstance(restart, bool):
        raise EngineError("bad_request", "restart must be true or false")
    voice_dir = Path(ctx.data_dir) / "voices" / voice_id
    if not await aio.run_io((voice_dir / "voice.json").is_file):
        raise EngineError("not_found", t("voices.gone"), f"voice {voice_id!r} does not exist")
    await voices.check_commercial(config.data_dir(ctx), voice_id)
    paused = await aio.run_io(_paused_info, ctx, voice_id)
    if paused is not None and not restart:
        raise EngineError(
            "paused",
            t("training.paused_at", epoch=paused["epoch"], total=paused["total_epochs"]),
        )
    return await _launch(ctx, voice_id, voice_dir, epochs, None, discard_first=paused is not None)


@method("train.resume")
async def train_resume(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    voice_id = params.get("voice_id")
    if not isinstance(voice_id, str) or not _VOICE_ID.match(voice_id):
        raise EngineError("bad_request", "voice_id is missing or invalid")
    voice_dir = Path(ctx.data_dir) / "voices" / voice_id
    if not await aio.run_io((voice_dir / "voice.json").is_file):
        raise EngineError("not_found", t("voices.gone"), f"voice {voice_id!r} does not exist")
    await voices.check_commercial(config.data_dir(ctx), voice_id)
    paused = await aio.run_io(_paused_info, ctx, voice_id)
    if paused is None:
        raise EngineError("bad_request", t("training.no_paused"))
    if paused.get("dataset_sig") not in (None, await aio.run_io(_dataset_sig, voice_dir / "dataset")):
        raise EngineError(
            "bad_request",
            t("training.recordings_changed"),
        )
    return await _launch(ctx, voice_id, voice_dir, int(paused["total_epochs"]), paused, discard_first=False)


def _dataset_seconds(dataset_dir: Path) -> tuple[int, float]:
    parts = dataset_parts(dataset_dir)
    return len(parts), sum(wav_seconds(p) for p in parts)


async def _launch(
    ctx: Context, voice_id: str, voice_dir: Path, epochs: int | None, resume: dict[str, Any] | None, discard_first: bool
) -> dict[str, Any]:
    global _active
    await aio.run_io(_check_runtime, ctx)
    nparts, seconds = await aio.run_io(_dataset_seconds, voice_dir / "dataset")
    if not nparts:
        raise EngineError("bad_request", t("training.no_recordings"))
    if seconds < MIN_TRAIN_MINUTES * 60:
        raise EngineError(
            "bad_request",
            t("training.too_little_speech", minutes=f"{seconds / 60:.1f}", min=f"{MIN_TRAIN_MINUTES:.0f}"),
        )
    total = int(epochs) if epochs is not None else recommended_epochs(seconds / 60.0)

    if tts.models_status()["tts"] in ("loading", "paused"):
        raise EngineError("not_ready", t("training.models_loading"), reason="loading")
    if _active is not None:
        raise EngineError("busy", t("training.already_running"))
    if tts.is_busy():
        raise EngineError("busy", t("training.speech_running"))
    _active = voice_id  # no await since the checks: the loop makes check-and-take atomic
    run = _Run()
    gpu = contextlib.AsyncExitStack()
    try:
        # Awaited before answering: the models are unloaded and the worker processes have exited. The job closes
        # the context when it ends, and the speech models reload.
        await gpu.enter_async_context(tts.gpu_released(ctx))
        if discard_first:
            await aio.run_io(_discard_paused, ctx, voice_id)

        async def body(job_id: str) -> None:
            await _job(ctx, job_id, run, voice_id, voice_dir, total, seconds, gpu, resume)

        job = ctx.start_job(body)
    except BaseException:
        await gpu.aclose()
        _active = None
        raise
    return {"job": job}


@method("train.pause")
async def train_pause(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    job = params.get("job")
    if not isinstance(job, str):
        raise EngineError("bad_request", "job is missing")
    run = _runs.get(job)
    if run is None:
        raise EngineError("not_found", t("training.not_running"))
    tracker = run.tracker
    if tracker is None or tracker.stage != "train":
        raise EngineError(
            "not_ready",
            t("training.not_learning_yet"),
        )
    run.request_pause()  # the answer is the `train.paused` event, after the next checkpoint
    return {"pausing": True}


@method("train.cancel")
async def train_cancel(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    """``{"job"}`` cancels a running job, ``{"voice_id"}`` discards a paused run."""
    job = params.get("job")
    voice_id = params.get("voice_id")
    if isinstance(job, str):
        ctx.cancel(job)
        return {}
    if isinstance(voice_id, str) and _VOICE_ID.match(voice_id):
        if _active == voice_id:
            raise EngineError("busy", t("training.voice_training"))
        await aio.run_io(voices.read_meta, config.data_dir(ctx), voice_id)  # not_found when the voice is gone
        await aio.run_io(_discard_paused, ctx, voice_id)
        return {}
    raise EngineError("bad_request", "job or voice_id is missing")


async def _job(
    ctx: Context,
    job: str,
    run: _Run,
    voice_id: str,
    voice_dir: Path,
    total: int,
    seconds: float,
    gpu: contextlib.AsyncExitStack,
    resume: dict[str, Any] | None,
) -> None:
    global _active
    started = time.monotonic()
    _runs[job] = run
    kept = ""
    try:
        await _train(ctx, job, run, voice_id, voice_dir, total, seconds, started, resume)
    except _Paused:
        pass  # `train.paused` was emitted by _train
    except _Shutdown:
        pass  # the run stays recorded as running and is "interrupted" at the next start
    except (_Cancelled, asyncio.CancelledError, KeyboardInterrupt):
        if not aio.closing():
            ctx.emit("train.error", {"code": "cancelled", "message": t("training.cancelled")}, job=job)
    except _StepFailed as e:
        if run.kept_epoch is not None:
            kept = tn("training.kept", run.kept_epoch)
        log.error("training step %s failed (exit code %s): %s", e.stage, e.code, " | ".join(e.tail[-5:]))
        code, message = _explain(e)
        ctx.emit("train.error", {"code": code, "message": message + kept}, job=job)
    except Exception as e:
        if run.kept_epoch is not None:
            kept = tn("training.kept", run.kept_epoch)
        error = failure(e, t("training.failed"))
        ctx.emit("train.error", {**error, "message": error["message"] + kept}, job=job)
    finally:
        run.close()
        await gpu.aclose()
        _runs.pop(job, None)
        _active = None


def _is_oom(tail: list[str]) -> bool:
    """Also the Triton/ptxas kernel compiler failing to get host memory: the same cure."""
    low = "\n".join(tail).lower()
    markers = ("out of memory", "out_of_device_memory", "ptxas fatal", "memory allocation failure", "bad allocation")
    return any(m in low for m in markers)


def _device_failure(lines: list[str]) -> str | None:
    """The first Applio line that shows the Intel GPU failing; Applio names its device in lines of its own."""
    for line in lines:
        text = line.replace(" on xpu:0", "")
        low = text.lower()
        if "warning" in low or "falling back" in low:
            continue  # oneDNN and SYCL warn about a path they skip and go on
        if ("error" in low or "failed" in low) and worker_kit.is_device_error(text):
            return line
    return None


def _explain(e: _StepFailed) -> tuple[str, str]:
    """(code, message) of a failed step."""
    short = "no_memory" if memguard.ran_out(0, e.code) else "no_vram" if _is_oom(e.tail) else None
    if short is not None:
        return "no_memory", workerproc.out_of_memory(t("training.label"), short, pick=False)
    return "internal", t("training.failed")


async def _train(
    ctx: Context,
    job: str,
    run: _Run,
    voice_id: str,
    voice_dir: Path,
    total: int,
    seconds: float,
    started: float,
    resume: dict[str, Any] | None,
) -> None:
    applio = Path(ctx.runtime["paths"]["applio"])
    interp = str(ctx.runtime["python"]["rvc"])
    backend = config.backend(ctx.runtime)
    model = model_name(voice_id)
    logdir = applio / "logs" / model
    core = str(applio / "core.py")
    tracker = Tracker(total)
    run.tracker = tracker
    last_emit = [0.0]
    log_dir = Path(ctx.data_dir) / "tmp"
    await aio.run_io(log_dir.mkdir, parents=True, exist_ok=True)
    applog = await aio.run_io((log_dir / f"train_{voice_id}.log").open, "a" if resume else "w", encoding="utf-8")
    paused = False
    kept = False
    shutdown = False

    def emit(force: bool = False) -> None:
        now = time.monotonic()
        if force or now - last_emit[0] >= EMIT_EVERY_S:
            last_emit[0] = now
            ctx.emit("train.progress", tracker.snapshot(), job=job)

    async def step(stage: str, args: list[str]) -> None:
        if aio.closing():
            raise _Shutdown
        on_cpu = gpu_fallback.on_cpu(rvc.PART)
        # Applio would look beside its real code: in the App Store build that is a link into the read-only app.
        env = {"APPLIO_LOGS_DIR": str(logdir.parent)}
        if on_cpu:
            env[rvc.DEVICE_ENV] = "cpu"
        s = Step([interp, core, *args], cwd=str(applio), env=env)
        run.step = s
        if run.pause_stop:
            s.killed = True
        watch_device = gpu_fallback.on_xpu(rvc.PART)
        device_lines: list[str] = []

        def on_line(line: str) -> None:
            applog.write(f"[{stage}] {line}\n")
            applog.flush()
            if watch_device and not device_lines and _device_failure([line]):
                device_lines.append(line)  # extraction only prints a file it could not do, and goes on
            changed = tracker.feed(line)
            watch = run.watch
            if watch is not None and stage == "train":
                watch.feed()
            if changed:
                emit(force=tracker.stage != stage)

        code = await s.run(on_line)
        run.step = None
        if code == 0 and any("Training failed for model" in ln for ln in s.tail):
            code = 1  # Applio reports a crashed training worker on its output but still exits with 0
        if code == 0 and device_lines:
            code = 1
        if aio.closing():
            raise _Shutdown
        if ctx.cancelled(job):
            raise _Cancelled
        if run.pause_stop:
            raise _Paused
        if s.killed:
            raise _Cancelled
        if code != 0:
            raise _StepFailed(stage, code, [*s.tail, *device_lines])

    def failed_on_gpu(e: _StepFailed) -> bool:
        """The Intel GPU failed the step: RVC moves to the processor for the session, where the step runs again."""
        if _is_oom(e.tail) or not gpu_fallback.on_xpu(rvc.PART):
            return False
        why = _device_failure(e.tail)
        if why is None:
            return False
        gpu_fallback.fall_back(rvc.PART, f"{e.stage}: {why}")
        applog.write(f"[plan] the Intel GPU failed {e.stage}: running it again on the processor\n")
        return True

    async def gpu_step(stage: str, args: list[str]) -> None:
        try:
            await step(stage, args)
        except _StepFailed as e:
            if not failed_on_gpu(e):
                raise
            await step(stage, args)

    def marker(dataset_sig: str, **kw: Any) -> dict[str, Any]:
        return {
            "model_name": model,
            "total_epochs": total,
            "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "dataset_sig": dataset_sig,
            **kw,
        }

    try:
        if gpu_fallback.on_xpu(rvc.PART):
            await rvc.check_device(ctx.runtime)
        start_epoch = 0
        saved: tuple[int, int] | None = None
        spe: int | None = None
        batch = cache = None
        skip_prepare = False
        if resume is not None:
            await aio.run_io(kill_orphans, logdir)
            if await aio.run_io(lambda: logdir.is_dir() and features_ready(logdir)):
                skip_prepare = True
                await aio.run_io(relocate, logdir)
                step_no = await aio.run_io(repair, logdir)
                spe = resume.get("steps_per_epoch") if isinstance(resume.get("steps_per_epoch"), int) else None
                if step_no is not None:
                    ep = (
                        resume["epoch"]
                        if resume.get("checkpoint_step") == step_no
                        else (step_no // spe if spe else resume["epoch"])
                    )
                    start_epoch = min(int(ep), total - 1)
                    saved = (start_epoch, step_no)
                else:
                    applog.write("[plan] no valid checkpoint left; training again from epoch 1 on the saved features\n")
                if isinstance(resume.get("batch_size"), int):
                    batch, cache = resume["batch_size"], bool(resume.get("cache_in_gpu"))
            else:
                applog.write("[plan] the saved features are gone; running the full pipeline again\n")
                await aio.run_io(pathcheck.remove_tree, logdir, ignore_errors=True)
            applog.write(f"[plan] resume: skip_prepare={skip_prepare} start_epoch={start_epoch}\n")

        sig = await aio.run_io(_dataset_sig, voice_dir / "dataset")
        origin = voices.shared_origin(await aio.run_io(voices.part_origins, voice_dir))
        await aio.run_io(
            _set_meta,
            ctx,
            voice_id,
            training_paused=None,
            training_run=marker(
                sig,
                **({"checkpoint_epoch": saved[0], "checkpoint_step": saved[1]} if saved else {}),
                **({"steps_per_epoch": spe} if spe else {}),
            ),
        )

        if not skip_prepare:
            # stale features would be reused
            await aio.run_io(pathcheck.remove_tree, logdir, ignore_errors=True)
            tracker.set_stage("preprocess")
            emit(force=True)
            await step(
                "preprocess",
                [
                    "preprocess",
                    "--model-name",
                    model,
                    "--dataset-path",
                    str(voice_dir / "dataset"),
                    "--sample-rate",
                    str(SAMPLE_RATE),
                    "--cut-preprocess",
                    "Automatic",
                    "--chunk-len",
                    "3.0",
                    "--overlap-len",
                    "0.3",
                    "--normalization-mode",
                    "pre",
                ],
            )

            tracker.set_stage("extract")
            emit(force=True)
            await gpu_step(
                "extract",
                [
                    "extract",
                    "--model-name",
                    model,
                    "--f0-method",
                    "rmvpe",
                    "--gpu",
                    "0",
                    "--sample-rate",
                    str(SAMPLE_RATE),
                    "--embedder-model",
                    "contentvec",
                ],
            )

        free_gb, _total_gb = await aio.run_io(free_vram_gb)
        if batch is None or cache is None:
            batch, cache = first_batch("cpu" if gpu_fallback.on_cpu(rvc.PART) else backend)
        applog.write(
            f"[plan] epochs={total} batch={batch} cache_in_gpu={cache} free_vram_gb={free_gb} dataset_s={seconds:.0f}\n"
        )

        def on_confirm(epoch: int, step_no: int, steps_per_epoch: int | None) -> None:  # IO pool
            _set_meta(
                ctx,
                voice_id,
                training_run=marker(
                    sig,
                    checkpoint_epoch=epoch,
                    checkpoint_step=step_no,
                    batch_size=batch,
                    cache_in_gpu=cache,
                    **({"steps_per_epoch": steps_per_epoch} if steps_per_epoch else {}),
                ),
            )

        while True:
            tracker.set_stage("train")
            tracker.epoch = tracker.epochs_done = start_epoch
            tracker.frac = start_epoch / total
            run.watch = _Watch(run, tracker, logdir, total, saved, spe, on_confirm)
            await aio.run_io(
                _set_meta,
                ctx,
                voice_id,
                training_run=marker(
                    sig,
                    batch_size=batch,
                    cache_in_gpu=cache,
                    **({"checkpoint_epoch": saved[0], "checkpoint_step": saved[1]} if saved else {}),
                    **({"steps_per_epoch": spe} if spe else {}),
                ),
            )
            emit(force=True)
            try:
                await step("train", _train_args(model, total, batch, cache))
                break
            except _StepFailed as e:
                if failed_on_gpu(e):
                    batch, cache = first_batch("cpu")
                    if run.watch is not None:
                        await run.watch.settle()
                    start_epoch, saved = await aio.run_io(_resume_point, logdir, run.watch, start_epoch, saved)
                    log.warning(
                        "the Intel GPU failed the training: going on on the processor from epoch %s", start_epoch
                    )
                    continue
                oom = _is_oom(e.tail)
                if not oom or (batch <= 2 and not cache):
                    raise
                if cache:
                    cache = False
                else:
                    batch = max(2, batch // 2)
                if resume is None:
                    await aio.run_io(_drop_checkpoints, logdir)
                    saved = None
                log.warning("out of memory, retrying with batch %s, cache=%s", batch, cache)
        if run.watch is not None:
            await run.watch.settle()
        run.watch = None

        # `core.py train` builds the index itself; build it explicitly only if that silently failed.
        index = logdir / f"{model}.index"
        if not await aio.run_io(index.is_file):
            tracker.set_stage("index")
            emit(force=True)
            await step("index", ["index", "--model-name", model, "--index-algorithm", "Auto"])
        pth = await aio.run_io(_final_pth, logdir, model)
        if pth is None or not await aio.run_io(index.is_file):
            have = sorted(p.name for p in logdir.glob("*.pth")) + sorted(p.name for p in logdir.glob("*.index"))
            applog.write(f"[error] final files missing; logdir has: {have}\n")
            raise EngineError("internal", t("training.not_saved"), f"see {applog.name}")
        done_epochs = int(_FINAL_PTH.match(pth.name).group("e"))  # type: ignore[union-attr]

        rvc_dir = voice_dir / "rvc"
        await aio.run_io(_atomic_copy, pth, rvc_dir / "model.pth")
        await aio.run_io(_atomic_copy, index, rvc_dir / "model.index")
        await aio.run_io(voices.set_origin, voice_dir, voices.MODEL, origin)
        await aio.run_io(
            _set_meta,
            ctx,
            voice_id,
            trained=True,
            trained_epochs=done_epochs,
            trained_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
            training_run=None,
            training_paused=None,
        )

        tracker.set_stage("index")
        tracker.frac = 1.0
        emit(force=True)
        ctx.emit(
            "train.done",
            {"voice_id": voice_id, "epochs": done_epochs, "elapsed_s": round(time.monotonic() - started, 1)},
            job=job,
        )
    except _Paused:
        paused = True
        if run.watch is not None:
            await run.watch.settle()
        await aio.run_io(_commit_pause, ctx, job, run, voice_id, voice_dir, logdir, total, model)
        raise
    except _Shutdown:
        shutdown = True
        raise
    except (_Cancelled, asyncio.CancelledError, KeyboardInterrupt):
        if aio.closing():  # cancelled by the engine shutdown, not by the user: leave the run resumable
            shutdown = True
            raise
        await aio.run_io(_set_meta, ctx, voice_id, training_run=None, training_paused=None)
        raise
    except BaseException:
        # A failure while learning (out of memory, a crashed worker) keeps what was saved so it can be resumed.
        if run.watch is not None:
            await run.watch.settle()
        step_no = (
            await aio.run_io(repair, logdir) if tracker.stage == "train" and await aio.run_io(logdir.is_dir) else None
        )
        watch = run.watch
        spe_now = watch.spe if watch else None
        epoch_now: int | None = None
        if step_no is not None:
            if watch and watch.saved and watch.saved[1] == step_no:
                epoch_now = watch.saved[0]
            elif spe_now:
                epoch_now = step_no // spe_now
            elif resume is not None:
                epoch_now = start_epoch
        if step_no is not None and epoch_now is not None and epoch_now < total:
            kept = True
            run.kept_epoch = epoch_now
            await aio.run_io(
                _set_meta,
                ctx,
                voice_id,
                training_run=None,
                training_paused={
                    "epoch": epoch_now,
                    "total_epochs": total,
                    "model_name": model,
                    "interrupted": True,
                    "paused_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "dataset_sig": _dataset_sig(voice_dir / "dataset"),
                    "checkpoint_step": step_no,
                    **({"steps_per_epoch": spe_now} if spe_now else {}),
                    **({"batch_size": batch, "cache_in_gpu": bool(cache)} if batch else {}),
                },
            )
        else:
            await aio.run_io(_set_meta, ctx, voice_id, training_run=None, training_paused=None)
        raise
    finally:
        applog.close()
        run.watch = None
        keep_env = bool(os.environ.get("MIMVOX_KEEP_APPLIO_LOGS"))
        if not paused and not kept and not keep_env and not shutdown:
            # Applio keeps GBs of features and checkpoints per model
            await aio.run_io(pathcheck.remove_tree, logdir, ignore_errors=True)


def _commit_pause(
    ctx: Context, job: str, run: _Run, voice_id: str, voice_dir: Path, logdir: Path, total: int, model: str
) -> None:
    watch = run.watch
    tracker = run.tracker
    step_no = repair(logdir)  # also drops a torn newer pair, so Applio cannot pick it up on resume
    spe = watch.spe if watch else None
    epoch = 0
    if step_no is not None:
        if watch and watch.saved and watch.saved[1] == step_no:
            epoch = watch.saved[0]
        elif spe:
            epoch = step_no // spe
        elif watch and watch.saved:
            epoch = watch.saved[0]
    train_args = _read_plan(ctx, voice_id)
    info = {
        "epoch": epoch,
        "total_epochs": total,
        "model_name": model,
        "paused_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "dataset_sig": _dataset_sig(voice_dir / "dataset"),
        **({"steps_per_epoch": spe} if spe else {}),
        **({"checkpoint_step": step_no} if step_no is not None else {}),
        **train_args,
    }
    _set_meta(ctx, voice_id, training_run=None, training_paused=info)
    ctx.emit(
        "train.paused",
        {
            "voice_id": voice_id,
            "epoch": epoch,
            "total_epochs": total,
            "paused_at": info["paused_at"],
            "reached_epoch": tracker.epochs_done if tracker else epoch,
        },
        job=job,
    )


def _read_plan(ctx: Context, voice_id: str) -> dict[str, Any]:
    try:
        run = voices.read_meta(config.data_dir(ctx), voice_id).get("training_run") or {}
    except EngineError:
        return {}
    out: dict[str, Any] = {}
    if isinstance(run.get("batch_size"), int):
        out["batch_size"] = run["batch_size"]
        out["cache_in_gpu"] = bool(run.get("cache_in_gpu"))
    return out


def recover_interrupted(ctx: Context) -> None:
    """At engine start: a ``training_run`` marker still set means the engine died during that training."""
    data = config.data_dir(ctx)
    for vid in voices.list_voice_ids(data):
        try:
            meta = voices.read_meta(data, vid)
            run = meta.get("training_run")
            if not isinstance(run, dict):
                continue
            logdir = logdir_for(ctx.runtime, vid)
            info: dict[str, Any] | None = None
            if logdir is not None and logdir.is_dir():
                kill_orphans(logdir)
                step_no = repair(logdir)
                spe = run.get("steps_per_epoch") if isinstance(run.get("steps_per_epoch"), int) else None
                total = int(run.get("total_epochs") or 0)
                if step_no is not None and total > 0 and features_ready(logdir):
                    if run.get("checkpoint_step") == step_no and isinstance(run.get("checkpoint_epoch"), int):
                        epoch = run["checkpoint_epoch"]
                    elif spe:
                        epoch = step_no // spe
                    else:
                        epoch = int(run.get("checkpoint_epoch") or 0)
                    if epoch < total:
                        try:
                            when = time.strftime(
                                "%Y-%m-%dT%H:%M:%S", time.localtime((logdir / f"G_{step_no}.pth").stat().st_mtime)
                            )
                        except OSError:
                            when = time.strftime("%Y-%m-%dT%H:%M:%S")
                        info = {
                            "epoch": epoch,
                            "total_epochs": total,
                            "model_name": model_name(vid),
                            "paused_at": when,
                            "interrupted": True,
                            "checkpoint_step": step_no,
                            **{
                                k: run[k]
                                for k in ("steps_per_epoch", "dataset_sig", "batch_size", "cache_in_gpu")
                                if k in run
                            },
                        }
            _set_meta(ctx, vid, training_run=None, training_paused=info)
            log.info(
                "training of %s was interrupted: %s",
                vid,
                f"resumable from epoch {info['epoch']}" if info else "nothing to resume",
            )
        except Exception:
            log.exception("could not check the interrupted training of %s", vid)


def _train_args(model: str, total: int, batch: int, cache: bool) -> list[str]:
    args = [
        "train",
        "--model-name",
        model,
        "--sample-rate",
        str(SAMPLE_RATE),
        "--total-epoch",
        str(total),
        # No --save-only-latest: it overwrites the checkpoint in place, so a kill during the save would destroy it.
        "--save-every-epoch",
        str(checkpoint_every(total)),
        "--batch-size",
        str(batch),
        "--gpu",
        "0",
        "--pretrained",
        "--vocoder",
        "HiFi-GAN",
        "--index-algorithm",
        "Auto",
    ]
    if cache:
        args.append("--cache-data-in-gpu")
    return args


def _resume_point(
    logdir: Path, watch: _Watch | None, start_epoch: int, saved: tuple[int, int] | None
) -> tuple[int, tuple[int, int] | None]:
    """(first epoch, saved checkpoint) to go on from after Applio stopped: its newest valid G/D pair."""
    step_no = repair(logdir)
    if step_no is None:
        return 0, None
    if watch is not None and watch.saved and watch.saved[1] == step_no:
        return watch.saved[0], watch.saved
    if watch is not None and watch.spe:
        return step_no // watch.spe, (step_no // watch.spe, step_no)
    return start_epoch, saved


def _final_pth(logdir: Path, model: str) -> Path | None:
    best: tuple[int, Path] | None = None
    for p in logdir.glob(f"{model}_*e_*s.pth"):
        m = _FINAL_PTH.match(p.name)
        if m and m.group("m") == model and (best is None or int(m.group("e")) > best[0]):
            best = (int(m.group("e")), p)
    return best[1] if best else None


def _drop_checkpoints(logdir: Path) -> None:
    for pattern in ("G_*.pth", "D_*.pth"):
        for p in logdir.glob(pattern):
            p.unlink(missing_ok=True)


async def on_shutdown() -> None:
    """The run's marker stays in ``voice.json``, so the next engine start resumes it as interrupted."""
    from . import proc

    await proc.kill_all()
