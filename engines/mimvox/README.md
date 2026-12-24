<div align="center">
  <img src="tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><strong>🇺🇸 English</strong> · <a href="docs/readme/README_UK.md">🇺🇦 Українська</a> · <a href="docs/readme/README_RU.md">🇷🇺 Русский</a> · <a href="docs/readme/README_DE.md">🇩🇪 Deutsch</a> · <a href="docs/readme/README_FR.md">🇫🇷 Français</a> · <a href="docs/readme/README_ES.md">🇪🇸 Español</a> · <a href="docs/readme/README_IT.md">🇮🇹 Italiano</a> · <a href="docs/readme/README_JA.md">🇯🇵 日本語</a><br><a href="docs/readme/README_CN.md">🇨🇳 简体中文</a> · <a href="docs/readme/README_PT.md">🇧🇷 Português</a> · <a href="docs/readme/README_KO.md">🇰🇷 한국어</a> · <a href="docs/readme/README_HI.md">🇮🇳 हिन्दी</a> · <a href="docs/readme/README_TR.md">🇹🇷 Türkçe</a> · <a href="docs/readme/README_PL.md">🇵🇱 Polski</a> · <a href="docs/readme/README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="docs/readme/README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-en.svg?label=release" alt="Latest release"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="CI of the last merged pull request"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-en.svg?label=downloads" alt="Downloads"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-en.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="docs/badges/website-en.svg" alt="website: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="docs/badges/discord.svg" alt="Chat on Discord"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="docs/badges/windows-en-us.svg" alt="Download for Windows" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="docs/badges/macos-en-us.svg" alt="Download for macOS" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="docs/badges/linux-en-us.svg" alt="Download for Linux" height="48"></a>
  </p>
  <p><strong>Clone your own voice on your own computer, then type text in any of 70 languages and hear it in your voice.</strong></p>
</div>

Mimvox is a desktop app. You drop in recordings you already have, or read a short guided text into your microphone; the
app can train a voice model from that, and from then on you type any text in any of 70 languages and hear it spoken in
your own voice. Everything runs on your computer: your recordings, your voice models and the generated speech are never
uploaded anywhere.

<p align="center">
  <img src="docs/media/demo.gif" alt="Mimvox: setup, a voice from your recordings or a reading, training, speaking, an audiobook and dubbing in your own voice" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="docs/media/tutorial.jpg" alt="Mimvox tutorial on YouTube" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="docs/media/licence-video.jpg" alt="Mimvox commercial licence video on YouTube" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">In this video, we'll go through the whole app: setup, recording a voice, training, speaking, audiobooks, dubbing, and designing new voices.</td>
    <td valign="top">This video is about earning money with Mimvox: a few ideas, and what the commercial licence does for you.</td>
  </tr>
</table>

## Support Mimvox

Mimvox is free for personal use: no ads, no account, no telemetry. I build it alone, full time, and I have been looking
for a job for six months. If Mimvox is useful to you, a donation helps me keep working on it.

<a href="https://github.com/sponsors/tarpetos"><img src="docs/badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="docs/badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="docs/badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

