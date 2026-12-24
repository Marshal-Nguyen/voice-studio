"""Unified Mimvox Bridge Routes: health, voices, profile sync, RVC ingestion/training, voice conversion, and watermark check."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Optional

import numpy as np
import soundfile as sf
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..backends import get_tts_backend_for_engine
from ..backends.mimvox_backend import MIMVOX_LANGUAGE_SET, is_rvc_required
from ..database import VoiceProfile as DBVoiceProfile
from ..database import get_db
from ..utils.request_guard import require_loopback_or_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mimvox", tags=["mimvox"])

_VOICE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_MEDIA_EXTS = frozenset({".mp4", ".mov", ".mkv", ".webm", ".m4a", ".mp3", ".wav", ".flac", ".aac", ".ogg"})
MAX_SYNC_VOICES = 500
MAX_NAME_SUFFIX = 200
MAX_CONVERT_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB


class RvcTrainRequest(BaseModel):
    voice_id: str = Field(..., min_length=1, max_length=128)
    epochs: Optional[int] = Field(default=None, ge=1, le=2000)
    restart: bool = False

    @field_validator("voice_id")
    @classmethod
    def _validate_voice_id(cls, v: str) -> str:
        if ".." in v or not _VOICE_ID_RE.match(v):
            raise ValueError("Invalid voice_id format")
        return v


class IngestAndTrainRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    source_dir: str = Field(..., min_length=1, max_length=4096)
    language: str = Field(default="vi", min_length=2, max_length=10)
    epochs: Optional[int] = Field(default=None, ge=1, le=2000)
    clean_noise: bool = False
    min_contrast_db: float = Field(default=10.0, ge=0.0, le=60.0)
    max_minutes: float = Field(default=12.0, ge=1.0, le=60.0)
    start_training: bool = False
    auto_select_raw_reference: bool = True

    @field_validator("source_dir")
    @classmethod
    def _validate_source_dir(cls, v: str) -> str:
        if "\x00" in v:
            raise ValueError("source_dir cannot contain null bytes")
        return v


class CloneFromUrlsRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    urls: list[str] = Field(..., min_length=1, max_length=10)
    language: str = Field(default="vi", min_length=2, max_length=10)
    min_contrast_db: float = Field(default=8.0, ge=0.0, le=60.0)
    max_minutes: float = Field(default=8.0, ge=1.0, le=30.0)
    start_time: Optional[str] = Field(default=None, max_length=20)
    end_time: Optional[str] = Field(default=None, max_length=20)


def parse_timestamp_seconds(raw: str | float | int | None) -> float | None:
    """Parse flexible timestamp strings like '30', '30.5', '0:30', '01:25', '1:02:10' into seconds."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        val = float(raw)
        if val < 0 or val > 14400:
            raise ValueError("Mốc thời gian phải nằm trong khoảng 0 đến 4 giờ")
        return val
    text = str(raw).strip()
    if not text:
        return None
    parts = text.split(":")
    if len(parts) > 3:
        raise ValueError(f"Định dạng thời gian không hợp lệ: '{text}' (dùng dạng 00:30 hoặc 30)")
    try:
        nums = [float(p) for p in parts]
    except ValueError as exc:
        raise ValueError(f"Định dạng thời gian không hợp lệ: '{text}' (dùng dạng 00:30 hoặc 30)") from exc
    if any(n < 0 for n in nums):
        raise ValueError("Mốc thời gian không được âm")
    if len(nums) == 1:
        total = nums[0]
    elif len(nums) == 2:
        if nums[1] >= 60:
            raise ValueError(f"Số giây không hợp lệ trong '{text}'")
        total = nums[0] * 60.0 + nums[1]
    else:
        if nums[1] >= 60 or nums[2] >= 60:
            raise ValueError(f"Số phút/giây không hợp lệ trong '{text}'")
        total = nums[0] * 3600.0 + nums[1] * 60.0 + nums[2]
    if total > 14400:
        raise ValueError("Mốc thời gian vượt quá 4 giờ")
    return total


def resolve_trim_window(start_raw: str | None, end_raw: str | None) -> tuple[float | None, float | None]:
    """Validate optional Start/End trim timestamps into (start_s, end_s)."""
    s = parse_timestamp_seconds(start_raw)
    e = parse_timestamp_seconds(end_raw)
    if s is None and e is None:
        return None, None
    if s is not None and e is None:
        e = s + 12.0
    elif s is None and e is not None:
        s = max(0.0, e - 12.0)
    assert s is not None and e is not None
    if e <= s:
        raise ValueError("Mốc kết thúc phải lớn hơn mốc bắt đầu")
    span = e - s
    if span < 3.0:
        raise ValueError("Đoạn cắt tối thiểu phải dài 3 giây (khuyên dùng 8–12 giây)")
    if span > 120.0:
        raise ValueError("Đoạn cắt thủ công tối đa 120 giây (khuyên dùng 8–15 giây để đúng giọng nhất)")
    return s, e


