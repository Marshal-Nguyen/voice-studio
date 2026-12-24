"""Engine method registry. ``async def`` handlers run on the event loop, the only thread that changes shared state;
plain ``def`` handlers run on the IO pool. Only ``server.py`` may write to stdout."""

from __future__ import annotations

import errno
import inspect
import logging
from collections.abc import Awaitable, Callable, Iterator
from typing import Any, Protocol

from . import pathcheck
from .i18n import t

Handler = Callable[["Context", dict[str, Any]], dict[str, Any] | Awaitable[dict[str, Any]]]
_METHODS: dict[str, Handler] = {}


log = logging.getLogger("mimvox.engine")


class EngineError(Exception):
    """``message`` is one plain sentence a person can read; technical text (exception, path, ffmpeg output) goes in
    ``detail``, which the API passes on and the app only logs. ``reason`` is a stable word for clients that act on
    the cause, since ``message`` is in the client's language."""

    def __init__(self, code: str, message: str, detail: str | None = None, reason: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail
        self.reason = reason

    def payload(self) -> dict[str, str]:
        out = {"code": self.code, "message": self.message}
        if self.reason:
            out["reason"] = self.reason
        if self.detail:
            out["detail"] = self.detail
        return out


def failure(exc: BaseException, message: str) -> dict[str, str]:
    """The ``{"code", "message", "detail"?}`` of a ``*.error`` event; an unexpected exception becomes ``internal``
    with ``message`` and is logged with its traceback."""
    if isinstance(exc, EngineError):
        return exc.payload()
    short = _out_of_memory(exc)
    if short is not None:
        log.warning("%s: %s", message, exc)
        return short
    refused = system_error(exc)
    if refused is not None:
        log.warning("%s: %s", message, refused.detail)
        return refused.payload()
    log.error("%s", message, exc_info=exc)
    return {"code": "internal", "message": message, "detail": f"{type(exc).__name__}: {exc}"}


def _causes(exc: BaseException) -> Iterator[BaseException]:
    seen: set[int] = set()
    e: BaseException | None = exc
    while e is not None and id(e) not in seen:
        seen.add(id(e))
        yield e
        e = e.__cause__ or e.__context__


def _out_of_memory(exc: BaseException) -> dict[str, str] | None:
    """A worker's out-of-memory sentence anywhere in the chain of causes."""
    for e in _causes(exc):
        code, text = getattr(e, "code", None), getattr(e, "message", None)
        if code in ("no_memory", "no_vram") and isinstance(text, str):
            return {"code": "no_memory", "message": text}
    return None


def system_error(exc: BaseException) -> EngineError | None:
    """A full disk, a file or folder the system refused (locked, read-only, no permission), or a path a check refused,
    anywhere in the chain of causes, as its sentence."""
    for e in _causes(exc):
        if isinstance(e, pathcheck.Refused) and e.key != pathcheck.MISSING:
            return EngineError("bad_request", pathcheck.said(e.key, t), str(e), reason=e.key)
        if getattr(e, "code", None) == "disk_full":
            return EngineError("internal", t("path.disk_full"), str(e))
        if not isinstance(e, OSError):
            continue
        detail = f"{type(e).__name__}: {e}"
        if e.errno == errno.ENOSPC:
            return EngineError("internal", t("path.disk_full"), detail)
        if e.filename is not None and (isinstance(e, PermissionError) or e.errno == errno.EROFS):
            return EngineError("bad_request", pathcheck.said(pathcheck.DENIED, t), detail, reason=pathcheck.DENIED)
    return None


class Context(Protocol):
    data_dir: str
    runtime: dict[str, Any]

    def emit(self, event: str, data: dict[str, Any], job: str | None = None) -> None:
        """Callable from any thread; events keep their order."""

    def start_job(self, fn: Callable[[str], Any]) -> str:
        """Return the job id at once. An async fn runs on the loop; a plain fn runs on the IO pool and must poll
        :meth:`cancelled` itself."""

    def cancelled(self, job: str) -> bool:
        """True once the app asked to cancel ``job``."""

    def cancel(self, job: str) -> None:
        """The job reports its own ``*.error`` with ``cancelled``."""


def method(name: str) -> Callable[[Handler], Handler]:
    def register(fn: Handler) -> Handler:
        if name in _METHODS:
            raise RuntimeError(f"method {name!r} registered twice")
        _METHODS[name] = fn
        return fn

    return register


def handlers() -> dict[str, Handler]:
    return dict(_METHODS)


def methods() -> dict[str, Callable[[Context, dict[str, Any]], dict[str, Any]]]:
    """Handlers as blocking calls for sync code. Never on the loop thread: an async handler waits on the loop."""
    return {name: (_blocking(fn) if inspect.iscoroutinefunction(fn) else fn) for name, fn in _METHODS.items()}  # type: ignore[misc]


def _blocking(fn: Handler) -> Callable[[Context, dict[str, Any]], dict[str, Any]]:
    def call(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
        from . import aio

        try:
            aio.loop()
        except RuntimeError:  # no engine loop: the `import` command line
            import asyncio

            return asyncio.run(fn(ctx, params))  # type: ignore[arg-type]
        return aio.run_sync(fn(ctx, params))  # type: ignore[arg-type]

    return call
