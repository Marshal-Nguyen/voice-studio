# Redub (transcribe, convert and re-speak a file)

The user drops an audio or video file. It is either **converted** (the same recording, timing untouched, in a voice) or
**re-spoken** (transcribed, optionally edited by the user, then spoken again in a voice, each sentence at its original
time). The voice work is `mono 44.1 kHz`. For a video source the result can also be **a copy of the video with the new voice**
(`output: "video"`), keeping the original music and sound effects under it (`keep_background`): see
[Video output](#video-output-output-keep_background).

All Redub jobs that use the GPU take the same single slot as `tts.generate`: while one runs, `tts.generate`, another
Redub job and `train.start` answer `busy`; during a training (models `loading`) every Redub job answers `not_ready`.
`redub.cancel` works for all of them.

`recording.check`, `dataset.add` and `voices.import` accept non-WAV input (any
importable format, also video) and convert it themselves: the app never has to.

## `redub.probe`
For a silent video `duration_s` is the container's. The app uses `has_video` for the default of "Keep original timing".
A container without a duration header (some webm) is measured by
decoding it. The app plays only WAV, so `preview_path` is for
"play original" and A/B against the result. It is cached per file state and deleted at the next engine start. The call
answers directly (no job) but decodes the file, so it takes about 1 s per 10 minutes of audio.

## `redub.prepare`
Call it when the user drops a file, so the following `redub.transcribe` / `redub.dub` starts at once. A no-op when
Whisper is already loaded. With `separate` it first splits the file into voice and background and caches the stems (see
[Video output](#video-output-output-keep_background)), so a job that keeps the background does not wait for it; a
second file's prepare only adds its separation while a Whisper preload is still running. While the speech model is
still loading at engine start it waits
(up to 3 minutes) instead of competing for the GPU. A job that arrives meanwhile simply queues behind the load.
`redub.prepared` always follows a `warming:true` answer: `ok:false` also when a training took the GPU meanwhile, or
when a GPU job (`tts.generate`, `redub.render`) asked the preload to stop.

## `redub.transcribe`
- The speech is always transcribed **in its own language** (Whisper turbo; `"auto"` detects it from the first 30 s).
  When `language` is one of the 19 languages of `omniasr.LANGUAGES` and the optional `omniasr` is installed, Omnilingual
  ASR transcribes it instead (no punctuation: lines end at pauses), and the transcript's `model` is `omniasr`.
  `translate_to` takes any language the speech model speaks (Hy-MT3 translates into all of them; see
  [Speech model and languages](05-speech.md#speech-model-and-languages-omnivoice)) and is skipped when the speech already is in it.
  (Whisper `medium`'s translate mode dropped and paraphrased speech.) A `translator` that is not installed is not an
  error: the other one is used, and the transcript's `translation_model` says which one translated.
- **Speech worker.** Transcription and vocal separation run in one persistent child process of the engine
  (`speech_worker.py`, engine interpreter, JSON lines on stdin/stdout like the RVC worker), started lazily by the first
  of `redub.prepare` / `redub.transcribe` / `redub.dub`, restarted automatically (and the request retried once) when it
  dies, one op at a time (requests queue in the engine's owner task for the worker; a `redub.prepare` preload that is
  still running when a GPU job starts is asked to stop first). Models load on demand and stay warm: they are dropped after **3 minutes idle**, and the
  process exits after **10 minutes idle**. It never hogs the GPU: before speech-model / RVC work starts (`tts.generate`,
  `redub.render`, the speak stage of `redub.dub`) the engine tells it to release its GPU memory (the models are dropped
  and load again from the disk cache in a few seconds, no download), and a training stops it altogether. Each model
  (Whisper turbo with fp16 weights, about 1.6 GB; the separator, Mel-Band RoFormer, 913 MB file, bf16 where the card has it) tries the GPU first; when the card is
  out of memory the other models on it leave one by one and it is tried again, then it runs on the CPU (correct,
  slower; at most one model is then resident) (`speech_worker.place`). A transcription or separation that
  runs out of GPU memory midway continues on the CPU. The separator is dropped by `release_gpu` /
  idleness like the others. Its op: `separate_vocals {"audio":"<.npy 44.1 kHz mono float32>","out":"<.npy>",
  "allow_cuda","mps"}` (`mps`: a Mac's GPU, then its CPU) -> `{"device","seconds","elapsed_s","peak_vram_gb"}`, progress stages `load_model` then `separate`
  (per 8 s segment; segments overlap by 1 s and are cross-faded, so memory does not grow with the length; cancel is
  checked before every segment). `audio` may also be `(channels, n)` with 1 or 2 channels (stereo is separated as
  stereo, the model's native input); `out` then has the same shape, and `"background_out":"<.npy>"` also writes the
  rest (the mixture minus the vocals) there. The outputs are memory-mapped files written as `<name>.part.npy` and
  renamed when done; the reply adds `"channels"`. Language detection: `detect_language {"audio":"<.npy 16 kHz mono
  float32>","windows":[[start_s,end_s],...],"allow_cuda"}` -> `{"device","windows":[{"start","end","probs":{"<code>":
  p}}]}` (Whisper's language probabilities of each window, its 5 likeliest; progress stages `load_model` then
  `detect_language`). A `release_gpu` that arrives during a separation waits for that one
  file, except for a Redub preload's separation (request field `"tag"` in the client's background set), which it
  stops. Expect the worker at about 2-4 GB of host RAM while a model is loaded,
  about 1-1.5 GB with no model, plus a GPU context (about
  0.4 GB VRAM on CUDA) while the process lives. `allow_cuda` allows any GPU (`cuda` or `xpu` device), and `device` in
  the answers is the torch device (`cuda` also on AMD).
- **Translation.** Hy-MT3 (Tencent, Q4_K_M) in llama.cpp's `llama-server` (`translator.py`), which starts for the
  translation and stops after it, so it holds no memory between jobs: **7B** (optional, setup's default with a `cuda`,
  `rocm` or `xpu` GPU) and/or **1.8B**; with neither the call answers `not_ready`. The asked or best model runs on the
  GPU; when the card has no room for it the other one is tried, then the smallest one installed runs on the CPU.
  The **segment count, order and times never change**: segments that split one sentence (a segment that does not end
  with `. ! ? …` or another script's sentence mark, followed by the next one less than 2.5 s later; at most 4 segments
  and 320 characters) are translated **as one sentence**, and the translation is cut back into those segments in
  proportion to their source lengths, at punctuation where it is near, else at a word boundary that does not follow a
  short word (a character boundary for scripts without spaces); when it cannot be cut into enough parts, those segments
  are translated one by one. A text longer than 600 characters is translated in pieces of whole sentences and re-joined;
  a segment the model returns empty keeps its source text. Four requests run at once on the GPU, one on the CPU;
  temperature 0. Source text in Ukrainian first goes through a small glossary
  (`engine/src/mimvox_engine/glossary/uk.json`: gaming slang such as `перс`, `спавнюється`, and spoken times
  such as `чверть на десяту` -> `9:15`, `пів на восьму` -> `7:30`, which the models get wrong). Both languages are
  Whisper's codes, named to the model in English (table `TRANSLATED` in `redub/langs.py`); Bosnian, which Hy-MT3 does
  not know, is translated as Croatian, and Faroese, Hausa, Lingala, Maori, Shona and Yoruba give `bad_request`.
- Models: Whisper turbo (1.6 GB) and Hy-MT3 1.8B (1.35 GB), plus Hy-MT3 7B (5.1 GB) with a `cuda`, `rocm` or `xpu` GPU,
  are downloaded by setup; a missing Whisper checkpoint is still fetched on first use into
  `<data>/runtime/models/whisper/` (never the user's home cache), with `load_model` progress.
  A transcript is not saved by the engine: the app keeps it.
- `pct`: without translation decode 0-5, load_model 5-30, transcribe 30-100; with `translate_to` decode 0-5,
  load_model 5-25, transcribe 25-80, translate 80-100. The start of the translator is part of `translate`; a warm model skips most of
  `load_model`.
- `words` are Whisper's words with their times; `redub.render` mode `subtitles` takes them back in its `segments` and
  times each subtitle by its words, also after the text was edited
  (the words kept are matched to Whisper's; others take the time of their neighbours).

## `redub.dub` (the whole pipeline in one job)
- Decode -> transcribe in the source language -> translate every segment to `target_language` -> **speak** in that
  language (the same respeak render as `redub.render`, see below, with the translated segments at their original times)
  -> save. One job, one GPU slot for the whole run; the speech worker releases the GPU before the speak stage starts.
- A source that already is in the target
  language is not translated. The voice's RVC index rate is capped for a target the voice was not recorded in (as for
  `tts.generate`), and `reference_<target>.wav` is used when the voice has one.
- `review: true`: the job ends with `redub.transcript`; no voice
  model is needed for this and nothing is spoken. The app then calls **`redub.render`** with `mode:"respeak"`, `voice_id`,
  the (edited) segments' `{start,end,text}`, `"translated":true`, `"target_language"` and the user's sliders, exactly as
  after `redub.transcribe`. `timing`, `accent` and `output_format` are ignored by the review stop: send them with that
  `redub.render`.
- `pct` is one **monotonic** overall number across the whole pipeline. `review:false`: the stages decode, load_model,
  transcribe, translate, separate, speak, mix, save, mux share
  0-100 by weight, each only when it runs: decode 3, load_model 5, transcribe 16, translate 6, separate 7 (a kept
  background), speak 58, mix 2 (a video or a kept background), save 2,
  mux 4 (a video); audio only that is decode 0-3.3, load_model -8.9, transcribe -26.7, translate -33.3, speak -97.8,
  save -100. `review:true`: decode 0-5, load_model 5-25, transcribe 25-80, translate 80-100.
- A file without speech ends with `redub.error` `bad_request` ("No speech was found in this file.").

## `redub.render`
- `subtitles` (Subtitle video): nothing is spoken and no model is used, only
  ffmpeg: `voice_id` and the other voice, `output`, `keep_background` and `subtitles` parameters are ignored.
  `language` absent or `auto` is guessed from the text's script, else `null`; it picks the CJK font and is
  recorded. The lines become cues and
  ASS as in step 5 of [Video output](#video-output-output-keep_background), shifted by where the source's first audio
  sample sits (its start time minus the file's), and are burned in by the `video.export` code: a source with a
  picture is re-encoded with them (main picture `0:V:0` only, sound copied when the container takes its codec,
  else encoded as in `video.export`) in its own container (`mp4`, `mov`, `mkv`, `webm`; another one is written
  as `mkv`); an audio-only source, or one with `images` or a black picture, gets a 1920x1080 MP4 (a still repeated each second and at every cue change,
  H.264, its sound copied when AAC, else AAC 192 kbps), black, or with the pictures checked, spaced and
  drawn as for an audio `path` of `video.export`. No subtitle track is added. Without libass the video is
  written without text (copied as it is when the container is its own) and `subtitle_note` says why. The source's
  sound (44.1 kHz, mono or stereo as the source) is saved as the audio result in `output_format` with the video next
  to it under the same name; nothing reaches `outputs` before the video is done, so a cancel or an error leaves no
  result. `pct` shares: subtitles 3, encode 85 (it follows ffmpeg's progress), save 12.
- `result_mode: "dub"` (with `respeak`) only changes what the result's sidecar records: the finish of a reviewed
  Translate & dub is a respeak the app lists as a dub.
- `convert`: the voice's RVC model is run over the **whole source** (voice, noise and music alike) in chunks of about
  15-30 s cut at the quietest point (a pause), then joined. With `output:"video"` or `keep_background:true` it runs
  over the **separated voice** instead and the background is mixed back in (or left out), see
  [Video output](#video-output-output-keep_background); without the music-removal model it falls back to the whole
  track and `background_note` says so. The result
  has exactly the source's length, so the original timing is kept. Silent stretches are copied. The voice must be
  trained. `expressiveness` and `segments` are ignored.
- `respeak`: `text` is whitespace-normalised, an emptied segment
  stays silent, unsorted input is sorted by `start`. Each segment is spoken with the normal speech
  pipeline (OmniVoice, then RVC when the voice is trained and `voice_match > 0`; an untrained voice answers zero-shot
  output) and placed on a silent track of the source duration (it grows when the speech runs past the end). How the
  clips are timed is `timing`: `keep` (default) or `natural`; another value is `bad_request`. `convert` ignores it.
  The user's `speed` is the pace in both: `duration_factor` `1 / speed` is the length the user wants relative to the
  natural speech.
  **`timing: "keep"`** fits every clip into the original timing. A clip's room is the time from its start to the next
  segment's start minus a 0.12 s gap (the last segment's room ends at the source end), so its own slot plus the silence
  after it. Fitting, gentle first and hard last:
  1. the speech length factor (`duration_factor`) is planned from the clip's estimated natural length (the estimate
     calibrates itself from the clips already spoken), at the user's pace: a clip shorter than its segment
     (`end - start`) is slowed toward that length (up to 1.25 x the user's pace); a longer one that fits the room keeps
     the user's pace and runs into the following silence; otherwise the speech model speaks faster, but **never below
     a factor of 0.85** (`render.FIT_FLOOR`; below about 0.8 OmniVoice drops short words and the ends of phrases, see
     docs/performance.md, "Redub pace"). When the user's own pace is already faster than that (`speed` above 1.18),
     fitting adds nothing: the factor stays at `1 / speed`. The combined factor stays within 0.65-1.4;
  2. if the clip is still longer than the room, it is time-stretched with ffmpeg (pitch kept; the `rubberband` filter
     when the ffmpeg build has it, else `atempo`) by at most 1.15x. Without either filter there is no stretch;
  3. if it is still longer, it overruns. Two clips never overlap: a clip that would start before the previous one ended
     is pushed later (`pushed`), and the next room shrinks accordingly. The output is longer than the source only when
     the last clip overruns the end.
  **`timing: "natural"`** speaks every clip at the user's pace (`1 / speed`, no slot fitting, no stretch) and places it
  at its segment's `start`, or, when the previous clip is still speaking then, right after it with the original pause
  between the two segments (at most 0.5 s): the original gaps are kept where the speech fits, nothing is cut or
  squeezed, and the result can be longer than the source (`drift_s`).
  Leading/trailing silence of each clip is trimmed, so speech starts at the segment's `start` (or where it was pushed).
  This is also how translated text fits (English is often shorter or longer than the original); speech is never cut and
  clips never overlap.
  With `output:"video"` the timing is always `keep` (`timing:"natural"` is overridden, `timing_forced:true`): a
  natural-pace voice drifts away from the picture and from the kept background. For an audio-only result of a video,
  `keep` is what keeps the speech in sync when the user lays it back over the picture.
- **Language guard.** The guard accepts every language the speech model speaks (see
  [Speech model and languages](05-speech.md#speech-model-and-languages-omnivoice); the message lists them). `language` is the transcript's language and
  `translated: true` says the segment texts are translations into `target_language` (default `"en"`; what
  `redub.transcribe` with `translate_to` and `redub.dub` with `review:true` return; they are then spoken in
  `target_language` whatever `language` says). With `translated` false/absent and a `language` outside that list the call
  answers `bad_request` ("The voice cannot speak ... yet ... Translate the text first"); an absent `language` is guessed
  from the script (Cyrillic with
  і/ї/є/ґ is Ukrainian, other Cyrillic Russian, Latin text English). A supported `language` (Ukrainian included) is
  spoken in that language.
- `expressiveness`, `quality` and `speed` apply to `respeak` only; `convert` keeps the original pace.
- `pct` is overall and monotonic; shares by weight: decode 3, separate 7 (when the stems are needed), convert/speak 80,
  mix 2 (when mixing), save 2, mux 4 (a video); audio only that is decode 0-3.5, convert/speak 3.5-97.6, save
  97.6-100.
- The result is one file
  `<data>/outputs/redub_<YYYYMMDD_HHMMSS>.<ext>` in `output_format` (44.1 kHz, mono, or stereo when a
  stereo background is kept; `_2`, `_3` on a clash), and for a video output the video next to it,
  plus a playback WAV for other formats, see [Saved results](06-results.md#saved-results-output_format). The job slot is free again
  when the end event arrives.
- Typical flows: `redub.probe` (show duration) + `redub.prepare` (on drop) ->
  1. **couple of clicks**: `redub.dub` (`review:false`) -> `redub.done`;
  2. **with review**: `redub.dub` (`review:true`) or `redub.transcribe` (`translate_to`) -> `redub.transcript` -> the user
     edits the translation -> `redub.render` (`mode:"respeak"`, `translated:true`, `target_language`);
  3. same-language re-speak: `redub.transcribe` -> edit -> `redub.render` (`mode:"respeak"`, `language` from the transcript;
     any language the speech model speaks);
  4. `redub.render` with `mode: "convert"` straight away;
  5. video with subtitles: `redub.transcribe` -> edit -> `redub.render` (`mode:"subtitles"`, `language` from the
     transcript; the app's "Pictures: Black / Photos" choice as `images` (over a video too, in place of its picture)
     and "Fade in and between photos" as `transitions` (for a video "Video / Black / Photos", Black sent as `picture:"black"`); the file, the edited transcript and the photos are kept in
     `<data>/redub-session.json` and come back after a restart, cleared when another file is chosen).
- **App side.** Translate & dub has "From" (Auto-detect or a language) and "To" (default English) language pickers with
  the engine's `languages`; Re-speak has "Spoken language" and "Translate the transcript" with "To". With both
  translators installed (`hello` `translators`) Translate & dub also offers "Translation quality: Better (7B) /
  Faster (1.8B)", sent as `translator` with `redub.dub` and with a translating `redub.transcribe` (without the choice the
  app sends `null`). Both Translate & dub and Re-speak have "Keep original timing" (sent as `timing`: `keep` when ticked,
  `natural` when not), with the hint "Fits each phrase into the original timing; may speed up speech." or "Natural
  pace; the result can be longer." (for a video it adds that the result is audio only and stays in sync, or drifts
  out of sync). It is ticked by default for a video (`redub.probe` `has_video`; by the file extension until the probe
  answers; with no file yet) and unticked for an audio file; once the user changes it, the choice is remembered per
  kind of file in `settings.json` (`redub_timing`: `{"audio":"keep|natural","video":"keep|natural"}`, only the kinds
  the user set). The choices are remembered in `settings.json` (`redub_language`, `redub_target`, `redub_translator`). Badges read "Ukrainian · from English"; a render of a
  translated text sends `translated:true` and `target_language`, a same-language one `language`.
  For a video source (`has_video`, else the extension) all three modes show **"Output: Video with new voice / Audio
  only"** (default video; `redub_output: "video"|"audio"`) and **"Keep background music and sounds"** (default on;
  `redub_keep_background`), sent as `output` and `keep_background` with `redub.dub` / `redub.render` (an audio source
  sends `output:"audio"`, `keep_background:false`); `redub.prepare` gets `separate:true` when the job will need the
  stems. With the video output Translate & dub and Re-speak also show **"Subtitles in <language>"** (default off;
  `redub_subtitles`) with **Bottom / Top** beside it once ticked (`redub_subtitle_position: "bottom"|"top"`), sent as
  `subtitles` and `subtitle_position`; a `subtitle_note` is shown as a warning toast. With the video output "Keep
  original timing" is shown ticked and locked ("A video result always keeps the
  original timing ..."). The Done card and the history rows play the audio result (`path_play`) with the player,
  the player bar shows `video_path`'s picture in step with the audio, "Show in folder" selects the video (the audio sits next to it
  under the same name), "Export as..." converts the audio; a history row of a video result has a "Video" badge. A
  `background_note` is shown as a warning toast.

## Video output (`output`, `keep_background`)

`redub.dub` and `redub.render` can write a video and keep the original background (any source, a podcast with a music
bed too). The pipeline:

1. **Separate** the source's first audio track (decoded at 44.1 kHz, stereo kept, more channels mixed down to two)
   with Mel-Band RoFormer in the speech worker (`separate_vocals` with `background_out`) into the **vocals** and the
   **background** = the mixture minus the vocals. Once per file: the stems are cached in `<data>/tmp/redub_sep_<key>/` (key = path, mtime and
   size; only the latest file is kept; tmp is wiped at engine start), and `redub.prepare` usually made them already.
   A job joins a preload in flight; a preload is stopped by another GPU job, and a job that was waiting for it runs it
   itself. Needed for `keep_background`, and for `convert` with a video output (RVC over the voice alone). Without
   the model (or when it fails) the job goes on without the background and says so in `background_note`.
   Transcription keeps using the original mix: Whisper turbo made no fewer errors on the vocals stem, even with the
   music 10 dB louder than the voice (measured, see docs/usage.md).
2. **Voice**: the re-spoken / dubbed track (timing `keep`) or, for `convert`, RVC over the vocals stem.
3. **Mix** (`dubmix.py`, numpy): the new voice is set to the integrated loudness (BS.1770-4, gated) of the original
   vocals stem, so the original voice-to-background balance is kept (at most +/-24 dB). The original counts as ducked
   when its background is at least 3 dB quieter (median) while the original voice speaks than in its pauses; then
   the background is lowered by that much (at most 10 dB, 0.1 s attack, 0.4 s release) where the new voice speaks and
   the original did not (where both speak the ducking is already in the stem); otherwise it is left alone. A
   look-ahead limiter (50 ms ramps, one gain for both channels) keeps the peaks under -1 dBFS. Without
   `keep_background` the voice is alone (mono), at the original vocals' loudness when the stems exist.
   Non-speech vocals of the original (laughs, singing, shouts) are in the vocals stem and are therefore lost with the
   original voice; the background keeps the music and effects only.
4. **Save** the mix as the audio result in `output_format` (`path`, `path_play`: the audio plays in the app) and, for
   `output:"video"`, **mux** it with ffmpeg into `<data>/outputs/redub_<same stamp>.<ext>` in the source's container
   (mp4 / m4v / mov: AAC 192 kbps; mkv: Opus 160 kbps, else AAC; webm: Opus 160 kbps, else Vorbis q6; avi: MP3
   192 kbps, else AAC; another container is written as mkv; always 48 kHz): every video stream is **copied**
   (`-c copy`, never re-encoded), subtitles, attachments, chapters and the global metadata are kept (when the
   container refuses one of them, the picture alone is tried), the original audio tracks are replaced by the one new
   track (tagged with the spoken language, ISO 639-2, default), offset by the original audio's start time, and
   mp4 / mov get `+faststart`.
5. **Subtitles** (`subtitles:true`). The lines are the text that was spoken (the translation in `redub.dub` and a
   reviewed dub, the edited text in `respeak`), each at the time its clip **landed** in the new track (a clip
   pushed later by a longer one before it is subtitled where it is heard), shifted like the audio track. Lines are
   joined into continuous text until a pause of 1.5 s, then cut into cues: one per sentence, a longer sentence at its
   clause punctuation (`, ; :`, CJK `，、；：`), a clause still too long into even pieces of words (characters in
   Chinese and Japanese) that do not end on a short word; at most two lines of about 42 characters (16 CJK) each. A
   cue's words are timed by Whisper's word times when the segments carry `words`, else by character count within
   their line. The track (SRT, ASS in MKV) has these cues; the burned picture rolls them up as YouTube captions do:
   each word appears at its time, a full line moves up, at most two lines show, a pause under 3 s keeps them, on a
   half-transparent rounded dark box per line. Cues never overlap, and one shorter than 0.8 s stays up
   to 0.8 s when the next cue starts later. They are written as UTF-8 ASS (`PlayResX`/`PlayResY` = the picture's size
   after rotation, white text, dark outline and a soft half-transparent shadow, font size 5.5 % of the height (of
   0.65 x the width for a portrait picture), `Alignment` 2 bottom or 8 top; font: Arial on Windows, Helvetica Neue
   on macOS, Noto Sans on Linux, and for Chinese, Japanese and Korean the system CJK font (Microsoft YaHei / Yu
   Gothic / Malgun Gothic, PingFang / Hiragino Sans / Apple SD Gothic Neo, Noto Sans CJK); libass takes a glyph a
   font lacks from another system font) and **burned** into the picture with ffmpeg's `subtitles` filter on the
   main picture (`0:V:0`; other video streams are dropped, the source is decoded with `-hwaccel auto`), which
   re-encodes it: for an H.264 container (mp4, m4v, mov, mkv, avi) the hardware H.264 encoder found as in
   [`video.export`](06-results.md#videoexport) at quality 19 (NVENC gains nothing below it), else libx264 CRF 18 `veryfast` yuv420p, else libopenh264, else mpeg4 (mkv also
   VP9; webm: libvpx-vp9 CRF 24, else libvpx), the first that works. The same cues are also added as a **subtitle track** tagged with the language: `ass` in mkv, `webvtt` in
   webm, and `mov_text` in mp4 / mov only when the text is not burned (mp4 always shows its only subtitle track,
   which would draw the text twice); avi takes none. A track next to burned text is not `default`; without burned
   text it is. When the ffmpeg build has no `subtitles` filter (no libass) or no encoder for the container, or every
   encoder fails, the picture is copied as without subtitles, the track alone carries them and `subtitle_note`
   says why. Burning takes time: a 60 s 1080p30 H.264 video took 15.8 s with libx264 on 16 threads (0.6 s copied).
   The `mux` stage weighs 12 instead of 4 in `pct`. `convert` has no text: `subtitle_lines` 0 and a note.

Measured (RTX 4070, `let-me-solo-it-tour-4k.mp4`: 1:59, H.264 3840x2160 12.8 Mb/s, AAC stereo 48 kHz, English voice
over quiet music): separation about 4 s of GPU time for the whole 1:59 (1.5 s for a 45 s cut; 1.4 GB peak VRAM;
0 when the preload had finished), on the CPU 99 s for 45 s;
mix 0.6 s, save (MP3) 1.5 s, mux 1.7 s for the 196 MB file. The video stream of the result is bit-identical to the
source's (same MD5, 3582 frames, 12.84 Mb/s). Voice left in the background (a second separation pass over it):
-65.6 LUFS, about 49 dB under the original voice (-16.1 LUFS); background -36.6 LUFS. No ducking was found in that
video (none applied).