I am also open to work: Rust, Python and speech ML. If your team is hiring, write to me on
[X](https://x.com/hevlichtaras).

## Platforms and hardware

Where Mimvox runs, and what it computes on. Speech, training and Edit all run on the GPU when there is a supported
one; without one they run on the processor, which works but is several times slower (training a voice takes many hours).

| System | NVIDIA GPU | AMD GPU (RX 6000 and newer) | Intel GPU (Arc, Core Ultra; not tested on Linux) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Yes** (CUDA) | **Yes** (ROCm) | **Yes** (XPU) | Yes, slow |
| **Linux** x64 | **Yes** (CUDA) | **Yes** (ROCm) | **Yes** (XPU) | Yes, slow |

| System | Apple Silicon (M1 and later) | Intel |
| --- | --- | --- |
| **macOS** | **Yes** (MPS) | No |

AMD cards on Windows and Intel GPUs are new in 0.11.0. Intel graphics were tested on Windows with an
Arc 140V (speech and voice training), but not on Linux yet: if you have one there, please tell how it went in
[#233](https://github.com/tarpetos/mimvox/issues/233). Older Intel graphics (Iris Xe, UHD) use the processor.

Intel Macs are not supported: the official PyTorch builds for them stopped at 2.2, and the speech engine needs 2.11 or
newer. ARM64 Windows and Linux (Snapdragon laptops, ARM boards) are not built: their GPUs are not supported by
PyTorch, so everything would run on the processor, and nobody has tried them.

- **Installers:** Windows `setup.exe`, Linux `.AppImage` and `.deb` (all x64), and a macOS `.dmg` for Apple Silicon;
  every [release](https://github.com/tarpetos/mimvox/releases/latest) has them all.
- **Video memory:** 8 GB or more is recommended; 12 GB runs every model.
- **What each model takes:** the peak of one model at work, measured on an RTX 4070 (Linux) with a 145-word text or a
  60 s recording; longer inputs take a little more, and Windows keeps part of a card for the desktop. These figures are
  a guide only: Mimvox checks nothing against them. Every model tries the graphics card, then the processor; one that
  does not fit in what is free at that moment is unloaded, and the app says which model could not run and what was
  short. When RAM runs short is the operating system's call (Linux: its memory pressure; Windows: memory that
  is in use being evicted, and its commit limit), so the same holds on any hardware.

  | Model | Graphics memory | RAM |
  | --- | --- | --- |
  | OmniVoice | 4.5 GB (5.7 GB with the native accent) | 3.1 GB; 6.4-7.5 GB on the processor |
  | VoxCPM2 | 6.1 GB | 10.9 GB while it loads, also with a card |
  | Chatterbox | 3.2 GB | 5.1 GB |
  | ZONOS3-Mini | 3.0 GB | 3.1 GB |
  | dots.tts | 7.2 GB | 6.4 GB |
  | Qwen3-TTS | 6.4 GB | 6.0 GB |
  | HolosTTS (Ukrainian) | 1.2 GB (1.9 GB on a GTX 1650) | 2.1 GB |
  | Whisper (Edit, voice checks) | 2.4 GB | 2.2 GB; 5.1 GB on the processor |
  | Translation (Edit) | 5.6 GB; 1.8 GB with the smaller model | 5.2 GB; 2.0 GB on the processor |
  | Music removal | 2.0 GB | 1.6 GB; 2.5 GB on the processor |
  | Voice training | 5.8 GB (smaller batches when the card has less) | 2.6 GB |
  | Voice matching (RVC) | 1.9 GB | 2.1 GB |
  | Character voices (Gemma 4 12B) | 7.3 GB | 6.9 GB |

  So a laptop with a 4 GB card and 8 GB of RAM speaks with Chatterbox (and HolosTTS for Ukrainian); OmniVoice does
  not fit there (Windows gives one program about 3.1 GB of such a card).
- **What was tried:** Windows 11 with an NVIDIA RTX 4070 (daily), Windows 11 and Arch Linux with an AMD RX 9070 XT,
  macOS on a MacBook Pro with M5 Pro. Everything else is built for, but less tested: reports are welcome.

## Consent and legal: read this first

> **Clone only your own voice, or a voice whose owner has given you explicit permission.** Voice cloning can be used
> to deceive people. This project exists so that you can have a synthetic copy of *your own* voice. It must never be
> used to imitate someone else without their permission.

- **Your own voice, or explicit permission.** Record only yourself, or a person who has clearly agreed (ideally in
  writing) to being cloned and to how you will use the result. Never use a recording taken from a call, a video, a
  podcast or any other source of someone else's voice.
- **No impersonation, fraud or deception.** Do not use generated speech to pretend to be someone else, to trick
  people (phone scams, fake voice messages, fake endorsements), to harass, defame or mislead anyone, to bypass voice
  identification, or to produce content that is illegal where you or the listener live. If you publish generated
  speech, say that it is synthetic where the law or common decency expects it.
- **Non-commercial use, unless you have a licence.** Mimvox is free for personal, non-commercial use. For paid work
  there is a [commercial licence](https://hevlich.com/mimvox/commercial). It covers what you make in Commercial
  mode, which leaves out the OmniVoice voice model
  ([CC BY-NC 4.0](THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40), because of its training
  data), voices designed with it, and exact Ukrainian word stress. So you need another voice model there, such as
  ZONOS3-Mini (2.7 GB).
- **Follow your local law.** Rules on biometric data, voice rights, deepfakes and synthetic media differ by country and
  state. You alone decide how you use the app and you are responsible for complying with them.
- **Not legal advice.** The full text is in [DISCLAIMER.md](DISCLAIMER.md). Third-party licences are listed in
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

## Listen

Zero-shot samples (no training): a short recording of a speaker, then text the speaker never said, in the same
language. Generated by Mimvox on one RTX 4070. Your own voice gets closer still after training (RVC).

| | Clip | Text |
| --- | --- | --- |
| English: Reference | [reference.mp3](docs/samples/reference.mp3) | Five short CMU ARCTIC sentences joined into one clip: about 13 seconds of speech, the rest is pauses |
| English | [sample_en.mp3](docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Ukrainian: Reference | [reference_uk.mp3](docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Ukrainian | [sample_uk.mp3](docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| German: Reference | [reference_de.mp3](docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| German | [sample_de.mp3](docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

The English reference is from [CMU ARCTIC](http://festvox.org/cmu_arctic/), the Ukrainian and German ones are from
[FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0), with only their loudness changed.
The CMU ARCTIC recordings are Copyright (c) 2003 Carnegie Mellon University; their licence is in
[docs/samples/CMU_ARCTIC_COPYING.txt](docs/samples/CMU_ARCTIC_COPYING.txt). The reference clip is modified (five
recordings joined with short pauses).

## Features

| Feature | Description |
| --- | --- |
| **A voice from recordings you already have** | Drop audio or video of one person on **Voice** > **Record** (a voice memo, a podcast, a video): no reading and no preset. The app asks whose voice it is (a new voice, or more recordings of the selected one), cleans and joins the files, and the voice speaks at once; with three minutes or more it can also be trained. |
| **Guided recording presets** | Or read the text on screen: **Quick** (about 1 minute, usable at once with no training), **Standard** (about 6-7 minutes, trains a timbre model, the validated setup) or **Pro** (about 15-20 minutes, best similarity), with reading texts written for each of the 70 languages the speech models speak. One part at a time, with big text, one key to start and stop, automatic saving and automatic advance. |
| **Your own text** | Prefer to read something else? Paste your text and the app analyses it: word count, estimated reading time, **phoneme coverage** (which sounds of the language your text covers and which are missing), and a verdict (too short, zero-shot, trainable, great). It then splits the text into parts of about 60-90 seconds. |
| **Recording quality checks** | Every take is checked right away: duration, peak level, clipping, loudness, noise floor, signal-to-noise ratio and silence. You get a plain verdict (ok, warn, bad) with advice such as "Too quiet: speak closer to the mic", so you re-record before training, not after. |
| **Background noise removal** | A fan, hum, the street or people talking nearby are removed while you record (DPDFNet2, on the processor, no graphics card needed). Each take has an **Original \| No noise** switch, so you choose which one trains the voice and becomes the reference clip. The optional **Better noise removal** part (Inworld Voice Isolator) gives cleaner copies. |
| **One-click training** | Press **Start training** on **Voice** > **Train**. The app prepares the dataset, extracts features, trains the timbre model, builds its index, shows progress and an estimated time, and can be cancelled. The number of epochs is chosen from the length of your recording. |
| **Fast streaming generation** | Type text in English, Ukrainian or another supported language and press **Generate**. Long text is split into segments and each segment plays as soon as it is ready, while the rest is still being generated. The models stay loaded while you work, so the second phrase is much faster than the first. |
| **Speech marks** | Write `[laugh]`, `[sigh]`, `[oh]`, `[ah]` or `[hmm]` for a sound, `[whisper]`, `[shout]`, `[sad]`, `[happy]` or `[angry]` for the style of the rest of a sentence, and `[slow]` or `[fast]` for its speed. The **Marks** button on Speak inserts them, highlights them and says which ones the chosen model uses. The same marks work in Book, Edit, the API and MCP. |
| **The app in your language** | Every screen, the speech engine's messages and the release notes are in English, Ukrainian, Russian, German, French, Spanish, Italian, Japanese, Simplified Chinese, Brazilian Portuguese, Korean, Hindi, Turkish, Polish, Indonesian and Czech. The flag in the top bar switches the language; the first start picks the system's. |
| **Light when idle, safe when full** | The models load when they are needed and leave memory after 10 idle minutes: an idle Mimvox keeps about 0.3 GB of RAM and nothing on the graphics card. Each model process is fenced to the memory that is free, so a generation that does not fit stops with a plain message; it cannot run the computer out of memory. |
| **Audiobooks** | Open a book (EPUB, DOCX, ODT, FB2, PDF with text, TXT in any encoding, Markdown, HTML, RTF, subtitles) and **Book** mode reads it in your voice, one file per chapter (WAV, MP3, ...; optionally one M4B with chapter marks). Chapters are found from the book's structure and can be ticked, renamed, split or joined. Whole sentences, pauses that follow the punctuation, every chapter levelled to the same loudness. Pause and resume at any time, even after closing the app; progress shows the chapter, the time left and the speed. Short text files open straight in Speak. **One, two or three voices:** a local language model (Gemma 4, optional) finds who says each line, and the narrator, the men and the women read in their own voices, yours or generated for the book. |
| **Native English accent** | A voice recorded in Ukrainian (or any other language) would speak English with your accent. **Native (American)**, the default when the reference clip is not English, has a native US speaker from the public CMU ARCTIC corpus say the text, then gives it your timbre: with no training at all, from your reference clip (Chatterbox zero-shot voice conversion, installed by setup), or, once the voice is trained, with your own voice model at your pitch, which is closer to you. Also in Edit's Translate & dub and Re-speak into English. |
| **Redub a video, music kept** | Drop a video on **Edit** and it translates and dubs it (or re-speaks it, or converts the voice) in your voice, then writes a copy of the video with the new voice: the original music and sound effects are separated from the old voice and kept under yours, at the original balance, and the picture is copied without re-encoding. Or save the audio only. |
| **History and export** | Every result is saved as one file in the format you pick (WAV by default, or MP3, FLAC, OGG, Opus, M4A, AIFF). Play it again, or export it to another format. |
| **Several voices** | Keep more than one voice (for example "Studio" and "Casual"), rename or delete them, and see how much data each one has. |
| **Import an RVC model** | Already have an RVC or Applio model (`.pth`, optional `.index`) of your own voice, or of someone who agreed? **Import voice model…** turns it and a short clean clip into a trained voice, with no training. |
| **Two sliders** | **Expressiveness** and **Voice match**. The validated defaults are already set; you do not need to touch anything else. |
| **Local API and MCP** | Turn on **Settings** > **API** and other programs use Mimvox over HTTP: OpenAI-compatible speech and transcription endpoints, every engine method, live progress and an interactive reference at `/docs`. `mimvox-mcp` lets Claude and other AI assistants speak in your voice and read books. `mimvox-server` runs it all without the window. See [Local API and MCP](#local-api-and-mcp). |
| **Private by design** | No account, no cloud, no telemetry. Setup downloads the models once; after that the app works offline. The only request of its own is a check for a new version at launch (it can be turned off). One exception: with a commercial licence, the app asks the licence server when Commercial mode is switched on, when a licence is loaded or moved, and when the app starts with Commercial mode chosen. It sends the licence file (with your name and licence number), a random computer id, the app's version, and whether you want to move the licence. |
| **Marked as AI-made** | Every voice Mimvox generates carries a mark in its sound, made of very small changes in loudness, that says it came from Mimvox, and its files an "AI-generated with Mimvox" tag, so speech made with it can be told apart from a real recording. **Settings** > **Check a file** looks for the mark in an audio or video file. |
| **Exact Ukrainian stress** | An optional part (1.9 GB) reads Ukrainian from phonemes with the stress written in: a dictionary and the grammar of the sentence decide every word, and that is what is spoken (HolosTTS). Without it, Ukrainian is spoken by OmniVoice as before. |
| **More voice-cloning models** | Five optional parts add other models to choose from in Speak and Book: VoxCPM2 (6.6 GB, 30 languages, stays closest to your voice in another language), Chatterbox (4 GB, 23 languages, very close to your voice in English), ZONOS3-Mini (2.7 GB, 43 languages, can whisper, shout and sound sad, happy or angry), dots.tts (5.9 GB, 53 languages) and Qwen3-TTS (8.9 GB, 10 languages, also makes new voices from a description). VoxCPM2 is about 7 times slower than OmniVoice, Chatterbox and Qwen3-TTS about 3 times and dots.tts about 2 times; ZONOS3-Mini is faster than OmniVoice. |
| **Updates from inside the app** | A new version shows a banner: **Update** downloads it, checks its signature and installs it when you close the app or press **Restart now** (Windows, macOS, AppImage; a `.deb` gets a link to the download page). The version in the header opens the **Updates** window: every version with its notes, **Check for updates**, and any version to install, older ones too. |

---

## How it works

```
 your recording ──► reference clip (15-30 s) ──┐
                                               ▼
 typed text ──► OmniVoice (zero-shot TTS, 70 languages, speaks like you from the reference clip)
                                               │  24 kHz speech
                                               ▼
                    RVC timbre model trained on your recording (Applio)
                                               │  40 kHz, resampled to 44.1 kHz
                                               ▼
                                     speech in your voice
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)) is a zero-shot text-to-speech model. From a short
   reference clip of you it speaks any text, in 70 languages, in a similar voice. That alone is the *Quick*
   preset: no training at all. It replaced IndexTTS-2.5 (English and four more languages only): on the same English
   text and voice it was as clear, closer to the speaker and about four times faster with less than half the memory.
2. **RVC** (Retrieval-based Voice Conversion, trained with [Applio](https://github.com/IAHispano/Applio)) is then
   trained on your longer recording. It converts the zero-shot speech so its timbre is closer to yours. Measured with a
   speaker-similarity score (ECAPA), RVC lifts an English paragraph from about 0.81 to about 0.94, where 0.93 is the
   score of your own real recordings against each other. For other languages than the one you recorded in, the RVC
   index is used at a lower rate so the words stay clear. Details: [docs/performance.md](docs/performance.md).
3. **A persistent engine.** The app starts a Python engine once (a child process). The engine loads OmniVoice, and
   the RVC worker for a trained voice, when they are first needed and keeps them in GPU memory while you work, so the
   first sound of a phrase comes after about 1-3 s; after 10 idle minutes they leave memory and the next phrase loads
   them again (about 10 s). The app and the engine talk
   JSON lines over stdin/stdout: [docs/protocol](docs/protocol/README.md).
4. **The app** is written in Rust on [Rune](https://github.com/anomalyco/rune), with microphone capture and playback
   through `cpal` and `hound`. The UI never blocks and never polls: engine messages and audio arrive as events.

More: [docs/architecture.md](docs/architecture.md).

---

## Requirements

| | |
| --- | --- |
| **GPU** | **NVIDIA GPU with 8 GB of VRAM or more recommended** (Windows and Linux). It was developed and measured on an RTX 4070 with 12 GB. What each model takes is in [Platforms and hardware](#platforms-and-hardware). |
| **AMD GPU** | **Less tested than NVIDIA; new on Windows.** A Radeon card that the ROCm builds of PyTorch support (RX 6000 or newer), with 8 GB of VRAM or more. Setup finds it and installs the ROCm builds of PyTorch; a separate ROCm install is not needed. On Linux your user needs access to `/dev/kfd` (the `render` and `video` groups); tested on an RX 9070 XT. On Windows keep the AMD driver up to date. |
| **Intel GPU** | **Tested on Windows, not on Linux yet.** An Intel Arc card (A or B series) or a Core Ultra processor with Arc graphics, on Windows or Linux. Setup finds it and installs the XPU builds of PyTorch. Keep the Intel graphics driver up to date; on Linux setup names the Level Zero package to install when it is missing. RVC (voice training and trained voices) also runs on the GPU, and any part that cannot use the Intel card falls back to the processor and the app says so. |
| **macOS** | Apple Silicon through MPS, validated on a MacBook Pro with M5 Pro. Intel Macs are not supported. |
| **Processor only** | Works, slowly: a short sentence takes about 1-4 minutes. about 12 GB of RAM for OmniVoice and 16 GB for VoxCPM2 (a guide, see the table); with 8 GB Chatterbox speaks; ZONOS3-Mini is the fastest here, about 0.6 s of work for a second of speech on a desktop processor (see [Platforms and hardware](#platforms-and-hardware)). |
| **Disk space** | **13 to 70 GB** (with an AMD card on Linux 22 to 88 GB), depending on what you install: about 13 GB for the speech engine and one voice model, 70 GB with everything, plus ~0.1 GB per voice. The setup screen shows each part with its size. Setup asks where to install (default: the local app data folder) and needs that much plus 4 GB free (`--force` skips the check); `setup --move-to <dir>` moves an existing install. An older install's `runtime/index-tts` (IndexTTS, ~19 GB) is no longer used: setup offers to delete it (`--remove-indextts`). |
| **Microphone** | Any decent microphone; a headset or a desk microphone 15-20 cm from your mouth works. See the [recording guide](docs/recording-guide.md). |
| **Network** | Needed once, during setup, to download the toolchains, the runtime and the models (several GB from Hugging Face). |
| **Language** | Speech in 70 languages (the language of the text is a setting). You can record in English; for the most natural accent in another language, a short reference clip in that language helps. |

---

## Quick start

1. Download the installer for your system from the
   [latest release](https://github.com/tarpetos/mimvox/releases/latest): Windows (`setup.exe`), macOS
   (`.dmg`, Apple Silicon), Linux (`.AppImage`, or `.deb` for Debian and Ubuntu); Windows and Linux on x64.
2. Start Mimvox, choose what to install and press **Run setup**. The app installs the speech engine and the models
   by itself, with a progress list in its window: about 13 GB for speech with one voice-cloning model, about 33 GB
   with voice training, translation, native accent and music removal too. A part left out installs later in one click,
   on the screen that needs it.
3. Drop recordings you already have on **Voice** > **Record**, or choose a preset (or paste your own text) and read
   it. Start typing; **Voice** > **Train** makes a closer copy of the voice.

The [usage guide](docs/usage.md#1-install-and-first-start) covers the details (the first-run warnings of unsigned
installers, the install location, updates).

### From the source code

For working on Mimvox itself:

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

The setup script also installs the toolchains the app is built with (Rust, a C/C++ compiler), builds the two Python
environments (the speech engine, and Applio), downloads the models and writes `runtime.toml`. It can be run
again at any time; it skips what is already done.

## Usage

The [usage guide](docs/usage.md) walks through the whole app step by step: setup and the data folder, recording
(presets, your own text, microphone, importing files), voices and reference clips, training with pause and resume,
speaking in other languages, Edit (translate and dub a video, convert, re-speak), tips for quality and
troubleshooting.

## Local API and MCP

Other programs and AI assistants can use Mimvox too, on this computer or your local network. Both are off until you
turn them on, and everything still runs on your computer.

- **Local HTTP API:** OpenAI-compatible speech and transcription endpoints (`POST /v1/audio/speech`,
  `POST /v1/audio/transcriptions`), every engine method over `POST /rpc` (voices, speech, audiobooks, Edit, training),
  live progress over `GET /events` (Server-Sent Events), and file upload and download over `/files`.
- **MCP server:** `mimvox-mcp` lets Claude Desktop, Claude Code and other Model Context Protocol clients list your
  voices, speak text and get the audio back, read a document as an audiobook, pause and resume it, follow long jobs,
  move files to and from the API and call any engine method.

**Turn it on.** Press the status button at the top right (*Ready*) to open **Settings**, unfold **API** and press
**Turn on API**: the app serves it on `http://127.0.0.1:8765` while it is open. Without the window, run
`mimvox-server` instead (installed next to the app: `mimvox-server.exe` in the install folder on Windows,
`/usr/bin/mimvox-server` from the `.deb`, `Mimvox.app/Contents/MacOS/mimvox-server` on macOS, or
`./Mimvox.AppImage serve`). One engine runs per data folder, so close the app first.

**Docker.** `ghcr.io/tarpetos/mimvox` runs the API and the MCP server without a window; see [In
Docker](docs/usage.md#in-docker).

**Token and network.** Programs on this computer need no token unless **Require token** is on; web pages in a browser
never get in without one. **Local network** makes the API reachable from other computers and always needs the token,
sent as `Authorization: Bearer <token>`. Settings shows and copies it; `mimvox-server token show` prints it.

**Docs.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) is an interactive reference of every endpoint and
engine method, where you can try them; `/openapi.json` is the same as an OpenAPI 3.1 file.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "Hello! This is my own voice."}' \
  -o hello.mp3
```

OpenAI's client libraries work with the base URL `http://127.0.0.1:8765/v1` and the token as the API key (any key
while no token is required). `voice` is a voice's name or id; `response_format` can be `mp3`, `wav`, `flac`,
`opus`, `aac` or `pcm`.

**MCP.** With the API on, add `mimvox-mcp` to your assistant. Claude Desktop (Settings, Developer, **Edit Config**):

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

On macOS the command is `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, from the `.deb` `/usr/bin/mimvox-mcp`,
and with the AppImage its own path with `"args": ["mcp"]`. Claude Code: `claude mcp add mimvox -- <that path>`. On
this computer `mimvox-mcp` finds the token by itself; for another computer pass `--url http://<address>:8765` and
the token in `MIMVOX_API_TOKEN`. Then ask, for example, "Read this paragraph in my voice and save it as MP3".

The [usage guide](docs/usage.md#settings-the-local-api) has the details: every setting, configs for each system, the
headless server and the MCP tools. The same consent and licence rules apply to everything made through them.

## Build

Installers for the desktop app are made by the scripts in `scripts/build/`, one per operating system (the files are
named `build-*.sh` and `build-*.ps1`); the output goes to `dist/`. Read the header of each script for its options.
The packaging configuration is `crates/desktop/Packager.toml`, the icons are in `tools/release/icons/`.

The models are large and carry their own licences, so they are downloaded by setup on each user's computer
rather than being bundled; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

## Project layout

```
crates/desktop/        Rust desktop app, the mimvox binary (Rune UI, microphone and playback)
  src/audio/           capture and playback (cpal, hound)
  src/ui/              screens: onboarding, record, train, voices, speak (with its Book mode, book.rs), redub
crates/engine-client/  engine process client and protocol types (shared by the app and the server)
crates/api/            local HTTP API over the engine protocol (the app serves it from Settings, or mimvox-server)
crates/server/         mimvox-server: the HTTP API without the window
crates/mcp/            mimvox-mcp: an MCP server for AI assistants, a client of the HTTP API
engine/                Python engine (mimvox_engine), runs in the engine virtualenv
  src/mimvox_engine/
    server.py          JSON-lines server
    tts.py, rvc.py     generation pipeline and RVC client (rvc_worker.py runs in the Applio venv)
    textimport.py      documents to clean text and chapters (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  audiobooks: the resumable book job; segmentation, pauses and levels for narration
    backends/          speech model: OmniVoice worker, text normalization (numbers, abbreviations)
    dataset/           recording checks, text analysis, dataset management
    training/          RVC training driver
presets/<lang>/        the guided reading texts (Quick, Standard, Pro) per language: en uk de fr es pl ro
tools/setup/           setup.py (run by the app on first start, and by setup.sh / setup.cmd for developers)
tools/release/         icons and release helpers
scripts/build/         installer builds per operating system
docs/                  architecture, recording guide, performance, screenshots
```

Where your data lives (voices, datasets, trained models, generated audio) is described in
[docs/architecture.md](docs/architecture.md#data-layout).

---

## Screenshots

<!-- The screenshots are produced from the real app by the UI build; see docs/screenshots/. -->

| Voice > Record | Voice > Train |
| --- | --- |
| ![Recording a part of the Standard preset](docs/screenshots/record.png) | ![Training progress](docs/screenshots/train.png) |

| Speak | Voices |
| --- | --- |
| ![Typing text and playing it in your voice](docs/screenshots/speak.png) | ![Your voices](docs/screenshots/voices.png) |

| Book | Book in three voices |
| --- | --- |
| ![Reading a book into an audiobook, chapter by chapter](docs/screenshots/book.png) | ![A voice for the narrator, the men and the women, the speakers found by a local model](docs/screenshots/book-voices.png) |

| Edit | Subtitle video |
| --- | --- |
| ![A video dubbed into English in your voice](docs/screenshots/redub.png) | ![Subtitles over your photos, each starting at its own time](docs/screenshots/redub-subtitles.png) |

| Design | Design takes |
| --- | --- |
| ![Making a new voice from gender, age, pitch and accent](docs/screenshots/design.png) | ![Takes of new voices, one being kept as a voice](docs/screenshots/design-takes.png) |

| Export as video | Settings |
| --- | --- |
| ![Export as: a video with subtitles over photos](docs/screenshots/usage-export-video.png) | ![Settings: the optional parts of the speech engine](docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Settings: the local API for scripts and AI assistants](docs/screenshots/usage-settings-api.png) | |

---

## Troubleshooting

| Problem | What to do |
| --- | --- |
| **A model download stops with a timeout or a Hugging Face connection error.** The model files are large (several GB). | Run setup again: downloads resume and finished files are skipped. If your connection to huggingface.co is slow or filtered, set `HF_ENDPOINT` to a mirror, or `HF_HUB_DOWNLOAD_TIMEOUT=120` for a longer timeout, and retry. |
| **"Not enough free GPU memory" or "not enough free memory (RAM)".** Mimvox gives each model only the memory that is free, and stops a job that does not fit instead of letting the computer run out. | Close other programs that use the graphics card or a lot of memory (games, video, browsers with hardware acceleration, other models) and try again. 8 GB of video memory is the practical minimum; 12 GB is comfortable. Do not train while generating. |
| **"... cannot run now: there is not enough free RAM / the graphics card does not have enough free memory".** A model did not fit in what was free at that moment (other programs, or a model too big for this computer); it was unloaded and nothing else stopped. The sentence names the model and how much was free. | Close programs that use the graphics card or a lot of memory and try again, or pick another model in the Model menu (Chatterbox runs on a 4 GB card or 8 GB of RAM). |
| **The first phrase takes a long time.** | The first phrase loads the models (RVC alone takes about 16 s cold against 1.7 s warm). Later phrases are much faster. After 10 minutes without use the models leave memory, so the first phrase after a break loads them again (about 10 s). |
| **My recording is "too quiet".** | Move the microphone to 15-20 cm from your mouth, raise the input level in your system's sound settings, and record again. Avoid laptop microphones far from you. |
| **My recording is "clipping" or "too loud".** | Move the microphone further away, lower the input level, and do not speak straight into it (use it slightly to the side to avoid plosives). Re-record that part. |
| **The voice has a foreign accent in another language.** | OmniVoice carries the accent of the reference clip into the target language: an English reference gives Ukrainian with a slight English colour. Put a 7-12 s clip of you speaking that language as `reference_<lang>.wav` (for example `reference_uk.wav`) in the voice's folder; it is used for that language. For English there is also **Accent: Native (American)** (no training needed; see the usage guide). |
| **"Native (American)" is greyed out for an untrained voice.** | The zero-shot voice converter (Chatterbox) is not installed. Close the app and run setup again (it adds about 1.1 GB), or train the voice. |
| **The voice sounds like gibberish or the wrong language.** | Check that the language setting matches the text. In a language you did not record in, keep *Voice match* moderate: a high RVC index pulls the sounds towards your recorded language (the engine already caps it at 0.3 there). |
| **Some tiny slices warn that the pitch extractor (rmvpe) fell back to CPU during training.** | Harmless. A few very short slices cannot run on the GPU and are processed on the CPU instead. |
| **MP3 export sounds wrong or fails.** | RVC produces 40 kHz audio, which MP3 cannot store. The app resamples to 44.1 kHz first; if you export yourself, do the same. |
| **The result does not sound enough like me.** | Use the **Standard** or **Pro** preset (the Quick preset is zero-shot only), keep the room and the microphone the same for all parts, and raise *Voice match*. See the [recording guide](docs/recording-guide.md). |

Something else? Ask in [Discussions](https://github.com/tarpetos/mimvox/discussions) or on [Discord](https://discord.gg/Vkcd8dRpQe), or [open an issue](https://github.com/tarpetos/mimvox/issues/new/choose) for a bug.

---

## Documentation

| Page | What it covers |
| --- | --- |
| [Usage guide](docs/usage.md) | Every screen step by step, Settings, the local API and MCP, troubleshooting |
| [Architecture](docs/architecture.md) | App, engine and RVC worker, data layout, protocol summary |
| [Recording guide](docs/recording-guide.md) | Microphone, room, distance, levels, presets, how much data you need |
| [Performance](docs/performance.md) | Measured speed, training time and similarity scores |
| [Test of the licence mark](docs/mark-test.md) | How well the licence number in the sound survives copies, and what breaks it |
| [Engine protocol](docs/protocol/README.md) | The app <-> engine protocol |
| [DISCLAIMER.md](DISCLAIMER.md) | Consent and responsibility |
| [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md) | The licence for paid work |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | Licences of the software and models used |
| [CHANGELOG.md](CHANGELOG.md) | What changed |

## License

Copyright 2026 [tarpetos](https://github.com/tarpetos). All rights reserved except as granted by the license.

The source code is available under the [PolyForm Noncommercial License 1.0.0](LICENSE.md): you may use, change and share it
for any **non-commercial** purpose (personal use, study, research, hobby projects, and use by charities, schools and
public institutions). **Paid work made with the app needs the [commercial licence](COMMERCIAL-LICENSE.md)**: $29 + VAT
once, no expiry, [sold here](https://hevlich.com/mimvox/commercial). It does not cover commercial use of the source
code; ask the author about that. Contributions are accepted under the terms in [CONTRIBUTING.md](CONTRIBUTING.md).

Third-party components and the models setup downloads keep their own licences: see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Responsible use: [DISCLAIMER.md](DISCLAIMER.md). Questions and bug
reports: open an issue on the project's GitHub page.
