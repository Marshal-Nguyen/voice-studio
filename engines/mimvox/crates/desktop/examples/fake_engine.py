"""Fake engine that speaks docs/protocol, for testing the Rust client without the ML stack.

Run by the client as `python -m mimvox_engine serve --runtime X --data-dir Y` with
PYTHONPATH=examples/fake_engine_src (the shim package forwards here). tts.generate "speaks" by writing
sine-tone WAV chunks (one per sentence) and emitting tts.chunk / tts.done.
"""

import json
import math
import os
import re
import shutil
import struct
import sys
import threading
import time
import wave
from pathlib import Path

OUT_LOCK = threading.Lock()
CANCELLED = set()
JOB_COUNTER = [0]
DESIGN_CANCEL = threading.Event()
BOOKS = {}
CASTS = set()
CASTING = [None]
VOICES = [
    {
        "id": "fake-voice",
        "name": "Fake voice",
        "created": "2026-01-01T00:00:00Z",
        "preset": "standard",
        "dataset_minutes": 6.4,
        "parts": 5,
        "trained": True,
        "trained_epochs": 300,
    }
]


def send(obj):
    with OUT_LOCK:
        sys.stdout.write(json.dumps(obj) + "\n")
        sys.stdout.flush()


def log(msg):
    sys.stderr.write(f"[fake-engine] {msg}\n")
    sys.stderr.flush()


def hello():
    return {
        "version": "0.1.0-fake",
        "device": {"backend": "cpu", "name": "Fake CPU", "vram_gb": 0.0},
        "models": {"tts": "ready", "rvc": "ready"},
        "speech_models": [
            {
                "id": "omnivoice",
                "name": "OmniVoice",
                "languages": ["en", "uk"],
                "design": True,
                "design_languages": ["en", "uk"],
                "marks": ["laugh", "slow"],
            }
        ],
    }


def write_tone(path, seconds, freq, rate=24000):
    n = int(seconds * rate)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            fade = min(1.0, i / 400, (n - i) / 400)
            frames += struct.pack("<h", int(9000 * fade * math.sin(2 * math.pi * freq * i / rate)))
        w.writeframes(bytes(frames))


def tts_job(data_dir, job, params):
    text = params["text"].strip()
    segments = [s.strip() for s in text.replace("!", ".").replace("?", ".").split(".") if s.strip()] or [text]
    tmp = data_dir / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    started = time.time()
    total = 0.0
    failure = os.environ.get("MIMVOX_FAKE_TTS_ERROR")
    if failure:
        send({"event": "tts.error", "job": job, "data": {"code": failure, "message": f"fake {failure}"}})
        return
    for i, seg in enumerate(segments):
        time.sleep(0.4)  # pretend to synthesise
        if job in CANCELLED:
            send({"event": "tts.error", "job": job, "data": {"code": "cancelled", "message": "cancelled"}})
            return
        dur = max(0.6, min(3.0, len(seg) * 0.06))
        path = tmp / f"{job}_{i}.wav"
        write_tone(path, dur, 330 + 60 * i)
        total += dur
        send({"event": "tts.chunk", "job": job, "data": {"index": i, "path": str(path.absolute()), "duration_s": dur}})
    out = data_dir / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    final = out / f"{job}.wav"
    write_tone(final, total, 330, rate=44100)
    send(
        {
            "event": "tts.done",
            "job": job,
            "data": {
                "path": str(final.absolute()),
                "path_play": str(final.absolute()),
                "duration_s": total,
                "elapsed_s": time.time() - started,
            },
        }
    )


