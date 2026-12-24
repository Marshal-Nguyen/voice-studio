# Recording and training

## Languages
Reading texts (presets, `text.analyze`) and voices carry a language as an **ISO 639-1 code** (`yue` for Cantonese).
Every language a speech model speaks has reading presets, 70 in all: `ar as ba be bg bn bs ca cs cy da de el en es et eu
fa fi fr gl gu he hi hr hu id is it ja ka kk km kn ko lo lt lv mk ml mn mr ms mt my ne nl no or pa pl pt ro ru sk sl sr
sv sw ta te th tl tr uk ur uz vi yue zh`. Seven of them also have a phoneme inventory, so `text.analyze` reports their
sound coverage:

| Code | Language | Native name | Reading pace (words/min) | Phoneme inventory | Analysis |
| --- | --- | --- | --- | --- | --- |
| `en` | English | English | 145 | 39 ARPAbet phonemes (`AA` ... `ZH`) | g2p_en (CMUdict + neural fallback), else NLTK CMUdict, else letter heuristic |
| `uk` | Ukrainian | Українська | 110 | 38 IPA: 6 vowels, 32 consonants incl. soft `dʲ tʲ zʲ sʲ tsʲ lʲ nʲ rʲ dzʲ`, `dz dʒ ɦ g` | rule-based G2P (iotation of я ю є ї, softening by ь and before і я ю є, дж/дз, -ться) |
| `de` | German | Deutsch | 120 | 42 IPA: long/short vowels, `ə ɐ`, `aɪ aʊ ɔʏ`, `ç x pf ts tʃ ŋ ʁ` | grapheme-cluster heuristic (vowel length, final devoicing, ich/ach) |
| `fr` | French | Français | 155 | 34 IPA: 14 vowels incl. nasal `ɛ̃ ɑ̃ ɔ̃`, `j w ɥ`, `ɲ ʁ` | grapheme-cluster heuristic (silent endings, nasal vowels) |
| `es` | Spanish | Español | 140 | 25 IPA: 5 vowels, `j w`, `θ x tʃ ʝ ɲ ɾ r` | rule-based G2P |
| `pl` | Polish | Polski | 110 | 37 IPA: 6 vowels + nasal `ɛ̃ ɔ̃`, `ɕ ʑ ʂ ʐ tɕ dʑ tʂ dʐ dz ts x ɲ w` | rule-based G2P (soft i spellings, rz, nasal vowels) |
| `ro` | Romanian | Română | 135 | 32 IPA: 7 vowels incl. `ə ɨ`, `j w`, the semivowels `e̯ o̯`, final `ʲ`, `ʃ ʒ h ts tʃ dʒ` | rule-based G2P (ce/ci/ge/gi, che/ghi, ea/oa, glide and final i) |

- Parameters named `language` accept the code in any case and with a region (`"uk-UA"`, `"en_US"` -> `uk`, `en`).
  Anything else is `bad_request` (the message lists the supported codes).
- The reading pace turns word counts into `est_seconds` / `est_minutes`. It differs per language because words differ
  in length (in the presets a Ukrainian or Polish word has about 2.0 syllables, a Romanian one 1.8, a German one 1.6, an
  English one 1.4);
  the figures are estimates that keep the syllable rate of every language at about 3.3-4.2 per second. Languages
  written without spaces (`zh yue ja th lo km my`) count letters instead of words, at a pace in letters per minute.
  A word keeps its combining marks (Indic vowel signs, Hebrew and Arabic vowel points).
