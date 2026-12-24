# Runtime and data folder

## runtime.toml (written by `tools/setup/setup.py`)

```toml
[python]
engine = "/abs/path/runtime/engine/.venv/bin/python"   # runs the engine, the OmniVoice worker and the speech worker
rvc    = "/abs/path/runtime/applio/.venv/bin/python"   # runs the RVC worker and training (only with "training")
holos  = "/abs/path/runtime/holos/.venv/bin/python"    # runs the HolosTTS worker (only with "ukrainian")
voxcpm = "/abs/path/runtime/voxcpm/.venv/bin/python"   # runs the VoxCPM2 worker (only with "voxcpm")
chatterbox = "/abs/path/runtime/chatterbox/.venv/bin/python"  # runs the Chatterbox worker (only with "chatterbox")
zonos  = "/abs/path/runtime/zonos/.venv/bin/python"    # runs the ZONOS3-Mini worker (only with "zonos")
dots   = "/abs/path/runtime/dots/.venv/bin/python"     # runs the dots.tts worker (only with "dots")
qwen   = "/abs/path/runtime/qwen/.venv/bin/python"     # runs the Qwen3-TTS worker (only with "qwen")

[paths]
applio          = "/abs/path/runtime/applio"           # Applio repo with prerequisites downloaded
omnivoice_model = "/abs/path/runtime/models/omnivoice" # k2-fsa/OmniVoice snapshot (3.3 GB)
converter_model = "/abs/path/runtime/models/chatterbox" # s3gen.pt, the voice converter (only with "native_accent", 1.1 GB)
holos_model     = "/abs/path/runtime/models/holos"     # HolosTTS weights + stanza/ (only with "ukrainian", 0.9 GB)
voxcpm_model    = "/abs/path/runtime/models/voxcpm"    # openbmb/VoxCPM2 snapshot (only with "voxcpm", 4.7 GB)
chatterbox_model = "/abs/path/runtime/models/chatterbox" # ResembleAI/chatterbox files (only with "chatterbox", 3.0 GB)
zonos_model     = "/abs/path/runtime/models/zonos"     # Zyphra/ZONOS3-Mini-hf files (only with "zonos", 2.4 GB)
dots_model      = "/abs/path/runtime/models/dots"      # dots-studio/dots.tts-mf-1step files (only with "dots", 5.2 GB)
qwen_model      = "/abs/path/runtime/models/qwen"      # Qwen3-TTS 1.7B Base, and VoiceDesign in design/ (only with "qwen", 8.4 GB)

[device]
backend = "cuda"   # cuda | rocm | xpu | mps | cpu (detected by setup): the PyTorch build
vendor  = "nvidia" # nvidia | amd | intel | apple; absent for cpu
name    = "NVIDIA GeForce RTX 4070" # with every GPU backend
vram_gb = 12.0                      # with every GPU backend
# arch  = "gfx1200"                 # only for rocm on Windows: the card's gfx target (the engine ignores it)
# cpu_fallback = ["all"]            # parts on the processor although an Intel GPU was found (see below)

[setup]
runtime_version = 1 # tools/setup/runtime_version.txt at setup time (missing: 1). Read by the app only: when the
                    # bundled file is higher, the app asks to run setup again (for 11 only with voice training
                    # on an Intel GPU).
components = ["speech", "training", "translation", "music_removal"]   # what setup installs; a later run keeps it
```

`cuda` is an NVIDIA GPU, `rocm` an AMD GPU, `xpu` an Intel GPU and `mps` Apple silicon. The ROCm build of PyTorch
uses the `torch.cuda` API and the `cuda` device, so the workers' `device` answers say `cuda` on AMD too; the engine's
GPU paths treat `cuda`, `rocm` and `xpu` alike unless a section says otherwise. A file from before 0.11.0 with
`backend = "cuda"` and `vendor = "amd"` is read as `rocm`. With `rocm` the engine sets `MIOPEN_FIND_MODE=FAST` for
its workers, and on Windows each worker turns MIOpen off (`torch.backends.cudnn.enabled = False`) before its requests.

