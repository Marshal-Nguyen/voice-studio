# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "scipy", "soundfile"]
# ///
"""Does the licence number in the sound survive MP3, AAC, Opus and YouTube? Results: docs/mark-test.md.

    uv run tools/mark/bench.py run WORK [--clips N] [--strength DB]
    uv run tools/mark/bench.py unmarked WORK --hours H
    uv run tools/mark/bench.py youtube WORK            writes WORK/youtube.mp4 to upload
    uv run tools/mark/bench.py youtube-read WORK FILE  reads the download back
    uv run tools/mark/bench.py listen WORK             writes WORK/listen/index.html, a blind test of 20 pairs

WORK holds speech/, LibriSpeech's dev-clean set.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import random
import subprocess
import sys
import time
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine/src"))
from mimvox_engine import loudmark, marknumber

SR, OUT_SR = 16000, 44100
CLIP_S = 60
GAP_S = 2


def speech(work: Path) -> list[list[Path]]:
    """LibriSpeech's utterances, by speaker."""
    root = work / "speech/LibriSpeech/dev-clean"
    return [sorted(s.rglob("*.flac")) for s in sorted(root.iterdir()) if s.is_dir()]


def clip(files: list[Path], seconds: float) -> list[np.ndarray]:
    parts, left = [], int(seconds * SR)
    for f in files:
        x = sf.read(f, dtype="float32")[0][:left]
        parts.append(x)
        left -= len(x)
        if left <= 0:
            return parts
    raise ValueError("too little speech")


def embed(parts: list[np.ndarray], number: int, strength: float) -> tuple[np.ndarray, np.ndarray, float]:
    """The clip without and with its mark at 44.1 kHz, marked sentence by sentence as the engine does it."""
    plain = [loudmark.resample_poly(x, 441, 160).astype(np.float32) for x in parts]
    t0 = time.perf_counter()
    marked = [loudmark.add(x, OUT_SR, number, strength) for x in plain]
    return np.concatenate(plain), np.concatenate(marked), time.perf_counter() - t0


def ffmpeg(*args) -> None:
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)], check=True)


