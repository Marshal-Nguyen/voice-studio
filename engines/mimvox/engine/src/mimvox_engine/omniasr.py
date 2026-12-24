"""Omnilingual ASR (Meta, Apache-2.0) for the languages Whisper writes down badly. Standalone: imports nothing from
``mimvox_engine``; the workers load it by path."""

import itertools
import re
import unicodedata

DIR = "omniasr"

# Whisper turbo got at least 12 % of the letters wrong in these, Omnilingual well under half of that (Odia: Whisper
# does not know it).
SCRIPTS = {
    "as": [(0x0980, 0x09FF)],
    "bn": [(0x0980, 0x09FF)],
    "gu": [(0x0A80, 0x0AFF)],
    "pa": [(0x0A00, 0x0A7F)],
    "or": [(0x0B00, 0x0B7F)],
    "te": [(0x0C00, 0x0C7F)],
    "kn": [(0x0C80, 0x0CFF)],
    "ml": [(0x0D00, 0x0D7F)],
    "mr": [(0x0900, 0x097F)],
    "ne": [(0x0900, 0x097F)],
    "ka": [(0x10A0, 0x10FF), (0x1C90, 0x1CBF)],
    "km": [(0x1780, 0x17FF)],
    "lo": [(0x0E80, 0x0EFF)],
    "my": [(0x1000, 0x109F)],
    "he": [(0x0590, 0x05FF)],
    "ba": [(0x0400, 0x052F)],
    "mn": [(0x0400, 0x04FF)],
    "uz": [(0x0041, 0x024F), (0x02BB, 0x02BC)],
    "mt": [(0x0041, 0x024F)],
}
LANGUAGES = frozenset(SCRIPTS)
_ALWAYS = set(" '’-‌‍")
PAUSE_S = 0.5
MAX_SEGMENT_S = 15.0
CHUNK_S = 30.0


def _allowed(ch, ranges):
    return ch in _ALWAYS or any(a <= ord(ch) <= b for a, b in ranges)


class Model:
    def __init__(self, path, device, half):
        import torch
        from transformers import AutoModelForCTC, AutoProcessor

        self.torch = torch
        self.proc = AutoProcessor.from_pretrained(path)
        self.dtype = torch.float16 if half else torch.float32
        self.model = AutoModelForCTC.from_pretrained(path, dtype=self.dtype).to(device).eval()
        self.device = device
        vocab = self.proc.tokenizer.get_vocab()
        self.pieces = {i: t.replace("▁", " ") for t, i in vocab.items()}
        self.blank = 0  # the CTC blank of this model is token 0, not the tokenizer's pad token
        self._masks = {}

    def _mask(self, lang):
        """0 for the tokens of the language's letters, -inf for the rest (the model takes no language and now and then
        writes a word in another alphabet)."""
        if lang not in self._masks:
            ranges = SCRIPTS[lang]
            n = self.model.config.vocab_size
            ok = self.torch.full((n,), float("-inf"))
            letter = self.torch.zeros(n, dtype=self.torch.bool)
            for i, piece in self.pieces.items():
                if i >= n:
                    continue
                text = piece.lower()
                if i == self.blank or (text and not piece.startswith("<") and all(_allowed(c, ranges) for c in text)):
                    ok[i] = 0.0
                letter[i] = any(unicodedata.category(c)[0] in "LM" for c in piece)
            self._masks[lang] = (ok.to(self.device), letter.to(self.device))
        return self._masks[lang]

    def _frames(self, audio, lang):
        """Token ids per frame and the frame length in seconds, for 16 kHz mono float32."""
        torch = self.torch
        inputs = self.proc(audio, sampling_rate=16000, return_tensors="pt").to(self.device, dtype=self.dtype)
        with torch.inference_mode():
            logits = self.model(**inputs).logits[0].float()
        ok, letter = self._mask(lang)
        free = logits.argmax(-1)
        masked = logits + ok
        # A frame whose best token is a letter of another alphabet keeps a letter: the closest one of the language.
        stray = (free != self.blank) & (ok[free] < 0) & letter[free]
        masked[stray, self.blank] = float("-inf")
        ids = masked.argmax(-1).tolist()
        return ids, len(audio) / 16000.0 / max(1, len(ids))

    def _cuts(self, audio):
        """Chunk starts (samples): every CHUNK_S, moved to the quietest 20 ms of the 5 s before."""
        import numpy as np

        step, look, hop = int(CHUNK_S * 16000), 5 * 16000, 320
        cuts = [0]
        while len(audio) - cuts[-1] > step:
            end = cuts[-1] + step
            win = audio[end - look : end]
            energy = np.sqrt(np.convolve(win.astype(np.float64) ** 2, np.ones(hop) / hop, mode="valid"))
            cuts.append(end - look + int(np.argmin(energy[::hop]) * hop))
        return [*cuts, len(audio)]

    def transcribe(self, audio, lang, cancel=None):
        """[{start, end, text, words: [[start, end, word]]}] of 16 kHz mono float32 in ``lang``."""
        words = []
        cuts = self._cuts(audio)
        for a, b in itertools.pairwise(cuts):
            if cancel:
                cancel()
            if b - a < 1600:
                continue
            ids, frame = self._frames(audio[a:b], lang)
            words += _words(ids, frame, self.pieces, self.blank, a / 16000.0)
        return _segments(words)


def _words(ids, frame, pieces, blank, offset):
    out, cur, start, end, prev = [], "", None, None, None
    for k, i in enumerate(ids):
        if i in (prev, blank):
            if i == prev and i != blank and start is not None:
                end = offset + (k + 1) * frame
            prev = i
            continue
        prev = i
        piece = pieces.get(i, "")
        for ch in piece:
            if ch == " ":
                if cur.strip():
                    out.append([start, end, cur.strip()])
                cur, start = "", None
            else:
                if start is None:
                    start = offset + k * frame
                cur += ch
                end = offset + (k + 1) * frame
    if cur.strip():
        out.append([start, end, cur.strip()])
    return [[round(s, 2), round(e, 2), unicodedata.normalize("NFC", re.sub(r"\s+", " ", w))] for s, e, w in out]


def _segments(words):
    """Words grouped by pauses of PAUSE_S, at most MAX_SEGMENT_S each: the model writes no punctuation."""
    segs = []
    for w in words:
        if segs and w[0] - segs[-1]["words"][-1][1] < PAUSE_S and w[1] - segs[-1]["start"] <= MAX_SEGMENT_S:
            segs[-1]["words"].append(w)
            segs[-1]["end"] = w[1]
        else:
            segs.append({"start": w[0], "end": w[1], "words": [w]})
    for s in segs:
        s["text"] = " ".join(w[2] for w in s["words"])
    return segs
