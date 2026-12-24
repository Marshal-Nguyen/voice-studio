# Voices

## `voices.list`
`reference_language` is what is actually spoken in `reference.wav`, detected by the speech worker, and
`reference_languages` the same for every `reference_<lang>.wav`; see [Reference language](05-speech.md#reference-language). Neither
changes `language`, the language the voice was recorded in: the preset `preset` is looked up in that language (for the
reference-clip part titles). `training_paused`: see [Pause and resume](04-recording.md#pause-and-resume).

## Where a voice comes from
The engine works it out itself when a sample or a recording comes in (`voices.import`, `into`, `dataset.add`,
`voices.add_reference`, `voices.reference_from_media`, `media.combine`) and keeps it in `voice.json` as `designed_by`:

| `designed_by` | The voice's sample is |
| --- | --- |
| a model id | the `reference` of a take of `voices.design`, also one made in Personal mode: its `take.json` names the model |
| `unknown` | speech Mimvox made without a licence: the file's tag or its result sidecar says so, and not which model; also HolosTTS's reading of a take |
| `none` | any other file, so the user's own recording |
| absent | not known: a voice or a media pool from before this field, or a file whose tags could not be read |

- `clips_designed_by` is the same for each `reference_<lang>.wav`, also when it is `none`: a clip that is not in it is
  from before this field, so not known. `designed_by` of a part in `dataset/meta.json` is it for a recording,
  `trained_on` for what the trained model learned from, and `recordings_designed_by` for the recordings a bundle left
  behind; each of these only when it is not `none`.
- A file in a voice's own folder has the origin the voice keeps for it. Every clip the engine cuts or copies from
  speech that is not commercial (samples, recordings, the media pool, the previews of `voices.reference_candidates`, the
  file of `media.combine`) carries the Personal tag `AI-generated with Mimvox`, so a download and an upload keep the
  origin. A file's own tag is never overridden by a more permissive answer, except for the `reference` of a take.
- `not_commercial` (both modes) is true when any one of them is `unknown` or a model of `licence.BLOCKED`. Commercial
  mode then refuses the voice. Removing the recording or the clip clears it; a trained model stays so until it is
  trained again, and `recordings_designed_by` until the sample is replaced.
- `origin_unread` (in `voice.json` a list of `reference.wav`, `reference_<lang>.wav`, `dataset` and `rvc/model.pth`, true
  in a part) marks what came from a file whose tags could not be read, for example when ffprobe failed.
- `origin_unknown` is true with any `origin_unread`, and for a voice without `designed_by` that nothing shows to be
  recorded: no recordings, preset, training or media of its own. A language clip that is not in `clips_designed_by` does
  not set it: the app made such a clip only from a recording or a file the user chose. Personal mode uses it as any
  other; Commercial mode refuses it with `reason` `voice_origin_unknown` and the voice's id as `detail`, unless
  `not_commercial` refuses it already. The app asks before it uses the voice, any other client asks its user, and
  `voices.rename` `{"id","designed_by"}` stores `unknown` (a model made it: it stays refused) or `none` (the user's
  recording: it is used). Over HTTP that is `POST /rpc`, over MCP `manage_voice` with the action `rename`. One answer
  settles all that is not known about the voice at that moment: its sample, language clips, recordings, media pool and
  trained model; what the engine knows stays. `designed_by_user` keeps what was settled, so another answer changes the
  same things until a file is replaced. A voice without `origin_unknown` and without an earlier answer is `bad_request`.
- Only the file's tag, sidecar and folder are read: a file whose tags another program removed counts as a recording.

## `voices.import` (existing recordings and model; no retraining)
- `book` and `book_role` mark a voice Book made for a book; they are stored in `voice.json`, so the app lists such
  voices apart.
- Every `part<N>.<ext>` in `dataset_dir` (any importable extension, `wav` by default) goes through `dataset.add` (trim, normalise, verdict;
  the reference is chosen by it); `reference_path`, when given, replaces `reference.wav` as it is (converted to mono 16-bit WAV, no
  trimming; a later `dataset.add`/`dataset.remove` picks the reference again); `rvc_model` (and `rvc_index`) are copied
  to `rvc/model.pth` / `rvc/model.index` and the voice is marked `trained` with `trained_epochs` read from a
  `..._<N>e_...` file name when present and `"imported":true` in `voice.json`.
- `rvc_model` must be an RVC v1/v2 or Applio voice model: a PyTorch file (zip or the legacy format) whose pickle names
  `weight`, `config` and `emb_g.weight`. Only the pickle's opcodes are read (`pickletools`), nothing is unpickled;
  anything else (a `.zip` holding the model, a G_/D_ training checkpoint, another kind of `.pth`) is `bad_request`
  with a message for the user, before the voice is made.
- `bundle` imports a voice bundle instead (see [Voice bundles](#voice-bundles-voicesexport--voicesimport-bundle)).

## `voices.design` (a new voice from a description)
- A take is kept in `<data>/design/<id>/` (`voice.wav`, `speech.wav` when HolosTTS read it, `take.json`); only the last
  40 are kept. `voices.import` with the take's `reference` as `reference_path` keeps it as a voice. A failed take
  leaves no folder. `not_commercial` of a take says whether Commercial mode refuses a voice kept from it. `licence` is
  the licence it was made under, `null` in Personal mode and for a take from before the field: a voice kept from a
  VoxCPM2 or Qwen3-TTS take made in Personal mode can be used in Commercial mode, but the take's own files are refused there
  (`personal_file`).
- A language VoxCPM2 or Qwen3-TTS does not speak needs dots.tts too (`design_languages` in `hello`'s `speech_models` says what works
  now, `design_with` which languages need the other model, installed or not, and `design_quality` how clearly each is
  read). The designer makes the voice with an English text, and dots.tts reads `text` with the speaker vector of that clip and
  the sound of a person's recording in the language, the man's or the woman's, whichever is closer in pitch
  (`fleurs` and `common_voice` in `engine/src/mimvox_engine/assets/native`). The English clip is not kept.
- `text` has no length limit (OmniVoice reads a long one in pieces, one after another, in the voice of the first).
- `loudness` is applied to the designed clip and to HolosTTS's reading. VoxCPM2 makes takes from about -30 to -42 LUFS
  on its own, OmniVoice about -24.
- HolosTTS reads Ukrainian for VoxCPM2 and Qwen3-TTS without dots.tts too: the kept `reference` is then the English clip, and the
  take's `reference_language` is `en`. `voices.import` takes `reference_language` as `language`.
- Ukrainian with `exact_stress` and HolosTTS installed: HolosTTS reads `text` in the designed voice (and the zero-shot
  converter brings its timbre back when installed), as `tts.generate` reads Ukrainian; `path` is that reading.
- Before the first load of VoxCPM2 or Qwen3-TTS for a design, the other idle workers stop: loading beside them ran out of VRAM.
- Whisper checks each OmniVoice take: it hears one stretch of a long take, matched against the part of `text` it fits best; one that matches less than 60 % (OmniVoice now and then makes only hiss)
  is made again, up to 3 times. VoxCPM2 and Qwen3-TTS takes are not heard (`clear` `null`): beside VoxCPM2 Whisper has no room on a 12 GB
  card. A take of theirs that hums (a band of its pauses, usually near 800 Hz, 10 dB or more over its neighbours) is made
  again, up to 3 times.
- It holds the one generation slot while it works: `tts.generate`, books and Redub are refused with `busy` ("Design
  is making a voice") meanwhile, as it is while they run.

## Voice bundles (`voices.export` / `voices.import` `bundle`)
A voice bundle is one archive with what a voice needs to speak on another machine. By default `voices.export` writes
it to `<data>/tmp/export/<id>-<sha256[:12]>.mimvoice`, so `GET /files` serves it; `<data>/tmp` is wiped at the next
engine start. The `engine` version in the answer is not in the archive.

- **Contents** (paths inside the voice folder): `voice.json`, `reference.wav` and `reference.omnivoice.json`, every
  `reference_<lang>.wav` and `reference_<lang>.omnivoice.json`, `rvc/model.pth` and `rvc/model.index`; each only when
  present except `voice.json` and `reference.wav`, a sidecar only while it is valid for its clip. Never the dataset
  (`dataset/`), the media pool (`reference_media.wav`) or training checkpoints. `voice.json` is stored without `training_run` / `training_paused`, and with
  what only the recordings tell, which stay here: `recordings_designed_by` when one is not commercial, `dataset` in
  `origin_unread` when the tags of one were not read.
- **Format**: a zip, every member stored (no compression), dated 1980-01-01 00:00:00, mode 0644, Unix; the files in
  sorted order, then `manifest.json`: `{"format":"mimvox-voice","version":1,"id","name",
  "files":[{"path","bytes","sha256"}]}` (`files` as in the answer). `voice.json` and `manifest.json` are UTF-8 JSON
  with sorted keys, 2-space indent and a final newline.
- **Hash rule**: the bundle's hash is the SHA-256 of the archive file. It depends only on the voice's content: the
  same voice files (same bytes) and voice id give the same archive, whatever the files' times or the engine version;
  exporting a bundle imported under the same id gives it again. A new bundle `version` would change it. One exception:
  a voice from before `designed_by` that only its recordings show to be the user's own (no preset, no training, no
  sample from media) is now exported with `"designed_by":"none"`, so its hash differs from one made before.

**Import.** `bundle` is a path on the engine's machine (an upload's `<data>/api/uploads/...` path too). The archive is
refused (`bad_request`, nothing created) when a member
name is absolute, has `..`, `.`, `\`, `:` or an empty part, is not one of the contents above, is there twice, is
larger than 1 MiB (`.json`) or 2 GiB (others, 4 GiB together); when `manifest.json` is missing, of another format or a
newer `version`, lists other files than the archive holds, or lacks `voice.json` / `reference.wav`; when a member's
size or SHA-256 differs from the manifest; or when `voice.json` is unusable or a sidecar names an impossible time. The
voice keeps the bundle's `id` when no voice has it, else gets a new one made from the name as in `voices.create`;
`name` renames it. Sidecars are kept and each clip gets the modification time its sidecar names, so they usually stay
valid; on a filesystem with coarser times (NTFS: 100 ns) the clip's transcript and language may be worked out again on
first use. The voice has no dataset; it is `trained` when the bundle has `rvc/model.pth`.

## `voices.warm`
Call it when the user selects a voice. It computes the speaker conditioning of the voice's `reference.wav` and, for a
trained voice, loads its RVC model and index, in the background (5-22 s, depending on what is already loaded; the first
chunk of the next `tts.generate` then takes about 5 s instead of about 26 s). It also transcribes a new clip, or has
the worker detect the language of an older sidecar whose transcript the script fallback cannot place (see
[Reference language](05-speech.md#reference-language)). Call it again after the models have reloaded (the `models` event shows
`ready` again after a training), because the reload drops the warm state. `busy` means a generation is running (it
warms the voice itself). On the CPU it only transcribes the clip (the first time) and builds the voice prompt, which
the first generation needs anyway: no warm-up sentence and no RVC model load, each of which takes minutes there and
would hold up a generation sent meanwhile.

`speed` also measures this computer: after the warm-up OmniVoice speaks one fixed text of about 12 s at `best`
quality, the file is deleted, and `voice.warm` carries `rtf` (no RVC and no chunk joins, so a book is somewhat
slower). With it a warm voice is warmed again instead of answering `already_warm`. Ignored on the CPU, where the text
takes minutes, and when OmniVoice is not installed: `rtf` is then absent.

## Reference clip (`voices.reference_candidates` / `voices.set_reference`)
The speech model copies the tempo and manner of `reference.wav`, so a slow or halting clip makes the cloned voice slow.

**Automatic pick** (`dataset.add` / `dataset.remove`, CPU-light, numpy/scipy only). Each part is analysed once into up to
10 candidate windows of 15-20 s (cut in pauses of 200 ms or more; widened to 30 s, then fixed windows, when a part has
none) stored in `dataset/meta.json` (`parts.<n>.rate`, `parts.<n>.cands`). Per window:
`rate` = syllable nuclei (peaks of the smoothed 10 ms energy envelope, 70 ms apart, 3 dB prominence) per second of active
time (window minus gaps of 400 ms or more), `pauses` = fraction of the window spent in gaps of 400 ms or more (0-1),
`snr_db` = 90th minus 10th percentile of the frame level. The voice's median rate is the median of the per-part rates.
Score = `0.5 * min(snr, 40)` - `50 * pauses` - `30 * |ln(rate / median)|` - `0.2 * |duration - 17.5|` minus 10 when the
part's preset title suggests unnatural reading (tongue twisters, questions, numbers, dates, times, spelling) minus 40
for clipping; parts rated `bad` are skipped (unless all are). The best window becomes `reference.wav`. An unchanged
pick is not rewritten (a new file makes the speech model condition on the speaker again). A manual pick is kept until its part
is removed or re-recorded.

**Candidates.** `voices.reference_candidates` answers the best 5 windows over all parts (at most 2 per part, no
overlaps); the first is the automatic pick. `hint` is `slow` under 0.88 of `rate_median` and `fast` over 1.12. `title`
is null for a voice without a known preset, and the `part` of `current` is null when no part explains the file
(imported reference). Parts stored before this analysis existed are analysed on the first call (a second or two). When
the voice has a media pool, its best windows follow the part candidates (up to 5, at most 2 per file when the pool has
3 or more files), with `start_s`/`end_s` in the pool; the first of them is `recommended` too, `is_current` marks the
window in the pool's target file, and `hint` compares with the pool's own median rate.

**Choice.** `voices.set_reference` clamps the range to the part or the pool and records it as a manual choice. A range
of the pool goes into the pool's target (`reference.wav` when the pool was made for the voice's own language, else
`reference_<language>.wav`) and deletes the target's `.omnivoice.json`. The speaker-conditioning cache is dropped and
`voices.warm` started (for `reference.wav`), so the next generation uses the new clip; otherwise the next
`tts.generate` of that voice re-conditions at the first segment (about 20 s).

A manual choice from the media pool (`meta.json` `reference` with `"source":"media"`) is never replaced by `dataset.add` /
`dataset.remove`; if `reference.wav` goes missing it is cut again from the pool (when it is still the same pool).

- **App side (not part of the wire protocol).** The Speak "Style" panel (shared by Redub) has a **Speed** slider, 0.8x
  ("Slower") to 1.3x ("Faster"), step 0.05, default 1.0x; its value is sent as `speed` with `tts.generate` and
  `redub.render` (respeak) and remembered as `speed` in `<data>/settings.json`. On the Voices screen the active voice's
  card has a "Reference clip" section: the clip in use (part, title, "Natural pace" / "Slow" / "Fast" badge, pause note)
  with a play button, and "Choose..." opening a list of the `voices.reference_candidates` with play buttons and
  "Use this one" (`voices.set_reference`). The candidates are fetched when the Voices screen opens and after a change.

## Per-language references (`voices.add_reference` / `voices.remove_reference`)
A voice speaks every language of the speech model, with the accent of its reference clip. A short clip in another
language (about 10 s, read in that language) is stored next to `reference.wav` and used for speech in that language.
It is converted to mono, DC-removed, trimmed at both ends (the same trim as `dataset.add`) and normalised, then written
to `reference_<language>.wav`, and the speaker-conditioning cache is dropped. About 10 s of speech is best.

- **App side.** The Voices card's "Reference clip" section lists the languages with a clip (play, remove) and "Add a
  language" (language picker): a native sample text to read (the first sentences of that language's `quick` preset, or
  a built-in sentence), record with the Record screen's recorder or import a file, `recording.check` (`expected_s` 10),
  then "Use for <language>" (`voices.add_reference`). Speak shows "Record a <language> reference" when it speaks a
  language the voice was not recorded in and has no clip for.

## Combine media files (`media.combine`)

Joins many audio / video files of one
speaker into one mono 16-bit 44.1 kHz WAV under `<data>/tmp/combined/`, cleaned like the media pool below (background music removed when
`remove_music` says so, DC removed, trimmed, long pauses shortened, loudness normalised, 0.4 s between files, at most 20
minutes). The app's Record screen
imports the result as one take (`recording.check` -> `dataset.add`); it sends the `remove_music` the user last chose on
the Voices screen, or nothing (`"auto"`) when they never did.

- `language` `"auto"`: Whisper turbo (the speech
  worker's `detect_language`) hears up to 5 windows of 30 s spread evenly over the whole result (3 without the GPU: no
  `cuda`, `rocm` or `xpu` backend, or a training holds it), each window's language probabilities are summed, weighted by its length, and the
  winner is `language` when it has at least half of the total and the speech model speaks it (else `null`). Without
  the Whisper model, or when the worker fails, `language` is `null` and the request goes on.
- `voice_id`: a voice that takes the detected language may get any language the speech model speaks, not only a reading
  language. A voice with recordings keeps its own, and nothing is detected for it.
- **App side.** Record's "Use recordings you already have" creates the new voice (`voices.create` with the reading
  language as a stand-in), sends `media.combine` with `"language":"auto"` and its `voice_id` (the same for "More
  recordings of" an empty active voice), then stores the result with `dataset.add`; when `language_set`, the result
  card says "Language: <Language> (heard in the files)." and the voice list is read again.

## Reference from media (`voices.reference_from_media` / `voices.media_cancel` / `voices.clear_media`)
The speech model clones from one short clip, so one noisy source makes a metallic clone. Instead, many audio / video files
of the same speaker (any importable format) are combined and the cleanest window becomes the reference. numpy/scipy and
ffmpeg, plus the speech worker's `separate_vocals` (Mel-Band RoFormer) when background music is removed.

- `remove_music` `"auto"`: a **video** file
  (by extension: mp4, mkv, mov, webm, avi and aliases) whose decoded audio has an SNR under 35 dB (something plays under
  the voice; a clean recording measures 40-60 dB) is separated, and only when the engine runs on a `cuda`, `rocm` or
  `xpu` GPU and no training holds the GPU. A separated file keeps only its **vocals**: the speech worker's
  `separate_vocals` (Mel-Band RoFormer), right after decoding and
  before every step below. When the model file is missing (an install from before this feature: run setup again) or the
  worker fails, the files are used as decoded and the job goes on: separation is never a reason for a job to fail.
- Per file, in order, on the IO pool: decode to mono 44.1 kHz (only as far as the pool still has room plus 2 min),
  separate (see `remove_music`), remove DC, trim silence at both ends (as `dataset.add`), shorten inner silences longer than 0.7 s to 0.3 s (only when the
  file's SNR is 15 dB or more), normalise loudness (as `dataset.add`). A file that cannot be read, has no audio track, no
  clear speech or under 3 s of speech is **skipped** (listed with a reason) instead of failing the job.
- The cleaned files are joined with 0.4 s gaps into `reference_media.wav` (mono 16-bit, 44.1 kHz). The pool stops at
  **20 minutes**: a long file is cut at a pause, later files are listed as `unused`.
- Each file is analysed on its own (the pace / SNR analysis of [Reference clip](#reference-clip-voicesreference_candidates--voicesset_reference)) into
  pause-aligned windows of **8-12 s** (the speech model uses a clip of up to 12 s whole), so no window spans two files.
  Score = `0.5 * min(snr, 40)` - `50 * pauses` - `30 * |ln(rate / median)|` - `0.2 * |duration - 10|` (minus 40 for a
  clipping file); `median` is the median rate of the pool's files. The best 24 distinct windows are stored in
  `meta.json` `media.cands`; the best one is written to the target, its `.omnivoice.json` deleted, the conditioning
  cache dropped and (for `reference.wav`) `voices.warm` started.
- The pool, `meta.json` `media` and the reference are installed together at the end; a cancelled or failed job changes
  nothing, and a cancel that comes after that ends with `voices.media.done`. A new job replaces the previous pool. The
  dataset (training data) is never touched.
- `pct`: `decode` and `separate` share 0-85, file k of n taking its 1/n of it; `separate` is file k's middle 80 %,
  loading the model included. `music_reason` is also set when some files were separated before the worker failed. Each
  `meta.json` `media.files[]` entry has `music_removed` and `media.music_removed` counts the separated files. When
  `applied` is false because a generation started meanwhile, pick a clip with `voices.set_reference` later.
- Memory: one file is decoded at a time (at most about 22 min of float32 audio, ~230 MB) and the pool is kept as 16-bit.
  A separated file also goes to `<data>/tmp/separate-<job>/` as `.npy` (the same size, twice) for the worker; the
  folder is deleted after each file and at the end.
- Speed (RTX 4070, measured): 45 s of audio separate in 1.5 s warm (60 s took 4.5 s with a cold worker start and loading),
  peak 1.4 GB VRAM, so 20 minutes of media take roughly 40 s more on the GPU. On the CPU 45 s took 99 s.
- **App side.** The Voices card's reference section has a "Reference from media" block: a language chip (default the
  voice's own language; the shared language picker), a drop well with "Add media..." (native multi-file picker) and, while
  the job runs, "Cleaning" / "Removing background music" · File k of n · name, a progress bar and Cancel. Under the
  well, a "Remove background music" checkbox with the hint "Cleaner reference from videos with music; a little slower."
  sends `remove_music` true / false; it is remembered as `remove_music` in `settings.json`, and until the user sets it
  it is ticked when the engine reports `device.backend` `cuda`, `rocm` or `xpu`. Dropping files anywhere on the Voices screen
  starts the job for the active voice (the well lights up while files hover). When done: "12 files combined · 7:32 ·
  reference set: 11.4 s from file 3", "Background music removed from 9 of 12 files." (or "Background music not
  removed: <music_reason>." in the warning colour; nothing when it was turned off), a play button for the new
  reference, skipped files with reasons, and "Remove
  combined media". The pool's windows appear in the "Choose..." list under "From your media".
