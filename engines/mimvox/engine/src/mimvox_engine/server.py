from __future__ import annotations

import argparse
import asyncio
import concurrent.futures
import contextlib
import contextvars
import importlib
import inspect
import itertools
import json
import logging
import os
import re
import subprocess
import sys
import threading
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any, BinaryIO

from . import (
    __version__,
    aio,
    config,
    gpu_fallback,
    i18n,
    licence,
    llama,
    marknumber,
    media,
    memguard,
    pathcheck,
    paths,
    textlang,
    workerproc,
)
from .i18n import t
from .registry import EngineError, failure, handlers, method, methods, system_error

log = logging.getLogger("mimvox.server")

SHUTDOWN_GRACE_S = 20.0
_CLIENT: contextvars.ContextVar[str] = contextvars.ContextVar("mimvox_client", default="")


def ends_job(event: str) -> bool:
    return event == "redub.transcript" or event.endswith((".done", "_done", ".error", "_error", ".paused"))


class Server:
    """Implements ``registry.Context``. Created inside the running loop."""

    def __init__(self, out: BinaryIO, runtime: dict[str, Any], data_dir: Path) -> None:
        self.loop = asyncio.get_running_loop()
        aio.bind_loop(self.loop)
        self._out = out
        self._outq: asyncio.Queue[bytes | None] = asyncio.Queue()
        self._out_exec = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="stdout")
        self._writer = aio.spawn(self._write_lines(), name="stdout-writer")
        self.runtime = runtime
        self.data_dir = data_dir
        self._job_ids = itertools.count(1)
        self._jobs: dict[str, asyncio.Task[Any]] = {}
        self._cancelled: set[str] = set()
        self._ended: set[str] = set()
        self._ending = threading.Lock()
        self._requests: set[asyncio.Task[Any]] = set()
        self._closing = False
        self.languages: dict[str, str] = {}
        self.stopped: asyncio.Future[None] = self.loop.create_future()
        self.device: dict[str, Any] = {
            "backend": config.backend(runtime),
            "name": config.backend(runtime).upper(),
            "vram_gb": 0.0,
        }

    @staticmethod
    def _line(obj: dict[str, Any]) -> bytes:
        text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=paths.json_default) + "\n"
        # A file name that is not UTF-8 holds half a surrogate pair, which the app's parser refuses even escaped.
        return text.encode("utf-8", errors="replace")

    def _writable(self, error: dict[str, Any], message: str) -> dict[str, Any]:
        try:
            self._line(error)
        except Exception:
            log.exception("an error could not be written")
            return {"code": "internal", "message": message}
        return error

    def _put(self, line: bytes) -> None:
        aio.call_soon(self._outq.put_nowait, line)

    async def _write_lines(self) -> None:
        async for line in aio.queue_items(self._outq):
            batch = [line]
            for _ in range(self._outq.qsize()):  # whatever queued meanwhile goes out in the same write
                nxt = self._outq.get_nowait()
                if nxt is None:
                    self._outq.put_nowait(None)
                    break
                batch.append(nxt)
            await self.loop.run_in_executor(self._out_exec, self._write_bytes, b"".join(batch))

    def _write_bytes(self, data: bytes) -> None:
        try:
            self._out.write(data)
            self._out.flush()
        except (OSError, ValueError):
            log.warning("the app closed the protocol channel")
            self.loop.call_soon_threadsafe(self.request_shutdown)

    async def flush(self) -> None:
        self._outq.put_nowait(None)
        try:
            await asyncio.wait_for(self._writer, 10.0)
        except TimeoutError:
            log.warning("stdout writer did not finish")

    def emit(self, event: str, data: dict[str, Any], job: str | None = None) -> None:
        message = {"event": event, "job": job, "data": data}
        if job is None or not ends_job(event):
            self._put(self._line(message))
            return
        with self._ending:
            if job in self._ended:
                log.warning("job %s ended before its %s", job, event)
                return
            line = self._line(message)  # before the mark: a line that fails is no end of the job
            self._ended.add(job)
        self._put(line)

    def _result(self, rid: Any, result: dict[str, Any]) -> None:
        self._put(self._line({"id": rid, "result": result}))

    def _error(self, rid: Any, error: EngineError) -> None:
        if error.detail:
            log.warning("request failed: %s (%s)", error.message, error.detail)
        self._put(self._line({"id": rid, "error": self._writable(error.payload(), t("errors.internal"))}))

    def start_job(self, fn: Callable[[str], Any]) -> str:
        job = f"job-{next(self._job_ids)}"
        aio.call_soon(self._create_job, job, fn)
        return job

    def _create_job(self, job: str, fn: Callable[[str], Any]) -> None:
        body = fn(job) if inspect.iscoroutinefunction(fn) else aio.run_io(fn, job)
        self._jobs[job] = self.loop.create_task(self._run_job(job, body), name=job)

    async def _run_job(self, job: str, body: Any) -> None:
        error: Exception | None = None
        try:
            await body
        except asyncio.CancelledError:
            if not self._closing:
                log.info("job %s cancelled", job)
                error = EngineError("cancelled", t("errors.task_cancelled"))
        except Exception as exc:
            error = config.refused(exc) if isinstance(exc, pathcheck.Refused) else exc
        else:
            if not self._closing and job not in self._ended:
                error = RuntimeError("the job ended without an event")
        finally:
            self._jobs.pop(job, None)
            self._cancelled.discard(job)
        if error is not None:
            failed = t("errors.task_failed")
            self.emit("job.error", self._writable(failure(error, failed), failed), job=job)

    def cancelled(self, job: str) -> bool:
        return job in self._cancelled

    def cancel(self, job: str) -> None:
        aio.call_soon(self._cancel, job)

    def _cancel(self, job: str) -> None:
        task = self._jobs.get(job)  # (start_job schedules the task before it returns the id, so it exists by now)
        if task is None or task.done() or job in self._cancelled or job in self._ended:
            return  # a second cancel would interrupt the job while it tidies up
        if inspect.getcoroutinestate(task.get_coro()) == inspect.CORO_CREATED:
            self.loop.call_soon(self._cancel, job)  # a task cancelled before its first step never runs its body
            return
        self._cancelled.add(job)
        task.cancel()

    def job_running(self, job: str) -> bool:
        return job in self._jobs

    def on_line(self, raw: bytes) -> None:
        line = raw.decode("utf-8", errors="replace").strip()
        if not line or self._closing:
            return
        task = self.loop.create_task(self._handle(line))
        self._requests.add(task)
        task.add_done_callback(self._requests.discard)

    async def _handle(self, line: str) -> None:
        rid: Any = None
        try:
            req = json.loads(line)
            if not isinstance(req, dict):
                raise EngineError("bad_request", "invalid request: request must be an object")
            rid = req.get("id")
            client = req.get("client")
            _CLIENT.set(client if isinstance(client, str) else "")
            i18n.set_language(self.languages.get(_CLIENT.get(), i18n.DEFAULT))
            name = req.get("method")
            params = req.get("params") or {}
            if not isinstance(name, str) or not isinstance(params, dict):
                raise EngineError("bad_request", "need a string 'method' and an object 'params'")
            if name == "shutdown":
                self._result(rid, {})
                self.request_shutdown()
                return
            handler = handlers().get(name)
            if handler is None:
                raise EngineError("not_found", t("errors.unknown_request"), f"unknown method {name!r}")
            await aio.run_io(self._data_folder_there)
            if inspect.iscoroutinefunction(handler):
                result = await handler(self, params)
            else:
                result = await aio.run_io(handler, self, params)
            self._result(rid, result if isinstance(result, dict) else {})
        except EngineError as exc:
            self._error(rid, exc)
        except pathcheck.Refused as refusal:
            self._error(rid, config.refused(refusal))
        except ValueError as exc:
            self._error(rid, EngineError("bad_request", t("errors.invalid_request"), f"invalid request: {exc}"))
        except asyncio.CancelledError:
            self._error(rid, EngineError("cancelled", t("errors.shutting_down")))
            raise
        except Exception as exc:
            refused = system_error(exc)
            if refused is None:
                log.error("request failed: %s", traceback.format_exc())
            self._error(rid, refused or EngineError("internal", t("errors.internal"), f"{type(exc).__name__}: {exc}"))

    def _data_folder_there(self) -> None:
        """The engine made its data folder at start: one not there now is on a drive or in a folder that went away."""
        try:
            pathcheck.existing_folder(self.data_dir)
        except pathcheck.Refused as refused:
            raise EngineError("not_ready", t("path.data_folder"), str(refused), reason=refused.key) from None

    def request_shutdown(self) -> None:
        if not self.stopped.done():
            self.stopped.set_result(None)

    async def close(self) -> None:
        if self._closing:
            return
        self._closing = True
        aio.set_closing()
        try:
            from .training import handlers as training

            await training.on_shutdown()  # kills Applio first, leaving the run resumable (interrupted)
        except Exception:
            log.exception("could not stop the training")
        requests = [r for r in self._requests if not r.done()]
        if requests:  # requests are short: let the ones in flight answer (a job they start is cancelled below)
            await asyncio.wait(requests, timeout=10.0)
        tasks = [task for task in list(self._jobs.values()) + list(self._requests) if not task.done()]
        for task in tasks:
            task.cancel()
        if tasks:
            _done, pending = await asyncio.wait(tasks, timeout=SHUTDOWN_GRACE_S)
            if pending:
                log.warning("%d task(s) did not end within %.0f s", len(pending), SHUTDOWN_GRACE_S)
        await _stop_workers()


