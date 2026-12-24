"""Unified Mimvox External Engine Backend for Voice Studio.

Bridges Voicebox's Studio UI (Stories multi-track DAW, Pedalboard 8-FX rack,
Generation Versions, OpenAI /v1/audio/speech, MCP voicebox_speak) to the
bundled Mimvox Rust/Python speech engine (`engines/mimvox/bin/mimvox-server`,
default http://127.0.0.1:8766), unlocking multilingual TTS (incl. Vietnamese),
RVC-trained voices, and OS-level memguard protection without in-process
dependency conflicts.
"""

from __future__ import annotations

import asyncio
import io
import logging
import os
import re
import stat
from pathlib import Path
from typing import Any, List, Optional, Tuple
from urllib.parse import urlparse

import httpx
import numpy as np
import soundfile as sf

logger = logging.getLogger(__name__)

DEFAULT_MIMVOX_URL = "http://127.0.0.1:8766"
DEFAULT_TIMEOUT_S = 300.0
CONNECT_TIMEOUT_S = 10.0
HEALTH_TIMEOUT_S = 5.0
MAX_JSON_BYTES = 2 * 1024 * 1024  # 2 MiB cap for JSON responses
MAX_AUDIO_BYTES = 100 * 1024 * 1024  # 100 MiB cap for WAV responses
MAX_TOKEN_BYTES = 1024
MAX_MIMVOX_INPUT_CHARS = 4096
DEFAULT_CHUNK_MAX_CHARS = 145
SENTENCE_PAUSE_MS = 140
CHUNK_FADE_MS = 18


def split_mimvox_chunks(text: str, max_chars: int = DEFAULT_CHUNK_MAX_CHARS) -> list[str]:
    """Split text into sentence/clause chunks <= ``max_chars`` for stable OmniVoice diffusion.

    OmniVoice diffusion maintains tight pronunciation and clean EOS when each segment is
    ~60-145 characters (~3-7s of speech). Longer segments (>160 chars) risk attention drift
    and tail babble.
    """
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    def _split_long(segment: str) -> list[str]:
        segment = segment.strip()
        if len(segment) <= max_chars:
            return [segment] if segment else []
        # Try splitting at comma/semicolon/colon closest to the midpoint
        mid = len(segment) // 2
        candidates = [m.end() for m in re.finditer(r"[,;:]\s+", segment) if 25 <= m.end() <= len(segment) - 20]
        if candidates:
            cut = min(candidates, key=lambda idx: abs(idx - mid))
            left, right = segment[:cut].strip(), segment[cut:].strip()
            return _split_long(left) + _split_long(right)
        # Fallback: word boundary closest to midpoint
        space_candidates = [m.start() for m in re.finditer(r"\s+", segment) if 25 <= m.start() <= len(segment) - 20]
        if space_candidates:
            cut = min(space_candidates, key=lambda idx: abs(idx - mid))
            return _split_long(segment[:cut].strip()) + _split_long(segment[cut:].strip())
        return [segment]

    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", cleaned) if s.strip()]
    chunks: list[str] = []
    for sent in raw_sentences:
        for piece in _split_long(sent):
            # Merge only very short adjacent fragments (<45 chars) when combined stays well within limit
            if chunks and len(chunks[-1]) < 45 and len(chunks[-1]) + 1 + len(piece) <= max_chars:
                chunks[-1] = f"{chunks[-1]} {piece}"
            else:
                chunks.append(piece)
    return chunks or [cleaned]


