# Changelog

## Unreleased

* **No more false "not enough free RAM" on Linux:** a model was stopped while loading when another program waited for
  memory, even with plenty free. Mimvox now stops a model only when Mimvox itself waits for memory.
* **Qwen3-TTS, one more voice model:** it clones your voice in ten languages (German, English, Spanish, French, Italian,
  Japanese, Korean, Portuguese, Russian and Chinese), and in Design it makes new voices from your own words. With
  dots.tts installed too, those voices speak all 70 languages. It works in Commercial mode. Install it in
  **Settings** > **Modules**.
* **Style shows only what works:** Expressiveness and Quality no longer appear for a voice model that does not use them.
* **Design reads up to 30 seconds:** in a longer text the voice drifted and the models added sounds of their own. Design
  now asks for a shorter text; Speak reads long texts in the voice you keep.
* **Design reads up to 12 seconds with dots.tts:** in a longer text dots.tts often stopped before the end. Where
  dots.tts reads the language, Design now asks for a text of up to 12 seconds of speech.
* **RX 6700, 6600 and 6500 on Linux:** these cards now run the models on the card; PyTorch's Linux build has code only
  for the RX 6800 and 6900 chip, which the other RX 6000 cards run too. Not yet tested on such a card.

## 0.13.3

* **Stress marks reach Chatterbox in Russian:** Chatterbox reads every letter in lower case, and a stress mark (a +
  before the stressed vowel or an acute accent) reached it as a capital, so the mark was lost. It now reaches Chatterbox
  as an acute accent after the vowel.
* **A letter beside a number:** in Ukrainian, Russian and Belarusian, a capital written together with a number (class
  5А, house 12А, Ту-154А) ran into the number and was read as a stressed vowel. It is now read on its own: п'ять А.
* **Stress marks work in more places:** a stress written as a capital (замОк) now also reaches HolosTTS and Chatterbox,
  a mark in a word in capitals (ЗАМ+ОК) is no longer lost, and a marked word beside a number keeps the grammar: 5
  тр+авня.
* **OmniVoice's phonemes are read right:** the stress digits in [B EY1 S] were read out as words.
* **Turkish with Chatterbox:** ı no longer turns into i.
* **Books in Persian and Indian languages:** invisible joining characters, part of the spelling, are no longer removed
  on import.
* **Fewer labels in Commercial mode:** a model or module for personal use only is greyed out and says why on hover; the
  "Personal use only" label beside it is gone.
* **Installing a module keeps the app working:** the speech engine now runs on while a module installs, so takes can be
  deleted and speech made in the meantime; it restarts once the install and any running work are done.
* **No second install offer after an install:** the screens no longer offer, for a few seconds, to install the module
  that just installed.
* **Download progress is right:** a model download counts only its own files, so what other programs write to the drive
  no longer inflates it, and the bar no longer stops at 97%.

## 0.13.2

* **Licence text of the Mac App Store version:** it now names Vadym Hevlich, who publishes Mimvox in the App Store,
  as the one who gives the licence there. Nothing else changes, and nothing changes in the other versions.

## 0.13.1

* **Design in many more languages with VoxCPM2:** when dots.tts is installed too, a voice you describe to VoxCPM2 also
  speaks languages such as Ukrainian, Czech and Romanian, with a native speaker's pronunciation. It works in Commercial
  mode.
* **The language list in Design says more:** it shows how clearly each language is spoken and whether it needs dots.tts.
  Pick a language that needs it, or a model that is not installed, and Design offers to install it.
* **Far fewer silent clips from dots.tts:** now and then it returned a few seconds of silence instead of a sentence.
* **The API notice fits the mode:** in Commercial mode, turning on the API no longer says that commercial use is not
  allowed.
* **A voice as one file:** **Save to a file…** on a voice saves it, with its reference clips and trained model, as one
  `.mimvoice` file. **Import voice model…** > **Open a voice file…** opens it on another computer.

## 0.13.0

* **Stress hint for Russian:** with Russian chosen under **Style** > **Language**, Speak and Book say how to set a
  word's stress: a + before the stressed vowel, as in м+ука.
* **Mimvox's own mark in the sound:** generated speech now carries very small changes in loudness instead of Resemble
  AI's Perth watermark, so that Mimvox can recognise its own speech. Speech from Chatterbox still carries Perth as well.
* **Check a file:** **Settings** > **Check a file** looks for that mark in the sound of an audio or video file and says
  where it was heard. It works without the internet. Files made with version 0.12.3 or earlier have no mark that can be
  read.