async def _stop_workers() -> None:
    from . import backends, rvc, speech, zsvc
    from .training import proc

    results = await asyncio.gather(
        rvc.shutdown(),
        speech.shutdown(),
        zsvc.shutdown(),
        proc.kill_all(),
        *(b.close() for b in backends.all_backends()),
        return_exceptions=True,
    )
    for r in results:
        if isinstance(r, BaseException):
            log.error("shutdown step failed", exc_info=r)


def _device_info(runtime: dict[str, Any]) -> dict[str, Any]:
    backend = config.backend(runtime)
    vendor = config.vendor(runtime)
    info: dict[str, Any] = {"backend": backend, "name": backend.upper(), "vram_gb": 0.0}
    if vendor:
        info["vendor"] = vendor
    if backend in ("rocm", "xpu"):
        device = runtime.get("device", {})
        info.update(
            name=str(device.get("name") or ("AMD GPU" if backend == "rocm" else "Intel GPU")),
            vram_gb=round(float(device.get("vram_gb", 0.0)), 1),
        )
    elif backend == "cuda":
        try:
            out = (
                subprocess.run(
                    ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=True,
                    stdin=subprocess.DEVNULL,
                    creationflags=aio.NO_WINDOW,
                )
                .stdout.strip()
                .splitlines()[0]
            )
            name, mem = [p.strip() for p in out.split(",")]
            info.update(name=name, vram_gb=round(float(mem) / 1024.0, 1))
            # The card in the computer now, not the one setup saw: the models' fit rules read it from the runtime.
            runtime.setdefault("device", {})["vram_gb"] = info["vram_gb"]
        except Exception:
            info["name"] = "NVIDIA GPU"
    elif backend == "mps":
        info["name"] = "Apple Silicon GPU"
    return info


