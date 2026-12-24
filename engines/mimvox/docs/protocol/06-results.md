# Results and export

## Saved results (`output_format`)

`tts.generate`, `redub.dub` and `redub.render` save each finished result as **one file** in `<data>/outputs`:
`<YYYYMMDD_HHMMSS>.<ext>` (Speak) or `redub_<YYYYMMDD_HHMMSS>.<ext>` (Redub), `<ext>` being the request's
`output_format` (`wav` default, `mp3`, `flac`, `ogg`, `opus`, `m4a`, `aiff`; `aif`/`oga`/`wave` aliases as in
`audio.export`). A name already taken in `outputs` with that extension, or by a playback WAV, gets `_2`, `_3`, ....
- `wav` is written directly (16-bit PCM, 44.1 kHz mono). Every other format is encoded from a 16-bit 44.1 kHz playback WAV
  written first to `<data>/tmp/play/<same name>.wav`, with the `audio.export` encoders at quality `high` (MP3 320 kbps,
  Ogg Vorbis q7, Opus 128 kbps at 48 kHz, AAC 256 kbps; FLAC/AIFF lossless); without ffmpeg libsndfile writes wav, mp3,
  flac, ogg and aiff. MP3 cannot store RVC's 40 kHz: the track is always 44.1 kHz by then.
- The playback WAV in `tmp/play` is deleted at the next engine start. Should the encoder fail after the audio was made,
  the result is kept as `<name>.wav` in outputs (`"format":"wav"`, logged) rather than lost. The format is checked when
  the job starts.
- **App side:** the Results headers of Speak and Redub have a "Save as WAV" chip (one setting for both, `output_format`
  in `settings.json`, default `wav`); it lists the formats of `formats.list` `export`. The app plays `path_play`, and
  "Show in folder", "Open file" and "Export as..." use `path` (an export encodes from `path_play` while it exists).
  Fields `path_wav` / `path_mp3` of earlier versions are gone.
