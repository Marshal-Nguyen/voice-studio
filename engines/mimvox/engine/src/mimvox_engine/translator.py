"""Translation with Hy-MT3 in llama.cpp's llama-server, which runs only while it translates."""

from __future__ import annotations

import asyncio
import functools
import json
import logging
import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import components, workerproc
from .i18n import t
from .llama import LlmError, Server, server_path
from .registry import EngineError
from .textlang import ORDINAL

log = logging.getLogger("mimvox.translator")


@dataclass(frozen=True)
class Model:
    component: str
    file: str


MODEL_DIR = "hy-mt3"
MODELS = {  # best first
    "hy-mt3-7b": Model("better_translation", "Hy-MT3-7B-Q4_K_M.gguf"),
    "hy-mt3-1.8b": Model("translation", "Hy-MT3-1.8B-Q4_K_M.gguf"),
}
GLOSSARY_DIR = Path(__file__).absolute().parent / "glossary"
SLOTS = 4
SLOT_CTX = 2048
MAX_TOKENS = 1000
SPLIT_OVER_CHARS = 600
MERGE_MIN_CHARS = 300
JOIN_MAX_TEXTS = 4
JOIN_MAX_CHARS = 320
JOIN_MAX_GAP_S = 2.5
ASK = (
    "Translate the following text into {language}. Note that you should only output the translated result without any "
    "additional explanation:\n\n{text}"
)

Progress = Callable[[str, float], None]


def model_path(data_root: str | Path, name: str) -> Path:
    return Path(data_root) / "runtime" / "models" / MODEL_DIR / MODELS[name].file


def installed(data_root: str | Path, honour_off: bool = True) -> list[str]:
    """Best first."""
    if not server_path(data_root).is_file():
        return []
    return [
        name
        for name, model in MODELS.items()
        if not (honour_off and components.off(model.component)) and model_path(data_root, name).is_file()
    ]


_SENT = re.compile(rf"(?<=[.!?…]){ORDINAL}\s+")
_SENT_END = re.compile(r"[.!?…。！？؟।]['\"»”’)\]]*$")
_CUT_STRONG = set(".!?…。！？;；")
_CUT_WEAK = set(",:，、：—–-)»”\"'")
# Thai, Lao, Tibetan, Myanmar, Khmer, Chinese, Japanese: no spaces between words.
_NO_SPACES = re.compile("[\u0e00-\u0fff\u1000-\u109f\u1780-\u17ff\u2e80-\u9fff\uf900-\ufaff]")


def _clean(text: object) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def split_pieces(text: str) -> list[str]:
    text = _clean(text)
    if len(text) <= SPLIT_OVER_CHARS:
        return [text]
    out: list[str] = []
    buf = ""
    for sent in _SENT.split(text):
        buf = f"{buf} {sent}".strip()
        if len(buf) >= MERGE_MIN_CHARS:
            out.append(buf)
            buf = ""
    if buf:
        if out and len(buf) < 20:
            out[-1] = f"{out[-1]} {buf}"
        else:
            out.append(buf)
    return out or [text]


def join_groups(texts: Sequence[str], gaps: Sequence[float] | None = None) -> list[list[int]]:
    """Indices of consecutive texts that form one sentence; ``gaps[i]`` is the silence in seconds after text i."""
    clean = [_clean(text) for text in texts]
    groups: list[list[int]] = []
    cur: list[int] = []
    size = 0
    for i, text in enumerate(clean):
        cur.append(i)
        size += len(text)
        nxt = clean[i + 1] if i + 1 < len(clean) else ""
        gap = gaps[i] if gaps is not None and i < len(gaps) else 0.0
        if (
            not text
            or not nxt
            or _SENT_END.search(text)
            or len(cur) >= JOIN_MAX_TEXTS
            or size + 1 + len(nxt) > JOIN_MAX_CHARS
            or gap >= JOIN_MAX_GAP_S
        ):
            groups.append(cur)
            cur, size = [], 0
    if cur:
        groups.append(cur)
    return groups


def split_translation(text: str, weights: Sequence[int]) -> list[str] | None:
    """``text`` cut into parts whose lengths follow ``weights``, at punctuation or word boundaries; None when it has
    too few words."""
    text = _clean(text)
    k = len(weights)
    if k == 1:
        return [text] if text else None
    if " " in text:
        cands = [m.end() for m in re.finditer(r" ", text)]
    elif _NO_SPACES.search(text):
        cands = list(range(1, len(text)))
    else:
        return None
    if len(cands) < k - 1:
        return None
    total = float(sum(max(w, 1) for w in weights))
    length = float(len(text))
    cuts: list[int] = []
    acc, lo = 0.0, 0
    for j in range(k - 1):
        acc += max(weights[j], 1)
        ideal = length * acc / total
        best: tuple[float, int] | None = None
        for ci in range(lo, len(cands) - (k - 2 - j)):
            pos = cands[ci]
            word = text[:pos].rstrip().rsplit(" ", 1)[-1]
            score = abs(pos - ideal) / length
            if word[-1:] in _CUT_STRONG:
                score -= 0.15
            elif word[-1:] in _CUT_WEAK:
                score -= 0.10
            elif word.isalpha() and len(word) <= 3:
                score += 0.20
            if best is None or score < best[0]:
                best = (score, ci)
        assert best is not None
        cuts.append(cands[best[1]])
        lo = best[1] + 1
    parts = [text[a:b].strip() for a, b in zip([0, *cuts], [*cuts, len(text)])]
    return parts if all(parts) else None


