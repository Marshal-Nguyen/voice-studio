# The engine in the App Store sandbox

Measured on 2026-12-17: Apple M5 Pro, macOS 27, the runtime of an installed Mimvox copied into a test app, signed with
an Apple Development certificate and the two entitlement files in `crates/desktop/appstore`. The app was started through
`open`, as Finder does.

Speech, dubbing, translation, voice conversion and training run in the sandbox, as fast as outside it. File panels,
the microphone and Apple's upload check are not measured here: `docs/app-store-test.md` covers them.

Layout A is enough: each Python stays a whole folder in `Contents/Resources/runtime/<name>/`. All 995 binaries are
signed and `codesign --verify --strict --deep` accepts the app.

| # | Check | Result |
|---|---|---|
| 1 | Python 3.14 and 3.12 start with `-I` | Pass |
| 2 | torch on the graphics processor | Pass, same numbers as the processor (difference below 0.00002) |
| 3 | librosa, numba's compiler | Pass, without the hardened runtime |
| 4 | torch, scikit-learn and faiss in one process | A k-means followed by a faiss search hangs, **also in the installed version outside the sandbox** (two copies of OpenMP). Training and conversion, which use both, pass |
| 5 | Locks and worker processes | Pass with a change: lock names start with the app group (`sitecustomize.py`). Without it: "Operation not permitted" |
| 6 | Training data loaded by worker processes | Refused: torch's shared memory names cannot carry the app group. Pass without worker processes, which `engine/vendor/applio/rvc/train/train.py` does in the sandbox |
| 7 | `torch.distributed` on this computer | Pass |
| 8 | `llama-server` on 127.0.0.1 | Pass, with Metal |
| 9 | ffmpeg, with Apple's video encoder | Pass |
| 10 | Ending a group of child processes | Pass. **Asking macOS for the memory of a child, or for the list of children, is refused** (see below) |
| 11 | Speech and conversion | Pass: OmniVoice, HolosTTS, Chatterbox's converter, music removal, Whisper, a trained voice, VoxCPM2, ZONOS3-Mini and Chatterbox. Not measured: speech from dots.tts |
| 12 | Training, 12 short recordings, 2 epochs | Pass: 43 s in the sandbox, 61 s outside, about 6 s for the second epoch in both |

OmniVoice, 12 sentences read back by Whisper: 4 of 141 words wrong in the sandbox, 6 of 141 outside.

On 19 December 2026 rows 10 to 12 were run again on the runtime and engine of the finished app.

## Names that Apple may refuse

All binaries were searched for symbols that the macOS SDK does not declare, and for private names kept as text. This is
not Apple's own check, which may know more.

- torch looks up four private Launch Services names (`_LSApplicationCheckIn`, `_LSGetCurrentApplicationASN`,
  `_LSSetApplicationInformationItem`, `_LSSetApplicationLaunchServicesServerConnectionStatus`). They belong to libuv,
  which uses them to rename a process. Overwritten with names that do not exist, everything above still passes.
- Python's `urllib/parse.py`, and werkzeug in the training environment, contain `itms-services`, a text Apple has
  refused apps for. `scripts/build/stage_runtime.py` takes both out.
- Nothing links a private framework.

## What the build does about it

1. `scripts/build/sandbox_sitecustomize.py` goes into every Python: it sets the lock names and tells `memguard.py` the
   memory use of its own process, which the sandbox lets no other process ask for.
2. `scripts/build/stage_runtime.py` gives `libpython3.12.dylib` a relative name instead of its absolute path.
