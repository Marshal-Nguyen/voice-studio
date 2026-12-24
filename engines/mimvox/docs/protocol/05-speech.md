# Speech

## `tts.generate`
- The settings below are OmniVoice's; [Other voice-cloning models](#other-voice-cloning-models) says
  what they mean for the others.
- `expressiveness` maps to OmniVoice's sampling: `position_temperature = 5.0 * e / 0.8` (how
  freely the order of the unmasked tokens, i.e. phrasing and pauses, varies; 5.0 is the model default) and
  `class_temperature = max(0, e - 0.8)` (token sampling; 0 = greedy, the default). 0.8 gives the model's defaults, lower
  is flatter and steadier, higher varies more. `voice_match` is the RVC index rate in the language the
  voice was recorded in (`voice.json` `language`, default `en`) and is capped at 0.3 in any other language (see
  [Speech model and languages](#speech-model-and-languages-omnivoice)); it is ignored when the voice has no RVC model
  (zero-shot output is returned as is). Out-of-range numbers are clamped, non-numbers are `bad_request`.
- `speed` is OmniVoice's `speed` control (the
  model sizes the speech to `1 / speed` of its natural length; pitch unchanged, RVC afterwards as usual). Every segment
  uses the same value. The tempo copied from `reference.wav` is the baseline, so `speed` is relative to that clip (see
  `voices.reference_candidates`).
- `quality`: `fast` is about twice as fast per segment and slightly less clean. With the zero-shot converter of the
  native accent it also sets its diffusion steps (10 / 6). The first segment always uses 16 steps for a quicker first sound.
- `language` selects OmniVoice's language and the text normalization (numbers, units, abbreviations spelled out in that
  language).
  **App side:** the Speak "Style" panel has a language chip (searchable picker, "Common" then "All languages");
  the default is the active voice's `language`, a different choice is remembered per voice in `settings.json`
  (`speak_languages: {voice_id: code}`); a language the voice was not recorded in shows a hint and "Record a
  <language> reference".
