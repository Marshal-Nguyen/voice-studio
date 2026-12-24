"""Acoustic Voice-Matching Post-Processor (Smooth LTAS Spectral Envelope Matching).

Compares synthesized TTS audio against the speaker's true ``reference.wav`` and gently
corrects spectral tilt / microphone & vocal-tract coloration mismatch (e.g., synthetic airy
highs or missing chest warmth in 80-200 Hz / presence in 1.2-3 kHz) while preserving 100%
of OmniVoice's native speaker identity and vocal-tract formants.

Note: Non-formant-preserving pitch shifting (e.g., Pedalboard PitchShift +2 st) shifts vocal
tract resonances (F1/F2/F3) and distorts speaker identity, so pitch shifting is disabled by
default (opt-in only via ``MIMVOX_PITCH_MATCH=1`` with a conservative ±0.6 st cap).
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d

logger = logging.getLogger(__name__)

MIN_VOICED_FRAMES = 15
PITCH_DEADBAND_ST = 0.25
PITCH_BLEND = 0.50
MAX_PITCH_SHIFT_ST = 0.6

EQ_STRENGTH = 0.70
MAX_EQ_DB = 4.5
N_FFT = 2048
HOP_LENGTH = 512


def _active_speech(y: np.ndarray, sr: int) -> np.ndarray:
    """Return active non-silent speech samples for unbiased F0 & LTAS measurement."""
    if y.size < sr // 2:
        return y
    intervals = librosa.effects.split(y, top_db=28)
    if len(intervals) == 0:
        return y
    parts = [y[s:e] for s, e in intervals if (e - s) > 0]
    joined = np.concatenate(parts) if parts else y
    return joined if joined.size >= sr // 2 else y


def _median_f0(y: np.ndarray, sr: int) -> float | None:
    y16 = librosa.resample(y, orig_sr=sr, target_sr=16000) if sr != 16000 else y
    f0 = librosa.yin(y16, fmin=65, fmax=380, sr=16000)
    voiced = f0[(f0 > 70.0) & (f0 < 360.0)]
    if voiced.size < MIN_VOICED_FRAMES:
        return None
    return float(np.median(voiced))


def _ltas_db(y: np.ndarray, sr: int) -> np.ndarray:
    S = np.abs(librosa.stft(y, n_fft=N_FFT, hop_length=HOP_LENGTH)) ** 2
    psd = np.mean(S, axis=1) + 1e-12
    freqs = librosa.fft_frequencies(sr=sr, n_fft=N_FFT)
    norm_mask = (freqs >= 80.0) & (freqs <= min(10000.0, sr * 0.45))
    total = float(np.mean(psd[norm_mask])) + 1e-12
    return 10.0 * np.log10(psd / total + 1e-12)


def _smooth_log_eq_curve(diff_db: np.ndarray, freqs: np.ndarray, sr: int) -> np.ndarray:
    """Smooth dB correction curve in log-frequency space so only broad vocal-tract/mic tilt changes."""
    f_lo = 70.0
    f_hi = min(11500.0, sr * 0.48)
    log_grid = np.geomspace(f_lo, f_hi, 256)
    interp_log = np.interp(log_grid, freqs, diff_db)
    # ~1/3 octave smoothing across 256 log-spaced bins (~7.3 octaves -> ~35 bins/octave -> sigma=11)
    smoothed_log = gaussian_filter1d(interp_log, sigma=11.0, mode="nearest")
    smoothed = np.interp(freqs, log_grid, smoothed_log)

    # Taper gently outside speech band [70 Hz .. f_hi] to avoid sub-bass rumble or Nyquist artifacts
    weight = np.ones_like(freqs, dtype=np.float32)
    low_mask = freqs < 90.0
    weight[low_mask] = np.clip((freqs[low_mask] - 50.0) / 40.0, 0.0, 1.0)
    hi_start = min(9500.0, sr * 0.40)
    hi_mask = freqs > hi_start
    weight[hi_mask] = np.clip((f_hi - freqs[hi_mask]) / max(f_hi - hi_start, 500.0), 0.0, 1.0)

    clamped = np.clip(smoothed * EQ_STRENGTH, -MAX_EQ_DB, MAX_EQ_DB) * weight
    return clamped.astype(np.float32)


def match_voice_acoustics(
    audio: np.ndarray,
    sample_rate: int,
    reference_path: str | Path,
    *,
    enable_pitch_shift: bool | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Align synthesized ``audio`` broad LTAS timbre to ``reference_path`` without warping formants.

    Returns ``(processed_audio, metrics_dict)``.
    """
    ref_path = Path(reference_path)
    if not ref_path.is_file() or audio.size < sample_rate // 2:
        return audio, {"applied": False, "reason": "no_reference_or_too_short"}

    if enable_pitch_shift is None:
        raw_flag = os.environ.get("MIMVOX_PITCH_MATCH", "0").strip().lower()
        enable_pitch_shift = raw_flag in ("1", "true", "yes", "on")

    ref_y, ref_sr = sf.read(ref_path, dtype="float32", always_2d=False)
    if ref_y.ndim > 1:
        ref_y = ref_y.mean(axis=1).astype(np.float32)
    if ref_sr != sample_rate:
        ref_y = librosa.resample(ref_y, orig_sr=ref_sr, target_sr=sample_rate).astype(np.float32)

    out = np.asarray(audio, dtype=np.float32).copy()
    orig_rms = float(np.sqrt(np.mean(out**2)) + 1e-9)

    # 1. Measure F0 for diagnostics; only apply optional pitch shift when explicitly opted in
    #    (non-formant-preserving PitchShift alters vocal-tract resonances and speaker identity).
    ref_active = _active_speech(ref_y, sample_rate)
    gen_active = _active_speech(out, sample_rate)
    ref_f0 = _median_f0(ref_active, sample_rate)
    gen_f0 = _median_f0(gen_active, sample_rate)
    applied_pitch_st = 0.0

    if enable_pitch_shift and ref_f0 and gen_f0 and ref_f0 > 0 and gen_f0 > 0:
        delta_st = float(12.0 * np.log2(ref_f0 / gen_f0))
        if abs(delta_st) > PITCH_DEADBAND_ST:
            shift_st = float(np.clip(delta_st * PITCH_BLEND, -MAX_PITCH_SHIFT_ST, MAX_PITCH_SHIFT_ST))
            try:
                from pedalboard import Pedalboard, PitchShift

                board = Pedalboard([PitchShift(semitones=shift_st)])
                shifted = board(out[np.newaxis, :], sample_rate)[0]
                if shifted.size > 0 and np.all(np.isfinite(shifted)):
                    out = shifted.astype(np.float32)
                    applied_pitch_st = round(shift_st, 2)
            except Exception as exc:
                logger.debug("PitchShift step skipped: %s", exc)

    # 2. Smooth wide-band LTAS spectral tilt / timbre matching
    gen_active_post = _active_speech(out, sample_rate)
    freqs = librosa.fft_frequencies(sr=sample_rate, n_fft=N_FFT)
    diff_db = _ltas_db(ref_active, sample_rate) - _ltas_db(gen_active_post, sample_rate)
    eq_db = _smooth_log_eq_curve(diff_db, freqs, sample_rate)
    gain_lin = (10.0 ** (eq_db / 20.0)).astype(np.float32)[:, np.newaxis]

    stft = librosa.stft(out, n_fft=N_FFT, hop_length=HOP_LENGTH)
    matched = librosa.istft(stft * gain_lin, hop_length=HOP_LENGTH, length=len(out)).astype(np.float32)
    if np.all(np.isfinite(matched)) and matched.size == out.size:
        out = matched

    # Preserve original loudness and prevent clipping
    new_rms = float(np.sqrt(np.mean(out**2)) + 1e-9)
    if new_rms > 1e-6:
        out = out * (orig_rms / new_rms)
    peak = float(np.max(np.abs(out)))
    if peak > 0.94:
        out = out * (0.94 / peak)

    return out.astype(np.float32), {
        "applied": True,
        "ref_f0_hz": round(ref_f0, 1) if ref_f0 else None,
        "gen_f0_hz": round(gen_f0, 1) if gen_f0 else None,
        "pitch_shift_st": applied_pitch_st,
        "eq_min_db": round(float(np.min(eq_db)), 2),
        "eq_max_db": round(float(np.max(eq_db)), 2),
    }