def import_voice(params):
    """Like the engine's, without audio work: a model file that is not a zip is refused as not a voice model."""
    if params.get("bundle"):
        bundle = Path(params["bundle"])
        if not bundle.is_file():
            raise KeyError(str(bundle))
        source = json.loads(bundle.read_bytes()[2:])
        v = {**source, "id": f"v{len(VOICES) + 1}", "name": params.get("name") or source["name"], "parts": 0}
        VOICES.append(v)
        return v
    for key in ("rvc_model", "rvc_index", "reference_path"):
        if params.get(key) and not Path(params[key]).is_file():
            raise KeyError(f"{key}: file not found: {params[key]}")
    if not params.get("reference_path"):
        raise ValueError("give a 'reference_path'")
    model = params.get("rvc_model")
    if model:
        with Path(model).open("rb") as f:
            if f.read(2) != b"PK":
                raise BadRequest(
                    "The model file is not a .pth model. If it came in a .zip, unpack it and choose the .pth inside."
                )
    epochs = re.search(r"_(\d+)e(?:_|\.)", Path(model or "").name)
    v = {
        "id": f"v{len(VOICES) + 1}",
        "name": params["name"],
        "created": "now",
        "preset": None,
        "language": params.get("language") or "en",
        "dataset_minutes": 0.0,
        "parts": 0,
        "trained": bool(model),
        "trained_epochs": int(epochs.group(1)) if epochs else None,
    }
    VOICES.append(v)
    return v


class BadRequest(Exception):
    pass


class Busy(Exception):
    pass


class Paused(Exception):
    pass


def design_takes(data_dir):
    root = data_dir / "design"
    takes = sorted((p for p in root.iterdir() if (p / "take.json").is_file()), reverse=True) if root.is_dir() else []
    return [json.loads((p / "take.json").read_text()) for p in takes]


def design_job(data_dir, rid, params):
    """voices.design answers when the take is made; text with "slow" in it waits for voices.design_cancel."""
    DESIGN_CANCEL.clear()
    if "slow" in params["text"] and DESIGN_CANCEL.wait(20):
        (data_dir / "design-cancelled").write_text("1")
        send({"id": rid, "error": {"code": "cancelled", "message": "Design was cancelled"}})
        return
    take_id = time.strftime("%Y%m%d-%H%M%S-") + str(time.time_ns())
    folder = data_dir / "design" / take_id
    folder.mkdir(parents=True)
    write_tone(folder / "voice.wav", 0.5, 330)
    take = {
        "id": take_id,
        "path": str((folder / "voice.wav").absolute()),
        "reference": str((folder / "voice.wav").absolute()),
        "duration_s": 0.5,
        "model": params.get("model") or "omnivoice",
        "language": params["language"],
        "description": params.get("description") or "",
        "text": params["text"],
        "exact_stress": False,
        "clear": True,
        "when": "2026-01-01 00:00:00",
    }
    (folder / "take.json").write_text(json.dumps(take))
    send({"id": rid, "result": take})