@functools.cache
def glossary(source: str) -> list[tuple[re.Pattern[str], str]]:
    """``glossary/<language>.json``: ``{"replace": [[regex, text], ...]}``, applied in order, case-insensitive."""
    path = GLOSSARY_DIR / f"{source}.json"
    if not path.is_file():
        return []
    rules = json.loads(path.read_text(encoding="utf-8"))["replace"]
    return [(re.compile(pattern, re.IGNORECASE), text) for pattern, text in rules]


def apply_glossary(text: str, rules: Sequence[tuple[re.Pattern[str], str]]) -> str:
    for pattern, replacement in rules:
        text = pattern.sub(lambda m, r=replacement: _keep_case(m.group(0), m.expand(r)), text)
    return text


def _keep_case(found: str, replacement: str) -> str:
    if found[:1].isupper() and replacement[:1].islower():
        return replacement[:1].upper() + replacement[1:]
    return replacement


class Session:
    """The running server with one job's languages."""

    def __init__(self, server: Server, source: str, language: str) -> None:
        self.server, self.language = server, language
        self.rules = glossary(source)

    async def _piece(self, text: str, slots: asyncio.Semaphore) -> str:
        async with slots:
            ask = ASK.format(language=self.language, text=text)
            answer = await self.server.ask([{"role": "user", "content": ask}], MAX_TOKENS, repeat_penalty=1.05)
        return _clean(answer)

    async def translate(self, texts: Sequence[str], progress: Callable[[float], None]) -> list[str]:
        pieces = [split_pieces(apply_glossary(_clean(text), self.rules)) if text.strip() else [] for text in texts]
        slots = asyncio.Semaphore(self.server.slots)
        total, done = sum(map(len, pieces)), 0

        async def one(piece: str) -> str:
            nonlocal done
            out = await self._piece(piece, slots)
            done += 1
            progress(100.0 * done / total)
            return out

        answers = iter(await asyncio.gather(*(one(piece) for own in pieces for piece in own)))
        return [" ".join(filter(None, [next(answers) for _ in own])) for own in pieces]


async def _start(data_root: str | Path, want: str | None, gpu: bool) -> tuple[Server, str]:
    """The best installed model the graphics card has room for, else the smallest one on the processor."""
    have = installed(data_root)
    if not have:
        raise EngineError("not_ready", t("redub.translation_missing"))
    if want in have:
        have.remove(want)
        have.insert(0, want)
    binary = server_path(data_root)
    for name in have if gpu else []:
        server = Server(binary, model_path(data_root, name), SLOTS * SLOT_CTX, SLOTS)
        try:
            await server.start()
            return server, name
        except LlmError as exc:
            if exc.code not in ("no_vram", "too_large"):
                raise
            log.warning("no room on the graphics card for %s", name)
    name = next(n for n in reversed(MODELS) if n in have)
    server = Server(binary, model_path(data_root, name), SLOT_CTX, gpu=False)
    await server.start()
    return server, name


async def translate(
    data_root: str | Path,
    texts: Sequence[str],
    source: str,
    language: str,
    progress: Progress,
    *,
    want: str | None = None,
    gaps: Sequence[float] | None = None,
    gpu: bool = True,
) -> dict[str, Any]:
    """``texts`` in ``language`` (its English name), as many as came in. ``gaps``: the seconds of silence between text i
    and i+1; the segments of one sentence are translated together and the translation is cut back into them."""
    t0 = time.time()
    progress("translate", 0)
    groups = join_groups(texts, gaps)
    units = [" ".join(_clean(texts[i]) for i in g) for g in groups]
    result = [""] * len(texts)
    alone: list[int] = []
    try:
        server, name = await _start(data_root, want, gpu)
        try:
            session = Session(server, source, language)
            for group, unit in zip(groups, await session.translate(units, lambda p: progress("translate", p))):
                parts = split_translation(unit, [len(_clean(texts[i])) for i in group]) if len(group) > 1 else [unit]
                if parts is None:
                    alone.extend(group)
                    continue
                for i, part in zip(group, parts):
                    result[i] = part
            if alone:
                for i, text in zip(alone, await session.translate([texts[i] for i in alone], lambda p: None)):
                    result[i] = text
        finally:
            await server.stop()
    except LlmError as exc:
        log.warning("the translation failed: %s", exc)
        if exc.code is not None:
            message = workerproc.out_of_memory(t("worker.label.translate"), exc.code, pick=False)
            raise EngineError("no_memory", message, str(exc)) from None
        raise EngineError("internal", t("redub.translation_incomplete"), str(exc)) from None
    untranslated = [i for i, text in enumerate(result) if not text and texts[i].strip()]
    for i in untranslated:  # never drop a segment: keep the source text
        result[i] = _clean(texts[i])
    return {
        "texts": result,
        "model": name,
        "device": "gpu" if server.gpu else "cpu",
        "untranslated": untranslated,
        "joined": [g for g in groups if len(g) > 1 and not set(g) & set(alone)],
        "elapsed_s": round(time.time() - t0, 2),
    }