- **Sidecar.** Next to every saved result the engine writes `<same stem>.result.json` (atomically: a temporary file,
  then a rename; a failure is logged and the result kept), so the result comes back after a restart (`outputs.list`):
  `{"version":1,"created":<unix s>,"kind":"speak|redub","voice_id","voice_name","language","accent","duration_s",
  "elapsed_s","format","path","video_path","ai_generated","licence"}` (`ai_generated` is `false` for a subtitles result of sound that is not generated speech;
  `licence` is the licence the result was made under, `"MVX-0427193"`, or `null` in Personal mode and for a
  sidecar written before the field existed. A subtitles result of the user's own sound is `ai_generated:false`; one
  of generated speech takes `ai_generated:true` and the `licence` of its source)
  plus, for Speak, `"text"` (the whole text), and for Redub `"mode"`
  (`dub` | `convert` | `respeak` | `subtitles`; a `redub.render` with `"result_mode":"dub"` records `dub`),
  `"source_name"` (the source file's name), `"to"` (the language spoken: a dub's target, a respeak's text language)
  and `"language"` (a dub: the detected source language; a respeak or subtitles: the text language; a convert:
  `null`). A subtitles result has no voice: no `voice_id`, `voice_name`, `accent` or `to`. Speak, dub, respeak
  and subtitles results also record `"segments":[{"start","end","text"}, ...]`: where each spoken piece sits in the
  saved file, in seconds rounded to 3 decimals (Speak: each synthesized segment, the pause after it excluded; dub /
  respeak: each clip as placed in the final track, its spoken text; subtitles: the lines given, at their times in the
  source). A convert has no text and no `segments`, nor has a sidecar written
  before the field existed. `outputs.list` does not return them. `path` / `video_path` are the
  absolute paths at save time; `outputs.list` uses the files found next to the sidecar, so a moved data folder still
  works. `outputs.delete` deletes the sidecar with its result.
- **Pre-buffer rule (client).** Chunk 0 is played as soon as it arrives and later chunks are queued gaplessly behind
  it; the segment growth schedule keeps `rtf` of the later chunks near 1 (measured 1.05-1.4). A client that wants to
  avoid underruns on slower hardware estimates the total speech `S = duration_s(chunk 0) * sum(segment_chars) /
  segment_chars[0]` and holds chunk 0 back for `max(0, rtf * (S - duration_s(chunk 0)) - S)` seconds, taking `rtf`
  from chunk 0 (a first estimate) and refining it with each new chunk. With `rtf <= 1` this is 0: start at once.

## Watermark and AI-generated tag

Generated speech always carries a mark in the sound, very small changes in loudness, and the metadata comment
`AI-generated with Mimvox`; no setting or parameter turns them off.
- **What the mark is.** Narrow bands of the sound (300 Hz to about 7 kHz) get up to 0.5 dB louder or quieter in a pattern
  that repeats about every 2 seconds and carries a number: the licence number, or 0 for "Mimvox, no licence". It only
  scales what is there, so pauses stay silent.
- **Watermark.** The engine marks each segment's final speech, after RVC or the zero-shot converter, before it is
  joined, mixed or saved: every `tts.generate` segment (so every `tts.chunk` and result, the API's and MCP's too), every
  book segment, every `redub.dub` / `redub.render` respeak clip and converted chunk (not the quiet chunks a convert
  copies from the source, not the source's background or kept sound), and both files of a `voices.design` take. The
  pauses a book or a dub inserts are not marked. The mark comes after every change of speed, which can make
  it unreadable. Chatterbox's speech carries Resemble AI's Perth watermark as well, from the model itself; a converter's
  output does not. Clips under 0.1 s are only tagged. Not marked: recordings, imports, references, previews, warm-ups,
  music-removal stems, subtitles results.
  Marking runs in the engine, on the processor. Speech that cannot be marked is not kept: the generation fails with
  `internal`; a full disk or a file the system refuses to write gives its own error instead, with the app's sentence for
  it.
- **Tag.** The comment is `AI-generated with Mimvox` in Personal mode and `AI-generated with Mimvox, licence
  MVX-0427193` under a licence. It is written into the results (`tts.chunk` files, saved Speak and Redub results and
  their playback WAVs, book chapters and the M4B, design takes) and into the videos `redub.dub` / `redub.render` mux.
  `audio.export` and `video.export` keep it when their source is generated speech: a file that carries the comment,
  or a result whose sidecar says `"ai_generated":true`. A file keeps the licence it was made under, whatever mode the
  engine is in when it is exported, converted or muxed: the file's own comment wins, the sidecar's `licence` counts
  when the file has none. Sound joined from several files (`video.export` with parts, the book's M4B) names the licences
  of its generated parts: `AI-generated with Mimvox, licences MVX-0000011, MVX-0427193` for more than one, and
  `licence` in the sidecar is then `"MVX-0000011, MVX-0427193"`. Such work is licensed. It is tagged as Personal only when
  a generated part was made without a licence. Mimvox 0.12 and older reads a tag with several licences as Personal.
  The tag is always rebuilt from the licence numbers, never copied as text. A book chapter takes the licences its
  segments were made under, and the M4B those of its chapters. `redub.render` with `mode:"subtitles"` keeps the tag and
  licence of a generated source, in the audio, the playback WAV and the video.

## `watermark.read` (whose licence made a file)
Listens for the mark in any audio or video, in both modes. One file at a time, beside speaking; `watermark.cancel` stops
it at once. What an answer means:

| `found` | `readable` | `licence` | `marks` | Meaning |
| --- | --- | --- | --- | --- |
| `true` | `true` | `"MVX-0427193"` | that licence only | the mark at `marks` names this licence, which is evidence, not proof; other parts may be unread or made by others |
| `true` | `true` | `null` | `null` only | the mark names no licence |
| `true` | `true` | `null` | different ones | a join: each part of `marks` is its own answer, none speaks for the file |
| `true` | `false` | `null` | empty | only the file's tag says Mimvox |
| `false` | `false` | `null` | empty | no sign of Mimvox, which does not prove that it was not used |

- **`tag`** is the licence the file's comment names, or several: `"MVX-0000011, MVX-0427193"`. Anybody can write or
  remove a comment, so `found` through the tag alone (`readable` false) proves nothing: it never fills `licence`.
- The file is opened inside the job, so one that cannot be read ends it with `watermark.error`. `seconds` is what was
  decoded: a file's header may give a wrong length or none. With none, `progress` is an estimate.
- The file is read in stretches of about two minutes, so a book of 20 hours needs no more memory than a short file. The
  mark is judged over 17, 29 and 58 seconds. Of marked parts inside 10 minutes of other speech, 14 in 20 were found at
  20 seconds and 56 of 60 at 40. `start` and `end` are mostly right to 6 seconds (the furthest measured was 12), and
  pauses of up to a minute without a mark do not split a part.
- A number is given only when it fits the sound far better than chance and than any other number, and fits all of the
  window alike: speech of several licences can fit a number that is none of theirs. Speech without a mark gets none, nor
  does music whose beat repeats with the mark.
- A number is evidence, not proof. Several marks laid over each other, or cuts between several licences that all
  fall on the mark's own grid, can still give a number that is none of theirs.
- Only when nothing is found at the file's own speed, a minute at its start, its middle and its end is tried at 0.9 to
  1.1 of it, with and without a change of pitch. A sped-up part elsewhere in a long file is missed, and so is one in a
  file where another mark was read.

## `outputs.list` (the saved results, after a restart too)
- `books/` and other folders in `<data>/outputs` are skipped.
- One entry per result: the files with one stem are one entry (`redub_<stamp>.mp3` + `redub_<stamp>.mp4` + its
  sidecar).
- A result saved before sidecars (`legacy: true`) is recognised by its name only: `<YYYYMMDD_HHMMSS>[_N]` is Speak,
  `redub_<YYYYMMDD_HHMMSS>[_N]` is Redub. Any other audio or video file without a sidecar was put there from outside
  and is listed the same way with `external: true` (`legacy` true too): audio as `speak`, a video without audio of the
  same stem as `redub`; `<stem>_export.<ext>` next to a result `<stem>` is an export of it (`audio.export`'s default
  name) and is skipped. The app's refresh button asks again, so files added or removed on disk show at once. Such an
  entry gets `name`, `created` (the file's mtime), `duration_s` (read from the file:
  libsndfile, else ffprobe; cached for the session by path, mtime and size) and `format`; `elapsed_s` and the sidecar
  fields are `null` / absent. A sidecar whose files are gone is skipped.
- `licence` and `ai_generated` come from the sidecar; no file is opened for them. A row with `ai_generated` true and no
  `licence` is a Personal result, which [Commercial mode](01-messages.md#commercial-mode) does not export; with `false`
  (subtitles on the user's own sound) it does. Without a sidecar `licence` is `null`; `ai_generated` is `true` for a
  result known by its name, else `null`. The export reads the file's own tag first, so a tag can still decide otherwise.
- For a `null` `path_play` ask `outputs.play`.
- **App side:** once the engine is ready Speak and Redub each ask for their kind (`limit` 50) and fill their Results
  panels; results finished this session go on top. "Show older" at the bottom (shown while `more`) asks with
  `before`. A legacy entry shows its file name as the title (and, on Redub, "Redubbed" for its unknown mode). After an
  engine restart the list is asked again and merged by file name.

## `outputs.play` (a WAV to play a saved result)
- The decoded copy keeps the file's channels and is made once, in `<data>/tmp/play/<stem>.wav` (tmp is emptied at every
  engine start). A video path plays its first audio track. `path` is resolved through symlinks before it is checked.
- **App side:** the play button of a take and Redub's "Result" ask for it when their play path is not a WAV on disk
  (a result from an earlier session, or after an engine restart), then play the answer and keep it for the card.

## `outputs.delete` (delete a saved result)
- Every path is resolved first (symlinks and `..` included) and checked before anything is removed, so one path outside
  the two folders deletes nothing. A Redub of a video saves `redub_<stamp>.<audio ext>` and `redub_<stamp>.<video ext>`
  side by side: they go together, with the sidecar. A file held open by another program on Windows is `internal`.
- **App side:** the trash button on a Speak take card and on a Redub Results row asks "Delete this result?" inline,
  stops the result if it is playing, sends this request and drops the entry from the list when the answer arrives (an
  error leaves it and shows a toast).

## Audio formats (import and export)

One shared layer (`engine/src/mimvox_engine/media.py`) reads every audio input of the engine (`recording.check`,
`dataset.add`, `voices.import`, `redub.*`) and writes every export. WAV, FLAC and AIFF are read natively; everything else
(and anything the native reader refuses) is decoded by **ffmpeg** to mono float samples (the first audio track; video
files give their audio). A file without an audio track is `bad_request` ("This file has no audio track."), an unreadable
file `bad_request`, a missing file `not_found`.

**ffmpeg location**: when the `MIMVOX_FFMPEG` environment variable is set (a folder or the ffmpeg file), ffmpeg and
ffprobe are looked for in that folder only, and the app and `mimvox-server` do not start when it holds no ffmpeg.
Otherwise the first hit wins: the Applio runtime root (`paths.applio` in runtime.toml: on Windows Applio's
prerequisites put `ffmpeg.exe` and `ffprobe.exe` there), the portable build in `<runtime>/ffmpeg`, then `PATH`, then on a Mac
Homebrew's folders, which an app opened from Finder does not have on `PATH`. On **Linux** `setup.sh` installs the system `ffmpeg` package (it is in the package set, which also
provides `ffprobe`); on **macOS** setup takes ffmpeg from Homebrew when Homebrew is there,
else puts a portable build in `<runtime>/ffmpeg`. Setup's quick check verifies both executables and that `whisper` imports. Without ffmpeg only WAV, FLAC,
OGG and AIFF can be read, and `audio.export` falls back to libsndfile (wav, mp3, flac, ogg, aiff, no quality control);
anything needing ffmpeg answers `not_ready`.

### `formats.list`
The lists reflect what the found ffmpeg can demux/decode (`import`) and encode (`export`). The engine ignores the
extension when decoding: it probes the content. `export_video` has the containers this ffmpeg has a picture and a sound
encoder for (H.264 and AAC for mp4 / mkv / mov, VP9 or VP8 and Opus or Vorbis for webm); it is empty without ffmpeg.

### `audio.export`
- `quality` only matters for lossy formats:

  | format | codec | high / standard / small |
  | --- | --- | --- |
  | `wav` | PCM 16-bit, 44.1 kHz | (lossless, no quality) |
  | `flac` | FLAC 16-bit, source rate | (lossless, no quality) |
  | `aiff` | PCM 16-bit big-endian, 44.1 kHz | (lossless, no quality) |
  | `mp3` | LAME, 44.1 kHz | 320 / 192 / 128 kbps |
  | `ogg` | Vorbis, source rate | quality 7 / 5 / 3 (about 224 / 160 / 112 kbps) |
  | `opus` (`.opus`, Ogg container) | Opus, 48 kHz | 128 / 96 / 64 kbps |
  | `m4a` | AAC-LC in MP4, 44.1 kHz | 256 / 192 / 128 kbps |

- An existing `dest` is replaced (written to a temporary file first).
  The file is mono or stereo as the source is; tags/cover art are dropped, except the `AI-generated with Mimvox` comment
  of generated speech (see [Watermark and AI-generated tag](#watermark-and-ai-generated-tag)).

### `video.export`
- An existing `dest` is replaced (written to `<dest>.part-<pid>.<format>` first); a failed or cancelled export leaves
  no new file there. One export runs at a time.
- **`parts`**: sound files
  only (a part with a picture is `bad_request`), their sound joined in order into one track: each resampled to 48 kHz
  (stereo when any part is stereo, else mono) and padded or cut to its probed length, so part k starts exactly at the
  sum of the lengths before it; the joined sound is always encoded. A part's `image` is shown from the part's start
  until the next picture starts. `images` may be given too: their pictures (evenly spaced over the whole video, or
  from their `start`s, which then need not begin at 0) are merged with the parts' by time; at the same start the
  part's picture wins, and the video is black before the first picture.
- **Audio `path`**: a 1920x1080 picture over the sound. `images` empty or absent: black. Otherwise each picture fills
  its time: none with `start`: evenly spaced (10 pictures in 60 s: one every 6 s); every one with `start` (seconds,
  the first 0, ascending, each before the end): from its start to the next one's. A picture is drawn once, before
  encoding: itself stretched to fill the frame and blurred as the background, and on top at its own aspect ratio,
  fitted inside the frame and centred. `transitions: true` (with pictures; not a boolean: `bad_request`): the first
  picture fades in from black and each picture into the next over 0.6 s (shorter when a picture shows for less),
  eased, in 25 fps steps drawn as stills. The video has a frame where the picture or a subtitle changes, at each fade
  step, and at least one a second (variable frame rate), so only those frames are encoded: the hardware H.264 encoder (below), else
  libx264 `veryfast` CRF 20 `stillimage` (else libopenh264, else mpeg4) for mp4 / mkv / mov, libvpx-vp9 `realtime`
  `cpu-used` 8 CRF 32 (else libvpx) for webm. When an encoder fails, the video is encoded again with the next one.
  Sound: AAC 192 kbps (mp4 / mkv / mov) or Opus 160 kbps (webm, else Vorbis q6) at 48 kHz, copied when a single
  result is already AAC (Opus for webm). The video lasts as long as the sound. Measured (16 threads): 10 min of speech
  with two pictures and 150 subtitles: 2.9 s to mp4, 3.1 s to webm; 2.4 s to mp4 without subtitles. 60 min in 10 MP3
  parts, each with its 3000x2000 picture and 100 segments (2000 cues): 15.2 s to mp4 with h264_nvenc (RTX 4070),
  18.2 s with libx264, 20.7 s to webm; encoding the hour's AAC alone takes 12 s of it. On 4 cores with a Vega iGPU:
  51 s with h264_vaapi, 77 s with libx264.
- **Hardware H.264**: the first of `h264_nvenc` (`-preset p4 -rc vbr -cq 23 -b:v 0`), `h264_qsv`
  (`-global_quality 23`), `h264_amf` (Windows, CQP 23), `h264_videotoolbox` (macOS, `-q:v 65`), `h264_vaapi` (Linux
  with `/dev/dri/renderD128`, CQP 23, frames uploaded with `hwupload`) that this ffmpeg has and that encodes a
  1-second 256x144 test (ffmpeg lists encoders the machine has no device for). Probed once per engine process and
  logged; none works: libx264. Quality 23 matched libx264 CRF 20 (SSIM 0.963 on noisy 1080p with NVENC). Redub's
  burned subtitles and its Subtitle video mode use the same encoder. A video source that is re-encoded is decoded with
  `-hwaccel auto` (the frames come back to memory, so the filters work; without a usable device ffmpeg decodes in
  software).
- **Video `path`** (`images` are ignored): the same container as `dest` and no subtitles: a plain file copy
  (`copied:true`). Another container: the picture and the first audio track are remuxed (`-c copy`) when the
  container takes their codecs, else re-encoded (H.264 / AAC for mp4 / mkv / mov, VP9 / Opus for webm, as above
  without `stillimage`). With subtitles the picture is always re-encoded with them drawn in.
- **Subtitles** (`subtitles` null: none). Drawn into the picture at the bottom or the top, as Redub draws them
  (cues of at most two lines, ASS through ffmpeg's `subtitles` filter, see
  [Video output](08-redub.md#video-output-output-keep_background) step 5). The text and its timings (seconds of the file or of
  the part) come from, the first that is given:
  1. `segments` (lines outside the file are cut or dropped): `source` `"given"`;
  2. `segments_path`: a book's segment file (`<data>/books/<id>/segments/<NNN>.json`) or any JSON object with
     `"segments":[{"start","end","text"}]`, such as a `.result.json` (`not_found` when missing, `bad_request`
     without a `segments` list): `source` `"recorded"`;
  3. the result's sidecar (`<name>.result.json` next to the file) or the file `sidecar` names (a Design take's
     `take.json`): its `"segments"` when it has them: `source` `"recorded"`;
  4. else its `"text"`, split into sentences (at `. ! ? …` and the CJK stops, and at line ends) and laid over the
     speech found in the sound (frames of 20 ms within 30 dB of the loud part, pauses under 0.3 s bridged): each
     sentence gets its share of the speech by character count, and a break between sentences moves to a pause
     within half a sentence of it: `source` `"estimated"` (instant, no transcription);
  5. no text (a Redub result from before the text was kept): no subtitles, and `subtitle_note` says why.

  Each part's lines are moved by its start; `source` is `estimated` when any part's lines were estimated, else
  `recorded` when any came from a file, else `given`, and `subtitle_note` names the parts without lines. An ffmpeg
  without libass draws none either, with a `subtitle_note`. The font follows the sidecar's `language`, else the
  language guessed from the text's script.
- `video.progress` comes about once a second: `prepare` (text, timings and pictures) 0-10, `encode` 10-100.

### `subtitles.export` (a subtitle file)
- The alternative to burning the lines into a video: SubRip (`srt`), WebVTT (`vtt`) or SubViewer (`sbv`, YouTube's
  own). An existing `dest` is replaced (written to `<dest>.part-<pid>` first). UTF-8 without a BOM.
- The lines come from the same places as the subtitles of [`video.export`](#videoexport); with Whisper's `words` cues
  are timed by the words. An `estimated` result is decoded, so it needs ffmpeg for a file soundfile cannot read.
- Cues as burned subtitles have them ([Video output](08-redub.md#video-output-output-keep_background) step 5): a sentence per
  cue, a long one split at its clauses, at most two lines of 42 characters, never overlapping. Times in
  milliseconds (`00:00:01,500` in SRT, `00:00:01.500` in WebVTT, `0:00:01.500` in SBV), hours past 99 as they are.
  WebVTT text has `&`, `<` and `>` escaped; SRT and SBV have no escapes (an SRT backslash is followed by a zero-width
  space, so players do not read `\N` or `{\...}` as tags). Runs of whitespace become one space.