def wav_seconds(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def recorded(data_dir, method, params):
    """Keeps the latest params of a method in <data>/<method>.json, for the tests to read."""
    (data_dir / f"{method}.json").write_text(json.dumps(params))


def line_count(part):
    if part.get("segments") is not None:
        return len(part["segments"])
    if part.get("segments_path"):
        return len(json.loads(Path(part["segments_path"]).read_text(encoding="utf-8"))["segments"])
    return 0


def later(prefix, stage, finish):
    """A job of one progress event, then the end event finish() returns as (event, data)."""
    job = next_job()

    def run():
        time.sleep(0.3)  # after the answer with the job, as the engine sends them
        send({"event": f"{prefix}.progress", "job": job, "data": {"stage": stage, "pct": 50.0}})
        time.sleep(0.2)
        if job in CANCELLED:
            send({"event": f"{prefix}.error", "job": job, "data": {"code": "cancelled", "message": "cancelled"}})
            return
        try:
            event, data = finish()
        except Exception as e:
            send({"event": f"{prefix}.error", "job": job, "data": {"code": "internal", "message": str(e)}})
            return
        send({"event": event, "job": job, "data": data})

    threading.Thread(target=run, daemon=True).start()
    return {"job": job}


def video_export(params):
    """Writes a placeholder at dest; the parts follow one another by their WAV lengths."""
    if bool(params.get("path")) == bool(params.get("parts")):
        raise BadRequest("give 'path' or 'parts'")
    if not Path(params.get("dest") or "").is_absolute():
        raise BadRequest("'dest' must be an absolute file path")
    one = {k: params[k] for k in ("path", "segments", "segments_path") if k in params}
    parts = params.get("parts") or [one]

    def finish():
        timings, start = [], 0.0
        for p in parts:
            d = wav_seconds(p["path"])
            timings.append({"path": p["path"], "start": round(start, 3), "duration_s": round(d, 3)})
            start += d
        dest = Path(params["dest"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"fake video")
        lines = sum(line_count(p) for p in parts)
        subtitles = {"lines": lines, "source": "recorded"} if params.get("subtitles") and lines else None
        done = {"dest": str(dest), "duration_s": round(start, 3), "copied": False, "subtitles": subtitles}
        return "video.done", {**done, "parts": timings}

    return later("video", "encode", finish)


def redub_result(data_dir, job_params, fields):
    out = data_dir / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    stem = f"redub_{time.time_ns()}"
    write_tone(out / f"{stem}.wav", 1.0, 330)
    video = None
    if job_params.get("output") == "video" or job_params.get("mode") == "subtitles":
        video = out / f"{stem}.mp4"
        video.write_bytes(b"fake video")
    audio = str((out / f"{stem}.wav").absolute())
    burned = bool(job_params.get("subtitles")) or job_params.get("mode") == "subtitles"
    lines = len(job_params.get("segments") or [{}, {}]) if burned else 0
    return {
        "path": audio,
        "path_play": audio,
        "format": "wav",
        "duration_s": 1.0,
        "elapsed_s": 0.3,
        "output": "video" if video else "audio",
        "video_path": str(video.absolute()) if video else None,
        "subtitles_burned": burned,
        "subtitle_lines": lines,
        **fields,
    }


TRANSCRIPT = [
    {
        "index": 0,
        "start": 0.0,
        "end": 1.0,
        "text": "Hello there.",
        "words": [[0.0, 0.4, "Hello"], [0.5, 1.0, "there."]],
    },
    {"index": 1, "start": 1.2, "end": 2.0, "text": "Goodbye.", "words": [[1.2, 2.0, "Goodbye."]]},
]
DATASETS = {}
TRAINING = {}


def redub_render(data_dir, params):
    mode = params.get("mode")
    if mode in ("subtitles", "respeak") and not params.get("segments"):
        raise BadRequest(f"{mode} needs 'segments'")
    fields = {"mode": mode, "language": params.get("language")}
    if mode == "subtitles":
        fields["segments"] = params["segments"]
    else:
        voice = next((v for v in VOICES if v["id"] == params.get("voice_id")), None)
        if voice is None:
            raise KeyError("voice")
        if mode == "convert" and not voice["trained"]:
            raise BadRequest("This voice has no trained voice-conversion model")
        if mode not in ("convert", "respeak"):
            raise BadRequest(f"unknown mode {mode}")
    return later("redub", "encode", lambda: ("redub.done", redub_result(data_dir, params, fields)))


def voice_of(params, key="id"):
    voice = next((v for v in VOICES if v["id"] == params.get(key)), None)
    if voice is None:
        raise KeyError(params.get(key))
    return voice


def summary_of(voice):
    parts = DATASETS.get(voice["id"], {})
    minutes = sum(parts.values()) / 60
    return {
        "total_minutes": minutes,
        "usable_minutes": minutes,
        "parts": [{"index": i, "duration_s": d, "verdict": "ok", "issues": []} for i, d in sorted(parts.items())],
        "level": "trainable" if minutes >= 3 else "zero_shot" if parts else "too_short",
        "message": "fake",
        "recommended_epochs": 300 if minutes >= 3 else 0,
        "has_reference": bool(parts),
    }


def media_combine(data_dir, params):
    """Joins the readable WAVs; "auto" hears Ukrainian, which an empty voice takes."""
    paths = params.get("paths")
    if not isinstance(paths, list) or not paths:
        raise BadRequest("'paths' must be a non-empty list")
    used = [p for p in paths if Path(p).is_file()]
    skipped = [{"name": Path(p).name, "path": p, "reason": "not found"} for p in paths if p not in used]
    if not used:
        raise BadRequest("None of the files has usable speech.")
    total = sum(wav_seconds(p) for p in used)
    out = data_dir / "tmp" / "combined"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"combined_{time.time_ns()}.wav"
    write_tone(path, total, 220)
    language, language_set = None, False
    if params.get("language") == "auto":
        language = "uk"
        voice = next((v for v in VOICES if v["id"] == params.get("voice_id")), None)
        if voice is not None and not DATASETS.get(voice["id"]):
            voice["language"], language_set = language, True
    files = [
        {"name": Path(p).name, "duration_s": wav_seconds(p), "truncated": False, "music_removed": False} for p in used
    ]
    return {
        "path": str(path.absolute()),
        "duration_s": total,
        "files": files,
        "skipped": skipped,
        "unused": [],
        "language": language,
        "language_set": language_set,
        "music_removed": False,
        "music_files": 0,
        "music_reason": "turned off" if params.get("remove_music") is False else None,
        "music_reason_code": "off" if params.get("remove_music") is False else None,
    }


def dataset_add(params):
    voice = voice_of(params, "voice_id")
    if not Path(params["path"]).is_file():
        raise KeyError(params["path"])
    parts = DATASETS.setdefault(voice["id"], {})
    parts[int(params["part_index"])] = wav_seconds(params["path"])
    voice["parts"], voice["dataset_minutes"] = len(parts), sum(parts.values()) / 60
    part = {"index": int(params["part_index"]), "duration_s": parts[int(params["part_index"])], "verdict": "ok"}
    return {"part": {**part, "issues": []}, "summary": summary_of(voice)}


def train_job(voice, job, start_epoch, total):
    run = TRAINING[voice["id"]]
    for epoch in range(start_epoch, total + 1):
        time.sleep(0.15)  # pretend to train an epoch
        if job in CANCELLED:
            TRAINING.pop(voice["id"], None)
            voice["training_paused"] = None
            send({"event": "train.error", "job": job, "data": {"code": "cancelled", "message": "cancelled"}})
            return
        if run.get("pause"):
            run["pause"] = False
            TRAINING.pop(voice["id"], None)
            voice["training_paused"] = {"epoch": epoch - 1, "total_epochs": total, "paused_at": "now"}
            paused = {"voice_id": voice["id"], "epoch": epoch - 1, "total_epochs": total, "reached_epoch": epoch - 1}
            send({"event": "train.paused", "job": job, "data": {**paused, "paused_at": "now"}})
            return
        pct = 15 + 80 * epoch / total
        progress = {"stage": "train", "epoch": epoch, "total_epochs": total, "pct": pct, "eta_s": None}
        send({"event": "train.progress", "job": job, "data": progress})
    TRAINING.pop(voice["id"], None)
    voice.update(trained=True, trained_epochs=total, training_paused=None)
    send({"event": "train.done", "job": job, "data": {"voice_id": voice["id"], "epochs": total, "elapsed_s": 1.0}})


def train_start(params, resume):
    voice = voice_of(params, "voice_id")
    paused = voice.get("training_paused")
    if TRAINING:
        raise Busy("A training is running")
    if resume:
        if not paused:
            raise BadRequest("no paused training")
        start, total = paused["epoch"] + 1, paused["total_epochs"]
    else:
        if paused and not params.get("restart"):
            raise Paused(f"A training of this voice is paused at epoch {paused['epoch']} of {paused['total_epochs']}.")
        if not DATASETS.get(voice["id"]) and not voice["trained"]:
            raise BadRequest("too little dataset")
        start, total = 1, int(params.get("epochs") or 4)
        voice["training_paused"] = None
    job = next_job()
    TRAINING[voice["id"]] = {"job": job}
    threading.Thread(target=train_job, args=(voice, job, start, total), daemon=True).start()
    return {"job": job}


def train_control(params, method):
    if params.get("voice_id") and method == "train.cancel":
        voice = voice_of(params, "voice_id")
        voice["training_paused"] = None
        return {}
    run = next((r for r in TRAINING.values() if r["job"] == params.get("job")), None)
    if run is None:
        raise KeyError(params.get("job"))
    if method == "train.pause":
        run["pause"] = True
        return {"pausing": True}
    CANCELLED.add(params["job"])
    return {}


def audio_export(params):
    src = Path(params["path"])
    if not src.is_file():
        raise KeyError(str(src))
    fmt = params["format"]
    dest = Path(params["dest"]) if params.get("dest") else src.with_suffix(f".{fmt}")
    if dest == src:
        dest = src.with_name(f"{src.stem}_export.{fmt}")
    shutil.copyfile(src, dest)
    return {"path": str(dest), "size_bytes": dest.stat().st_size}


def srt_time(t):
    return f"{int(t // 3600):02d}:{int(t // 60 % 60):02d}:{t % 60:06.3f}".replace(".", ",")


def subtitles_export(data_dir, params):
    """One cue per line, written as SRT whatever the format."""
    recorded(data_dir, "subtitles.export", params)
    fmt, dest = params.get("format"), Path(params.get("dest") or "")
    if fmt not in ("srt", "vtt", "sbv") or not dest.is_absolute() or dest.suffix != f".{fmt}":
        raise BadRequest("'format' must be srt, vtt or sbv and 'dest' an absolute path ending in it")
    segs, source = params.get("segments"), "given"
    if segs is None and params.get("segments_path"):
        segs, source = json.loads(Path(params["segments_path"]).read_text(encoding="utf-8"))["segments"], "recorded"
    if segs is None and params.get("path"):
        segs, source = [{"start": 0.0, "end": wav_seconds(params["path"]), "text": "Recorded."}], "recorded"
    if not segs:
        raise BadRequest("give 'segments', 'segments_path' or 'path'")
    cues = [f"{k}\n{srt_time(s['start'])} --> {srt_time(s['end'])}\n{s['text']}\n" for k, s in enumerate(segs, 1)]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(cues), encoding="utf-8")
    return {"path": str(dest), "cues": len(cues), "source": source, "size_bytes": dest.stat().st_size}


def outputs_delete(data_dir, params):
    path = Path(params["path"])
    out = (data_dir / "outputs").absolute()
    if not path.is_absolute() or path.parent != out:
        raise BadRequest("only results in <data>/outputs can be deleted")
    deleted = []
    for p in sorted(out.glob(f"{path.stem}.*")):
        p.unlink()
        deleted.append(str(p))
    return {"deleted": deleted}


def voices_export(data_dir, params):
    voice = voice_of(params)
    dest = Path(params["dest"]) if params.get("dest") else data_dir / "tmp" / "export" / f"{voice['id']}-0123.mimvoice"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b"PK" + json.dumps(voice).encode())
    return {
        "path": str(dest.absolute()),
        "sha256": "0" * 64,
        "bytes": dest.stat().st_size,
        "files": [],
        "engine": "fake",
    }


