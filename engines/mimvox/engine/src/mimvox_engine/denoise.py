"""DPDFNet2 (Ceva, Apache-2.0): removes background noise on the CPU one 20 ms frame at a time, so a recording can be
cleaned while it is being made."""

from __future__ import annotations

import threading
from pathlib import Path

import numpy as np

MODEL_FILE = Path("dpdfnet") / "dpdfnet2_48khz_hr.onnx"
RATE = 48000

_lock = threading.Lock()
_model: _Model | None = None


def model_path(data_root: str | Path) -> Path | None:
    path = Path(data_root) / "runtime" / "models" / MODEL_FILE
    return path if path.is_file() else None


class _Model:
    def __init__(self, path: Path) -> None:
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])
        ins, outs = self.session.get_inputs(), self.session.get_outputs()
        self.names = (ins[0].name, ins[1].name, outs[0].name, outs[1].name)
        meta = self.session.get_modelmeta().custom_metadata_map
        erb, spec = int(meta["erb_norm_state_size"]), int(meta["spec_norm_state_size"])
        self.init_state = np.zeros(int(meta["state_size"]), dtype=np.float32)
        self.init_state[:erb] = [float(v) for v in meta["erb_norm_init"].split(",")]
        self.init_state[erb : erb + spec] = [float(v) for v in meta["spec_norm_init"].split(",")]
        self.win = (int(ins[0].shape[-2]) - 1) * 2
        self.hop = self.win // 2
        s = np.sin(0.5 * np.pi * (np.arange(self.win) + 0.5) / self.hop)
        self.window = np.sin(0.5 * np.pi * s * s).astype(np.float32)
        # the network answers two windows late; dpdfnet's own offline path drops the same amount
        self.delay = self.win * 2


def _load(path: Path) -> _Model:
    global _model
    with _lock:
        if _model is None:
            _model = _Model(path)
        return _model


class Stream:
    """Feed a recording piece by piece with ``push``; ``finish`` returns all of it without noise, at 48 kHz and as long
    as the input."""

    def __init__(self, model: Path, sample_rate: int) -> None:
        import soxr

        self.m = _load(model)
        self.rate = sample_rate
        self.resampler = None if sample_rate == RATE else soxr.ResampleStream(sample_rate, RATE, 1, dtype="float32")
        self.state = self.m.init_state.copy()
        self.pending = np.zeros(0, dtype=np.float32)
        self.overlap = np.zeros(self.m.win, dtype=np.float32)
        self.out: list[np.ndarray] = []
        self.taken = 0

    def push(self, x: np.ndarray, last: bool = False) -> None:
        x = np.asarray(x, dtype=np.float32)
        self.taken += len(x)
        if self.resampler is not None and (len(x) or last):
            x = self.resampler.resample_chunk(x, last=last)
        self.pending = np.concatenate([self.pending, x])
        m = self.m
        spec_in, state_in, spec_out, state_out = m.names
        frames = (len(self.pending) - m.win) // m.hop + 1 if len(self.pending) >= m.win else 0
        for i in range(frames):
            f = np.fft.rfft(self.pending[i * m.hop : i * m.hop + m.win] * m.window)
            spec = np.stack([f.real, f.imag], axis=-1).astype(np.float32)[None, None]
            e, self.state = m.session.run([spec_out, state_out], {spec_in: spec, state_in: self.state})
            frame = np.fft.irfft(e[0, 0, :, 0] + 1j * e[0, 0, :, 1], n=m.win).astype(np.float32) * m.window
            self.overlap += frame
            self.out.append(self.overlap[: m.hop].copy())
            self.overlap = np.concatenate([self.overlap[m.hop :], np.zeros(m.hop, dtype=np.float32)])
        self.pending = self.pending[frames * m.hop :]

    def finish(self) -> np.ndarray:
        self.push(np.zeros(0, dtype=np.float32), last=True)
        self.pending = np.concatenate([self.pending, np.zeros(self.m.delay + self.m.win, dtype=np.float32)])
        self.push(np.zeros(0, dtype=np.float32))
        n = round(self.taken * RATE / self.rate)
        y = np.concatenate(self.out) if self.out else np.zeros(0, dtype=np.float32)
        y = y[self.m.delay : self.m.delay + n]
        return np.pad(y, (0, n - len(y))).astype(np.float32)


def clean(model: Path, y: np.ndarray, sample_rate: int) -> np.ndarray:
    """A whole recording without noise, at 48 kHz."""
    s = Stream(model, sample_rate)
    s.push(y)
    return s.finish()
