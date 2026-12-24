"""Set Mimvox up fully on Linux, macOS and Windows (``./setup.sh`` or ``setup.cmd``). Standard library only: it runs
before anything else is installed."""

from __future__ import annotations

import argparse
import contextlib
import email.utils
import errno
import filecmp
import functools
import gzip
import hashlib
import http.client
import importlib.util
import io
import json
import os
import platform
import re
import shutil
import ssl
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

APP_DIR_NAME = "mimvox"


LOCKS = Path(__file__).with_name("locks")  # written by lock.py from a working runtime


def plain(path: Path) -> str:
    text = str(path)
    if text.startswith("\\\\?\\UNC\\"):
        return "\\\\" + text[8:]
    if text.startswith("\\\\?\\"):
        return text[4:]
    return text


def real(path: Path) -> Path:
    return _pathcheck().full(path)


def file_uri(path: Path) -> str:
    check = _pathcheck()
    try:
        return check.uri(path)
    except check.Refused as refused:
        raise SetupError(f"{path}: {check.said(refused.key, t)}", kind=_kind(refused)) from None


def put_on_path(folder: Path | str) -> None:
    """``folder`` first on PATH of this process; what is there already stays as it is."""
    check = _pathcheck()
    try:
        os.environ["PATH"] = check.env_list([folder], os.environ.get("PATH"))
    except check.Refused as refused:
        raise SetupError(f"{folder}: {check.said(refused.key, t)}", kind=_kind(refused)) from None


def file_args(flag: str, path: Path) -> list[str]:
    # uv before 0.13 cuts the path of -c or --excludes at its first space; a file URI has none (astral-sh/uv#12639)
    return [flag, file_uri(path)]


def constraint_args(path: Path) -> list[str]:
    return file_args("-c", path)


def lock_args(env: str) -> list[str]:
    """Every package of that environment at the version it was tested with."""
    return constraint_args(LOCKS / f"{env}.txt")


def canonical_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def lock_stamp(env: str) -> str:
    return hashlib.sha256((LOCKS / f"{env}.txt").read_bytes()).hexdigest()[:12]


def runtime_version() -> int:
    """The app reads the same file."""
    path = Path(__file__).with_name("runtime_version.txt")
    try:
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
        return int(next(line for line in lines if line and not line.startswith("#")))
    except (OSError, StopIteration, ValueError):
        return 1


DATA_ENV = "MIMVOX_DATA"
LOCATION_FILE = "location.toml"
UV_ENV = "MIMVOX_UV"
BIN_NAME = "mimvox"

# Pinned upstream revisions: bump deliberately.
APPLIO_COMMIT = "6d5d9511b7e719b1f613362bc767e841ad72fa72"
APPLIO_SOURCE = Path(__file__).absolute().parents[2] / "engine" / "vendor" / "applio"
TORCH_CUDA_INDEX = "https://download.pytorch.org/whl/cu128"
TORCH_ROCM_INDEX = "https://download.pytorch.org/whl/rocm7.2"
GPU_BACKENDS = ("cuda", "rocm", "xpu")
TORCH_XPU_INDEX = "https://download.pytorch.org/whl/xpu"
# Setups before this runtime version could not use AMD GPUs on Windows or Intel GPUs.
NEW_GPUS_VERSION = 7
TORCH_ROCM_WINDOWS_INDEX = "https://stable.repo.amd.com/rocm/whl-next/"
TORCH_ROCM_WINDOWS_BUILD = "rocm10.0.0"
TORCH_VERSION = "2.11.0"
DISPLAY_CLASS = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
ADAPTER_MEMORY = ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize")
REPORT_URL = "https://github.com/tarpetos/mimvox/issues"
AMD_PCI_VENDOR = "0x1002"
INTEL_PCI_VENDOR = "0x8086"
DRM = Path("/sys/class/drm")
LEVEL_ZERO = "libze_intel_gpu.so*"
LEVEL_ZERO_DIRS = ("/usr/lib/x86_64-linux-gnu", "/usr/lib64", "/usr/lib", "/usr/local/lib")
LEVEL_ZERO_PACKAGES = {
    "apt-get": "libze-intel-gpu1",
    "dnf": "intel-compute-runtime",
    "pacman": "intel-compute-runtime",
    "zypper": "libze_intel_gpu1",
}
# Integrated Radeon GPUs report a small VRAM carve-out; below this the card is not used.
AMD_MIN_VRAM_GB = 4.0
# PCI device ID -> gfx target of AMD's Windows wheels (torch[device-gfx...]): RDNA2, RDNA3, RDNA3.5 and RDNA4.
AMD_GFX = {
    **dict.fromkeys(
        ("73a0", "73a1", "73a2", "73a3", "73a5", "73a8", "73a9", "73ab", "73ac", "73ad", "73ae", "73af", "73bf"),
        "gfx1030",
    ),
    **dict.fromkeys(("73c0", "73c1", "73c3", "73da", "73db", "73dc", "73dd", "73de", "73df"), "gfx1031"),
    **dict.fromkeys(
        ("73e0", "73e1", "73e2", "73e3", "73e8", "73e9", "73ea", "73eb", "73ec", "73ed", "73ef", "73ff"), "gfx1032"
    ),
    "163f": "gfx1033",
    **dict.fromkeys(("7420", "7421", "7422", "7423", "7424", "743f"), "gfx1034"),
    **dict.fromkeys(("164d", "1681"), "gfx1035"),
    "164e": "gfx1036",
    **dict.fromkeys(("7448", "7449", "744a", "744b", "744c", "745e"), "gfx1100"),
    **dict.fromkeys(("7460", "7461", "7470", "747e"), "gfx1101"),
    **dict.fromkeys(("73f0", "7480", "7481", "7483", "7487", "7489", "748b", "7499", "749f"), "gfx1102"),
    **dict.fromkeys(("15bf", "15c8", "164f", "1900", "1901"), "gfx1103"),
    "150e": "gfx1150",
    "1586": "gfx1151",
    "1114": "gfx1152",
    "7590": "gfx1200",
    **dict.fromkeys(("7550", "7551"), "gfx1201"),
}
APPLIO_PYTHON = "3.12"
# Applio's Windows requirements, for every machine; onnxruntime takes onnxruntime-gpu's place without an NVIDIA GPU.
APPLIO_WINDOWS_CUDA = (
    "onnxruntime-gpu",
    "nvidia-cublas-cu12",
    "nvidia-cuda-runtime-cu12",
    "nvidia-cudnn-cu12",
    "nvidia-cufft-cu12",
)

# Files that prove a download finished (relative to the repo they belong to).
APPLIO_REQUIRED = (
    "rvc/models/predictors/rmvpe.pt",
    "rvc/models/embedders/contentvec/pytorch_model.bin",
    "rvc/models/embedders/contentvec/config.json",
    "rvc/models/pretraineds/hifi-gan/f0G40k.pth",
    "rvc/models/pretraineds/hifi-gan/f0D40k.pth",
)
# Windows only: Applio's `prerequisites --exe` puts these in the Applio folder; the engine uses them for every audio
# and video format (Linux and macOS use the system ffmpeg and ffprobe).
APPLIO_WINDOWS_REQUIRED = ("ffmpeg.exe", "ffprobe.exe")
APPLIO_MODELS_REPO = "IAHispano/Applio"
APPLIO_MODELS = (  # what its "prerequisites" command fetches: the folder in the repo, the one here, the files
    (
        "Resources/pretrained_v2",
        "rvc/models/pretraineds/hifi-gan",
        ("f0D32k.pth", "f0D40k.pth", "f0D48k.pth", "f0G32k.pth", "f0G40k.pth", "f0G48k.pth"),
    ),
    (
        "Resources/refinegan",
        "rvc/models/pretraineds/refinegan",
        ("f0D24k.pth", "f0G24k.pth", "f0D32k.pth", "f0G32k.pth"),
    ),
    ("Resources/predictors", "rvc/models/predictors", ("rmvpe.pt", "fcpe.pt", "swift.onnx")),
    ("Resources/embedders/contentvec", "rvc/models/embedders/contentvec", ("pytorch_model.bin", "config.json")),
)
OLD_MODEL_DIRS = ("nllb-200-distilled-600M", "nllb-200-distilled-1.3B", "demucs", "seed-vc")  # of 0.12 and older
OLD_CONVERTER_DIR = "seed-vc"  # <runtime>/seed-vc: the source of the voice converter of 0.12 and older
# The voice converter of Chatterbox (MIT) for voices that are not trained. It runs in the engine's environment; without
# their dependencies, because chatterbox-tts pins the packages of its whole speech model.
CONVERTER_NO_DEPS = (
    "chatterbox-tts==0.1.7",
    "s3tokenizer==0.3.0",
    "conformer==0.3.2",
    "diffusers==0.29.0",
    "omegaconf==2.4.0",
    "onnx==1.23.2",
    "ml-dtypes==0.7.0",
    "einops==0.8.0",
)
CONVERTER_FILE = "s3gen.pt"  # in Chatterbox's model folder: both modules use it
CONVERTER_STAMP = ".mimvox-converter-ok"  # beside it: the engine uses the converter only once it is there
# HolosTTS (MIT): Ukrainian with exact word stress, in its own venv because its ukrainian-word-stress fork has the
# package name of the lang-uk one the engine venv uses for OmniVoice's stress hints.
HOLOS_DIR = "holos"  # <runtime>/holos/.venv and <runtime>/models/holos
HOLOS_PYTHON = "3.14"
HOLOS_PACKAGES = (
    "holos-tts==0.4",
    "stanza==1.15.1",
    "transformers==5.23.0",
    "huggingface-hub==2.4.0",
    "marisa-trie==1.4.1",
    "librosa==0.11.0",
    "soundfile==0.14.0",
    "numpy==2.4.6",
    "scipy==1.17.1",
    "num2words==0.5.14",
    # archives at pinned commits, not git: setup works without git (and its certificate setup)
    "ipa-uk @ https://github.com/patriotyk/ipa-uk/archive/3faf05ec50fd4880965b6c76f8e479a4f82117f5.zip",
    (
        "ukrainian-accentor @ https://github.com/egorsmkv/ukrainian-accentor/archive/"
        "3dff5ecd2ac91e879086c0e2a7f1ce079603c9f1.zip"
    ),
)
# --no-deps: its metadata asks for ukrainian-accentor from git (installed above from the same commit's archive).
HOLOS_NO_DEPS = (
    (
        "ukrainian-word-stress @ https://github.com/patriotyk/ukrainian-word-stress/archive/"
        "d5b37ea0abe9711930d9c3b0b13edec5a0675512.zip"
    ),
)
HOLOS_REPO = "patriotyk/HolosTTS"
HOLOS_REVISION = "main"
HOLOS_FILES = ("holos.pt", "voice_encoder.pt", "voices.pt")
HOLOS_STANZA = "stanza"  # <runtime>/models/holos/stanza: STANZA_RESOURCES_DIR of the worker
HOLOS_STANZA_PROCESSORS = "tokenize,pos,mwt"
HOLOS_STANZA_REPO = "stanfordnlp/stanza-uk"
HOLOS_STANZA_FILES = (  # what stanza.download fetches for these processors
    "models/tokenize/iu_nocharlm.pt",
    "models/mwt/iu.pt",
    "models/pos/iu_charlm.pt",
    "models/pretrain/conll17.pt",
    "models/forward_charlm/conll17.pt",
    "models/backward_charlm/conll17.pt",
)
HOLOS_STAMP = ".mimvox-setup-ok"  # in <runtime>/models/holos: the engine uses HolosTTS only once it is there
QWEN_FILES = (
    "config.json",
    "generation_config.json",
    "merges.txt",
    "model.safetensors",
    "preprocessor_config.json",
    "tokenizer_config.json",
    "vocab.json",
)
# Chatterbox's watermarker imports pkg_resources, which setuptools 82 drops.
CLONE_MODELS = {
    "voxcpm": {
        "label": "VoxCPM2",
        "packages": ("voxcpm==2.0.3", "transformers==5.24.1", "huggingface-hub==2.5.0", "num2words==0.5.14"),
        "repo": "openbmb/VoxCPM2",
        "revision": "7936080b41163874f38610f46f438e2c0757f9fd",
        "files": (),
        "required": ("model.safetensors", "audiovae.pth", "config.json"),
    },
    "chatterbox": {
        "label": "Chatterbox",
        "packages": ("chatterbox-tts==0.1.7", "num2words==0.5.14", "setuptools==81.0.0"),
        "repo": "ResembleAI/chatterbox",
        "revision": "5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18",
        "files": (
            "ve.pt",
            "t3_mtl23ls_v2.safetensors",
            "s3gen.pt",
            "grapheme_mtl_merged_expanded_v1.json",
            "conds.pt",
            "Cangjie5_TC.json",
        ),
        "required": ("t3_mtl23ls_v2.safetensors", "s3gen.pt", "ve.pt", "conds.pt"),
        "after": "from spacy_pkuseg import pkuseg; pkuseg()",
        "after_url": "https://github.com/explosion/spacy-pkuseg/releases/download/v0.0.26/spacy_ontonotes.zip",
    },
    "zonos": {
        "label": "ZONOS3-Mini",
        "packages": (
            "transformers==5.24.1",
            "huggingface-hub==2.5.0",
            "numpy==2.4.6",
            "soundfile==0.14.0",
            "num2words==0.5.14",
        ),
        "repo": "Zyphra/ZONOS3-Mini-hf",
        "revision": "e39d30df560125d9c434acd5cb0e83e4c2d64e0d",
        "files": (
            "model.safetensors",
            "config.json",
            "modeling_zonos3.py",
            "configuration_zonos3.py",
            "tokenizer.json",
            "tokenizer_config.json",
            "special_tokens_map.json",
            "NOTICE",
            "licenses/*",
        ),
        "required": ("model.safetensors", "modeling_zonos3.py", "config.json"),
    },
    "dots": {
        "label": "dots.tts",
        "packages": (
            "transformers==5.24.1",
            "huggingface-hub==2.5.0",
            "numpy==2.4.6",
            "soundfile==0.14.0",
            "num2words==0.5.14",
            "einops",
            "langcodes[data]",
            "librosa==0.11.0",
            "loguru",
            "pydantic",
            "PyYAML",
            "torchdiffeq",
            "tqdm",
        ),
        # Its metadata also asks for its web page (Gradio) and text tools without Python 3.14 builds.
        "no_deps": ("dots.tts==0.3.1",),
        "repo": "dots-studio/dots.tts-mf-1step",
        "revision": "4e872aa8f47ee67887468e7494e36aad30908b1e",
        "files": (),
        "required": (
            "model.safetensors",
            "vocoder.safetensors",
            "speaker_encoder.safetensors",
            "latent_stats.pt",
            "config.json",
        ),
    },
    "qwen": {
        "label": "Qwen3-TTS",
        "packages": (
            "transformers==4.57.3",
            "accelerate==1.12.0",
            "huggingface-hub==0.36.2",
            "numpy==2.4.6",
            "soundfile==0.14.0",
            "num2words==0.5.14",
            "einops",
            "librosa==0.11.0",
        ),
        # Its metadata also asks for its web page (Gradio) and for what only its older codec uses.
        "no_deps": ("qwen-tts==0.1.1",),
        "repo": "Qwen/Qwen3-TTS-12Hz-1.7B-Base",
        "revision": "fd4b254389122332181a7c3db7f27e918eec64e3",
        "files": (
            *QWEN_FILES,
            "speech_tokenizer/config.json",
            "speech_tokenizer/configuration.json",
            "speech_tokenizer/model.safetensors",
            "speech_tokenizer/preprocessor_config.json",
        ),
        # The weights that make a voice from a description; they use the same codec.
        "also": {
            "repo": "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
            "revision": "5ecdb67327fd37bb2e042aab12ff7391903235d3",
            "files": QWEN_FILES,
            "folder": "design",
        },
        "required": (
            "model.safetensors",
            "config.json",
            "speech_tokenizer/model.safetensors",
            "design/model.safetensors",
            "design/config.json",
        ),
    },
}
CLONE_STAMP = ".mimvox-setup-ok"

WHISPER_MODEL = "turbo"
# The checkpoint openai-whisper downloads for "turbo" (whisper._MODELS; the SHA-256 is part of the URL). Fetched by
# setup directly: importing whisper only to download it loaded torch and numba (LLVM) for nothing.
WHISPER_FILE = "large-v3-turbo.pt"
WHISPER_SHA256 = "aff26ae408abcba5fbf8813c21e62b0941638c5f6eebfb145be0c9839262a19a"
WHISPER_URL = f"https://openaipublic.azureedge.net/main/whisper/models/{WHISPER_SHA256}/{WHISPER_FILE}"
# Kimberley Jensen's Mel-Band RoFormer (MIT) splits voice and music.
ROFORMER_DIR = "mel-band-roformer"
ROFORMER_URL = "https://huggingface.co/KimberleyJSN/melbandroformer/resolve/ac9b0614ab3cd7f77219e18ba494dfd93956c348/{}"
ROFORMER = ("MelBandRoformer.ckpt", 913_106_900, "87201f4d31afb5bc79993230fc49446918425574db48c01c405e44f365c7559e")
# Omnilingual ASR (Meta, Apache-2.0), the 1B CTC model: writes down the languages Whisper gets wrong.
OMNIASR_DIR = "omniasr"
OMNIASR_URL = "https://huggingface.co/hf-audio/omniasr-ctc-1b-v2/resolve/9e5b822cfca5bdbb03d8a0d42ff736189e15f5b2/{}"
OMNIASR_FILES = (
    ("config.json", 1_073, "b18148c6a926b2c4b2841eb88c732a8e36af94a832d21ee4025fcea92f5b1227"),
    ("generation_config.json", 200, "a8611bc29e775ff76a386561dbca93a109942a0af892b3f5ef3e34177631530b"),
    ("processor_config.json", 298, "a10989ad59cb43856bea75bdbee9aa5b35767bfc5c71c51bca3e312a517403c4"),
    ("tokenizer.json", 453_320, "ad1af93a20c047647cbbaeaee9194571785287aa020b92cc4bf73a2c2906d41b"),
    ("tokenizer_config.json", 377, "bef82574b666d6d3ad0d28f7047e72bb8f6fa3e05c99b2e67ac03ddc80656d44"),
    ("model.safetensors", 3_902_801_784, "0e01db42fe37ee6fc60b69652e0c92433ce94b79009a2bf98735f783f3bab897"),
)
# fastText's language identification model: Design warns when the text is in another language than the one picked.
LID_URL = "https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.ftz"
LID_SHA256 = "8f3472cfe8738a7b6099e8e999c3cbfae0dcd15696aac7d7738a8039db603e83"
LID_DIR, LID_FILE = "lid", "lid.176.ftz"
# DPDFNet2 (Ceva, Apache-2.0, based on DeepFilterNet) removes background noise from recordings on the CPU.
DPDFNET_DIR = "dpdfnet"
DPDFNET_URL = "https://huggingface.co/Ceva-IP/DPDFNet/resolve/dd6818d00f50c836fed43a6243ebe49116de5964/onnx/{}"
DPDFNET = ("dpdfnet2_48khz_hr.onnx", 10_493_337, "7f0575a5cec0ba4ffd8f8bd657e06d007e4ccdd955d76faab922b9d3291dc14b")
# "Better noise removal" (optional): Inworld Voice Isolator v1. A CPU gets the realtime checkpoint: the offline one took
# 111 s there for 17 s of speech, the realtime one 24 s for 8.8 s.
ISOLATOR_DIR = "voice-isolator"
ISOLATOR_URL = "https://huggingface.co/inworld/voice-isolator/resolve/9b0285b3fe8403aa8e2f1dbb2165a80a4294c970/{}"
ISOLATOR_REALTIME = "denoiser_realtime.safetensors"  # the CPU checkpoint of older setups, removed
ISOLATOR_GPU = ("denoiser.safetensors", 256_260_128, "647335a6aeb4dc706b895532c209d51e0e84a4849d17b339f00d4392a050ae53")
# llama.cpp's prebuilt llama-server (MIT) for translation and Character voices: (archive, its SHA-256) per platform, GPU
# and architecture; the CUDA builds use the CUDA runtime and cuBLAS that come with the engine's torch.
LLAMA_RELEASE = "b12818"
LLAMA_URL = "https://github.com/ggml-org/llama.cpp/releases/download/{release}/{name}"
LLAMA_BUILDS = {
    ("linux", "x64", "cuda"): (
        "llama-b12818-bin-ubuntu-cuda-12.8-x64.tar.gz",
        "15357a570be29f2698d6d0a1e4e0a891f50adf7eb67a81b12b6ea1159ebdabf8",
    ),
    ("linux", "x64", "vulkan"): (
        "llama-b12818-bin-ubuntu-vulkan-x64.tar.gz",
        "d9eb24826e4fd20ca3ca22feb2087faae21184606fd595602ca8704510b78317",
    ),
    ("linux", "arm64", "vulkan"): (
        "llama-b12818-bin-ubuntu-vulkan-arm64.tar.gz",
        "e007a8c3fd71f8da5f7cfc654094460e581b59a813b86bc5e6b81b5586ef441e",
    ),
    ("windows", "x64", "cuda"): (
        "llama-b12818-bin-win-cuda-12.4-x64.zip",
        "3966a614a31b695c13f80649b393e32e0f5b65e5a3d57a58be2afa1f9ddd8265",
    ),
    ("windows", "x64", "vulkan"): (
        "llama-b12818-bin-win-vulkan-x64.zip",
        "b4ae261e98b2d74a2fa2167175d5f5441a3219fb2592228d207223cb5e961982",
    ),
    ("windows", "arm64", "vulkan"): (
        "llama-b12818-bin-win-vulkan-arm64.zip",
        "225bd3d1611fa55842c146d11923a1cc55bab17a587673eac8bdfe1c4c554bc9",
    ),
    ("macos", "arm64", "metal"): (
        "llama-b12818-bin-macos-arm64.tar.gz",
        "b05fc72e0ed39d343f7e955d3fc67087ea56e161dc0cfb462f5f0163af372234",
    ),
    ("macos", "x64", "metal"): (
        "llama-b12818-bin-macos-x64.tar.gz",
        "fb387c67db69f9b40ff920a54353f235b8c112744a662350a3f129940dfaf85a",
    ),
}
LLAMA_DIR = "llama"  # <runtime>/llama, also in engine/src/mimvox_engine/llama.py
LLAMA_STAMP = ".mimvox-llama"
LLAMA_COMPONENTS = ("translation", "better_translation", "cast")
# Hy-MT3 (Apache-2.0), Q4_K_M, in <runtime>/models/hy-mt3: component -> (repository, revision, file, size, SHA-256); the
# files are also in engine/src/mimvox_engine/translator.py.
HYMT_DIR = "hy-mt3"
HYMT = {
    "translation": (
        "tencent/Hy-MT3-1.8B-GGUF",
        "02969629feae5b30a9c084179517a5de188f8862",
        "Hy-MT3-1.8B-Q4_K_M.gguf",
        1_348_432_160,
        "bae6e591103654ff43ef0de7d1492f6e6df1f955505f6bb2cc52e86fc399a942",
    ),
    "better_translation": (
        "tencent/Hy-MT3-7B-GGUF",
        "4447cb3fa166b0a9b7219fe942a7fa979ac46423",
        "Hy-MT3-7B-Q4_K_M.gguf",
        5_145_531_232,
        "e08a5098918c6615e1a84fbe714637237bfdc832e17761bdde4bb65878eb17c9",
    ),
}
# Gemma 4 12B instruct (Apache-2.0), Q4_K_M: who speaks each line of a book (engine cast.py).
CAST_REPO = "unsloth/gemma-4-12b-it-GGUF"
CAST_REVISION = "fc034cfff751157913579611efad8462ac1be606"
CAST_FILE = "gemma-4-12b-it-Q4_K_M.gguf"
CAST_SIZE = 7_121_861_440
CAST_SHA256 = "0a270ec9fe6b34f4a0d33992b6135117b484ebc4766ab76b51d4ae8c457e4c42"
CAST_DIR = "llm"
CAST_OLD_DIR = "lyrics"  # where the dropped Sing feature kept the same file
ENGINE_DIR = "engine"
UV_PYTHON_DIR = "python"  # <runtime>/python, also in move_runtime.fix_venv_paths and crates/desktop/src/ui/setuprun.rs
ENGINE_PYTHON = "3.14"
PIN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*==[^\s;@]+$")  # a `uv pip freeze` line of a registry package
ENGINE_TORCH = ("torch==2.11.0", "torchaudio==2.11.0")
# pypdf (BSD-3-Clause, pure Python): PDF books; every other book format is read with the standard library.
ENGINE_PACKAGES = (
    "omnivoice==0.2.1",
    "transformers==5.24.1",
    "huggingface-hub==2.5.0",
    "openai-whisper==20250625",
    "num2words==0.5.14",
    "sentencepiece",
    "g2p_en==2.1.0",
    "soundfile",
    "librosa",
    "scipy",
    "numpy",
    "marisa-trie==1.4.1",
    "pypdf==6.21.4",
    "setuptools==81.0.0",  # torch imports it and refuses 82
    "inworld-voice-isolation==1.0.0",
)
ONNXRUNTIME = "onnxruntime==1.32.0"  # DPDFNet2
TORCH_PROBE = (
    "import json, torch\n"
    "cuda = torch.cuda.is_available()\n"
    "xpu = bool(getattr(torch, 'xpu', None) and torch.xpu.is_available())\n"
    "mps = bool(getattr(torch.backends, 'mps', None) and torch.backends.mps.is_available())\n"
    "gpu = torch.cuda if cuda else torch.xpu if xpu else None\n"
    "name = gpu.get_device_name(0) if gpu else ''\n"
    "memory = gpu.get_device_properties(0).total_memory / 2**30 if gpu else 0.0\n"
    "hip = bool(getattr(torch.version, 'hip', None))\n"
    "print(json.dumps({'torch': torch.__version__, 'cuda': cuda, 'xpu': xpu, 'mps': mps, 'name': name,\n"
    "                  'memory_gb': memory, 'hip': hip}))\n"
)