def _models() -> dict[str, str]:
    from . import tts

    return tts.models_status()


def speech_languages() -> list[dict[str, Any]]:
    from . import backends
    from .backends import names

    return names.describe(backends.languages())


def _zero_shot_vc(ctx: Server) -> bool:
    from . import zsvc

    return zsvc.installed(ctx.runtime, ctx.data_dir, honour_off=False)


def _components(ctx: Server, zero_shot_vc: bool) -> list[str]:
    """Setup's COMPONENTS found on disk, turned off or not."""
    from . import cast, rvc, speech, translator
    from .backends import holos, omnivoice
    from .backends.clone import CHATTERBOX, DOTS, QWEN, VOXCPM, ZONOS

    translators = translator.installed(ctx.data_dir, honour_off=False)
    found = {
        "speech": omnivoice.core_installed(ctx.runtime),
        "omnivoice": omnivoice.installed(ctx.runtime, honour_off=False),
        "training": rvc.available(ctx.runtime, honour_off=False),
        "translation": "hy-mt3-1.8b" in translators,
        "better_translation": "hy-mt3-7b" in translators,
        "native_accent": zero_shot_vc,
        "music_removal": speech.separator_path(ctx.data_dir).is_file(),
        "omniasr": speech.omniasr_path(ctx.data_dir).is_file(),
        "better_noise_removal": speech.denoiser_path(ctx.data_dir) is not None,
        "ukrainian": holos.installed(ctx.runtime, honour_off=False),
        "voxcpm": VOXCPM.installed(ctx.runtime, honour_off=False),
        "chatterbox": CHATTERBOX.installed(ctx.runtime, honour_off=False),
        "zonos": ZONOS.installed(ctx.runtime, honour_off=False),
        "dots": DOTS.installed(ctx.runtime, honour_off=False),
        "qwen": QWEN.installed(ctx.runtime, honour_off=False),
        "cast": cast.installed(ctx.data_dir, honour_off=False),
    }
    return [name for name, ok in found.items() if ok]


