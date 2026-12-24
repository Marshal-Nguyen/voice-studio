"""ZONOS3-Mini worker (weights Apache-2.0, code MIT, Zyphra): 43 languages, 44.1 kHz. It copies a voice from a speaker
embedding, so it needs no transcript of the recording.

    python -I zonos_worker.py --model-dir <data>/runtime/models/zonos [--device cuda|xpu|cpu|mps]

Ops: see ``clone_worker.py``.
"""

import importlib.util
import os
from pathlib import Path

HERE = Path(__file__).absolute().parent
_spec = importlib.util.spec_from_file_location("mimvox_clone_worker", HERE / "clone_worker.py")
common = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(common)
INP, OUT = common.kit.open_channels()  # before torch: it prints, also from C code
args = common.parse_args()

CODES = {"en": "en_us", "fr": "fr_fr", "pt": "pt_br", "zh": "cmn"}
FRAMES_PER_S = 15
# The rows of zonos_styles.npy, mixed from Zyphra's published directions. Happy and angry leave out most of the loud
# one, or they shout too; sad leaves out happy and angry. A stronger sad ends in silence.
STYLES = ("whisper", "shout", "sad", "happy", "angry")
_voice = {"key": None, "embedding": None}
_state = {"decoder": None, "styles": None}


def load(model_dir, device):
    import numpy as np
    import torch
    from transformers import AutoModel

    dtype = torch.float32 if device == "cpu" else torch.bfloat16
    model = common.pretrained(AutoModel, model_dir, args.code_dir, dtype=dtype).eval()
    # The codec and the speaker encoder use complex numbers, which Metal and Intel cards only partly support; on the
    # processor they take 0.06 s per second of speech.
    (model if device == "cuda" else model.lm).to(device)
    fast = common.load_by_path("mimvox_zonos_fast", HERE / "zonos_fast.py")
    _state["decoder"] = fast.speed_up(model)
    _state["styles"] = torch.from_numpy(np.load(HERE / "zonos_styles.npy").astype("float32"))
    _voice["key"] = None
    return model


def _embedding(model, wav, key):
    if _voice["key"] != key:
        import soundfile as sf

        x, sr = sf.read(wav, dtype="float32", always_2d=True)
        _voice["key"], _voice["embedding"] = key, model.embed_speaker(x.T, sr)
    return _voice["embedding"]


def _loud(x, sr):
    """Which 10 ms steps of ``x`` hold speech."""
    import numpy as np

    step = sr // 100
    level = np.sqrt((x[: len(x) // step * step].reshape(-1, step) ** 2).mean(axis=1))
    return level > max(0.003, 0.06 * level.max(initial=0))


def _letters(text):
    return sum(map(str.isalnum, text))


def _until_pause(x, sr, text, steps=5):
    """``x`` up to the first pause after all of ``text`` had time to be said, at ``steps`` of 10 ms a letter."""
    need, spoken, quiet = steps * _letters(text), 0, 0
    for i, on in enumerate(_loud(x, sr)):
        spoken, quiet = spoken + on, 0 if on else quiet + 1
        if quiet >= 12 and spoken >= need:
            return x[: (i - 4) * (sr // 100)]
    return x


def _whisper(x, sr):
    """``x`` with noise for the voice, under the same smooth spectrum: the model's own whisper keeps some voice."""
    import torch

    x, size = torch.from_numpy(x).float(), 1024
    window = torch.hann_window(size)

    def spectrum(wave):
        return torch.stft(wave, size, size // 4, window=window, return_complex=True)

    cepstrum = torch.fft.irfft(spectrum(x).abs().clamp_min(1e-5).log(), n=size, dim=0)
    keep = int(0.0018 * sr)  # shorter than the period of any voice
    cepstrum[keep : size - keep] = 0
    smooth = torch.fft.rfft(cepstrum, dim=0).real.exp()
    tilt = (torch.linspace(0, sr / 2, size // 2 + 1) / 1500).clamp(0.03, 1)[:, None]  # a whisper has weak low tones
    out = torch.istft(spectrum(torch.randn_like(x)) * smooth * tilt, size, size // 4, window=window, length=len(x))
    return (out * x.norm() / out.norm().clamp_min(1e-6)).numpy()


def _pace(text, lang):
    """The UTF-8 bytes per second of ``text`` said calmly. Below 6.5 the model has a single step, and babbles there."""
    seconds = 0.45 + len(text) * (0.15 if lang in ("ja", "ko", "zh") else 0.06)
    return max(7.0, len(text.encode()) / seconds)


def speak(model, text, lang, prompt, req):
    key = (req["ref"], req.get("start"), req.get("end"), Path(req["ref"]).stat().st_mtime_ns)
    direction = _state["decoder"].style
    direction.zero_()
    if req.get("style") in STYLES:
        direction.copy_(_state["styles"][STYLES.index(req["style"])])

    short = common.is_short(text, lang, words=5)
    pace, steps = _pace(text, lang) if short else None, 5
    if req.get("style") == "sad":
        pace, steps = max(7.0, 0.75 * _pace(text, lang)), 7
    finish = _whisper if req.get("style") == "whisper" else lambda x, _sr: x
    sr = model.config.sampling_rate

    def take():
        # About one take in fourteen from some clips is silence or stops after a few words.
        for _ in range(6):
            x = model.generate(
                text,
                language=CODES.get(lang, lang),
                speaker_embedding=_embedding(model, prompt["wav"], key),
                condition_values={"speaking_rate": pace} if pace else None,
                temperature=max(0.4, min(1.1, 0.75 * float(req.get("expressiveness") or 0.8) / 0.8)),
                max_new_frames=int(FRAMES_PER_S * (2.5 + 0.2 * len(text))),
                text_normalization=False,
            ).waveform.numpy()
            if _loud(x, sr).sum() >= max(15, 2.5 * _letters(text)):
                break
            direction.mul_(0.7)  # a style, sad above all, makes silence likelier on a line of a few words
        return x

    if not short:
        return finish(take(), sr), sr
    # The model learned from sentences: after a few words it may pause, then repeat them or babble. The pace stops most
    # of that (77 % of such takes were right, 50 % without it), and the middle of three cut at the pause the rest.
    return finish(sorted((_until_pause(take(), sr, text, steps) for _ in range(3)), key=len)[1], sr), sr


common.run("zonos", INP, OUT, args, load, speak, release=lambda: _state.update(decoder=None, styles=None))
os._exit(0)