def _stitch_chunks(parts: list[np.ndarray], sr: int) -> np.ndarray:
    """Trim excess edge silence on multi-chunk outputs and join with a natural breath pause."""
    if len(parts) == 1:
        return parts[0]

    import librosa

    pad = int(sr * 0.045)
    fade = min(int(sr * CHUNK_FADE_MS / 1000.0), int(sr * 0.03))
    pause = np.zeros(int(sr * SENTENCE_PAUSE_MS / 1000.0), dtype=np.float32)

    cleaned_parts: list[np.ndarray] = []
    for idx, part in enumerate(parts):
        y = np.asarray(part, dtype=np.float32)
        if y.size > sr // 4:
            _, (s, e) = librosa.effects.trim(y, top_db=34)
            s = max(0, s - pad)
            e = min(y.size, e + pad)
            if e - s > sr // 8:
                y = y[s:e].copy()
        if fade > 1 and y.size > 2 * fade:
            ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
            y[:fade] *= ramp
            y[-fade:] *= ramp[::-1]
        cleaned_parts.append(y)
        if idx < len(parts) - 1:
            cleaned_parts.append(pause)
    return np.concatenate(cleaned_parts).astype(np.float32)

# Core Mimvox languages exposed in Voice Studio (48 languages incl. Vietnamese)
MIMVOX_LANGUAGES: list[str] = [
    "en", "uk", "ru", "de", "fr", "es", "it", "pt", "pl", "nl", "cs", "sk",
    "ja", "zh", "ko", "vi", "th", "id", "ms", "hi", "ar", "tr", "he", "el",
    "da", "fi", "no", "sv", "hu", "ro", "bg", "hr", "sr", "sl", "sw", "bn",
    "ta", "te", "ur", "fa", "ca", "et", "lt", "lv", "is", "ka", "kk", "be",
]
MIMVOX_LANGUAGE_SET = frozenset(MIMVOX_LANGUAGES)


def _validate_base_url(raw: str) -> str:
    url = (raw or DEFAULT_MIMVOX_URL).strip().rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid MIMVOX_URL scheme or host: {url!r}")
    return url


def get_mimvox_base_url() -> str:
    raw = os.environ.get("MIMVOX_URL", DEFAULT_MIMVOX_URL).strip()
    return _validate_base_url(raw or DEFAULT_MIMVOX_URL)


def get_mimvox_token() -> str | None:
    token = os.environ.get("MIMVOX_API_TOKEN", "").strip()
    if token:
        return token
    data_dir = os.environ.get("MIMVOX_DATA", "").strip()
    if data_dir:
        token_file = Path(data_dir) / "api" / "token"
        try:
            # Refuse symlinks or non-regular files to prevent arbitrary file read
            st = os.lstat(token_file)
            if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_TOKEN_BYTES:
                return None
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            fd = os.open(token_file, flags)
            try:
                raw = os.read(fd, MAX_TOKEN_BYTES)
            finally:
                os.close(fd)
            text = raw.decode("utf-8", errors="strict").strip()
            if text:
                return text
        except OSError:
            pass
    return None


def is_rvc_required() -> bool:
    """Optional strict guard requiring an RVC-trained voice for Mimvox TTS.

    Defaults to ``False`` because single-pass OmniVoice TTS (`voice_match=0.0`)
    produces cleaner, sharper pronunciation than double-vocoding TTS through an
    under-converged RVC model. Set ``MIMVOX_REQUIRE_RVC=1`` to enforce RVC.
    """
    raw = os.environ.get("MIMVOX_REQUIRE_RVC", "0").strip().lower()
    return raw in ("1", "true", "yes", "on")


def is_acoustic_match_enabled() -> bool:
    """Whether to gently match synthesized F0 register & LTAS spectral tilt to the voice's reference clip."""
    raw = os.environ.get("MIMVOX_ACOUSTIC_MATCH", "1").strip().lower()
    return raw not in ("0", "false", "no", "off")


def _voice_reference_path(voice_id: str) -> Path | None:
    data_dir = os.environ.get("MIMVOX_DATA", "").strip()
    if not data_dir or not voice_id or ".." in voice_id or "/" in voice_id or "\\" in voice_id:
        return None
    ref = Path(data_dir) / "voices" / voice_id / "reference.wav"
    return ref if ref.is_file() else None


