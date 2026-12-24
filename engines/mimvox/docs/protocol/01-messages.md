# Process and messages

## Process

```
<python> -m mimvox_engine serve --runtime <runtime.toml> --data-dir <data dir> [--commercial <number>]
```

- `--commercial` starts [Commercial mode](#commercial-mode) with the number of its licence, 1 to 1,048,575; without it
  the engine runs in Personal mode. Any other number ends `serve` with exit code 2 and a sentence on stderr, before
  `ready`.
- `<python>` is the engine virtualenv interpreter named in `runtime.toml` (`[python] engine`), with
  `PYTHONPATH=<repo or bundle>/engine/src`. The reading presets are found by walking up from the engine sources to the
  first folder that has `presets/<lang>/*.md` (or a legacy flat `presets/*.md`, read as English): `<repo>/presets` in
  the repository and `<RES>/presets` next to `<RES>/engine/src` in an installed bundle. `MIMVOX_PRESETS=<dir>`
  overrides it (the folder that holds the `<lang>` folders).
- On start the engine prints exactly one line `{"event":"ready","job":null,"data":{...hello result...}}` once it can
  answer requests. Models load in the background (about 20-30 s from a cold start, including a warm-up); `models` in the
  `ready` data is `loading` for both until the `models` event says otherwise. On the CPU there is no warm-up at start
  (one sentence takes minutes there, and a request sent meanwhile would wait behind it): `tts` is `ready` once the
  model is loaded, and the first generation transcribes the voice's clip and builds its prompt itself. When OmniVoice
  does not fit the graphics card at start (its load or the warm-up runs out), it stays unloaded and `tts` is `ready`:
  the start never moves it to the processor, which takes minutes; the first request that needs it tries the card, then
  the processor.
- The engine exits when stdin closes or on `shutdown`. Stdout carries the protocol only; logs go to stderr.
- Requests are handled concurrently; replies may arrive in any order, match them by `id`.
- **Process model (event-driven).** The engine runs on one asyncio event loop; nothing in the engine or its workers
  polls. Every request is a task; long work (`*.generate`, Redub, training) is a job task that `*.cancel` cancels. Blocking
  work runs in executors (a single-thread **GPU executor** for in-process model calls, a small IO pool for file/CPU work)
  or in worker processes (OmniVoice speech, RVC, Whisper) whose request queues serialize their model calls. Events and results are written by one writer in order.
- **stdin.** The engine (and each worker) moves its protocol pipe to a private descriptor and points its standard input
  (fd 0 and, on Windows, `STD_INPUT_HANDLE`) at NUL before reading. On Windows a thread waiting in `ReadFile` on a
  synchronous pipe blocks every other request on that pipe's file object, and loading DLLs (`import torch`) makes one on
  the standard input handle, so a model load hung until the next line arrived (this was the `redub.prepare`
  deadlock). Lines are read by one dedicated thread on Windows and by an asyncio pipe reader elsewhere. A client needs
  to do nothing for this; it only means the engine never depends on more input arriving.
- **Workers** (RVC, speech): child processes with the same JSON-lines framing. The engine side has one owner task per
  worker that consumes a request queue, writes one request (`{"id","op",...}`), and awaits its reply; a reader task
  resolves replies by `id` and turns `progress` lines into callbacks. A worker that exits fails every pending request
  at once (the exit is awaited, not polled) and the next request starts a new process. Workers run ops on one thread
  and use timers for idle unload/exit. A request may have a time limit and a no-progress limit (any `progress` line
  about it starts that one again); past either the worker is killed and the request fails with `internal` ("the
  omnivoice worker timed out in synth" / "made no progress for 600 s in synth").
- **`shutdown` / stdin EOF.** The engine answers `shutdown` with `{}`, lets requests in flight answer (up to 10 s),
  stops a running training's Applio process tree (Windows: `taskkill /T`; the run stays resumable as an interrupted
  one), cancels the remaining jobs, stops the workers (`quit`, exit awaited, killed after 5 s) and exits. From the start of
  the shutdown a worker that exits is not started again: a request it was running fails instead of being retried. A request
  still running at that point answers `cancelled`. No child process outlives it.

Command line helper (no running engine needed, prints the `voices.import` result as JSON):

```
<python> -m mimvox_engine import --data-dir <data dir> --name <name> [--reference <wav>] [--dataset-dir <dir>]
                                     [--rvc-model <pth>] [--rvc-index <index>] [--language <code>]
```

## Message shapes

| Direction | Shape |
| --- | --- |
| app -> engine request | `{"id":"<string>","method":"<name>","params":{...},"client"?:"<name>"}` (`params` may be omitted) |
| engine -> app success | `{"id":"<same>","result":{...}}` |
| engine -> app failure | `{"id":"<same>","error":{"code":"<snake_case>","message":"<human text>","reason"?:"<word>","detail"?:"<technical text>"}}` |
| engine -> app event | `{"event":"<name>","job":"<job id or null>","data":{...}}` |

Requests may be sent while others run. Long work (`tts.generate`, `train.start`) answers at once with a `job` id
(`job-1`, `job-2`, ...) and then reports through events carrying that `job`. Events without a job have `"job":null`.
Error codes: `bad_request`, `not_found`, `busy`, `not_ready`, `paused`, `cancelled`, `no_memory`, `internal`. An unknown
method is `not_found`; a malformed line is `bad_request`. `no_memory`: a model did not fit in the memory this computer had free
at that moment. The engine never predicts it from fixed figures: every model tries the graphics card, then the
processor, and only what actually ran out counts. A model that runs out of memory while it loads or works is never left
half loaded: its worker ends and the request fails with `no_memory` and a sentence naming the model and what was short
("VoxCPM2 cannot run now: there is not enough free RAM for it. Close other programs, or pick another model."; for the
card "... the graphics card does not have enough free memory for it (1.5 of the card's 4.0 GB
were free) ...", without the figures on Windows, where the driver makes a full card look free afterwards; "neither the graphics card nor the RAM ..." when it was moved to the processor and failed there too).
After that `"auto"` picks the other installed models first, until that model is named in a request again.
When RAM runs short is the operating system's call, not a figure of Mimvox's. Linux: while the kernel's pressure
stall information (`/proc/pressure/memory`) shows 30 % or more of the last second with some task waiting for memory (a
normal model load stays near 10 %, a real shortage at 70-90 %) and Mimvox's workers are growing, the engine stops the
largest worker and reports it as above; the engine runs in its own systemd scope (`systemd-run --user --scope`, no
swap, `OOMPolicy=continue`), so its workers never swap and the kernel's OOM killer stops only a worker. Windows: the
same watcher, but the sign is memory it touched 2 s before coming back from disk: out of its working set
(`QueryWorkingSetEx`) and 20 times slower to touch than once back; its low-memory notification fires on ordinary paging
(on an 8 GB laptop it would have stopped Chatterbox and Whisper, which finish there); a Job Object caps the engine and its workers at the commit limit less
what other programs use. `MIMVOX_RAM_LIMIT_GB` sets
a hard cap instead (tests). A client that does not know a code
shows the message.

On macOS no kernel limit is open to an unprivileged process (jetsam limits need root, `RLIMIT_AS` is far below the
address space a process already reserves), and the system's memory pressure events never reach the engine, so the engine
reads the system's own signs while a worker runs: every 0.02 s while Mimvox's footprint (`phys_footprint`, GPU memory
included) rises, else every 0.2 s. A pressure level (`kern.memorystatus_vm_pressure_level`) of "warning" alone means the
system compresses memory, which slows nothing down. Swapping out does not either: a busy 24 GB Mac swapped 3 GB of other
programs' idle memory out while OmniVoice loaded and read back at most 3.5% of Mimvox's footprint. The Mac slows down when
it reads swapped memory back (`vm_statistics64.swapins`): beside a program that kept using 13 GB it read back 60% of
Mimvox's footprint or more, about 0.5 GB/s. So while
that footprint is above its size when the current request began and grew in the last 5 s (VoxCPM2 reading its weights
made the system swap 2.2 s after its footprint stopped growing), the engine SIGKILLs the worker that grew most when the
level is "critical", or "warning" with the system reading swap back since its last look and, since the request began,
at least a quarter of Mimvox's footprint. The kill then counts as out of memory like a kill on Linux: the idle models release their memory, then stop,
and the request runs again. After a kill nothing else is decided until the stopped worker has gone and the level is
normal again, or for 2 s, time for the engine to release the idle models (the level stayed at "warning" 2.6 s while
they held the memory); growth then counts from Mimvox's size at that moment.
Pressure that other programs cause while Mimvox does not grow stops nothing. The graphics
card shares the RAM, so an MPS out-of-memory error says "not enough free RAM" too.

Every job ends with exactly one end event, whatever ends it: `*.done` (`book.cast_done`), `redub.transcript`, `*.error`
(`book.cast_error`) or `*.paused`. A `*.cancel` method takes the id of any job, and the job ends with its own event. A
job that crashed, was cancelled or returned without saying so itself gets `job.error`: a client takes it, by its `job`,
as the `*.error` of whatever job it runs (`cancelled` after a cancel). Only a closing engine ends jobs without an event,
and its exit ends them all.

`message` is one plain sentence for a person, with no exception names, file paths or tool output. Those go in the
optional `detail` (on errors and on every `*.error` event), which the HTTP API and MCP pass on and the app only logs.

`message` and the other sentences for people (notes, recording tips, reasons, preset titles, setup's step labels) are
in the language set with [`engine.language`](#enginelanguage), English until then; `detail`, codes and protocol words
never change. A client that acts on the cause reads `reason`, never the words: `not_ready` with `loading` (a model is
still loading) or `paused` (a voice trains), and `busy` from the one generation slot with `generation` (a generation
or Redub job), `book` (a book is being read), `cast` (the speakers of a book are being found) or `design` (Design is
making a voice). In [Commercial mode](#commercial-mode) `bad_request` has `commercial` (the named model is for
non-commercial use only), `personal_voice` (the voice is), `voice_origin_unknown` (nobody has said where the voice comes
from; `detail` is its id), `personal_book` (the book was started in Personal mode) or `personal_file` (Mimvox made the
file in Personal mode); in Personal mode it has `commercial_book`. Other errors have no `reason`.

Paths in requests are checked with the operating system before they are used. A file to read must be one the system
opens as a file on a disk: not a folder, a device or a pipe (`not_found` with the method's own sentence when nothing is
there). A file to write (`dest`) must be in a folder that is there, and the system must create it by exactly that name
or have a file of that name already. Any other answer is `bad_request` with one of these `reason`s, and `message` is
its sentence:

| `reason` | When |
| --- | --- |
| `path.not_a_file` | a file to read or write is a folder, a device or a pipe |
| `path.not_a_folder` | a folder is a file or a device |
| `path.no_folder` | the folder to write into is not there |
| `path.renamed` | the system would not keep the name as written: it would drop a last dot or space, take the name for a device, or read a colon as a stream |
| `path.too_long` | the path is longer than the system takes |
| `path.denied` | the system refuses the file or folder: permissions, a read-only drive, a file another program holds; also when that happens while a job writes |
| `path.listed` | a folder that must go on a list such as `PATH` has the list's separator in its path (`not_ready`, from `cast.*`) |

A full disk is `internal` with its own sentence and no `reason`. A data folder that cannot be used is `not_ready` with
one of the keys above as `reason` (the `failed` event at start, and every request after the folder went away).

### Events that are not tied to a request

`ready` (once, at start), `failed`, `models`, `voice.warm`, `device.cpu_fallback` and `redub.prepared` have
`"job":null`. `failed` comes instead of `ready` when the data folder cannot be used; the engine then exits with code 1.

`paused` in `models` means the models were unloaded on purpose while a voice trains (the GPU and host RAM are handed to
Applio); `tts.generate` and Redub answer `not_ready` until both are `ready` again after `train.done`/`train.error`.
A speech model that did not fit at start is left unloaded and loads with its next request; it says then whether it
fits.

## `hello`
- `languages` is the union of what the installed speech models speak (see
  [Speech model and languages](05-speech.md#speech-model-and-languages-omnivoice)), plus Ukrainian with HolosTTS. The same list is
  in the `ready` line and answers `tts.languages`.
- `device.backend` is `config.backend` (see [runtime.toml](02-data.md#runtimetoml-written-by-toolssetupsetuppy)): an old `cuda` + `amd` file says `rocm`.
  The app shows `cuda` as CUDA, `rocm` as ROCm and `xpu` as Intel XPU.
- `device.name` is read from `nvidia-smi` for `cuda` (`"NVIDIA GPU"` when that fails), from runtime.toml for `rocm`
  (`"AMD GPU"` when it is missing) and `xpu` (`"Intel GPU"`), `"Apple Silicon GPU"` for MPS and `"CPU"` for CPU.
  `vram_gb` comes from `nvidia-smi` for `cuda` and from runtime.toml for `rocm` and `xpu`.
- `device.cpu_fallback` starts with runtime.toml's `cpu_fallback` and grows during the session. See
  [Intel GPUs](02-data.md#intel-gpus-parts-on-the-processor).
- `models`: `loading` until the model is loaded, `missing` when it could not be loaded. The `models` event says `ready` only after the warm-up (none
  on the CPU); a request sent during the warm-up is accepted and waits behind it (a few seconds on a GPU).
- `components`, `components_off`, `translators` and `zero_shot_vc` are read once, at engine start, from the files on
  disk (setup's `COMPONENTS`). The app offers to install a missing part where it is needed (setup `--add <component>`).
  At least one of the voice-cloning models is installed (see
  [Other voice-cloning models](05-speech.md#other-voice-cloning-models)). Without `training` runtime.toml has no `[python] rvc` / `[paths] applio` and
  `models.rvc` is `missing`.
- Parts the user turned off are in `<data>/components.json`, `{"off":[...]}`. They are left out of `components`,
  `translators` and `zero_shot_vc`, and the engine does not use them: no HolosTTS, no voice converter, no RVC worker, no
  translator, no music removal.
- `commercial` and `licence` (`"MVX-0427193"`, `null` in Personal mode) say the mode, `components_blocked` and
  `speech_models_blocked` what it leaves out. A blocked part is in `components_blocked` only, also when the user turned
  it off too. `speech_models_blocked` has the entries `speech_models` has in Personal mode, with an empty `auto`; a
  model the user turned off is in neither.

## Commercial mode
The engine refuses every part whose own licence forbids commercial use (`licence.BLOCKED`: `omnivoice`, and `ukrainian`,
which is HolosTTS). The mode lasts as long as the process and changes nothing in `components.json`.

- `auto` never takes a blocked model, and none is loaded at start, warmed up or used when another model fails.
- A request that names one is `bad_request` with `reason` `commercial`, also `text.stress`. Ukrainian stress is left out
  of the text preparation of every model.
- When no installed model may speak the language, `message` names one that can be installed and used.
- Whisper in the OmniVoice install still hears clips, and Chatterbox's voice converter still runs there: the OmniVoice
  model is not loaded.
- `tts.generate`, books (start, resume, add, reread, settings, each role's voice), Redub and training refuse a voice with
  `not_commercial` (`bad_request`, `reason` `personal_voice`), and one with `origin_unknown` (`voice_origin_unknown`)
  until `voices.rename` with `designed_by` answers, see
  [Where a voice comes from](03-voices.md#where-a-voice-comes-from).
- What was made in Personal mode stays apart, in both modes it can be listed, played and deleted:
  - A book goes on (`book.resume`, `book.add`, `book.reread`, `book.start` with its `ref`) only in the mode it was started
    in, whatever the number of the licence: `personal_book`, or `commercial_book` in Personal mode. Nothing of it changes.
  - `audio.export`, `video.export` (its `path` and every part), `subtitles.export` with a `path` it reads the lines from,
    `redub.dub` and `redub.render` refuse a file Mimvox made without a licence: `personal_file`. The file's own tag tells
    it, else its result sidecar. Results from before there were tags have neither: in `<data>/outputs`, a name that
    Mimvox gave (`<stamp>.wav`, `redub_<stamp>.mp4`) counts as made without a licence, and a book's chapter as its
    `book.json` says. Every other file passes, also one whose tags cannot be read (logged). `redub.probe` and
    `redub.transcribe` take any file: they make no sound. Personal mode refuses no file.

## `engine.language`
The language belongs to the client that set it: requests that carry the same `client` (none for the app), the jobs
they start and their events. A locale such as `uk-UA` counts as `uk`. The engine is one process with one stdin, so
clients sharing it tell themselves apart with `client`: the HTTP API sends `"client":"api"` with every request, so its
clients read English, also in the app's own engine, until one of them calls `engine.language`. The app sends it after
every `ready` and whenever its language changes; an error goes to its log only. The reading texts themselves stay in
the language being recorded. The texts are `engine/src/mimvox_engine/locales/<code>.json`, one flat object per
language (`{name}` placeholders; a count has the forms `.one`, `.few`, `.many`, `.other` picked by the same CLDR rules
as the app); a text missing in one falls back to English.

## `components.set`
Writes `<data>/components.json`. Removing a part is setup's job: `setup --remove <component>` deletes its folders and
rewrites runtime.toml, and refuses to remove the last voice-cloning model too; the app stops the engine first, since
running workers keep the files open.