def speech_models(ctx: Server) -> list[dict[str, Any]]:
    """The models a request may name in ``model`` (besides ``auto``), the main one first."""
    from . import backends

    for b in backends.all_backends():
        probe = getattr(b, "probe", None)
        if probe is not None:
            probe(ctx.runtime)
    installed = backends.selectable()
    return _describe_models(installed)


def _describe_models(installed: list[Any], auto: bool = True) -> list[dict[str, Any]]:
    from . import backends, marks

    first = {lang: backends.best_first(installed, lang)[0] for b in installed for lang in b.languages}
    return [
        {
            "id": b.name,
            "name": b.label,
            "languages": sorted(b.languages),
            "auto": sorted(lang for lang, best in first.items() if auto and best is b),
            "quality": backends.quality(b),
            "speed": backends.speed(b),
            "design": b.designs,
            "design_languages": backends.design_languages(b),
            "design_with": {lang: m.name for lang, m in backends.design_readers(b).items() if m is not b},
            "design_quality": backends.design_quality(b),
            "marks": [m for m in marks.ALL if m in b.marks],
        }
        for b in installed
    ]


def _blocked_models(found: list[str]) -> list[dict[str, Any]]:
    """Those ``speech_models`` lists in Personal mode and the licence leaves out."""
    from . import backends, components

    wanted = set(found) - set(components.turned_off())
    return _describe_models([b for b in backends.all_backends() if b.blocked() and b.name in wanted], auto=False)


def hello_info(ctx: Server) -> dict[str, Any]:
    from . import components, translator

    zero_shot_vc = _zero_shot_vc(ctx)
    models = speech_models(ctx)
    found = _components(ctx, zero_shot_vc)
    blocked = [c for c in found if components.blocked(c)]
    off = [c for c in found if components.off(c) and c not in blocked]
    return {
        "version": __version__,
        "device": {**ctx.device, "cpu_fallback": gpu_fallback.parts()},
        "models": _models(),
        "languages": speech_languages(),
        "translators": translator.installed(ctx.data_dir),
        "zero_shot_vc": zero_shot_vc and not components.off("native_accent"),
        "components": [c for c in found if not components.off(c)],
        "components_off": off,
        "components_blocked": blocked,
        "speech_models": models,
        "speech_models_blocked": _blocked_models(found),
        "commercial": licence.commercial(),
        "licence": licence.label(licence.number()) if licence.commercial() else None,
    }


