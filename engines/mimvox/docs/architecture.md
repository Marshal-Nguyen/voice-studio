# Architecture

Mimvox has these runtime parts: the **app** (Rust), the **engine** (Python, a child process of the app), the
**OmniVoice worker** (the speech model, a child process of the engine with the engine's interpreter), the **RVC worker**
(a child process of the engine in a second virtual environment) and the **speech worker** (Whisper for Redub, with
Omnilingual ASR for the languages Whisper writes down badly when that part is installed, and Mel-Band RoFormer for
removing background music from media files, a child process of the engine with the engine's interpreter) and the **zero-shot converter** (Chatterbox's voice converter, the native accent of untrained voices, hosted by the OmniVoice
worker and loaded on first use). The engine itself marks generated speech with very small changes in loudness
(`loudmark.py`). RVC **training** is run by the engine
as a job in the second environment (Applio's CLI).

Other programs reach the same engine through the **local HTTP API**, served by the app (Settings, API) or, without
the window, by **`mimvox-server`**, which starts the engine itself. **`mimvox-mcp`**, the MCP server for AI
assistants, is a client of that API and never touches an engine. Only one engine runs per data folder.

## Crates

The Rust side is one Cargo workspace (`Cargo.toml` at the root):

| Crate | Binary | What it is |
| --- | --- | --- |
| `crates/desktop` | `mimvox` | the desktop app: Rune UI, audio, setup runner, updater; `mimvox serve` and `mimvox mcp` run the two binaries below |
| `crates/engine-client` | | starts the engine process, speaks its JSON lines, holds `engine.lock`; the protocol types (`protocol.rs`); `path.rs` and `path/full.rs` ask the system about every path |
| `crates/api` | | the HTTP API as a library (axum): routes, token, OpenAI-compatible speech and transcription, `/docs` and `/openapi.json`, and `host`, which the app serves it with |
| `crates/server` | `mimvox-server` | the HTTP API without the window: finds the data folder as the app does, starts and restarts the engine |
| `crates/mcp` | `mimvox-mcp` | the MCP server (`rmcp`), over stdio or streamable HTTP, a client of the HTTP API |
| `crates/xtask` | | `cargo xtask release X.Y.Z` and `cargo xtask shots`: the release branch, versions, changelogs, screenshots |
| `crates/release-check` | `mimvox-release-check` | a fresh install and a speech check on the test machines over SSH, before a tag |
| `crates/path-view` | `mimvox-path-view` | what Rust's standard library does with the paths `tools/paths/oracle.py` asks about |

The first three binaries ship in every installer; the last three crates are tools for development and CI. The engine stays Python (`engine/`), for the ML work.

## Overview

```mermaid
flowchart LR
    subgraph APP["App (Rust, Rune)"]
        UI["UI screens<br/>onboarding, record, train, voices, speak"]
        AUD["Audio<br/>cpal capture and playback, hound WAV"]
        CLI["Engine client<br/>event-driven, never blocks the UI"]
        UI --- AUD
        UI --- CLI
    end

    subgraph ENG["Engine venv (Python 3.14, torch 2.11, transformers 5)"]
        SRV["Server<br/>asyncio loop: requests, job tasks, events"]
        DS["Dataset<br/>recording checks, text analysis"]
        TTS["Speech backend<br/>OmniVoice client"]
        TRN["Training driver"]
        OVW["OmniVoice worker<br/>persistent, model kept loaded"]
        SPW["Speech worker<br/>Whisper, Omnilingual ASR + Mel-Band RoFormer"]
        ZSW["Zero-shot converter<br/>Chatterbox, native accent of untrained voices"]
        SRV --- DS
        SRV --- TTS
        SRV --- TRN
    end

    subgraph RVC["Applio venv (separate torch)"]
        WRK["RVC worker<br/>persistent, model kept loaded"]
        PRE["Applio core.py<br/>preprocess, extract, train, index"]
    end

    DATA[("Data folder<br/>voices, outputs, tmp")]
    MODELS[("runtime/<br/>engine, applio, models")]

    CLI <-- "stdin / stdout<br/>JSON lines" --> SRV
    TTS <-- "JSON lines" --> OVW
    OVW -- "24 kHz speech (file path)" --> WRK
    WRK -- "40 kHz converted speech" --> SRV
    TRN -- "subprocess" --> PRE
    SRV -- "JSON lines" --> SPW
    OVW -. "native accent, untrained voice" .-> ZSW
    ZSW -- "22 kHz converted speech" --> SRV
    AUD --> DATA
    SRV --> DATA
    PRE --> DATA
    OVW --> MODELS
    WRK --> MODELS
    ZSW --> MODELS
    PRE --> MODELS
```

### Why these processes

- **Two Python environments.** The engine environment (OmniVoice, Whisper) runs Python 3.14 with torch 2.11 and
  transformers 5; Applio runs Python 3.12 with torch 2.11. They cannot share one environment, so RVC lives in its own,
  behind a worker process.
- **Models in worker processes.** OmniVoice, RVC and Whisper/Mel-Band RoFormer each run in a persistent worker, and translation (Hy-MT3) in
  llama.cpp's server, which runs only while it translates: a native crash cannot
  take the engine down, and handing the GPU to a training is ending the processes (all their VRAM and host RAM back at
  once).
- **Memory limits that hold, on any hardware.** Mimvox never predicts from fixed figures whether a model fits: every
  model tries the graphics card, then the processor, and only what actually ran out counts. Every worker caps its
  PyTorch GPU allocator at what it holds plus what the card has free (`worker_kit.gpu_fence`): on Windows the NVIDIA
  driver would otherwise move an overflow into system RAM until the whole system runs out. An op that does not fit
  fails with `no_vram`; the engine asks the idle workers to drop their models, then stops them, and retries
  (`workerproc.make_room`, `stop_idle`); a model that still does not fit moves to the processor. When RAM runs short is
  the operating system's call (`memguard.py`). Linux: a watcher thread stops the largest worker while the kernel
  reports memory pressure (30 % of the last second with some task waiting for memory, from `/proc/pressure/memory`),
  the system reads memory back from disk in that second (`pgmajfault` in `/proc/vmstat`) and Mimvox's workers grow; the engine starts itself again in its own systemd scope with no swap and
  `OOMPolicy=continue`, so the OOM killer stops only a worker, and the engine reads such a kill from the scope's
  `memory.events`. Windows: the same watcher; it touches a ring of 1 MB slices, one per cycle, and the sign is the
  slice it touched 2 s before being out of its working set (`QueryWorkingSetEx`) and 20 times slower to touch than
  right after, so it came back from disk; Windows also trims memory it keeps in RAM, which comes back at little cost.
  The low-memory notification fires on ordinary paging, so it is not used; the engine and its workers share one Job Object capped at the commit limit less what other programs
  use (GPU memory counts against commit under WDDM). A worker stopped for memory, or still out of it after the retries, is ended so nothing stays half loaded, and
  the request fails with `no_memory` and a sentence naming the model and what was short (`workerproc.out_of_memory`).
- **A persistent engine.** Loading the models is the slow part. The engine starts once with the app and keeps OmniVoice
  and the RVC worker loaded in GPU memory, so each phrase pays only for synthesis (see
  [performance.md](performance.md)).
- **The app never blocks and never polls.** A reader thread hands every engine line to the UI thread as an event
  (Rune's `AppHandle::update_if` wakes the event loop); audio callbacks, file dialogs and subprocess readers do the
  same, and the few clocks (toast expiry, a running job's elapsed time) are timer deadlines (`Tx::wake_at`). An idle
  window draws nothing and wakes for nothing (`crates/desktop/src/ui/events.rs`).

## Engine internals (event-driven)

The engine never polls: no `while True`, no sleep loops, no "check every N ms". Everything is driven by events on
**one asyncio event loop** (`server.py`, helpers in `aio.py`).

| Piece | How it works |
| --- | --- |
| Requests | The protocol pipe is read line by line as lines arrive (Windows: one reader thread that hands each line to the loop with `call_soon_threadsafe`; elsewhere an asyncio pipe reader). Each request is a task. `async def` handlers run on the loop (they own the shared state: job slot, model status, workers, so no locks are needed); plain `def` handlers (dataset, voices) run on the IO pool. |
| Output | Results and events go through one queue drained by a single writer coroutine (order kept; the bytes are written on a dedicated thread so a slow reader never blocks the loop). `ctx.emit` is callable from any thread. |
| Jobs | `ctx.start_job` makes a task; `*.cancel` cancels it. A generation is a producer task (synthesis) and a consumer task (RVC, resample, `tts.chunk`) joined by a bounded queue (`aio.gather_or_cancel`). |
| GPU | One single-thread executor (`aio.GPU`) for in-process model calls (none today: OmniVoice, RVC and Whisper run in workers whose request queues serialize their calls). Training's hand-over is two awaited steps: release the speech backend (its worker exits) + stop the other workers (exits awaited), then a background reload when the job ends. The `models` events are unchanged. |
| Workers | `workerproc.WorkerClient`: one owner task per worker consumes a request queue, starts the process when needed (asyncio subprocess streams), writes one request `{"id","op",...}` and awaits its reply. A reader task resolves replies by `id` and turns `progress` lines into callbacks; at EOF it awaits the exit and fails every pending future, and the next request restarts the process. Timeouts are timers on the awaited reply. Worker side (`worker_kit.py`): stdin reader thread -> loop -> one op thread; idle unload / exit are `call_later` timers. |
| Training | Applio steps are asyncio subprocesses; progress events come from their output lines; cancel = task cancellation + process-tree kill (`taskkill /T` on Windows, the process group elsewhere), awaited; pause = the line watcher stops the tree right after a checkpoint is on disk (or when a `call_later` patience timer fires). |
| Paths | `pathcheck.py` asks the system about each path a request, a setting or the command line gives, before it is used. Setup loads the same file. |
| Shutdown | `shutdown` / stdin EOF: requests in flight answer, Applio's tree is stopped (the run stays resumable), jobs are cancelled, workers get `quit` and their exits are awaited. |

**Why stdin is detached.** On Windows every anonymous pipe is a synchronous file object, and Windows serializes all I/O
on such an object: while one thread waits in `ReadFile` on the pipe, any other request on that object waits until the
read completes. Loading DLLs (`import torch`) makes such a request on the standard input handle. In the speech worker
the stdin reader thread was always waiting, so `load_asr` (which imports torch) hung until the *next* line arrived;
`redub.prepare` waited for its reply forever and `redub.dub` queued behind it (the deadlock seen with py-spy; reproduced
in isolation: a request that imports torch never finished until a second line was written, with either stdin reader).
The engine and both workers therefore move the protocol pipe to a private descriptor and point fd 0 /
`STD_INPUT_HANDLE` at NUL before any thread reads it. The engine's own model loading had the same latent stall.

## Local HTTP API and MCP

```mermaid
flowchart LR
    P["Scripts, OpenAI clients"] -- "HTTP" --> H
    M["mimvox-mcp"] -- "HTTP" --> H
    A["AI assistant"] -- "MCP: stdio or HTTP" --> M
    subgraph HOST["the app (Settings, API) or mimvox-server"]
        H["crates/api<br/>routes, token, Hub"] --- C["Engine client"]
    end
    C <-- "JSON lines" --> E["Engine"]
```

- **One engine, two clients.** In the app the API's `Hub` sees every engine message first (`Hub::tee_sink`): it takes
  the answers to its own requests and fans events out to `/events`, and passes everything else to the UI as before.
  Both sides share the engine's request ids, so neither sees the other's answers. Changing the address, port or token
  restarts only the listener (`api::host`), never the engine. `mimvox-server` is the same library around an engine it
  starts itself (and starts again after a crash).
- **One engine per data folder.** Whoever starts an engine holds an OS lock on `<data>/engine.lock` (on Unix the
  engine inherits it; on Windows a job object ends the engine with its client), so the app and the server never
  drive two engines on the same voices.
- **Endpoints.** `POST /rpc` runs any engine method, `GET /events` streams its events (Server-Sent Events, a
  broadcast channel, no polling), `/files` uploads and downloads inside a few data folders only,
  `POST /v1/audio/speech` and `POST /v1/audio/transcriptions` are OpenAI-compatible (they run `tts.generate` and
  `redub.transcribe` and wait for the end event). `/openapi.json` is built from `crates/api/openapi/methods.json`,
  which unit tests keep equal to the engine's methods and events; `/docs` serves a bundled interactive reference
  (Scalar) from the binary.
- **Access.** Loopback by default; a token (`<data>/api/token`) is required off loopback, optional on it. Without a
  token, requests whose `Host`, `Origin` or `Sec-Fetch-Site` show a web page are refused.
- **MCP.** `mimvox-mcp` keeps one `/events` stream open to follow jobs, turns their progress into MCP progress
  notifications, and maps every tool to API calls (`engine_call` is `/rpc` itself).

Details, limits and error codes: [the engine protocol](protocol/09-http-api.md).

## TTS backends (multilingual seam)

The speech pipeline (`tts.generate`, `voices.warm`, Redub respeak and dub) never calls a model directly. Per segment it
picks the backend for the segment's language and awaits one call (`backends/__init__.py`):

```python
class TtsBackend(abc.ABC):
    name: str
    languages: frozenset[str]  # ISO 639-1 codes

    async def synthesize(self, text, lang, reference, params: SynthParams) -> str: ...  # writes a WAV, returns its path

    # optional: status(), load(runtime), release(), count_tokens(text), is_warm(reference), forget_reference()


SynthParams(out_path, temperature=0.8, quality="best", duration_factor=1.0, first=False)
```

- `reference` is the voice's `reference.wav`; the WAV may have any sample rate. RVC, 44.1 kHz resampling, pauses and
  Redub slot fitting happen afterwards, the same for every backend.
- Redub slot fitting (`redub/render.py`, `timing: "keep"`): `segment_factor` picks `duration_factor` before synthesis
  from the user's pace (`1 / speed`): a clip first uses the silence after its slot, then the factor goes down to
  `FIT_FLOOR` (0.85; never below the user's own pace either); `timing: "natural"` uses the user's pace alone
  (`natural_factor`) and places the clips one after the other, keeping the original pauses where the speech fits;
  after synthesis `stretch_rate` decides the speed-up (at most 1.15x), done by `media.time_stretch`: one ffmpeg run on
  the IO pool, raw samples through pipes, with the `rubberband` filter when the build has it (e.g. Ubuntu's ffmpeg on
  Linux usually does) and `atempo` (WSOLA) otherwise (the Applio ffmpeg on Windows). Without either the clip overruns.
  librosa's phase vocoder is no longer used: it made dubs sound metallic.
- OmniVoice (`backends/omnivoice.py`, 70 languages) is the backend; its status is the `tts` entry of the
  `models` event (IndexTTS-2.5, the earlier backend, was removed).
- HolosTTS (`backends/holos.py`, the optional `ukrainian` component) is registered before it and speaks Ukrainian when
  installed and loaded: IPA phonemes with the stress written in (dictionary + Stanza's morphology + an accentor), so
  the stress is decided by the text front-end, not guessed by the model. Its worker runs with the interpreter of its
  own environment (`runtime/holos/.venv`): patriotyk's fork of `ukrainian-word-stress` has the name of the lang-uk
  package in the engine venv. Not installed, failed or paused, it is skipped and OmniVoice speaks Ukrainian.
- VoxCPM2, Chatterbox, ZONOS3-Mini, dots.tts and Qwen3-TTS (`backends/clone.py`, the optional `voxcpm`, `chatterbox`,
  `zonos`, `dots` and `qwen` components) are registered after OmniVoice, so `model: "auto"` reaches them only for a language OmniVoice does
  not speak; a request names one with `model`. Each has its own environment (`runtime/<id>/.venv`: Chatterbox pins
  transformers 5.2, Qwen3-TTS 4.57, dots.tts needs packages of its own) and a worker that loads on first use. Only one of them is loaded at a time, and when the card is still short after `make_room`
  (`no_vram`), `workerproc.stop_idle` ends the idle workers: a released model still leaves its process's CUDA
  context and allocator cache (2.2 GB for OmniVoice's worker).
- Another backend is a module in `backends/` with a `TtsBackend` subclass, registered in `backends._builtin()`.
  In-process GPU work goes through `aio.run_gpu`, a model in another process behind a `workerproc.WorkerClient`, CPU
  work through `aio.run_io`;
  never block the loop. `load` is called at start-up and after a training, `release` before a training. The first
  registered backend that speaks a language and is `available()` wins. `tts.generate`'s `language` parameter and Redub's language guard accept
  every language in `backends.languages()`.

## Generation path

1. The app sends `tts.generate` with the voice, the text, its language and the sliders.
2. The engine splits the text into segments (the first sentence alone, then growing groups of sentences) and sends each
   to the OmniVoice worker, which spells out numbers and abbreviations for the language, clones the voice from its
   reference clip and synthesises (32 steps; 16 for the first segment and for *fast*; *Expressiveness* sets the sampling
   temperatures, *Speed* OmniVoice's speed).
3. If the voice has a trained RVC model, the engine sends each segment to the RVC worker, which converts it (rmvpe,
   index rate from *Voice match*, capped at 0.3 for a language the voice was not recorded in, protect 0.33, pitch 0).
   Without a trained model the zero-shot audio is returned as is. With the native accent (`accent: "native-us"`)
   OmniVoice speaks from a shipped native clip instead, and the RVC worker (trained voice) or the zero-shot converter
   (untrained voice; Chatterbox's, timbre from `reference.wav`) converts each segment (`accent.py`, `zsvc.py`).
4. After each segment, the engine emits `tts.chunk` with the path of the final audio so the app can play it at once;
   at the end it saves the whole phrase as one file in the requested `output_format` (WAV by default; other formats are
   encoded from a 44.1 kHz WAV kept in `tmp/play/` for playback) and emits `tts.done` with both paths.

## Speech model: OmniVoice

**OmniVoice** (k2-fsa, a 0.6B diffusion language model, CC BY-NC weights) speaks every language the app offers, 70 in
all (every language with at least ~100 h of its training data, and a few with less that measured well). It replaced
IndexTTS-2.5, which spoke five languages: measured head-to-head on a test voice it was as clear in English, closer to
the speaker, about four times faster and needs less than half the memory
([performance.md](performance.md#multilingual-speech-omnivoice)).

- It runs as a persistent worker with the engine's interpreter (`backends/omnivoice_worker.py`, model in
  `<data>/runtime/models/omnivoice`), driven like the RVC and speech workers (`workerproc.WorkerClient` on the engine
  loop; `worker_kit.py` in the worker: a reader thread hands stdin lines to the loop, ops run on one op thread, idle
  timers via `call_later`). 4.5 GB of VRAM at peak ([README](../README.md#platforms-and-hardware)) and 2-6 GB of host RAM; 1-2 s per segment (RTF 0.10-0.12 on an
  RTX 4070, with the decoding loop of `omnivoice_fast.py`).
- The voice comes from `reference.wav` (used whole up to 12 s, else cut to 7-12 s of whole sentences; Whisper finds them
  once and `reference.omnivoice.json` caches the cut and its transcript) or from `reference_<lang>.wav` when the voice
  has one for that language (OmniVoice carries the accent of the reference into the target language).
- Its text front-end (`omnivoice_text.py`, `omnivoice_numbers.py` and `omnivoice_czech.py`, also used by HolosTTS) spells out numbers, units and abbreviations
  (Ukrainian with cases and agreement) and Roman numerals after a chapter word, after a name (*Henry VIII*), alone on a
  line and, in Ukrainian, anywhere (Cyrillic І, Х, С count as I, X, C there), and passes the user's stress marks (`+` or an acute, in Ukrainian, Russian and Belarusian) as an
  upper-case vowel, or an acute for Chatterbox and HolosTTS (`omnivoice_stress.py`; dictionary stress for unmarked Ukrainian words is there but off by default).
- The RVC index rate is capped at 0.3 for languages other than the one the voice was recorded in (`rvc.index_rate_for`):
  the index holds only sounds of the recorded language and garbles others at full rate.
- The seam is `backends/__init__.py` (`TtsBackend`); another model would be one more module registered there.

## Media references and music removal

`voices.reference_from_media` (a job) and `media.combine` (Record's multi-file import, a request) share one per-file
pipeline in `dataset/media_ref.py`: decode to mono 44.1 kHz on the IO pool, optionally keep only the **vocals**, then
trim, shorten pauses and normalise on the IO pool. The vocals come from the speech worker's `separate_vocals` op:
Mel-Band RoFormer (`mel_roformer.py`, with Kimberley Jensen's weights that setup puts in
`runtime/models/mel-band-roformer`; the engine never downloads them). The decoded file goes to the worker as an `.npy` under
`<data>/tmp`, the worker runs the model over 8 s segments that overlap by 1 s and are cross-faded (memory does not
grow with the length; cancel is checked per segment; progress per segment), and writes the vocals back as an `.npy`.

- `remove_music` decides per file: `true` (every file), `false`, or `"auto"` (a video file whose SNR is under 35 dB,
  when the engine runs on CUDA and no training holds the GPU). The app sends the Voices checkbox (remembered in
  `settings.json`, ticked by default on CUDA); Record sends the remembered choice or nothing.
- It never fails a job: without the weights, or when the worker fails, the files are used as decoded, and the done event
  says why (`music_removed`, `music_reason`).
- On the GPU it is fast (45 s of audio in 1.5 s, 1.4 GB peak VRAM on an RTX 4070), so it fits next to OmniVoice and
  RVC; without room on the card it runs on the CPU. `release_gpu` drops it like Whisper.
- `media.combine` with `"language":"auto"` also asks the speech worker's `detect_language` (Whisper turbo) for the
  language of up to 5 windows of 30 s spread over the cleaned result, sums their probabilities and gives an empty voice
  (`voice_id`) the winner, so a voice made from files is in the language spoken in them, not the reading language.

## Training path

1. `train.start` picks the voice's dataset (`dataset/part<N>.wav`).
2. The training driver runs the Applio steps in the Applio environment: **preprocess** (slice and normalise at 40 kHz),
   **extract** (rmvpe pitch and ContentVec features), **train** (HiFi-GAN vocoder, pretrained start, batch 8 or
   16 on an Intel GPU, epochs chosen from the dataset length) and **index** (faiss retrieval index).
3. Progress is reported with `train.progress` events (stage, epoch, percent, estimated time); `train.done` carries the
   result. The model is saved as `rvc/model.pth` and `rvc/model.index` in the voice's folder.
4. Training and generation both need the GPU: do not run them together on a small card.

## Audiobook path

1. The app sends `text.import` with a file; `textimport.py` returns clean text cut into chapters (the EPUB navigation,
   document headings, the PDF outline, "Chapter N" lines in plain text).
2. `book.start` stores the book (`<data>/books/<id>/book.json`) and starts one job that takes the generation slot. It
   reads chapter by chapter through the same backend, accent converter and RVC as Speak, but with narration rules
   (`narration.py`): whole sentences per segment, pauses chosen by the punctuation, each segment trimmed, faded and
   checked against the running loudness / pitch / pace (an outlier is made again once).
3. Every segment is appended to the chapter's PCM file and recorded in `state.json`, so pause, cancel, an app that
   closes or an engine that stops lose at most the segment being made. A finished chapter is levelled to -18 LUFS and
   written as `<data>/outputs/books/<book>/<NN> - <title>.<ext>`; an M4B with chapter marks can follow.

## Data layout

The engine owns the data folder; the app reads only the files the engine names. Source of truth:
[protocol/02-data.md](protocol/02-data.md#data-directory-layout-owned-by-the-engine-the-app-only-reads-files-the-engine-names).

```
<data>/voices/<voice_id>/voice.json          id, name, created, preset, language, reference
<data>/voices/<voice_id>/reference.wav       best 15-30 s clip (or 8-12 s from media), the voice the speech model clones
<data>/voices/<voice_id>/reference_<lang>.wav optional per-language reference clip
<data>/voices/<voice_id>/reference_media.wav  optional media pool: many media files combined (voices.reference_from_media)
<data>/voices/<voice_id>/dataset/part<N>.wav recorded parts (N from 1)
<data>/voices/<voice_id>/rvc/model.pth       trained RVC model (after training)
<data>/voices/<voice_id>/rvc/model.index
<data>/outputs/<timestamp>.<ext>             generated speech and redubs, one file each in the chosen format
<data>/outputs/books/<book>/<NN> - <title>.<ext>  audiobook chapters (+ <book>.m4b)
<data>/books/<id>/                           an audiobook's project: book.json, state.json, work/ (the chapter in progress), stats/,
                                             segments/<NNN>.json (each finished chapter's text and timing, for subtitles)
<data>/api/token, <data>/api/uploads/        the HTTP API's token and uploaded files
<data>/engine.lock                           held by the app or mimvox-server while its engine runs
<data>/tmp/                                  scratch (incl. tmp/play: playback WAVs of non-WAV results, tmp/separate-<job>:
                                             the file being separated), safe to delete
```

The runtime (the two Python environments, the Applio checkout, the models) is created by setup under `runtime/` and
described by `runtime.toml`:

```toml
[python]
engine = ".../runtime/engine/.venv/bin/python"      # runs the engine, the OmniVoice worker and the speech worker
rvc    = ".../runtime/applio/.venv/bin/python"      # runs the RVC worker and training

[paths]
applio          = ".../runtime/applio"
omnivoice_model = ".../runtime/models/omnivoice"

[device]
backend = "cuda"   # cuda | rocm | xpu | mps | cpu
vendor  = "nvidia" # nvidia | amd | intel | apple; absent on cpu
name    = "NVIDIA GeForce RTX 4070"
vram_gb = 12
# arch = "gfx1200"  # ROCm on Windows only: the card's GPU target, which picks its PyTorch wheels
# cpu_fallback = ["voice_training"]  # xpu only: parts setup left on the processor ("all" or "voice_training")

[setup]
runtime_version = 1  # compared with tools/setup/runtime_version.txt: a higher bundled number asks for setup again
```

## Protocol summary

The app starts the engine with `<python> -m mimvox_engine serve --runtime <runtime.toml> --data-dir <data>` and
talks to it over stdin/stdout, **one JSON object per line**. Logs go to stderr. Audio is never sent inline: both sides
exchange absolute file paths.

| Kind | Shape |
| --- | --- |
| Request | `{"id","method","params"}` |
| Success | `{"id","result"}` |
| Failure | `{"id","error":{"code","message","detail"?}}` (`message` is a plain sentence, `detail` the technical text), codes: `bad_request`, `not_found`, `busy`, `not_ready`, `paused`, `cancelled`, `no_memory`, `internal` |
| Event | `{"event","job","data"}` |

Every method and event, with its parameters and results, is in
[`crates/api/openapi/methods.json`](../crates/api/openapi/methods.json), which the API's `/docs` page shows; how they
behave is in [the engine protocol](protocol/README.md).

## Setup and build

- `setup.sh` / `setup.cmd` call `tools/setup/setup.py`, which installs the toolchains, builds both environments,
  downloads the models and writes `runtime.toml` (an old `runtime/index-tts` is deleted only on confirmation).
- `scripts/build/` makes the desktop installers. They contain the app and the engine source; the runtime and the models
  are created by setup on the target computer.