* **A licence for commercial use:** the new switch between **Personal** and **Commercial** at the top of the window lets
  you sell what you make, with a licence that is bought once: [commercial
  licence](https://hevlich.com/mimvox/commercial). Commercial mode greys out OmniVoice, voices designed with it and
  exact Ukrainian word stress, and puts your licence number into the speech you make there. Personal mode stays free.
  Commercial mode needs a voice model that may be used commercially, such as ZONOS3-Mini (2.7 GB): install one first if
  you have only OmniVoice.
* **A commercial licence with `mimvox-server`:** `mimvox-server licence` loads a licence, chooses the mode and shows the
  state. With Commercial mode chosen, the server does not start without a valid licence.
* **A small card about the licence:** without a licence, the app shows it in the corner at most once a day, 5 to 10
  minutes after the start and never while it is working. **Don't show again** puts it away for good.

### Breaking changes

* **Older versions:** the Updates window no longer offers versions before this one. They know neither the Personal
  and Commercial modes nor the licence. They stay on the [release page](https://github.com/tarpetos/mimvox/releases).

## 0.12.3

* **ZONOS3-Mini speaks clearly on a Mac:** on Apple Silicon it spoke mostly nonsense and took minutes for it. It now
  runs on the processor there, which is several times faster than the Mac's GPU for this model.
* **Numbers, dates and times are spoken correctly:** in most languages a number before a new sentence was cut in two
  (German "2026. Dann" came out as "zweihundertzwei, 6"), and so were dates such as `28. října` and `28. Oktober`. Dates
  (`28.10.2026`), times (`17:45`), large numbers (`1.250.000`) and ranges (`10–20`) are now read as people say them, in
  the 39 languages where Mimvox turns numbers into words. In Ukrainian, a time such as `0:39` no longer stops the speech
  with an error.
* **Czech units and abbreviations are spoken in full:** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.` and `ul.` were
  spelled out or came out as noise. They are now read as words in the right form, and so are `2 knihy` ("dvě knihy"),
  `do 5 km` and `Karel IV.`.
* **The app in Czech:** every screen, the speech engine's messages, the release notes and the README. On a Czech system
  the first start picks it; the flag in the top bar switches to it.
* **Voice training uses an Intel GPU without git too:** setup could prepare it for Intel GPUs only on a computer with
  git, and elsewhere it ran on the processor. An installed Mimvox asks to run setup again on a computer with an Intel
  GPU. When the GPU cannot do a step of the training, the processor goes on with it. Training on an Intel GPU is also
  faster now and takes less memory.

## 0.12.2

* **No false errors while a module installs:** every tab said "The engine is not running. Press Retry above." during an
  install, with no **Retry** on the screen. The app now says that setup is running and that the engine starts again by
  itself.
* **ZONOS3-Mini says short lines once:** a line of 3 to 5 words was often said twice or ended in babble, most of all
  with the native American accent.
* **Style marks of ZONOS3-Mini work in English:** the native-accent converter erased `[whisper]`, `[shout]`, `[sad]`,
  `[happy]` and `[angry]`. ZONOS3-Mini takes only the sound of the voice from its clip, so it now speaks without that
  converter, and the **Accent** choice is not shown for it.
* **Convert voice works with a voice that is not trained:** Edit converts a file to it from its short sample, with the
  zero-shot converter of the **Native accent** module. A trained voice still uses its own model and comes closer, so the
  mode recommends training and has a button for it.
* **API settings are fully translated:** the button next to the port (**Apply**) and the messages about why the API
  cannot start stayed in English in every language.
* **ZONOS3-Mini skips nothing and really shouts:** with some voices it now and then gave silence instead of a sentence,
  and a line of one or two words often ended in babble. Each style mark now has its own sound: `[whisper]` is a real
  whisper, `[sad]` is lower, slower and quieter, `[happy]` and `[angry]` no longer shout, and `[shout]` does.
* **Messages about a missing part say what to do in the app:** for translation, music removal and the native accent they
  named setup or its scripts. They now point to **Settings** > **Modules**.
* **Native accent takes half the space:** the module is now 1.1 GB instead of 2 GB. It uses the voice converter of
  Chatterbox instead of Seed-VC, and shares its file with the **Chatterbox** module. After the update the app asks to
  run setup once; setup then deletes the old converter.
* **Setup gets ffmpeg reliably:** setup on Windows and Linux could fail with "HTTP Error 404" while the newest ffmpeg
  build was replaced on its server. It now takes one fixed build, ffmpeg 9.1, and checks the file before using it.

## 0.12.1

* **Installing a model no longer looks frozen:** in 0.12.0 the progress stopped at 1.3 GB while the download went on.
  Setup now asks the servers for the real size before it downloads, and the app shows which model it installs. After
  **Cancel**, the next try counts only what is left.
* **Real sizes of the modules:** the size next to each module is now what your computer still has to download, asked
  from the servers, or what removing the module frees. The app used to show fixed numbers.

## 0.12.0

* **Two more voice-cloning models:** ZONOS3-Mini (3.7 GB, 43 languages) is faster than OmniVoice and follows `[whisper]`,
  `[shout]`, `[sad]`, `[happy]` and `[angry]`. dots.tts (6.6 GB, 52 languages) is about 2 times slower. Both run on a
  graphics card and on the processor. Install them in **Settings** > **Modules**.
* **Mimvox in Docker:** the image `ghcr.io/tarpetos/mimvox` runs the local API and the MCP server without a window, on
  an NVIDIA card or the processor, with the models in a volume.
* **Setting up a server without a screen:** the Linux package can now be set up from the terminal, as [On a
  server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server) explains; before, setup stopped
  because it did not find uv. Started without a screen, `mimvox` says so instead of crashing, and `mimvox --version`
  prints the version.
* **Updates for the .deb:** a `.deb` install now updates like the others. **Update** in the app installs the new version
  without a password, and `apt upgrade` brings it too. The package adds its own signed package source for this; the
  version you have now needs one last manual install.
* **Tabs switch at once:** moving between Voice, Speak, Edit and Design no longer fades, which was slow and jerky on a
  4K screen.
* **Deleting without a jump:** after you delete a voice or a take in Design, the rest of the list slides into place, and
  the next voice in the list becomes the active one. The play buttons of the takes have an outline.
* **MP3, MP4 and other formats open on a Mac:** Mimvox did not find ffmpeg there, even Homebrew's, and refused
  everything but WAV, FLAC, OGG and AIFF. Setup now installs its own copy, and an app that has none asks to run setup
  again. When a file is refused, the message names the formats that work on your computer
  ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Better translation in Edit:** Translate & dub now uses Hy-MT3 (Apache-2.0) instead of NLLB-200. It almost never
  drops a sentence and is more accurate in most languages. The next update downloads it (1.4 GB, plus 5.1 GB with Better
  translation) and deletes the old models. Bosnian is translated as Croatian.
* **Three new languages:** Mimvox speaks Gujarati, Odia and Macedonian, with OmniVoice or dots.tts, and has texts to
  read aloud for recording a voice in them.
* **Every language without OmniVoice:** VoxCPM2, Chatterbox, ZONOS3-Mini and dots.tts together speak all 70 languages.
  [How clearly each model speaks each language](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **Right transcripts in 19 more languages:** the optional Omnilingual ASR (3.9 GB) writes down Georgian, Burmese,
  Khmer, Lao, Hebrew, Bengali, Malayalam and 12 other languages that Whisper gets wrong: the words of a voice's sample,
  which the voice is copied from, and Edit's transcripts. The app offers it where such a language is picked, and it is
  in **Settings** > **Modules**.
* **The API and AI assistants can do more:** the MCP tools take the app's speaking options (quality, expressiveness,
  voice match, native American accent, exact Ukrainian stress) and the model and translator in `dub_video`, which now
  also dubs audio files. New tools give a voice a sample per language (`voice_sample`) and add chapters to a book, read
  them again or change its settings (`manage_book`), and `voice_recordings` takes the noise out of a take. The
  OpenAI-compatible API lists only the installed models, takes the same options and writes down speech at
  `/v1/audio/transcriptions`.
* **Chatterbox finishes its sentences:** it cut off longer sentences in Chinese, Japanese and Korean.
* **Native accent is no louder than your recording:** it came out up to 6 dB louder, and the loudest sounds were cut
  off.
* **Cleaner music removal:** Edit and voice references now split voice and music with Mel-Band RoFormer instead of
  Hybrid Demucs. Both the voice and the background come out cleaner. It is slower: 10 minutes of sound take about 20
  seconds on an RTX 4070, and over 20 minutes without a graphics card. The next update downloads it (0.9 GB) and deletes
  the old model.
* **Auto picks the clearest model:** in Speak, Book and Edit, **Auto** takes the installed model that speaks the
  language most clearly by our measurements, no longer the first one in the list. Pick a model by name to always use
  that one.
* **Even rows in Book:** the line about splitting long chapters and the one about the waitlist now sit in the middle
  between their separators.
* **Clearer list of books:** a book stopped before anything was read now says “not read yet” instead of “0 s”, and a
  line no longer ends between a number and its unit.
* **Quality and speed of every model:** the Model menu shows how clearly each model speaks the chosen language
  (**Good**, **Fair** or **Weak**) and how fast it is, and the language list in Speak and Edit shows the same for each
  language. Rest the pointer on a mark for what it means. All of it comes from our measurements.

## 0.11.1

* **Setup on openSUSE and other Linux systems that keep certificates elsewhere than Ubuntu:** the AppImage downloads the
  models; before, each download failed with `FileNotFoundError`.
* **Local API and MCP caught up with the app:** errors give their `reason` (such as `loading` or `path.denied`), the
  API's description at `/docs` covers AMD and Intel graphics cards, every component and the settings a book reads on
  with, and AI assistants are told about every engine method.

## 0.11.0

* **Better noise removal runs on the graphics card only:** a take cleaned while a voice was training, or when the card
  had no room, went to the Inworld Voice Isolator on the processor, which took longer than the engine waits (tens of
  minutes for a minute of speech with AMD's build) and failed. The built-in noise removal now makes that copy, in
  seconds, and a computer without a graphics card no longer installs this module.
* **AMD GPUs on Windows:** Radeon RX 6000 cards and newer run Mimvox on the GPU on Windows, with AMD's ROCm build of
  PyTorch. An install that was set up on the processor moves to the card at the next update.
* **Intel GPUs, new and not tested on real hardware yet:** Intel Arc cards and Core Ultra processors with Arc graphics
  run Mimvox on the GPU on Windows and Linux. If you have one, please tell how it went in
  [#233](https://github.com/tarpetos/mimvox/issues/233).
* **Setup takes `--backend cuda|rocm|xpu|cpu`** for a card it does not find by itself.
* **A module that stopped half-way installs on the next try:** when adding Voice training or Native accent stopped while
  its files were being unpacked (Cancel, the app closed, a crash), every later try failed within a second and the app
  showed only "something went wrong while installing it". Setup now finishes the module over what was left.
* **Modules install with another git first on PATH:** on Windows, adding Voice training or Native accent failed at once
  when another program's git (such as devkitPro's) came before Git for Windows on `PATH` and could not check GitHub's
  certificate. Setup now downloads the module's source as an archive when git cannot fetch it.
* **Setup keeps a log:** everything setup prints while it installs, updates or moves the data folder is now written to
  `logs/setup.log` in the data folder (in Mimvox's settings folder when the data folder cannot be used), and a failed
  setup or module install shows an Open log button, so the reason can be read.
* **Uninstalling removes a data folder with a non-English name or a long path:** on Windows, removing the speech engine
  and its models, or everything, left the data folder untouched when its path had letters such as Cyrillic
  (`D:\Мої голоси\дані`) or was over 260 characters long, so tens of gigabytes stayed on the disk.
* **Updates in a data folder with `:` in its path:** on Linux and macOS the app could not update an install whose
  data folder has a `:` in its path (such as `~/old:install`): setup stopped at once and the app showed only a general
  failure. The app now updates such an install the way `setup.sh` does.
* **Paths are checked with the system:** a file, folder or file name that cannot be used (a folder where a file is
  expected, a name Windows would change, such as one ending in a dot, a path too long for Windows, a folder that is not
  there) is now refused with a plain sentence, instead of a technical error, a crash or a file saved in another folder.
* **`MIMVOX_FFMPEG` and `MIMVOX_UV` are strict:** when one is set and names no ffmpeg or uv, Mimvox says so and does not
  start, instead of quietly using another copy; the other `MIMVOX_*` folder and file settings are checked the same way.
* **A damaged install location note opens the start screen:** when `location.toml`, which notes where Mimvox is
  installed, cannot be read or names a folder that cannot be used, the app opens the start screen with a warning to
  choose the install location again, and setup stops, instead of both using the default folder.
* **Paths reach other programs as they are:** ffmpeg, uv, the engine and the file manager get a path they read as the
  same file; your own `PATH` and `PYTHONPATH` entries are kept unchanged; moving data, removing the runtime and
  uninstalling work in folders deeper than 260 characters. A folder whose name has `;` (Windows) or `:` (Linux, macOS)
  is refused with a sentence when you choose it, because programs in it could not be found. A data folder reached
  through a link (symlink) now moves like any other, and a move that fails leaves Mimvox using the old folder.
* **A full disk, a busy file or a lost data folder is said plainly:** when the disk fills up, another program holds a
  file, a folder is read-only or the data folder's drive goes away while Mimvox works, it says so in a plain sentence
  instead of "Something went wrong", and a result, an export or subtitles cut short are not left behind looking
  finished. Export as WAV on a full disk keeps the file that was already there, and settings that cannot be saved (a
  full disk, a read-only drive) are told in a warning while the old settings stay as they were.
* **A stopped data move can be run again:** a move of the data folder that stops, on a full disk or because it was
  stopped, finishes when you run it again, with no file of the runtime left cut short; removing a part on a read-only
  drive ends with a message instead of a technical error.
* **A voice whose delete was stopped stays listed:** when another program holds a file of a voice you delete, the voice
  stays in the list and the app says why, until it can be deleted.
* **Files the engine names are checked too:** a result or another file the engine answers with is checked with the
  system before the app uses it, and one that cannot be used is refused with a sentence.

## 0.10.5

* **uv 0.13.13:** the installers and `setup.sh` / `setup.cmd` now carry uv 0.13.13 instead of 0.12.18, the last of an
  older line that still cut paths with spaces in some arguments.
* **Install location on Windows:** a data folder whose path is too long for Windows (over 80 characters, with long
  paths off) is refused at once with a plain sentence, instead of setup failing halfway; quotes around a pasted
  location are dropped, and the app starts its engine from a folder with `;` in its path.
* **Long books no longer use up the memory:** the inaudible watermark kept about 20 MB of memory for every piece of
  speech it marked, so a long book could fill all of the computer's memory after a few hours; on Windows the desktop
  could stop responding. It now stays at under 1 GB however long the book is.
* **The memory guard on Windows counts only the page file Windows can grow:** it assumed a page file managed by
  Windows could reach three times the RAM, but Windows stops it at an eighth of its disk, so the guard could let
  Mimvox use more memory than the computer had.

## 0.10.4

* **Setup works on Windows again:** in 0.10.2 and 0.10.3 the installed app could not install the speech engine
  and the voice models on Windows ("invalid value ... for '--constraints'"). The app passed its folder to setup in
  Windows' long `\\?\D:\...` form, which setup turned into a broken file address. Linux and macOS were not
  affected.
* **The waitlist note shows for a long book from the start:** Book showed the note about faster cloud reading only
  once a time to make was known, so on a Mac, and for models without a speed guess, it appeared only after the first
  chapter. With no speed yet it now shows when the book is long for any speed the computer can reach: more than half
  an hour of audio on a Mac or the processor, more than five hours on a graphics card. The time to make still appears
  only once it is known.

## 0.10.3

* **The time to make a book is right again:** 0.10.2 kept one measured speed for every way of reading, so after a
  Ukrainian book read by HolosTTS, about 50 times faster than real time, an English book read by OmniVoice showed
  minutes instead of hours. A measured speed now holds only for the same model, quality, voice, language and number
  of voices; with other settings Book shows the guess from the graphics card until a chapter is read. With no
  chapter picked it shows no time.
* **Restart after an update:** the AppImage's menu entry points at the new version as soon as it is installed, also
  when the update is installed on quit, and the restarted app waits for the old one to close instead of sometimes
  not opening.

## 0.10.2

* **Setup works from folders with spaces:** installing the speech engine and the voice models failed with
  "File not found" when Mimvox or its data folder was in a path with a space, such as `D:\Program Files`. Fixed on
  Windows, macOS and Linux.
* **Other paths with unusual characters:** photos with `%` in their name or folder now show and go into videos;
  **Show in folder** on Windows selects the file when its path has spaces or commas; the uninstaller finds a data
  folder with non-ASCII letters, such as `D:\Тарас\mimvox`; character voices start from such folders too; the Linux
  menu entry of the AppImage starts when the home folder has a `%` in its name.
* **ffmpeg on Linux comes from GitHub:** when ffmpeg is not installed, setup downloads a portable build. The site it
  came from often timed out, so that step failed; setup now takes the same builds as on Windows.
* **How long a job takes, before it starts:** Book shows the time to make the chosen chapters, first from the
  graphics card or processor and, once a chapter is read, from this computer's own speed. Speak shows it next to the
  word count for more than a minute of speech, Train says how long a training took on this computer, and Edit gives
  it before a dub from earlier results.
* **A waitlist for a planned one-time licence:** Book (for work of more than 30 minutes), Train and the "No GPU
  found" notice have a line with **Join the waitlist**, which opens a web page; the app itself sends nothing.
  **Don't show this again** hides the line for good. Mimvox itself stays free.
* **OmniVoice speaks six more languages:** Hebrew, Malay, Tagalog, Khmer, Lao and Burmese, so they work without
  VoxCPM2 or Chatterbox. When VoxCPM2 is installed, Auto and Design still pick it for Hebrew, Khmer, Lao and Burmese,
  where it speaks more clearly.
* **The release notes follow a language switch too:** the Updates window showed the notes in the language the app
  started in until a restart. Player titles, recording notes, setup and training messages and the API port error now
  change at once as well.

## 0.10.1

* **Remove background noise from a recorded take:** a saved take has an **Original | No noise** switch next to **Play
  take**. **No noise** uses a copy without the background noise for training, the reference clip and Speak;
  **Original** brings the recording back unchanged. The noise is removed while you record (DPDFNet2 by Ceva, based on
  DeepFilterNet, a 10 MB model that runs on the processor), so the copy is ready when you stop, even on a computer
  without a graphics card. Switching while the take plays goes on at the same place, so the two are easy to compare.
  The optional **Better noise removal** part in Settings > Modules gives cleaner copies (Inworld Voice Isolator), made
  when you first press **No noise**. This version needs a setup update.
  On macOS 13 only **Better noise removal** works, as DPDFNet2 needs macOS 14.
* **Generated speech is marked as AI-made:** every voice Speak, Book, Edit and Design make (through the API and MCP
  too) carries an inaudible watermark (Resemble AI's Perth), and its files an "AI-generated with Mimvox" tag, kept in
  exports and videos.
* **Training is no longer stopped for want of memory when there is plenty:** on Linux a short stall, such as a
  training saving its progress, counted as memory running short even with most of the RAM free. Mimvox now stops a
  model only when the computer also has to read memory back from disk.
* **OmniVoice can use a new voice on cards like the GTX 1650:** the check of a new reference clip failed there,
  because Whisper's half-precision weights give invalid results on such cards. Whisper now runs again in full
  precision and keeps it for the rest of the session.
* **MCP lists the models:** the new `list_models` tool gives each installed voice-cloning model with its languages
  and the speech marks it uses. The book and re-speak tools say that marks work there too, and the tools now call Redub
  "Edit", as the app does.
* **Switching the app language changes every text at once:** the recording cards load again in the new language, old
  error lines go, and the setup steps show their names in the new language.
* **Auto is back in Speak's model list in Ukrainian:** with HolosTTS installed, the list showed HolosTTS but not Auto.
* **Texts keep away from the edges:** a recording part with a two-line title has room above and below, and the export
  button on Speak's Results card stays inside the card in every language.

## 0.10.0

* **The app in 15 languages:** a flag button in the top bar picks the language: English, Ukrainian, Russian, German,
  French, Spanish, Italian, Japanese, Simplified Chinese, Brazilian Portuguese, Korean, Hindi, Turkish, Polish and
  Indonesian. The first start picks the system's language. Every screen follows it: setup, Voice, Speak, Book, Edit,
  Design, Settings, the player, updates, file dialogs, error messages and the speech engine's own messages (errors,
  setup steps, recording notes, reading levels and presets). Design's descriptions for VoxCPM2 stay in English, as the
  model reads them. API and MCP clients keep English unless they ask for another language with `engine.language`.
* **Release notes in your language:** the Updates window and the update offer show each version's notes in the app's
  language.
* **Menu line and microphone prompt translated:** the app's line in the Linux menu and the macOS question for
  microphone access follow the system language in the same 15 languages.
* **The README in 15 languages,** each with its own download buttons; a language bar under the title switches
  between them.
* **Every text fits the smallest window:** in all 15 languages at 1040×620, Edit's mode titles wrap to two lines
  instead of running into the next card, Book keeps its Read and Pause buttons in view (the voices part scrolls), the
  language menu scrolls instead of running off the window, the export menu shows all its photo controls, and texts
  that were cut with "…" wrap instead. A test checks every screen in every language at that size.
* **Speech marks for every model:** write `[laugh]`, `[sigh]`, `[oh]`, `[ah]` or `[hmm]` for a sound, `[whisper]`,
  `[shout]`, `[sad]`, `[happy]` or `[angry]` to read the rest of the sentence in that style, and `[slow]` or `[fast]`
  for its speed. The **Marks** button on Speak inserts them and says which groups the chosen model does not use and
  which model does; they are highlighted in the text, and a line under it lists the marks the model leaves out. The
  same marks work in Book, Edit, the API and MCP ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **A guide on Speak:** **How marks work** in the Marks list explains speech marks, word stress (`+` before the
  stressed vowel) and OmniVoice phonemes, with an example of each; its arrow goes back to the list. The word count and
  speech length moved to the line under the text box and **Open text file** became an icon, so the row above the text
  fits in every language.
* **Speak notices text in another language:** when the text looks like another language than the one chosen, a line
  under **Language** says so, and **Switch** picks the text's language.
* **Four tabs:** Voice (Record and Train behind a "1 Record | 2 Train" switch, training progress on the tab), Speak,
  Edit (was Redub), Design; the tabs are as wide as their names in every language.
* **A video plays in the player bar:** its picture is a thumbnail beside the title on every screen. A click shows it
  large, where a click pauses or resumes; Esc, a click beside it or another tab puts it back. A double-click (or the
  full screen button) shows only the picture over the whole screen; Esc leaves it.
* **Volume in the player bar:** a slider and a mute button; the level is kept for the next start.
* **Messages no longer cover buttons:** a message now appears under the top bar, where it used to cover Generate and
  the other buttons at the bottom of a screen for a few seconds.
* **Edit without a voice:** the line that asks you to add a voice wraps instead of running under the main button.
* **Book mode stays quick with long books:** only the chapters near the visible part of the list are built, and a read
  book's chapters are no longer hashed again on every redraw. With a 46-chapter book, a redraw of Speak takes 0.85 ms
  instead of 1.3 to 2.1 ms, and the pointer moving over it 0.35 ms a frame instead of 0.5. Development builds compile
  their dependencies optimised, which makes them about three times as fast.
* **A busy Mac runs models instead of stopping them:** with many programs open, macOS moves their idle memory to
  swap while a model loads, and Mimvox stopped OmniVoice for it with 30% of the RAM available, so nothing could speak.
  A model is now stopped only when the Mac reads swapped memory back, which is when it slows down. On a 24 GB Mac with
  Chrome, Telegram and Cursor open, OmniVoice speaks again; beside a program that keeps 13 GB busy it is still stopped
  within a second.

## 0.9.4

* **Resuming a training works on non-English Windows:** on Russian Windows, Resume stopped with an error because
  Windows answers process checks in its console code page; moving the data folder had the same problem with a
  Cyrillic user name ([#205](https://github.com/tarpetos/mimvox/issues/205)).
* **A model that does not fit says so instead of crashing, on any hardware:** when a model runs out of graphics
  memory or RAM, it is unloaded and the app says which model could not run and what was short. Nothing is predicted
  from fixed figures any more: no model is refused, or left out by setup, because of the size of the card or the RAM;
  every model tries the card, then the processor. When RAM runs short is the operating system's call (Linux: its memory
  pressure; Windows: memory in use being evicted, and its commit limit), so a model that does not fit is stopped before
  the computer freezes, and the app keeps running. On a 4 GB laptop with 8 GB of RAM, where VoxCPM2 crashed four
  times in a row while loading, it now says that there is not enough free RAM for it. Character voices and voice
  training say the same instead of "failed"; Auto then speaks with another model until the one that did not fit is
  picked by name again; voice training starts at the full batch and makes it smaller only when the card runs out.
* **Speech right after training says it is still loading:** on a computer without OmniVoice, a request sent while
  the models came back after a training said "No installed voice model speaks English" instead of waiting.
* **A model that does not fit on a Mac says so instead of slowing the Mac down:** macOS swapped a model that did not
  fit (VoxCPM2 on a 24 GB Mac went into swap), and a model it stopped was started again and then reported as an
  error. Now Mimvox watches the Mac's own memory pressure: when the Mac runs short while a model grows, that model is
  stopped and the app says which model could not run, like on Linux and Windows.
* **A Mac with room runs models instead of stopping them:** a Mac reports memory pressure as soon as it starts to
  compress memory, which slows nothing down, and Mimvox stopped models there: the OmniVoice warm-up at start (the first
  speech took 12.8 s instead of 1.6 s), Whisper loading, and Chatterbox, which could not speak at all on a 24 GB Mac.
  Now a model is stopped only when the Mac swaps or is about to while Mimvox grows; Chatterbox speaks in 17 s. After
  a stop, Mimvox waits until the stopped model is gone and the Mac has settled before deciding again, so it no longer
  stops an idle model right after and skips the retry.
* **The player shows the full length at the end of a take:** it showed 0:02 with its marker at the end of 0:03.
* **Training no longer recommends 0 epochs** next to "Too short"; it shows a dash.
* **Character voices say when the graphics card is too small for them:** on a card smaller than the language model,
  finding who speaks said to close programs and try again, though it could never fit. Now it says the card is too
  small and suggests reading the book in one voice.
* **The app is ready in seconds on a small graphics card:** when OmniVoice did not fit the card at start, the engine
  moved it to the processor and warmed it up there, so on a 4 GB laptop the app waited 3.5 minutes at every start.
  Now the start leaves it unloaded and takes 28 seconds there; the first request that needs OmniVoice tries the card
  again, then the processor.
* **Windows no longer stutters for a minute when RAM runs out:** beside a program that kept 4 GB busy on an 8 GB
  laptop, Whisper paged for almost five minutes, with the computer pausing up to 3.5 s at a time for 50 s, before it
  was stopped. Now Mimvox notices when memory it used a moment ago has to come back from disk, and stops the model
  within seconds; the computer paused at most 1.6 s.

## 0.9.3

* **Speech works on a 4 GB graphics card:** HolosTTS now loads with the first Ukrainian request instead of at start,
  so OmniVoice has the card to itself; when the card is full, the model not in use is stopped, HolosTTS moves to the
  processor if it still does not fit, and a model that is still 0.5 GB short uses the card's last free memory.
* **OmniVoice and VoxCPM2 say when they cannot run on a computer:** OmniVoice needs a graphics card with 5 GB or more,
  or 12 GB of RAM to run on the processor; VoxCPM2 8 GB or 16 GB. Where neither is there, the model says so in plain
  words and Auto speaks with another one; a first install from the app leaves such models and Character voices out
  and installs Chatterbox instead.
* **A model left loaded no longer starves the next one of RAM:** when speech recognition or a voice model runs out of
  memory, the idle models release theirs and then stop, and the request runs again (seen on an 8 GB computer where
  Chatterbox on the processor kept Whisper from transcribing).
* **Errors are plain sentences:** the app no longer shows exception names, HTTP codes, file paths or tool output,
  only what failed and what to do (try again, choose another file, install a part in Settings > Modules). The details
  go to the log, and the HTTP API and MCP send them in a new `detail` field next to the message.
* **An optional part that fails to install no longer costs the whole app:** setup finishes without it and the app
  opens and speaks. The app names each part that did not install, with the reason, and Retry installs just that part.
  Setup still stops when the speech engine, Whisper or every chosen voice-cloning model fails.
* **Setup and the installer builds try a download again after a temporary network failure** (a server error, a
  dropped connection, a timeout): up to four attempts with growing waits, and one line in the log for each. A missing
  file or a corrupt download still stops at once; a model download continues where the last attempt stopped.
* **Deleting a design take can no longer delete anything else:** a take id from a program (API, MCP) must be one the
  app made; before, the id ".." deleted the whole data folder.
* **A setup step that cannot delete or move a file fails on its own** (a file in use on Windows, say) instead of
  stopping the whole setup; removing a component that is a link to another drive removes only the link.
* **Search again keeps the speakers found before** until the new search is done; a busy engine or a cancel no longer
  leaves the book without them.
* **Setup finishes again with Character voices:** a first install with them (on by default with a GPU of 10 GB or a
  Mac) stopped at "Character voices: runtime" with a FileNotFoundError, and so did adding them in Settings > Modules.
* **Every release is set up on clean machines first:** each push to a release branch installs the whole runtime on an
  empty folder on Windows, Linux and macOS, checks every environment against its lock file and imports each speech
  model; a release is merged only when that passes.
* **Every release is also tried on real test machines:** `cargo release-check` installs it on a Windows laptop with a
  4 GB card and on a Linux computer without one, speaks with each model and checks the speech with Whisper.
* **Release pages start with a download table:** the Windows, Linux and macOS installers, each a direct link, above
  the notes. The Updates window leaves the table out and shows a release's warning as plain text.

## 0.9.2

* **OmniVoice loads again on new installs:** since transformers 5.25 (2026-12-01), setup installed a version that tries
  to download extra model code from the internet while the speech model loads offline, so OmniVoice failed and the app
  said it was not installed. Setup now installs transformers 5.24.1 and huggingface-hub 2.5.0 for OmniVoice and
  VoxCPM2, and the speech workers never download that code. After the update, the app asks to run setup once more.
* **A speech model that fails to load is no longer reported as not installed,** and a turned-off voice training
  component is named as such instead of "RVC runtime not found".
* **Every package setup installs has a fixed version:** each environment installs from a lock file of the versions
  Mimvox was tested with, so a new release of a library can no longer break a fresh install. VoxCPM2 and voice
  training need macOS 14 or later (their own packages do).

## 0.9.1

* **The MCP server reads books in character voices:** `start_book` takes `men_voice`, `women_voice` and `cast`, and
  the new `find_speakers` tool says who speaks each line (the narrator, the characters, the lines per voice and a
  description for a voice of each role) before the book is read.
* **Subtitles as files:** **Save subtitles…** above Redub's transcript (in every mode, and above the translation in
  Translate & dub's review) and the **Subtitles** formats of **Export as…** save the timed text as SRT, WebVTT or SBV,
  to upload to YouTube or open in a player instead of burning it into a video. For programs: `subtitles.export`, and
  the MCP tool `export_subtitles`.

## 0.9.0

* **Books read in one, two or three voices:** with **Three voices**, the narrator, the men and the women each have
  their own voice; **Two voices** gives the second one to the men or the women. **Find who speaks** has a local
  language model (Gemma 4 12B through llama.cpp, the new *Character voices* part in **Settings** > **Modules**, 7.4 GB)
  read the ticked chapters and say who says each line, in any language the speech models speak. **Fast** reads them
  once (96% of 384 English lines right); **Careful** reads them twice and leaves the lines the two disagree on to the
  narrator. Lines it cannot place go to the narrator. For programs: `book.cast`, `book.cast_status`, and `voices`
  and `cast` in `book.start`.
* **A voice for each role:** pick one of yours, or **Generate** one from Gemma's description of the book's narrator,
  men and women (a plain one when no chapter picked has dialogue), as **Auto**, **Male** or **Female**. It is added to
  Your voices as "Book · role" at once and made anew by the next Generate. Voices tells which role a book voice reads
  and changes it; Book warns when a role's voice was made for another role.
* **Chapters analysed once stay analysed:** each line is known by its text, so chapters merged or split again need
  no new search; a brain marks the chapters Gemma has read (yellow: no dialogue, nothing to read), only the ones not
  read yet are searched, and **Search again** reads the ticked ones anew.
* **Every book has its own draft in the Book workspace:** Your books lists each book once as *Draft*, *In progress* or
  *Finished*; chapters read are marked with ✓, ▶ and ↻ (read again), more chapters can be read into the same book,
  chapters and drafts can be removed, and **Open folder** shows the files. Voices, accuracy and chapters are locked
  while a book is read; Resume and ↻ take the settings set now; an M4B ticked during reading is made when it ends.
  While a book is read, Redub and training wait, and Subtitle video works beside it.
* **HolosTTS is picked in Speak's Model menu** for Ukrainian, in place of the *Exact stress* checkbox, and reads
  without the zero-shot converter; *Closer voice* is gone, it made the Ukrainian r burr. Style shows only what
  applies to the model reading.
* **Fixes:** opening a book no longer gives its language to the draft left open; a new book no longer starts with the
  last book's speakers and voices; the language and model menus stay in step in Book; the player plays a voice's new
  clip after Generate, not the old one.
* **A voice can be in any language the speech models speak:** keeping a Design take in Italian, Portuguese, Japanese
  and the other languages without reading texts, or switching a voice to one, no longer fails with "Unsupported
  language". Opening a book detects its language among all of them too, so a Japanese or Arabic book is no longer
  taken for English.
* **Redub's fourth mode is called Subtitle video,** so its card fits the narrowest window.
* **Reading texts in all 67 languages the speech models speak:** Quick, Standard and Pro are now written for 60 more
  languages, each for its own language and culture rather than translated. Record's **Reading language** is a menu
  with search, and text in Punjabi, Tamil, Telugu, Kannada, Malayalam, Georgian, Lao, Khmer and Burmese now shows in
  the system's fonts. **Use my own text** counts characters for Chinese, Japanese, Thai and the other languages
  written without spaces, and no longer splits Hindi, Bengali or Tamil words apart.
* **Recording into a voice that already has recordings asks first:** read in another language, **This is for**
  offers a new voice named "My voice (French) #1" or recording over the old one; in the same language, adding to it
  or recording over it. Nothing changes until the first part is saved, and recording over also replaces the voice's
  reference clips and trained model. The **Continue** box has an × that drops an unfinished reading.
* **A video made with photos is no longer squeezed:** a tall picture gave the video its own pixel shape, and players
  that honour it drew the whole frame narrow. Videos now have square pixels. The first photo's start, always 0:00, looks
  like the other start fields, dimmed.

## 0.8.0

* **Redub's Video with subtitles mode:** any audio or video file gets subtitles with its own sound. Mimvox transcribes
  it, you fix the text, and **Make video** writes the video: a video keeps its picture, audio gets a black one or your
  photos (spread evenly or from start times you type). No voice and no speech model are needed.
* **Export as makes a video of any result** (Speak, Redub, Design): MP4, MKV, WebM or MOV, on a black picture or
  your photos (spread evenly or from start times you type; each photo fitted over a blurred copy of itself), with
  optional subtitles at the bottom or the top. New results record where each sentence is spoken; for older ones the
  times are estimated from the text in an instant. A redub that is already a video is copied or converted to the
  container asked. It takes seconds: about 4 s for 6 minutes of speech. For programs: `video.export`,
  `video.cancel`, and `formats.list`'s `export_video`.
* **Subtitles roll up like YouTube's captions:** the words appear as they are spoken, each line on its own rounded
  half-transparent box that widens smoothly for the next word; a full line scrolls up, at most two lines show, and a
  pause under 3 s keeps them on screen. Their times come from Whisper's word times, so
  they no longer show early or vanish before a phrase ends; a line you edited keeps the times of the words left.
  A subtitle is a whole sentence or clause, never a piece of a clip, and a book's chapter title is one of its own.
* **Redub subtitles:** a video result of Translate & dub or Re-speak can have **Subtitles in** the spoken language,
  drawn into the picture and shown exactly while each line is spoken, at the **Bottom** or the **Top** (clear of
  subtitles the video already has). MKV and WebM also get them as a subtitle track. For programs, `redub.dub` and
  `redub.render` take `subtitles` and `subtitle_position`.
* **The player bar shows the video** of Redub's original or of a video result in a small window above it, in step with
  the sound. Drag it anywhere, or expand it over everything but the top bar and the player; a button hides it and the
  sound plays on.
* **A box for the photos** in Export as and Video with subtitles: drag a photo to another place, **Replace…** it with
  another file, **Even starts** after typing times, and optional **Fade in and between photos** (0.6 s, from black at
  the start). For programs: `transitions` in `video.export` and `redub.render`, and in the MCP tools
  `export_video` and `subtitle_video`.
* **Export as is wider while photos are listed**, so their names fit next to their buttons.
* **Photos show a preview** in their box; the folder buttons replace *Replace…* and Redub's *Change…*. Each subtitle line's start and end sit side by side, centred on its text.
* **Photos can replace a video's picture** in Video with subtitles, not only go over an audio file.
* **Video with subtitles can put a video on black:** for a video the picture choice is *Video / Black / Photos*; for
  programs `picture: "black"` in `redub.render` and the MCP tool `subtitle_video`.
* **Subtitle times can be edited** in Video with subtitles: each line's start and end are fields (`0:29.4`), and its
  words follow the new time; **Transcribed times** puts them back.
* **Redub remembers your work:** the file, the transcript with your edits, its language and the photos come back after
  the app restarts.
* **Each Redub mode keeps its own transcript:** switching modes no longer clears it (going to Translate & dub did, and
  Re-speak and Video with subtitles shared one); it comes back when you return, also after a restart.
* **Video results play in the app:** *Open video* is gone from the Done card and the result rows.
* **Space pauses and resumes the player from anywhere in the window**, not only with the bar focused; a text field
  keeps its spaces.
* **Design takes have one loudness, set by a new Loudness slider** (50% to 150% of the usual loudness of speech,
  100% by default): VoxCPM2 made takes anywhere from -30 to -42 LUFS, some barely audible, while OmniVoice's came
  out near -24. Every take, and HolosTTS's reading of it, is now brought to the level chosen, short of clipping.
  `voices.design` and the MCP tool `design_voice` take `loudness` in LUFS (100% is -23).
* **Design remakes a VoxCPM2 take that hums:** VoxCPM2 now and then hums under a take, in a band near 800 Hz
  (4 takes of 14); leveling made it audible. Such a take is now made again, up to 3 times.
* **Number ranges are read as ranges:** "8–15 people" was read "eight fifteen" by every model; it is now "eight to
  fifteen" ("від восьми до п'ятнадцяти" in Ukrainian, "acht bis fünfzehn" in German, and so on). Spelled-out numbers
  lose num2words' comma ("eight thousand eight hundred"), and OmniVoice reads long text in pieces that end at
  sentence ends.
* **Video export for programs:** `video.export` joins several sound files into one video (`parts`, such as a book's
  chapters: each with its subtitles from its segment file and its picture from its start) and reports where each part
  starts, for chapter marks. H.264 is encoded on the GPU when there is one (NVENC, Quick Sync, AMF, VideoToolbox,
  VA-API), else by x264: an hour of ten chapters with pictures and subtitles takes about 15 s.
* **MCP covers the app:** new tools `create_voice`, `voice_recordings`, `manage_voice`, `train_voice`,
  `transcribe`, `respeak`, `convert_voice`, `list_results`, `export_audio` and `delete_result`, so an assistant can
  make, train and manage voices, transcribe, re-speak, convert and handle results without raw engine calls.
* **MCP tools `export_video`, `subtitle_video` and `dub_video`:** an episode from chapters with pictures at custom
  times, Video with subtitles in one call (with photos for audio), and Translate & dub as a video with subtitles; each waits for the video and
  returns its path and link.
* **Redub's settings cannot be opened while a job runs:** *Change* on Transcription, Output and Accent is gone until
  it ends, and an open popover closes.
* **Burned captions in Chinese and Japanese** roll up a few characters at a time and wrap at the line's width: a line
  without spaces came in as one piece, ran past the picture, and its box faded again with each new piece. A
  transcript line without punctuation is a subtitle of its own, not run into the next ones.
* **The Done card can be closed**; the result stays in Results.
* **The Transcription popover** no longer leaves an empty row under *Transcribe again*.
* **Redub fits the new speech to the original timing again with ffmpeg 8:** ffmpeg 8 lists its filters with two flag
  columns instead of three, so Mimvox found no time-stretch filter (rubberband, atempo) and a clip longer than
  its slot ran on past it.
* **Redub's results follow the mode:** Translate & dub, Convert voice and Re-speak each list only their own results.
  A result whose mode is not known (made before results recorded it) shows in all three.
* **Convert voice's Style panel shows only Voice match:** Speed, Expressiveness and Quality set the speech models, which
  Convert voice does not use.
* **Export as hides Quality for WAV, FLAC and AIFF:** a lossless file keeps every detail, so there is nothing to pick.
* **A recording added from files is not called "Part 824053":** the recordings summary says "the recording from
  files", and its reference clip reads "From files".

## 0.7.0

* **Design, a new tab after Redub:** makes a voice with no recording. Pick the model and its language, then the voice:
  gender, age, pitch, style and accent with OmniVoice, or your own words with VoxCPM2. **Generate** plays a take; every
  take stays in the list (the last 40, named after the choices, numbered and dated), the trash or **Clear all** removes
  takes, **Export as** saves a take as an audio file, and **Keep** saves the one you like as a voice for Speak and
  Redub. Ukrainian can be read by HolosTTS with
  exact word stress. A warning shows when the text is not in the language picked. The choices and texts are kept when
  the app closes. OmniVoice is the default; with neither model
  installed the tab offers to install them. For programs, `voices.design` makes a take, `voices.design_takes` lists
  them, `voices.design_delete` removes them, `voices.design_cancel` stops one being made, and `voices.import` keeps one
  as a voice; the API serves the takes' audio, and the MCP server has `design_voice`, `list_design_takes`,
  `keep_design_take` and `delete_design_take`.
* **The language of a text is told by fastText** (Meta's language identification model, 176 languages, about 1 MB,
  which setup now downloads): Design's warning, the language of recording texts and imported books, of a reference
  clip's transcript and of a Redub transcript. Without the model the earlier guesses stay.

## 0.6.3

* **AMD GPUs on Linux read new text about eight times faster:** text the card had not read before took about as long
  to read as to hear (1.19 s for a second of speech on an RX 9070 XT); it now takes 0.14 s, the speed of an NVIDIA
  card. Mimvox starts its engine with `MIOPEN_FIND_MODE=FAST`; a value you set yourself is kept.
* **Redub's transcript scrolls while a line is being edited** (Linux, Wayland): the list no longer jumps back to the
  focused line on every scroll step; it still brings the line into view when you click it, press Tab or type.
* **Voices made from files** are in the language spoken or sung in them: Record listens to several stretches of the
  cleaned speech and sets the voice's language from them, instead of using the reading language. A Chinese music video
  no longer makes a voice *recorded in Spanish*; the result card says *Language: Chinese (heard in the files)*.

## 0.6.2

* **One running copy on Linux and macOS:** starting Mimvox again while it runs brings its window forward instead of
  opening a second one with its own engine, as on Windows.
* **Linux:** files can be dropped on the window on Wayland (GNOME, KDE and others), not only on X11.
* **Smoother screens:** an element that is replaced leaves at once instead of fading out over the new one, and the
  side column, the Updates foot, voice cards and Record's picker no longer jump while they change.
* **Redub without the translation model:** Re-speak's **Translate the transcript** is disabled, with the install card
  under it, instead of failing with *The engine is still loading its models*. Speak and Redub now show the engine's
  own reason when something is not installed, instead of that message.
* **Redub's Model choice:** the Style panel shows **Model** in Translate & dub and Re-speak too (the same choice as
  Speak), and Redub speaks with the model picked instead of always using *Auto*. For programs, `redub.dub` and
  `redub.render` take `model`.
* **Setup's progress bar** no longer leaps to the end: setup checks which parts are already installed before it
  starts and leaves them out of the bar, asks Hugging Face for the exact size of each model it downloads, and a part
  that downloads less than its estimate keeps the bar where it is.
* **Setup's status line** counts what the running part has downloaded (*Downloaded 412 MB of about 900 MB*) instead
  of a file counter that stays at *0/3* until a file is complete, and shows other progress as text instead of a
  terminal progress bar.

## 0.6.1

* **Linux:** the window no longer has a second, grey title bar above its own on GNOME (Wayland): it draws its own
  minimize, maximize and close buttons as on Windows, moves by its header, resizes by its edges and corners, and
  rounds its corners. Tiling window managers (i3, sway, Hyprland and others) keep their own frame.
* **AppImage:** at each start it adds itself to the list of apps with its icon, keeps that entry pointing at the file
  after an update renames it, and shows its icon on the file in the file manager. The dock shows Mimvox's icon for
  the window (the AppImage and the .deb alike).
* **Choice of voice-cloning models:** OmniVoice is now an optional part like VoxCPM2 and Chatterbox, so a computer
  that cannot run it (a 4 GB GPU) can use only the others. Setup's list groups the three as "Voice-cloning models · at
  least one"; **Settings** > **Modules** never turns off or removes the last one. Speak's **Model** is a menu with
  *Auto* and each installed model, and with a model picked the language list shows only that model's languages.
* **4 GB GPUs:** on cards of 6 GB or less the engine keeps 0.5 GB of video memory free instead of 1.5 GB, and VoxCPM2
  or Chatterbox that still does not fit runs on the processor (much slower) instead of failing.
* **Setup's progress bar** moves while a step downloads instead of jumping when it ends, leaves out what is already
  installed (adding a model no longer starts at 95%), and is hidden once setup stops. **Cancel** says that setup was
  stopped instead of showing the last download line as an error.
* **After the first setup** the app opens **Record**, not the empty voice list.
* **While setup runs** the "voice engine stopped" banner with its **Retry** no longer shows: the engine starts again by
  itself when setup is done. The status button and **Settings** say *Setting up · 43%* instead of *Engine stopped*,
  without **Retry**.
* The start screen no longer shows the voice menu, and its status button only shows the state there (*Not
  installed*, *Setting up · 43%*, *Setup stopped*): Settings opens after **Get started**.
* **Linux microphones:** the list shows each microphone once by its name (*HD-Audio Generic · ALC897 Analog*)
  instead of ALSA's plugins and device codes (*pipewire*, *hw:CARD=Generic,DEV=0*).
* Speak's **Clear the text** button stays in place, disabled, when there is no text.
* In setup's list, a part that cannot be unticked (the speech engine, the last voice-cloning model) keeps the same
  checkbox, dimmed, instead of a smaller grey one.

## 0.6.0

* **More voice-cloning models:** two optional parts add other models beside OmniVoice: **VoxCPM2** (6 GB, 30
  languages), which often stays closer to your voice in another language, and **Chatterbox** (4.3 GB, 23 languages),
  very close to your voice in English. Install them in **Settings** > **Modules** (or with setup's `voxcpm` and
  `chatterbox` components); Speak's Style panel then shows **Model** (*Auto*, *VoxCPM2*, *Chatterbox*), and Book uses
  the same choice.
  * Only the models that speak the chosen language are offered. *Auto* is OmniVoice; with one of the new models
    installed it also speaks Hebrew, Malay, Tagalog, Burmese, Khmer and Lao.
  * They take longer than OmniVoice (VoxCPM2 about 7 times, Chatterbox about 3 times), and the first sentence waits
    10-20 s while the model loads. Only one of them is kept in memory at a time.
* **For programs:** `tts.generate` and `book.start` take `model`, `hello` lists `speech_models`, and every result
  says which model spoke. `/v1/audio/speech` takes `voxcpm` or `chatterbox` as `model` (OpenAI's `tts-1` and others
  mean *Auto*), and the MCP tools `speak` and `start_book` take `model` too.
* **Newer speech engine:** the engine and Ukrainian speech now run on Python 3.14 and PyTorch 2.11 (AMD GPUs: ROCm
  7.2), and the models start faster (9.5 s instead of 15 s on an RTX 4070). After the update a banner asks to run
  setup again: it makes the engine's environments again (a few GB of packages; the models stay) and keeps the old
  ones if that fails.
* **Moving the data folder on Windows** (**Settings** > **Data folder** > **Move data…**, or `setup --move-to`) no
  longer breaks the speech engine: the engine's Python still pointed to the old folder after the move.
* **Fixes:**
  * Installing Ukrainian speech failed with *Connection refused*: its packages now come from GitHub itself instead of
    a mirror that stopped answering.
  * The engine no longer logs an error about the native accent's converter at every shutdown.
  * The Windows-only message *no memory left to back it* no longer shows on Linux.

## 0.5.0

* **Local API:** other programs can now use Mimvox over HTTP. Turn it on in **Settings** > **API**; it is off by
  default and stops with the app.
  * **OpenAI-compatible speech:** `POST /v1/audio/speech` at `http://127.0.0.1:8765/v1` speaks text in one of your
    voices (by id or name) as MP3, WAV, FLAC, Opus, AAC or 24 kHz PCM, so tools made for OpenAI's speech API work
    with your own voice.
  * **Everything else too:** `POST /rpc` runs any engine method (voices, Speak, books, Redub, training),
    `GET /events` streams the engine's progress events, and `/files` uploads files and downloads results.
  * **Interactive docs** at `http://127.0.0.1:8765/docs` list every endpoint and engine method with examples and let
    you try them; `/openapi.json` is the same description for other tools. They work offline.
  * **Token and network:** programs on this computer get in without a token unless **Require token** is on; web pages
    never do. **Local network** makes the API reachable from other computers and always needs the token. The
    token is shown, copied or replaced in Settings.
  * The API uses the app's own engine, so the app and the API share one engine and wait for each other.
* **Without the window:** `mimvox-server`, installed next to the app, runs the engine and the API with no window, for
  a server or a script; `mimvox serve` starts it too (also from the AppImage). `mimvox-server token show` prints the
  token. Only one engine runs per data folder: the app and the server cannot use the same one at once.
* **MCP server for AI assistants:** `mimvox-mcp` (or `mimvox mcp`) lets Claude Desktop, Claude Code and other
  Model Context Protocol clients use Mimvox through the API: list voices, speak text and get the audio back, read a
  document as an audiobook, pause and resume it, follow long jobs with progress, upload and download files, and call
  any engine method. The usage guide has ready-made configs for each system. `mimvox-server` and `mimvox-mcp` have
  icons of their own.
* **For programs that publish audiobooks (through the API):**
  * Each finished chapter gets a timing file with the text and start and end time of every sentence group, for
    subtitles (`segments_path`, served by `GET /files`).
  * Importing a book also returns its authors, description, language tag, date and cover (EPUB, FB2, DOCX, ODT).
  * `text.import` with `"split": "auto"` cuts very long chapters into parts at once.
  * `book.start` with a `ref` is safe to repeat: the same ref finds the book already started, resumes it or reports
    it done, instead of starting it twice.
  * A voice can be exported as one `.mimvoice` file with a content hash (`voices.export`) and imported on another
    computer (`voices.import` with `bundle`).
* **Settings:** the status button at the top right (*Ready*, with a small sliders icon) now opens **Settings**, with
  three folding sections: **Modules** (what was the Modules window), **Data folder** (the folder, its free space and
  **Move data…**, which used to be at the bottom of Voices) and **API**. The engine's state is at the top of
  Settings, with the reason when speech cannot run and **Retry** when the engine has stopped. Settings opens on the
  section you left open, also after a restart, or on **Modules** when models are missing or the current screen's part
  is turned off.
* **Import an existing RVC model:** **Import voice model…** on Voices turns an RVC or Applio model (`.pth`, with an
  optional `.index`) and a short clip of the same voice into a trained voice, with no training. Only your own voice
  or one you have permission for: the dialog asks you to confirm. A file that is not such a model (a `.zip`, a
  training checkpoint) is refused with the reason; it is checked without running anything in it.
* **Undo and redo in Speak:** two buttons next to the trash button, also Ctrl+Z and Ctrl+Shift+Z (Cmd on macOS).
  Clearing the text and opening a text file can be undone too.
* **A steady player:** the knob moves smoothly and no longer stops or jumps back while the computer is busy
  generating. While Speak is still generating, the bar is a loading bar with the part made so far and the total shows
  *…*; the knob and seeking come when the whole text is ready.
* **Smoother tab switches:** a tab switch now animates for about 0.3 s instead of 0.7 s, and on displays of 120 Hz and
  more animations draw at about 60 frames a second, so a click no longer drives the graphics card at the display's
  full rate.
* **Speech on the processor (no supported GPU):**
  * Slow speech is no longer cut off after 5 minutes: as long as the model keeps working, it is given the time it
    needs.
  * Mimvox checks the memory before each step. A computer with less than 11 GB of RAM cannot hold the speech model:
    the model is not loaded at all, the status button says *Not enough memory* and Speak explains why, instead of
    swapping for minutes per sentence. When the memory is only full at the moment, speech stops with a plain message
    and frees the model, and a book waits and goes on. Programs get the error code `no_memory` for both.
  * Whisper takes 3.8 GB instead of 5.5 GB, and the speech model is no longer pushed out of RAM right after it loads,
    which made the first sentences slower.
* **Setup:**
  * An install made with `--cpu` stays on the processor in later runs, including the app's own; `--gpu` switches to
    the graphics card.
  * The check (`--quick-check`, also after `--move-to`) looks only at the parts you installed, so a speech-only install
    passes.
  * The Pythons the engine runs on now live in the data folder (`runtime/python`), so deleting the data folder, or
    uninstalling the speech engine, removes them too. Setup moves an existing install's environments onto them, from
    the packages it already has, and keeps the old ones if that fails.
* **Windows installer:** an update no longer fails while an AI assistant keeps `mimvox-mcp` running (it is closed
  first), and waits for a running `mimvox-server` like it does for the app. Uninstalling with **Everything** now also
  removes the API's files and the last few files the app keeps in the data folder.
* **Fixes:**
  * A book chapter whose last part was made right before a pause or a crash is finished on resume; it used to be left
    out of the book.
  * A book with a plain-text table of contents right before chapter 1 keeps chapter 1, a short sentence that repeats
    a chapter's title is no longer dropped as a heading, and Belarusian books are no longer taken for Russian ones.
  * The engine says *Ready* only once the speech model is warmed up, so a first request no longer waits behind the
    warm-up (there is none on the processor).
  * The switches in Settings have their knob in the middle.

## 0.4.3

* **Updates download on a slow connection:** the download of a new version was cut off after 30 seconds, so below
  about 7 Mbit/s an update could never finish. It now has up to 30 minutes.
* **Settings survive a crash:** settings are written to a temporary file and then swapped in, so a crash while saving
  no longer resets every setting.
* **Setup:**
  * Moving the runtime with `--move-to` no longer fails its check when only some parts are installed.
  * The check accepts the ffmpeg setup puts in the runtime folder, so an install without training no longer reports
    *ffmpeg / ffprobe not found*.
* **Engine:** a request line over 64 MiB no longer hangs the engine (it shuts down and is started again), and a number
  of more than 4300 digits in a text is left as digits instead of failing the speech.

Thanks to @shiwng for all of these (#53, #54, #55).

## 0.4.2

* **Modules:** the status pill at the top (*Ready*) opens a window with every optional part, its size and state.
  **Install** adds one, **Turn off** keeps its files but stops using it, **Turn on** brings it back, and **Remove**
  deletes it to free the disk. `setup --remove` does the same from a terminal.
* **Ukrainian with exact stress keeps the voice:** HolosTTS on its own kept little of a voice's timbre (speaker
  similarity 0.76 to the reference, against 0.94 for the main speech model). In Speak a voice that is not trained now
  goes through the native-accent converter after it, which brings it to 0.88; it is then about as fast as the main
  model. **Exact stress (HolosTTS)** in Style turns it off, to compare or to keep the main model's voice and guess the
  stress.
* **Books stay fast:** a Ukrainian book keeps HolosTTS at about 20× real time by default; **Closer voice with exact
  stress** under Output chooses the converter for a book, about four times slower.
* **Speak keeps your text:** what you typed is still there after a restart, and a trash button next to **Open text
  file…** clears it.
* **Fixes:**
  * Setup started from the app stops the engine first. On Windows a running engine keeps its files open, so a setup
    that had to update the engine's environment (for example **Install** of a part) failed halfway and could leave it
    broken (*Models missing*). The engine starts again when setup is done.
  * When Windows runs out of memory, CUDA reports "out of GPU memory" although the card has room; the message now says
    it is the RAM that has to be freed.

## 0.4.1

* **macOS: the microphone works.** The app never told macOS it uses the microphone, so macOS did not ask for access,
  left Mimvox out of Privacy & Security > Microphone and handed it silence: recordings came out empty and the input
  level never moved, whichever microphone was picked. The app now asks for access the first time it listens, and the
  build signs it (ad hoc when no Apple identity is set) so macOS honours the request. Signed builds also carry the
  microphone entitlement the hardened runtime needs.
* **Book languages:** a Russian, Belarusian or Bulgarian book is no longer taken for a Ukrainian one when its
  language is detected; ї є ґ, ы э ё, ў and ъ tell them apart.

## 0.4.0

* **Change a book's voice:** a book started with the wrong voice no longer has to be imported again. **Change voice**
  in the bar of a paused or finished book picks another one: read every chapter again with it, or keep the chapters
  made so far and read only the rest with it (a chapter half read starts again, so no chapter mixes two voices). The
  circular arrow on a finished chapter reads just that one again. Either way the book goes on at once, and the old
  files are replaced.
* **Exact Ukrainian stress (new optional part, "Ukrainian speech", 1.5 GB):** Ukrainian in Speak, Book and Redub is
  read from phonemes in which the stress is written, so every word is spoken with the stress Mimvox chose, not a guess
  of the speech model. The stress comes from a Ukrainian stress dictionary, with the grammar of the sentence choosing
  between the readings of a word (ру́ки / руки́), and a small model for words the dictionary lacks; numbers, dates and
  abbreviations are spelled out with their cases first. A **+** before a vowel still overrides one word. It works with
  every voice (only the timbre comes from the reference clip) and is about twenty times faster than real time, but
  reads evenly, like a narrator: Expressiveness and Quality do not apply to it. Install it in setup or with **Install**
  in Speak's Style panel when the language is Ukrainian; without it, Ukrainian is spoken as before. Built on HolosTTS
  (MIT) and patriotyk's ukrainian-word-stress with Stanza.
* **Faster speech:** the speech model's decoding loop was rewritten (same model, steps and sampling): a long text is
  made about 1.4 times faster, and Speak's first sound comes about a third sooner. Measured on an RTX 4070; the
  numbers are in docs/performance.md.
* **Roman numerals are read as words,** in every language and with every speech model: *Розділ XII* is "розділ
  дванадцятий", *Частина II* "частина друга", *Chapter IV* "Chapter four", *Людовік XIV* "Людовік чотирнадцятий",
  *Henry VIII* "Henry the Eighth". Cyrillic letters typed in place of Latin ones (*РОЗДІЛ І*) count too.
* **Split a book automatically:** a file without chapter marks (a whole novella in one two-hour chapter) or with very
  long chapters gets **Split automatically** above its chapter list, and **Undo split** puts the file's chapters back.
  It works in every language: chapter titles that were not marked as headings (*Chapter 4*, *XII*, a line in capitals)
  become chapters; scene breaks (`* * *`) are grouped into parts of about 12 minutes; otherwise even parts of about 12
  minutes are cut between paragraphs where the story moves on, never inside a sentence. Parts are named *Частина 1*,
  *Part 1*... in the book's language.
* **A book draft survives a restart:** an opened file with its chapters as you left them (split, joined, renamed,
  ticked) comes back when you open the app again, until you read it or close it.
* **Each book shows its voice:** the book list names the voice each book was read with (or *voice deleted*), the
  active voice's books first; on start the active voice's unfinished book opens.
* **Listening to a book:** when a chapter ends in the player, the next one plays if it is made (not with loop on).
* **A book keeps going when memory runs short:** a part that fails for lack of RAM or video memory no longer stops the
  book. It waits (20 s, then 1, 3 and 5 minutes), frees what it can and reads on from the same sentence, showing
  *Waiting for free memory…* meanwhile; only a shortage that lasts stops it.
* **Clearer book progress:** the line under the book tells the audio's length from the time left to make it ("2 min of
  about 13 h of audio · ready in about 43 min · 20× faster than real time"), and a finished chapter shows how long it
  took to make. The M4B at the end shows its own percentage and time left (joining a 14-hour book takes a few
  minutes), and the book list shows the open book's live state.
* **A chapter's heading is not read twice:** with **Read each chapter's title first** on, a chapter whose text already
  opens with its heading (often after the book's title and author) is read as written.
* **Refresh from disk:** a round ↻ button on Speak's and Redub's Results and on the voices list (the Voices screen
  and the voice menu) reads the folder again, so what you copied in, renamed or deleted outside the app shows or
  leaves at once. Audio and video files you put in the outputs folder yourself are listed too, by file name: audio
  with Speak's results, a video on its own with Redub's.
* **Fixes:** the voice picked in the header is remembered after a restart (it used to fall back to the first trained
  voice). Enter confirms one-line fields: a chapter's new title, a voice's name, the language search (it did nothing).
  The chapter title field also closes on a click elsewhere. The header's pills no longer run into the window buttons
  when the window is narrow or shrinks.

## 0.3.1

* **Updates window:** the version next to the app's name in the header is now a button that opens it. When a newer
  version is waiting, that button's rim glows in and out, slowly. The window lists every version from 0.2.0 on with
  its notes. **Check for updates** asks for the newest version at any time, even one you skipped. Any listed version
  installs from there, an older one too: it is downloaded, its signature is checked, and it installs when you close
  the app or press **Restart now**. A `.deb` install gets each version's download page instead.
* **The update check runs on the welcome screen too:** it used to wait for a running speech engine, so a copy without
  the engine installed never heard of a new version.
* **AppImage: no leftover mount after an update.** The app passed the AppImage's own open files on to every program
  it started. An AppImage started again after an update kept the old image mounted, with its runtime still running,
  until the new one was closed.

## 0.3.0

* **Romanian:** Speak, Book and Redub now offer Romanian. The speech model had under 100 hours of it in training
  (the cut the other languages passed), so it was tested first: the same six sentences in three languages, from the
  two shipped reference clips, written down again by Whisper. Romanian came out with 13 % of the words wrong, Polish
  with 22 % and Hungarian with 39 % (both already in the list). Record has Romanian reading texts too (Quick,
  Standard and Pro, written for Romanian, not translated), with the analysis that says which sounds a text covers:
  a voice can be recorded and trained in Romanian from start to finish.
* **A voice from recordings you already have:** Record's start page now begins with a card for audio or video
  files of one person (drop them or press **Choose files…**): no reading and no preset. A dialog asks whose voice it
  is, **a new voice** (named after the first file, the default) or **more recordings of the active one**, and the
  card then says how much clean speech the voice has, with **Speak with it** and **Train a closer copy**. Files
  dropped on Speak or Train go the same way; they used to replace the active voice's reference without asking, so
  the selected voice suddenly spoke as somebody else.
* **Record says what it is for:** **This is for** chooses the active voice or **A new voice** (with its name) for a
  reading. The voice menu's **New voice** opens Record set to a new voice (it did nothing when Record was already
  open), and creating an empty voice on the Voices screen goes on to Record for it.
* **The window remembers its size and place,** and opens in the middle of the main display, not maximized, the
  first time. A window closed maximized opens maximized, on the display it was closed on (not on the one the app
  was started from).
* **The app opens on the tab it was closed on** (Speak the first time).
* **Less on screen at once.** Settings that are set once and rarely touched are one line that says what is chosen.
  A press opens the choices in a panel over the page, so nothing on the page moves or jumps. Voices: **Use other
  recordings** and **Other languages** under the reference clip (they filled the card). Redub: the mode's options appear once a file is chosen; **Accent** and
  **Output** (video or audio, the background, the timing) are a line each; Re-speak first asks only what transcribing
  needs, and once there is a transcript its settings fold into **Transcription**, **Accent** and **Output**, so the
  transcript gets the room.
* **Clearer empty states:** Train and Speak without a voice offer **Add a voice**; Speak's "Reference from media…"
  is **More recordings of this voice…**.
* **Much lighter on memory:** an idle Mimvox held 19 GB of memory and 4 GB of the graphics card; now the models leave
  after 10 idle minutes (`MIMVOX_IDLE_EXIT_S`) and the engine keeps 0.3 GB and nothing on the card; the next
  generation loads them again (about 10 s). Voice match starts only for a trained voice, not with the app. Each
  process no longer reserves a math buffer per CPU thread that nothing used. Measured on an RTX 4070 PC: a zero-shot
  voice in use 19 GB -> 5.4 GB, a trained voice 19 GB -> 9.3 GB, the peak while a new reference is read 18.9 GB ->
  12.4 GB; the models are ready 10 s after the start instead of 42 s. The native-accent converter now lives in the
  speech process instead of one of its own (native accent in use: 10.7 GB -> 8.4 GB), and every model process gives
  the RAM it only needed while loading back to Windows (with a trained voice and the native accent loaded: 6.5 GB of
  RAM -> 0.6 GB).
* **Playing and moving the pointer are light on the graphics card.** Measured on an RTX 4070 with a 4K 165 Hz
  display (the card idles at 12 W): moving the pointer over the window drew a whole-window frame for every pointer
  report, 36 W for as long as it moved; now a frame is drawn only when something on screen changes (12 W, also when
  moving fast). Playing redrew the whole window for every position report; now the player's knob glides 60 times a
  second and the window is not redrawn for it at all: on Windows the fill and the knob are a small strip of their own
  over the seek bar (about 16 W while a chapter plays; a knob moved through the window's own frames at that rate kept
  the card at 36 W), elsewhere the bar draws them over the cached rest of the window. The header, the background and
  each panel are drawn once and reused until they change; the big panels no longer blur the (already soft) light
  fields behind them; hover highlights settle faster.
* **Player:** no Stop button any more (pause, the knob and Close cover it). The knob moves on by the clock between
  the audio's position reports and takes a seek at once, so it neither hops back and forth nor jumps back after a
  drag.

## 0.2.0

* **Installers for every platform:** Windows x64 (setup .exe), Linux x64 (AppImage
  and .deb) and macOS on Apple Silicon (.dmg), built by GitHub Actions for every release.
* **Updates from inside the app:** a new version shows a banner under the header. **Update** downloads it, checks its
  signature and installs it when the app closes, or at once with **Restart now** (a running training or book pauses
  and continues). A `.deb` install gets a link to the download page. `"check_updates": false` in settings.json turns
  the check off. An updated AppImage named after the old version is renamed after the new one.
* **Dark Windows installer:** the setup `.exe` is now built with Inno Setup in the app's palette (the banner with the
  app's light fields, our icon, an accent progress bar), with one settings page (folder, desktop shortcut, Start menu).
  The uninstaller asks what to remove: only the app, also the speech engine and its models, or everything. The `.msi`
  is no longer shipped.
* **Install only what you need:** the welcome screen lists the parts of the runtime with their sizes: Speech
  (required, about 13 GB: Speak, Book, Re-speak), Voice training (12 GB), Translation (2.5 GB), Better translation
  (2.7 GB), Native accent (2 GB) and Music removal (0.3 GB). A part left out installs later in one click where it is
  needed (Train, Redub's modes, the accent, voice match, music options), with its progress there; the engine restarts
  by itself afterwards. Setup takes `--components` / `--add` and keeps the chosen set for later runs; Windows without
  voice training gets a portable ffmpeg.
* **Runtime check:** when a new version needs newer engine packages or models, a banner asks to run setup again
  (it installs only what changed) and the engine restarts when setup is done.
* **Setup runs inside the app:** **Run setup** on the welcome screen installs the engine and the models in the app's
  window, with the steps, a progress bar and the log; no terminal, no script and no administrator rights (git and
  ffmpeg are downloaded where missing). **Cancel** stops it, and the next run continues where it stopped. The
  installers carry `uv` for it; `setup.sh` / `setup.cmd` are for developers working in the repository. Without a
  runtime the engine is no longer started (no "cannot read runtime.toml" error).
## 0.1.5

* **Audiobooks:** Speak has a Book mode. Open an EPUB, FB2, DOCX, ODT, RTF, PDF (with a text layer), HTML, Markdown,
  TXT (any encoding) or subtitle file; chapters are found from the book's structure and can be renamed, split, joined
  or left out. The book is read chapter by chapter into one file per chapter (plus an optional M4B with chapter marks),
  with pauses that follow the punctuation and the structure, steady loudness, and a re-take of a segment that comes out
  off. Pause, close the app and resume from the same sentence; listen to finished chapters while the rest is read.
* **Text files in Speak:** "Open text file…" and dropping a text file: short texts go into the editor, long ones open
  as a book.
* **Results persist:** Speak and Redub results come back after a restart (newest first, "Show older"), refresh when the
  screen opens, and leave the list when their files were deleted. A video redub is titled by its video and has its own
  "Open video" button.
* **Player bar:** Stop rewinds to the start and keeps the bar; dragging the seek knob jumps once where it is let go;
  the sound comes back by itself after the PC slept or the output device changed.

## 0.1.4

* **Native accent sounds cleaner on trained voices:** it now goes through the zero-shot converter (Seed-VC) for
  trained voices too. RVC, trained on a few minutes of the user, made the native speaker's audio metallic and its
  pitch shift overshot; RVC is still used for speech with your own accent, and for the native accent when the
  converter is not installed.
* **Player bar:** no longer keeps the GPU busy while something plays (each position update was animated).
* **Build scripts:** a binary built into another `CARGO_TARGET_DIR` is packaged correctly.

## 0.1.3

* **Video redub keeps the music:** for a video source Redub (Translate & dub, Re-speak, Convert voice) separates the
  original voice from the background with Hybrid Demucs (cached, started when the file is chosen), puts the new voice
  over the original music and effects at the original voice's loudness, and writes a copy of the video with the new
  sound. The video stream is copied, never re-encoded; subtitles and metadata are kept. "Output: Video with new voice /
  Audio only" and "Keep background music and sounds" are remembered; a video output always keeps the original timing.
* **Player bar:** everything that plays (results, Original/Result, reference clips, takes) plays in one bar at the bottom
  with play/pause, stop, seek, loop and speed from 0.5x to 2x with the pitch kept.
* **Delete results:** a trash button on every Speak and Redub result removes its files (and the video of a video
  redub) after a confirmation.

## 0.1.2

* **Native accent without training:** an untrained voice can speak English with an American accent. OmniVoice speaks
  the text from a native US reference and a zero-shot voice converter (Seed-VC, installed by setup, GPL-3.0, never
  bundled) gives it the timbre of the voice's reference clip. Native is the default for English from a clip in another
  language. The converter uses 12 diffusion steps (8 with Quality Fast).
* **Reference language:** the engine detects the real language of each reference clip. Voices shows it, warns when it
  differs from the voice's language, and offers "Set the voice to <language>"; the Accent choice appears whenever
  English would carry another language's accent, also in Re-speak.
* **Redub timing:** "Keep original timing" in Translate & dub and Re-speak (on for videos, off for audio files): off
  speaks at a natural pace, one phrase after the other. When fitting, speech is never squeezed below 0.85 of its natural
  length (lower factors swallowed short words), and Speed no longer compounds with the fitting.
* **AMD GPUs on Linux:** setup finds a Radeon card and installs the ROCm builds of PyTorch; the app shows the ROCm
  backend. Setup also always reinstalls torch when it builds an environment, so a CPU build no longer stays after a
  switch to a GPU (contributed by Mykola Bezrukyi, #1).
* **Toasts:** long messages wrap instead of being cut off, and stay longer.

## 0.1.1

* **Native accent (American):** English from a voice recorded in another language can be spoken by a native US
  reference voice and turned into your timbre by your trained voice model (Speak, and Translate & dub to English).
* **Better translation:** NLLB-200 1.3B on GPUs (600M stays as the fallback), sentences split by the transcription are
  translated whole, and a small Ukrainian glossary for slang and clock times ("пів на восьму" is 7:30).
* **Word stress (Ukrainian):** type `+` before the stressed vowel (`співак+ом`) to fix a wrong stress; the engine passes
  it to the speech model in the form it follows.
* **Speak:** a sentence cut to fit a generation chunk no longer leaves a word or two on their own.
* **Redub:** cleaner timing with ffmpeg time-stretch (no more metallic phase-vocoder sound) and use of the pause after
  each phrase.
* **Reference from media:** optional removal of background music (Hybrid Demucs).
* **Results:** one saved file per result, in a format you choose (WAV, MP3, FLAC, OGG, Opus, M4A, AIFF).

## 0.1.0: first public version

Early version: expect bugs.

### Features

* **Record:** guided reading presets (Quick, Standard, Pro) in English, Ukrainian, German, French, Spanish and Polish,
  or your own text with phoneme coverage analysis; microphone picker with a live level meter; a quality check of every
  take; import of existing audio or video files, several files joined into one take.
* **Train:** one-click RVC training (Applio) with progress, time estimate, pause and resume (also across app
  restarts).
* **Speak:** OmniVoice speech in English, Ukrainian and about 60 more languages, streamed sentence by sentence, with
  speed, expressiveness, voice match and quality controls; export to common audio formats.
* **Redub:** Translate & dub (Whisper transcription, NLLB-200 translation with whole sentences kept together and a
  "Translation quality" choice between the 1.3B and 600M models, speech in your voice, optional review of the text
  first), Convert voice and Re-speak, for audio and video files.
* **Voices:** several voices, reference clip choice, a reference picked from many media files, per-language reference
  clips.
* **Setup and build:** one-click setup scripts (`setup.sh`, `setup.cmd`) that install the engine and the models, and
  installer builds for Windows, Linux and macOS (`scripts/build/`).