@method("hello")
async def hello(ctx: Server, params: dict[str, Any]) -> dict[str, Any]:
    return hello_info(ctx)


@method("engine.language")
async def engine_language(ctx: Server, params: dict[str, Any]) -> dict[str, Any]:
    ctx.languages[_CLIENT.get()] = i18n.normalize(params.get("language"))
    return {}


@method("tts.languages")
async def tts_languages(ctx: Server, params: dict[str, Any]) -> dict[str, Any]:
    return {"languages": speech_languages()}


_BRACKETS = re.compile(r"\[[^\]\n]*\]")


@method("text.language")
async def text_language(ctx: Server, params: dict[str, Any]) -> dict[str, Any]:
    text = params.get("text")
    if not isinstance(text, str):
        raise EngineError("bad_request", "'text' must be a string")
    line = " ".join(_BRACKETS.sub(" ", text[:4000]).split())
    if sum(ch.isalpha() for ch in line) < 20:
        return {"language": None}
    among = {lang["code"] for lang in speech_languages()}
    return {"language": await aio.run_io(textlang.detect, line, among, 0.6)}


def _load_handlers() -> None:
    from . import book, components, design, media, results, textimport, tts, voices, watermark  # noqa: F401 - register their methods

    # written by other modules; may not exist in every checkout
    for pkg in ("dataset", "training", "redub", "videoexport"):
        try:
            importlib.import_module(f"{__package__}.{pkg}")
        except ImportError as exc:
            log.warning("optional module %r not loaded: %s", pkg, exc)


def _prepare_data_dir(data: config.DataDir) -> None:
    data.ensure()
    pathcheck.remove_tree(data.tmp, ignore_errors=True)  # scratch only
    data.tmp.mkdir(parents=True, exist_ok=True)


async def serve(runtime_path: str, data_dir: Path, out: BinaryIO, inp: BinaryIO) -> int:
    runtime = config.load_runtime(await aio.run_io(pathcheck.existing_file, runtime_path))
    config.skip_miopen_timing(runtime)
    config.run_rdna2_as_gfx1030(runtime)
    workerproc.NVIDIA = config.backend(runtime) == "cuda"
    data = config.DataDir(data_dir)
    server = Server(out, runtime, data.root)
    gpu_fallback.configure(runtime, server.emit)
    await aio.run_io(_prepare_data_dir, data)
    from . import components

    await aio.run_io(components.load, data.root)
    server.device = await aio.run_io(_device_info, runtime)
    media.configure(runtime)
    textlang.configure(runtime)
    llama.configure(runtime)
    media.add_to_path()
    await aio.run_io(_load_handlers)
    from . import tts

    try:  # a training the previous engine did not finish (app closed or crashed) becomes a resumable paused run
        from .training.handlers import recover_interrupted

        await aio.run_io(recover_interrupted, server)
    except Exception:
        log.exception("could not check for interrupted trainings")

    server.emit("ready", hello_info(server))
    aio.spawn(tts.load_models(server), name="model-loader")

    async def read_requests() -> None:
        try:
            async for raw in aio.read_lines(inp):
                server.on_line(raw)
            log.info("stdin closed: shutting down")
        finally:
            server.request_shutdown()

    reader = aio.spawn(read_requests(), name="stdin")
    await server.stopped
    reader.cancel()
    await server.close()
    await server.flush()
    return 0


