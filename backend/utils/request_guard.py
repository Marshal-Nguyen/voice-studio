"""Host / Origin checks and baseline response headers for the local API.

The server listens on loopback by default, and any web page the user opens
can make their browser send requests to it. ``RequestGuardMiddleware``
blocks the two ways a page can do that:

* DNS rebinding: a page on ``attacker.example`` re-points its hostname at
  127.0.0.1, so its requests reach this server as same-origin. The request
  still carries ``Host: attacker.example``, so connections that arrive on a
  loopback address must name a loopback host (or one listed in
  ``VOICEBOX_ALLOWED_HOSTS``).
* Cross-site requests: CORS only hides the response from the page, while
  a "simple" POST still runs. Requests with an ``Origin`` header must come
  from one of the app's own origins, the server's own origin, or
  ``VOICEBOX_CORS_ORIGINS``. Requests without ``Origin`` (curl, SDKs, MCP
  clients) are not browser cross-site requests and pass.

Every response also gets ``X-Content-Type-Options: nosniff``.
"""

import hmac
import ipaddress
import json
import logging
import os
import posixpath
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger(__name__)

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",  # Vite dev server
    "http://127.0.0.1:5173",
    "http://localhost:17493",
    "http://127.0.0.1:17493",
    "tauri://localhost",  # Tauri webview (macOS)
    "https://tauri.localhost",  # Tauri webview (Windows/Linux)
    "http://tauri.localhost",  # Tauri webview (Windows, some builds)
]

LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "[::1]"})


def _env_list(name: str) -> list[str]:
    return [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]


def get_cors_origins() -> list[str]:
    """App origins plus ``VOICEBOX_CORS_ORIGINS``, shared by CORS and the Origin check."""
    return DEFAULT_CORS_ORIGINS + _env_list("VOICEBOX_CORS_ORIGINS")


def _hostname(host: str) -> str:
    """Strip the port from a Host header value (``[::1]:17493`` -> ``[::1]``)."""
    host = host.strip().lower()
    if host.startswith("["):
        end = host.find("]")
        return host[: end + 1] if end != -1 else host
    if host.count(":") == 1:
        return host.split(":", 1)[0]
    return host


def _arrived_on_loopback(scope: Scope) -> bool:
    server = scope.get("server")
    if not server:
        return True
    try:
        address = ipaddress.ip_address(server[0])
    except ValueError:
        return True
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return address.is_loopback


def _rejection_body(path: str, reason: str, status_code: int = 403) -> dict:
    """OpenAI's error envelope under ``/v1`` (SDK clients parse it), FastAPI's shape elsewhere."""
    if path == "/v1" or path.startswith("/v1/"):
        if status_code == 401:
            return {
                "error": {
                    "message": f"{reason}. Supply a valid Authorization: Bearer <VOICEBOX_API_KEY> header.",
                    "type": "authentication_error",
                    "param": None,
                    "code": "invalid_api_key",
                }
            }
        return {
            "error": {
                "message": f"{reason}. Allow it with VOICEBOX_ALLOWED_HOSTS or VOICEBOX_CORS_ORIGINS.",
                "type": "invalid_request_error",
                "param": None,
                "code": "forbidden_host" if reason.startswith("Host") else "forbidden_origin",
            }
        }
    return {"detail": reason}


def _api_key() -> str | None:
    raw = os.environ.get("VOICEBOX_API_KEY", "").strip()
    return raw or None


_PROXY_HEADERS = (
    "x-forwarded-for",
    "forwarded",
    "x-real-ip",
    "cf-connecting-ip",
    "true-client-ip",
)


def is_loopback_client(request: Request) -> bool:
    """True only when the direct TCP peer is loopback and not forwarded by a reverse proxy."""
    if any(request.headers.get(h) for h in _PROXY_HEADERS):
        return False
    client = request.client
    if not client or not client.host:
        return False
    host = client.host.strip().lower()
    if host in ("localhost", "testclient"):
        return True
    try:
        addr = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return addr.is_loopback


def require_loopback_or_key(request: Request, action: str = "this operation") -> None:
    """Block sensitive host-filesystem or lifecycle actions from remote unauthenticated peers."""
    if is_loopback_client(request):
        return
    expected = _api_key()
    auth = request.headers.get("authorization", "")
    if expected and auth.startswith("Bearer ") and hmac.compare_digest(auth[7:].strip(), expected):
        return
    raise HTTPException(
        status_code=403,
        detail=f"{action} is restricted to loopback clients (or authenticated VOICEBOX_API_KEY requests)",
    )