class WatermarkCheckRequest(BaseModel):
    path: str = Field(..., min_length=1, max_length=4096)

    @field_validator("path")
    @classmethod
    def _validate_path(cls, v: str) -> str:
        if "\x00" in v:
            raise ValueError("Path cannot contain null bytes")
        return v


def _backend():
    return get_tts_backend_for_engine("mimvox")


def _normalize_language(raw: Any) -> str:
    if not isinstance(raw, str):
        return "en"
    code = raw.strip().lower().replace("_", "-").split("-")[0]
    return code if code in MIMVOX_LANGUAGE_SET else "en"


def _extract_and_score_media(
    media_path: Path,
    out_wav: Path,
    max_decode_s: int = 300,
    start_s: float | None = None,
    end_s: float | None = None,
) -> tuple[float, float]:
    """Extract clean RAW 44.1kHz mono WAV via ffmpeg (60Hz rumble filter only, zero denoiser coloration)."""
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if start_s is not None and start_s > 0:
        cmd.extend(["-ss", f"{start_s:.3f}"])
    cmd.extend(["-i", str(media_path)])
    if start_s is not None and end_s is not None and end_s > start_s:
        cmd.extend(["-t", f"{(end_s - start_s):.3f}"])
    else:
        cmd.extend(["-t", str(max_decode_s)])
    cmd.extend(
        [
            "-af",
            "highpass=f=60,alimiter=limit=0.94",
            "-ac",
            "1",
            "-ar",
            "44100",
            str(out_wav),
        ]
    )
    subprocess.run(cmd, check=True, timeout=120)
    y, sr = sf.read(out_wav, dtype="float32", always_2d=False)
    if y.ndim > 1:
        y = y.mean(axis=1)
    dur = float(len(y) / sr) if sr > 0 else 0.0
    if dur < 1.0:
        return dur, 0.0
    frame_len = int(sr * 0.05)
    usable = len(y) - (len(y) % frame_len)
    if usable < frame_len * 4:
        return dur, 0.0
    frames = y[:usable].reshape(-1, frame_len)
    f_rms = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
    p15 = float(np.percentile(f_rms, 15))
    p90 = float(np.percentile(f_rms, 90))
    contrast_db = float(20.0 * np.log10((p90 + 1e-9) / (p15 + 1e-9)))
    return dur, contrast_db


@router.get("/health")
async def mimvox_health() -> dict[str, Any]:
    """Return live connectivity and model status of the paired Mimvox engine."""
    backend = _backend()
    try:
        data = await backend.health()
        is_ok = data.get("status") == "ok"
        return {
            **data,
            "connected": is_ok,
            "url": backend.base_url,
            "require_rvc": is_rvc_required(),
        }
    except Exception as exc:
        logger.warning("Mimvox health check failed: %s", exc)
        return {"connected": False, "status": "unreachable", "detail": "Mimvox engine is unreachable"}


@router.get("/voices")
async def mimvox_voices() -> dict[str, Any]:
    """List all voices available on Mimvox (including RVC-trained metadata)."""
    backend = _backend()
    try:
        voices = await backend.list_voices()
        return {"voices": voices, "require_rvc": is_rvc_required()}
    except Exception as exc:
        logger.warning("Mimvox list_voices failed: %s", exc)
        raise HTTPException(status_code=503, detail="Mimvox engine unavailable") from exc


@router.get("/voices/{voice_id}/reference-info")
async def mimvox_voice_reference_info(voice_id: str) -> dict[str, Any]:
    """Return metadata, acoustic metrics, and cached OmniVoice transcript for a Mimvox voice's reference.wav."""
    if ".." in voice_id or not _VOICE_ID_RE.match(voice_id):
        raise HTTPException(status_code=400, detail="Invalid voice_id format")
    data_dir = os.environ.get("MIMVOX_DATA", "").strip()
    if not data_dir:
        raise HTTPException(status_code=503, detail="MIMVOX_DATA is not configured")
    voice_dir = Path(data_dir) / "voices" / voice_id
    ref_path = voice_dir / "reference.wav"
    if not ref_path.is_file():
        return {"voice_id": voice_id, "has_reference": False}

    from ..utils.voice_match import inspect_reference_audio

    stats = await asyncio.to_thread(inspect_reference_audio, ref_path)
    transcript: str | None = None
    cache_json = voice_dir / "reference.omnivoice.json"
    if cache_json.is_file():
        try:
            cached = json.loads(cache_json.read_text(encoding="utf-8"))
            if isinstance(cached, dict) and isinstance(cached.get("text"), str):
                transcript = cached["text"].strip() or None
        except Exception:
            pass
    return {
        "voice_id": voice_id,
        "has_reference": True,
        "audio_url": f"/mimvox/voices/{voice_id}/reference-audio",
        "transcript": transcript,
        **stats,
    }