def _float_env(name: str, default: float, lo: float, hi: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        val = float(raw)
        return max(lo, min(hi, val))
    except ValueError:
        return default


def _headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = dict(extra or {})
    token = get_mimvox_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _read_bounded_bytes(resp: httpx.Response, limit: int, label: str) -> bytes:
    raw = resp.content
    if len(raw) > limit:
        raise RuntimeError(f"Mimvox {label} response exceeded {limit} bytes")
    return raw


class MimvoxTTSBackend:
    """TTSBackend adapter talking to a running ``mimvox-server`` over HTTP."""

    def __init__(self, base_url: Optional[str] = None) -> None:
        self._explicit_url = _validate_base_url(base_url) if base_url else None
        self.device = "external"
        self._loaded = False
        self._client: httpx.AsyncClient | None = None

    @property
    def base_url(self) -> str:
        return self._explicit_url or get_mimvox_base_url()

    def _get_client(self, timeout: float = DEFAULT_TIMEOUT_S) -> httpx.AsyncClient:
        # Always disable trust_env and redirects so HTTP_PROXY cannot hijack loopback tokens
        return httpx.AsyncClient(
            timeout=httpx.Timeout(timeout, connect=min(CONNECT_TIMEOUT_S, timeout)),
            trust_env=False,
            follow_redirects=False,
        )

    def is_loaded(self) -> bool:
        return self._loaded

    def _is_model_cached(self, model_size: str = "default") -> bool:
        return True

    def _get_model_path(self, model_size: str = "default") -> str:
        return self.base_url

    def _get_device(self) -> str:
        return self.device

    async def health(self) -> dict[str, Any]:
        """Query ``GET /health`` on the connected Mimvox server."""
        async with self._get_client(timeout=HEALTH_TIMEOUT_S) as client:
            resp = await client.get(f"{self.base_url}/health", headers=_headers())
            resp.raise_for_status()
            _read_bounded_bytes(resp, MAX_JSON_BYTES, "health")
            data = resp.json()
            return data if isinstance(data, dict) else {"status": "unknown"}

    async def list_voices(self) -> list[dict[str, Any]]:
        """List voices registered in Mimvox (including RVC-trained models)."""
        async with self._get_client(timeout=HEALTH_TIMEOUT_S) as client:
            resp = await client.get(f"{self.base_url}/v1/audio/voices", headers=_headers())
            resp.raise_for_status()
            _read_bounded_bytes(resp, MAX_JSON_BYTES, "voices")
            payload = resp.json()
            voices = payload.get("voices", []) if isinstance(payload, dict) else []
            return voices if isinstance(voices, list) else []

    async def upload_bytes(self, data: bytes, filename: str, max_bytes: int = 100 * 1024 * 1024) -> str:
        """Upload raw audio bytes into Mimvox's sandboxed ``api/uploads`` via ``POST /files``."""
        if not data or len(data) > max_bytes:
            raise ValueError(f"Audio payload must be between 1 byte and {max_bytes // (1024 * 1024)} MB")
        safe_name = Path(filename or "upload.wav").name
        async with self._get_client(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/files",
                params={"name": safe_name},
                headers=_headers({"Content-Type": "application/octet-stream"}),
                content=data,
            )
            if resp.status_code >= 400:
                raise RuntimeError(f"Mimvox file upload failed (HTTP {resp.status_code})")
            _read_bounded_bytes(resp, MAX_JSON_BYTES, "upload")
            payload = resp.json()
            staged = payload.get("path") if isinstance(payload, dict) else None
            if not isinstance(staged, str) or not staged:
                raise RuntimeError("Mimvox file upload did not return a staged path")
            return staged

    async def upload_file(self, local_path: Path, max_bytes: int = 100 * 1024 * 1024) -> str:
        """Upload a local audio file into Mimvox's sandboxed ``api/uploads`` via ``POST /files``."""
        st = os.lstat(local_path)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("Only regular files may be uploaded to Mimvox")
        if st.st_size <= 0 or st.st_size > max_bytes:
            raise ValueError(f"File size must be between 1 byte and {max_bytes // (1024 * 1024)} MB")
        data = await asyncio.to_thread(local_path.read_bytes)
        return await self.upload_bytes(data, local_path.name, max_bytes=max_bytes)

    async def download_file(self, remote_path: str, max_bytes: int = MAX_AUDIO_BYTES) -> bytes:
        """Download a generated output file from Mimvox via ``GET /files?path=...``."""
        async with self._get_client(timeout=60.0) as client:
            resp = await client.get(
                f"{self.base_url}/files",
                params={"path": remote_path},
                headers=_headers(),
            )
            if resp.status_code >= 400:
                raise RuntimeError(f"Mimvox file download failed (HTTP {resp.status_code})")
            return _read_bounded_bytes(resp, max_bytes, "download")

    async def convert_voice(
        self,
        audio_bytes: bytes,
        filename: str,
        voice_id: str,
        *,
        pitch: int = 0,
        voice_match: float = 0.30,
    ) -> Tuple[bytes, dict[str, Any]]:
        """Speech-to-Speech RVC voice conversion preserving source emotion, timing, and pauses."""
        if not self._loaded:
            await self.load_model()
        staged_in = await self.upload_bytes(audio_bytes, filename)
        res = await self.rpc(
            "rvc.convert",
            {
                "voice_id": voice_id,
                "path": staged_in,
                "pitch": int(pitch),
                "voice_match": float(voice_match),
            },
            timeout=DEFAULT_TIMEOUT_S,
        )
        out_path = res.get("path")
        if not isinstance(out_path, str) or not out_path:
            raise RuntimeError("Mimvox rvc.convert did not return an output path")
        wav_bytes = await self.download_file(out_path)
        return wav_bytes, res

    async def rpc(self, method: str, params: dict[str, Any] | None = None, timeout: float = 60.0) -> dict[str, Any]:
        """Invoke a Mimvox engine RPC method via ``POST /rpc``."""
        async with self._get_client(timeout=timeout) as client:
            resp = await client.post(
                f"{self.base_url}/rpc",
                headers=_headers({"Content-Type": "application/json"}),
                json={"method": method, "params": params or {}},
            )
            if resp.status_code >= 400:
                msg = f"HTTP {resp.status_code}"
                try:
                    err = resp.json()
                    if isinstance(err, dict):
                        detail = err.get("message") or err.get("detail")
                        if isinstance(detail, str) and detail.strip():
                            msg = detail.strip()[:300]
                except Exception:
                    pass
                raise RuntimeError(f"Mimvox RPC '{method}' failed ({resp.status_code}): {msg}")
            _read_bounded_bytes(resp, MAX_JSON_BYTES, "rpc")
            data = resp.json()
            return data if isinstance(data, dict) else {"result": data}

    async def load_model(self, model_size: str = "default") -> None:
        """Verify ``mimvox-server`` is reachable."""
        try:
            data = await self.health()
        except Exception as exc:
            self._loaded = False
            raise RuntimeError(
                f"Mimvox engine is unreachable at {self.base_url}. "
                "Start the unified stack with ./start.sh or check MIMVOX_URL."
            ) from exc
        if data.get("status") != "ok":
            self._loaded = False
            raise RuntimeError("Mimvox engine reported unhealthy status")
        self._loaded = True
        logger.info("Connected to Mimvox engine at %s (version=%s)", self.base_url, (data.get("engine") or {}).get("version"))

    def unload_model(self) -> None:
        self._loaded = False

    async def create_voice_prompt(
        self,
        audio_path: str,
        reference_text: str,
        use_cache: bool = True,
    ) -> Tuple[dict, bool]:
        """Build a Mimvox voice prompt descriptor."""
        return (
            {
                "voice_type": "cloned",
                "audio_path": audio_path,
                "reference_text": reference_text,
            },
            False,
        )

    async def combine_voice_prompts(
        self,
        audio_paths: List[str],
        reference_texts: List[str],
    ) -> Tuple[np.ndarray, str]:
        from ..utils.audio import load_audio

        segments = []
        for p in audio_paths:
            wav, _sr = await asyncio.to_thread(load_audio, p, 24000)
            segments.append(wav)
        combined = np.concatenate(segments) if segments else np.zeros(2400, dtype=np.float32)
        return combined, " ".join(t.strip() for t in reference_texts if t and t.strip())

    async def _resolve_voice(self, voice_prompt: dict[str, Any]) -> str:
        # 1. Synced / preset Mimvox profile carries the exact Mimvox voice id.
        preset_id = voice_prompt.get("preset_voice_id") or voice_prompt.get("mimvox_voice_id")
        if isinstance(preset_id, str) and preset_id.strip():
            return preset_id.strip()

        # 2. Dynamic env default if set.
        env_voice = os.environ.get("MIMVOX_VOICE", "").strip()
        if env_voice:
            return env_voice

        # 3. Fallback to the first available voice registered in Mimvox.
        voices = await self.list_voices()
        if voices and isinstance(voices[0].get("id"), str):
            return voices[0]["id"]
        raise RuntimeError(
            "No voices are registered in Mimvox yet. Record/import a voice in Mimvox or sync profiles via POST /mimvox/sync-profiles."
        )

    async def generate(
        self,
        text: str,
        voice_prompt: dict[str, Any],
        language: str = "en",
        seed: Optional[int] = None,
        instruct: Optional[str] = None,
    ) -> Tuple[np.ndarray, int]:
        """Synthesize speech via Mimvox's OpenAI-compatible ``POST /v1/audio/speech``."""
        if not self._loaded:
            await self.load_model()

        if len(text) > MAX_MIMVOX_INPUT_CHARS:
            raise ValueError(
                f"Text chunk length ({len(text)}) exceeds Mimvox limit of {MAX_MIMVOX_INPUT_CHARS} characters"
            )

        voice_id = await self._resolve_voice(voice_prompt)

        # Enforce studio-grade RVC workflow by default so Voice Studio never silently
        # outputs flat zero-shot audio when a voice hasn't been RVC-trained yet.
        if is_rvc_required():
            voices = await self.list_voices()
            matched = next((v for v in voices if isinstance(v, dict) and v.get("id") == voice_id), None)
            if matched is not None and not bool(matched.get("trained")):
                raise RuntimeError(
                    f"Voice '{voice_id}' has not been RVC-trained yet. "
                    "Voice Studio enforces RVC-trained voices by default to prevent flat zero-shot output. "
                    "Train this voice via POST /mimvox/voices/ingest-and-train or POST /mimvox/rvc/train "
                    "(or set MIMVOX_REQUIRE_RVC=0 to explicitly allow zero-shot preview)."
                )

        model_name = os.environ.get("MIMVOX_MODEL", "mimvox").strip() or "mimvox"
        voice_match_val = _float_env("MIMVOX_VOICE_MATCH", 0.0, 0.0, 1.0)
        expressiveness_val = _float_env("MIMVOX_EXPRESSIVENESS", 0.65, 0.1, 1.5)
        speed_val = _float_env("MIMVOX_SPEED", 1.04, 0.5, 2.0)

        async def _request_once(chunk_text: str) -> bytes:
            payload: dict[str, Any] = {
                "input": chunk_text,
                "voice": voice_id,
                "model": model_name,
                "response_format": "wav",
                "language": language or "en",
                "quality": "best",
                # Default voice_match=0.0 runs clean single-pass OmniVoice TTS (no metallic RVC double-vocoding).
                # Conversational everyday delivery defaults: expressiveness=0.65, speed=1.04 (relaxed, natural, non-MC).
                "voice_match": voice_match_val,
                "expressiveness": expressiveness_val,
                "speed": speed_val,
            }
            try:
                async with self._get_client(timeout=DEFAULT_TIMEOUT_S) as client:
                    resp = await client.post(
                        f"{self.base_url}/v1/audio/speech",
                        headers=_headers({"Content-Type": "application/json"}),
                        json=payload,
                    )
            except httpx.TransportError as exc:
                self._loaded = False
                raise RuntimeError("Lost connection to Mimvox engine during speech synthesis") from exc

            if resp.status_code >= 400:
                msg = f"HTTP {resp.status_code}"
                try:
                    err = resp.json()
                    if isinstance(err, dict):
                        detail = (err.get("error") or {}).get("message") or err.get("message")
                        if isinstance(detail, str) and detail.strip():
                            msg = detail.strip()[:300]
                except Exception:
                    pass
                raise RuntimeError(f"Mimvox speech generation failed ({resp.status_code}): {msg}")

            raw_wav = _read_bounded_bytes(resp, MAX_AUDIO_BYTES, "speech audio")
            if not raw_wav:
                raise RuntimeError("Mimvox returned an empty audio response")
            return raw_wav

        def _decode_raw(raw: bytes) -> Tuple[np.ndarray, int]:
            try:
                audio, sr = sf.read(io.BytesIO(raw), dtype="float32", always_2d=False)
            except Exception as exc:
                raise RuntimeError("Mimvox returned invalid WAV audio data") from exc
            if audio.size == 0:
                raise RuntimeError("Mimvox returned zero-length audio")
            if audio.ndim > 1:
                audio = audio.mean(axis=1).astype(np.float32)
            return np.asarray(audio, dtype=np.float32), int(sr)

        chunks = split_mimvox_chunks(text)
        rendered_parts: list[np.ndarray] = []
        sr = 24000

        for idx, chunk_text in enumerate(chunks):
            wav_bytes = await _request_once(chunk_text)
            part, part_sr = await asyncio.to_thread(_decode_raw, wav_bytes)
            sr = part_sr

            # Diffusion EOS runaway guard per chunk: normal speech is ~12-22 chars/sec;
            # if a single sentence stretches abnormally (tail babble), retry only that chunk once.
            max_expected_s = max(5.5, len(chunk_text) / 10.5)
            if len(part) / part_sr > max_expected_s:
                logger.warning(
                    "Mimvox chunk %d/%d duration %.1fs exceeded expected %.1fs (%d chars); retrying chunk once",
                    idx + 1,
                    len(chunks),
                    len(part) / part_sr,
                    max_expected_s,
                    len(chunk_text),
                )
                retry_bytes = await _request_once(chunk_text)
                retry_part, retry_sr = await asyncio.to_thread(_decode_raw, retry_bytes)
                if len(retry_part) / retry_sr < len(part) / part_sr:
                    part, sr = retry_part, retry_sr

            rendered_parts.append(part)

        out = await asyncio.to_thread(_stitch_chunks, rendered_parts, sr)

        def _apply_acoustic_match(audio: np.ndarray, sample_rate: int) -> Tuple[np.ndarray, int]:
            if is_acoustic_match_enabled():
                ref_path = _voice_reference_path(voice_id)
                if ref_path is not None:
                    try:
                        from ..utils.voice_match import match_voice_acoustics

                        matched, metrics = match_voice_acoustics(audio, sample_rate, ref_path)
                        if metrics.get("applied"):
                            logger.info(
                                "Acoustic match (%s): ref_f0=%sHz gen_f0=%sHz shift=%+sst eq=[%s,%s]dB",
                                voice_id,
                                metrics.get("ref_f0_hz"),
                                metrics.get("gen_f0_hz"),
                                metrics.get("pitch_shift_st"),
                                metrics.get("eq_min_db"),
                                metrics.get("eq_max_db"),
                            )
                        return matched, sample_rate
                    except Exception as exc:
                        logger.warning("Acoustic voice matching skipped for %s: %s", voice_id, exc)
            return audio, sample_rate

        return await asyncio.to_thread(_apply_acoustic_match, out, sr)