class _CliContext:
    """Just enough of ``registry.Context`` for handlers that need no running engine (no events, no jobs)."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.runtime: dict[str, Any] = {}

    def emit(self, event: str, data: dict[str, Any], job: str | None = None) -> None:
        pass


def _data_folder(text: str) -> Path | EngineError:
    """The data folder, or why it cannot be used, asked of the system before anything is made in it."""
    try:
        return pathcheck.usable_folder(text)
    except pathcheck.Refused as refused:
        log.error("the data folder cannot be used: %s", refused)
        return EngineError("not_ready", t("path.data_folder"), str(refused), reason=refused.key)


def _import_cli(args: argparse.Namespace) -> int:
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING)
    folder = _data_folder(args.data_dir)
    if isinstance(folder, EngineError):
        sys.stderr.write(json.dumps({"error": folder.payload()}) + "\n")
        return 1
    data = config.DataDir(folder)
    data.ensure()
    with contextlib.suppress(OSError, ValueError):
        media.configure(config.load_runtime(data.root / "runtime.toml"))
    _load_handlers()
    params = {
        "name": args.name,
        "reference_path": args.reference,
        "dataset_dir": args.dataset_dir,
        "rvc_model": args.rvc_model,
        "rvc_index": args.rvc_index,
        "language": args.language,
    }
    try:
        result = methods()["voices.import"](_CliContext(data.root), params)  # type: ignore[arg-type]
    except (EngineError, pathcheck.Refused) as exc:
        error = config.refused(exc) if isinstance(exc, pathcheck.Refused) else exc
        sys.stderr.write(json.dumps({"error": error.payload()}) + "\n")
        return 1
    sys.stdout.write(json.dumps(result, ensure_ascii=False, default=paths.json_default) + "\n")
    return 0


def _licence_number(text: str) -> int:
    number = int(text) if text.isascii() and text.isdigit() else 0
    if not 0 < number < marknumber.COUNT:
        raise argparse.ArgumentTypeError(f"a licence number is 1 to {marknumber.COUNT - 1}, not {text!r}")
    return number


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mimvox_engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("serve", help="run the JSON-lines engine on stdin/stdout")
    sp.add_argument("--runtime", required=True, help="path to runtime.toml")
    sp.add_argument("--data-dir", required=True, help="data directory")
    sp.add_argument(
        "--commercial",
        type=_licence_number,
        metavar="NUMBER",
        help="Commercial mode: the number of the licence the speech is made under (default: Personal mode)",
    )
    ip = sub.add_parser("import", help="create a voice from existing recordings / RVC model and print it as JSON")
    ip.add_argument("--data-dir", required=True, help="data directory")
    ip.add_argument("--name", required=True, help="voice name")
    ip.add_argument("--reference", help="reference clip (becomes reference.wav)")
    ip.add_argument("--dataset-dir", help="folder with part<N>.wav files")
    ip.add_argument("--rvc-model", help="trained RVC .pth")
    ip.add_argument("--rvc-index", help="matching RVC .index")
    ip.add_argument(
        "--language",
        default=None,
        help="language the recordings are in (ISO 639-1 code such as en or uk; default en)",
    )
    args = ap.parse_args(argv)
    if args.cmd == "import":
        return _import_cli(args)
    licence.load(args.commercial)
    memguard.enter_scope()

    # Move the protocol channel to a private fd, then send everything else to stderr (also native writes to fd 1).
    out = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    inp = aio.detach_stdin()
    logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    memguard.setup()  # before any worker starts: they inherit the memory cap
    code = 1
    try:
        folder = _data_folder(args.data_dir)
        if isinstance(folder, EngineError):
            failed = {"reason": folder.reason, "message": folder.message}
            out.write(Server._line({"event": "failed", "job": None, "data": failed}))
        else:
            code = asyncio.run(serve(args.runtime, folder, out, inp))
    except BaseException:
        log.exception("engine failed")
        from .training import proc

        proc.kill_all_sync()  # never leave an Applio training behind
    memguard.report("at engine exit")
    with contextlib.suppress(OSError):
        out.flush()
    sys.stderr.flush()
    os._exit(code)  # do not wait for CUDA teardown or the stdin reader thread