def _is_public_spa_path(path: str) -> bool:
    if ".." in path or "%2f" in path.lower() or "%5c" in path.lower():
        return False
    normalized = posixpath.normpath(path or "/")
    return normalized in ("/", "/index.html", "/favicon.ico", "/health") or normalized.startswith("/assets/")


class RequestGuardMiddleware:
    """Pure ASGI middleware, so streaming and SSE responses pass through untouched."""

    def __init__(self, app: ASGIApp, allowed_origins: list[str], allowed_hosts: list[str]) -> None:
        self.app = app
        self.allow_any_origin = "*" in allowed_origins
        self.allowed_origins = {origin.rstrip("/").lower() for origin in allowed_origins}
        self.allow_any_host = "*" in allowed_hosts
        self.check_host_everywhere = bool(allowed_hosts) and not self.allow_any_host
        self.allowed_hosts = LOOPBACK_HOSTS | {_hostname(host) for host in allowed_hosts}

    def _rejection(self, scope: Scope) -> tuple[int, str] | None:
        headers: dict[bytes, str] = {}
        seen_single: set[bytes] = set()
        for key, value in scope.get("headers", []):
            k = key.lower()
            if k in (b"host", b"origin", b"authorization"):
                if k in seen_single:
                    return 400, f"Duplicate {k.decode('ascii')} header is not allowed"
                seen_single.add(k)
                headers[k] = value.decode("latin-1")
            elif k == b"sec-fetch-site":
                headers[k] = value.decode("latin-1").strip().lower()
        host = headers.get(b"host", "")
        origin = headers.get(b"origin")
        sec_fetch_site = headers.get(b"sec-fetch-site")
        method = scope.get("method", "")
        path = scope.get("path", "")

        # Optional Bearer auth via VOICEBOX_API_KEY (applies to all non-preflight API & MCP routes)
        expected_key = _api_key()
        has_valid_key = False
        if expected_key:
            auth = headers.get(b"authorization", "")
            given = auth[7:].strip() if auth.startswith("Bearer ") else ""
            has_valid_key = bool(given and hmac.compare_digest(given, expected_key))
            if method != "OPTIONS" and not _is_public_spa_path(path) and not has_valid_key:
                return 401, "Missing or invalid Bearer token"

        check_host = not self.allow_any_host and (self.check_host_everywhere or _arrived_on_loopback(scope))
        if check_host and _hostname(host) not in self.allowed_hosts:
            return 403, f"Host {host!r} is not allowed"

        if origin is None:
            # Block browser cross-site requests that omit Origin (e.g. <img>/<audio>/navigation)
            if (
                sec_fetch_site
                and sec_fetch_site not in ("same-origin", "none")
                and not self.allow_any_origin
                and not has_valid_key
                and not _is_public_spa_path(path)
            ):
                return 403, f"Cross-site request ({sec_fetch_site}) is not allowed"
            return None
        if self.allow_any_origin:
            return None
        if origin.rstrip("/").lower() in self.allowed_origins:
            return None
        parsed = urlsplit(origin)
        if parsed.scheme in ("http", "https") and host and parsed.netloc.lower() == host.strip().lower():
            return None
        return 403, f"Origin {origin!r} is not allowed"

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        rejected = self._rejection(scope)
        if rejected is not None:
            status_code, reason = rejected
            logger.warning(
                "Rejected %s %s (%d): %s (see VOICEBOX_ALLOWED_HOSTS / VOICEBOX_CORS_ORIGINS / VOICEBOX_API_KEY)",
                scope.get("method", "WEBSOCKET"),
                scope.get("path", ""),
                status_code,
                reason,
            )
            if scope["type"] == "websocket":
                await send({"type": "websocket.close", "code": 1008})
                return
            body = json.dumps(_rejection_body(scope.get("path", ""), reason, status_code)).encode()
            resp_headers = [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode()),
                (b"x-content-type-options", b"nosniff"),
            ]
            if status_code == 401:
                resp_headers.append((b"www-authenticate", b"Bearer"))
            await send(
                {
                    "type": "http.response.start",
                    "status": status_code,
                    "headers": resp_headers,
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        async def send_with_nosniff(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                if not any(key.lower() == b"x-content-type-options" for key, _ in headers):
                    headers.append((b"x-content-type-options", b"nosniff"))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_nosniff)


def configure_request_security(application: FastAPI) -> None:
    """Install CORS and the Host/Origin guard, with the guard outside CORS."""
    origins = get_cors_origins()
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials="*" not in origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(
        RequestGuardMiddleware,
        allowed_origins=origins,
        allowed_hosts=_env_list("VOICEBOX_ALLOWED_HOSTS"),
    )