def onnx_runs() -> bool:
    """DPDFNet2 is left out on macOS 13: onnxruntime has no build for Python 3.14 there."""
    return sys.platform != "darwin" or int(platform.mac_ver()[0].split(".")[0] or 0) >= 14


def engine_packages() -> tuple[str, ...]:
    return (*ENGINE_PACKAGES, ONNXRUNTIME) if onnx_runs() else ENGINE_PACKAGES


# --no-deps: its Stanza dependency (and the ~500 MB of models Stanza downloads) is only needed for the context mode,
# which is not used; the dictionary-only mode works offline.
ENGINE_NO_DEPS = ("ukrainian-word-stress==2.1.0",)
NLTK_DIR = "nltk_data"  # in the engine venv
# g2p_en's import looks for the first two (else downloads them); NLTK 3.9+ tags with the third.
NLTK_PACKAGES = (
    ("corpora", "cmudict"),
    ("taggers", "averaged_perceptron_tagger"),
    ("taggers", "averaged_perceptron_tagger_eng"),
)
OMNIVOICE_REPO = "k2-fsa/OmniVoice"
OMNIVOICE_REVISION = "3fc979d1cd72492cd679c5ac2611e0d7ac047ba1"
OMNIVOICE_DIR = "omnivoice"  # <runtime>/models/omnivoice
OMNIVOICE_REQUIRED = (
    "config.json",
    "model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
    "audio_tokenizer/config.json",
    "audio_tokenizer/model.safetensors",
    "audio_tokenizer/preprocessor_config.json",
)

MIN_RUST = (1, 97)
# The deepest files under the data folder (venv packages, uv's cache) are about 175 characters below it, and Windows
# without long paths allows 260 in all.
LONG_DATA_DIR = 80
LEGACY_INDEXTTS_DIR = "index-tts"  # the IndexTTS-2.5 runtime of earlier versions (about 19 GB), no longer used
# "speech" is always installed; the rest are chosen in the app (or --components / --add) and recorded in runtime.toml.
# The same list is in crates/desktop/src/ui/setuprun.rs.
COMPONENTS = (
    "speech",
    "omnivoice",
    "training",  # Applio/RVC: Train, voice match for trained voices, Redub's Convert voice
    "translation",  # Hy-MT3 1.8B and llama.cpp: Edit's Translate & dub
    "better_translation",  # Hy-MT3 7B
    "native_accent",  # Chatterbox's voice converter: the native accent of voices that are not trained
    "music_removal",  # Mel-Band RoFormer: background music out of media files
    "omniasr",  # Omnilingual ASR: speech recognition where Whisper gets the language wrong
    "better_noise_removal",  # Inworld Voice Isolator: cleaner takes than DPDFNet2, slow without a GPU
    "ukrainian",  # HolosTTS: Ukrainian with exact word stress
    "voxcpm",
    "chatterbox",
    "zonos",
    "dots",
    "qwen",
    "cast",  # Gemma 4 12B and llama.cpp: Book mode reads each character's lines in a man's or woman's voice
)
SPEECH_MODELS = ("omnivoice", "voxcpm", "chatterbox", "zonos", "dots", "qwen")
STEP_COMPONENTS = {
    "applio_source": "training",
    "engine_env": "speech",
    "omnivoice": "omnivoice",
    "whisper": "speech",
    "denoise": "speech",
    "better_denoise": "better_noise_removal",
    "translation": "translation",
    "better_translation": "better_translation",
    "separation": "music_removal",
    "omniasr": "omniasr",
    "cast_model": "cast",
    "zero_shot_vc": "native_accent",
    "holos_env": "ukrainian",
    "holos_models": "ukrainian",
    "applio_env": "training",
    "applio_models": "training",
    **{f"{name}_{part}": name for name in CLONE_MODELS for part in ("env", "models")},
}
# They write only into <runtime>/models, so what other programs write to the drive does not move their bar.
MODEL_STEPS = {
    "omnivoice",
    "whisper",
    "denoise",
    "better_denoise",
    "separation",
    "omniasr",
    "translation",
    "better_translation",
    "cast_model",
    "holos_models",
    *(f"{name}_models" for name in CLONE_MODELS),
}
# Portable ffmpeg for Linux, and for Windows when Applio (which brings one) is not installed. The last build of a month
# stays for two years (this one until November 2028); the "latest" one is gone while it is made again.
FFMPEG_URL = (
    "https://github.com/BtbN/FFmpeg-Builds/releases/download/autobuild-2026-11-30-12-45/"
    "ffmpeg-n9.1-7-gb19b76de55-{}-gpl-9.1.{}"
)
FFMPEG_SHA256 = {
    "linux64": "1baa4ab43583a6c9882e7c7e61ed3bf16f8f09254c9a4265d616c30fe1fdf173",
    "linuxarm64": "4d1269102e02fc809d6564c8c914b955e8210c7cda4a0ae6abaa8601a6388c0f",
    "win64": "9eed0a1d7afe36f2ecb44c03104a545c62ef87cc017f7d862ea18bffe0204a14",
    "winarm64": "aacf1a4bb73a3da118361d0a7e02dc9a3ebbd805b9218994b1a1cfad2579b73f",
}
FFMPEG_MAC_URL = "https://ffmpeg.martin-riedl.de/download/macos/{}/{}.zip"
FFMPEG_MAC = {  # arch -> (build, SHA-256 of each archive)
    "arm64": (
        "arm64/1795207104_9.1",
        {
            "ffmpeg": "1f66e9a690a7f1c9e60b012379f8869c11818d1797f45b21dbb2f2564ba61ae1",
            "ffprobe": "6ef2df5f575042923a28537ab37adf936f28bf3e7b85de23a1447ed447ec1dbd",
        },
    ),
    "x86_64": (
        "amd64/1795212433_9.1",
        {
            "ffmpeg": "35b3d82cccc2c1d644d49d15f5e57eb913a08ef68f798042c90eecec62c51f1e",
            "ffprobe": "41ca7b7cba7992e33f1da3f1bf54db8ec103a4d387b1bfac3162062e8b1074ad",
        },
    ),
}
UV_HTTP_TIMEOUT = "600"
UV_HTTP_RETRIES = "5"


# Linux packages: a C/C++ toolchain and the libraries Rune (wgpu, winit, cpal, fontconfig) builds and runs against,
# plus ffmpeg and libsndfile for the Python side. Keys are the package managers' names.
LINUX_PACKAGES = {
    "apt-get": [
        "build-essential",
        "pkg-config",
        "curl",
        "ca-certificates",
        "ffmpeg",
        "libsndfile1",
        "libasound2-dev",
        "libxkbcommon-dev",
        "libxkbcommon-x11-0",
        "libwayland-dev",
        "libx11-dev",
        "libfontconfig1-dev",
        "libvulkan1",
        "mesa-vulkan-drivers",
        "libportaudio2",
    ],
    "dnf": [
        "gcc",
        "gcc-c++",
        "make",
        "pkgconf-pkg-config",
        "curl",
        "ffmpeg-free",
        "libsndfile",
        "alsa-lib-devel",
        "libxkbcommon-devel",
        "libxkbcommon-x11",
        "wayland-devel",
        "libX11-devel",
        "fontconfig-devel",
        "vulkan-loader",
        "mesa-vulkan-drivers",
        "portaudio",
    ],
    "pacman": [
        "base-devel",
        "pkgconf",
        "curl",
        "ffmpeg",
        "libsndfile",
        "alsa-lib",
        "libxkbcommon",
        "libxkbcommon-x11",
        "wayland",
        "libx11",
        "fontconfig",
        "vulkan-icd-loader",
        "vulkan-mesa-layers",
        "portaudio",
    ],
    "zypper": [
        "gcc",
        "gcc-c++",
        "make",
        "pkg-config",
        "curl",
        "ffmpeg",
        "libsndfile1",
        "alsa-devel",
        "libxkbcommon-devel",
        "libxkbcommon-x11-0",
        "wayland-devel",
        "libX11-devel",
        "fontconfig-devel",
        "libvulkan1",
        "portaudio",
    ],
}
LINUX_INSTALL = {
    "apt-get": ["apt-get", "install", "-y"],
    "dnf": ["dnf", "install", "-y"],
    "pacman": ["pacman", "-S", "--needed", "--noconfirm"],
    "zypper": ["zypper", "--non-interactive", "install"],
}
WINGET = ["winget", "install", "--exact", "--accept-source-agreements", "--accept-package-agreements", "--id"]
WINGET_BUILD_TOOLS = "Microsoft.VisualStudio.2022.BuildTools"
BUILD_TOOLS_OVERRIDE = "--quiet --wait --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
VC_COMPONENT = "Microsoft.VisualStudio.Component.VC.Tools.x86.x64"
XCODE_WAIT_SECONDS = 30 * 60
XCODE_POLL_SECONDS = 10


class SetupError(RuntimeError):
    """A step could not complete; the message is the one line the user sees."""

    def __init__(self, message: str, kind: str | None = None) -> None:
        super().__init__(message)
        self.kind = kind


def failure_kind(error: BaseException, free_gb: float) -> str:
    """What the app says about a failed step (the message itself goes to the log): ``server``, ``disk``, ``busy``,
    ``incomplete`` or ``other``."""
    chain: list[BaseException] = []
    cause: BaseException | None = error
    while cause is not None and cause not in chain:
        chain.append(cause)
        cause = cause.__cause__ or cause.__context__
    if free_gb < LOW_DISK_GB or any(isinstance(e, OSError) and e.errno == errno.ENOSPC for e in chain):
        return "disk"
    for e in chain:
        if isinstance(e, SetupError) and e.kind:
            return e.kind
        if isinstance(e, urllib.error.HTTPError):
            return "server" if e.code >= 500 or e.code in (408, 429) else "other"
        if isinstance(e, ssl.SSLCertVerificationError) or (
            isinstance(e, urllib.error.URLError) and isinstance(e.reason, ssl.SSLCertVerificationError)
        ):
            return "other"
        if isinstance(e, (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError)):
            return "server"
        if isinstance(e, PermissionError) or (
            isinstance(e, OSError)
            and (e.errno in (errno.EACCES, errno.EBUSY, errno.ETXTBSY, errno.EROFS) or getattr(e, "winerror", 0) == 32)
        ):
            return "busy"
    return "other"


# Run by the app (--gui): progress goes out as "@@mimvox {json}" lines next to the readable ones (see event()).
GUI = False


def say(line: str) -> None:
    print(f"[setup] {line}", flush=True)


def event(**fields: object) -> None:
    """Only with --gui: ``plan`` (the steps that will run), ``step`` (one starts, succeeds or fails), ``progress``
    (how far the running step is) and ``done``."""
    if GUI:
        print("@@mimvox " + json.dumps(fields), flush=True)


def folder_bytes(folder: Path) -> int:
    total = 0
    for root, _dirs, files in folder.walk():
        for name in files:
            with contextlib.suppress(OSError):
                total += (root / name).stat().st_size
    return total


class StepMeter:
    """Sends ``progress`` events for a running step from how much the data drive, or ``own`` (the only folder the step
    writes to), filled against the step's size."""

    current: StepMeter | None = None

    def __init__(self, folder: Path, step: str, gb: float, own: Path | None = None) -> None:
        self.folder, self.step, self.expected, self.own = folder, step, max(gb, 0.05) * 1e9, own
        self.start = self._used()
        self.peak = 0.0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._watch, daemon=True)
        StepMeter.current = self
        self._thread.start()

    def expect(self, remaining_bytes: int) -> None:
        """The step's size is what it wrote so far plus ``remaining_bytes`` still to download."""
        self.expected = max(self.written_gb() * 1e9 + remaining_bytes, 0.05e9)
        event(event="size", id=self.step, gb=round(self.expected / 1e9, 3))

    def _used(self) -> int:
        if self.own is not None:
            return folder_bytes(self.own) if self.own.is_dir() else 0
        folder = self.folder
        while not folder.exists() and folder != folder.parent:
            folder = folder.parent
        try:
            return shutil.disk_usage(folder).used
        except OSError:
            return 0

    def written_gb(self) -> float:
        """The most the step had on the drive at once: a download converted and deleted still counts."""
        self.peak = max(self.peak, max(0, self._used() - self.start) / 1e9)
        return self.peak

    def _watch(self) -> None:
        sent = sent_gb = 0.0
        while not self._stop.wait(1.0):
            gb = self.written_gb()
            done = min(gb * 1e9 / self.expected, 0.97)
            if done - sent >= 0.005 or gb - sent_gb >= 0.02:
                sent, sent_gb = done, gb
                event(event="progress", id=self.step, done=round(done, 3), gb=round(gb, 3))

    def stop(self) -> float:
        self._stop.set()
        self._thread.join()
        if StepMeter.current is self:
            StepMeter.current = None
        return self.written_gb()


def expect_download(remaining_bytes: int | None) -> None:
    if remaining_bytes is not None and StepMeter.current is not None:
        StepMeter.current.expect(remaining_bytes)


# Seconds to wait before the second, third and fourth attempt of a download.
RETRY_WAITS = (2.0, 8.0, 30.0)
RETRY_AFTER_MAX = 300.0
NETWORK_ERRORS = (OSError, http.client.HTTPException)
LOW_DISK_GB = 1.0  # less free than this after a failed step: the disk ran full
NETWORK_FAILURE = re.compile(
    r"could not resolve host|temporary failure in name resolution|name or service not known|nodename nor servname"
    r"|getaddrinfo failed|no such host is known|network is unreachable|connection (reset|refused|aborted|closed)"
    r"|connectionreseterror|connectionrefusederror|connecterror|readerror|readtimeout|connecttimeout|timed ?out"
    r"|early eof|rpc failed|unexpected disconnect|remote end hung up|empty reply from server|transfer closed"
    r"|http/2 stream|ssl_read|ssl_error_syscall|gnutls recv error|schannel: failed|failed to connect"
    r"|returned error: (5\d\d|408|429)|\b(5\d\d|408|429) (server|client) error|server error '5|too many requests"
    r"|bad gateway|service unavailable|gateway time-?out|internal server error|incompleteread|chunkedencodingerror"
    r"|remoteprotocolerror|server disconnected|peer closed connection",
    re.IGNORECASE,
)
PERMANENT_FAILURE = re.compile(
    r"\b40[134] (client error|forbidden|not found|unauthorized)|returned error: 40[134]|http error 40[134]"
    r"|client error '40[134]|repositorynotfounderror|gatedrepoerror|revisionnotfounderror|entrynotfounderror"
    r"|not our ref|couldn't find remote ref|authentication failed|repository not found|no module named",
    re.IGNORECASE,
)


def retry_after(value: str | None) -> float | None:
    """A Retry-After header (seconds or an HTTP date) in seconds, at most ``RETRY_AFTER_MAX``."""
    if not value:
        return None
    value = value.strip()
    if value.isdigit():
        seconds = float(value)
    else:
        try:
            when = email.utils.parsedate_to_datetime(value)
        except (TypeError, ValueError):
            return None
        if when.tzinfo is None:
            when = when.replace(tzinfo=UTC)
        seconds = (when - datetime.now(UTC)).total_seconds()
    return min(max(seconds, 0.0), RETRY_AFTER_MAX)


def retry_wait(error: BaseException, attempt: int) -> float | None:
    """How long to wait before trying again after ``error``; ``None`` when trying again cannot help."""
    if isinstance(error, urllib.error.HTTPError):
        if error.code not in (408, 429) and error.code < 500:
            return None
        after = retry_after(error.headers.get("Retry-After") if error.headers else None)
        return RETRY_WAITS[attempt] if after is None else after
    if isinstance(error, ssl.SSLCertVerificationError) or (
        isinstance(error, urllib.error.URLError) and isinstance(error.reason, ssl.SSLCertVerificationError)
    ):
        return None
    if isinstance(
        error, (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError, ssl.SSLError)
    ):
        return RETRY_WAITS[attempt]
    return None


def with_retries[T](label: str, action: Callable[[], T]) -> T:
    """``action`` again after a temporary network failure, up to ``len(RETRY_WAITS)`` more times."""
    attempt = 0
    while True:
        try:
            return action()
        except NETWORK_ERRORS as error:
            wait = retry_wait(error, attempt) if attempt < len(RETRY_WAITS) else None
            if wait is None:
                raise
            attempt += 1
            say(f"{label}: {error}; trying again in {wait:.0f} s (attempt {attempt + 1} of {len(RETRY_WAITS) + 1})...")
            time.sleep(wait)


def check_complete(response: http.client.HTTPResponse, received: int) -> None:
    """A body cut short is an error: urllib returns it as if it were complete."""
    expected = int(response.headers.get("Content-Length") or 0)
    if expected and received < expected:
        raise http.client.IncompleteRead(b"", expected - received)


def network_failure(output: str) -> bool:
    """Whether a download command's output ends in an error that trying again can fix."""
    return not PERMANENT_FAILURE.search(output) and bool(NETWORK_FAILURE.search(output))


def hf_sizes(repo: str, revision: str = "main") -> dict[str, int] | None:
    """Every file of a Hugging Face repository; ``None`` when the Hub cannot be asked."""
    endpoint = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
    url = f"{endpoint}/api/models/{repo}/tree/{urllib.parse.quote(revision, safe='')}?recursive=true"

    def ask() -> object:
        with urllib.request.urlopen(url, timeout=15) as response:
            return json.load(response)

    try:
        listing = with_retries(f"Size of {repo}", ask)
    except (*NETWORK_ERRORS, ValueError):
        return None
    if not isinstance(listing, list):
        return None
    return {
        e["path"]: int((e.get("lfs") or {}).get("size") or e.get("size") or 0)
        for e in listing
        if isinstance(e, dict) and e.get("type") == "file" and "path" in e
    }


def hf_bytes(repo: str, target: Path, files: Sequence[str] = (), revision: str = "main") -> int | None:
    """What a Hugging Face download still has to fetch into ``target`` (``files`` empty: the whole repo)."""
    sizes = hf_sizes(repo, revision)
    if sizes is None:
        return None
    wanted = [p for p in sizes if not files or p in files]
    return sum(sizes[p] for p in wanted if not ((target / p).is_file() and (target / p).stat().st_size == sizes[p]))


