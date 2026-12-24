"""Safe URL media downloader (yt-dlp) for Voice Studio voice cloning.

Supports 1,000+ public video/audio sites (YouTube, TikTok, Facebook Watch/Reels,
Instagram Reels, X/Twitter, SoundCloud, Vimeo, direct MP4/MP3 URLs, etc.) while
enforcing strict SSRF protection, audio-only fast downloads, duration/size caps,
and clean error reporting.
"""

from __future__ import annotations

import ipaddress
import logging
import socket
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

MAX_URL_LENGTH = 2048
MAX_URLS_PER_REQUEST = 10
MAX_DOWNLOAD_MB = 120
MAX_DURATION_SECONDS = 7200  # 2 hour hard cap
# Audio-only streams are ~1 MB/min, so videos <= 45 min download fast and reliably via yt-dlp's
# native Python downloader (avoiding ffmpeg external-downloader exit code 8 on YouTube DASH/HLS).
SLICE_THRESHOLD_SECONDS = 2700
SLICE_SECONDS = 240

_BLOCKED_HOSTNAMES = frozenset({"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"})


def _is_blocked_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return bool(
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    )


def validate_media_url(raw_url: str, *, resolve_dns: bool = True) -> str:
    """Validate and sanitize a remote video/audio URL, blocking SSRF targets."""
    url = (raw_url or "").strip()
    if not url or len(url) > MAX_URL_LENGTH:
        raise ValueError("URL must be between 1 and 2048 characters")
    if any(ch in url for ch in ("\x00", "\r", "\n")):
        raise ValueError("URL contains invalid control characters")

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme '{parsed.scheme or 'none'}' (only http/https allowed)")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise ValueError("URL must include a valid hostname")
    if host in _BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
        raise ValueError("Local or internal hostnames are not allowed")

    # Direct IP literal check
    try:
        ipaddress.ip_address(host)
        if _is_blocked_ip(host):
            raise ValueError("Private, loopback, or link-local IP addresses are not allowed")
        return url
    except ValueError as exc:
        if "not allowed" in str(exc):
            raise

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise ValueError(f"Could not resolve hostname '{host}'") from exc
        for info in infos:
            resolved_ip = info[4][0]
            if _is_blocked_ip(resolved_ip):
                raise ValueError(f"Hostname '{host}' resolves to a blocked private/internal IP address")

    return url


def _friendly_download_error(exc: Exception) -> str:
    msg = str(exc).strip()
    low = msg.lower()
    if "sign in" in low or "login" in low or "cookies" in low or "private" in low or "registered users" in low:
        return "Video yêu cầu đăng nhập hoặc đang ở chế độ riêng tư — hãy tải file về máy rồi kéo thả vào."
    if "captcha" in low or "confirm you’re not a bot" in low or "confirm you're not a bot" in low or "429" in low:
        return "Nền tảng đang chặn bot / yêu cầu CAPTCHA — hãy tải file về máy rồi kéo thả vào."
    if "unavailable" in low or "removed" in low or "not available" in low or "404" in low:
        return "Video không tồn tại, đã bị xóa hoặc bị giới hạn khu vực."
    if "live" in low and "stream" in low:
        return "Không hỗ trợ tải livestream đang phát trực tiếp."
    return msg[:220] if msg else f"Download failed ({type(exc).__name__})"