def next_job():
    JOB_COUNTER[0] += 1
    return f"job{JOB_COUNTER[0]}"


def import_text(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    chapters, title = [], None
    for line in lines:
        if line.startswith("Chapter "):
            chapters.append({"title": line.strip(), "text": ""})
        elif chapters:
            chapters[-1]["text"] = (chapters[-1]["text"] + "\n" + line).strip()
        elif line.strip() and title is None:
            title = line.strip()
    for c in chapters:
        c["words"] = len(c["text"].split())
    return {
        "path": path,
        "name": Path(path).name,
        "format": "txt",
        "title": title,
        "language": "en",
        "words": sum(c["words"] for c in chapters),
        "chapters": chapters,
        "parts": None,
        "warnings": [],
        "meta": {"authors": [], "description": None, "language_tag": None, "date": None, "cover": None},
    }


def book_summary(book):
    done = sum(1 for c in book["chapters"] if c.get("done"))
    return {
        "id": book["id"],
        "title": book["title"],
        "status": book["status"],
        "job": book.get("job"),
        "chapters": len(book["chapters"]),
        "chapters_done": done,
        "percent": 100.0 * done / len(book["chapters"]),
    }


def book_job(book, job):
    n = len(book["chapters"])
    for k, chapter in enumerate(book["chapters"]):
        if chapter.get("done"):
            continue
        time.sleep(0.4)  # pretend to read the chapter
        if book.get("pause"):
            book["status"], book["pause"] = "paused", False
            send({"event": "book.paused", "job": job, "data": book_summary(book)})
            return
        chapter["done"] = True
        summary = book_summary(book)
        send(
            {
                "event": "book.progress",
                "job": job,
                "data": {"id": book["id"], "chapter": k, "chapters": n, "percent": summary["percent"]},
            }
        )
        send({"event": "book.chapter", "job": job, "data": {"id": book["id"], "index": k, "title": chapter["title"]}})
    book["status"] = "done"
    send({"event": "book.done", "job": job, "data": {"id": book["id"], "folder": book["folder"], "chapters": n}})


CAST_SUMMARY = {
    "mode": "fast",
    "narrator": {"first_person": False, "name": ""},
    "characters": [{"name": "Anna", "gender": "f", "lines": 2}, {"name": "Tom", "gender": "m", "lines": 1}],
    "lines": {"men": 1, "women": 2, "narrator": 0},
    "voices": {"narrator": "male, middle-aged", "men": "male, young adult", "women": "female, young adult"},
}


def book_cast(params):
    """Finds the speakers once per chapters, language and mode; asking again answers at once with job null."""
    key = json.dumps([[c["text"] for c in params["chapters"]], params.get("language"), params.get("cast", "fast")])
    if key in CASTS and not params.get("again"):
        return {"key": "cast1", "job": None, **CAST_SUMMARY}
    job = next_job()
    CASTING[0] = job

    def run():
        time.sleep(0.3)  # after the answer with the job, as the engine sends them
        send({"event": "book.cast_progress", "job": job, "data": {"key": "cast1", "pct": 50.0}})
        time.sleep(0.3)
        CASTING[0] = None
        if job in CANCELLED:
            data = {"key": "cast1", "code": "cancelled", "message": "finding the speakers was cancelled"}
            send({"event": "book.cast_error", "job": job, "data": data})
            return
        CASTS.add(key)
        send({"event": "book.cast_done", "job": job, "data": {"key": "cast1", **CAST_SUMMARY}})

    threading.Thread(target=run, daemon=True).start()
    return {"key": "cast1", "job": job}


def start_book(data_dir, book):
    job = next_job()
    book["status"], book["job"] = "running", job
    threading.Thread(target=book_job, args=(book, job), daemon=True).start()
    return {"id": book["id"], "job": job, "folder": book["folder"], "chapters": len(book["chapters"])}


def handle(data_dir, req):
    rid, method, params = req.get("id"), req.get("method"), req.get("params") or {}
    try:
        if method == "hello":
            result = hello()
        elif method == "engine.language":
            result = {}
        elif method == "text.language":
            text = params.get("text") or ""
            result = {"language": "uk" if any("\u0400" <= ch <= "\u04ff" for ch in text) else None}
        elif method == "voices.list":
            result = {"voices": VOICES}
        elif method == "voices.create":
            v = {
                "id": f"v{len(VOICES) + 1}",
                "name": params["name"],
                "created": "now",
                "preset": None,
                "language": params.get("language") or "en",
                "dataset_minutes": 0.0,
                "parts": 0,
                "trained": False,
                "trained_epochs": None,
            }
            VOICES.append(v)
            result = {"voice": v}
        elif method == "voices.import":
            result = {"voice": import_voice(params)}
        elif method == "voices.rename":
            recorded(data_dir, method, params)
            voice = voice_of(params)
            for key in ("name", "language"):
                if params.get(key):
                    voice[key] = params[key]
            result = {"voice": voice}
        elif method == "voices.delete":
            VOICES.remove(voice_of(params))
            result = {}
        elif method == "voices.export":
            result = voices_export(data_dir, params)
        elif method == "media.combine":
            recorded(data_dir, method, params)
            result = media_combine(data_dir, params)
        elif method == "dataset.add":
            result = dataset_add(params)
        elif method == "dataset.remove":
            voice = voice_of(params, "voice_id")
            DATASETS.get(voice["id"], {}).pop(int(params["part_index"]), None)
            result = {"summary": summary_of(voice)}
        elif method == "dataset.summary":
            result = summary_of(voice_of(params, "voice_id"))
        elif method == "dataset.clean":
            recorded(data_dir, method, params)
            voice_of(params, "voice_id")
            result = {"part": {"index": int(params["part_index"]), "clean": bool(params["clean"])}}
        elif method == "voices.reference_from_media":
            recorded(data_dir, method, params)
            voice = voice_of(params)
            lang = params.get("language")
            if lang:
                voice["references"] = sorted({*voice.get("references", []), lang})
            result = later(
                "voices.media", "pool", lambda: ("voices.media.done", {"language": lang, "duration_s": 10.0})
            )
        elif method == "voices.remove_reference":
            voice = voice_of(params)
            if params["language"] not in voice.get("references", []):
                raise KeyError(params["language"])
            voice["references"].remove(params["language"])
            result = {"references": voice["references"]}
        elif method in ("train.start", "train.resume"):
            recorded(data_dir, method, params)
            result = train_start(params, method == "train.resume")
        elif method in ("train.pause", "train.cancel"):
            result = train_control(params, method)
        elif method == "audio.export":
            result = audio_export(params)
        elif method == "subtitles.export":
            result = subtitles_export(data_dir, params)
        elif method == "outputs.delete":
            result = outputs_delete(data_dir, params)
        elif method == "presets.list":
            result = {
                "presets": [
                    {
                        "id": "quick",
                        "title": "Quick",
                        "description": "1 minute",
                        "target_minutes": 1,
                        "trains_rvc": False,
                        "parts": [{"index": 1, "title": "Part 1", "text": "Hello there.", "est_seconds": 5}],
                    }
                ]
            }
        elif method == "text.analyze":
            words = len(params["text"].split())
            result = {
                "words": words,
                "est_minutes": words / 150,
                "phoneme_coverage": 0.9,
                "missing_phonemes": ["ZH"],
                "level": "zero_shot",
                "message": "fake",
                "parts": [],
            }
        elif method == "tts.generate":
            recorded(data_dir, method, params)
            if not any(v["id"] == params.get("voice_id") for v in VOICES):
                raise KeyError("voice")
            job = next_job()
            threading.Thread(target=tts_job, args=(data_dir, job, params), daemon=True).start()
            result = {"job": job}
        elif method == "voices.design":
            threading.Thread(target=design_job, args=(data_dir, rid, params), daemon=True).start()
            return
        elif method == "voices.design_cancel":
            DESIGN_CANCEL.set()
            result = {"cancelled": True}
        elif method == "voices.design_takes":
            result = {"takes": design_takes(data_dir)}
        elif method == "voices.design_delete":
            for t in design_takes(data_dir):
                if params.get("all") or t["id"] == params.get("id"):
                    shutil.rmtree(data_dir / "design" / t["id"])
            result = {"takes": design_takes(data_dir)}
        elif method in ("video.export", "redub.transcribe", "redub.render", "redub.dub"):
            recorded(data_dir, method, params)
            if not Path(params.get("path") or params["parts"][0]["path"]).is_file():
                raise KeyError(params.get("path"))
            if method == "video.export":
                result = video_export(params)
            elif method == "redub.transcribe":
                lang = params.get("language") if params.get("language") not in (None, "auto") else "en"
                transcript = {"language": lang, "source_language": lang, "duration_s": 2.0, "model": "turbo"}
                segments = TRANSCRIPT
                to = params.get("translate_to")
                if to and to != lang:
                    transcript |= {"translated": True, "target_language": to}
                    segments = [{**s, "text": f"[{to}] {s['text']}", "source_text": s["text"]} for s in TRANSCRIPT]
                result = later(
                    "redub", "transcribe", lambda: ("redub.transcript", {**transcript, "segments": segments})
                )
            elif method == "redub.render":
                result = redub_render(data_dir, params)
            else:
                if not any(v["id"] == params.get("voice_id") for v in VOICES):
                    raise KeyError("voice")
                fields = {"mode": "dub", "language": "en", "target_language": params.get("target_language", "en")}
                result = later("redub", "speak", lambda: ("redub.done", redub_result(data_dir, params, fields)))
        elif method in ("video.cancel", "redub.cancel"):
            CANCELLED.add(params.get("job"))
            result = {"cancelled": True}
        elif method == "tts.cancel":
            CANCELLED.add(params.get("job"))
            result = {}
        elif method == "outputs.list":
            out = data_dir / "outputs"
            names = sorted((p.name for p in out.iterdir()), reverse=True) if out.is_dir() else []
            result = {
                "results": [
                    {
                        "id": Path(n).stem,
                        "kind": "speak",
                        "name": n,
                        "path": str((out / n).absolute()),
                        "duration_s": 1.0,
                        "voice_name": "Fake voice",
                        "text": "Hello there.",
                    }
                    for n in names
                    if n.endswith(".wav")
                ],
                "more": False,
            }
        elif method == "text.import":
            result = import_text(params["path"])
        elif method == "book.cast":
            recorded(data_dir, method, params)
            result = book_cast(params)
        elif method == "book.cast_cancel":
            result = {"cancelled": CASTING[0] is not None}
            CANCELLED.add(CASTING[0])
        elif method == "book.start":
            recorded(data_dir, method, params)
            ids = [params.get("voice_id"), *(params.get("voices") or {}).values()]
            if not all(any(v["id"] == i for v in VOICES) for i in ids):
                raise KeyError("voice")
            book_id = f"book{len(BOOKS) + 1}"
            book = {
                "id": book_id,
                "title": params["title"],
                "params": params,
                "chapters": [dict(c) for c in params["chapters"]],
                "folder": str((data_dir / "outputs" / "books" / params["title"]).absolute()),
            }
            BOOKS[book_id] = book
            result = start_book(data_dir, book)
        elif method == "book.pause":
            BOOKS[params["id"]]["pause"] = True
            result = {}
        elif method == "book.resume":
            result = start_book(data_dir, BOOKS[params["id"]])
        elif method == "book.get":
            book = BOOKS[params["id"]]
            result = {
                **book_summary(book),
                "settings": book["params"],
                "chapter_list": [
                    {"index": i, "title": c["title"], "status": "done" if c.get("done") else "waiting"}
                    for i, c in enumerate(book["chapters"])
                ],
            }
        elif method in ("book.add", "book.reread", "book.settings", "book.cancel", "book.delete"):
            recorded(data_dir, method, params)
            book = BOOKS[params["id"]]
            if method == "book.delete":
                BOOKS.pop(book["id"])
            result = book_summary(book) if method in ("book.add", "book.reread") else {}
        elif method == "book.list":
            result = {"books": [book_summary(b) for b in BOOKS.values()]}
        elif method == "shutdown":
            send({"id": rid, "result": {}})
            log("shutdown requested")
            os._exit(0)
        else:
            send({"id": rid, "error": {"code": "not_found", "message": f"unknown method {method}"}})
            return
        send({"id": rid, "result": result})
    except KeyError as e:
        send({"id": rid, "error": {"code": "not_found", "message": f"not found: {e}"}})
    except BadRequest as e:
        send({"id": rid, "error": {"code": "bad_request", "message": str(e)}})
    except Busy as e:
        send({"id": rid, "error": {"code": "busy", "message": str(e)}})
    except Paused as e:
        send({"id": rid, "error": {"code": "paused", "message": str(e)}})
    except Exception as e:
        send({"id": rid, "error": {"code": "internal", "message": str(e)}})


def main():
    args = sys.argv[1:]
    if not args or args[0] != "serve":
        log("usage: serve --runtime X --data-dir Y")
        return 2
    data_dir = Path(args[args.index("--data-dir") + 1])
    log(f"starting, data dir {data_dir}")
    time.sleep(0.3)
    send({"event": "ready", "data": hello()})
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            log(f"bad json: {line}")
            continue
        handle(data_dir, req)
    log("stdin closed, exiting")
    return 0


if __name__ == "__main__":
    sys.exit(main())