def _speech_contrast_db(y: np.ndarray, sr: int) -> float:
    frame_len = max(1, int(sr * 0.05))
    usable = len(y) - (len(y) % frame_len)
    if usable < frame_len * 4:
        return 0.0
    frames = y[:usable].reshape(-1, frame_len)
    rms = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
    p05 = float(np.percentile(rms, 5))
    p90 = float(np.percentile(rms, 90))
    return float(20.0 * np.log10((p90 + 1e-9) / (p05 + 1e-9)))


def _build_silence_aligned_windows(
    y: np.ndarray,
    sr: int,
    *,
    min_s: float = 8.0,
    target_s: float = 10.0,
    max_s: float = 12.0,
    skip_intro_s: float = 0.0,
) -> list[tuple[int, int]]:
    """Build candidate [start, end] sample windows aligned to real silence pauses."""
    dur_s = len(y) / sr
    if dur_s <= max_s:
        return [(0, len(y))] if dur_s >= 3.0 else []

    intervals = librosa.effects.split(y, top_db=30)
    if len(intervals) == 0:
        end = min(len(y), int(target_s * sr))
        return [(0, end)]

    # Group micro-pauses (<120ms) into phrases so cuts only land on real breath/sentence gaps
    phrases: list[list[int]] = []
    min_gap = int(0.12 * sr)
    for s, e in intervals:
        if phrases and (s - phrases[-1][1]) < min_gap:
            phrases[-1][1] = int(e)
        else:
            phrases.append([int(s), int(e)])

    pad = int(0.05 * sr)
    skip_samples = int(skip_intro_s * sr) if dur_s >= 25.0 else 0
    windows: list[tuple[int, int]] = []
    for i in range(len(phrases)):
        start = max(0, phrases[i][0] - pad)
        if start < skip_samples:
            continue
        best_end: int | None = None
        best_dist = 1e9
        for j in range(i, len(phrases)):
            end = min(len(y), phrases[j][1] + pad)
            w_dur = (end - start) / sr
            if w_dur > max_s:
                break
            if w_dur >= min_s:
                dist = abs(w_dur - target_s)
                if dist < best_dist:
                    best_dist = dist
                    best_end = end
        if best_end is not None:
            windows.append((start, best_end))

    if not windows:
        # Fallback: stride 4s across the file if speaker talked nonstop with no 120ms pauses
        step = int(4.0 * sr)
        win = int(target_s * sr)
        for s in range(skip_samples, max(skip_samples + 1, len(y) - int(min_s * sr)), step):
            e = min(len(y), s + win)
            if (e - s) / sr >= min_s:
                windows.append((s, e))
    return windows