- The text is cut into `segments` pieces: paragraphs are never merged, the first segment is the first sentence only
  (so audio starts fast), later ones are packed up to about 2.5 times the previous size (at most 70 tokens), and a
  paragraph never ends in a tiny segment. A style or speed mark starts a segment of its own (see
  [Speech marks](#speech-marks)).
- Defaults: OmniVoice fp16, 32 steps (16 for `fast` and segment 0), guidance scale 2.0, reference cut to 7-12 s of
  whole sentences; RVC rmvpe, protect 0.33, pitch 0.
- A `tts.chunk`'s `rtf < 1` means generation is faster than playback.

## Ukrainian with exact stress (HolosTTS)

With the optional `ukrainian` component installed and loaded, every Ukrainian segment (`language: "uk"` in
`tts.generate`, Book, Redub's dub and re-speak) is spoken by HolosTTS (patriotyk, MIT) instead of OmniVoice, in a worker
process with the interpreter of its own environment (`backends/holos_worker.py`, ops `load`, `synth`, `warm`, `stress`,
`release`, `status`). It reads IPA phonemes that carry the stress, so the stress the text front-end chooses is the one
that is spoken:
- the user's marks (`+` right before a vowel, or U+0301 / `´` after it) win over everything else;
- numbers, units, dates and abbreviations are spelled out by the same Ukrainian rules as OmniVoice's
  (`backends/omnivoice_text.py`);
- every other word gets its stress from lang-uk's dictionary, with Stanza's Ukrainian part-of-speech and morphology tags
  choosing between the readings of a heteronym (patriotyk's `ukrainian-word-stress`), and from a small neural accentor
  when the dictionary lacks the word; then `ipa-uk` makes the phonemes.

The voice comes from the voice's reference clip (`reference_uk.wav` when it exists) through HolosTTS's voice encoder;
the clip's language does not matter (only timbre and manner are taken, never the accent). `expressiveness` and
`quality` do not apply to it (no sampling, no decoding steps); `speed` does. RVC, pauses and slot fitting are as
for OmniVoice. Measured on an RTX 4070: about 0.1 s per second of speech (10x OmniVoice), 2.3 GB of VRAM.

- **Timbre.** HolosTTS's voice encoder keeps little of a voice: speaker similarity to the reference clip (ECAPA) was
  0.76, against 0.94 for OmniVoice from the same clip. A trained voice goes through RVC as always; a voice that is not
  trained is used as HolosTTS made it (the zero-shot converter made the Ukrainian "р" burr, so it is not used here).
- A book keeps the `exact_stress` it started with.

When the component is not installed, failed to load or is paused for a training, Ukrainian goes to OmniVoice as before
(`backends.for_language` skips a backend that is not `available()`). The `tts` entry of `models` is OmniVoice's
while it is installed, else that of the other voice-cloning models (`ready` once one of them is installed).

## Other voice-cloning models

The optional `voxcpm` (VoxCPM2, OpenBMB, Apache-2.0), `chatterbox` (Chatterbox Multilingual, Resemble AI, MIT), `zonos`
(ZONOS3-Mini, Zyphra, Apache-2.0), `dots` (dots.tts, Dots Studio, Apache-2.0) and `qwen` (Qwen3-TTS, Alibaba,
Apache-2.0) components are voice-cloning models
beside OmniVoice, which is optional as well. Each runs in a worker process with the interpreter of its own environment
(`backends/<id>_worker.py`, sharing `backends/clone_worker.py`; ops `load`, `synth`, `release`, `status`).

- **`model`.** `"omnivoice"` is read by HolosTTS too for Ukrainian with `exact_stress`. A book keeps the `model` it
  started with.
- **Quality and speed.** `hello`'s `speech_models` gives each model's status per language (`quality`: `good`, `fair` or
  `weak`) and its `speed` (seconds of speech per second of work on an RTX 4070), both from `voice_quality.json`; see
  [voice-benchmark.md](../voice-benchmark.md).
- **Languages.** VoxCPM2: ar da de el en es fi fr he hi id it ja km ko lo ms my nl no pl pt ru sv sw th tl tr vi zh.
  Chatterbox: ar da de el en es fi fr he hi it ja ko ms nl no pl pt ru sv sw tr zh. ZONOS3-Mini: ar bg bn cs da de el en
  es fi fr gu he hi hu id it ja ka kn ko ml mr ms nl no or pa pl pt ro ru sk sv ta te th tl tr uk ur vi zh. dots.tts: cs
  de el en es fi fr id it ja ko nl pl pt ro ru th tr uk vi zh. Qwen3-TTS: de en es fr it ja ko pt ru zh.
- **Loading.** A model loads on its first use (the `models` event does not cover it), and only one of them is
  loaded at a time: the other one's worker ends first. When the card is still short of memory after the idle workers
  released their models (`no_vram`), the idle worker processes end too and the request is tried once more; they start
  again on their next request. A model that still does not fit runs on the processor until the engine restarts (a
  4 GB GTX 1650: Chatterbox about 90 s for a sentence); without the RAM for that either it answers `no_memory`. On a 12 GB card a switch between models costs 10-20 s.
- **Reference.** The worker clones from the clip (`reference_<lang>.wav` when it exists). VoxCPM2 clones best from the
  clip together with what it says: it uses the stretch of the clip Whisper transcribed (its `.omnivoice.json`), and
  asks the OmniVoice worker to transcribe the clip first when there is no transcript yet (Whisper only: the worker
  runs without the OmniVoice weights, and hosts the voice converter either way). dots.tts and Qwen3-TTS need the transcript too; Chatterbox and
  ZONOS3-Mini take the sound alone. With `accent: "native-us"` it speaks
  from the native clip and its transcript, and the converter gives it the user's timbre as for OmniVoice.
- **Controls.** None of them has a speed control: the engine stretches the result to `speed` with ffmpeg (pitch kept).
  `quality` is VoxCPM2's diffusion steps (10 Best, 6 Fast); `expressiveness` is Chatterbox's exaggeration (0.8 -> its
  default 0.5, at most 1.0) and ZONOS3-Mini's sampling temperature (0.8 -> 0.75, kept in 0.4-1.1) and Qwen3-TTS's (0.8 -> 0.9); dots.tts follows
  neither. Numbers and symbols are spelled out as for OmniVoice. Chatterbox's speech is at most about 0.12 s per
  character plus 0.8 s: on a word or two it otherwise went on babbling. ZONOS3-Mini and dots.tts speak a text of one or
  two words three times and keep one take: the middle one in length for ZONOS3-Mini, each cut at the first pause after
  the words, and the shortest for dots.tts.
- **Measured** (RTX 4070, the same 9.8 s English clip; ECAPA speaker similarity to held-out audio of the speaker,
  Whisper WER): OmniVoice 0.72-0.76 in English, RTF 0.09, 4.8 GB; VoxCPM2 0.73-0.75, de/pl 0.65-0.69, RTF 0.66,
  5.7 GB; Chatterbox 0.74-0.80 in English, 0.72 de, 0.46 pl, RTF 0.25, 3.0 GB. WER was 0 for nearly every sentence.
  Chatterbox's output carries Resemble AI's inaudible Perth watermark beside the mark every model's output gets (see
  [Watermark and AI-generated tag](06-results.md#watermark-and-ai-generated-tag)). ZONOS3-Mini and dots.tts:
  [performance.md](../performance.md#zonos3-mini-and-dotstts). Qwen3-TTS: [performance.md](../performance.md#qwen3-tts).
- **Qwen3-TTS's two sets of weights.** One clones, the other makes voices in Design (`design/` in its folder), and both
  use the same codec. Only one of them is loaded at a time; changing between them took about 3 s.
- **Chatterbox's decoding loop.** On the `cuda` device (NVIDIA, and AMD's ROCm build) its language model runs in fp16 (the same speech tokens as fp32 on every
  test sentence) through `backends/chatterbox_fast.py`: a static KV cache, SDPA attention and one CUDA-graph replay per
  token, over the smallest of a few cache lengths that holds the tokens so far. The library's own loop turns every layer
  to eager attention to read the three heads its alignment check uses (15.6 ms per token); here those heads are
  computed on their own (4-5 ms per token), and the check, the sampling and the stops are the library's. A prompt
  that does not fit 2048 positions takes the library's loop (in fp32).

## Speech marks

One set of marks for every model, written in the text as English words in square brackets, any case
(`engine/src/mimvox_engine/marks.py`). Any other bracket is text: OmniVoice's phonemes (`[B EY1 S]`) and its own tags
(`[laughter]`) pass through as before.

| Mark | Acts | OmniVoice | VoxCPM2 | ZONOS3-Mini | Chatterbox, dots.tts, Qwen3-TTS, HolosTTS |
| --- | --- | --- | --- | --- | --- |
| `laugh` `sigh` `oh` `ah` `hmm` | a sound in its place | `[laughter]` `[sigh]` `[surprise-oh]` `[surprise-ah]` `[dissatisfaction-hnn]` | dropped | dropped | dropped |
| `whisper` `shout` `sad` `happy` `angry` | to the end of its sentence | dropped | `(whispering)` `(shouting)` `(sad)` `(happy)` `(angry)` before the piece | a direction added inside the model (`zonos_styles.npy`), weakened when a take comes out silent; `whisper` also loses its voice to noise, `sad` gets a slower pace | dropped |
| `slow` `fast` | to the end of its sentence | speed x0.75 / x1.3 of that piece | the same | the same | the same |

- The text is cut into segments as usual, and also at every style or speed mark; each segment carries its style and
  speed (`SynthParams.style`, `duration_factor`). A sentence end clears both. A mark that leaves nothing to say (only
  punctuation after it) is dropped.
- A model leaves out the marks it does not use; `tts.generate` lists them in `dropped_marks`, and `hello`'s
  `speech_models` lists the ones each model uses (`marks`).
- VoxCPM2 follows a style only when it clones from the clip alone, so a styled segment is spoken without the clip's
  transcript (`prompt_text`).
- The same marks work in `book.start` (a marked segment neither judges nor is judged by the narration checks) and in
  Redub's re-spoken lines (a line with a mark is spoken in pieces and joined).

## Speech model and languages (OmniVoice)

Every segment (but Ukrainian with the `ukrainian` component, above) is spoken by OmniVoice (k2-fsa, 0.6B, CC BY-NC 4.0 weights), run by a persistent worker process with the
engine's interpreter (`backends/omnivoice_worker.py`, wire format `worker_kit.py`, ops `load`, `synth`, `warm`, `release`,
`status`, `inspect`). Its state is the `tts` entry of the `models` event. IndexTTS-2.5 is no longer used. The rest of the pipeline
(RVC, resampling, pauses, slot fitting, events) does not depend on the model (`backends/__init__.py`).

Languages (`language` of `tts.generate`, Redub's language guard; ISO 639-1): the 70 listed in
[04-recording.md](04-recording.md).

- **Text**: before synthesis the worker spells out numbers, symbols and common abbreviations
  (`backends/omnivoice_text.py`): for Ukrainian with case after prepositions and agreement of units
  (`у 2026 році` -> `у дві тисячі двадцять шостому році`, `5 травня` -> `п'ятого травня`, `15%` -> `п'ятнадцять відсотків`,
  `3,5 години` -> `три з половиною години`, `1 250 грн`, `т.д.`, `вул.`, `о 10:30`), for English dates, years,
  ordinals, money, time and decimals, for the other languages `num2words` knows dates, times, ordinals, decimals, grouped
  digits and integers (`backends/omnivoice_numbers.py`), for Czech also units, abbreviations and agreement with the
  noun (`backends/omnivoice_czech.py`). In the 31 languages it does not know, digits reach the model
  as they are written. The text is NFC-composed first.
- **Word stress** (`backends/omnivoice_stress.py`): OmniVoice follows an upper-case stressed vowel (`співакОм`); a
  combining acute (U+0301) after the vowel works except on a stressed last syllable, where it pulls the stress one
  syllable earlier, and `+` is sometimes read aloud. So in `uk`, `ru` and `be` text the user's marks (`+` right before a
  vowel, or U+0301 / `´` after it) become an upper-case vowel (`співак+ом` -> `співакОм`); a stressed word-initial
  vowel keeps the acute (`+атлас` -> `а́тлас`), a word in capitals loses the mark, and `´` after a consonant is a typed
  apostrophe and becomes `'`. A capital beside a digit is parted from it first (`5А` -> `пять А`, not `пятьА`, which
  would be a mark). In other languages the marks are removed (a grave U+0300 everywhere). Chatterbox
  lowercases its text before tokenizing it, so in `ru` text for `chatterbox` the upper-case vowels become a combining
  acute after the vowel once numbers and dates are spelled out (`5 м+арта` -> `пятого ма́рта`, `ЗАМ+ОК` -> `замо́к`),
  which its Russian vocabulary has; a capital typed inside a word is lowercased first. Automatic stress
  from lang-uk's dictionary (`ukrainian-word-stress` in dictionary-only mode with `marisa-trie`, installed by setup,
  offline) is off by default: `MIMVOX_STRESS_AUTO=last` marks unmarked Ukrainian words stressed on their last
  syllable, `all` every word with two or more vowels; heteronyms, unknown words and words that already have a mark or
  an inner capital are skipped. Off because it did not improve whole test sentences.
- **Reference**: `reference.wav` used whole up to 12 s, longer clips are cut to 7-12 s of whole sentences (statements
  preferred over questions; Whisper turbo finds the sentences once per clip, cached in `reference.omnivoice.json`
  with the detected language, see [Reference language](#reference-language)).
  `reference_<lang>.wav`, when present, is used for that language instead: OmniVoice carries the accent of the reference
  into the target language.
- **RVC in other languages**: the voice's RVC index only holds sounds of the language it was recorded in
  (`voice.json` `language`, default `en`). For speech in another language the index rate is `min(voice_match, 0.3)`
  (`rvc.index_rate_for`; `tts.generate`, Redub respeak and dub); index 1.0 garbled Ukrainian words (Whisper WER 25 %
  instead of 6 %), 0.3 keeps them and most of the timbre. `MIMVOX_RVC_FOREIGN_INDEX` overrides the 0.3.
- **Training hand-over**: the worker process is ended (all its VRAM and RAM back) and started again after the training.
- **Time limits**: on a GPU a `synth`, `warm` or `inspect` call has 300 s, a first transcription of the reference and
  a cold load included. On the CPU (`backend = "cpu"`, or no usable GPU at load) it has no fixed limit: the worker sends
  `progress` at most every 2 s while a model runs (OmniVoice, its audio tokenizer, Whisper), and only 600 s without
  one end the call. A short segment takes minutes there (see [performance](../performance.md#speech-on-the-processor-cpu)).
- **RAM on the CPU**: every decoding step reads all the fp32 weights, so the worker does not trim its working set
  after loading or after Whisper as it does on a GPU (there those pages only carried the weights to the card). The
  worker holds 5-7.5 GB there (measured on Windows and Linux). Whether that fits is decided as for every model (see
  `no_memory` in [Message shapes](01-messages.md#message-shapes)): nothing is refused up front.

## Native accent (`accent`)

OmniVoice carries the accent of the reference clip into the target language, and voice conversion keeps the
pronunciation it is given. `accent: "native-us"` makes English come out with a native American accent in the user's
timbre: OmniVoice speaks from a shipped native reference instead of the voice's clip, then a voice converter gives the
result the user's timbre (`accent.py`): the voice's RVC model when it is trained, else the zero-shot converter
(Chatterbox's, `zsvc.py`), which takes the timbre from the voice's `reference.wav` with no training.

- **When it applies** (ignored by `convert`): the speech is English (`language` of `tts.generate`, `target_language` of `redub.dub`, the
  spoken language of a respeak). The converter is the zero-shot converter whenever setup installed it (`hello` ->
  `zero_shot_vc`), for trained voices too (RVC, trained on a few minutes of the user, turned another speaker's audio
  metallic); without it, RVC for a trained voice (`rvc/model.pth`) with `voice_match > 0`. Otherwise the request is **not refused**: it speaks with the voice's own reference and says why
  (see below). It works for a voice of any recording language (the app offers it when the voice has no English clip,
  see App side).
- **Native references**: `engine/src/mimvox_engine/assets/native/` (shipped inside the engine package, so every install
  has them): `en-us-male.wav` (CMU ARCTIC `bdl`) and `en-us-female.wav` (`slt`), US English, about 11.5 s, mono 24 kHz;
  `en-us-<gender>.txt` is the transcript (sent to the worker as `ref_text`, so no Whisper pass and no
  `.omnivoice.json` sidecar: the folder may be read-only); `voices.json` lists them with their median F0 (116.6 and
  182.9 Hz); the licence is `CMU_ARCTIC_COPYING.txt` next to them. Rebuilt by `tools/release/make_native_refs.py`.
- **Speaker**: `auto` picks the native speaker whose median F0 is closest on a log scale to the median F0 of the voice's
  `reference.wav` (pYIN 60-500 Hz over at most 30 s, measured once per clip state per engine run, a few seconds of CPU;
  unknown pitch: male). `male` / `female` force one.
- **RVC** (trained voice): `pitch = round(12 * log2(voice F0 / native F0))` semitones (within +-12; 0 when the voice's
  pitch is unknown), so the timbre model gets a pitch in the user's own range; index rate `min(voice_match, 0.2)`
  (`MIMVOX_RVC_NATIVE_INDEX` overrides 0.2): the retrieval index holds the user's own phoneme features, and a high rate
  pulls the native vowels back towards the user's accent; the timbre comes mostly from the model itself. RVC worker
  `convert` takes `"pitch"` (int semitones, default 0).
- **Zero-shot converter** (untrained voice): the voice converter of Chatterbox (S3Gen: S3 speech tokens of the recording,
  a flow-matching decoder and a 24 kHz vocoder) with the voice's `reference.wav` as the target (its first 10 s).
  Diffusion steps follow the job's `quality`: **10** for `best`, **6** for `fast` (`zsvc.STEPS`, see
  docs/performance.md, "Zero-shot native accent"). It generates the pitch itself, so no transpose (`pitch` 0) and no
  melody of a song; `voice_match` does not apply. Each segment is converted as it is produced, like RVC (streaming
  unchanged). A recording over 20 s is converted in windows cut at its pauses. Worker `zsvc_worker.py`, hosted by the
  OmniVoice worker, or on its own with the engine interpreter (`python -I zsvc_worker.py --model-dir <dir> --device
  cuda|xpu|cpu|mps`; wire format `worker_kit.py`): ops `load {}` -> `{"load_s","device","vram_gb"}`,
  `convert {"in","out","ref","steps"?:10}` -> `{"elapsed","duration_s","sr"}` (`out` a 24 kHz mono WAV of the input's
  length; the target voice is cached per clip state, 2 clips), `warm {"ref"}` -> `{"elapsed_s"}` (also runs one short
  throw-away conversion the first time after a load), `release {}` -> `{}`, `status {}` -> `{"loaded","vram_gb"}`; event
  `{"event":"unloaded","reason":"idle"}` after `MIMVOX_ZSVC_UNLOAD_S` idle seconds. About 1.1 GB of VRAM.
  **GPU hand-over**: on a GPU with less than 10 GB (`hello` `device.vram_gb`) OmniVoice and the converter take turns
  (one shared lock around each synthesis and each conversion) instead of overlapping; a training stops the worker with
  the others (`release_gpu`), and `speech.yield_gpu` still runs before the job.
- **Fallback**: when `native-us` was asked but cannot be used the answer says why: `no_converter` is an untrained
  voice, or `voice_match` 0, without the zero-shot converter; `unavailable` means the native clips are missing. A
  `redub.dub` with `review:true` speaks nothing: send `accent` again with the `redub.render` that finishes it.
- **Warm-up**: `voices.warm` with `accent: "native-us"` also measures the voice's pitch and builds the
  native clip's voice-clone prompt, and for a voice that uses the zero-shot converter it starts the converter and
  builds the prompt of `reference.wav` (all included in the `voice.warm` it ends with; `already_warm` only when that
  is done too). The OmniVoice worker keeps the voice-clone prompts of the last 3 clips (`--prompt-cache`, least
  recently used out), so the user's reference and the native clips stay warm side by side and switching between
  `own` and `native-us` rebuilds nothing.
- **App side**: Speak's Style panel shows "Accent" (Native (American) | Like my recordings, with Speaker Auto | Male |
  Female under Native) when the output language is English and the voice has **no English clip**: no
  `reference_en.wav`, and `reference.wav` is not English (its detected `reference_language`, or while that is `null`
  the voice's `language`; see [Reference language](#reference-language)). Redub shows the same in Translate & dub
  when "To" is English (sent with `redub.dub` and with the `redub.render` of a reviewed dub) and in Re-speak when the
  text is English (the transcript's language, the "Translate the transcript" target, or the spoken language; sent with
  its `redub.render`). Native is the default; the choice is remembered in `settings.json` (`accent`: `native-us` |
  `own`, `native_voice`) only once the user changes it. A trained voice says "A native American speaker says it; your
  trained voice model keeps your timbre."; an untrained one, with `zero_shot_vc`, "Native accent from your reference
  clip (no training needed); training makes it closer to you.". An untrained voice without `zero_shot_vc` shows the
  choice disabled, with "Run setup to install the zero-shot voice converter, or train this voice, ..." and an "Add an
  English clip" button that opens Voices with the Other languages panel set to English; with "Like my recordings" the
  button is there too. `voices.warm` is sent with the accent whenever Native is possible and chosen for a voice
  without an English clip. An `accent_note` is shown as a warning toast.

## Reference language

OmniVoice copies the accent of the clip it clones, so the language actually spoken in a voice's reference clip
decides the accent of its speech in every other language. The engine reads it from the clip, never from `voice.json`
`language` (`reflang.py`):

- **Per-language clips** `reference_<lang>.wav` are in `<lang>` by their name.
- **`reference.wav`**: the OmniVoice worker transcribes a clip once per clip state (with Whisper turbo, language not
  forced) and stores Whisper's detected language in the sidecar `reference.omnivoice.json` (`"language"`), next to
  the transcript. A sidecar that does not match the clip's current mtime and size counts as missing. When the clip's
  language (its file name, else the voice's `language`) is one of `omniasr.LANGUAGES` and the optional `omniasr` is
  installed, Omnilingual ASR writes the transcript instead, in that language, and the sidecar gets `"asr":"omniasr"`;
  a sidecar whose `asr` differs is built again.
- **Fallback** for sidecars written before the field existed: a script heuristic on the stored transcript. Cyrillic
  is Ukrainian when it has `і ї є ґ`, Russian with `ы э ъ ё` (the larger count wins), Belarusian with `ў`, Serbian with
  `ђ ј љ њ ћ џ`, Kazakh with its own letters, otherwise unknown; Greek, Hebrew, Arabic, Devanagari, Hangul, kana, Han,
  Thai and Georgian by script; Latin text by counting very frequent words of `en de fr es it pt pl ro cs nl` (at least
  two hits and a single winner, else unknown).
- **Unknown** (`null`) while no current sidecar exists. Whisper never runs in the engine process: the sidecar is built
  by the worker on the next `voices.warm` or generation from that clip. `voices.warm` also asks the worker to
  `inspect` the clip when the language is still unknown afterwards (worker op `inspect {"ref","detect"?:true}` ->
  `{"language","text","elapsed_s"}`: builds the sidecar with Whisper only, without loading the TTS model, and adds
  Whisper's language detection to an older sidecar without `language`).
- Where it is reported: `voices.list` (`reference_language`, `reference_languages`), the `voice.warm` event,
  `voices.reference_candidates` (`reference_language`, for `reference.wav`).

**Which clip speaks** language L: `reference_L.wav` when it exists, else `reference.wav` (or the native
clip with `accent:"native-us"`). `reference_language` in an answer is the language of that clip: `L` for
`reference_L.wav`, the detected language of `reference.wav`, `"en"` for the native clip. `reference_note` is separate
from `accent_note` (which says why `native-us` was not used): both can apply at once.

The end event reads the sidecar again, so a clip transcribed for the first time by that job is reported correctly
there even when the answer still said `null`. `voice.json` `language` is never rewritten from the detection.

**App side.** `VoiceInfo.reference_language` comes from `voices.list` and is refreshed by `voice.warm` and by the end
events of jobs spoken from `reference.wav`. The Voices reference section shows it under the clip in use ("Ukrainian
speech · detected in this clip", or "not checked yet"); when it differs from the voice's `language` and that language
has no `reference_<lang>.wav`, a warning line follows ("English will carry this clip's accent. Add an English clip
under Other languages, or train the voice for a native accent."). A `reference_note` (from the answer, else from the
end event) is shown as a warning toast, joined with an `accent_note` when both come.