- Phoneme symbols in `missing_phonemes` are those of the language's inventory (ARPAbet for English, IPA otherwise).
- The language of a voice (`voices.create` / `voices.import` `language`) does not change how the voice is trained; it
  records which presets it was read from, and it is the language where the RVC index is used at full strength (other
  languages are capped, see [Speech model and languages](05-speech.md#speech-model-and-languages-omnivoice)). What the voice can
  speak is the speech model's list (`hello` `languages`).
- **App side.** Record has a "Reading language" menu with search (the `presets.list` `languages` that an installed
  speech model speaks, remembered as `record_language` in `settings.json`); "Use my own text" offers "Detect" or one
  of them (`text.analyze` `language`). A new voice is made
  in the language that is read; an empty active voice in another language is switched to it (`voices.rename`
  `language`); one with recordings in another language is kept ("This is for" defaults to a new voice, named as
  typed or "My voice (French) #1"), or, when picked and confirmed, recorded over: the first part is saved with
  `dataset.add` `start_over`.

## `text.language`
Done by fastText `lid.176` (setup's `<runtime>/models/lid`). `null` for under 20 letters, without the model, or below
0.6 probability. Speak asks it while you type and offers to switch when the text is not in the language picked.

## `presets.list`
- Every language has its own texts written for it (not translated): the same three presets, the same parts and about
  the same reading times, so the word counts differ. `title` and `description` are UI strings (English); part `title`
  and `text` are in the preset's language. `est_seconds` uses the language's reading pace.
- `quick`: about 1 minute, zero-shot only (no training), voice usable at once.
- `standard`: about 6-7 minutes, trains RVC (the validated setup).
- `pro`: about 15-20 minutes, best similarity.

## `text.analyze` (user's own reading text)
- Without `language` it is detected from the text among the
  preset languages (the language of the text's script with the most common short words plus language-specific
  letters such as ї є ґ, ä ö ü ß, ą ę ł ś ż, ñ ¿ ¡, è ç œ; `en` when nothing points elsewhere, also for an empty text).
- Words of another script than the language's (e.g. Latin words in a Ukrainian text) count as words but add no
  phonemes; digits are read one by one in the text's language.
- Parts are split at paragraph/sentence boundaries (also `。！？`) to about 60-90 s each. Reading time is estimated from
  the word count at the language's reading pace.
- Coverage under the language's threshold (0.80 for every language
  today) lowers `trainable`/`great` by one level; under 0.95 the `message` names up to four missing sounds with a
  native example word each. Every standard and pro preset covers its whole inventory (1.0). A language without an
  inventory has `phonemes_total` 0, `phoneme_coverage` `null` and no `missing_phonemes`; its level follows the length.

## `recording.live`
While a take is recorded the app appends its samples to the file at `path` about once a second and sends the number
written so far; the engine runs DPDFNet2 over the new ones on the CPU, so when `dataset.add` comes with `live_id` the
copy without noise is ready. Pieces may arrive out of order: each reads the file up to its `frames`.

## `dataset.add` / `dataset.clean` / `dataset.summary`
- `dataset.add` with `start_over`: the voice first loses everything but its id, name and creation time (recordings,
  reference clips, media pool, trained model) and takes `language`; then the part is added as usual.
- `dataset.add` trims leading/trailing silence
  (0.25 s kept), normalises loudness (about -20 dBFS active speech, peak at most 0.9), stores mono 16-bit
  `dataset/part<N>.wav` (resampled to 44.1 kHz only above 48 kHz), replaces an older take of that part, refreshes
  `reference.wav` (see [Reference clip](03-voices.md#reference-clip-voicesreference_candidates--voicesset_reference): a 15-20 s
  window scored by SNR, speaking rate near the voice's median, few long pauses and the part's reading-text title; a
  manual choice is kept). The verdict is about the trimmed take. With `live_id` (see
  [`recording.live`](#recordinglive)) the take's copy without noise is trimmed at the same places, normalised and kept
  in `clean/part<N>.wav`, so `dataset.clean` with `true` needs no model.
- `dataset.clean` with `true` and no kept copy makes one first (the request returns when it is done) and normalises it:
  DPDFNet2 on the CPU (about a tenth of
  the take's length on a desktop CPU, under half on a laptop's), or, when `better_noise_removal` is installed and on,
  the speech worker's Inworld Voice Isolator on the GPU. The isolator never runs on the CPU: while a training holds the
  GPU (models `paused`), when the GPU has no room for it (`no_vram`/`no_memory`) or on a CPU install, DPDFNet2 makes the
  copy. `reference.wav` is cut again from the file in place (a manual choice keeps its window).
- `recommended_epochs` is `300 * sqrt(6.4 / minutes)` clamped to 150..450, rounded to 10.
- After `voices.import` with a `reference_path`, `reference` in the summary can describe an older choice.

## `train.start` / `train.pause` / `train.resume` / `train.cancel`
- A new training starts from scratch and replaces `rvc/model.pth` / `model.index` only when it finishes.
- **GPU hand-over.** The training runs inside `tts.gpu_released`: when `train.start` answers, the OmniVoice worker and
  the RVC worker are stopped, so both `models` entries are `loading` (a `models` event is sent) and `tts.generate` /
  `voices.warm` answer `not_ready` for the whole training. When the job ends (`train.done`, `train.error`, a
  cancel or a pause) the models reload in the background (about 20-30 s, `models` events, `ready` again), and the new RVC model is
  read from disk by the fresh worker.
- `eta_s` is the mean time of the recent epochs multiplied by the epochs left, plus 20 s for export and index.
- On success `voice.json` gets `"trained":true`, `"trained_epochs"` (the epochs actually done) and
  `"trained_at"` (local time, `YYYY-MM-DDTHH:MM:SS`), which `voices.list` reports. The full Applio output is kept in
  `<data>/tmp/train_<voice_id>.log` until the next engine start.

### Pause and resume
How it works: Applio resumes by itself when `core.py train` is started again on the same model folder
(`<applio>/logs/mimvox_<voice id>/`): it loads the newest `G_*.pth` / `D_*.pth` pair, reads the finished epoch stored in
it and continues with the next one. The engine therefore asks Applio for one checkpoint pair every **5 epochs**
(about 1.3 GB written per save at 40 kHz, HiFi-GAN) and keeps only the newest pair. It does **not** use Applio's
`--save-only-latest` (one file overwritten in place: a kill during the save would destroy the only checkpoint); Applio
writes `G_<step>.pth`/`D_<step>.pth` and the engine deletes the older pair once the next epoch is running, i.e. once the
save is known to be complete. A checkpoint is only trusted when both files are complete zip archives; a torn newer
pair is removed so that Applio picks the older valid one. At most 4 epochs of work are lost.

- **`train.pause`** works only in the `train` stage: preprocessing and feature extraction cannot be paused. The engine
  waits until a checkpoint is safely on disk: it stops immediately when the newest checkpoint is the current epoch,
  otherwise after the next checkpoint save (at most 5 epochs; after 90 s without one it stops and accepts the loss).
  If the training is in its last epoch it just finishes (`train.done` arrives instead of `train.paused`). Then the
  Applio process tree is stopped, **Applio's folder is kept** and `voice.json` gets `training_paused`. The speech
  models are reloaded at once (the GPU hand-over is closed like after `train.done`: `models` events,
  `ready` again after about 50 s), so Speak and Redub work while paused.
- **`train.resume`** hands the GPU over again (the models must be `ready`, so the app enables Resume only then), skips
  preprocess and extract (the features are in
  Applio's folder; if the folder is missing or incomplete the full pipeline runs again from epoch 1), repairs the
  checkpoints, and starts `core.py train` with the same total epochs, batch size and cache setting. `train.progress`
  continues from the saved epoch: the first event is `stage:"train"` with `epoch` = the saved epoch and the `pct`
  that epoch had before; `eta_s` is `null` for the first three epochs. Afterwards the index is built and the model
  copied as usual and `training_paused` is cleared. When the recordings changed since the pause the run cannot be
  resumed: discard it and train again.
- **Discarding** a paused run (`train.start` with `restart`, or `train.cancel` with `voice_id`) deletes the Applio
  folder and clears `training_paused`. Cancelling a running job always discards its checkpoints, too. `voices.delete`
  removes the Applio folder as well.
- **Interrupted runs.** While a training runs, `voice.json` holds an internal `"training_run":{...}` marker (model
  name, total epochs, batch size, newest confirmed checkpoint epoch / step, steps per epoch). If the engine goes away
  without a pause (app closed with "Close anyway", crash, killed process), the next engine start finds the marker
  before it answers `ready`, stops Applio workers that survived (the PIDs are in Applio's `config.json`), repairs the
  checkpoints and, when a valid one exists, turns the run into `"training_paused":{...,"interrupted":true}` with the
  epoch of the newest checkpoint (at most 4 epochs lost); `voices.list` then shows it and `train.resume` works as
  after a pause. Applio folders are **never** cleaned at engine start (only `<data>/tmp` is). A run that fails while
  learning (for example out of memory) keeps its latest checkpoint the same way (`train.error` message says
  "Progress up to epoch k was kept"), and a graceful engine shutdown stops a running Applio.
- **App side (not part of the wire protocol).** Closing the window while a training runs shows a dialog (Rune cannot veto
  a close, so the window hides and is reopened at once): "Pause and close" sends `train.pause` and quits on
  `train.paused`; "Keep training" dismisses it; "Close anyway" shuts the engine down (the engine stops Applio) and quits,
  and the run is found again as an interrupted one at the next start. The Train tab shows `pause k/N` while a run is
  paused, the Voices card "Paused k/N" (or "Interrupted k/N").
- `voice.json` keys written by training: `training_run` (internal, only while running), `training_paused`
  (`epoch,total_epochs,model_name,paused_at,interrupted?` plus internals `steps_per_epoch,checkpoint_step,batch_size,
  cache_in_gpu,dataset_sig`).