def select_best_raw_reference(
    candidate_wavs: list[Path],
    output_path: Path,
    target_sr: int = 24000,
) -> dict[str, Any]:
    """Automatically pick the cleanest, silence-aligned 8-12s RAW reference clip from 1+ WAV files.

    Prefers:
      - High speech-to-noise/BGM contrast (minimal background music, NO DPDFNet2 coloration)
      - F0 register closest to the speaker's true natural median pitch (avoids excited intro hooks)
      - Natural everyday conversational intonation span (~6.5 - 9.8 semitones)
      - High active speech density inside a complete silence-bounded utterance
    """
    loaded: list[tuple[Path, np.ndarray, float, float]] = []
    global_f0s: list[float] = []

    for wav_path in candidate_wavs:
        if not wav_path.is_file():
            continue
        y, sr = sf.read(wav_path, dtype="float32", always_2d=False)
        if y.ndim > 1:
            y = y.mean(axis=1).astype(np.float32)
        if sr != target_sr:
            y = librosa.resample(y, orig_sr=sr, target_sr=target_sr).astype(np.float32)
        if y.size < target_sr * 3:
            continue
        contrast = _speech_contrast_db(y, target_sr)
        act = _active_speech(y, target_sr)
        f0 = _median_f0(act, target_sr)
        if f0 is not None:
            global_f0s.append(f0)
        loaded.append((wav_path, y, contrast, f0 or 0.0))

    if not loaded:
        raise ValueError("No valid audio >= 3s available to build a reference clip")

    # Prioritize top cleanest files (within 8 dB of best contrast) so BGM-heavy clips never win
    best_file_contrast = max(item[2] for item in loaded)
    clean_files = [item for item in loaded if item[2] >= best_file_contrast - 8.0] or loaded
    clean_f0s = [item[3] for item in clean_files if item[3] > 0]
    true_f0 = float(np.median(clean_f0s or global_f0s)) if (clean_f0s or global_f0s) else None

    best_score = -1e9
    best_clip: np.ndarray | None = None
    best_meta: dict[str, Any] = {}

    for wav_path, y, file_contrast, _ in clean_files:
        windows = _build_silence_aligned_windows(y, target_sr, skip_intro_s=3.0)
        # Cap per-file windows for fast scoring on very long videos
        if len(windows) > 24:
            idxs = np.linspace(0, len(windows) - 1, 24, dtype=int)
            windows = [windows[k] for k in idxs]

        for s, e in windows:
            seg = y[s:e]
            dur = len(seg) / target_sr
            act = _active_speech(seg, target_sr)
            act_ratio = len(act) / max(len(seg), 1)
            if act_ratio < 0.55:
                continue

            seg_contrast = _speech_contrast_db(seg, target_sr)
            y16 = librosa.resample(act, orig_sr=target_sr, target_sr=16000)
            f0_track = librosa.yin(y16, fmin=65, fmax=380, sr=16000)
            voiced = f0_track[(f0_track > 70.0) & (f0_track < 360.0)]
            if voiced.size < MIN_VOICED_FRAMES:
                continue
            med_f0 = float(np.median(voiced))
            p10, p90 = np.percentile(voiced, [10, 90])
            span_st = float(12.0 * np.log2(max(p90, 1.0) / max(p10, 1.0)))

            # Composite score:
            # 1. File + segment contrast (rewards zero-BGM clean recordings strongly)
            snr_score = min(file_contrast, 35.0) * 1.2 + min(seg_contrast, 35.0) * 0.8
            # 2. Pitch proximity to speaker's true natural register
            f0_penalty = abs(12.0 * np.log2(med_f0 / true_f0)) * 5.5 if true_f0 else 0.0
            # 3. Everyday conversational span sweet spot (~8.0 st; avoids flat <4 st or theatrical >12 st)
            span_penalty = abs(span_st - 8.0) * 1.8
            # 4. Active speech fullness (ideal 0.78 - 0.95) & ideal duration (~10s)
            density_score = min(act_ratio, 0.95) * 12.0
            dur_penalty = abs(dur - 10.0) * 0.8

            score = snr_score + density_score - f0_penalty - span_penalty - dur_penalty
            if score > best_score:
                best_score = score
                best_clip = seg.copy()
                best_meta = {
                    "source_file": wav_path.name,
                    "start_s": round(s / target_sr, 2),
                    "end_s": round(e / target_sr, 2),
                    "duration_s": round(dur, 2),
                    "active_ratio": round(act_ratio, 2),
                    "contrast_db": round(file_contrast, 1),
                    "median_f0_hz": round(med_f0, 1),
                    "true_speaker_f0_hz": round(true_f0, 1) if true_f0 else None,
                    "pitch_span_st": round(span_st, 2),
                    "score": round(float(score), 2),
                }

    if best_clip is None:
        # Safe fallback: first 10s of cleanest file
        wav_path, y, file_contrast, _ = clean_files[0]
        best_clip = y[: min(len(y), target_sr * 10)].copy()
        best_meta = {
            "source_file": wav_path.name,
            "start_s": 0.0,
            "end_s": round(len(best_clip) / target_sr, 2),
            "duration_s": round(len(best_clip) / target_sr, 2),
            "contrast_db": round(file_contrast, 1),
            "fallback": True,
        }

    # Gentle 20ms fade-in/out & peak normalization (no compressor/denoiser coloration)
    fade = min(int(0.02 * target_sr), len(best_clip) // 4)
    if fade > 1:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        best_clip[:fade] *= ramp
        best_clip[-fade:] *= ramp[::-1]
    peak = float(np.max(np.abs(best_clip)))
    if peak > 1e-6:
        best_clip = best_clip * (0.88 / peak)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output_path, best_clip.astype(np.float32), target_sr, subtype="PCM_16")
    return best_meta