def clone_downloads(spec: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [spec, spec["also"]] if spec.get("also") else [spec]


def total(sizes: Iterable[int | None]) -> int | None:
    """``None`` when one of them is not known."""
    known = list(sizes)
    return None if None in known else sum(size or 0 for size in known)


class RemoteFile(io.RawIOBase):
    """A file on a server, read in ranges: ``zipfile`` lists a wheel without downloading it."""

    TAIL = 128 * 1024
    CONNECTIONS = threading.BoundedSemaphore(16)

    def __init__(self, url: str) -> None:
        self.url, self.at = url, 0
        try:
            self.size, self.tail = self._get(f"bytes=-{self.TAIL}")
        except urllib.error.HTTPError as e:
            if e.code != 416:  # PyPI refuses a range longer than the file
                raise
            self.size, self.tail = self._get("bytes=0-")

    def _get(self, span: str) -> tuple[int, bytes]:
        request = urllib.request.Request(self.url, headers={"User-Agent": "mimvox-setup", "Range": span})

        def ask() -> tuple[int, bytes]:
            with self.CONNECTIONS, urllib.request.urlopen(request, timeout=15) as response:
                if response.status != 206:
                    raise LookupError(f"{self.url}: no ranges")
                return int(response.headers["Content-Range"].rsplit("/", 1)[1]), response.read()

        return with_retries(f"Size of {self.url.rsplit('/', 1)[1]}", ask)

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.at

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        self.at = offset + (0, self.at, self.size)[whence]
        return self.at

    def read(self, size: int = -1) -> bytes:
        start, end = self.at, self.size if size < 0 else min(self.size, self.at + size)
        self.at = max(start, end)
        if end <= start:
            return b""
        cached = self.size - len(self.tail)
        return self.tail[start - cached : end - cached] if start >= cached else self._get(f"bytes={start}-{end - 1}")[1]


@functools.cache
def wheel_bytes(url: str) -> tuple[int, int]:
    """What a wheel takes on the drive in 4 KB blocks, and about what its compiled ``.py`` files add."""
    with zipfile.ZipFile(RemoteFile(url)) as wheel:
        files = [(info.filename, -(-info.file_size // 4096) * 4096) for info in wheel.infolist()]
    return sum(size for _, size in files), sum(size for name, size in files if name.endswith(".py"))


def url_bytes(url: str) -> int | None:
    def ask() -> int | None:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=15) as response:
            return int(response.headers.get("Content-Length") or 0) or None

    try:
        return with_retries(f"Size of {url}", ask)
    except (*NETWORK_ERRORS, ValueError):
        return None


def warn(line: str) -> None:
    print(f"[setup] WARNING: {line}", flush=True)


def host_platform() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    return "macos" if sys.platform == "darwin" else "linux"


def host_arch() -> str:
    machine = platform.machine().lower()
    if machine in ("amd64", "x86_64", "x64"):
        return "x86_64"
    if machine in ("arm64", "aarch64"):
        return "arm64"
    return machine


def platform_data_dir(plat: str) -> Path:
    """On Windows the *local* app data: the runtime is up to 52 GB and the roaming profile can be synced."""
    home = Path.home()
    if plat == "windows":
        return Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
    if plat == "macos":
        return home / "Library" / "Application Support"
    return Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")


def default_data_dir(plat: str) -> Path:
    return platform_data_dir(plat) / APP_DIR_NAME


def config_dir(plat: str) -> Path:
    """Fixed per-user folder of the pointer file ``location.toml`` (the app looks here for a custom data dir)."""
    home = Path.home()
    if plat == "windows":
        return Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local") / APP_DIR_NAME
    if plat == "macos":
        return home / "Library" / "Application Support" / APP_DIR_NAME
    return Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config") / APP_DIR_NAME


def location_file(plat: str) -> Path:
    return config_dir(plat) / LOCATION_FILE


def read_location(plat: str) -> Path | None:
    """The data folder location.toml names; None without that file. A file that names none stops setup: the default
    folder is not the one the user chose."""
    import tomllib

    path = location_file(plat)
    try:
        value = tomllib.loads(path.read_text(encoding="utf-8")).get("data_dir")
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        raise SetupError(f"{path} cannot be read ({error}): delete it, or pass --data-dir", kind="path") from error
    if not isinstance(value, str) or not value.strip():
        raise SetupError(f"{path} names no data folder: delete it, or pass --data-dir", kind="path")
    return Path(value)


def previous_components(data_dir: Path) -> set[str] | None:
    """runtime.toml ``[setup] components``; None before there were any."""
    import tomllib

    try:
        found = (
            tomllib.loads((data_dir / "runtime.toml").read_text(encoding="utf-8")).get("setup", {}).get("components")
        )
    except (OSError, ValueError):
        return None
    return {c for c in found if c in COMPONENTS} if isinstance(found, list) else None


def recorded_runtime_version(data_dir: Path) -> int:
    """runtime.toml ``[setup] runtime_version``; 1 for a runtime set up before it was written."""
    import tomllib

    try:
        version = tomllib.loads((data_dir / "runtime.toml").read_text(encoding="utf-8"))["setup"]["runtime_version"]
        return version if isinstance(version, int) else 1
    except (OSError, ValueError, KeyError, TypeError):
        return 1


def recorded_gpu(data_dir: Path) -> Gpu | None:
    """runtime.toml ``[device]`` of an earlier run; None before there was one, and when PyTorch could not use the
    Intel GPU then (``cpu_fallback`` ``all``), so that it is tried again."""
    import tomllib

    try:
        device = tomllib.loads((data_dir / "runtime.toml").read_text(encoding="utf-8")).get("device", {})
        if "all" in device.get("cpu_fallback", []):
            return None
        backend, vendor = str(device["backend"]).lower(), str(device.get("vendor", "")).lower()
        if backend == "cuda" and vendor == "amd":  # runtime_version 6 and older
            backend = "rocm"
        return Gpu(
            backend,
            str(device.get("name", "")),
            float(device.get("vram_gb", 0.0)),
            vendor,
            str(device.get("arch", "")),
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def has_runtime(data_dir: Path) -> bool:
    return (
        (data_dir / "runtime.toml").is_file()
        or (data_dir / "runtime" / ENGINE_DIR).is_dir()
        or (data_dir / "runtime" / LEGACY_INDEXTTS_DIR).is_dir()
    )


def _drive_exists(root: str) -> bool:
    try:
        return Path(root).exists()
    except OSError:
        return False


def volumes(plat: str) -> list[tuple[str, float]]:
    """``(mount point or drive, free GB)`` of the volumes worth offering for the install."""
    roots: list[str] = []
    if plat == "windows":
        roots = [f"{c}:\\" for c in "CDEFGHIJKLMNOPQRSTUVWXYZ" if _drive_exists(f"{c}:\\")]
    else:
        roots = ["/", str(Path.home())]
        for base in ("/mnt", "/media", "/run/media", "/Volumes"):
            try:
                for entry in sorted(Path(base).iterdir()):
                    if entry.is_dir():
                        roots.append(str(entry))
            except OSError:
                continue
    seen: set[tuple[int, int]] = set()
    out: list[tuple[str, float]] = []
    for root in roots:
        try:
            usage = shutil.disk_usage(root)
            dev = Path(root).stat().st_dev
        except OSError:
            continue
        key = (dev, usage.total)
        if key in seen:
            continue
        seen.add(key)
        out.append((root, usage.free / 1e9))
    return out


def freed_bytes(path: Path) -> int:
    """What deleting a file or folder frees: a package another environment shares with it stays on the drive."""
    files = [path] if path.is_file() else [f for f in path.rglob("*") if f.is_file() and not f.is_symlink()]
    stats = [f.stat() for f in files]
    return sum(stat.st_size for stat in stats if stat.st_nlink <= 2)  # uv's cache holds the second link


def venv_python(venv: Path, plat: str) -> Path:
    return venv / ("Scripts/python.exe" if plat == "windows" else "bin/python")


def venv_home(venv: Path) -> Path | None:
    """pyvenv.cfg ``home``: the folder of the Python the venv was made from."""
    try:
        lines = (venv / "pyvenv.cfg").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        key, sep, value = line.partition("=")
        if sep and key.strip() == "home":
            return Path(value.strip())
    return None


def venv_version(venv: Path) -> str | None:
    """pyvenv.cfg ``version_info`` as ``major.minor``."""
    try:
        lines = (venv / "pyvenv.cfg").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        key, sep, value = line.partition("=")
        if sep and key.strip() == "version_info":
            return ".".join(value.strip().split(".")[:2])
    return None


def _is_junction(path: Path) -> bool:
    return getattr(path, "is_junction", lambda: False)()


def swap_venv(venv: Path, new: Path) -> None:
    old = venv.with_name(venv.name + ".old")
    if old.exists():
        _rmtree(old)
    venv.rename(old)
    try:
        new.rename(venv)
    except OSError:
        old.rename(venv)
        raise
    restore_swapped(venv)


def restore_swapped(venv: Path) -> None:
    """Puts the old venv back after an interrupted swap_venv, then deletes the leftovers."""
    old, new = venv.with_name(venv.name + ".old"), venv.with_name(venv.name + ".new")
    try:
        if old.exists() and not venv.exists():
            old.rename(venv)
        for leftover in (old, new):
            if leftover.exists():
                _rmtree(leftover)
    except OSError as error:
        warn(f"Could not clean up next to {venv} ({error}); the next setup run tries again.")


def toml_str(value: object) -> str:
    """A TOML basic string (JSON string escapes are valid TOML)."""
    return json.dumps(str(value), ensure_ascii=False)


@dataclass
class Gpu:
    backend: str  # the torch build: cuda | rocm | xpu | mps | cpu
    name: str = ""
    vram_gb: float = 0.0
    vendor: str = ""  # nvidia | amd | intel | apple; none for the CPU
    arch: str = ""  # gfx target for modular ROCm wheels on Windows (e.g. "gfx1200")


def amd_gpu() -> Gpu | None:
    """The AMD GPU with the most VRAM, from sysfs (no ROCm install needed: the torch wheels bring their own)."""
    best: tuple[float, Path] | None = None
    for dev in DRM.glob("card[0-9]*/device"):
        try:
            if (dev / "vendor").read_text().strip() != AMD_PCI_VENDOR:
                continue
            vram = int((dev / "mem_info_vram_total").read_text()) / 2**30
        except (OSError, ValueError):
            continue
        if vram >= AMD_MIN_VRAM_GB and (best is None or vram > best[0]):
            best = (vram, dev)
    if best is None:
        return None
    return Gpu("rocm", amd_gpu_name(best[1]), round(best[0], 1), "amd")


def amd_gpu_name(dev: Path) -> str:
    rocminfo = _pathcheck().program("rocminfo") or _pathcheck().program("/opt/rocm/bin/rocminfo") or "rocminfo"
    try:
        out = subprocess.run([rocminfo], capture_output=True, text=True, timeout=10, check=False).stdout
        names = re.findall(r"Marketing Name:\s*(.*(?:Radeon|Instinct).*)", out)
        if names:
            return names[0].strip()
    except (OSError, subprocess.SubprocessError):
        pass
    name = pci_name(dev)
    return f"AMD {name}" if name else "AMD GPU"


def pci_name(dev: Path) -> str:
    """The marketing name lspci gives in brackets, as in ``DG2 [Arc A770]``."""
    try:
        slot = real(dev).name
        out = subprocess.run(
            ["lspci", "-mm", "-s", slot], capture_output=True, text=True, timeout=10, check=False
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    fields = re.findall(r'"([^"]*)"', out)
    match = re.search(r"\[(.+)\]", fields[2]) if len(fields) > 2 else None
    return match.group(1) if match else ""


def gpu_name_key(name: str) -> str:
    """A GPU's name as torch and the registry both give it: drivers differ in (R), (TM) and spacing."""
    plain = re.sub(r"\((?:r|tm)\)|[®™]", " ", name.casefold())
    return " ".join(plain.split())


def arc(name: str) -> bool:
    """Arc A/B cards and Core Ultra's Arc Graphics; older Iris Xe and UHD Graphics stay on the CPU."""
    return re.search(r"\barc\b", name, re.IGNORECASE) is not None


def intel_gpu() -> Gpu | None:
    """An Intel Arc GPU from sysfs; its VRAM is only known once PyTorch runs on it."""
    for dev in sorted(DRM.glob("card[0-9]*/device")):
        try:
            if (dev / "vendor").read_text().strip() != INTEL_PCI_VENDOR:
                continue
            driver = (dev / "driver").readlink().name
        except OSError:
            continue
        name = pci_name(dev)
        if driver in ("i915", "xe") and arc(name):
            return Gpu("xpu", name if name.startswith("Intel") else f"Intel {name}", 0.0, "intel")
    return None


def level_zero_found() -> bool:
    return any(next(Path(folder).glob(LEVEL_ZERO), None) for folder in LEVEL_ZERO_DIRS)


@dataclass
class Adapter:
    """A display adapter Windows knows: PCI IDs in lower case (1002 AMD, 8086 Intel), VRAM as the driver states it."""

    vendor: str
    device: str
    name: str
    vram_gb: float | None


def windows_adapters() -> list[Adapter]:
    try:
        import winreg
    except ImportError:
        return []
    try:
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, DISPLAY_CLASS)
    except OSError:
        return []
    found = []
    with root:
        index = 0
        while True:
            try:
                sub = winreg.EnumKey(root, index)
            except OSError:
                break
            index += 1
            if not sub.isdigit():
                continue
            values: dict[str, object] = {}
            try:
                with winreg.OpenKey(root, sub) as key:
                    for name in ("MatchingDeviceId", "DriverDesc", *ADAPTER_MEMORY):
                        with contextlib.suppress(OSError):
                            values[name] = winreg.QueryValueEx(key, name)[0]
            except OSError:
                continue
            adapter = read_adapter(values)
            if adapter is not None:
                found.append(adapter)
    return found


def read_adapter(values: Mapping[str, object]) -> Adapter | None:
    ids = re.search(r"VEN_([0-9A-F]{4})&DEV_([0-9A-F]{4})", str(values.get("MatchingDeviceId", "")), re.IGNORECASE)
    if ids is None:
        return None
    vram = None
    for name in ADAPTER_MEMORY:
        raw = values.get(name)
        if isinstance(raw, bytes):
            raw = int.from_bytes(raw[:8], "little")
        if isinstance(raw, int) and raw > 0:
            vram = raw / 2**30
            break
    return Adapter(ids.group(1).lower(), ids.group(2).lower(), str(values.get("DriverDesc", "")).strip(), vram)


def amd_windows_gpu(adapters: Sequence[Adapter]) -> tuple[Gpu | None, str]:
    """The AMD card with the most VRAM among those with a known gfx target; else None and the name of an AMD card
    that has none."""
    cards = [a for a in adapters if a.vendor == AMD_PCI_VENDOR[2:] and (a.vram_gb or 0.0) >= AMD_MIN_VRAM_GB]
    known = [a for a in cards if a.device in AMD_GFX]
    if not known:
        unknown = max(cards, key=lambda a: a.vram_gb or 0.0, default=None)
        return None, (unknown.name or "An AMD GPU") if unknown else ""
    best = max(known, key=lambda a: a.vram_gb or 0.0)
    return Gpu("rocm", best.name or "AMD GPU", round(best.vram_gb or 0.0, 1), "amd", AMD_GFX[best.device]), ""


def intel_windows_gpu(adapters: Sequence[Adapter]) -> Gpu | None:
    cards = [a for a in adapters if a.vendor == INTEL_PCI_VENDOR[2:] and arc(a.name)]
    best = max(cards, key=lambda a: a.vram_gb or 0.0, default=None)
    return Gpu("xpu", best.name, round(best.vram_gb or 0.0, 1), "intel") if best else None


@dataclass
class Setup:
    """The setup steps. ``root`` is the checkout, ``data_dir`` the user's data directory."""

    root: Path
    plat: str
    arch: str
    data_dir: Path
    skip_toolchain: bool = False
    skip_models: bool = False
    force_cpu: bool = False
    force_gpu: bool = False
    force_backend: str = ""
    assume_yes: bool = False
    force: bool = False
    gpu: Gpu = field(default_factory=lambda: Gpu("cpu"))
    xpu_unusable: bool = False  # an Intel GPU was found, but its PyTorch build could not use it
    uv_path: str = ""
    components: set[str] = field(default_factory=lambda: set(COMPONENTS))
    sizes: dict[str, float | None] = field(default_factory=dict)  # of the steps that have something to install

    @property
    def zero_shot_vc(self) -> bool:
        return "native_accent" in self.components

    @property
    def runtime(self) -> Path:
        return self.data_dir / "runtime"

    @property
    def python_dir(self) -> Path:
        """Uv's Pythons (UV_PYTHON_INSTALL_DIR), which the venvs are made from."""
        return self.runtime / UV_PYTHON_DIR

    @property
    def legacy_indextts(self) -> Path:
        return self.runtime / LEGACY_INDEXTTS_DIR

    @property
    def applio(self) -> Path:
        return self.runtime / "applio"

    @property
    def runtime_toml(self) -> Path:
        return self.data_dir / "runtime.toml"

    @property
    def engine_venv(self) -> Path:
        return self.runtime / ENGINE_DIR / ".venv"

    @property
    def omnivoice_model(self) -> Path:
        return self.runtime / "models" / OMNIVOICE_DIR

    @property
    def converter_models(self) -> Path:
        return self.clone_models_dir("chatterbox")

    @property
    def holos_venv(self) -> Path:
        return self.runtime / HOLOS_DIR / ".venv"

    @property
    def holos_models(self) -> Path:
        return self.runtime / "models" / HOLOS_DIR

    def clone_venv(self, name: str) -> Path:
        return self.runtime / name / ".venv"

    def clone_models_dir(self, name: str) -> Path:
        return self.runtime / "models" / name

    def clone_python(self, name: str) -> Path:
        return venv_python(self.clone_venv(name), self.plat)

    def holos_python(self) -> Path:
        return venv_python(self.holos_venv, self.plat)

    def engine_python(self) -> Path:
        return venv_python(self.engine_venv, self.plat)

    def rvc_python(self) -> Path:
        return venv_python(self.applio / ".venv", self.plat)

    def step_bytes(self, step: str, with_engine: bool = False) -> int | None:
        """What a step still has to write, asked from uv and the servers; ``None`` when they cannot say.
        ``with_engine``: as in :meth:`_packages_bytes`."""
        models = self.models_dir
        asks: dict[str, Callable[[], int | None]] = {
            "omnivoice": lambda: hf_bytes(OMNIVOICE_REPO, self.omnivoice_model, revision=OMNIVOICE_REVISION),
            "whisper": lambda: url_bytes(WHISPER_URL),
            "denoise": lambda: DPDFNET[1],
            "better_denoise": lambda: ISOLATOR_GPU[1],
            "translation": lambda: HYMT["translation"][3],
            "better_translation": lambda: HYMT["better_translation"][3],
            "separation": lambda: ROFORMER[1],
            "omniasr": lambda: sum(
                size for name, size, _ in OMNIASR_FILES if not (models / OMNIASR_DIR / name).is_file()
            ),
            "llama": lambda: url_bytes(LLAMA_URL.format(release=LLAMA_RELEASE, name=self.llama_build()[0])),
            "cast_model": lambda: CAST_SIZE,
            "zero_shot_vc": lambda: hf_bytes(
                CLONE_MODELS["chatterbox"]["repo"],
                self.converter_models,
                (CONVERTER_FILE,),
                CLONE_MODELS["chatterbox"]["revision"],
            ),
            "holos_models": self._holos_models_bytes,
            "applio_models": self._applio_models_bytes,
            **{f"{name}_models": functools.partial(self._clone_models_bytes, name) for name in CLONE_MODELS},
            **{
                f"{name}_env": functools.partial(self._packages_bytes, name, None, with_engine and name != "engine")
                for name in self._environments()
            },
        }
        try:
            return asks[step]() if step in asks else 0
        except (
            SetupError,
            *NETWORK_ERRORS,
            subprocess.SubprocessError,
            zipfile.BadZipFile,
            LookupError,
            ValueError,
        ) as e:
            say(f"The size of {step} is not known: {e}")
            return None

    def _holos_models_bytes(self) -> int | None:
        stanza = hf_sizes(HOLOS_STANZA_REPO)
        return total(
            (
                hf_bytes(HOLOS_REPO, self.holos_models, HOLOS_FILES, HOLOS_REVISION),
                None if stanza is None else sum(stanza[file] for file in HOLOS_STANZA_FILES),
            )
        )

    def _applio_models_bytes(self) -> int | None:
        sizes = hf_sizes(APPLIO_MODELS_REPO)
        if sizes is None:
            return None
        wanted = [(f"{there}/{f}", self.applio / here / f) for there, here, files in APPLIO_MODELS for f in files]
        if self.plat == "windows":
            wanted += [(f"Resources/{f}", self.applio / f) for f in APPLIO_WINDOWS_REQUIRED]
        return sum(sizes[there] for there, here in wanted if not here.is_file())

    def _clone_models_bytes(self, name: str) -> int | None:
        spec = CLONE_MODELS[name]
        sizes = [
            hf_bytes(
                part["repo"], self.clone_models_dir(name) / part.get("folder", ""), part["files"], part["revision"]
            )
            for part in clone_downloads(spec)
        ]
        return total((*sizes, url_bytes(spec["after_url"]) if spec.get("after_url") else 0))

    def component_steps(self, component: str) -> list[str]:
        steps = [step for step, owner in STEP_COMPONENTS.items() if owner == component]
        return [*steps, "llama"] if component in LLAMA_COMPONENTS else steps

    def missing_gb(self, components: Iterable[str]) -> dict[str, float | None]:
        """For every step of the components that has something to install: its size in GB."""
        steps = list(dict.fromkeys(step for c in components for step in self.component_steps(c)))
        if self.skip_models:
            steps = [step for step in steps if step.endswith(("_env", "_source")) or step == "llama"]
        steps = [step for step in steps if not self.step_present(step)]
        with ThreadPoolExecutor(8) as pool:
            sizes = pool.map(lambda step: self.step_bytes(step, "engine_env" in steps), steps)
            return {step: None if size is None else size / 1e9 for step, size in zip(steps, sizes, strict=True)}

    def step_weight(self, step: str) -> float:
        """A step's share of the progress bar: as much as an average one when its size is not known."""
        gb = self.sizes.get(step, 0.0)
        known = [size for size in self.sizes.values() if size is not None]
        return gb if gb is not None else sum(known) / max(len(known), 1)

    def component_gb(self) -> dict[str, float]:
        """What installing each missing component writes, or removing an installed one frees; without those whose size
        is not known."""
        installed = previous_components(self.data_dir) or set()
        missing = self.missing_gb(c for c in COMPONENTS if c not in installed)
        out: dict[str, float] = {}
        for component in COMPONENTS:
            if component not in installed:
                sizes = [missing.get(step, 0.0) for step in self.component_steps(component)]
                if None not in sizes:
                    out[component] = sum(size or 0.0 for size in sizes)
            elif component != "speech":
                out[component] = sum(map(freed_bytes, self.component_paths(component))) / 1e9
        return {component: round(gb, 3) for component, gb in out.items()}

    def step_present(self, step: str) -> bool:
        """What a step would find in place, checked before the run so the app's progress leaves it out."""
        models = self.models_dir
        checks: dict[str, Callable[[], bool]] = {
            "toolchain": lambda: True,
            "applio_source": lambda: not self._outdated_applio(),
            "engine_env": self._stamp(self.engine_venv).is_file,
            "omnivoice": lambda: self._has(self.omnivoice_model, OMNIVOICE_REQUIRED),
            "whisper": (models / "whisper" / WHISPER_FILE).is_file,
            "denoise": (models / DPDFNET_DIR / DPDFNET[0]).is_file,
            "better_denoise": (models / ISOLATOR_DIR / ISOLATOR_GPU[0]).is_file,
            "translation": self.translation_file("translation").is_file,
            "better_translation": self.translation_file("better_translation").is_file,
            "separation": (models / ROFORMER_DIR / ROFORMER[0]).is_file,
            "omniasr": self.has_omniasr,
            "llama": self.has_llama,
            "cast_model": (models / CAST_DIR / CAST_FILE).is_file,
            "zero_shot_vc": self.has_zero_shot_vc,
            "holos_env": self._stamp(self.holos_venv).is_file,
            "holos_models": (self.holos_models / HOLOS_STAMP).is_file,
            "applio_env": self._stamp(self.applio / ".venv").is_file,
            "applio_models": lambda: self._has(self.applio, self.applio_required()),
        }
        for name in CLONE_MODELS:
            checks[f"{name}_env"] = self._stamp(self.clone_venv(name)).is_file
            checks[f"{name}_models"] = lambda n=name: (self.clone_models_dir(n) / CLONE_STAMP).is_file()
        check = checks.get(step)
        try:
            return bool(check and check())
        except OSError:
            return False

    def env(self, extra: Mapping[str, str] | None = None) -> dict[str, str]:
        env = dict(os.environ)
        for name in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONHOME", "PYTHONPATH"):
            env.pop(name, None)
        env.setdefault("UV_HTTP_TIMEOUT", UV_HTTP_TIMEOUT)
        env.setdefault("UV_HTTP_RETRIES", UV_HTTP_RETRIES)
        env.setdefault("UV_CONCURRENT_DOWNLOADS", "4")  # moderate: big wheels and source builds can exhaust RAM
        env.setdefault("UV_CONCURRENT_BUILDS", "2")
        env.setdefault("UV_CONCURRENT_INSTALLS", "4")
        env.setdefault("GCM_INTERACTIVE", "never")
        env.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        env.setdefault("HF_HUB_DISABLE_UPDATE_CHECK", "1")
        env.setdefault("PYTHONUTF8", "1")
        env.setdefault("PYTHONIOENCODING", "utf-8")
        # Temporary files on the install drive, not /tmp: /tmp is often a small RAM disk with a per-user quota (Arch,
        # Fedora), and the Python packages unpack and compile there ("Disk quota exceeded").
        for name in ("TMPDIR", "TEMP", "TMP"):
            env[name] = str(self.temp_dir())
        # uv's package cache next to the environments: on the same drive uv hard-links the packages into them
        # instead of copying (PyTorch is several GB), and deleting the data folder removes everything setup wrote.
        env.setdefault("UV_CACHE_DIR", str(self.data_dir / "cache" / "uv"))
        env.setdefault("UV_PYTHON_INSTALL_DIR", str(self.python_dir))
        env.setdefault("HF_HOME", str(self.data_dir / "cache" / "huggingface"))  # the hf CLI's own state, not models
        if GUI:  # plain text for the app's log
            env["NO_COLOR"] = "1"
            env["TERM"] = "dumb"
        if extra:
            env.update(extra)
        return env

    def run(
        self,
        command: Sequence[object],
        cwd: Path | None = None,
        extra_env: Mapping[str, str] | None = None,
        retry: str = "",
    ) -> int:
        """Returns the exit code (127: program not found). With ``retry`` (the step's name) a download command runs
        again after a failure its output shows to be a temporary network error."""
        argv = [str(part) for part in command]
        if retry:
            return self._run_retried(argv, cwd, extra_env, retry)
        try:
            return subprocess.run(argv, cwd=cwd or self.root, env=self.env(extra_env), check=False).returncode
        except OSError:
            return 127

    def _run_retried(self, argv: list[str], cwd: Path | None, extra_env: Mapping[str, str] | None, label: str) -> int:
        attempt = 0
        while True:
            code, output = self._run_teed(argv, cwd, extra_env)
            if code in (0, 127) or attempt == len(RETRY_WAITS) or not network_failure(output):
                return code
            wait = RETRY_WAITS[attempt]
            attempt += 1
            say(
                f"{label}: a network error (exit {code}); trying again in {wait:.0f} s "
                f"(attempt {attempt + 1} of {len(RETRY_WAITS) + 1})..."
            )
            time.sleep(wait)

    def _run_teed(self, argv: list[str], cwd: Path | None, extra_env: Mapping[str, str] | None) -> tuple[int, str]:
        """The exit code and the end of the output, which is still shown as it comes."""
        try:
            proc = subprocess.Popen(
                argv, cwd=cwd or self.root, env=self.env(extra_env), stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
        except OSError:
            return 127, ""
        tail = bytearray()
        lock = threading.Lock()

        def pump(source: io.BufferedReader, sink: io.TextIOBase) -> None:
            for chunk in iter(lambda: source.read1(1 << 16), b""):
                sink.buffer.write(chunk)
                sink.buffer.flush()
                with lock:
                    tail.extend(chunk)
                    del tail[: max(len(tail) - (1 << 15), 0)]

        sys.stdout.flush()
        sys.stderr.flush()
        pumps = [
            threading.Thread(target=pump, args=(proc.stdout, sys.stdout), daemon=True),
            threading.Thread(target=pump, args=(proc.stderr, sys.stderr), daemon=True),
        ]
        for thread in pumps:
            thread.start()
        for thread in pumps:
            thread.join()
        return proc.wait(), tail.decode("utf-8", "replace")

    def quiet(self, command: Sequence[object], cwd: Path | None = None) -> int:
        try:
            return subprocess.run(
                [str(p) for p in command],
                cwd=cwd or self.root,
                env=self.env(),
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).returncode
        except OSError:
            return 127

    def must(
        self,
        command: Sequence[object],
        what: str,
        cwd: Path | None = None,
        extra_env: Mapping[str, str] | None = None,
        retry: bool = False,
    ) -> None:
        code = self.run(command, cwd, extra_env, retry=what) if retry else self.run(command, cwd, extra_env)
        if code != 0:
            raise SetupError(f"{what} failed (exit {code}); the output above says why.")

    def read(self, command: Sequence[object], cwd: Path | None = None) -> str:
        """A command's stdout, or '' when it failed or is missing."""
        try:
            done = subprocess.run(
                [str(p) for p in command],
                cwd=cwd or self.root,
                env=self.env(),
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except OSError:
            return ""
        return done.stdout if done.returncode == 0 else ""

    def uv(self, *args: object) -> list[str]:
        return [self.uv_path, *[str(a) for a in args]]

    def detect(self) -> None:
        say(f"Platform: {self.plat} {self.arch} ({platform.platform()})")
        self.gpu, cpu_chosen = self._choose_gpu()
        if self.gpu.backend == "rocm":
            size = f", {self.gpu.vram_gb:.0f} GB" if self.gpu.vram_gb else ""
            say(f"GPU backend: rocm ({self.gpu.name or 'AMD GPU'}{size}; AMD support is new, see the README)")
            if self.plat == "windows" and not self.gpu.arch:
                warn(
                    "The gfx target of this AMD GPU is not known: installing PyTorch for every AMD target, "
                    "a much larger download."
                )
            if self.plat == "linux" and not os.access("/dev/kfd", os.R_OK | os.W_OK):
                warn(
                    "/dev/kfd is not accessible, so PyTorch cannot use the AMD GPU. Add your user to the 'render' "
                    "and 'video' groups (sudo usermod -aG render,video $USER), log in again and run setup again."
                )
        elif self.gpu.backend == "xpu":
            size = f", {self.gpu.vram_gb:.0f} GB" if self.gpu.vram_gb else ""
            tested = "; not tested on Linux yet, see the README" if self.plat == "linux" else ""
            say(f"GPU backend: xpu ({self.gpu.name or 'Intel GPU'}{size}{tested})")
            if self.plat == "linux" and not level_zero_found():
                manager = next((name for name in LINUX_PACKAGES if shutil.which(name)), "")
                package = LEVEL_ZERO_PACKAGES.get(manager, "Intel's compute runtime")
                warn(
                    f"Intel's Level Zero GPU driver ({LEVEL_ZERO.rstrip('*')}) is missing, so PyTorch cannot use the "
                    f"Intel GPU. Install {package} and run setup again."
                )
        elif self.gpu.backend == "cuda":
            say(
                f"GPU backend: cuda ({self.gpu.name}, {self.gpu.vram_gb:.0f} GB)"
                if self.gpu.name
                else "GPU backend: cuda"
            )
        elif self.gpu.backend == "mps":
            say("GPU backend: mps (Apple Silicon; best effort, parts of the engine may fall back to the CPU)")
        else:
            if self.plat == "macos":
                warn(
                    "Intel Macs are not supported: PyTorch 2.11 (OmniVoice) has no wheels for them; expect the "
                    "install to fail."
                )
            if cpu_chosen:
                say("GPU backend: cpu")
            else:
                warn(
                    "No supported GPU found: the runtime is set up for the CPU. Training a voice will be very slow "
                    "and speech generation several times slower than real time."
                )

    @staticmethod
    def _existing_parent(path: Path) -> Path:
        while not path.exists() and path != path.parent:
            path = path.parent
        return path

    def _choose_gpu(self) -> tuple[Gpu, bool]:
        """--cpu or --backend, else the backend runtime.toml records (unless --gpu), else this machine's GPU. True:
        the CPU was chosen rather than the only one there."""
        if self.force_cpu or self.force_backend == "cpu":
            say(f"{'--cpu' if self.force_cpu else '--backend cpu'} given: using the CPU backend.")
            return Gpu("cpu"), True
        if self.force_backend:
            say(f"--backend {self.force_backend} given: setting up that PyTorch build whatever GPU is found.")
            found = self._detect_gpu()
            vendor = {"cuda": "nvidia", "rocm": "amd", "xpu": "intel"}[self.force_backend]
            return (found if found.backend == self.force_backend else Gpu(self.force_backend, vendor=vendor)), False
        found = self._detect_gpu()
        recorded = None if self.force_gpu else recorded_gpu(self.data_dir)
        if recorded is None or recorded.backend == found.backend:
            return found, False
        newly_supported = found.backend == "xpu" or (found.backend == "rocm" and self.plat == "windows")
        if recorded.backend == "cpu" and newly_supported and recorded_runtime_version(self.data_dir) < NEW_GPUS_VERSION:
            say(
                f"Moving this runtime from the CPU to {found.name or found.backend}: an earlier setup could not use it "
                "(--cpu keeps the CPU)."
            )
            return found, False
        if found.backend == "cpu":
            say(
                f"Keeping the {recorded.backend} backend this runtime was set up for, although no GPU was found now "
                "(--cpu switches to the CPU)."
            )
        else:
            say(
                f"Keeping the {recorded.backend} backend this runtime was set up for "
                f"({found.name or found.backend} found; --gpu switches to it)."
            )
        return recorded, recorded.backend == "cpu"

    def _detect_gpu(self) -> Gpu:
        if self.plat == "macos":
            return Gpu("mps", vendor="apple") if self.arch == "arm64" else Gpu("cpu")
        smi = _pathcheck().program("nvidia-smi")
        if smi:
            out = self.read([smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"]).strip()
            if out:
                first = out.splitlines()[0].split(",")
                try:
                    vram = float(first[1]) / 1024
                except (IndexError, ValueError):
                    vram = 0.0
                return Gpu("cuda", first[0].strip(), vram, "nvidia")
        if self.plat == "linux":
            return amd_gpu() or intel_gpu() or Gpu("cpu")
        if self.plat == "windows":
            adapters = windows_adapters()
            gpu, unknown = amd_windows_gpu(adapters)
            if unknown:
                say(
                    f"{unknown} is not on the list of AMD GPUs setup knows, so it is not used; please report it at "
                    f"{REPORT_URL}."
                )
            return gpu or intel_windows_gpu(adapters) or Gpu("cpu")
        return Gpu("cpu")

    def free_gb(self) -> float:
        return shutil.disk_usage(self._existing_parent(self.data_dir)).free / 1e9

    def resolve_components(self, args: argparse.Namespace) -> None:
        """``--components``, else what an earlier run installed, else everything but better_noise_removal and omniasr
        (better_translation only with an NVIDIA, AMD or Intel GPU); then ``--add``, ``--better-translation`` and
        ``--no-zero-shot-vc``. ``speech`` is always in; better_noise_removal never without a graphics card."""

        def parse(value: str) -> set[str]:
            items = {x.strip() for x in value.split(",") if x.strip()}
            unknown = items - set(COMPONENTS)
            if unknown:
                raise SetupError(
                    f"Unknown component(s): {', '.join(sorted(unknown))} (known: {', '.join(COMPONENTS)})."
                )
            return items

        previous = previous_components(self.data_dir)
        if args.components:
            chosen = parse(args.components)
        elif previous is not None:
            # an older setup (after a downgrade) drops the components it does not know from runtime.toml
            chosen = set(previous) | {n for n in CLONE_MODELS if (self.clone_models_dir(n) / CLONE_STAMP).is_file()}
        else:
            chosen = set(COMPONENTS) - {"better_noise_removal", "omniasr"}
        if (
            "better_translation" in chosen
            and self.gpu.backend not in GPU_BACKENDS
            and args.better_translation != "yes"
            and not (previous and "better_translation" in previous)
        ):
            chosen.discard("better_translation")
            say(
                "Better translation left out: it runs on an NVIDIA, AMD or Intel GPU (--add better_translation "
                "installs it anyway)."
            )
        if args.add:
            chosen |= parse(args.add)
        if args.better_translation == "yes":
            chosen.add("better_translation")
        elif args.better_translation == "no":
            chosen.discard("better_translation")
        if args.no_zero_shot_vc:
            chosen.discard("native_accent")
        if "better_noise_removal" in chosen and self.gpu.backend == "cpu":
            chosen.discard("better_noise_removal")
            say(
                "Better noise removal left out: it runs on a graphics card only; the built-in noise removal cleans "
                "takes."
            )
        if previous is not None and self._has(self.omnivoice_model, OMNIVOICE_REQUIRED):
            chosen.add("omnivoice")
        if not chosen & set(SPEECH_MODELS):
            chosen.add("omnivoice")
        chosen.add("speech")
        self.components = chosen
        say("Components: " + ", ".join(c for c in COMPONENTS if c in chosen))

    def announce(self) -> None:
        existing = has_runtime(self.data_dir)
        free = self.free_gb()
        self.sizes = self.missing_gb(c for c in COMPONENTS if c in self.components)
        if self.sizes.get("zero_shot_vc") and self.sizes.get("chatterbox_models"):  # they share one file
            self.sizes["chatterbox_models"] -= self.sizes["zero_shot_vc"]
        say("=" * 78)
        say(f"Install location : {self.data_dir}")
        say(f"Free space there : {free:.0f} GB")
        labels = {
            "speech": "speech engine and Whisper",
            "omnivoice": "OmniVoice voice cloning",
            "training": "voice training (Applio/RVC)",
            "translation": "translation for Redub",
            "better_translation": "better translation",
            "native_accent": "native accent",
            "music_removal": "music removal",
            "omniasr": "speech recognition for the languages Whisper gets wrong (Omnilingual ASR)",
            "better_noise_removal": "better noise removal (Inworld Voice Isolator)",
            "ukrainian": "Ukrainian speech (HolosTTS)",
            "voxcpm": "VoxCPM2 voice cloning",
            "chatterbox": "Chatterbox voice cloning",
            "zonos": "ZONOS3-Mini voice cloning",
            "dots": "dots.tts voice cloning",
            "qwen": "Qwen3-TTS voice cloning",
            "cast": "character voices for books (Gemma 4 12B)",
        }
        parts = []
        for component in (c for c in COMPONENTS if c in self.components):
            sizes = [self.sizes[step] for step in self.component_steps(component) if step in self.sizes]
            if sizes:
                known = None not in sizes
                parts.append(labels[component] + (f" {sum(gb or 0.0 for gb in sizes):.1f} GB" if known else ""))
        needed = sum(gb or 0.0 for gb in self.sizes.values())
        if parts:
            say(f"This will download and install {', '.join(parts)}: {needed:.1f} GB.")
        else:
            say("Everything is in place, nothing big to download.")
        if None in self.sizes.values():
            say("The size of some parts is not known.")
        left = [labels[c] for c in COMPONENTS if c not in self.components]
        if left and not existing:
            say(f"Left out for now (can be added later): {', '.join(left)}.")
        if self.skip_models:
            say("--skip-models: the model files are left out for now.")
        if self.legacy_indextts.is_dir():
            say(
                f"{self.legacy_indextts} (IndexTTS-2.5, about 19 GB) is no longer used; setup offers to delete it "
                "at the end."
            )
        say("=" * 78)
        needed = round(needed + 4)
        if not existing and free < needed:
            if self.force:
                warn(f"Only {free:.0f} GB free, less than the {needed} GB needed; continuing because of --force.")
            else:
                raise SetupError(
                    f"Only {free:.0f} GB free in {self.data_dir}; at least {needed} GB are needed. "
                    f"Free up space, choose another place with --data-dir, or pass --force.",
                    kind="disk",
                )
        return not existing

    def confirm(self) -> None:
        """Interactive: confirm or type another path; with ``--yes`` (or without a terminal) it only checks the free
        space."""
        interactive = not self.assume_yes and sys.stdin.isatty()
        while True:
            try:
                self.announce()
            except SetupError as error:
                if not interactive:
                    raise SystemExit(f"[setup] {error}") from error
                say(f"{error}")
                answer = "n"
            else:
                if not interactive:
                    return
                try:
                    answer = input("[setup] Continue? [Y/n, or type another folder] ")
                except EOFError:
                    raise SystemExit("[setup] Cancelled.") from None
                if answer.strip().lower() in ("", "y", "yes"):
                    return
            if answer.strip().lower() in ("n", "no"):
                try:
                    answer = input("[setup] Install into which folder (empty to cancel)? ")
                except EOFError:
                    answer = ""
                if not answer.strip():
                    raise SystemExit("[setup] Cancelled.")
            try:
                self.data_dir = usable_data_dir(real(typed_folder(answer)))
            except SetupError as error:
                say(f"{error}")

    def toolchains(self) -> None:
        if self.skip_toolchain:
            # No system packages (no sudo): ffmpeg comes as a portable copy where the system has none.
            say("Skipping the toolchain install (--skip-toolchain).")
            self._portable_ffmpeg()
            return
        failed: list[str] = []
        for step in (self._compiler, self._rust, self._ffmpeg):
            try:
                step()
            except SetupError as error:
                say(f"Failed: {error}")
                failed.append(str(error))
        if failed:
            raise SetupError("; ".join(failed))

    def _compiler(self) -> None:
        if self.plat == "windows":
            self._windows_build_tools()
        elif self.plat == "macos":
            self._xcode_tools()
        else:
            self._linux_install()

    def _linux_manager(self) -> str:
        found = next((name for name in LINUX_PACKAGES if shutil.which(name)), None)
        if found is None:
            raise SetupError(
                "No known package manager (apt-get, dnf, pacman, zypper): install a C/C++ compiler, "
                "pkg-config and the ALSA, xkbcommon, wayland, X11, fontconfig and Vulkan "
                "development libraries by hand."
            )
        return found

    def _dpkg_installed(self, package: str) -> bool:
        return "install ok installed" in self.read(["dpkg-query", "-W", "-f=${Status}", package])

    def _linux_missing(self, manager: str) -> list[str]:
        packages = LINUX_PACKAGES[manager]
        if manager == "apt-get":
            return [p for p in packages if not self._dpkg_installed(p)]
        query = ["rpm", "-q"] if manager in ("dnf", "zypper") else ["pacman", "-Qq"]
        return [p for p in packages if not self.read([*query, p]).strip()]

    def _linux_install(self) -> None:
        manager = self._linux_manager()
        missing = self._linux_missing(manager)
        if not missing:
            say("System packages: all present.")
            return
        say(f"Missing system packages: {' '.join(missing)}")
        sudo = [] if hasattr(os, "geteuid") and os.geteuid() == 0 else ["sudo"]
        if sudo:
            say("Installing them needs administrator rights: sudo may ask for your password.")
        if manager == "apt-get":
            self.run([*sudo, "apt-get", "update"])
        if self.run([*sudo, *LINUX_INSTALL[manager], *missing]) != 0:
            raise SetupError(f"Installing the system packages failed; install them by hand: {' '.join(missing)}")

    def _windows_build_tools(self) -> None:
        vswhere = Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / (
            "Microsoft Visual Studio/Installer/vswhere.exe"
        )
        query = [vswhere, "-latest", "-products", "*", "-requires", VC_COMPONENT, "-property", "installationPath"]
        if self.read(query).strip():
            say("Visual Studio Build Tools (C++): present.")
            return
        if not shutil.which("winget"):
            raise SetupError(
                "winget is missing: install the Visual Studio Build Tools with the "
                "'Desktop development with C++' workload by hand "
                "(https://visualstudio.microsoft.com/visual-cpp-build-tools/)."
            )
        say("Installing the Visual Studio Build Tools with the C++ workload (about 3 GB; this takes a while)...")
        self.run([*WINGET, WINGET_BUILD_TOOLS, "--override", BUILD_TOOLS_OVERRIDE])
        if not self.read(query).strip():  # winget's exit code is unreliable (reboot pending, already installed)
            raise SetupError("The Visual Studio Build Tools are still missing; install them with the C++ workload.")

    def _xcode_tools(self) -> None:
        if self.quiet(["xcode-select", "-p"]) == 0:
            say("Xcode Command Line Tools: present.")
            return
        say("Installing Xcode's Command Line Tools: confirm the dialog that opens; this waits for it...")
        self.run(["xcode-select", "--install"])
        for _ in range(XCODE_WAIT_SECONDS // XCODE_POLL_SECONDS):
            time.sleep(XCODE_POLL_SECONDS)
            if self.quiet(["xcode-select", "-p"]) == 0:
                return
        raise SetupError("Xcode's Command Line Tools are still missing; finish their installer and run this again.")

    def _ffmpeg(self) -> None:
        """Linux gets ffmpeg with the system packages, macOS through Homebrew or as a portable build, Windows uses
        Applio's copies."""
        if self.plat == "windows":
            return
        if shutil.which("ffmpeg") and shutil.which("ffprobe"):
            say("ffmpeg: present.")
            return
        if self.plat == "macos":
            if not shutil.which("brew"):
                self._portable_ffmpeg()
                return
            say("Installing ffmpeg with Homebrew...")
            self.run(["brew", "install", "ffmpeg"])
        elif self.plat == "linux":
            self._linux_install()
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            how = "brew install ffmpeg" if self.plat == "macos" else "your package manager (package: ffmpeg)"
            raise SetupError(f"ffmpeg and ffprobe are needed for audio and video files; install them with {how}.")
        say("ffmpeg: installed.")

    def temp_dir(self) -> Path:
        path = self.data_dir / "tmp" / "setup"
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            check = _pathcheck()
            said = t("path.disk_full") if error.errno == errno.ENOSPC else check.said(check.DENIED, t)
            raise SetupError(f"{self.data_dir}: {said}", kind="path") from error
        return path

    def ffmpeg_dir(self) -> Path:
        """The engine looks here too (media._find)."""
        return self.runtime / "ffmpeg"

    def _portable_ffmpeg(self) -> None:
        """On PATH or in the runtime, else a portable build."""
        exe = ".exe" if self.plat == "windows" else ""
        if self.plat == "windows" and "training" in self.components:
            return  # Applio's prerequisites bring ffmpeg.exe / ffprobe.exe
        if shutil.which("ffmpeg") and shutil.which("ffprobe"):
            return
        if all((self.ffmpeg_dir() / f"{name}{exe}").is_file() for name in ("ffmpeg", "ffprobe")):
            say("ffmpeg: present (portable).")
            return
        if self.plat == "windows":
            build = "winarm64" if self.arch == "arm64" else "win64"
            url = FFMPEG_URL.format(build, "zip")
            say(f"ffmpeg: downloading a portable build ({url})...")
            with tempfile.TemporaryDirectory() as tmp:
                archive = Path(tmp) / "ffmpeg.zip"
                fetch_checked(url, archive, FFMPEG_SHA256[build], "ffmpeg")
                self.ffmpeg_dir().mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(archive) as z:
                    for member in z.namelist():
                        name = member.rsplit("/", 1)[-1]
                        if name in ("ffmpeg.exe", "ffprobe.exe"):
                            (self.ffmpeg_dir() / name).write_bytes(z.read(member))
            if not (self.ffmpeg_dir() / "ffmpeg.exe").is_file():
                raise SetupError("The portable ffmpeg could not be unpacked.")
            say(f"ffmpeg: installed in {self.ffmpeg_dir()}.")
            return
        if self.plat == "macos":
            build, archives = FFMPEG_MAC[self.arch]
            self.ffmpeg_dir().mkdir(parents=True, exist_ok=True)
            for name, sha256 in archives.items():
                archive = self.temp_dir() / f"{name}.zip"
                fetch_checked(FFMPEG_MAC_URL.format(build, name), archive, sha256, name)
                target = self.ffmpeg_dir() / name
                with zipfile.ZipFile(archive) as z:
                    target.write_bytes(z.read(name))
                target.chmod(0o755)
                archive.unlink()
            say(f"ffmpeg: installed in {self.ffmpeg_dir()}.")
            return
        build = "linuxarm64" if self.arch == "arm64" else "linux64"
        url = FFMPEG_URL.format(build, "tar.xz")
        say(f"ffmpeg: downloading a portable build ({url})...")
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "ffmpeg.tar.xz"
            fetch_checked(url, archive, FFMPEG_SHA256[build], "ffmpeg")
            self.ffmpeg_dir().mkdir(parents=True, exist_ok=True)
            with tarfile.open(archive) as tar:
                for member in tar.getmembers():
                    name = Path(member.name).name
                    if member.isfile() and name in ("ffmpeg", "ffprobe"):
                        source = tar.extractfile(member)
                        if source is None:
                            continue
                        target = self.ffmpeg_dir() / name
                        with source, target.open("wb") as out:
                            shutil.copyfileobj(source, out)
                        target.chmod(0o755)
        if not (self.ffmpeg_dir() / "ffmpeg").is_file():
            raise SetupError("The portable ffmpeg could not be unpacked; install ffmpeg with your package manager.")
        say(f"ffmpeg: installed in {self.ffmpeg_dir()}.")

    def _cargo(self) -> str | None:
        found = shutil.which("cargo")
        if found:
            return found
        candidate = Path.home() / ".cargo" / "bin" / ("cargo.exe" if self.plat == "windows" else "cargo")
        if candidate.exists():
            put_on_path(candidate.parent)
            return str(candidate)
        return None

    def _rust_version(self) -> tuple[int, int] | None:
        match = re.search(r"cargo (\d+)\.(\d+)", self.read(["cargo", "--version"]))
        return (int(match.group(1)), int(match.group(2))) if match else None

    def _rust(self) -> None:
        if not (self.root / "crates" / "desktop" / "Cargo.toml").is_file():
            return  # an installed app (no sources to build): Rust is not needed
        if self._cargo():
            version = self._rust_version()
            if version and version >= MIN_RUST:
                say(f"Rust: cargo {version[0]}.{version[1]} present.")
                return
            if shutil.which("rustup"):
                say("Updating Rust (rustup)...")
                self.must(["rustup", "update", "stable"], "Updating Rust")
                self.run(["rustup", "default", "stable"])
                return
            raise SetupError(f"Rust is older than {MIN_RUST[0]}.{MIN_RUST[1]} and rustup is missing; update it.")
        say("Installing Rust with rustup...")
        with tempfile.TemporaryDirectory() as tmp:
            if self.plat == "windows":
                target = "aarch64" if self.arch == "arm64" else "x86_64"
                installer = Path(tmp) / "rustup-init.exe"
                self._download(f"https://win.rustup.rs/{target}", installer)
                command: list[object] = [installer, "-y", "--profile", "minimal", "--default-toolchain", "stable"]
            else:
                installer = Path(tmp) / "rustup-init.sh"
                self._download("https://sh.rustup.rs", installer)
                command = ["sh", installer, "-y", "--profile", "minimal", "--default-toolchain", "stable"]
            self.must(command, "Installing Rust")
        if not self._cargo():
            raise SetupError("Rust was installed but cargo was not found; open a new terminal and run this again.")
        say("Rust installed (new terminals find cargo by themselves).")

    @staticmethod
    def _download(url: str, target: Path) -> None:
        def attempt() -> None:
            with urllib.request.urlopen(url, timeout=120) as response, target.open("wb") as handle:
                received = 0
                for block in iter(lambda: response.read(1 << 20), b""):
                    handle.write(block)
                    received += len(block)
                check_complete(response, received)

        try:
            with_retries(f"Downloading {url}", attempt)
        except NETWORK_ERRORS as error:
            target.unlink(missing_ok=True)
            raise SetupError(f"Downloading {url} failed: {error}") from error

    def _outdated_applio(self) -> list[Path]:
        """The files of the vendored Applio whose copy in the runtime is missing or different."""
        names = [f.relative_to(APPLIO_SOURCE) for f in APPLIO_SOURCE.rglob("*") if f.is_file() and f.suffix != ".pyc"]
        if not names:
            raise SetupError(f"The source of Applio is missing: {APPLIO_SOURCE}")
        return [
            n
            for n in names
            if not (self.applio / n).is_file() or not filecmp.cmp(APPLIO_SOURCE / n, self.applio / n, shallow=False)
        ]

    def applio_source(self) -> None:
        """Copied over what is there: the folder also holds its venv and the downloaded models."""
        outdated = self._outdated_applio()
        for name in outdated:
            target = self.applio / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(APPLIO_SOURCE / name, target)
        say(f"Applio: {len(outdated)} files copied." if outdated else "Applio: up to date.")

    def _stamp(self, venv_dir: Path) -> Path:
        return venv_dir / ".mimvox-setup-ok"

    def _device_stamp(self) -> str:
        """The torch build, with the gfx target on Windows: a card with another target needs other device wheels."""
        backend = self.gpu.backend
        return f"{backend} {self.gpu.arch}" if backend == "rocm" and self.gpu.arch else backend

    def _stamp_value(self, commit: str) -> str:
        return f"{commit} {self._device_stamp()} {self.plat}"

    def _build_note(self) -> str:
        notes = {
            "cuda": "CUDA 12.8 build; a few GB",
            "rocm": "ROCm build; a few GB",
            "xpu": "Intel XPU build; a few GB",
        }
        return notes.get(self.gpu.backend, "")

    def _torch_args(self) -> list[str]:
        """unsafe-best-match: the PyTorch index also lists older copies of other packages (requests, numpy). The
        reinstall replaces a torch of another build: torch==2.11.0 also matches an installed 2.11.0+cpu."""
        backend = self.gpu.backend
        args = ["--reinstall-package", "torch", "--reinstall-package", "torchaudio"]
        if backend == "rocm" and self.plat == "windows":
            target = self.gpu.arch or "all"
            return [
                *args,
                f"torch[device-{target}]=={TORCH_VERSION}+{TORCH_ROCM_WINDOWS_BUILD}",
                f"torchaudio=={TORCH_VERSION}+{TORCH_ROCM_WINDOWS_BUILD}",
                "--extra-index-url",
                TORCH_ROCM_WINDOWS_INDEX,
                "--index-strategy",
                "unsafe-best-match",
            ]
        if backend in GPU_BACKENDS:
            index = {"cuda": TORCH_CUDA_INDEX, "rocm": TORCH_ROCM_INDEX, "xpu": TORCH_XPU_INDEX}[backend]
            return [*args, "--extra-index-url", index, "--index-strategy", "unsafe-best-match"]
        if backend == "cpu" and self.plat != "macos":
            return [*args, "--torch-backend", "cpu"]
        return args

    def _uv_says(self, command: Sequence[object], cwd: Path, stdin: str = "") -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(p) for p in command],
            cwd=cwd,
            env=self.env(),
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            input=stdin,
        )

    def _environments(self) -> dict[str, tuple[Path, str, list[str]]]:
        """Each environment: its folder, its Python and what ``uv pip install`` gets."""
        applio = ["-r", "requirements.txt", *lock_args("applio")]
        if self.plat == "windows" and self.gpu.backend not in ("cuda", "cpu"):
            excludes = self.temp_dir() / "applio-excludes.txt"
            excludes.write_text("".join(f"{name}\n" for name in APPLIO_WINDOWS_CUDA), encoding="utf-8")
            applio += [*file_args("--excludes", excludes), ONNXRUNTIME]
        torch = self._torch_args()
        return {
            "engine": (
                self.engine_venv,
                ENGINE_PYTHON,
                ["--compile-bytecode", *ENGINE_TORCH, *engine_packages(), *lock_args("engine"), *torch],
            ),
            "holos": (
                self.holos_venv,
                ENGINE_PYTHON,
                ["--compile-bytecode", *ENGINE_TORCH, *HOLOS_PACKAGES, *lock_args("holos"), *torch],
            ),
            "applio": (self.applio / ".venv", APPLIO_PYTHON, [*applio, *self._torch_args()]),
            **{
                name: (
                    self.clone_venv(name),
                    ENGINE_PYTHON,
                    ["--compile-bytecode", *ENGINE_TORCH, *spec["packages"], *lock_args(name), *torch],
                )
                for name, spec in CLONE_MODELS.items()
            },
        }

    def _wheels(self, env: str) -> tuple[dict[str, str], list[str], list[str]]:
        """The address of every wheel of an environment, from uv, and the options for its Python and index."""
        _venv, version, args = self._environments()[env]
        cwd = APPLIO_SOURCE if env == "applio" else self._existing_parent(self.data_dir)
        wanted, index, limits, rest = [], [], [], iter(args)
        for arg in rest:
            if arg in ("--extra-index-url", "--index-strategy", "--torch-backend"):
                index += [arg, next(rest)]
            elif arg in ("-c", "--excludes"):
                limits += [arg, next(rest)]
            elif arg == "--reinstall-package":
                next(rest)
            elif arg == "-r":
                wanted.append(f"-r {next(rest)}")
            elif arg != "--compile-bytecode":
                wanted.append(arg)
        python = ["--python", sys.executable, "--python-version", version]
        # The log names the chosen files; uv downloads whole AMD and Intel packages to write them into a pylock.toml.
        resolve = self.uv("pip", "compile", "-", "--verbose", "--no-header", "--no-annotate", *python, *index, *limits)
        said = self._uv_says(resolve, cwd, "\n".join(wanted))
        addresses = {
            urllib.parse.unquote(u.rsplit("/", 1)[1]): u for u in re.findall(r"https?://\S+?\.whl", said.stderr)
        }
        chosen = dict(re.findall(r"Selecting: (\S+==\S+) \[.*?\] \((\S+\.whl)\)", said.stderr))
        pins = re.findall(r"^\S+==\S+", said.stdout, re.MULTILINE)
        urls = {pin: addresses[chosen[pin]] for pin in pins if pin in chosen}
        if not urls:
            raise LookupError(f"uv's log names no packages of {env}")
        return urls, python, index

    def _packages_bytes(self, env: str, py: Path | None = None, with_engine: bool = False) -> int:
        """What installing an environment's packages writes: the package servers say how large each is unpacked.
        ``py``: its Python; without it nothing is installed yet. ``with_engine``: the engine's environment is installed
        first and brings the packages both have."""
        urls, python, index = self._wheels(env)
        shared = set(self._wheels("engine")[0].values()) if with_engine else set()
        compiles = "--compile-bytecode" in self._environments()[env][2]
        into = ["--python", py] if py else [*python, "--target", self.temp_dir() / "no-packages"]

        def downloads(*pins: str) -> int | None:
            probe = self.uv("pip", "install", "--dry-run", "--offline", "--no-deps", *into, *index, *pins)
            try:
                found = re.search(
                    r"^Would download (\d+) ",
                    self._uv_says(probe, self._existing_parent(self.data_dir)).stderr,
                    re.MULTILINE,
                )
            except subprocess.CalledProcessError:
                return None
            return int(found[1]) if found else 0

        count = downloads(*urls)

        def size(pin: str) -> int:
            unpacked, compiled = wheel_bytes(urls[pin])
            missing = urls[pin] not in shared and (count > 0 if count in (0, len(urls)) else downloads(pin) != 0)
            return (unpacked if missing else 0) + (int(compiled * 1.2) if compiles else 0)

        with ThreadPoolExecutor(16) as pool:
            return sum(pool.map(size, urls))

    def _install_packages(self, env: str, py: Path, extra: Sequence[str], what: str, cwd: Path) -> None:
        if StepMeter.current is not None:
            try:
                expect_download(self._packages_bytes(env, py))
            except (*NETWORK_ERRORS, subprocess.SubprocessError, zipfile.BadZipFile, LookupError, ValueError) as e:
                say(f"The size of the packages is not known: {e}")
        args = self._environments()[env][2]
        self.must(self.uv("pip", "install", "--python", py, *args, *extra), what, cwd=cwd)

    def _stamped(self, venv: Path, value: str) -> bool:
        stamp = self._stamp(venv)
        return (
            venv_python(venv, self.plat).exists()
            and stamp.is_file()
            and stamp.read_text(encoding="utf-8").strip() == value
        )

    def _new_venv(self, version: str, venv: Path, *extra: str) -> list[str]:
        return self.uv("venv", "--python", version, "--managed-python", "--allow-existing", *extra, venv)

    def refresh_venv_launchers(self) -> list[Path]:
        """Uv's ``python.exe`` in a Windows venv holds the absolute path of its base Python; making the venv again
        over itself writes new launchers and keeps the packages. Returns the venvs where that failed."""
        failed = []
        for venv in sorted(self.runtime.glob("*/.venv")):
            version = venv_version(venv)
            if version is None:
                continue
            cfg = (venv / "pyvenv.cfg").read_text(encoding="utf-8")
            extra = ("--relocatable",) if re.search(r"^relocatable\s*=\s*true", cfg, re.MULTILINE) else ()
            if self.quiet(self._new_venv(version, venv, *extra, "--offline")) != 0:
                failed.append(venv)
        return failed

    def on_runtime_python(self, venv: Path) -> bool:
        """Whether the venv's base Python (pyvenv.cfg ``home``) is one of <runtime>/python; runtimes set up before
        those were there use uv's default folder, which deleting the data folder leaves behind."""
        home = venv_home(venv)
        return home is None or _pathcheck().within(home, self.python_dir)

    def _venv_step(
        self,
        label: str,
        venv: Path,
        version: str,
        stamp_value: str,
        install: Callable[[Path, Sequence[str]], bool],
        cwd: Path,
    ) -> None:
        """Ready, made again on a Python in <runtime>/python (see _rebuild), or installed in place."""
        restore_swapped(venv)
        py = venv_python(venv, self.plat)
        stamped = self._stamped(venv, stamp_value)
        why = self._rebuild_reason(venv, version) if py.exists() else None
        if why:
            self._rebuild(label, venv, version, stamp_value, stamped, install, cwd, why)
            return
        if stamped:
            say(f"{label}: ready.")
            return
        if not py.exists():
            say(f"{label}: creating the Python {version} venv...")
            venv.parent.mkdir(parents=True, exist_ok=True)
            self.must(self._new_venv(version, venv), f"{label}: creating the venv", cwd=cwd)
        if install(py, []):
            self._stamp(venv).write_text(stamp_value, encoding="utf-8")

    def remove_unused_pythons(self) -> None:
        """Pythons in <runtime>/python that no environment and not this setup run on (one an engine venv left when it
        moved to a newer Python)."""
        if not self.python_dir.is_dir():
            return
        keep = {f"{sys.version_info.major}.{sys.version_info.minor}"}
        for venv in (self.engine_venv, self.holos_venv, self.applio / ".venv", *map(self.clone_venv, CLONE_MODELS)):
            if (venv / "pyvenv.cfg").is_file():
                version = venv_version(venv)
                if version is None:
                    return
                keep.add(version)
        found: dict[str, list[Path]] = {}
        for entry in self.python_dir.iterdir():
            match = re.match(r"cpython-(\d+\.\d+)[.-]", entry.name)
            if match and match.group(1) not in keep:
                found.setdefault(match.group(1), []).append(entry)
        for version, entries in sorted(found.items()):
            say(f"Removing Python {version} from {self.python_dir}: no environment uses it any more.")
            try:
                for entry in sorted(entries, key=lambda p: not (p.is_symlink() or _is_junction(p))):
                    if entry.is_symlink() or _is_junction(entry):
                        entry.rmdir() if self.plat == "windows" else entry.unlink()
                    elif entry.is_dir():
                        _rmtree(entry)
            except OSError as error:
                warn(f"Python {version} could not be removed ({error}); it only takes some disk space.")

    def _rebuild_reason(self, venv: Path, version: str) -> str | None:
        if not self.on_runtime_python(venv):
            return f"made from {venv_home(venv)}, outside {self.python_dir}"
        old = venv_version(venv)
        if old is not None and old != version:
            return f"on Python {old}, needs {version}"
        return None

    def _rebuild(
        self,
        label: str,
        venv: Path,
        version: str,
        stamp_value: str,
        keep: bool,
        install: Callable[[Path, Sequence[str]], bool],
        cwd: Path,
        why: str,
    ) -> None:
        """Builds the venv again next to it, from the cache first (``keep``: pinned to the packages it has), and swaps
        it in only once that worked: the old venv stays otherwise."""
        lock = LOCKS / f"{venv.parent.name}.txt"
        locked = (
            {re.split(r"==", line)[0] for line in lock.read_text(encoding="utf-8").split()} if lock.is_file() else set()
        )
        pins = [p for p in self._frozen(venv) if canonical_name(p.split("==")[0]) not in locked] if keep else []
        constraints = self.temp_dir() / f"{venv.parent.name}-constraints.txt"
        constraints.write_text("".join(f"{line}\n" for line in pins), encoding="utf-8")
        say(
            f"{label}: {why}; making it again on Python {version} in {self.python_dir}"
            f"{', with the same packages' if pins else ''}..."
        )
        new = venv.with_name(venv.name + ".new")
        if not (
            self._runtime_python(label, version, cwd)
            and self._build_from_cache(label, new, version, install, constraint_args(constraints) if pins else [], cwd)
        ):
            if new.exists():
                _rmtree(new)
            if not keep:
                raise SetupError(f"{label}: making it again on Python {version} in {self.python_dir} failed.")
            warn(
                f"{label}: could not be made again on Python {version} in {self.python_dir}; the old environment is "
                "kept and still works (the next setup run tries again)."
            )
            return
        if pins:
            now = {line.split("==")[0] for line in self._frozen(new)}
            dropped = [line for line in pins if line.split("==")[0] not in now]
            if dropped:
                say(f"{label}: no longer installed: {', '.join(dropped)}.")
        self._stamp(new).write_text(stamp_value, encoding="utf-8")
        try:
            swap_venv(venv, new)
        except OSError as error:
            if new.exists():
                _rmtree(new)
            raise SetupError(
                f"{label}: the new environment could not replace the old one ({error}); the old one is "
                "kept. Close Mimvox and run setup again."
            ) from None
        say(f"{label}: ready, on {venv_home(venv)}.")

    def _runtime_python(self, label: str, version: str, cwd: Path) -> bool:
        """Python ``version`` in <runtime>/python, downloaded first when it is not there: an offline ``uv venv`` cannot
        fetch it."""
        if (
            self.quiet(
                self.uv("python", "find", "--managed-python", "--system", "--no-python-downloads", version), cwd=cwd
            )
            == 0
        ):
            return True
        say(f"{label}: downloading Python {version} into {self.python_dir}...")
        if self.run(self.uv("python", "install", "--no-bin", "--no-registry", version), cwd=cwd) == 0:
            return True
        say(f"{label}: Python {version} could not be downloaded.")
        return False

    def _build_from_cache(
        self,
        label: str,
        new: Path,
        version: str,
        install: Callable[[Path, Sequence[str]], bool],
        args: Sequence[str],
        cwd: Path,
    ) -> bool:
        """The venv at ``new`` from the package cache (hard links, offline); the packages it lacks are downloaded only
        when that fails."""
        for extra in (["--offline"], []):
            if new.exists():
                _rmtree(new)
            try:
                built = self.run(self._new_venv(version, new, "--relocatable", "--offline"), cwd=cwd) == 0 and install(
                    venv_python(new, self.plat), [*extra, *args]
                )
            except SetupError:
                built = False
            if built:
                return True
            if extra:
                say(
                    f"{label}: not every package is in the cache ({self.data_dir / 'cache' / 'uv'}); downloading the "
                    "missing ones..."
                )
        return False

    def _frozen(self, venv: Path) -> list[str]:
        """Its registry packages, as ``name==version`` lines."""
        out = self.read(self.uv("pip", "freeze", "--python", venv_python(venv, self.plat)), cwd=self.runtime)
        return [line for line in out.splitlines() if PIN.match(line)]

    def _applio_install(self, py: Path, extra: Sequence[str]) -> bool:
        note = self._build_note()
        say(f"Applio environment: installing requirements (torch 2.11{' ' + note if note else ''})...")
        self._install_packages("applio", py, extra, "Installing the Applio requirements", self.applio)
        return True

    def applio_venv(self) -> None:
        self._venv_step(
            "Applio environment",
            self.applio / ".venv",
            APPLIO_PYTHON,
            f"{self._stamp_value(APPLIO_COMMIT)} {lock_stamp('applio')}",
            self._applio_install,
            self.applio,
        )

    def _has(self, repo: Path, files: Sequence[str]) -> bool:
        return all((repo / f).is_file() and (repo / f).stat().st_size > 0 for f in files)

    @property
    def models_dir(self) -> Path:
        return self.runtime / "models"

    def component_paths(self, component: str) -> list[Path]:
        """What ``--remove`` deletes for an optional component."""
        llama = [] if self.components & (set(LLAMA_COMPONENTS) - {component}) else [self.llama_dir]
        return {
            "training": [self.applio],
            "omnivoice": [self.omnivoice_model],
            "translation": [*llama, self.translation_file("translation")],
            "better_translation": [*llama, self.translation_file("better_translation")],
            "native_accent": self._converter_paths(),
            "music_removal": [self.models_dir / ROFORMER_DIR],
            "omniasr": [self.models_dir / OMNIASR_DIR],
            "better_noise_removal": [self.models_dir / ISOLATOR_DIR],
            "ukrainian": [self.holos_venv.parent, self.holos_models],
            "cast": [*llama, self.models_dir / CAST_DIR],
            **{name: [self.clone_venv(name).parent, *self._clone_model_paths(name)] for name in CLONE_MODELS},
        }[component]

    def _converter_paths(self) -> list[Path]:
        old = [self.runtime / OLD_CONVERTER_DIR, self.models_dir / OLD_CONVERTER_DIR]
        if "chatterbox" in self.components:
            return [self.converter_models / CONVERTER_STAMP, *old]
        return [self.converter_models, *old]

    def _clone_model_paths(self, name: str) -> list[Path]:
        folder = self.clone_models_dir(name)
        if name != "chatterbox" or "native_accent" not in self.components or not folder.is_dir():
            return [folder]
        return [path for path in folder.iterdir() if path.name not in (CONVERTER_FILE, CONVERTER_STAMP)]

    def whisper_model(self) -> None:
        py = self.engine_python()
        if not py.exists():
            raise SetupError("The engine environment is missing, so Whisper cannot be fetched.")
        whisper_dir = self.models_dir / "whisper"
        if (whisper_dir / WHISPER_FILE).is_file():
            say("Whisper turbo checkpoint: present.")
        else:
            say("Whisper turbo checkpoint: downloading (resumable)...")
            expect_download(url_bytes(WHISPER_URL))
            fetch_checked(WHISPER_URL, whisper_dir / WHISPER_FILE, WHISPER_SHA256, "the Whisper checkpoint")
        lid = self.models_dir / LID_DIR / LID_FILE
        if not lid.is_file():
            say("Language identification model (fastText lid.176): downloading (about 1 MB)...")
            fetch_checked(LID_URL, lid, LID_SHA256, "the language identification model")

    def denoise_model(self) -> None:
        name, size, sha = DPDFNET
        target = self.models_dir / DPDFNET_DIR / name
        if target.is_file():
            say("Noise removal model (DPDFNet2): present.")
        else:
            say(f"Noise removal model (DPDFNet2): downloading (about {size / 1e6:.0f} MB)...")
            expect_download(size)
            fetch_checked(DPDFNET_URL.format(name), target, sha, "the noise removal model")

    def better_denoise_model(self) -> None:
        name, size, sha = ISOLATOR_GPU
        target = self.models_dir / ISOLATOR_DIR / name
        if target.is_file():
            say("Better noise removal model (Inworld Voice Isolator): present.")
        else:
            say(
                f"Better noise removal model (Inworld Voice Isolator): downloading (about {size / 1e6:.0f} MB, "
                "resumable)..."
            )
            expect_download(size)
            fetch_checked(ISOLATOR_URL.format(name), target, sha, "the better noise removal model")
        (target.parent / ISOLATOR_REALTIME).unlink(missing_ok=True)

    def translation_file(self, component: str) -> Path:
        return self.models_dir / HYMT_DIR / HYMT[component][2]

    def translation_model(self, component: str) -> None:
        repo, revision, file, size, sha256 = HYMT[component]
        target = self.translation_file(component)
        label = "Better translation model (Hy-MT3 7B)" if component == "better_translation" else "Translation model"
        if target.is_file():
            say(f"{label}: present.")
            return
        say(f"{label}: downloading {file} (about {size / 1e9:.1f} GB, resumable)...")
        expect_download(size)
        fetch_checked(
            f"https://huggingface.co/{repo}/resolve/{revision}/{file}", target, sha256, "the translation model"
        )

    def remove_old_models(self) -> None:
        for name in OLD_MODEL_DIRS:
            old = self.models_dir / name
            if old.is_dir():
                say(f"Deleting {old}: another model replaced it.")
                _pathcheck().remove_tree(old, ignore_errors=True)
        _pathcheck().remove_tree(self.runtime / OLD_CONVERTER_DIR, ignore_errors=True)

    @property
    def llama_dir(self) -> Path:
        return self.runtime / LLAMA_DIR

    def llama_build(self) -> tuple[str, str]:
        """The llama.cpp archive for this machine: CUDA with an NVIDIA GPU, Metal on a Mac, Vulkan otherwise (it also
        runs on the CPU)."""
        arch = "arm64" if self.arch == "arm64" else "x64"
        if self.plat == "macos":
            kind = "metal"
        elif self.gpu.backend == "cuda" and arch == "x64":
            kind = "cuda"
        else:
            kind = "vulkan"
        build = LLAMA_BUILDS.get((self.plat, arch, kind))
        if build is None:
            raise SetupError(f"llama.cpp has no prebuilt server for {self.plat} on {arch}.")
        return build

    def has_llama(self) -> bool:
        exe = "llama-server.exe" if self.plat == "windows" else "llama-server"
        stamp = self.llama_dir / LLAMA_STAMP
        try:
            return (self.llama_dir / exe).is_file() and stamp.read_text().strip() == self.llama_build()[0]
        except (OSError, SetupError):
            return False

    def llama_runtime(self) -> None:
        if self.has_llama():
            say("Language model runtime (llama.cpp): present.")
            return
        name, sha256 = self.llama_build()
        say(f"Language model runtime: downloading llama.cpp {LLAMA_RELEASE} ({name})...")
        url = LLAMA_URL.format(release=LLAMA_RELEASE, name=name)
        expect_download(url_bytes(url))
        archive = self.temp_dir() / name
        fetch_checked(url, archive, sha256, "llama.cpp")
        unpack = self.temp_dir() / "llama-unpack"
        _rmtree(unpack)
        unpack.mkdir(parents=True)
        if name.endswith(".zip"):
            with zipfile.ZipFile(archive) as z:
                z.extractall(unpack)  # noqa: S202 - zipfile drops absolute paths and ".." from member names
        else:
            with tarfile.open(archive) as tar:
                tar.extractall(unpack, filter="data")
        entries = list(unpack.iterdir())
        root = entries[0] if len(entries) == 1 and entries[0].is_dir() else unpack
        _rmtree(self.llama_dir)
        shutil.move(str(root), str(self.llama_dir))
        _rmtree(unpack)
        archive.unlink(missing_ok=True)
        (self.llama_dir / LLAMA_STAMP).write_text(name + "\n")
        if not self.has_llama():
            raise SetupError(f"llama-server is missing from {name}.")
        say(f"Language model runtime: installed in {self.llama_dir}.")

    def cast_model(self) -> None:
        target = self.models_dir / CAST_DIR / CAST_FILE
        if target.is_file():
            say("Character voices model (Gemma 4 12B): present.")
            return
        old = self.models_dir / CAST_OLD_DIR / CAST_FILE
        if old.is_file() and old.stat().st_size == CAST_SIZE and sha256_of(old) == CAST_SHA256:
            target.parent.mkdir(parents=True, exist_ok=True)
            old.replace(target)
            with contextlib.suppress(OSError):
                old.parent.rmdir()
            say("Character voices model (Gemma 4 12B): moved from the earlier lyrics folder.")
            return
        say(f"Character voices model: downloading Gemma 4 12B (about {CAST_SIZE / 1e9:.1f} GB, resumable)...")
        expect_download(CAST_SIZE)
        url = f"https://huggingface.co/{CAST_REPO}/resolve/{CAST_REVISION}/{CAST_FILE}"
        fetch_checked(url, target, CAST_SHA256, "the character voices model")

    def separation_model(self) -> None:
        name, size, sha = ROFORMER
        target = self.models_dir / ROFORMER_DIR / name
        if target.is_file():
            say("Music-removal model (Mel-Band RoFormer): present.")
            return
        say(f"Music-removal model (Mel-Band RoFormer): downloading (about {size / 1e6:.0f} MB, resumable)...")
        expect_download(size)
        fetch_checked(ROFORMER_URL.format(name), target, sha, "the music-removal model")

    def has_omniasr(self) -> bool:
        return all((self.models_dir / OMNIASR_DIR / name).is_file() for name, _size, _sha in OMNIASR_FILES)

    def omniasr_model(self) -> None:
        if self.has_omniasr():
            say("Speech recognition model (Omnilingual ASR): present.")
            return
        say("Speech recognition model (Omnilingual ASR): downloading (resumable)...")
        expect_download(sum(size for _name, size, _sha in OMNIASR_FILES))
        for name, _size, sha in OMNIASR_FILES:
            target = self.models_dir / OMNIASR_DIR / name
            if not target.is_file():
                fetch_checked(OMNIASR_URL.format(name), target, sha, "the speech recognition model")

    def has_zero_shot_vc(self) -> bool:
        return self._has(self.converter_models, (CONVERTER_FILE, CONVERTER_STAMP))

    def zero_shot_vc_runtime(self) -> None:
        py = self.engine_python()
        if not py.exists():
            raise SetupError("The engine environment is missing, so the voice converter cannot be installed.")
        spec = CLONE_MODELS["chatterbox"]
        target = self.converter_models
        stamp = target / CONVERTER_STAMP
        stamp_value = f"{spec['repo']}@{spec['revision']} {' '.join(CONVERTER_NO_DEPS)}"
        if self.has_zero_shot_vc() and stamp.read_text(encoding="utf-8").strip() == stamp_value:
            say("Voice converter: present.")
            return
        say("Voice converter: adding its packages to the engine environment...")
        self._converter_install(py, [])
        if self.skip_models:
            return
        target.mkdir(parents=True, exist_ok=True)
        say(f"Voice converter: downloading {CONVERTER_FILE} from {spec['repo']} (resumable)...")
        expect_download(self.step_bytes("zero_shot_vc"))
        script = (
            "import sys; from huggingface_hub import hf_hub_download\n"
            "hf_hub_download(sys.argv[1], sys.argv[4], revision=sys.argv[2], local_dir=sys.argv[3])"
        )
        self.must(
            [py, "-I", "-c", script, spec["repo"], spec["revision"], target, CONVERTER_FILE],
            "Downloading the voice converter",
            cwd=self.runtime,
            extra_env={"HF_HUB_DISABLE_XET": "1"},
            retry=True,
        )
        if not self._has(target, (CONVERTER_FILE,)):
            raise SetupError(
                f"The {spec['repo']} download finished but {CONVERTER_FILE} is missing; run this again.",
                kind="incomplete",
            )
        stamp.write_text(stamp_value, encoding="utf-8")
        say("Voice converter: ready.")

    def _engine_install(self, py: Path, extra: Sequence[str]) -> bool:
        """False when only the Ukrainian stress dictionary is missing."""
        note = self._build_note()
        say(f"Engine environment: installing torch 2.11{f' ({note})' if note else ''}, OmniVoice, Whisper...")
        self._install_packages("engine", py, extra, "Installing the engine environment", self.runtime)
        if (
            self.run(
                self.uv("pip", "install", "--python", py, "--no-deps", *ENGINE_NO_DEPS, *lock_args("engine"), *extra),
                cwd=self.runtime,
            )
            != 0
        ):
            warn(
                "The Ukrainian stress dictionary could not be installed (the next setup run tries again); Ukrainian "
                "speech works without automatic stress."
            )
            return False
        return True

    def _converter_install(self, py: Path, extra: Sequence[str]) -> None:
        self.must(
            self.uv("pip", "install", "--python", py, "--no-deps", *CONVERTER_NO_DEPS, *lock_args("engine"), *extra),
            "Installing the voice converter's packages",
            cwd=self.runtime,
        )

    def engine_env(self) -> None:
        stamp_value = (
            f"{' '.join(ENGINE_TORCH)} {' '.join(engine_packages())} {' '.join(ENGINE_NO_DEPS)} "
            f"{self._device_stamp()} {self.plat} {lock_stamp('engine')}"
        )

        def install(py: Path, extra: Sequence[str]) -> bool:
            done = self._engine_install(py, extra)
            if self.zero_shot_vc and py != self.engine_python():  # a rebuild: keep the converter's packages too
                self._converter_install(py, extra)
            return done

        self._venv_step("Engine environment", self.engine_venv, ENGINE_PYTHON, stamp_value, install, self.runtime)
        if self.gpu.backend == "xpu" and self.engine_python().exists():
            info = self._torch_info(self.engine_python())
            if info and info.get("xpu"):
                self.gpu.vram_gb = round(info.get("memory_gb", 0.0), 1) or self.gpu.vram_gb
            elif self.force_backend == "xpu":
                warn("PyTorch cannot use an Intel GPU here; --backend xpu keeps its XPU build all the same.")
            else:
                say(
                    "PyTorch cannot use the Intel GPU (its driver may be missing or too old), so Mimvox is set up for "
                    "the CPU instead."
                )
                self.gpu = Gpu("cpu")
                self.xpu_unusable = True
                self.engine_env()
                return
        self.nltk_data()

    def nltk_data(self) -> None:
        r"""g2p_en's NLTK data into <venv>/nltk_data, which NLTK searches (sys.prefix) on every OS. Its import fetches
        the data only when NLTK finds none, also in the shared %APPDATA%\\nltk_data or ~/nltk_data."""
        target = self.engine_venv / NLTK_DIR
        missing = [
            name for kind, name in NLTK_PACKAGES if not any((target / kind / f).exists() for f in (name, f"{name}.zip"))
        ]
        py = self.engine_python()
        if not missing or not py.exists():
            return
        say(f"Engine environment: downloading NLTK's {', '.join(missing)} (a few MB) to {target}...")
        script = (
            "import sys, nltk\n"
            "ok = [nltk.download(name, download_dir=sys.argv[1], quiet=True) for name in sys.argv[2:]]\n"
            "sys.exit(0 if all(ok) else 1)"
        )
        if self.run([py, "-I", "-c", script, target, *missing], cwd=self.runtime, retry="NLTK's data") != 0:
            warn(
                "NLTK's data could not be downloaded (the next setup run tries again); until then the recording-text "
                "analysis uses NLTK data found elsewhere or a simpler method."
            )

    def holos_env(self) -> None:
        stamp_value = (
            f"{' '.join(ENGINE_TORCH)} {' '.join(HOLOS_PACKAGES)} {' '.join(HOLOS_NO_DEPS)} "
            f"{self._device_stamp()} {self.plat} {lock_stamp('holos')}"
        )
        self._venv_step(
            "Ukrainian speech environment",
            self.holos_venv,
            HOLOS_PYTHON,
            stamp_value,
            self._holos_install,
            self.runtime,
        )

    def _holos_install(self, py: Path, extra: Sequence[str]) -> bool:
        note = self._build_note()
        say(f"Ukrainian speech environment: installing torch 2.11{f' ({note})' if note else ''}, HolosTTS, Stanza...")
        self._install_packages("holos", py, extra, "Installing the Ukrainian speech environment", self.runtime)
        self.must(
            self.uv("pip", "install", "--python", py, "--no-deps", *HOLOS_NO_DEPS, *lock_args("holos"), *extra),
            "Installing the Ukrainian stress dictionary",
            cwd=self.runtime,
        )
        return True

    def clone_env(self, name: str) -> None:
        spec = CLONE_MODELS[name]
        label = f"{spec['label']} environment"
        stamp_value = (
            f"{' '.join(ENGINE_TORCH)} {' '.join((*spec['packages'], *spec.get('no_deps', ())))} "
            f"{self._device_stamp()} {self.plat} {lock_stamp(name)}"
        )

        def install(py: Path, extra: Sequence[str]) -> bool:
            note = self._build_note()
            say(f"{label}: installing torch 2.11{f' ({note})' if note else ''} and {spec['packages'][0]}...")
            self._install_packages(name, py, extra, f"Installing the {label}", self.runtime)
            if spec.get("no_deps"):
                self.must(
                    self.uv("pip", "install", "--python", py, "--no-deps", *spec["no_deps"], *lock_args(name), *extra),
                    f"Installing {spec['label']}",
                    cwd=self.runtime,
                )
            return True

        self._venv_step(label, self.clone_venv(name), ENGINE_PYTHON, stamp_value, install, self.runtime)

    def clone_models_step(self, name: str) -> None:
        spec = CLONE_MODELS[name]
        py = self.clone_python(name)
        if not py.exists():
            raise SetupError(f"The {spec['label']} environment is missing, so its model cannot be fetched.")
        target = self.clone_models_dir(name)
        stamp = target / CLONE_STAMP
        downloads = clone_downloads(spec)
        stamp_value = " + ".join(
            (*(f"{part['repo']}@{part['revision']}" for part in downloads), *filter(None, [spec.get("after")]))
        )
        if (
            self._has(target, spec["required"])
            and stamp.is_file()
            and stamp.read_text(encoding="utf-8").strip() == stamp_value
        ):
            say(f"{spec['label']} model: present.")
            return
        expect_download(self._clone_models_bytes(name))
        script = (
            "import sys; from huggingface_hub import snapshot_download\n"
            "snapshot_download(sys.argv[1], revision=sys.argv[2], local_dir=sys.argv[3], "
            "allow_patterns=sys.argv[4:] or None)"
        )
        for part in downloads:
            folder = target / part.get("folder", "")
            folder.mkdir(parents=True, exist_ok=True)
            say(f"{spec['label']}: downloading {part['repo']} (resumable)...")
            self.must(
                [py, "-I", "-c", script, part["repo"], part["revision"], folder, *part["files"]],
                f"Downloading {part['repo']}",
                cwd=self.runtime,
                extra_env={"HF_HUB_DISABLE_XET": "1"},
                retry=True,
            )
        if not self._has(target, spec["required"]):
            raise SetupError(
                f"The {spec['repo']} download finished but files are missing; run this again.", kind="incomplete"
            )
        if spec.get("after"):
            self.must(
                [py, "-I", "-c", spec["after"]],
                f"Preparing {spec['label']}",
                cwd=self.runtime,
                extra_env={"PKUSEG_HOME": str(target / "pkuseg"), "HF_HOME": str(target / "hf-home")},
            )
        stamp.write_text(stamp_value, encoding="utf-8")
        say(f"{spec['label']}: ready.")

    def holos_models_step(self) -> None:
        py = self.holos_python()
        if not py.exists():
            raise SetupError("The Ukrainian speech environment is missing, so its models cannot be fetched.")
        target = self.holos_models
        stamp = target / HOLOS_STAMP
        stanza_dir = target / HOLOS_STANZA
        stamp_value = f"{HOLOS_REPO}@{HOLOS_REVISION} stanza {HOLOS_STANZA_PROCESSORS}"
        if (
            self._has(target, HOLOS_FILES)
            and stamp.is_file()
            and stamp.read_text(encoding="utf-8").strip() == stamp_value
        ):
            say("Ukrainian speech models: present.")
            return
        target.mkdir(parents=True, exist_ok=True)
        if not self._has(target, HOLOS_FILES):
            say(f"Ukrainian speech: downloading {HOLOS_REPO} (resumable)...")
            expect_download(self._holos_models_bytes())
            code = self.run(
                [
                    py,
                    "-I",
                    "-m",
                    "huggingface_hub.cli.hf",
                    "download",
                    HOLOS_REPO,
                    *HOLOS_FILES,
                    "--revision",
                    HOLOS_REVISION,
                    "--local-dir",
                    target,
                ],
                cwd=self.runtime,
                extra_env={"HF_HUB_DISABLE_XET": "1"},
                retry=f"Downloading {HOLOS_REPO}",
            )
            if code != 0:
                script = (
                    "import sys; from huggingface_hub import hf_hub_download\n"
                    "for f in sys.argv[4:]:\n"
                    "    hf_hub_download(sys.argv[1], f, revision=sys.argv[2], local_dir=sys.argv[3])"
                )
                self.must(
                    [py, "-I", "-c", script, HOLOS_REPO, HOLOS_REVISION, target, *HOLOS_FILES],
                    f"Downloading {HOLOS_REPO}",
                    cwd=self.runtime,
                    extra_env={"HF_HUB_DISABLE_XET": "1"},
                    retry=True,
                )
            if not self._has(target, HOLOS_FILES):
                raise SetupError(
                    "The HolosTTS download finished but files are missing; run this again.", kind="incomplete"
                )
        say("Ukrainian speech: downloading Stanza's Ukrainian models...")
        script = (
            "import sys, stanza; stanza.download('uk', model_dir=sys.argv[1], processors=sys.argv[2], "
            "logging_level='WARN')"
        )
        self.must(
            [py, "-I", "-c", script, stanza_dir, HOLOS_STANZA_PROCESSORS],
            "Downloading Stanza's Ukrainian models",
            cwd=self.runtime,
            retry=True,
        )
        if not (stanza_dir / "resources.json").is_file() or not (stanza_dir / "uk" / "pos").is_dir():
            raise SetupError("Stanza's Ukrainian models are incomplete; run this again.")
        stamp.write_text(stamp_value, encoding="utf-8")
        say("Ukrainian speech (HolosTTS): ready.")

    def omnivoice_models(self) -> None:
        py = self.engine_python()
        if not py.exists():
            raise SetupError("The engine environment is missing, so the OmniVoice model cannot be fetched.")
        target = self.omnivoice_model
        if self._has(target, OMNIVOICE_REQUIRED):
            say("OmniVoice model: present.")
        else:
            say(f"OmniVoice model: downloading {OMNIVOICE_REPO} (resumable)...")
            target.mkdir(parents=True, exist_ok=True)
            expect_download(hf_bytes(OMNIVOICE_REPO, target, revision=OMNIVOICE_REVISION))
            code = self.run(
                [
                    py,
                    "-I",
                    "-m",
                    "huggingface_hub.cli.hf",
                    "download",
                    OMNIVOICE_REPO,
                    "--revision",
                    OMNIVOICE_REVISION,
                    "--local-dir",
                    target,
                ],
                cwd=self.runtime,
                extra_env={"HF_HUB_DISABLE_XET": "1"},
                retry=f"Downloading {OMNIVOICE_REPO}",
            )
            if code != 0:
                script = (
                    "import sys; from huggingface_hub import snapshot_download; "
                    "snapshot_download(sys.argv[1], revision=sys.argv[2], local_dir=sys.argv[3])"
                )
                self.must(
                    [py, "-I", "-c", script, OMNIVOICE_REPO, OMNIVOICE_REVISION, target],
                    "Downloading the OmniVoice model",
                    cwd=self.runtime,
                    extra_env={"HF_HUB_DISABLE_XET": "1"},
                    retry=True,
                )
            if not self._has(target, OMNIVOICE_REQUIRED):
                raise SetupError(
                    "The OmniVoice download finished but files are missing; run this again.", kind="incomplete"
                )

    def applio_required(self) -> tuple[str, ...]:
        return APPLIO_REQUIRED + (APPLIO_WINDOWS_REQUIRED if self.plat == "windows" else ())

    def applio_models(self) -> None:
        if not self.rvc_python().exists():
            raise SetupError("The Applio environment is missing, so its models cannot be fetched.")
        if self._has(self.applio, self.applio_required()):
            say("Applio prerequisites: present.")
            return
        say("Applio prerequisites: downloading pretrained HiFi-GAN, rmvpe, contentvec...")
        expect_download(self._applio_models_bytes())
        self.must(
            [self.rvc_python(), "core.py", "prerequisites", "--pretraineds-hifigan", "--models", "--exe"],
            "Downloading the Applio prerequisites",
            cwd=self.applio,
            retry=True,
        )
        if not self._has(self.applio, self.applio_required()):
            raise SetupError(
                "The Applio prerequisites finished but files are missing; run this again.", kind="incomplete"
            )

    def write_runtime_toml(self) -> None:
        if not self.engine_python().exists():
            raise SetupError(f"runtime.toml not written: the engine interpreter {self.engine_python()} does not exist.")
        training = "training" in self.components and self.rvc_python().exists()
        ukrainian = "ukrainian" in self.components and self.holos_python().exists()
        clones = [n for n in CLONE_MODELS if n in self.components and self.clone_python(n).exists()]
        if "training" in self.components and not training:
            warn(f"Voice training is not ready (no {self.rvc_python()}): runtime.toml leaves it out; run setup again.")
        text = (
            "# Written by tools/setup/setup.py; setup rewrites it on every run.\n"
            "[python]\n"
            f"engine = {toml_str(self.engine_python())}\n"
            + (f"rvc = {toml_str(self.rvc_python())}\n" if training else "")
            + (f"holos = {toml_str(self.holos_python())}\n" if ukrainian else "")
            + "".join(f"{n} = {toml_str(self.clone_python(n))}\n" for n in clones)
            + "\n[paths]\n"
            + (f"applio = {toml_str(self.applio)}\n" if training else "")
            + (f"omnivoice_model = {toml_str(self.omnivoice_model)}\n" if "omnivoice" in self.components else "")
            + (f"converter_model = {toml_str(self.converter_models)}\n" if self.zero_shot_vc else "")
            + (f"holos_model = {toml_str(self.holos_models)}\n" if ukrainian else "")
            + "".join(f"{n}_model = {toml_str(self.clone_models_dir(n))}\n" for n in clones)
            + "\n[device]\n"
            f'backend = "{self.gpu.backend}"\n'
        )
        if self.gpu.vendor:
            text += f'vendor = "{self.gpu.vendor}"\n'
        if self.gpu.backend in GPU_BACKENDS:
            text += f"name = {toml_str(self.gpu.name)}\nvram_gb = {self.gpu.vram_gb}\n"
            if self.gpu.arch:
                text += f"arch = {toml_str(self.gpu.arch)}\n"
        if self.xpu_unusable:
            text += 'cpu_fallback = ["all"]\n'
        # What this runtime was set up for: the app asks for setup again when it needs a newer one.
        chosen = ", ".join(f'"{c}"' for c in COMPONENTS if c in self.components)
        text += f"\n[setup]\nruntime_version = {runtime_version()}\ncomponents = [{chosen}]\n"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        tmp = self.runtime_toml.with_suffix(".toml.tmp")
        tmp.write_text(text, encoding="utf-8", newline="\n")
        tmp.replace(self.runtime_toml)
        say(f"Wrote {self.runtime_toml}")
        self.write_location()

    def write_location(self) -> None:
        """``location.toml`` names the data dir only when it is not the default one; a stale pointer is removed."""
        path = location_file(self.plat)
        if _pathcheck().same(self.data_dir, real(default_data_dir(self.plat))):
            try:
                path.unlink()
                say(f"Removed {path} (the data directory is the default again).")
            except OSError:
                pass
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".toml.tmp")
            tmp.write_text(f"data_dir = {toml_str(self.data_dir)}\n", encoding="utf-8", newline="\n")
            tmp.replace(path)
            say(f"Wrote {path} (tells the app where the data directory is).")
        except OSError as error:
            warn(f"could not write {path}: {error}. Set {DATA_ENV} to {self.data_dir} before starting the app.")

    def offer_legacy_removal(self, confirmed: bool) -> None:
        """``runtime/index-tts`` (~19 GB) is deleted only on ``--remove-indextts`` or "y" at the prompt, never
        automatically."""
        legacy = self.legacy_indextts
        if not legacy.is_dir():
            return
        if not confirmed:
            if self.assume_yes or not sys.stdin.isatty():
                say(
                    f"{legacy} (IndexTTS-2.5, about 19 GB) is no longer used. Delete it yourself, or run setup with "
                    "--remove-indextts."
                )
                return
            try:
                answer = input(f"[setup] {legacy} (IndexTTS-2.5, about 19 GB) is no longer used. Delete it now? [y/N] ")
            except EOFError:
                answer = ""
            if answer.strip().lower() not in ("y", "yes"):
                say("Kept it. Run setup with --remove-indextts to delete it later.")
                return
        say(f"Deleting {legacy}...")
        _pathcheck().remove_tree(legacy, ignore_errors=True)
        if legacy.exists():
            warn(f"Could not delete everything in {legacy} (a file in use?); delete the rest by hand.")
        else:
            say("Deleted.")

    def quick_check(self) -> list[str]:
        """Verify an existing setup without loading a model: files, interpreters, torch and the GPU, for the
        components it has."""
        problems: list[str] = []
        training = "training" in self.components
        pythons = [("engine", "Engine", self.engine_python())]
        if training:
            pythons.append(("rvc", "Applio", self.rvc_python()))
        if "ukrainian" in self.components:
            pythons.append(("holos", "Ukrainian speech", self.holos_python()))
        for name, spec in CLONE_MODELS.items():
            if name in self.components:
                pythons.append((name, spec["label"], self.clone_python(name)))
        if not self.runtime_toml.is_file():
            problems.append(f"{self.runtime_toml} is missing.")
        else:
            say(f"runtime.toml: {self.runtime_toml}")
            text = self.runtime_toml.read_text(encoding="utf-8")
            for key, _label, path in pythons:
                if toml_str(path) not in text:
                    problems.append(f"runtime.toml does not point [python] {key} at {path}.")
        if training:
            if outdated := self._outdated_applio():
                problems.append(f"Applio: {len(outdated)} files are missing or not this version's.")
            else:
                say("Applio: up to date.")
        checks = (
            [("OmniVoice model", self.omnivoice_model, OMNIVOICE_REQUIRED)] if "omnivoice" in self.components else []
        )
        if training:
            checks.insert(0, ("Applio prerequisites", self.applio, self.applio_required()))
        if "ukrainian" in self.components:
            checks.append(("Ukrainian speech models", self.holos_models, (*HOLOS_FILES, HOLOS_STAMP)))
        for name, spec in CLONE_MODELS.items():
            if name in self.components:
                checks.append((f"{spec['label']} model", self.clone_models_dir(name), (*spec["required"], CLONE_STAMP)))
        for label, folder, files in checks:
            missing = [f for f in files if not (folder / f).is_file()]
            if missing:
                problems.append(f"{label}: missing {', '.join(missing)} in {folder}")
            else:
                say(f"{label}: all files present.")
        for _key, label, py in pythons:
            problems += self._check_torch(label, py)
        if self.engine_python().exists():
            out = (
                self.read(
                    [
                        self.engine_python(),
                        "-I",
                        "-c",
                        "import omnivoice, num2words, transformers; print(transformers.__version__)",
                    ]
                )
                .strip()
                .splitlines()
            )
            if out:
                say(f"Engine environment: OmniVoice + num2words, transformers {out[-1]}.")
            else:
                problems.append("The engine environment cannot import omnivoice / num2words / transformers.")
        if self.legacy_indextts.is_dir():
            say(
                f"Note: {self.legacy_indextts} (IndexTTS-2.5, about 19 GB) is no longer used and can be deleted "
                "(setup --remove-indextts)."
            )
        problems += self._check_media()
        return problems

    def _check_media(self) -> list[str]:
        problems: list[str] = []
        has = self.components.__contains__
        exe = ".exe" if self.plat == "windows" else ""
        portable = all((self.ffmpeg_dir() / f"{name}{exe}").is_file() for name in ("ffmpeg", "ffprobe"))
        if self.plat == "windows":
            found = portable or all((self.applio / name).is_file() for name in APPLIO_WINDOWS_REQUIRED)
        else:
            found = portable or bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
        if found:
            say("ffmpeg and ffprobe: present.")
        else:
            where = ("the Applio folder" if self.plat == "windows" else "PATH") + f" or {self.ffmpeg_dir()}"
            problems.append(f"ffmpeg / ffprobe not found in {where}: audio and video files cannot be read or exported.")
        py = self.engine_python()
        if py.exists():
            out = self.read([py, "-c", "import whisper; print(whisper.__version__)"]).strip().splitlines()
            if out:
                say(f"openai-whisper {out[-1]} (Redub transcription).")
            else:
                problems.append("openai-whisper is missing from the engine environment (Redub transcription).")
        for component, label in (("translation", "Translation"), ("better_translation", "Better translation")):
            if has(component) and not self.translation_file(component).is_file():
                say(f"{label} model: not downloaded yet (run setup again to add it).")
        if any(map(has, LLAMA_COMPONENTS)) and not self.has_llama():
            say("Language model runtime (llama.cpp): not installed yet (run setup again to add it).")
        if not (self.models_dir / "whisper" / WHISPER_FILE).is_file():
            say("Whisper turbo checkpoint: not downloaded yet (setup fetches it; otherwise the first Redub does).")
        if not (self.models_dir / DPDFNET_DIR / DPDFNET[0]).is_file():
            say("Noise removal model: not downloaded yet (run setup again to add it).")
        if has("better_noise_removal") and not (self.models_dir / ISOLATOR_DIR / ISOLATOR_GPU[0]).is_file():
            say("Better noise removal model: not downloaded yet (run setup again to add it).")
        if has("omniasr") and not self.has_omniasr():
            say("Omnilingual ASR: not downloaded yet (run setup again to add it).")
        if has("music_removal"):
            separator = self.models_dir / ROFORMER_DIR / ROFORMER[0]
            if separator.is_file():
                say("Music-removal model (Mel-Band RoFormer): present.")
            else:
                say(
                    f"Music-removal model: not downloaded yet ({separator}); media files are used with their music "
                    "until setup fetches it."
                )
        if has("native_accent"):
            if self.has_zero_shot_vc():
                say("Voice converter: present.")
            else:
                say("Voice converter: not installed (untrained voices have no native accent until setup installs it).")
        return problems

    def _torch_info(self, py: Path) -> dict | None:
        out = self.read([py, "-c", TORCH_PROBE]).strip().splitlines()
        return json.loads(out[-1]) if out else None

    def _check_torch(self, label: str, py: Path) -> list[str]:
        backend = self.gpu.backend
        if not py.exists():
            return [f"{label} interpreter missing: {py}"]
        info = self._torch_info(py)
        if info is None:
            return [f"{label}: importing torch failed with {py}."]
        gpu = info["cuda"] or info.get("xpu", False)
        wanted = {"cuda": info["cuda"], "rocm": info["cuda"], "xpu": info.get("xpu", False), "mps": info["mps"]}
        detail = info["name"] if gpu else ("mps" if info["mps"] else "cpu")
        say(f"{label}: torch {info['torch']}, device {detail}.")
        if backend == "rocm" and not info["hip"]:
            return [f"{label}: torch {info['torch']} is not the ROCm build; run setup again to reinstall it."]
        if not wanted.get(backend, True) and backend == "rocm":
            hint = (
                "or the AMD Adrenalin driver may be too old for ROCm"
                if self.plat == "windows"
                else "or /dev/kfd may be inaccessible"
            )
            return [
                (
                    f"{label}: the ROCm build of torch cannot use {self.gpu.name or 'the AMD GPU'}. The card may be "
                    "too old for these "
                    f"ROCm wheels, {hint}; run setup with --cpu to use the CPU."
                )
            ]
        if not wanted.get(backend, True) and backend == "xpu":
            return [
                (
                    f"{label}: the XPU build of torch cannot use {self.gpu.name or 'the Intel GPU'}; its driver may be "
                    "missing or too old. Run setup with --cpu to use the CPU."
                )
            ]
        if not wanted.get(backend, True):
            return [f"{label}: torch {info['torch']} cannot use the {backend} backend."]
        if (
            self.plat == "windows"
            and backend in ("rocm", "xpu")
            and self.gpu.name
            and gpu_name_key(info["name"]) != gpu_name_key(self.gpu.name)
        ):
            return [
                (
                    f"{label}: the first GPU torch uses is {info['name']}, not {self.gpu.name}; turn the other GPU off "
                    "in the Device Manager, or run setup with --cpu to use the CPU."
                )
            ]
        return []

    def ready_lines(self) -> list[str]:
        binary = self.root / "target" / "release" / (BIN_NAME + (".exe" if self.plat == "windows" else ""))
        lines = ["Start the app with:"]
        if not _pathcheck().same(self.data_dir, real(default_data_dir(self.plat))):
            lines.insert(0, f"The app finds the data directory {self.data_dir} through {location_file(self.plat)}.")
        app = self.root / "crates" / "desktop"
        if not (app / "Cargo.toml").is_file():
            return [
                *lines[:-1],
                "Setup is finished: an open Mimvox window goes on by itself; on a server, start mimvox-server.",
            ]
        if binary.exists():
            lines.append(f'  "{binary}"' if self.plat == "windows" else f"  {shlex_quote(str(binary))}")
        elif self.plat == "windows":
            lines.append(f'  cd /d "{app}" && cargo run --release')
        else:
            lines.append(f"  cd {shlex_quote(str(app))} && cargo run --release")
        return lines


def fetch_checked(url: str, target: Path, sha256: str, label: str) -> None:
    """Through a ``.part`` file a later run continues (an HTTP range request), checked against ``sha256`` before the
    rename."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")

    def attempt() -> None:
        have = part.stat().st_size if part.is_file() else 0
        # ffmpeg.martin-riedl.de refuses urllib's own User-Agent (HTTP 403).
        headers = {"User-Agent": "mimvox-setup"} | ({"Range": f"bytes={have}-"} if have else {})
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                resumed = have > 0 and response.status == 206
                done = have if resumed else 0
                total = done + int(response.headers.get("Content-Length") or 0)
                step = max(total // 10, 1)
                next_note = (done // step + 1) * step
                with part.open("ab" if resumed else "wb") as handle:
                    for block in iter(lambda: response.read(1 << 20), b""):
                        handle.write(block)
                        done += len(block)
                        if total and next_note <= done < total:
                            say(f"  {100 * done // total}% of {total / 1e9:.1f} GB")
                            next_note = (done // step + 1) * step
                check_complete(response, done - (have if resumed else 0))
        except urllib.error.HTTPError as error:
            if error.code != 416:  # 416: the .part is already complete
                raise

    try:
        with_retries(f"Downloading {label}", attempt)
    except NETWORK_ERRORS as error:
        raise SetupError(f"Downloading {label} failed ({error}); run setup again to resume.") from error
    digest = hashlib.sha256()
    with part.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    if digest.hexdigest() != sha256:
        part.unlink()
        raise SetupError(f"The download of {label} is corrupt (checksum mismatch); run setup again.", kind="incomplete")
    part.replace(target)
    say(f"Saved {target}.")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def shlex_quote(text: str) -> str:
    import shlex

    return shlex.quote(text)


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="setup", description="Full setup of Mimvox: toolchains, runtime, models, runtime.toml."
    )
    parser.add_argument(
        "--data-dir",
        metavar="DIR",
        help=f"data directory (default: ${DATA_ENV}, else asked for; the default is the local app data "
        f"dir + {APP_DIR_NAME}, or the one in location.toml)",
    )
    parser.add_argument(
        "--skip-toolchain", action="store_true", help="do not install Rust / compilers / system packages"
    )
    parser.add_argument(
        "--components",
        metavar="LIST",
        help=f"what to install, comma separated ({', '.join(COMPONENTS)}; speech is always included). "
        "Default: what an earlier run installed, else everything but better_noise_removal (better_translation only "
        "with a GPU)",
    )
    parser.add_argument("--add", metavar="LIST", help="install these components in addition to the installed ones")
    parser.add_argument(
        "--remove",
        metavar="LIST",
        help="delete these optional components from the runtime and leave the rest as it is (speech and the last "
        "voice-cloning model cannot be removed)",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="run by the app: no questions and no system packages (no sudo; implies --yes and "
        "--skip-toolchain), plus '@@mimvox {json}' progress lines for its setup screen",
    )
    parser.add_argument("--skip-models", action="store_true", help="set the environments up but download no models")
    backend = parser.add_mutually_exclusive_group()
    backend.add_argument(
        "--cpu", action="store_true", help="ignore any GPU and set up the CPU backend; later runs keep it until --gpu"
    )
    backend.add_argument(
        "--gpu",
        action="store_true",
        help="use this machine's GPU also when the runtime was set up with --cpu (default: keep the "
        "backend runtime.toml records, else detect the GPU)",
    )
    backend.add_argument(
        "--backend",
        choices=("cuda", "rocm", "xpu", "cpu"),
        help="set up this PyTorch build without looking for a GPU that runs it (cuda: NVIDIA, rocm: AMD, "
        "xpu: Intel), for a GPU setup does not find; later runs keep it until --gpu",
    )
    parser.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="do not ask for confirmation (then --data-dir is required: no silent default)",
    )
    parser.add_argument("--force", action="store_true", help="continue even when the drive has too little free space")
    parser.add_argument(
        "--quick-check",
        action="store_true",
        help="verify an existing setup (files, interpreters, torch on the GPU) and download nothing",
    )
    parser.add_argument(
        "--sizes", action="store_true", help="with --gui: only tell the size of every component, install nothing"
    )
    parser.add_argument(
        "--runtime-toml-only",
        action="store_true",
        help="only (re)write runtime.toml for a runtime that already exists in the data directory",
    )
    parser.add_argument(
        "--move-to",
        metavar="DIR",
        help="move the installed data directory (from --data-dir, location.toml or the default) to "
        "DIR: renames on the same volume, else copies with '[move] 37%% 11.4/31.0 GB' progress "
        "lines, fixes the paths inside the virtual environments, rewrites runtime.toml and "
        "location.toml, checks the result and only then deletes the old copy",
    )
    parser.add_argument("--no-check", action="store_true", help="with --move-to: skip the quick check (testing)")
    parser.add_argument(
        "--better-translation",
        choices=("auto", "yes", "no"),
        default="auto",
        help="the optional better translation model (Hy-MT3 7B): "
        "auto = only with an NVIDIA, AMD or Intel GPU (default), yes = also without one, "
        "no = never",
    )
    parser.add_argument(
        "--no-zero-shot-vc",
        action="store_true",
        help="leave out the voice converter that gives voices that are not trained a native accent",
    )
    parser.add_argument(
        "--remove-indextts",
        action="store_true",
        help="delete <data>/runtime/index-tts (the IndexTTS-2.5 runtime of earlier versions, about "
        "19 GB) without asking; without this flag setup only offers it in an interactive terminal",
    )
    return parser.parse_args(argv)


def packaged_uv() -> Path | None:
    """The uv the installers carry. Linux has it gzipped; it goes where the app unpacks it too."""
    folder = Path(__file__).resolve().parents[2] / "bin"
    plain = folder / ("uv.exe" if os.name == "nt" else "uv")
    if plain.is_file():
        return plain
    packed = folder / "uv.gz"
    if not packed.is_file():
        return None
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / BIN_NAME / f"uv-{packed.stat().st_size}"
    target = cache / "uv"
    if not target.is_file():
        cache.mkdir(parents=True, exist_ok=True)
        part = cache / "uv.part"
        with gzip.open(packed) as source, part.open("wb") as out:
            shutil.copyfileobj(source, out)
        part.chmod(0o755)
        part.replace(target)
    return target


def find_uv() -> str:
    installed = os.environ.get(UV_ENV)
    found = (installed and _pathcheck().program(installed)) or _pathcheck().program("uv") or packaged_uv()
    if found:
        return str(found)
    raise SetupError("uv was not found; run setup.sh / setup.cmd, which installs it.")


def choose_data_dir(args: argparse.Namespace, plat: str) -> Path:
    """``--data-dir`` > ``$MIMVOX_DATA`` > ask: a full setup never picks a place silently. Only ``--quick-check`` and
    ``--runtime-toml-only`` fall back to location.toml or the default directory."""
    explicit = args.data_dir or os.environ.get(DATA_ENV)
    if explicit:
        chosen = usable_data_dir(real(typed_folder(explicit)))
    elif args.quick_check or args.runtime_toml_only or args.remove:
        chosen = remembered_data_dir(plat)
    elif not args.yes and sys.stdin.isatty():
        chosen = ask_data_dir(plat, remembered_data_dir(plat))
    else:
        raise SetupError(
            "no install location given: pass --data-dir DIR (setup needs many GB, "
            "so the place is never chosen silently), or run it in a terminal "
            "without --yes to be asked."
        )
    if explicit and not (args.quick_check or args.runtime_toml_only or args.remove):
        check_path_length(chosen, plat)
    return chosen


def remembered_data_dir(plat: str) -> Path:
    """The folder location.toml names, else the default one, read when it is used."""
    return usable_data_dir(real((read_location(plat) or default_data_dir(plat)).expanduser()))


def _pathcheck() -> ModuleType:
    """The engine's checks of a path with the system (its ``pathcheck.py``, standard library only), under the name
    move_runtime.py finds it by."""
    if "mimvox_pathcheck" not in sys.modules:
        path = Path(__file__).absolute().parents[2] / "engine" / "src" / "mimvox_engine" / "pathcheck.py"
        spec = importlib.util.spec_from_file_location("mimvox_pathcheck", path)
        module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
        spec.loader.exec_module(module)  # type: ignore[union-attr]
        sys.modules["mimvox_pathcheck"] = module
    return sys.modules["mimvox_pathcheck"]


def checkout() -> Path:
    """The folder setup was started from, as the system completes it."""
    return real(Path(__file__)).parents[2]


def _kind(refused: Exception) -> str:
    return "path_long" if getattr(refused, "key", None) == _pathcheck().TOO_LONG else "path"


def usable_data_dir(folder: Path, moved_to: bool = False) -> Path:
    """``folder`` when the system has it as a folder or makes it by exactly this name; else setup stops, with no other
    folder in its place. The list separator is refused only in a folder chosen for a new install or a move: an
    installed one keeps working, as in the app."""
    check = _pathcheck()
    try:
        check.usable_folder(folder)
        if moved_to or not has_runtime(folder):
            check.listable(folder)
    except check.Refused as refused:
        raise SetupError(f"{folder}: {check.said(refused.key, t)}", kind=_kind(refused)) from None
    return folder


def typed_folder(text: str) -> Path:
    """A folder as typed or given. One with a space at either end, or without its full path, is refused instead of
    being taken as another folder: Windows drops a last space, and a relative path is read from the working folder."""
    if text != text.strip():
        raise SetupError(f"{text!r} begins or ends with a space: give the folder without it.", kind="path")
    path = Path(text.strip('"')).expanduser()
    if not path.is_absolute():
        raise SetupError(f"{text}: give a full path (for example D:\\Voice or /data/voice).", kind="path")
    return path


def long_paths_enabled() -> bool:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
            return winreg.QueryValueEx(key, "LongPathsEnabled")[0] == 1
    except OSError:
        return False


def check_path_length(data_dir: Path, plat: str) -> None:
    if plat == "windows" and len(str(data_dir)) > LONG_DATA_DIR and not long_paths_enabled():
        raise SetupError(
            f"the data folder's path is {len(str(data_dir))} characters long, and Windows allows only about "
            f"{LONG_DATA_DIR} here: choose a folder with a shorter path, for example C:\\Mimvox.",
            kind="path_long",
        )


def ask_data_dir(plat: str, default: Path) -> Path:
    say("Where should the voice runtime go? It needs many GB, by what you install.")
    say("Free space per volume:")
    for root, free in volumes(plat):
        say(f"  {root:<28} {free:7.0f} GB free")
    say(f"Default: {default}")
    while True:
        try:
            answer = input("[setup] Data directory (Enter for the default): ")
        except EOFError:
            raise SetupError("no install location chosen (no input)") from None
        try:
            chosen = usable_data_dir(real(typed_folder(answer) if answer else default))
            check_path_length(chosen, plat)
        except SetupError as error:
            say(f"{error}")
            continue
        return chosen


def _rmtree(path: Path) -> None:
    """Deletes a folder, also past 260 units on Windows; a symlink or junction is removed as a link and its target
    stays."""
    check = _pathcheck()
    link = Path(check.long(path))
    if link.is_symlink():
        link.unlink()
        return
    if link.is_junction():
        link.rmdir()
        return

    def writable(func, target, exc) -> None:  # noqa: ANN001 - shutil's callback
        if isinstance(exc, FileNotFoundError):
            return
        # Windows refuses to delete read-only files (git objects, some wheels).
        Path(target).chmod(0o700)
        func(target)

    check.remove_tree(path, onexc=writable)


def remove_components(setup: Setup, value: str) -> int:
    """``--remove``: deletes the components' folders and rewrites runtime.toml without them."""
    items = [x.strip() for x in value.split(",") if x.strip()]
    unknown = [x for x in items if x not in COMPONENTS]
    if unknown or "speech" in items:
        say(
            f"Failed: cannot remove {', '.join(unknown or ['speech'])} (optional components: "
            f"{', '.join(c for c in COMPONENTS if c != 'speech')})."
        )
        return 1
    if not (setup.components & set(SPEECH_MODELS)) - set(items):
        say(
            "Failed: at least one voice-cloning model (OmniVoice, VoxCPM2, Chatterbox, ZONOS3-Mini, dots.tts or "
            "Qwen3-TTS) has to stay installed."
        )
        return 1
    labels = {
        "training": "Voice training",
        "omnivoice": "OmniVoice voice cloning",
        "translation": "Translation",
        "better_translation": "Better translation",
        "native_accent": "Native accent",
        "music_removal": "Music removal",
        "omniasr": "Omnilingual ASR",
        "better_noise_removal": "Better noise removal",
        "ukrainian": "Ukrainian speech",
        "cast": "Character voices",
        **{name: f"{spec['label']} voice cloning" for name, spec in CLONE_MODELS.items()},
    }
    removing = {
        "training": t("setup.step.remove_training"),
        "omnivoice": t("setup.step.remove_omnivoice"),
        "translation": t("setup.step.remove_translation"),
        "better_translation": t("setup.step.remove_better_translation"),
        "native_accent": t("setup.step.remove_native_accent"),
        "music_removal": t("setup.step.remove_music_removal"),
        "omniasr": t("setup.step.remove_omniasr"),
        "better_noise_removal": t("setup.step.remove_better_noise_removal"),
        "ukrainian": t("setup.step.remove_ukrainian"),
        "cast": t("setup.step.remove_cast"),
    }
    plan = [
        (f"remove_{c}", removing.get(c) or t("setup.step.remove_clone", model=CLONE_MODELS[c]["label"].lower()))
        for c in items
    ] + [("runtime_toml", t("setup.step.runtime_toml"))]
    event(event="plan", steps=[{"id": i, "label": label} for i, label in plan])
    failed: list[str] = []
    for component in items:
        step = f"remove_{component}"
        event(event="step", id=step, state="run")
        try:
            for path in setup.component_paths(component):
                if path.exists():
                    say(f"Deleting {path}")
                    if path.is_dir():
                        _rmtree(path)
                    else:
                        path.unlink()
        except OSError as error:
            message = f"{labels[component]}: {error}"
            say(f"Failed: {message}")
            failed.append(message)
            event(event="step", id=step, state="fail", message=message)
            continue
        setup.components.discard(component)
        event(event="step", id=step, state="ok")
    event(event="step", id="runtime_toml", state="run")
    try:
        setup.write_runtime_toml()
        event(event="step", id="runtime_toml", state="ok")
    except (SetupError, OSError) as error:
        failed.append(str(error))
        event(event="step", id="runtime_toml", state="fail", message=str(error))
    event(event="done", ok=not failed, **({"failed": failed} if failed else {}))
    return 1 if failed else 0


@functools.cache
def _texts() -> ModuleType:
    """The engine's texts (its ``i18n.py``, standard library only) in the app's language, ``MIMVOX_LANG``."""
    path = checkout() / "engine" / "src" / "mimvox_engine" / "i18n.py"
    spec = importlib.util.spec_from_file_location("mimvox_i18n", path)
    texts = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(texts)  # type: ignore[union-attr]
    texts.set_language(os.environ.get("MIMVOX_LANG"))
    return texts


def t(key: str, **values: object) -> str:
    """A step label in the app's language."""
    return _texts().t(key, **values)


def build_setup(args: argparse.Namespace) -> Setup:
    global GUI
    if args.gui:
        GUI = True
        args.yes = True
        args.skip_toolchain = True
    plat = host_platform()
    if args.backend not in (None, "cpu") and plat == "macos":
        raise SetupError(f"--backend {args.backend} is for Windows and Linux; a Mac uses mps or the CPU.")
    root = checkout()
    data_dir = choose_data_dir(args, plat)
    return Setup(
        root=root,
        plat=plat,
        arch=host_arch(),
        data_dir=data_dir,
        skip_toolchain=args.skip_toolchain,
        skip_models=args.skip_models,
        force_cpu=args.cpu,
        force_gpu=args.gpu,
        force_backend=args.backend or "",
        assume_yes=args.yes,
        force=args.force,
        uv_path=find_uv(),
    )


def remake_launchers(setup: Setup) -> None:
    import move_runtime as mv

    for venv in setup.refresh_venv_launchers():
        mv.out(f"warning: could not make the launchers of {venv} again")


def put_back(plat: str, old: Path, new: Path, renamed: bool, recorded: bytes | None, uv_path: str) -> None:
    """After a move that failed, the location pointer names the old folder, the one that works: a renamed folder goes
    back there first. Only when that fails it names the new one, which then holds everything."""
    import move_runtime as mv

    def point_to(folder: Path) -> None:
        Setup(root=checkout(), plat=plat, arch=host_arch(), data_dir=folder).write_location()

    if not renamed:
        point_to(old)
        mv.out("undone")
        return
    try:
        if old.exists() and all(entry.name in mv.NOT_MOVED for entry in old.iterdir()):
            mv.remove_tree(old)  # the bytecode cache this run made again there (PYTHONPYCACHEPREFIX)
        new.rename(old)
    except OSError as error:
        mv.out(f"The folder stays in {new}: it cannot go back to {old} ({error})")
        point_to(new)
        return
    point_to(old)
    (old / mv.MARKER).unlink(missing_ok=True)
    if recorded is not None:
        (old / "runtime.toml").write_bytes(recorded)
    mv.fix_venv_paths(old, new, plat == "windows")
    if plat == "windows":
        remake_launchers(Setup(root=checkout(), plat=plat, arch=host_arch(), data_dir=old, uv_path=uv_path))
    mv.out(f"Put the folder back in {old}")
    mv.out("undone")


def run_move(args: argparse.Namespace) -> int:
    """``--move-to`` (move_runtime.py); exit code 0 only when everything went through."""
    import move_runtime as mv

    plat = host_platform()
    windows = plat == "windows"
    explicit = args.data_dir or os.environ.get(DATA_ENV)
    try:
        current = usable_data_dir(real(typed_folder(explicit))) if explicit else remembered_data_dir(plat)
        target = Path(args.move_to).expanduser()
        if not target.is_absolute():
            raise SetupError(f"{args.move_to}: give a full path (for example D:\\Voice or /data/voice).", kind="path")
        new = usable_data_dir(real(target), moved_to=True)
        old, resume, same = mv.prepare(current, new, windows, args.force)
        uv = find_uv() if windows else ""
        mv.move_files(old, new, resume, same, args.force)
        renamed = not ((old / "runtime").is_dir() or (old / "runtime.toml").is_file())
        runtime_toml = new / "runtime.toml"
        recorded = runtime_toml.read_bytes() if renamed and runtime_toml.is_file() else None
        try:
            setup = Setup(
                root=checkout(),
                plat=plat,
                arch=host_arch(),
                data_dir=new,
                gpu=recorded_gpu(new) or Gpu("cuda"),
                components=previous_components(new) or set(COMPONENTS),
                uv_path=uv,
            )
            fixer = mv.fix_venv_paths(new, old, windows)
            mv.out(f"Updated {len(fixer.fixed)} file(s) that held the old path")
            if windows:
                remake_launchers(setup)
            setup.write_runtime_toml()  # also writes (or removes) location.toml
            mv.out("Rewrote runtime.toml and the location pointer")
            if not args.no_check:
                problems = setup.quick_check()
                if problems:
                    raise mv.MoveError("the moved runtime failed the quick check: " + "; ".join(problems))
                mv.out("Quick check passed")
        except (mv.MoveError, SetupError, OSError):
            put_back(plat, old, new, renamed, recorded, uv)
            raise
        (new / mv.MARKER).unlink(missing_ok=True)
        if old.exists():
            mv.out(f"Deleting the old copy {old}")
            mv.remove_tree(old)
            setup.write_location()  # the old folder may have held location.toml (the default dir is the config dir too)
        mv.out("done")
        return 0
    except (mv.MoveError, SetupError) as error:
        mv.out(f"failed: {error}")
        return 1
    except PermissionError as error:
        mv.out(str(error))
        check = _pathcheck()
        mv.out(f"failed: {check.said(check.DENIED, t)}")
        return 1
    except OSError as error:
        mv.out(f"failed: {error}. Run the same command again to resume.")
        return 1


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    check = _pathcheck()
    try:
        check.usable_folder(location_file(host_platform()).parent)
        return run_setup(args)
    except check.Refused as refused:
        print(f"[setup] {refused}", file=sys.stderr, flush=True)
        try:
            said = t("path.no_folder") if refused.key == check.MISSING else check.said(refused.key, t)
        except Exception:  # the texts are files too: setup still ends with its one line
            said = refused.key
        say(f"Failed: {refused.path}: {said}")
        event(event="stopped", kind=_kind(refused))
        return 1


def run_setup(args: argparse.Namespace) -> int:
    if args.move_to:
        return run_move(args)

    def stopped(error: BaseException) -> int:
        say(f"Failed: {error}")
        event(event="stopped", kind=failure_kind(error, float("inf")))
        return 1

    try:
        setup = build_setup(args)
    except SetupError as error:
        return stopped(error)
    setup.detect()
    try:
        setup.resolve_components(args)
    except SetupError as error:
        return stopped(error)

    if args.sizes:
        event(event="sizes", gb=setup.component_gb())
        return 0

    if args.quick_check:
        problems = setup.quick_check()
        if problems:
            say(f"Quick check found {len(problems)} problem(s):")
            for line in problems:
                say(f"  - {line}")
            say("Run setup again (without --quick-check) to fix them.")
            return 1
        say("Quick check passed.")
        return 0

    if args.remove:
        return remove_components(setup, args.remove)

    if args.runtime_toml_only:
        try:
            setup.write_runtime_toml()
        except SetupError as error:
            say(f"Failed: {error}")
            return 1
        return 0

    try:
        setup.confirm()
    except SystemExit as stop:
        event(event="stopped", kind=failure_kind(stop.__cause__ or stop, float("inf")))
        raise
    # This process's own temporary files (downloaded archives) go there too.
    try:
        tempfile.tempdir = str(setup.temp_dir())
    except SetupError as error:
        return stopped(error)
    failed: list[str] = []
    broken: dict[str, tuple[str, str]] = {}
    models = not args.skip_models
    has = setup.components.__contains__
    zero_shot = has("native_accent")
    training = has("training")
    plan = [("toolchain", "System tools", t("setup.step.toolchain"))]
    if training:
        plan.append(("applio_source", "Voice training: source", t("setup.step.applio_source")))
    plan.append(("engine_env", "Speech engine", t("setup.step.engine_env")))
    if models:
        if has("omnivoice"):
            plan.append(("omnivoice", "OmniVoice: model", t("setup.step.omnivoice")))
        plan.append(("whisper", "Speech recognition (Whisper)", t("setup.step.whisper")))
        if onnx_runs():
            plan.append(("denoise", "Noise removal model", t("setup.step.denoise")))
        if has("music_removal"):
            plan.append(("separation", "Music removal model", t("setup.step.separation")))
        if has("omniasr"):
            plan.append(("omniasr", "Speech recognition (Omnilingual ASR)", t("setup.step.omniasr")))
        if has("better_noise_removal"):
            plan.append(("better_denoise", "Better noise removal model", t("setup.step.better_denoise")))
    llama = any(map(has, LLAMA_COMPONENTS))
    if llama:
        plan.append(("llama", "Language model runtime", t("setup.step.llama")))
    if models:
        if has("translation"):
            plan.append(("translation", "Translation model", t("setup.step.translation")))
        if has("better_translation"):
            plan.append(("better_translation", "Better translation model", t("setup.step.better_translation")))
        if has("cast"):
            plan.append(("cast_model", "Character voices: model", t("setup.step.cast_model")))
    if zero_shot:
        plan.append(("zero_shot_vc", "Native accent converter", t("setup.step.zero_shot_vc")))
    ukrainian = has("ukrainian")
    if ukrainian:
        plan.append(("holos_env", "Ukrainian speech: environment", t("setup.step.holos_env")))
        if models:
            plan.append(("holos_models", "Ukrainian speech: models", t("setup.step.holos_models")))
    clones = [name for name in CLONE_MODELS if has(name)]
    for name in clones:
        model = CLONE_MODELS[name]["label"]
        plan.append((f"{name}_env", f"{model}: environment", t("setup.step.clone_env", model=model)))
        if models:
            plan.append((f"{name}_models", f"{model}: model", t("setup.step.clone_models", model=model)))
    if training:
        plan.append(("applio_env", "Voice training: environment", t("setup.step.applio_env")))
        if models:
            plan.append(("applio_models", "Voice training: models", t("setup.step.applio_models")))
    plan.append(("runtime_toml", "Finishing", t("setup.step.runtime_toml")))
    labels = {i: english for i, english, _shown in plan}
    event(
        event="plan",
        steps=[{"id": i, "label": shown, "gb": setup.step_weight(i)} for i, _english, shown in plan],
    )

    def attempt(step_id: str, step) -> bool:  # noqa: ANN001 - a bound method
        event(event="step", id=step_id, state="run")
        say(f"== {labels.get(step_id, step_id)} ==")
        own = setup.models_dir if step_id in MODEL_STEPS else None
        meter = StepMeter(setup.data_dir, step_id, setup.step_weight(step_id), own) if GUI else None
        try:
            step()
        except (SetupError, OSError) as error:
            say(f"Failed: {error}")
            failed.append(str(error))
            try:
                kind = failure_kind(error, setup.free_gb())
            except OSError:
                kind = failure_kind(error, LOW_DISK_GB)
            needing = filter(has, LLAMA_COMPONENTS) if step_id == "llama" else [STEP_COMPONENTS.get(step_id, step_id)]
            for component in needing:
                broken.setdefault(component, (str(error), kind))
            event(event="step", id=step_id, state="fail", message=str(error), kind=kind)
            return False
        finally:
            wrote = meter.stop() if meter else 0.0
        # A step that found everything in place wrote nothing: the app leaves it out of the progress.
        event(event="step", id=step_id, state="ok", work=wrote >= 0.05, gb=round(wrote, 3))
        return True

    def skipped(*step_ids: str) -> None:
        for step_id in step_ids:
            if step_id in labels:
                event(event="step", id=step_id, state="skip")

    attempt("toolchain", setup.toolchains)
    applio_cloned = training and attempt("applio_source", setup.applio_source)
    if attempt("engine_env", setup.engine_env):
        if models:
            if has("omnivoice"):
                attempt("omnivoice", setup.omnivoice_models)
            attempt("whisper", setup.whisper_model)
            if onnx_runs():
                attempt("denoise", setup.denoise_model)
            if has("music_removal"):
                attempt("separation", setup.separation_model)
            if has("omniasr"):
                attempt("omniasr", setup.omniasr_model)
            if has("better_noise_removal"):
                attempt("better_denoise", setup.better_denoise_model)
            elif setup.gpu.backend == "cpu":
                _pathcheck().remove_tree(setup.models_dir / ISOLATOR_DIR, ignore_errors=True)  # an older CPU setup's
    else:
        skipped("omnivoice", "whisper", "denoise", "separation", "omniasr", "better_denoise")
    if llama and attempt("llama", setup.llama_runtime):
        if models:
            for name in ("translation", "better_translation"):
                if has(name):
                    attempt(name, lambda n=name: setup.translation_model(n))
            if has("cast"):
                attempt("cast_model", setup.cast_model)
    else:
        skipped("translation", "better_translation", "cast_model")
    if zero_shot and setup.engine_python().exists():
        attempt("zero_shot_vc", setup.zero_shot_vc_runtime)
    else:
        skipped("zero_shot_vc")
    if ukrainian and attempt("holos_env", setup.holos_env):
        if models:
            attempt("holos_models", setup.holos_models_step)
    else:
        skipped("holos_models")
    for name in clones:
        if attempt(f"{name}_env", lambda n=name: setup.clone_env(n)):
            if models:
                attempt(f"{name}_models", lambda n=name: setup.clone_models_step(n))
        else:
            skipped(f"{name}_models")
    if applio_cloned and attempt("applio_env", setup.applio_venv):
        if models:
            attempt("applio_models", setup.applio_models)
    else:
        if training and not applio_cloned:
            skipped("applio_env")
        skipped("applio_models")
    chosen_models = [name for name in SPEECH_MODELS if has(name)]
    core_failed = "speech" in broken or all(name in broken for name in chosen_models)
    missing = {} if core_failed else {name: why for name, why in broken.items() if name in COMPONENTS}
    setup.components -= set(missing)
    if core_failed:
        skipped("runtime_toml")
    else:
        attempt("runtime_toml", setup.write_runtime_toml)
    if not failed:
        setup.remove_unused_pythons()
        if models:
            setup.remove_old_models()
        setup.offer_legacy_removal(args.remove_indextts)
    if args.skip_models:
        warn("--skip-models: no model files were downloaded; run setup again without it before using the app.")

    only_optional = missing == broken
    if missing and only_optional:
        say("Setup finished without these optional parts; the app works without them:")
        for name, (why, _kind) in missing.items():
            say(f"  - {name}: {why} (setup --add {name} tries it again)")
        event(
            event="done",
            ok=True,
            missing=[{"id": name, "kind": kind, "message": why} for name, (why, kind) in missing.items()],
        )
        if not GUI:
            for line in setup.ready_lines():
                say(line)
        return 1 if broken else 0
    if failed:
        say(f"Setup finished with {len(failed)} step(s) failed; fix them and run it again (it resumes):")
        for line in failed:
            say(f"  - {line}")
        event(event="done", ok=False, failed=failed)
        return 1
    event(event="done", ok=True)
    if GUI:
        return 0
    for line in setup.ready_lines():
        say(line)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        say("Interrupted. Run it again to resume where it stopped.")
        sys.exit(130)