`cpu_fallback` is written only when setup found an Intel GPU and something cannot use it: `["all"]` when the XPU build
of PyTorch could not use the card (setup then sets up the `cpu` backend; its next run tries the card again). Setup up to
0.12.2 wrote `["voice_training"]` on `xpu` when it could not patch Applio. Absent: nothing.

Applio itself is in the repository (`engine/vendor/applio`, with our support for `xpu`); setup copies it to
`<runtime>/applio`.

`[python] omnivoice` (optional) runs the OmniVoice worker with another interpreter; by default it is the engine's. When
`omnivoice_model` is absent the engine looks in `<runtime>/models/omnivoice` (next to the Applio folder) and reports
`tts: missing` when nothing is there. Without `converter_model` the engine looks in `<runtime>/models/chatterbox`; the
converter counts as installed only with `s3gen.pt` and setup's `.mimvox-converter-ok` stamp there (`hello` ->
`zero_shot_vc`). The Chatterbox speech model uses the same `s3gen.pt`: setup downloads it once and deletes it with the
last of the two. HolosTTS (the `ukrainian` component) needs `[python] holos`
(without `holos_model` the engine looks in `<runtime>/models/holos`) and counts as installed only with its three weight
files and setup's `.mimvox-setup-ok` stamp there. Runtimes of earlier versions had `engine` in `runtime/index-tts/.venv` and an
`indextts` path; setup rewrites the file (the old `runtime/index-tts` is not used any more).

## Intel GPUs: parts on the processor

Intel GPUs were tested only on Windows with an Arc 140V, so on `xpu` every part that cannot use the card runs on the
processor for the rest of the session instead of failing, and the engine says so (`device.cpu_fallback`). The reason
(the exception text) is only in the engine log.
- **Device errors.** `worker_kit.is_device_error`: an error whose text names the XPU or its runtime (`xpu`, `sycl`,
  `level zero`, `ur_result`, `pi_error`, `native api`, `onednn`, `fp64`, ...) and is not running out of memory. Out of
  memory keeps its own handling (`no_memory`, the CPU fallback for lack of room).
- **RVC (`voice_training`).** When the RVC worker first starts in a session on `xpu`, it runs a probe (`probe {}` ->
  `{"device","problem"}`): a conv1d, a conv2d, a bidirectional GRU like RMVPE's, `torch.stft` and one backward step on
  tiny tensors, on `xpu` and on the CPU; a non-finite or different result (beyond 1e-2) or any exception fails it.
  A failed probe, a worker that is not on `xpu` after all, or a conversion that fails with a device error moves RVC to
  the processor: the worker starts again with `MIMVOX_RVC_DEVICE=cpu` (our Applio then picks the CPU) and the
  conversion is tried again. A training runs the probe first (in the RVC worker, which it then stops), and every
  Applio step of a training on the processor gets `MIMVOX_RVC_DEVICE=cpu`, with the CPU's first batch (4, no cache in
  the GPU). A training step that fails with a device error on `xpu`, or a feature extraction whose output names one,
  moves RVC to the processor and runs that step again there; the training goes on from its last checkpoint.
- **Speech models (`speech`).** OmniVoice, HolosTTS, VoxCPM2, Chatterbox, ZONOS3-Mini, dots.tts and Qwen3-TTS: when loading or a request fails on `xpu`
  with a device error, that model runs on the processor for the session (its worker starts again with `--device cpu`)
  and the request is tried again; models that start later in the session start on the processor too.
- **HolosTTS.** Its decoder accumulates the phase in float64 (except on MPS), which Arc cards have no hardware for. On
  `xpu` its worker gets `IGC_EnableDPEmulation=1` and `OverrideDefaultFP64Settings=1` (the driver's float64
  emulation): only that one cumulative sum per chunk is float64, so the emulation costs little and keeps HolosTTS on the
  card. A driver that ignores them fails with a device error, which the rule above turns into HolosTTS on the processor.
- **The app** shows a notice while `device.cpu_fallback` is not empty: "The check of your Intel graphics card failed,
  so voice training runs on the processor and is much slower. Please let the developer know in issue #233." (speech,
  both parts, or Mimvox as a whole for `all`), with a "Report the problem" button that opens
  https://github.com/tarpetos/mimvox/issues/233. Train's time estimate is the CPU's when `voice_training` or `all` is
  in the list.