def inspect_reference_audio(ref_path: Path) -> dict[str, Any]:
    """Measure key acoustic stats (duration, SNR contrast, median F0, pitch span) of a reference WAV."""
    y, sr = sf.read(ref_path, dtype="float32", always_2d=False)
    if y.ndim > 1:
        y = y.mean(axis=1).astype(np.float32)
    dur = float(len(y) / sr) if sr > 0 else 0.0
    contrast = _speech_contrast_db(y, sr) if dur >= 0.5 else 0.0
    act = _active_speech(y, sr) if dur >= 0.5 else y
    y16 = librosa.resample(act, orig_sr=sr, target_sr=16000) if sr != 16000 else act
    f0_track = librosa.yin(y16, fmin=65, fmax=380, sr=16000) if y16.size >= 1600 else np.array([])
    voiced = f0_track[(f0_track > 70.0) & (f0_track < 360.0)] if f0_track.size else np.array([])
    med_f0 = float(np.median(voiced)) if voiced.size >= MIN_VOICED_FRAMES else None
    span_st = None
    if voiced.size >= MIN_VOICED_FRAMES:
        p10, p90 = np.percentile(voiced, [10, 90])
        span_st = float(12.0 * np.log2(max(p90, 1.0) / max(p10, 1.0)))
    return {
        "duration_s": round(dur, 2),
        "active_ratio": round(len(act) / max(len(y), 1), 2),
        "contrast_db": round(contrast, 1),
        "median_f0_hz": round(med_f0, 1) if med_f0 is not None else None,
        "pitch_span_st": round(span_st, 2) if span_st is not None else None,
    }


def build_exact_raw_reference(
    wav_path: Path,
    output_path: Path,
    target_sr: int = 24000,
) -> dict[str, Any]:
    """Prepare a user-trimmed RAW slice (<=15s) as a clean 24kHz PCM-16 reference without re-slicing."""
    y, sr = sf.read(wav_path, dtype="float32", always_2d=False)
    if y.ndim > 1:
        y = y.mean(axis=1).astype(np.float32)
    if sr != target_sr:
        y = librosa.resample(y, orig_sr=sr, target_sr=target_sr).astype(np.float32)
    if y.size < target_sr * 2:
        raise ValueError("Trimmed audio clip is shorter than 2 seconds")

    clip = y.copy()
    fade = min(int(0.02 * target_sr), len(clip) // 4)
    if fade > 1:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        clip[:fade] *= ramp
        clip[-fade:] *= ramp[::-1]
    peak = float(np.max(np.abs(clip)))
    if peak > 1e-6:
        clip = clip * (0.88 / peak)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output_path, clip.astype(np.float32), target_sr, subtype="PCM_16")
    stats = inspect_reference_audio(output_path)
    return {
        "source_file": wav_path.name,
        "exact_trim": True,
        **stats,
    }
