"""Recording quality. Quiet but clean takes (peak 0.1-0.15) are fine: the dataset step normalises loudness."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..i18n import t
from ..registry import EngineError, method
from ._audio import HOP_S, frame_db, read_audio, to_db

MIN_DURATION_BAD_S = 3.0
MIN_DURATION_WARN_S = 10.0
PEAK_WARN = 0.03
PEAK_BAD = 0.006
CLIP_WARN_PCT = 0.05
CLIP_BAD_PCT = 0.5
SNR_WARN_DB = 25.0
SNR_BAD_DB = 15.0
NOISE_FLOOR_WARN_DB = -45.0
SILENCE_WARN_PCT = 50.0
SILENCE_BAD_PCT = 75.0
MIN_SAMPLE_RATE = 16000

_SEVERITY = {"ok": 0, "warn": 1, "bad": 2}


def _sum_squares(y: np.ndarray, block: int = 1 << 20) -> float:
    total = 0.0
    for i in range(0, len(y), block):
        seg = y[i : i + block].astype(np.float64)
        total += float(np.dot(seg, seg))
    return total


def measure(y: np.ndarray, sr: int, denoised: bool = False) -> dict[str, Any]:
    """Keys starting with ``_`` are frame-level arrays other modules reuse. Digitally silent frames (a noise gate, zero
    padding) do not count towards the noise floor, unless ``denoised``: in a copy without noise they are its pauses."""
    n = len(y)
    peak = max(float(np.max(y)), -float(np.min(y))) if n else 0.0
    clipping_pct = float(100.0 * np.count_nonzero(np.abs(y) >= peak * 0.999) / n) if peak >= 0.95 else 0.0
    rms = float(np.sqrt(_sum_squares(y) / n)) if n else 0.0
    fdb = frame_db(y, sr)
    live = np.maximum(fdb, -90.0) if denoised else fdb[fdb > -90.0]
    if live.size < 10:
        noise_floor, speech = -90.0, -90.0
    else:
        noise_floor = float(np.percentile(live, 10))
        speech = float(np.percentile(live, 90))
    snr = speech - noise_floor
    silence_thr = max(noise_floor + 6.0, speech - 30.0)
    silence_pct = float(100.0 * np.mean(fdb < silence_thr)) if fdb.size else 100.0
    return {
        "duration_s": n / sr if sr else 0.0,
        "sample_rate": sr,
        "peak": peak,
        "clipping_pct": clipping_pct,
        "rms_db": float(to_db(rms)),
        "noise_floor_db": noise_floor,
        "speech_db": speech,
        "snr_db": snr,
        "silence_pct": silence_pct,
        "_frame_db": fdb,
        "_silence_thr": silence_thr,
    }


def assess(m: dict[str, Any], expected_s: float | None = None) -> tuple[str, list[str]]:
    """The verdict and the issue codes (stored with a part; :func:`issue_texts` words them)."""
    found: list[tuple[str, str]] = []
    dur = m["duration_s"]
    if dur < MIN_DURATION_BAD_S:
        found.append(("bad", "too_short"))
    elif dur < MIN_DURATION_WARN_S:
        found.append(("warn", "very_short"))
    elif expected_s and dur < 0.6 * expected_s:
        found.append(("warn", "shorter_than_expected"))
    if m["sample_rate"] < MIN_SAMPLE_RATE:
        found.append(("warn", "low_sample_rate"))

    if m["speech_db"] <= -90.0 or m["snr_db"] < 6.0:
        found.append(("bad", "no_speech"))
    else:
        if m["peak"] < PEAK_BAD:
            found.append(("bad", "too_quiet"))
        elif m["peak"] < PEAK_WARN:
            found.append(("warn", "very_quiet"))
        if m["clipping_pct"] > CLIP_BAD_PCT:
            found.append(("bad", "clipping"))
        elif m["clipping_pct"] > CLIP_WARN_PCT:
            found.append(("warn", "some_clipping"))
        if m["snr_db"] < SNR_BAD_DB:
            found.append(("bad", "noisy"))
        elif m["snr_db"] < SNR_WARN_DB or m["noise_floor_db"] > NOISE_FLOOR_WARN_DB:
            found.append(("warn", "some_noise"))
        if m["silence_pct"] > SILENCE_BAD_PCT:
            found.append(("bad", "mostly_silence"))
        elif m["silence_pct"] > SILENCE_WARN_PCT:
            found.append(("warn", "much_silence"))

    verdict = "ok"
    for sev, _ in found:
        if _SEVERITY[sev] > _SEVERITY[verdict]:
            verdict = sev
    return verdict, [msg for _, msg in found]


def issue_texts(issues: list[Any]) -> list[str]:
    """Each code in the client's language; a part stored before codes keeps its English sentence."""
    said = {
        "too_short": t("dataset.issue.too_short"),
        "very_short": t("dataset.issue.very_short"),
        "shorter_than_expected": t("dataset.issue.shorter_than_expected"),
        "low_sample_rate": t("dataset.issue.low_sample_rate"),
        "no_speech": t("dataset.issue.no_speech"),
        "too_quiet": t("dataset.issue.too_quiet"),
        "very_quiet": t("dataset.issue.very_quiet"),
        "clipping": t("dataset.issue.clipping"),
        "some_clipping": t("dataset.issue.some_clipping"),
        "noisy": t("dataset.issue.noisy"),
        "some_noise": t("dataset.issue.some_noise"),
        "mostly_silence": t("dataset.issue.mostly_silence"),
        "much_silence": t("dataset.issue.much_silence"),
    }
    return [said.get(i, i) for i in issues if isinstance(i, str)]


def public(m: dict[str, Any], verdict: str, issues: list[str]) -> dict[str, Any]:
    return {
        "duration_s": round(m["duration_s"], 2),
        "peak": round(m["peak"], 4),
        "clipping_pct": round(m["clipping_pct"], 3),
        "rms_db": round(m["rms_db"], 1),
        "noise_floor_db": round(m["noise_floor_db"], 1),
        "snr_db": round(m["snr_db"], 1),
        "silence_pct": round(m["silence_pct"], 1),
        "verdict": verdict,
        "issues": issue_texts(issues),
    }


def check_array(y: np.ndarray, sr: int, expected_s: float | None = None) -> dict[str, Any]:
    m = measure(y, sr)
    verdict, issues = assess(m, expected_s)
    return public(m, verdict, issues)


def check_file(path: str, expected_s: float | None = None) -> dict[str, Any]:
    y, sr = read_audio(path)
    if len(y) == 0:
        raise EngineError("bad_request", t("dataset.audio_empty"))
    return check_array(y, sr, expected_s)


@method("recording.check")
def recording_check(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    expected = params.get("expected_s")
    return check_file(params.get("path"), float(expected) if isinstance(expected, (int, float)) else None)


__all__ = ["HOP_S", "assess", "check_array", "check_file", "measure"]