def download_audio_from_url(
    raw_url: str,
    out_dir: Path,
    index: int,
    *,
    max_filesize_mb: int = MAX_DOWNLOAD_MB,
    max_duration_s: int = MAX_DURATION_SECONDS,
) -> tuple[Path, dict[str, Any]]:
    """Download the best audio stream from a public URL into ``out_dir`` using ``yt-dlp``.

    For long videos (>3.5 min), automatically restricts download to the first 3 minutes
    of audio so cloning remains fast and lightweight.
    """
    url = validate_media_url(raw_url, resolve_dns=True)

    try:
        import yt_dlp
        from yt_dlp.utils import download_range_func
    except ImportError as exc:
        raise RuntimeError("yt-dlp is not installed in the backend environment") from exc

    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"url_{index:02d}"
    outtmpl = str(out_dir / f"{stem}.%(ext)s")

    def _match_filter(info: dict[str, Any], *, incomplete: bool = False) -> str | None:
        if info.get("is_live"):
            return "Live streams are not supported"
        dur = info.get("duration")
        if isinstance(dur, (int, float)) and dur > max_duration_s:
            return f"Video duration ({int(dur)}s) exceeds the {max_duration_s}s limit"
        return None

    probe_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 20,
        "retries": 2,
        "extract_flat": False,
        "skip_download": True,
        "match_filter": _match_filter,
    }

    title = ""
    extractor = ""
    duration_s: float | None = None
    try:
        with yt_dlp.YoutubeDL(probe_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if isinstance(info, dict):
                title = str(info.get("title") or "")[:120]
                extractor = str(info.get("extractor_key") or info.get("extractor") or "")[:40]
                raw_dur = info.get("duration")
                if isinstance(raw_dur, (int, float)):
                    duration_s = float(raw_dur)
                if info.get("is_live"):
                    raise ValueError("Live streams are not supported")
    except Exception as exc:
        # Some direct media links or strict platforms fail metadata-only probe; fall through to direct download
        # unless it was an explicit live-stream / duration rejection.
        if "live stream" in str(exc).lower() or "exceeds the" in str(exc).lower():
            raise RuntimeError(_friendly_download_error(exc)) from exc
        logger.debug("yt-dlp metadata probe soft-failed for %s: %s", url, exc)

    base_dl_opts: dict[str, Any] = {
        "format": "bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio/best",
        "outtmpl": outtmpl,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 25,
        "retries": 3,
        "fragment_retries": 3,
        "max_filesize": max_filesize_mb * 1024 * 1024,
        "match_filter": _match_filter,
        "restrictfilenames": True,
    }

    want_slice = bool(duration_s is not None and duration_s > SLICE_THRESHOLD_SECONDS)
    used_slice = False

    def _run_download(opts: dict[str, Any]) -> dict[str, Any] | None:
        with yt_dlp.YoutubeDL(opts) as ydl:
            res = ydl.extract_info(url, download=True)
            return res if isinstance(res, dict) else None

    try:
        if want_slice:
            sliced_opts = dict(base_dl_opts)
            sliced_opts["download_ranges"] = download_range_func(None, [(0, SLICE_SECONDS)])
            sliced_opts["force_keyframes_at_cuts"] = False
            try:
                info = _run_download(sliced_opts)
                used_slice = True
            except Exception as slice_exc:
                # ffmpeg external downloader can fail (e.g. exit code 8) on certain YouTube/HLS streams;
                # clean up partial files and fall back to yt-dlp's native Python downloader.
                logger.warning("Sliced download failed for %s (%s); retrying native audio-only download", url, slice_exc)
                for leftover in out_dir.glob(f"{stem}.*"):
                    try:
                        leftover.unlink()
                    except OSError:
                        pass
                info = _run_download(base_dl_opts)
        else:
            info = _run_download(base_dl_opts)

        if info:
            title = title or str(info.get("title") or "")[:120]
            extractor = extractor or str(info.get("extractor_key") or info.get("extractor") or "")[:40]
    except Exception as exc:
        raise RuntimeError(_friendly_download_error(exc)) from exc

    matches = sorted(
        p for p in out_dir.glob(f"{stem}.*")
        if p.is_file() and p.suffix.lower() not in (".part", ".ytdl", ".json", ".description")
    )
    if not matches:
        raise RuntimeError("Không tìm thấy file âm thanh sau khi tải từ link này.")

    downloaded = matches[0]
    if downloaded.stat().st_size <= 0:
        raise RuntimeError("File âm thanh tải về bị rỗng.")

    return downloaded, {
        "url": url,
        "title": title or downloaded.name,
        "platform": extractor or urlparse(url).hostname or "web",
        "size_bytes": downloaded.stat().st_size,
        "sliced_first_240s": used_slice,
    }
