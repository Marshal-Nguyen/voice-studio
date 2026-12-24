"""VoxCPM2 worker (Apache-2.0): 30 languages, 48 kHz.

    python -I voxcpm_worker.py --model-dir <data>/runtime/models/voxcpm [--device cuda|xpu|cpu|mps]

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

STEPS = {"best": 10, "fast": 6}


def load(model_dir, device):
    from voxcpm import VoxCPM

    if device == "xpu":
        from voxcpm.model import voxcpm as v1
        from voxcpm.model import voxcpm2 as v2

        # VoxCPM refuses any device but cuda, mps and cpu; the rest of it only moves tensors to the name it got.
        for module in (v1, v2):
            module.resolve_runtime_device = lambda *_args, **_kwargs: "xpu"

    # optimize=False: torch.compile took ~60 s at every start for a ~8 % faster generation (RTX 4070).
    return VoxCPM.from_pretrained(model_dir, load_denoiser=False, optimize=False, local_files_only=True, device=device)


def speak(model, text, lang, prompt, req):
    style = req.get("style")
    # VoxCPM2 follows a "(style)" prefix only when cloning from the audio alone, without the prompt transcript.
    extra = {"prompt_wav_path": prompt["wav"], "prompt_text": prompt["text"]} if prompt["text"] and not style else {}
    wav = model.generate(
        text=f"({style}){text}" if style else text,
        reference_wav_path=prompt["wav"],
        cfg_value=2.0,
        inference_timesteps=STEPS.get(req.get("quality"), STEPS["best"]),
        **extra,
    )
    return wav, model.tts_model.sample_rate


def design(model, text, lang, description, req):
    # VoxCPM2 reads a voice description from parentheses at the start of the text.
    description = description.replace("(", " ").replace(")", " ").strip()
    wav = model.generate(
        text=f"({description}){text}" if description else text,
        cfg_value=2.0,
        inference_timesteps=STEPS.get(req.get("quality"), STEPS["best"]),
    )
    return wav, model.tts_model.sample_rate


common.run("voxcpm", INP, OUT, args, load, speak, design=design)
os._exit(0)