@router.get("/voices/{voice_id}/reference-audio")
async def mimvox_voice_reference_audio(voice_id: str) -> Response:
    """Stream the voice's active reference.wav so users can verify the extracted RAW sample directly in the UI."""
    if ".." in voice_id or not _VOICE_ID_RE.match(voice_id):
        raise HTTPException(status_code=400, detail="Invalid voice_id format")
    data_dir = os.environ.get("MIMVOX_DATA", "").strip()
    if not data_dir:
        raise HTTPException(status_code=503, detail="MIMVOX_DATA is not configured")
    ref_path = Path(data_dir) / "voices" / voice_id / "reference.wav"
    if not ref_path.is_file():
        raise HTTPException(status_code=404, detail="Reference audio not found for this voice")
    raw = await asyncio.to_thread(ref_path.read_bytes)
    return Response(
        content=raw,
        media_type="audio/wav",
        headers={"Cache-Control": "no-store"},
    )


@router.get("/rvc/status/{voice_id}")
async def mimvox_rvc_status(voice_id: str) -> dict[str, Any]:
    """Return RVC training readiness, dataset minutes, and trained epochs for a Mimvox voice."""
    if ".." in voice_id or not _VOICE_ID_RE.match(voice_id):
        raise HTTPException(status_code=400, detail="Invalid voice_id format")
    backend = _backend()
    try:
        voices = await backend.list_voices()
    except Exception as exc:
        logger.warning("Mimvox rvc status list_voices failed: %s", exc)
        raise HTTPException(status_code=503, detail="Mimvox engine unavailable") from exc
    voice = next((v for v in voices if isinstance(v, dict) and v.get("id") == voice_id), None)
    if voice is None:
        raise HTTPException(status_code=404, detail=f"Mimvox voice '{voice_id}' not found")
    summary: dict[str, Any] = {}
    try:
        summary = await backend.rpc("dataset.summary", {"voice_id": voice_id})
    except Exception:
        pass
    return {
        "voice_id": voice_id,
        "name": voice.get("name"),
        "language": voice.get("language"),
        "trained": bool(voice.get("trained")),
        "trained_epochs": voice.get("trained_epochs"),
        "trained_at": voice.get("trained_at"),
        "training_paused": voice.get("training_paused"),
        "dataset_minutes": voice.get("dataset_minutes", 0.0),
        "parts": voice.get("parts", 0),
        "summary": summary,
    }


