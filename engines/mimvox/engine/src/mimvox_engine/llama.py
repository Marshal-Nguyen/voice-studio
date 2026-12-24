"""llama.cpp's llama-server, started only while a local language model works: who speaks in a book, translation."""

from __future__ import annotations

import asyncio
import contextlib
import importlib.util
import json
import logging
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from collections import deque
from pathlib import Path
from typing import Any

from . import aio, config, memguard, pathcheck, workerproc
from .i18n import t
from .registry import EngineError

log = logging.getLogger("mimvox.llama")

LLAMA_DIR = "llama"
START_TIMEOUT_S = 240.0
REQUEST_TIMEOUT_S = 600.0


class LlmError(Exception):
    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code  # no_vram, no_memory or too_large when the model did not fit


NO_ROOM = re.compile(
    r"out of memory|failed to allocate|unable to allocate|alloc_buffer|failed to create context", re.IGNORECASE
)
COLOUR = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


_given: list[Path | None] = [None]


def configure(runtime: dict[str, Any]) -> None:
    """``[paths] llama``: the App Store app's own llama-server, in place of the one setup puts in the data folder."""
    _given[0] = config.runtime_path(runtime, "paths", "llama")


def server_path(data_root: str | Path) -> Path:
    if _given[0]:
        return _given[0]
    name = "llama-server.exe" if sys.platform == "win32" else "llama-server"
    return Path(data_root) / "runtime" / LLAMA_DIR / name


def _library_dirs() -> list[str]:
    """The CUDA runtime and cuBLAS that came with torch, which the CUDA build of llama-server links against."""
    out: list[str] = []
    for pkg in ("nvidia", "torch"):
        spec = importlib.util.find_spec(pkg)
        for root in (spec.submodule_search_locations or []) if spec else []:
            base = Path(root)
            found = [base / "lib"] if pkg == "torch" else [*base.glob("*/lib"), *base.glob("*/bin")]
            out += [str(p) for p in found if p.is_dir()]
    return out


def _env() -> dict[str, str]:
    env = dict(os.environ)
    key = "PATH" if sys.platform == "win32" else "DYLD_LIBRARY_PATH" if sys.platform == "darwin" else "LD_LIBRARY_PATH"
    try:
        env[key] = pathcheck.env_list(_library_dirs(), env.get(key))
    except pathcheck.Refused as refused:
        raise EngineError(
            "not_ready", pathcheck.said(refused.key, t), f"{key}: {refused}", reason=refused.key
        ) from None
    return env


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class Server:
    """llama-server on a free local port, the whole model on the GPU (``gpu`` False: on the processor)."""

    def __init__(self, binary: Path, model: Path, ctx: int, slots: int = 1, gpu: bool = True) -> None:
        self.binary, self.model = binary, model
        self.ctx, self.slots, self.gpu = ctx, slots, gpu
        self.proc: asyncio.subprocess.Process | None = None
        self.port = 0
        self.tail: deque[str] = deque(maxlen=12)
        self._drain: asyncio.Task[None] | None = None
        self._mark = 0

    async def start(self) -> None:
        try:
            await self._start_once()
        except LlmError as exc:
            if exc.code is None:
                raise
            if exc.code == "no_vram" and await aio.run_io(larger_than_card, self.model):
                raise LlmError(str(exc), "too_large") from None
            stopped = await workerproc.stop_idle(None)
            if not stopped:
                raise
            log.warning("no room for the language model; stopped %s, trying again", ", ".join(stopped))
            await self._start_once()

    async def _start_once(self) -> None:
        self.port = _free_port()
        args = [
            str(self.binary),
            # By name from its folder: llama.cpp on Windows opens a model path with non-ASCII letters as ANSI.
            *("-m", self.model.name, "--host", "127.0.0.1", "--port", str(self.port)),
            *("-ngl", "999", "--fit", "off", "-c", str(self.ctx), "-np", str(self.slots), "-fa", "on"),
            *("-ctk", "q8_0", "-ctv", "q8_0", "--no-webui", "--reasoning", "off"),
            *("--cache-ram", "0"),  # by default it keeps up to 8 GB of earlier prompts in RAM
            *(() if self.gpu else ("--device", "none")),
        ]
        t0 = time.time()
        self._mark = memguard.mark()
        self.proc = await asyncio.create_subprocess_exec(
            *args,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
            cwd=self.model.parent,
            env=_env(),
        )
        try:
            await asyncio.wait_for(self._until_ready(), START_TIMEOUT_S)
        except TimeoutError:
            await self.stop()
            raise LlmError(f"the language model did not start in {START_TIMEOUT_S:.0f} s") from None
        except BaseException:
            await self.stop()
            raise
        assert self.proc.stderr is not None
        self._drain = aio.spawn(self._read_rest(self.proc.stderr), name="llama-server-log")
        log.info("llama-server ready on port %d in %.1fs (%s)", self.port, time.time() - t0, self.model.name)

    async def _until_ready(self) -> None:
        assert self.proc is not None
        assert self.proc.stderr is not None
        while line := await self.proc.stderr.readline():
            text = _plain(line)
            self.tail.append(text)
            if "listening on" in text or "server is listening" in text:
                return
        code = await self.proc.wait()
        short = (
            "no_memory"
            if memguard.ran_out(self._mark, code)
            else "no_vram"
            if any(NO_ROOM.search(line) for line in self.tail)
            else None
        )
        raise LlmError(f"the language model stopped while loading ({' / '.join(list(self.tail)[-4:])})", short)

    async def _read_rest(self, stream: asyncio.StreamReader) -> None:
        while line := await stream.readline():
            self.tail.append(_plain(line))

    async def stop(self) -> None:
        proc, self.proc = self.proc, None
        if proc is not None and proc.returncode is None:
            proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(), 10.0)
            except TimeoutError:
                proc.kill()
                await proc.wait()
        if self._drain is not None:
            self._drain.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await self._drain

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/v1/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_S) as res:  # noqa: S310 - a fixed local http URL
                return json.loads(res.read())
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise LlmError(f"the language model did not answer ({exc})") from None

    async def ask(self, messages: list[dict[str, str]], max_tokens: int, **extra: Any) -> str:
        body = {
            "messages": messages,
            "temperature": 0,
            "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False},
            **extra,
        }
        res = await aio.run_io(self._post, body)
        try:
            return str(res["choices"][0]["message"]["content"] or "")
        except (KeyError, IndexError, TypeError):
            raise LlmError(f"unexpected answer from the language model: {str(res)[:200]}") from None


def _plain(line: bytes) -> str:
    return COLOUR.sub("", line.decode("utf-8", "replace")).rstrip()


def larger_than_card(model: Path) -> bool:
    """The model alone is larger than the whole graphics card, so it never fits there, whatever else is closed."""
    if workerproc.SHARED_MEMORY:
        return False
    _, total = workerproc.gpu_memory()
    try:
        return total is not None and model.stat().st_size >= total * 2**30
    except OSError:
        return False