## Where the data directory is

The runtime takes 13 to 64 GB, depending on the parts installed, so it can live on any drive. Setup asks where (default below) and the app finds it
in this order:

1. `MIMVOX_DATA` environment variable (an absolute path);
2. the pointer file `location.toml` in the fixed per-user config folder, content `data_dir = "<absolute path>"`;
3. the default data directory.

A `MIMVOX_DATA` or `location.toml` that names a folder the system cannot use (or a `location.toml` that cannot be read)
is never passed over for the default directory. For `MIMVOX_DATA` the app only says that a setting cannot be used and
does not start; for `location.toml` it opens its start screen with a warning to choose an install location and run
setup. `mimvox-server` and setup stop with the reason.

| Platform | Default data directory | `location.toml` |
| --- | --- | --- |
| Windows | `%LOCALAPPDATA%\mimvox` (never Roaming) | `%LOCALAPPDATA%\mimvox\location.toml` |
| macOS | `~/Library/Application Support/mimvox` | `~/Library/Application Support/mimvox/location.toml` |
| Linux | `$XDG_DATA_HOME` or `~/.local/share`, plus `/mimvox` | `${XDG_CONFIG_HOME:-~/.config}/mimvox/location.toml` |

Setup writes `location.toml` only when the chosen data directory is not the default one (and removes a stale one when
it is the default again). `runtime.toml` always lives in the data directory itself. Running setup again with an
existing runtime in the chosen directory reuses it and only fills in what is missing.

### Setup and moving the install (subprocess interface)

