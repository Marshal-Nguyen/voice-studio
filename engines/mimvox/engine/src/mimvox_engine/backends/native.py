"""A man's and a woman's recording in each language dots.tts reads for a voice VoxCPM2 or Qwen3-TTS designed: the
pronunciation is theirs, the voice the designed one."""

from __future__ import annotations

import functools
import json
import math
from dataclasses import dataclass
from pathlib import Path

FOLDERS = [Path(__file__).absolute().parent.parent / "assets" / "native" / name for name in ("fleurs", "common_voice")]


@dataclass(frozen=True)
class Clip:
    path: Path
    text: str
    f0: float


@functools.cache
def clips() -> dict[str, list[Clip]]:
    out = {}
    for folder in FOLDERS:
        found = json.loads((folder / "clips.json").read_text(encoding="utf-8"))["clips"]
        out |= {lang: [Clip(folder / c["file"], c["text"], c["f0"]) for c in of] for lang, of in found.items()}
    return out


def nearest(lang: str, f0: float | None) -> Clip:
    """The clip whose pitch is closest: a woman read from a man's recording came out 26 Hz lower than designed."""
    of = clips()[lang]
    return min(of, key=lambda c: abs(math.log2(f0 / c.f0))) if f0 else of[0]
