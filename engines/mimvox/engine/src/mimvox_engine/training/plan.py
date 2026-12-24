from __future__ import annotations

import subprocess
import sys
import wave
from pathlib import Path

from .. import pathcheck
from ..config import GPU_BACKENDS

# The validated reference run: 300 epochs on 6.4 minutes of speech (about 7200 steps at batch 8).
REF_MINUTES = 6.4
REF_EPOCHS = 300
MIN_EPOCHS = 150
MAX_EPOCHS = 450
MIN_TRAIN_MINUTES = 1.0


def recommended_epochs(minutes: float) -> int:
    """Small data has fewer steps per epoch, so it needs more epochs; big data converges in fewer."""
    if minutes <= 0:
        return MAX_EPOCHS
    raw = REF_EPOCHS * (REF_MINUTES / minutes) ** 0.5
    return round(min(MAX_EPOCHS, max(MIN_EPOCHS, raw)) / 10.0) * 10


def wav_seconds(path: Path) -> float:
    """``wave`` cannot read float or 24-bit files: soundfile reads those."""
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except (wave.Error, EOFError):
        import soundfile as sf

        info = sf.info(str(path))
        return info.frames / float(info.samplerate)


def dataset_parts(dataset_dir: Path) -> list[Path]:
    return sorted(p for p in dataset_dir.glob("part*.wav") if p.is_file())


def free_vram_gb() -> tuple[float | None, float | None]:
    """(free, total) GiB of GPU 0 from nvidia-smi."""
    exe = pathcheck.program("nvidia-smi")
    if exe is None and sys.platform != "win32":
        exe = pathcheck.program("/usr/lib/wsl/lib/nvidia-smi") or pathcheck.program("/usr/bin/nvidia-smi")
    if exe is None:
        return None, None
    try:
        out = subprocess.run(
            [exe, "--query-gpu=memory.free,memory.total", "--format=csv,noheader,nounits", "-i", "0"],
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        ).stdout
        free_mib, total_mib = (float(x) for x in out.strip().splitlines()[0].split(","))
        return free_mib / 1024.0, total_mib / 1024.0
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None, None


def first_batch(backend: str = "cuda") -> tuple[int, bool]:
    """(batch_size, cache_data_in_gpu) of the first try; on a GPU a try that runs out of memory gives up the cache, then
    half the batch, down to 2. Batch 8 is the validated default: a larger one did not train better. An Intel GPU takes
    16: much faster on an Arc 140V by a tester's measurement, and as close to unseen recordings as 8."""
    if backend == "xpu":
        return 16, True
    return (8, True) if backend in GPU_BACKENDS else (4, False)