def back(path: Path) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        check=True,
        capture_output=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def backing(n: int) -> np.ndarray:
    """Chords with a beat: no music with its own licence is needed."""
    t = np.arange(n) / OUT_SR
    out = np.zeros(n)
    for i, root in enumerate((220.0, 174.6, 261.6, 196.0)):
        on = (t // 2 % 4) == i
        for ratio in (0.5, 1, 1.25, 1.5, 2, 3, 4):
            out += on * np.sin(2 * np.pi * root * ratio * t) / (1 + ratio)
    hit = np.random.default_rng(0).normal(0, 1, n) * np.exp(-(t % 0.5) * 30)
    return (out / np.abs(out).max() + 0.4 * hit / np.abs(hit).max()).astype(np.float32)


CODECS = {
    "mp3 128": ("mp3", ["-c:a", "libmp3lame", "-b:a", "128k"]),
    "mp3 64": ("mp3", ["-c:a", "libmp3lame", "-b:a", "64k"]),
    "aac 128": ("m4a", ["-c:a", "aac", "-b:a", "128k"]),
    "aac 96": ("m4a", ["-c:a", "aac", "-b:a", "96k"]),
    "opus 64": ("opus", ["-c:a", "libopus", "-b:a", "64k"]),
    "opus 48": ("opus", ["-c:a", "libopus", "-b:a", "48k"]),
    "speed 0.95": ("wav", ["-af", "atempo=0.95"]),
    "speed 1.053": ("wav", ["-af", "atempo=1.053"]),
    "speed 1.04 and pitch": ("wav", ["-af", f"asetrate={OUT_SR * 1.04},aresample={OUT_SR}"]),
}


def changed(wav: Path, tmp: Path, seed: int) -> Iterator[tuple[str, np.ndarray]]:
    """Every change the mark must live through, as (name, 16 kHz mono)."""
    yield "none", back(wav)
    for name, (ext, args) in CODECS.items():
        out = tmp / f"c.{ext}"
        ffmpeg("-i", wav, *args, out)
        yield name, back(out)
    x, _ = sf.read(wav, dtype="float32")
    music = backing(len(x))
    music *= np.sqrt(np.mean(x**2) / np.mean(music**2)) * 10 ** (-15 / 20)
    sf.write(tmp / "m.wav", np.clip(x + music, -1, 1), OUT_SR)
    ffmpeg("-i", tmp / "m.wav", *CODECS["aac 128"][1], tmp / "m.m4a")
    yield "music -15 dB, aac 128", back(tmp / "m.m4a")
    at = random.Random(seed).randrange(0, len(x) - 10 * OUT_SR)
    sf.write(tmp / "cut.wav", x[at : at + 10 * OUT_SR], OUT_SR)
    yield "10 s cut", back(tmp / "cut.wav")
    ffmpeg("-i", wav, *CODECS["aac 128"][1], tmp / "t.m4a")
    ffmpeg("-i", tmp / "t.m4a", *CODECS["opus 64"][1], tmp / "t.opus")
    yield "aac 128, opus 64", back(tmp / "t.opus")


def snr(plain: np.ndarray, marked: np.ndarray) -> float:
    return float(10 * np.log10(np.mean(plain**2) / np.mean((marked - plain) ** 2)))


def part_of(x: np.ndarray) -> loudmark.Sound:
    return lambda start, seconds: x[int(start * SR) :][: int(seconds * SR)]


def read(x: np.ndarray, change: str = "") -> dict:
    speed = loudmark._speed_of(part_of(x), len(x) / SR, lambda *_: None) if change.startswith("speed") else None
    found = speed.read(x) if speed else loudmark.read(x)
    return {**found._asdict(), "sure": found.sure()}


def clips(work: Path, count: int) -> Iterator[tuple[int, int, list[np.ndarray]]]:
    rng = random.Random(7)
    for i, files in enumerate(speech(work)[:count]):
        yield i, rng.randrange(1, marknumber.COUNT), clip(files, CLIP_S)


def run(work: Path, count: int, strength: float) -> None:
    tmp = work / f"tmp-{strength}"
    tmp.mkdir(exist_ok=True)
    rows = []
    for i, number, parts in clips(work, count):
        plain, marked, spent = embed(parts, number, strength)
        sf.write(tmp / "marked.wav", marked, OUT_SR)
        about = {"clip": i, "true": number, "snr": snr(plain, marked), "cost": spent / CLIP_S}
        for change, x in changed(tmp / "marked.wav", tmp, i):
            rows.append({**about, "change": change, **read(x, change)})
    (work / f"run-{strength}.json").write_text(json.dumps(rows))
    print(f"{strength} dB: mark {rows[0]['snr']:.1f} dB below, {rows[0]['cost']:.3f} s per second of audio")
    table(rows)


def table(rows: list[dict]) -> None:
    print(f"{'change':24}   right    named  height (min)  lead when right (min)  lead when wrong (max)")
    for change in dict.fromkeys(r["change"] for r in rows):
        at = [r for r in rows if r["change"] == change]
        right = [r for r in at if r["number"] == r["true"]]
        wrong = [r["lead"] for r in at if r["number"] != r["true"]]
        named, height = sum(r["sure"] for r in at), min((r["height"] for r in right), default=0)
        lead = min((r["lead"] for r in right), default=0)
        print(
            f"{change:24} {len(right):3}/{len(at):3}  {named:3}/{len(at):3}  {height:12.2f}  {lead:21.2f}  "
            f"{max(wrong, default=0):21.2f}"
        )


def judged(x: np.ndarray, search: bool) -> tuple[list[tuple[int, float, float]], int]:
    """Every window the reader judges in ``x``, as (pieces, height, lead), and how many numbers it gives."""
    seen, judge = [], loudmark._judge

    def watched(pieces: list) -> loudmark.Reading:
        found = judge(pieces)
        seen.append((len(pieces), found.height, found.lead))
        return found

    loudmark._judge = watched
    try:
        quiet = lambda *_: None  # noqa: E731
        if search:
            return seen, int(loudmark._speed_of(part_of(x), len(x) / SR, quiet) is not None)
        return seen, len(loudmark._listen(part_of(x), len(x) / SR, loudmark._Speed(), quiet)[0])
    finally:
        loudmark._judge = judge


def judged_all(parts: list[np.ndarray], search: bool) -> tuple[list[tuple[int, float, float]], int]:
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("spawn")) as pool:
        results = list(pool.map(judged, parts, [search] * len(parts)))
    return [w for seen, _ in results for w in seen], sum(n for _, n in results)