@router.post("/sync-profiles")
async def sync_mimvox_profiles(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Import or update Mimvox voices as native Voice Studio profiles (preset_engine='mimvox').

    Synced profiles can immediately be used in Speak, Stories multi-track DAW,
    Pedalboard Effects, OpenAI /v1/audio/speech, and MCP voicebox_speak.
    """
    require_loopback_or_key(request, "Syncing Mimvox profiles")
    backend = _backend()
    try:
        remote_voices = await backend.list_voices()
    except Exception as exc:
        logger.warning("Mimvox sync-profiles list_voices failed: %s", exc)
        raise HTTPException(status_code=503, detail="Mimvox engine unavailable") from exc

    created: list[dict[str, Any]] = []
    updated: list[dict[str, Any]] = []

    for v in remote_voices[:MAX_SYNC_VOICES]:
        if not isinstance(v, dict):
            continue
        vid = str(v.get("id") or "").strip()[:100]
        if not vid or ".." in vid or "/" in vid or "\\" in vid:
            continue
        raw_name = str(v.get("name") or vid).strip()[:80]
        trained = bool(v.get("trained"))
        raw_epochs = v.get("trained_epochs")
        epochs = raw_epochs if isinstance(raw_epochs, int) and not isinstance(raw_epochs, bool) and 0 < raw_epochs <= 100000 else None
        lang = _normalize_language(v.get("language"))
        desc_parts = [f"Synced from Mimvox ({vid})"]
        if trained:
            desc_parts.append(f"RVC trained ({epochs} epochs)" if epochs else "RVC trained")
        else:
            desc_parts.append("Needs RVC training")
        description = " · ".join(desc_parts)[:500]

        existing = (
            db.query(DBVoiceProfile)
            .filter(
                DBVoiceProfile.voice_type == "preset",
                DBVoiceProfile.preset_engine == "mimvox",
                DBVoiceProfile.preset_voice_id == vid,
            )
            .first()
        )
        if existing is not None:
            existing.description = description
            existing.language = lang
            existing.default_engine = "mimvox"
            updated.append({"id": existing.id, "name": existing.name, "mimvox_voice_id": vid, "trained": trained})
        else:
            display_name = f"{raw_name} (Mimvox)"[:95]
            candidate = display_name
            suffix = 2
            while suffix <= MAX_NAME_SUFFIX and db.query(DBVoiceProfile).filter(DBVoiceProfile.name == candidate).first() is not None:
                candidate = f"{display_name} #{suffix}"[:100]
                suffix += 1
            profile = DBVoiceProfile(
                name=candidate,
                description=description,
                language=lang,
                voice_type="preset",
                preset_engine="mimvox",
                preset_voice_id=vid,
                default_engine="mimvox",
            )
            db.add(profile)
            db.flush()
            created.append({"id": profile.id, "name": profile.name, "mimvox_voice_id": vid, "trained": trained})

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        logger.warning("Concurrent Mimvox profile sync conflict: %s", exc)
        raise HTTPException(status_code=409, detail="Profile sync conflict; please retry") from exc
    return {"created": created, "updated": updated, "total": len(created) + len(updated)}


def _install_clean_raw_reference(voice_id: str, raw_ref_wav: Path) -> bool:
    """Install the auto-selected clean RAW reference clip into the Mimvox voice dir and clear stale ASR cache."""
    data_dir = os.environ.get("MIMVOX_DATA", "").strip()
    if not data_dir or not _VOICE_ID_RE.match(voice_id) or ".." in voice_id:
        return False
    voice_dir = Path(data_dir) / "voices" / voice_id
    if not voice_dir.is_dir():
        return False
    ref_dst = voice_dir / "reference.wav"
    shutil.copy2(raw_ref_wav, ref_dst)
    cache_json = voice_dir / "reference.omnivoice.json"
    if cache_json.exists():
        cache_json.unlink()
    return True


@router.post("/voices/ingest-and-train")
async def mimvox_ingest_and_train(
    body: IngestAndTrainRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Automated voice-cloning pipeline: extract RAW audio, auto-pick cleanest silence-aligned 10s RAW reference,
    optionally build RVC dataset & launch training, and sync profile into Voice Studio."""
    require_loopback_or_key(request, "Ingesting local media folder for voice cloning")
    src_dir = Path(body.source_dir).expanduser().resolve()
    if not src_dir.is_dir():
        raise HTTPException(status_code=400, detail="source_dir does not exist or is not a directory")

    media_files = sorted(
        p for p in src_dir.iterdir() if p.is_file() and p.suffix.lower() in _MEDIA_EXTS
    )
    if not media_files:
        raise HTTPException(status_code=400, detail="No supported audio/video files found in source_dir")

    lang = _normalize_language(body.language)
    backend = _backend()

    # Reuse existing voice by name if present, else create a fresh voice
    try:
        existing_voices = await backend.list_voices()
    except Exception as exc:
        logger.warning("Mimvox list_voices failed in ingest-and-train: %s", exc)
        raise HTTPException(status_code=503, detail="Mimvox engine unavailable") from exc

    voice = next((v for v in existing_voices if isinstance(v, dict) and v.get("name") == body.name), None)
    if voice is None:
        created = await backend.rpc("voices.create", {"name": body.name, "language": lang})
        voice = created.get("voice") or {}
    voice_id = str(voice.get("id") or "")
    if not voice_id:
        raise HTTPException(status_code=502, detail="Failed to create or resolve Mimvox voice")

    ingested: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    total_seconds = 0.0
    max_seconds = body.max_minutes * 60.0
    reference_meta: dict[str, Any] | None = None

    with tempfile.TemporaryDirectory(prefix="vs-rvc-ingest-") as tmpdir:
        tmp_root = Path(tmpdir)
        scored: list[tuple[float, float, Path, Path]] = []
        for idx, mpath in enumerate(media_files, start=1):
            wav_path = tmp_root / f"candidate_{idx:03d}.wav"
            try:
                dur, contrast_db = await asyncio.to_thread(_extract_and_score_media, mpath, wav_path)
            except Exception as exc:
                skipped.append({"file": mpath.name, "reason": f"extract_failed: {type(exc).__name__}"})
                continue
            if dur < 3.0:
                skipped.append({"file": mpath.name, "reason": "too_short", "duration_s": round(dur, 1)})
                continue
            if contrast_db < body.min_contrast_db:
                skipped.append(
                    {"file": mpath.name, "reason": "low_speech_contrast", "contrast_db": round(contrast_db, 1)}
                )
                continue
            scored.append((contrast_db, dur, mpath, wav_path))

        if not scored:
            raise HTTPException(
                status_code=400,
                detail="No clean speech files passed quality threshold (try lowering min_contrast_db or removing loud BGM).",
            )

        # Prioritize cleanest recordings first (highest speech contrast / lowest BGM)
        scored.sort(key=lambda item: item[0], reverse=True)
        part_index = 1
        for contrast_db, dur, mpath, wav_path in scored:
            if total_seconds >= max_seconds and part_index > 1:
                skipped.append({"file": mpath.name, "reason": "max_minutes_reached"})
                continue
            staged = await backend.upload_file(wav_path)
            add_params: dict[str, Any] = {
                "voice_id": voice_id,
                "part_index": part_index,
                "path": staged,
                "language": lang,
            }
            if part_index == 1:
                add_params["start_over"] = True
            res = await backend.rpc("dataset.add", add_params, timeout=180.0)
            cleaned_ok = False
            if body.clean_noise:
                try:
                    await backend.rpc("dataset.clean", {"voice_id": voice_id, "part_index": part_index, "clean": True}, timeout=180.0)
                    cleaned_ok = True
                except Exception as exc:
                    logger.warning("dataset.clean failed for part %d (%s): %s", part_index, mpath.name, exc)
            part_dur = float((res.get("part") or {}).get("duration_s") or dur)
            total_seconds += part_dur
            ingested.append(
                {
                    "part_index": part_index,
                    "file": mpath.name,
                    "duration_s": round(part_dur, 2),
                    "contrast_db": round(contrast_db, 1),
                    "denoised": cleaned_ok,
                }
            )
            part_index += 1

        # Auto-select the cleanest, silence-aligned 10s RAW clip (zero DPDFNet2 coloration)
        # as the voice's OmniVoice + Acoustic-Matching reference.wav.
        if body.auto_select_raw_reference:
            try:
                from ..utils.voice_match import select_best_raw_reference

                best_ref_tmp = tmp_root / "best_raw_reference.wav"
                candidate_wavs = [wav_path for _, _, _, wav_path in scored[:8]]
                reference_meta = await asyncio.to_thread(select_best_raw_reference, candidate_wavs, best_ref_tmp)
                installed = await asyncio.to_thread(_install_clean_raw_reference, voice_id, best_ref_tmp)
                reference_meta["installed"] = installed
            except Exception as exc:
                logger.warning("Auto RAW reference selection skipped for %s: %s", voice_id, exc)

    if body.start_training and total_seconds < 60.0:
        raise HTTPException(
            status_code=400,
            detail=f"Collected only {total_seconds:.1f}s of clean speech; RVC training requires at least 60s (set start_training=false for instant cloning).",
        )

    train_result: dict[str, Any] | None = None
    if body.start_training:
        train_params: dict[str, Any] = {"voice_id": voice_id, "restart": True}
        if body.epochs is not None:
            train_params["epochs"] = body.epochs
        try:
            train_result = await backend.rpc("train.start", train_params, timeout=120.0)
        except Exception as exc:
            logger.warning("Mimvox train.start failed after ingest: %s", exc)
            raise HTTPException(status_code=502, detail="Dataset ingested, but failed to start RVC training") from exc

    # Ensure Voice Studio profile is synced
    await sync_mimvox_profiles(request, db)

    return {
        "voice_id": voice_id,
        "name": body.name,
        "language": lang,
        "ingested_parts": len(ingested),
        "total_minutes": round(total_seconds / 60.0, 2),
        "ingested": ingested,
        "skipped": skipped,
        "raw_reference": reference_meta,
        "training": train_result,
    }


async def _clone_voice_from_media_items(
    *,
    name: str,
    language: str,
    urls: list[str],
    uploaded_files: list[tuple[str, bytes]],
    min_contrast_db: float,
    max_minutes: float,
    start_time: str | None,
    end_time: str | None,
    request: Request,
    db: Session,
) -> dict[str, Any]:
    """Shared pipeline for cloning a Mimvox voice from any combination of remote URLs and uploaded media files."""
    from ..utils.media_ingest import MAX_URLS_PER_REQUEST, download_audio_from_url
    from ..utils.voice_match import build_exact_raw_reference, select_best_raw_reference

    clean_name = name.strip()[:80]
    if not clean_name:
        raise HTTPException(status_code=400, detail="Voice name is required")
    try:
        trim_start_s, trim_end_s = resolve_trim_window(start_time, end_time)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    clean_urls = [u.strip() for u in urls if isinstance(u, str) and u.strip()]
    if not clean_urls and not uploaded_files:
        raise HTTPException(status_code=400, detail="Provide at least one video/audio URL or uploaded file")
    if len(clean_urls) > MAX_URLS_PER_REQUEST:
        raise HTTPException(status_code=400, detail=f"Maximum {MAX_URLS_PER_REQUEST} URLs per request")
    if len(uploaded_files) > MAX_URLS_PER_REQUEST:
        raise HTTPException(status_code=400, detail=f"Maximum {MAX_URLS_PER_REQUEST} files per request")

    lang = _normalize_language(language)
    backend = _backend()

    try:
        existing_voices = await backend.list_voices()
    except Exception as exc:
        logger.warning("Mimvox list_voices failed in clone-from-media: %s", exc)
        raise HTTPException(status_code=503, detail="Mimvox engine unavailable") from exc

    ingested: list[dict[str, Any]] = []
    failed_sources: list[dict[str, Any]] = []
    total_seconds = 0.0
    max_seconds = max_minutes * 60.0
    reference_meta: dict[str, Any] | None = None

    with tempfile.TemporaryDirectory(prefix="vs-url-clone-") as tmpdir:
        tmp_root = Path(tmpdir)
        dl_dir = tmp_root / "downloads"
        dl_dir.mkdir(parents=True, exist_ok=True)
        media_inputs: list[tuple[str, Path, dict[str, Any]]] = []

        # 1. Save uploaded files locally in temp dir
        for idx, (fname, raw_bytes) in enumerate(uploaded_files, start=1):
            safe_ext = Path(fname or "upload.mp4").suffix.lower()
            if safe_ext not in _MEDIA_EXTS:
                safe_ext = ".mp4"
            local_in = dl_dir / f"upload_{idx:02d}{safe_ext}"
            await asyncio.to_thread(local_in.write_bytes, raw_bytes)
            media_inputs.append((Path(fname or local_in.name).name, local_in, {"source_type": "file"}))

        # 2. Download remote URLs via yt-dlp (audio-only, SSRF-checked)
        for idx, url in enumerate(clean_urls, start=1):
            try:
                dl_path, dl_meta = await asyncio.to_thread(download_audio_from_url, url, dl_dir, idx)
                media_inputs.append((dl_meta.get("title") or url, dl_path, {"source_type": "url", **dl_meta}))
            except Exception as exc:
                failed_sources.append({"source": url, "reason": str(exc)})

        if not media_inputs:
            detail_msg = failed_sources[0]["reason"] if failed_sources else "No valid media could be loaded."
            raise HTTPException(status_code=400, detail=f"Không thể tải âm thanh từ nguồn đã cung cấp: {detail_msg}")

        # 3. Extract RAW 44.1kHz mono WAV (highpass=60Hz only, zero denoiser) & score speech contrast
        scored: list[tuple[float, float, str, Path, dict[str, Any]]] = []
        for idx, (label, mpath, meta) in enumerate(media_inputs, start=1):
            wav_path = tmp_root / f"candidate_{idx:03d}.wav"
            try:
                dur, contrast_db = await asyncio.to_thread(
                    _extract_and_score_media,
                    mpath,
                    wav_path,
                    300,
                    trim_start_s,
                    trim_end_s,
                )
            except Exception as exc:
                failed_sources.append({"source": label, "reason": f"extract_failed: {type(exc).__name__}"})
                continue
            if dur < 2.5:
                failed_sources.append({"source": label, "reason": "too_short", "duration_s": round(dur, 1)})
                continue
            scored.append((contrast_db, dur, label, wav_path, meta))

        if not scored:
            raise HTTPException(
                status_code=400,
                detail="Không tách được đoạn giọng nói hợp lệ (>= 3 giây) tại mốc thời gian đã chọn.",
            )

        # Keep clean recordings above min_contrast_db; if none pass strict threshold, still keep the cleanest one
        above = [item for item in scored if item[0] >= min_contrast_db]
        selected = above if above else [max(scored, key=lambda item: item[0])]
        selected.sort(key=lambda item: item[0], reverse=True)

        # 4. Create or reuse Mimvox voice only AFTER we have verified clean audio
        voice = next((v for v in existing_voices if isinstance(v, dict) and v.get("name") == clean_name), None)
        if voice is None:
            created = await backend.rpc("voices.create", {"name": clean_name, "language": lang})
            voice = created.get("voice") or {}
        voice_id = str(voice.get("id") or "")
        if not voice_id:
            raise HTTPException(status_code=502, detail="Failed to create or resolve Mimvox voice")

        part_index = 1
        for contrast_db, dur, label, wav_path, meta in selected:
            if total_seconds >= max_seconds and part_index > 1:
                continue
            staged = await backend.upload_file(wav_path)
            add_params: dict[str, Any] = {
                "voice_id": voice_id,
                "part_index": part_index,
                "path": staged,
                "language": lang,
            }
            if part_index == 1:
                add_params["start_over"] = True
            res = await backend.rpc("dataset.add", add_params, timeout=180.0)
            part_dur = float((res.get("part") or {}).get("duration_s") or dur)
            total_seconds += part_dur
            ingested.append(
                {
                    "part_index": part_index,
                    "source": label,
                    "platform": meta.get("platform", "file"),
                    "duration_s": round(part_dur, 2),
                    "contrast_db": round(contrast_db, 1),
                }
            )
            part_index += 1

        # 5. Build clean RAW reference.wav:
        #    - If user specified an exact <=15s trim window, keep that exact slice untouched (no wrong-speaker jump).
        #    - Otherwise auto-pick the cleanest silence-aligned 10s RAW clip inside the extracted audio.
        best_ref_tmp = tmp_root / "best_raw_reference.wav"
        candidate_wavs = [wav_path for _, _, _, wav_path, _ in selected[:8]]
        if trim_start_s is not None and trim_end_s is not None and (trim_end_s - trim_start_s) <= 15.0:
            reference_meta = await asyncio.to_thread(build_exact_raw_reference, candidate_wavs[0], best_ref_tmp)
            reference_meta["start_s"] = round(trim_start_s, 2)
            reference_meta["end_s"] = round(trim_end_s, 2)
        else:
            reference_meta = await asyncio.to_thread(select_best_raw_reference, candidate_wavs, best_ref_tmp)
            if trim_start_s is not None:
                reference_meta["start_s"] = round(trim_start_s + float(reference_meta.get("start_s", 0.0)), 2)
                reference_meta["end_s"] = round(trim_start_s + float(reference_meta.get("end_s", 0.0)), 2)
        installed = await asyncio.to_thread(_install_clean_raw_reference, voice_id, best_ref_tmp)
        reference_meta["installed"] = installed

    # 6. Sync directly into Voice Studio's profile database so it appears immediately in the UI
    sync_res = await sync_mimvox_profiles(request, db)
    matched_profile = next(
        (
            p
            for p in (sync_res.get("created", []) + sync_res.get("updated", []))
            if p.get("mimvox_voice_id") == voice_id
        ),
        None,
    )

    return {
        "voice_id": voice_id,
        "profile_id": matched_profile["id"] if matched_profile else None,
        "profile_name": matched_profile["name"] if matched_profile else f"{clean_name} (Mimvox)",
        "name": clean_name,
        "language": lang,
        "ingested_parts": len(ingested),
        "total_seconds": round(total_seconds, 1),
        "sources": ingested,
        "failed_sources": failed_sources,
        "raw_reference": reference_meta,
        "reference_audio_url": f"/mimvox/voices/{voice_id}/reference-audio",
    }


@router.post("/voices/clone-from-urls")
async def mimvox_clone_from_urls(
    body: CloneFromUrlsRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Clone a voice directly from 1-10 public video/audio URLs (YouTube, TikTok, Facebook, Reels, etc.)."""
    require_loopback_or_key(request, "Cloning voice from remote media URLs")
    return await _clone_voice_from_media_items(
        name=body.name,
        language=body.language,
        urls=body.urls,
        uploaded_files=[],
        min_contrast_db=body.min_contrast_db,
        max_minutes=body.max_minutes,
        start_time=body.start_time,
        end_time=body.end_time,
        request=request,
        db=db,
    )


@router.post("/voices/clone-from-media")
async def mimvox_clone_from_media(
    request: Request,
    name: str = Form(...),
    language: str = Form("vi"),
    urls: str = Form(""),
    start_time: str = Form(""),
    end_time: str = Form(""),
    min_contrast_db: float = Form(8.0),
    files: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Clone a voice from pasted video/audio URLs and/or uploaded video/audio files (multipart form for Web UI)."""
    require_loopback_or_key(request, "Cloning voice from URLs or uploaded media")
    url_list = [line.strip() for line in re.split(r"[\r\n]+", urls or "") if line.strip()]
    uploaded_payloads: list[tuple[str, bytes]] = []
    for f in files[:10]:
        raw = await f.read(MAX_CONVERT_UPLOAD_BYTES + 1)
        if not raw:
            continue
        if len(raw) > MAX_CONVERT_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail=f"File '{f.filename}' exceeds 100 MB limit")
        uploaded_payloads.append((f.filename or "upload.mp4", raw))

    return await _clone_voice_from_media_items(
        name=name,
        language=language,
        urls=url_list,
        uploaded_files=uploaded_payloads,
        min_contrast_db=min_contrast_db,
        max_minutes=8.0,
        start_time=start_time or None,
        end_time=end_time or None,
        request=request,
        db=db,
    )


@router.post("/rvc/train")
async def mimvox_rvc_train(body: RvcTrainRequest, request: Request) -> dict[str, Any]:
    """Start RVC timbre training on the paired Mimvox engine (loopback/authenticated only)."""
    require_loopback_or_key(request, "Starting RVC voice training")
    backend = _backend()
    params: dict[str, Any] = {"voice_id": body.voice_id, "restart": body.restart}
    if body.epochs is not None:
        params["epochs"] = body.epochs
    try:
        return await backend.rpc("train.start", params)
    except Exception as exc:
        logger.warning("Mimvox RVC train RPC failed: %s", exc)
        raise HTTPException(status_code=502, detail="Failed to start RVC training on Mimvox engine") from exc


@router.post("/rvc/resume")
async def mimvox_rvc_resume(body: RvcTrainRequest, request: Request) -> dict[str, Any]:
    """Resume a paused or interrupted RVC training run from its last saved checkpoint."""
    require_loopback_or_key(request, "Resuming RVC voice training")
    backend = _backend()
    try:
        return await backend.rpc("train.resume", {"voice_id": body.voice_id})
    except Exception as exc:
        logger.warning("Mimvox RVC resume RPC failed: %s", exc)
        raise HTTPException(status_code=502, detail="Failed to resume RVC training on Mimvox engine") from exc


@router.post("/voice-convert")
async def mimvox_voice_convert(
    request: Request,
    file: UploadFile = File(...),
    voice_id: str = Form(...),
    pitch: int = Form(0),
    voice_match: float = Form(0.30),
) -> Response:
    """Speech-to-Speech RVC voice conversion: keep 100% real human emotion/cadence, convert timbre to your RVC voice."""
    require_loopback_or_key(request, "Running RVC voice-to-voice conversion")
    if ".." in voice_id or not _VOICE_ID_RE.match(voice_id):
        raise HTTPException(status_code=400, detail="Invalid voice_id format")
    if not -12 <= pitch <= 12:
        raise HTTPException(status_code=400, detail="pitch must be between -12 and 12 semitones")
    if not 0.0 <= voice_match <= 1.0:
        raise HTTPException(status_code=400, detail="voice_match must be between 0.0 and 1.0")

    raw = await file.read(MAX_CONVERT_UPLOAD_BYTES + 1)
    if not raw or len(raw) > MAX_CONVERT_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded audio must be between 1 byte and 100 MB")

    backend = _backend()
    try:
        wav_bytes, meta = await backend.convert_voice(
            raw,
            file.filename or "input.wav",
            voice_id,
            pitch=pitch,
            voice_match=voice_match,
        )
    except Exception as exc:
        logger.warning("Mimvox voice-convert failed: %s", exc)
        raise HTTPException(status_code=502, detail="RVC voice conversion failed") from exc

    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={
            "Content-Disposition": f'attachment; filename="rvc_{voice_id}.wav"',
            "X-Mimvox-Voice-Id": voice_id,
            "X-Mimvox-Elapsed": str(meta.get("elapsed", "")),
        },
    )


@router.post("/watermark/check", status_code=202)
async def mimvox_watermark_check(body: WatermarkCheckRequest, request: Request) -> dict[str, Any]:
    """Queue a Mimvox loudmark acoustic watermark check (stages local file safely under --sandbox-rpc)."""
    require_loopback_or_key(request, "Checking local file watermark")
    backend = _backend()
    target_path = body.path
    local_candidate = Path(target_path)
    if local_candidate.is_file():
        try:
            target_path = await backend.upload_file(local_candidate)
        except Exception as exc:
            logger.warning("Staging local file for Mimvox watermark check failed: %s", exc)
            raise HTTPException(status_code=400, detail="Could not stage local audio file for watermark check") from exc
    try:
        result = await backend.rpc("watermark.read", {"path": target_path})
        return {"status": "queued", **result}
    except Exception as exc:
        logger.warning("Mimvox watermark RPC failed: %s", exc)
        raise HTTPException(status_code=502, detail="Mimvox watermark check failed") from exc
