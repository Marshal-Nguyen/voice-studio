"""Mel-Band RoFormer that splits music and voice (inference only), after lucidrains/BS-RoFormer (MIT). Standalone: the
speech worker loads this file by its path. The attribute names match Kimberley Jensen's checkpoint."""

import contextlib

import torch
from torch import nn
from torch.nn import functional as F

SAMPLE_RATE = 44100
SEGMENT_S = 8.0  # the length it was trained on
N_FFT, HOP = 2048, 441
BANDS = 60
DIM, DEPTH, HEADS, DIM_HEAD = 384, 6, 8, 64


class Linear(nn.Linear):
    def forward(self, x):
        if self.bias is None or x.device.type != "mps":
            return super().forward(x)
        # PyTorch 2.11 on macOS 26.7 left the bias out of F.linear.
        return F.linear(x, self.weight) + self.bias


class RMSNorm(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.scale = dim**0.5
        self.gamma = nn.Parameter(torch.ones(dim))

    def forward(self, x):
        return F.normalize(x, dim=-1) * self.scale * self.gamma


class FeedForward(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.net = nn.Sequential(RMSNorm(dim), Linear(dim, dim * 4), nn.GELU(), nn.Identity(), Linear(dim * 4, dim))

    def forward(self, x):
        return self.net(x)


class Rotary(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.freqs = nn.Parameter(torch.ones(dim // 2), requires_grad=False)

    def forward(self, n):
        angles = torch.outer(torch.arange(n, device=self.freqs.device, dtype=torch.float32), self.freqs.float())
        angles = angles.repeat_interleave(2, dim=-1)
        return angles.cos(), angles.sin()


def rotate(x, cos, sin):
    turned = torch.stack((-x[..., 1::2], x[..., ::2]), dim=-1).flatten(-2)
    return x * cos.to(x.dtype) + turned * sin.to(x.dtype)


class Attention(nn.Module):
    def __init__(self, dim, heads, dim_head, rotary):
        super().__init__()
        self.heads = heads
        self.rotary_embed = rotary
        self.norm = RMSNorm(dim)
        self.to_qkv = Linear(dim, heads * dim_head * 3, bias=False)
        self.to_gates = Linear(dim, heads)
        self.to_out = nn.Sequential(Linear(heads * dim_head, dim, bias=False))

    def forward(self, x):
        x = self.norm(x)
        q, k, v = self.to_qkv(x).unflatten(-1, (3, self.heads, -1)).permute(2, 0, 3, 1, 4)
        cos, sin = self.rotary_embed(x.shape[1])
        out = F.scaled_dot_product_attention(rotate(q, cos, sin), rotate(k, cos, sin), v)
        out = out * self.to_gates(x).sigmoid().transpose(1, 2).unsqueeze(-1)
        return self.to_out(out.transpose(1, 2).flatten(2))


class Transformer(nn.Module):
    def __init__(self, dim, heads, dim_head, rotary):
        super().__init__()
        self.layers = nn.ModuleList([nn.ModuleList([Attention(dim, heads, dim_head, rotary), FeedForward(dim)])])
        self.norm = RMSNorm(dim)

    def forward(self, x):
        for attention, feed_forward in self.layers:
            x = attention(x) + x
            x = feed_forward(x) + x
        return self.norm(x)


class BandSplit(nn.Module):
    def __init__(self, dim, widths):
        super().__init__()
        self.widths = widths
        self.to_features = nn.ModuleList([nn.Sequential(RMSNorm(w), Linear(w, dim)) for w in widths])

    def forward(self, x):
        return torch.stack([f(part) for f, part in zip(self.to_features, x.split(self.widths, dim=-1))], dim=-2)


class MaskEstimator(nn.Module):
    def __init__(self, dim, widths):
        super().__init__()
        self.to_freqs = nn.ModuleList()
        for w in widths:
            layers = [Linear(dim, dim * 4), nn.Tanh(), Linear(dim * 4, dim * 4), nn.Tanh()]
            mlp = nn.Sequential(*layers, Linear(dim * 4, w * 2))
            self.to_freqs.append(nn.Sequential(mlp, nn.GLU(dim=-1)))

    def forward(self, x):
        return torch.cat([f(band) for f, band in zip(self.to_freqs, x.unbind(dim=-2))], dim=-1)


def mel_bands(bands):
    """Which frequencies each overlapping mel band holds, ``(bands, frequencies)``."""
    from librosa.filters import mel

    held = torch.from_numpy(mel(sr=SAMPLE_RATE, n_fft=N_FFT, n_mels=bands)) > 0
    held[0, 0] = held[-1, -1] = True
    return held


class MelBandRoformer(nn.Module):
    """``(batch, 2, samples)`` at 44.1 kHz to the voice in it, of the same shape."""

    def __init__(self, dim=DIM, depth=DEPTH, heads=HEADS, dim_head=DIM_HEAD, bands=BANDS):
        super().__init__()
        held = mel_bands(bands)
        freqs = torch.arange(held.shape[1], device="cpu").expand_as(held)[held]
        # Rows of the spectrogram with the two channels of each frequency side by side.
        self.rows = (freqs[:, None] * 2 + torch.arange(2, device="cpu")).flatten()
        self.shared = held.sum(0).repeat_interleave(2)[:, None]
        widths = [4 * n for n in held.sum(1).tolist()]
        time_rotary, freq_rotary = Rotary(dim_head), Rotary(dim_head)
        self.layers = nn.ModuleList(
            nn.ModuleList([Transformer(dim, heads, dim_head, r) for r in (time_rotary, freq_rotary)])
            for _ in range(depth)
        )
        self.band_split = BandSplit(dim, widths)
        self.mask_estimators = nn.ModuleList([MaskEstimator(dim, widths)])

    def masks(self, x):
        """Real tensors only: ``(batch, time, features)`` in and out."""
        x = self.band_split(x)
        batch, time, bands, _ = x.shape
        for over_time, over_bands in self.layers:
            x = over_time(x.transpose(1, 2).flatten(0, 1)).unflatten(0, (batch, bands)).transpose(1, 2)
            x = over_bands(x.flatten(0, 1)).unflatten(0, (batch, time))
        return self.mask_estimators[0](x)

    def forward(self, audio, half=False):
        """The spectrograms stay on the processor, as some graphics cards have no complex numbers."""
        batch, _, samples = audio.shape
        device = self.band_split.to_features[0][1].weight.device
        window = torch.hann_window(N_FFT)
        spec = torch.stft(audio.flatten(0, 1), N_FFT, HOP, window=window, return_complex=True)
        spec = spec.unflatten(0, (batch, 2)).transpose(1, 2).flatten(1, 2)
        x = torch.view_as_real(spec[:, self.rows]).transpose(1, 2).flatten(2)
        amp = torch.autocast(device.type, dtype=torch.bfloat16) if half else contextlib.nullcontext()
        with amp:
            masks = self.masks(x.to(device))
        masks = torch.view_as_complex(masks.float().cpu().unflatten(-1, (-1, 2)).contiguous()).transpose(1, 2)
        mask = torch.zeros_like(spec).index_add_(1, self.rows, masks) / self.shared
        voice = (spec * mask).unflatten(1, (-1, 2)).transpose(1, 2).flatten(0, 1)
        return torch.istft(voice, N_FFT, HOP, window=window, length=samples).unflatten(0, (batch, 2))


def load(path, device):
    """The weights are mapped from the file, so they never fill the memory twice on their way to the card."""
    try:
        state = torch.load(path, map_location="cpu", weights_only=True, mmap=True)
    except Exception:
        with path.open("rb") as fh:
            state = torch.load(fh, map_location="cpu", weights_only=True)
    with torch.device("meta"):
        model = MelBandRoformer()
    model.load_state_dict(state, assign=True)
    return model.to(device).eval()
