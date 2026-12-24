"""The licence number as the 30 bits the mark in the sound carries."""

from __future__ import annotations

from functools import cache

import numpy as np

COUNT = 2**20
BITS = 30
HALF = BITS // 2
_CHECK = 10
_GENERATOR = 0b11101101001  # BCH(31,21), any two codes differ in at least 5 bits
_MASK = 0x2A5C3B96  # number 0 is not all zeros


@cache
def codes() -> np.ndarray:
    """Every number's 30 bits."""
    out = np.array([_MASK], dtype=np.uint32)
    for bit in range(20):
        code = rest = 1 << (bit + _CHECK)
        for i in range(BITS - 1, _CHECK - 1, -1):
            if rest >> i & 1:
                rest ^= _GENERATOR << (i - _CHECK)
        out = np.concatenate([out, out ^ np.uint32(code | rest)])
    return out


def signs(number: int) -> np.ndarray:
    """The number's bits, first one first, as -1 and 1."""
    if not 0 <= number < COUNT:
        raise ValueError(f"a licence number is 0 to {COUNT - 1}, not {number}")
    return (codes()[number] >> np.arange(BITS - 1, -1, -1, dtype=np.uint32) & 1).astype(np.float32) * 2 - 1


def agreement(scores: np.ndarray) -> np.ndarray:
    """For every number, the sum of ``scores`` (one per bit, positive for 1) with its signs."""
    words = (np.arange(2**HALF)[:, None] >> np.arange(HALF - 1, -1, -1) & 1).astype(np.float32) * 2 - 1
    scores = np.asarray(scores, dtype=np.float32)
    return (words @ scores[:HALF])[codes() >> HALF] + (words @ scores[HALF:])[codes() & (2**HALF - 1)]