def unmarked(work: Path, hours: float) -> None:
    """Real speech nothing marked, all of it plain and after AAC."""
    files = [f for speaker in speech(work)[::-1] for f in speaker]
    x = np.concatenate(clip(files, hours * 3600))
    sf.write(work / "unmarked.wav", x, SR)
    ffmpeg("-i", work / "unmarked.wav", "-ar", OUT_SR, *CODECS["aac 128"][1], work / "unmarked.m4a")
    print(f"{len(x) / SR / 60:.0f} independent minutes: both readings are of the same speech, and the windows overlap")
    for source, y in (("clean", x), ("aac 128", back(work / "unmarked.m4a"))):
        seen, named = judged_all([y[i : i + 1800 * SR] for i in range(0, len(y), 1800 * SR)], search=False)
        print(f"{source}: {named} numbers given")
        for size in sorted({n for n, _, _ in seen if n in loudmark._WINDOWS}):
            at = [w for w in seen if w[0] == size]
            height, lead = max(w[1] for w in at), max(w[2] for w in at)
            apart = len(y) / SR / (size * loudmark._PIECE * loudmark._HOP / SR)
            print(
                f"  {size:3} pieces {len(at):6} windows, {apart:.0f} without overlap: height at most {height:.2f}, "
                f"lead at most {lead:.2f}"
            )
    pieces = [x[i : i + CLIP_S * SR] for i in range(0, len(x) - CLIP_S * SR, len(x) // 60)]
    seen, named = judged_all(pieces, search=True)
    height, lead = max(w[1] for w in seen), max(w[2] for w in seen)
    print(
        f"{len(pieces)} independent minutes searched at every speed, {len(seen)} tries: {named} gave a number, ",
        end="",
    )
    print(f"height at most {height:.2f}, lead at most {lead:.2f}")


def youtube(work: Path, count: int, strength: float) -> None:
    gap = np.zeros(GAP_S * OUT_SR, dtype=np.float32)
    parts, plan, at = [], [], 0
    for i, number, pieces in clips(work, count):
        marked = embed(pieces, number, strength)[1]
        plan.append({"clip": i, "true": number, "at": at / OUT_SR, "seconds": len(marked) / OUT_SR})
        parts += [marked, gap]
        at += len(marked) + len(gap)
    sf.write(work / "youtube.wav", np.concatenate(parts), OUT_SR)
    (work / "youtube.json").write_text(json.dumps(plan, indent=1))
    ffmpeg(
        *("-f", "lavfi", "-i", "color=c=0x1e2a3a:s=1280x720:r=5", "-i", work / "youtube.wav", "-shortest"),
        *("-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k"),
        work / "youtube.mp4",
    )


def youtube_read(work: Path, file: Path) -> None:
    x = back(file)
    rows = []
    for p in json.loads((work / "youtube.json").read_text()):
        piece = x[int(p["at"] * SR) : int((p["at"] + p["seconds"]) * SR)]
        rows += [{**p, "change": "youtube", **read(piece)}, {**p, "change": "youtube, 20 s", **read(piece[: 20 * SR])}]
    (work / "youtube-read.json").write_text(json.dumps(rows))
    table(rows)


PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Which one is marked?</title>
<style>body{font:16px system-ui;max-width:46rem;margin:2rem auto;padding:0 1rem}:root{color-scheme:light dark}
fieldset{margin:1rem 0;border:1px solid #8888;border-radius:8px}label{display:flex;gap:.75rem;align-items:center;
margin:.5rem 0}audio{flex:1;height:36px}button{font:inherit;padding:.5rem 1rem}</style>
<h1>Which one is marked?</h1>
<p>Use headphones. In every pair one recording has the mark. Play both as often as you like and choose the
one you think has it; guess if you hear no difference.</p><form>PAIRS<button>Show the result</button></form>
<h2 id="result" aria-live="polite"></h2><script>
const key = "KEY", form = document.querySelector("form");
const players = document.querySelectorAll("audio");
document.addEventListener("play", e => players.forEach(a => a !== e.target && a.pause()), true);
form.onsubmit = e => { e.preventDefault(); const got = new FormData(form);
  const right = [...key].filter((k, i) => got.get("p" + i) === k).length;
  document.querySelector("#result").textContent = right + " of " + key.length + " right. Pure guessing gives about "
    + key.length / 2 + "; 15 or more means the mark can be heard."; };
</script>"""


def listen(work: Path, strength: float, pairs: int = 20, seconds: float = 8) -> None:
    out = work / "listen"
    out.mkdir(exist_ok=True)
    rng, key, html = random.Random(f"{strength} dB"), "", ""
    for i, files in enumerate(speech(work)[:pairs]):
        plain, marked, _ = embed(clip(files[5:], seconds), rng.randrange(1, marknumber.COUNT), strength)
        key += rng.choice("AB")
        choices = ""
        for name in "AB":
            sf.write(out / f"{i + 1}{name}.wav", marked if name == key[-1] else plain, OUT_SR, "PCM_24")
            choices += f'<label><input type="radio" name="p{i}" value="{name}" required>{name}'
            choices += f'<audio controls preload="none" src="{i + 1}{name}.wav?{strength}"></audio></label>'
        html += f"<fieldset><legend>Pair {i + 1}</legend>{choices}</fieldset>"
    (out / "index.html").write_text(PAGE.replace("KEY", key).replace("PAIRS", html))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["run", "unmarked", "youtube", "youtube-read", "listen"])
    ap.add_argument("work", type=Path)
    ap.add_argument("file", type=Path, nargs="?")
    ap.add_argument("--clips", type=int, default=40)
    ap.add_argument("--hours", type=float, default=2.0)
    ap.add_argument("--strength", type=float, default=loudmark.STRENGTH_DB, help="in dB")
    args = ap.parse_args()
    if args.what == "run":
        run(args.work, args.clips, args.strength)
    elif args.what == "unmarked":
        unmarked(args.work, args.hours)
    elif args.what == "listen":
        listen(args.work, args.strength)
    elif args.what == "youtube":
        youtube(args.work, args.clips, args.strength)
    else:
        youtube_read(args.work, args.file)


if __name__ == "__main__":
    main()
