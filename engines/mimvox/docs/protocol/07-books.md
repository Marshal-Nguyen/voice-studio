# Audiobooks (`text.import`, `book.*`)

Speak has two modes: **Text** ([`tts.generate`](05-speech.md#ttsgenerate)) and **Book**, which reads a whole document in the active voice
with the same settings and writes one file per chapter. A book is one engine job that can be paused, resumed (also
after the app or the engine closed in the middle) and cancelled. The engine owns the book's state on disk; the app
only shows it.

## `text.import` (read a document)
- Formats (by extension): `.txt` (any encoding: a BOM, else strict UTF-8, else BOM-less UTF-16, else cp1251 or cp1252
  by which gives plausible letters; `encoding` names the one used), `.md`/`.markdown`, `.html`/`.htm`/`.xhtml`,
  `.epub`, `.docx`, `.odt`, `.rtf`, `.fb2` (and `.fb2.zip`), `.pdf` (the text layer only), `.srt`, `.vtt`. Read with the
  standard library (zipfile + ElementTree for EPUB, DOCX, ODT and FB2; html.parser; a small RTF reader of its own) and
  `pypdf` for PDF (installed by setup; missing -> `not_ready`). Not read aloud: Markdown code blocks, footnotes and
  note references, page numbers, picture captions, subtitle sound tags such as `[MUSIC]`, tables of contents.
- Chapters come from the format's structure: the EPUB navigation (`nav.xhtml`, else `toc.ncx`) mapped onto the spine,
  headings in Markdown / HTML / DOCX / ODT, nested FB2 sections, the PDF outline, and in plain text lines such as
  `Chapter 1`, `CHAPTER IV`, `Розділ 1`, `Глава 3`, `Part Two`, `Prologue` (at least two of them). Text before the first
  heading becomes its own chapter when it has at least 150 words; a title page is dropped. One chapter when nothing is
  found.
- `language` with `"auto"`: detected the same way among a wider set: Ukrainian, Russian, Belarusian and Bulgarian
  for Cyrillic (ї є ґ, ы э ё, ў and ъ tell them apart), and English, German, French, Spanish, Italian, Portuguese,
  Polish, Czech, Dutch and Romanian for Latin script.
- `parts` (`autoparts.py`): a suggested split when a chapter is longer than 4,000 words (about 28 minutes), else `null`.
  The app shows it as **Split automatically** and applies it in the draft only (with **Undo split**). Language-independent,
  by the first rule that applies to each long chapter: `headings` (short paragraphs that look like unmarked chapter
  titles: the plain-text heading lines above, a bare number or Roman numeral, or a short line in capitals; at least two
  of one kind; a cluster of them with less than 150 words between them is ignored; those chapters stay whole),
  `breaks` (paragraphs of only `* * * ⁂ # ~ § —` and the like; whole scenes grouped into parts of about 1,800 words),
  `length` (even parts of about 1,800 words, cut between paragraphs by lexical cohesion as in TextTiling on 5-letter
  stems of ~300 words each side, preferring the end of a dialogue, never after a paragraph that does not end a
  sentence). `how` is that rule, or `mixed`. Titles: the found titles; for a file whose text is in one chapter
  "<Part> N" in its language (`Частина`, `Part`, `Teil`, ...; just `N` for a language without one); for a long chapter
  among others its title, then "<title> (2)". `chapters` are complete (short chapters included), with `words` and `est_s`.
- `text` is clean: paragraphs separated by one blank line, whitespace collapsed inside a paragraph, soft hyphens and
  zero-width characters removed, hyphenated line breaks of a PDF joined, page numbers and running headers dropped; the
  chapter title is not repeated at the start of its text. Subtitles lose their numbers, timestamps and tags.
- `est_s` is the reading time at that language's pace (145 words a minute in English) at speed 1.0.
- `meta`: what the file says about itself, never guessed from the text. A missing or damaged field is `[]` / `null`,
  never an error. EPUB (OPF `<metadata>`): `authors` the `dc:creator`s in order, without duplicates; when roles are
  given (`opf:role`, or a `role` meta refining the creator) only those with role `aut` or none, unless that leaves
  none. `description` the `dc:description` as plain text (HTML tags removed, whitespace collapsed). `language_tag` the
  first `dc:language` as written (BCP 47; `language` stays the detected or given code). `date` a `dc:date` as
  written: event `publication` first, then one without an event, then `original-publication`, then others; never
  `modification`. Cover: the manifest item with `properties="cover-image"`, else the item `<meta name="cover"
  content="<item id>">` names, else the first image item whose id or file name contains "cover". FB2 (`title-info`):
  `author` (first, middle and last name, else nickname), `annotation`, `lang`, `date` (its text, else `value`),
  `coverpage`. DOCX (`docProps/core.xml`): `dc:creator` (split at `;`), `dc:description`, `dc:language`. ODT
  (`meta.xml`): `meta:initial-creator`, else `dc:creator`; `dc:description`, `dc:language`. Other formats: empty;
  `date` only for EPUB and FB2.
- `meta.cover`: a JPEG, PNG, GIF or WebP image (told by its bytes, not the declared type) of at most 20 MB, written
  to `<data>/tmp/covers/<first 32 hex digits of its SHA-256>.<jpg|png|gif|webp>` (an existing file is reused; gone at
  the next engine start, so copy it to keep it); `media_type` `image/jpeg` | `image/png` | `image/gif` |
  `image/webp`. `null` for no cover, an SVG or another type, a larger image, or when it cannot be written.
- A file over 300 MB, a **scanned PDF without a text layer**, a DRM-protected EPUB and a PDF with a user password are
  refused with that reason.
- **App side:** Speak's "Open text file…" and a text file dropped on the window (from any screen) send this. Up to
  5,000 words the text goes into the Speak editor (chapter titles as paragraphs); a longer one opens in Book mode with a
  toast saying so. The detected language becomes the output language of the active voice.

## `book.start`
- The voice settings mean what they mean for `tts.generate` and
  are checked the same way, before anything is written. `expressiveness`
  defaults to **0.6** for a book (a steadier narrator than Speak's 0.8); a given value is used as is. Empty chapters
  are skipped; at most 20 million characters.
- Lossy chapter files have `audio.export`'s quality `standard` (MP3 192 kbps, Opus 96 kbps, AAC 192 kbps). A WAV
  chapter over 4 GB is written as RF64.
- `m4b`: after the last chapter, one `<title>.m4b` (AAC 96 kbps mono, a chapter mark per chapter, `genre`
  Audiobook) in the book's folder, when ffmpeg with an AAC encoder is there (else `m4b` is `null` in `book.done`).
- `ref` (a non-empty string; `null` or left out for none): the client's own name for the project, stored in
  `book.json` and shown in summaries. When a project with this `ref` exists (the oldest, found by scanning every
  `book.json`), nothing is created and the request's other fields are not used or checked: a running project answers
  with its current `job` (no accent or reference fields; its `book.done` has them); a finished one with `job: null`
  and `status: "done"` (nothing starts, no accent or reference fields); any other (`paused`, interrupted, `new`,
  `error`, `cancelled`) is resumed as by `book.resume`, with the accent and reference fields. `existing` is then
  `true` (`false` for a new project); `status` is `running` or `done`. A second `book.start` with the same
  `ref` while the first is still answering gets `busy`.
- `voices` (Character voices): the engine finds
  who speaks each line (as `book.cast`; a result `book.cast` found for the same
  chapters, language and mode is used, else this is the job's first stage, `book.progress` `stage: "cast"`),
  then reads a man's line in the `men` voice and a woman's in the `women` voice; the narrator (`voice_id`)
  reads the rest, the author's words between the speech too. See [Character voices](#character-voices).
- `busy` while any generation runs (only one at a time). **While a book is read it holds the generation slot**:
  `tts.generate`, Redub, `voices.warm` and reference changes answer `busy` with the message "a book is being read;
  pause it (Speak, Book) to use speech, Redub or training" (training answers `busy` too). Nothing pre-empts a book.

## `book.cast` (who speaks each line)
- Finds who speaks each line of a book before it is read (the optional **Character voices** component, `cast`:
  llama.cpp's `llama-server` and Gemma 4 12B, started only for this). The speech models leave the GPU while it runs and
  load again after. When the model file alone is larger than the whole card (the total `nvidia-smi` reports, so only
  with `cuda`), running out of graphics memory is `no_memory` with "Character voices (Gemma) cannot run on this
  computer: its language model is larger than the graphics card's memory. Read the book in one voice.", and no other
  model is stopped to make room. It holds the generation slot like a book (`busy` for others, the message "the speakers of a book
  are being found; wait for it or cancel it").
- The result is kept in `<data>/cast/<key>.json` (`key`: the chapters' texts, the language and the mode), and each
  speech line's in `<data>/cast/lines-<language>-<mode>.json`, found again by its text and its neighbours, so chapters
  joined or split differently keep it. Asking again about chapters whose lines were all searched before (a chapter
  without speech needs no search) answers at once with `job: null` and the summary, and `book.start` of them uses it;
  otherwise only the chapters with a line never searched are read, and the summary covers all asked (characters summed
  over the searches).

## `book.add` / `book.resume` / `book.pause` / `book.cancel`
- `book.add` numbers the new files by `number`, the chapter's place in the source (also accepted by `book.start`).
  The speakers of the new chapters' lines are found first when the book is read with several voices.
- The settings `book.resume`, `book.reread`, `book.add` and `book.settings` take replace the book's for the chapters
  read from then on.
- `book.resume` goes on from the next unfinished segment (see [Resume](#resume-what-is-on-disk)); a chapter whose segments were
  all made before the stop but whose file was not written is finished first (`book.chapter`).
- `book.pause`: the segment being made is made again on resume; a chapter file being written is finished first, with its
  `book.chapter`.
- A book goes on only in the mode it was started in (`licence` in its summary, `null` for Personal and for a book from
  before the field), see [Commercial mode](01-messages.md#commercial-mode). A copy for the other mode is a `book.start`
  with the chapters of `book.get` `{"text":true}`.
- `book.cancel` drops the unfinished chapter's progress, so a resume starts that chapter again.
- A reading cancelled by its job id through another method (`tts.cancel`, `redub.cancel`, ...) is paused: `book.paused`,
  with everything read so far kept.

## `book.reread` / `book.play`
- `book.reread` leaves the book `paused` (`new` when nothing is made), or `done` when every chapter is still made;
  `book.resume` reads on. While it runs, `book.resume` and `book.start` of the book answer `busy`.
- `book.play` decodes into `<data>/tmp/play/book-<id>-<NNN>.wav`, gone at the next engine start.

## Short of memory
`book.progress` has `stage: "memory"` when the computer ran short of RAM or VRAM (with speech on the CPU also when the RAM is full and the speech model is paged out, see [RAM on the CPU](05-speech.md#speech-model-and-languages-omnivoice); not when the computer has too little RAM in all for speech on the CPU, which ends the book at once with `book.error` `no_memory`): reading goes on from the same sentence
after `retry_in_s` (20 s, 60 s, 180 s, 300 s; the count starts again once a segment is made), and only then fails. The
slot is free when the end event arrives.

## Narration (how a book sounds)
The pipeline is `tts.generate`'s (backend, native accent and its converter, RVC), with these differences
(`narration.py`, constants in one table there):
- **Text**: typography is normalized and punctuation kept (OmniVoice's prosody follows it): `...` -> `…`, a spaced
  hyphen or `--` -> `—`, TeX quotes -> curly ones, `!!!` -> `!`, no space before `, . ; : ? !`.
- **Segments**: whole sentences packed up to 90 tokens (about 270 characters), never across a paragraph, no short
  first segment and no streaming growth. A sentence is cut only when it alone is longer, and then only at clause
  punctuation (`, ; : —`), into the fewest, most even pieces (a clause longer than the budget is cut at words, evenly).
  Questions, exclamations, quotations and dialogue lines stay whole. Every segment is spoken with the full step count
  (no 16-step first segment).
- **Pauses**: each segment is trimmed of the model's own leading and trailing silence (keeping 30 ms before and
  60 ms after the speech) and faded over 8 ms at both ends, then silence is inserted so that the pause heard is: clause
  cut 220 ms, sentence (`.`, `?`, `!`) 440 ms,
  `…` 620 ms, a paragraph end followed by a dialogue line 650 ms, other paragraph ends 820 ms, after the chapter title
  1200 ms; every chapter file starts with 1600 ms of silence and ends with 700 ms.
- **Levels**: each segment's loudness (BS.1770, gated), median pitch and seconds per character are compared with the
  running medians of the book (the last 25 segments of at least 25 characters, once 4 are known; chapter titles, read
  differently on purpose, are left out). An outlier (loudness
  more than 4 dB off, pitch more than 4 semitones off, or a pace outside 0.62-1.6x, the sign of skipped or garbled
  words) is made again once and the closer take is kept; a level step over 1.5 dB is pulled back to 1.5 dB. Each
  finished chapter is normalized as a whole to **-18 LUFS** with sample peaks under **-1 dBFS** (two streamed passes).
  Per-segment measures are kept in `<data>/books/<id>/stats/<NNN>.json`.

## Character voices
How a book with `voices` is read (`cast.py`):
- **Who speaks.** A chapter is read in requests of about 8,000 characters of text whose paragraphs with speech (one
  starting with a dash, or with `"`, `“`, `«` or `„` in it) are numbered, with about 3,000 characters before and 2,000
  after as context. A llama.cpp grammar makes the model answer one line per number, `[12] f Ruth`: `m`/`f` a man's or a
  woman's speech, `i` the first-person narrator's, `t` a thought, `l` a letter or note with its writer, `x` none of
  these. A number left out is asked again in two smaller requests. The characters named so far go with every request,
  so one person keeps one name. `careful` reads every chapter twice, with other request bounds and wording; a line
  the two readings disagree on is the narrator's.
- **Roles.** The model is asked once whether the book is told in the first person and by whom; that character's lines
  are the narrator's. A letter whose writer speaks elsewhere in the book is read in the writer's voice; thoughts and
  other letters by the narrator, more expressively (`narration.EXPRESSIVE_NARRATOR`, 1.2; OmniVoice only).
- **Remarks.** For every dash line spoken by a man, a woman or a thought, the model is then asked, 40 lines a request
  with no other task, to copy out the narrator's words in it (`[3] | dijo Carlos`); a grammar keeps it from copying
  speech (a remark never starts with a capital, a dash or a quote) or looping (at most three, 120 characters each).
- **Pieces.** A dash line is cut at those remarks, found in it however the model spaced them. Where the model gave none,
  or one that is not in the line, and in the speech it left between them, rules for Spanish, Italian and Portuguese
  (a remark after a dash opens with a small letter and a verb of saying, or is closed by a dash before punctuation or
  a new sentence) and French (a remark between commas, `, s’écria-t-il,`, or after `»`) cut the line, else any dash
  after punctuation does (`— Wait,— he said.— Then…`). Quoted speech (`"…"`, `“…”`, `«…»`, `»…«`, `„…“`, `「…」`) is
  cut at the first quotation and every quotation of three words or more (a word quoted in narration stays narration).
  Pieces of one paragraph are separated by 260 ms. Character voices speak at `narration.CHARACTER_EXPRESSIVENESS` (0.85) or the book's, whichever
  is higher.
- Each voice has its own reference, voice conversion and outlier check; segment stats record the `voice`
  (`narrator`, `expressive`, `men`, `women`).

## Resume (what is on disk)
- After every segment its audio (44.1 kHz, 16-bit, mono) is appended to `work/<NNN>.pcm` and fsynced, then
  `state.json` records the next segment and the PCM length that goes with it (written atomically). A resume cuts the
  PCM back to the recorded length, so a segment written but not recorded is dropped and made again: no gap and no
  repeat. A chapter's segments are fixed in `work/<NNN>.segments.json` when it starts, so a resume continues the same
  cut. Nothing of a chapter is held in memory; the finished chapter file is written from the PCM in blocks, then
  `stats/<NNN>.json` and `segments/<NNN>.json`, then the work files go. A chapter that starts again (`book.reread`,
  `book.cancel` of an unfinished one) loses its `segments/<NNN>.json`.
- `<data>/books/<id>/book.json`: `{"id","title","source","format","created","folder","settings":{...},"licence","words","ref"?,
  "chapters":[{"title","text","words","file","chars"}]}`; `state.json`: `{"status","current","audio_s","elapsed_s",
  "chapters":[{"status","segment","segments","bytes","chars_done","audio_s","elapsed_s","path","duration_s","level",
  "segments_path"}],
  "m4b","error","updated"}`.

## Output files
`<data>/outputs/books/<book title>/<NN> - <chapter title>.<ext>` (`NN` from 01, three digits past 99 chapters; names
keep any letters, lose `<>:"/\|?*` and control characters, at most 80 / 60 characters; a folder name already used by
another book gets ` (2)`, ...), plus `<book title>.m4b` with `m4b`.

Segment timing (for subtitles), kept in the project, not the output folder: `<data>/books/<id>/segments/<NNN>.json`
`{"chapter","title","path","duration_s","segments":[{"text","start","end","kind"?:"title"}]}`, written atomically when
the chapter is finished. `path` is the chapter file the times are in, `duration_s` its length; one entry per segment in
order. `start` / `end` (seconds, 3 decimals) bound the segment's trimmed speech (with its 30 / 60 ms margins), the
pause after it excluded: the first starts at 1.6 s. `text` is the segment as cut (typography normalized as in
Narration; numbers are spelled out only inside the speech backend, so they stay as written). The chapter title's
segments, when read, have `kind: "title"`; a title read as one segment has the chapter title as its `text`.

**App side (Speak, Book mode):** the Text / Book switch at the top right of Speak's left panel. Book mode shows the
file (name, format, detected language, encoding), the totals (chapters, words, about how long the audio is and how long
it takes to make), the chapter list with include boxes, click-to-rename titles and split / join buttons, and **Read the
book**. While it reads: chapter k of n, percent, audio made, time left, the real-time factor, and per chapter done
(with a play button through the player bar) / in progress (part i of n) / waiting; **Pause**, **Cancel**, **Resume**
and **Open folder**. The right column keeps the Style panel (the voice settings; Expressiveness has its own value for
books, default 0.60, `book_expressiveness` in settings.json) and shows **Output**: the shared "Save as" format chip,
"Also make one M4B audiobook with chapter marks" (`book_m4b`), "Read each chapter's title first"
(`book_read_titles`) and the recent books. After the engine starts the app asks `book.list` and shows the latest
unfinished book again. While a book is read, Text mode's Generate is disabled with "A book is being read".