`setup.cmd` / `./setup.sh` take `--data-dir DIR`, `--yes`, `--force` and others (`--help`). Before anything is
downloaded setup prints the install location, the free space there and the size of the chosen parts (`COMPONENTS` in
setup.py: 13 GB for the engine and Chatterbox, 64 GB for everything, plus ~0.1 GB per voice), or "Existing runtime found, nothing big to download". It
refuses when the drive has less than that plus 4 GB free unless `--force`. `--no-zero-shot-vc` leaves out the voice converter (see
[Native accent](05-speech.md#native-accent-accent)). An existing `runtime/index-tts` (IndexTTS-2.5 of earlier
versions, ~19 GB) is deleted only with `--remove-indextts` or a "y" at the prompt in an interactive terminal; with `--yes`
setup only prints a hint. Without `--yes` it asks (interactive; the app opens a terminal running plain
`setup.cmd`/`setup.sh`, so this prompt is what the user sees); with `--yes` it needs `--data-dir` (or
`MIMVOX_DATA`) and never picks a place silently. A folder given or typed with a space at either end, or without its
full path, is refused (the new directory of `--move-to` must be a full path too). The app runs it with `MIMVOX_LANG`
set to its language: the step labels setup shows in the app come from the engine's texts in that language (see
[`engine.language`](01-messages.md#enginelanguage)), its log lines stay English.

Moving an existing install, run by the app as a subprocess **after stopping the engine** (it refuses while the engine or
anything started from the old runtime is running):

```
setup.cmd --move-to <new dir> [--data-dir <current dir>] [--force]
```

The current directory defaults to `location.toml`, then the default directory. The new directory must be empty or
absent, and not inside the old one. Output is line based, every line starts with `[move] `:

| Line | Meaning |
| --- | --- |
| `[move] 37% 11.4/31.0 GB` | copy progress (printed at each percent; a same-volume move is a rename and prints `[move] 100% done`) |
| `[move] ...` (other text) | information or `warning: ...` (for example a console launcher `.exe` that still holds the old path; the engine does not use them) |
| `[move] done` | success, exit code 0 |
| `[move] failed: <reason>` | failure, exit code 1 (the old copy is untouched unless the copy was verified) |

Steps: refuse if running, check free space, rename (same volume) or copy (other volume, resumable: rerun the same command
to continue an interrupted copy), verify (same files and sizes), rewrite absolute paths inside the virtual environments
(`.pth`, editable finders, `direct_url.json`, `pyvenv.cfg`, scripts), rewrite `runtime.toml`, update `location.toml`, run
the quick check, and only then delete the old directory.

## Data directory layout (owned by the engine; the app only reads files the engine names)

```
<data>/voices/<voice_id>/voice.json          # {"id","name","created","preset","language","reference":"reference.wav"} (+ after training or
                                             #  import: "trained":true,"trained_epochs","trained_at","imported"?; while a training runs or is paused: "training_run" /
                                             #  "training_paused", see Pause and resume; "designed_by", "designed_by_user"?, "clips_designed_by"?,
                                             #  "trained_on"?, "recordings_designed_by"?, "origin_unread"?, see Where a voice comes from)
<data>/voices/<voice_id>/reference.wav       # the 15-20 s clip the speech model copies tempo and manner from (picked by dataset.add/remove, or by voices.set_reference)
<data>/voices/<voice_id>/dataset/part<N>.wav # recorded parts (N from 1), trimmed and normalised
<data>/voices/<voice_id>/original/part<N>.wav # a part's recording while dataset/part<N>.wav holds it without background noise (dataset.clean)
<data>/voices/<voice_id>/clean/part<N>.wav   # a part's copy without background noise while dataset/part<N>.wav holds the recording again
<data>/voices/<voice_id>/dataset/meta.json   # per-part quality results, speaking rate, candidate reference windows, the chosen reference,
                                             #  and "media": the media pool (files, best windows), see Reference from media
<data>/voices/<voice_id>/reference_media.wav # optional media pool (voices.reference_from_media): many media files of the speaker,
                                             #  cleaned and joined (mono 16-bit 44.1 kHz, at most 20 min); not a dataset part, never trained on
<data>/tmp/export/<voice_id>-<sha256[:12]>.mimvoice  # voices.export's default archive (a voice bundle)
<data>/tmp/import/<random>/                  # a voice bundle being unpacked by voices.import (moved to voices/ when verified)
<data>/tmp/refcand/<voice_id>/               # preview WAVs of voices.reference_candidates (rewritten on every call)
<data>/voices/<voice_id>/rvc/model.pth       # trained or imported RVC model
<data>/voices/<voice_id>/rvc/model.index
<data>/outputs/<YYYYMMDD_HHMMSS>.<ext>       # generated speech: ONE file per result in the job's `output_format` (default
                                             #  wav; 44.1 kHz mono, opus 48 kHz; a `_2`, `_3` suffix on a name clash)
<data>/outputs/redub_<YYYYMMDD_HHMMSS>.<ext> # Redub results (same rules); a video output adds
                                             #  redub_<same stamp>.<mp4|mov|m4v|mkv|webm|avi> next to it
<data>/outputs/<same stem>.result.json       # the sidecar of every Speak / Redub result (what made it), see Saved results
<data>/tmp/redub_sep_<key>/                  # Redub's voice / background stems of one source (vocals.npy, background.npy:
                                             #  float32 (channels, n) at 44.1 kHz); only the latest file is kept
<data>/tmp/play/<name>.wav                   # playback WAV of a result saved in another format than wav (the app plays WAV
                                             #  only; same name as the saved file; written with the result or by
                                             #  outputs.play; gone at the next engine start)
<data>/tmp/covers/<hash>.<ext>               # cover images of imported documents (text.import meta.cover)
<data>/runtime/models/whisper/               # Whisper turbo (large-v3-turbo.pt, 1.6 GB), fetched by setup (else on the first Redub)
<data>/runtime/models/hy-mt3/Hy-MT3-1.8B-Q4_K_M.gguf  # translation (Tencent, Apache-2.0; 1.35 GB), fetched by setup over
                                             #  HTTPS at a pinned revision with its SHA-256; never auto-downloaded
<data>/runtime/models/hy-mt3/Hy-MT3-7B-Q4_K_M.gguf  # optional better_translation (5.1 GB), by default only with a cuda,
                                             #  rocm or xpu GPU; fetched the same way
<data>/runtime/llama/                        # llama.cpp's llama-server, for translation and Character voices
<data>/runtime/models/mel-band-roformer/MelBandRoformer.ckpt  # Mel-Band RoFormer (Kimberley Jensen, MIT; 913 MB) for
                                             #  remove_music and keep_background; fetched by setup over HTTPS at a pinned
                                             #  revision with its SHA-256; never auto-downloaded, missing -> music not removed
<data>/runtime/models/dpdfnet/dpdfnet2_48khz_hr.onnx  # DPDFNet2 (Ceva, Apache-2.0, based on DeepFilterNet; 10 MB) for
                                             #  recording.live and dataset.clean, on the CPU; fetched by setup over HTTPS at a
                                             #  pinned revision with its SHA-256; never auto-downloaded
<data>/runtime/models/voice-isolator/        # Inworld Voice Isolator v1, the optional better_noise_removal: used by
                                             #  dataset.clean instead of DPDFNet2 when installed and on, on the GPU only:
                                             #  denoiser.safetensors (offline, 256 MB); setup leaves it out without a GPU;
                                             #  fetched by setup over HTTPS at a pinned revision with its SHA-256
<data>/runtime/models/omniasr/              # Omnilingual ASR CTC 1B v2 (Meta, Apache-2.0; 3.9 GB), the optional omniasr:
                                             #  transcribes as bn gu pa or te kn ml mr ne ka km lo my he ba mn uz mt instead
                                             #  of Whisper; fetched by setup over HTTPS at a pinned revision with SHA-256s
<data>/tmp/clean-<voice_id>-part<N>.wav      # the copy without noise while dataset.clean writes it
<data>/tmp/record-part<N>-<ms>.f32           # a take's samples while it is recorded (recording.live; deleted by dataset.add)
<data>/tmp/separate-<job>/                   # mix.npy / vocals.npy of the file being separated (deleted after each file)
<data>/runtime/engine/.venv/                 # the engine environment (setup): engine, OmniVoice worker, speech worker
<data>/runtime/models/omnivoice/             # OmniVoice weights k2-fsa/OmniVoice (3.3 GB), fetched by setup with `hf download`; never auto-downloaded
<data>/voices/<voice_id>/reference.omnivoice.json  # OmniVoice's cut of reference.wav: {"version","sig":[mtime_ns,size],"start","end","text","language"}
                                             #  (whole clip up to 12 s, else 7-12 s of whole sentences, + Whisper transcript and Whisper's detected
                                             #  language; rebuilt when it changes; sidecars written by earlier versions have no "language")
<data>/voices/<voice_id>/reference_<lang>.wav  # optional per-language reference (e.g. reference_uk.wav, 7-12 s of speech in that
                                             #  language); OmniVoice uses it instead of reference.wav for <lang> (+ its own .omnivoice.json)
<data>/books/<book_id>/book.json             # an audiobook project: title, settings, chapters with their texts (see Audiobooks)
<data>/books/<book_id>/state.json            # its progress: chapters done, the current chapter's next segment and PCM length
<data>/books/<book_id>/work/<NNN>.pcm         # the chapter being read: 16-bit mono 44.1 kHz PCM, appended per segment
<data>/books/<book_id>/work/<NNN>.segments.json  # that chapter's segments, fixed when it starts
<data>/books/<book_id>/stats/<NNN>.json      # per-segment measures of a finished chapter (loudness, pitch, pauses, retries)
<data>/books/<book_id>/segments/<NNN>.json   # each segment's text and speech times in a finished chapter's file (see Output files)
<data>/outputs/books/<book title>/<NN> - <chapter title>.<ext>  # one file per chapter (+ <book title>.m4b with "m4b")
<data>/tmp/                                  # scratch (job chunks, training logs), wiped at every engine start
<data>/engine.lock                           # OS file lock held by the app or mimvox-server while its engine runs (and by the engine on Unix)
<data>/api/token                             # HTTP API token, user-only (see HTTP API)
<data>/api/uploads/<uuid>-<name>             # files sent to POST /files, deleted after 24 h
```

Voice ids are `[a-z0-9][a-z0-9_-]*`, made from the name (`Anna` -> `anna`, a second one `anna-2`). Names in another
script are transliterated first: Cyrillic by the Ukrainian national system (KMU 2010; `Мій голос` -> `mii-holos`,
`Згода` -> `zghoda`, word-initial `є ї й ю я` -> `ye yi y yu ya`; Russian/Belarusian/other Cyrillic letters too), Greek
letters, Latin accents dropped (`Zoë` -> `zoe`, `ß` -> `ss`); a name with nothing left gives `voice`.
