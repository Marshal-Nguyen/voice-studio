"""Qwen3-TTS worker (Apache-2.0, Alibaba's Qwen team): 10 languages, 24 kHz.

    python -I qwen_worker.py --model-dir <data>/runtime/models/qwen [--device cuda|xpu|cpu|mps]

Ops: see ``clone_worker.py``. One set of weights copies a voice, another (``design/``) makes one from a description.
"""

import importlib.util
import os
import sys
import types
from pathlib import Path

HERE = Path(__file__).absolute().parent
_spec = importlib.util.spec_from_file_location("mimvox_clone_worker", HERE / "clone_worker.py")
common = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(common)
INP, OUT = common.kit.open_channels()  # before torch: it prints, also from C code
args = common.parse_args()

LANGUAGES = {
    "de": "german",
    "en": "english",
    "es": "spanish",
    "fr": "french",
    "it": "italian",
    "ja": "japanese",
    "ko": "korean",
    "pt": "portuguese",
    "ru": "russian",
    "zh": "chinese",
}
FRAMES_PER_S = 12.5


def _library(model_dir):
    # Only its older 25 Hz codec needs SoX and ONNX Runtime, and these weights come with the 12 Hz one.
    older = types.ModuleType("qwen_tts.core.tokenizer_25hz.vq.speech_vq")
    older.WhisperEncoderVQ = older.XVectorExtractor = None
    sys.modules[older.__name__] = older
    import qwen_tts
    from qwen_tts.core.models import modeling_qwen3_tts as modeling

    find = modeling.cached_file

    def shared(folder, name, **kw):
        # Both sets of weights have the same codec (682 MB), and setup downloads it once.
        return find(model_dir if name.startswith("speech_tokenizer/") else folder, name, **kw)

    modeling.cached_file = shared
    return qwen_tts.Qwen3TTSModel


class Weights:
    """One set at a time: both take 8 GB."""

    def __init__(self, model_dir, device):
        self.dir, self.device = Path(model_dir), device
        self.library = _library(str(model_dir))
        self.fast = common.load_by_path("mimvox_qwen_fast", HERE / "qwen_fast.py")
        self.clear()

    def clear(self):
        self.name = self.model = self.voice = self.voice_key = None

    def open(self, name):
        import gc

        import torch

        if self.name == name:
            return self.model
        self.clear()
        gc.collect()
        common.kit.gpu_release_cache()
        model = self.library.from_pretrained(
            str(self.dir / "design" if name == "design" else self.dir),
            device_map=self.device,
            dtype=torch.float32 if self.device == "cpu" else torch.bfloat16,
            attn_implementation="sdpa",
            local_files_only=True,
        )
        self.fast.install(model.model.talker)
        self.name, self.model = name, model
        return model


def _limits(text, lang, req):
    # A slow reading of the text with some room, so that a run of babble ends.
    letter = 0.45 if lang in {"ja", "ko", "zh"} else 0.2
    return {
        "max_new_tokens": int(FRAMES_PER_S * (letter * len(text) + 3)),
        "temperature": round(0.9 * max(0.5, min(1.25, float(req.get("expressiveness") or 0.8) / 0.8)), 3),
    }


def speak(weights, text, lang, prompt, req):
    model = weights.open("clone")
    key = (req["ref"], req.get("start"), req.get("end"), Path(req["ref"]).stat().st_mtime_ns, prompt["text"])
    if weights.voice_key != key:
        weights.voice = model.create_voice_clone_prompt(
            ref_audio=prompt["wav"], ref_text=prompt["text"], x_vector_only_mode=not prompt["text"]
        )
        weights.voice_key = key
    wavs, sr = model.generate_voice_clone(
        text=text, language=LANGUAGES[lang], voice_clone_prompt=weights.voice, **_limits(text, lang, req)
    )
    return wavs[0], sr


def design(weights, text, lang, description, req):
    wavs, sr = weights.open("design").generate_voice_design(
        text=text, language=LANGUAGES[lang], instruct=description, **_limits(text, lang, req)
    )
    return wavs[0], sr


common.run("qwen", INP, OUT, args, Weights, speak, design=design)
os._exit(0)
