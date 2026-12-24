# Using Mimvox

This guide walks you through the app from installation to your first dubbed video. It describes what you see on screen
and what happens behind it, with concrete examples. For the background (how the parts fit together, measured speed)
see [architecture.md](architecture.md) and [performance.md](performance.md); for microphone and room advice see the
[recording guide](recording-guide.md).

> **Consent first.** Clone only your own voice, or the voice of a person who has given you explicit permission. The free
> app is for non-commercial use only; paid work needs a [commercial licence](#commercial-mode). Read
> [DISCLAIMER.md](../DISCLAIMER.md) before you record anything.

## Contents

1. [Install and first start](#1-install-and-first-start)
2. [The window at a glance](#2-the-window-at-a-glance)
3. [Record](#3-record)
4. [Voices](#4-voices)
5. [Train](#5-train)
6. [Speak](#6-speak)
7. [Edit](#7-edit)
8. [Tips for quality](#8-tips-for-quality)
9. [Troubleshooting](#9-troubleshooting)
10. [Your data folder](#10-your-data-folder)
11. [Consent and licences](#11-consent-and-licences)

---

## 1. Install and first start

### What you need

- An **NVIDIA GPU with 8 GB of video memory or more** is recommended (Windows or Linux); what each model takes is in
  the README's [Platforms and hardware](../README.md#platforms-and-hardware). On a Mac, Apple Silicon works
  through MPS (validated on a MacBook Pro with M5 Pro). Without a supported GPU the app still runs on the CPU, but training a voice takes many
  hours and speech is generated several times slower than real time. Intel Macs are not supported.
- Free disk space on the drive you install to: about **13 GB** for the speech engine and one voice model, about
  **70 GB** for everything (22 and 88 GB with an AMD card on Linux), plus 4 GB to spare. The setup screen shows the size of each part.
- A microphone, and an internet connection for the one-time setup. After setup the app works offline.

### Install the app

Download the installer for your system from the [latest release](https://github.com/tarpetos/mimvox/releases/latest):

| System | File | How to install |
| --- | --- | --- |
| Windows (x64) | `mimvox_<version>_x64-setup.exe` | Run it. No administrator rights needed. |
| macOS (Apple Silicon) | `Mimvox_<version>_aarch64.dmg` | Open it and drag **Mimvox** into **Applications**. |
| Linux (any distribution) | `mimvox_<version>_x86_64.AppImage` | Make it executable (`chmod +x`), then run it. |
| Debian, Ubuntu | `mimvox_<version>_amd64.deb` | `sudo apt install ./mimvox_<version>_amd64.deb` |

The installers are not signed with a paid certificate yet, so the system warns the first time:

- **Windows:** "Windows protected your PC": press **More info**, then **Run anyway**.
- **macOS:** "Mimvox cannot be opened": right-click the app in Applications, choose **Open**, then **Open** again. If
  macOS still refuses, run `xattr -dr com.apple.quarantine /Applications/Mimvox.app` once.

On Windows, the folder page also has **Create a desktop shortcut** and **Add to the Start menu** (both ticked).

**Uninstalling on Windows** (Settings > Apps, or the Start menu entry) asks what to remove:

| Choice | What goes | What stays |
| --- | --- | --- |
| **Only the app** (default) | the app | the speech engine, your voices, results and settings: installing again continues where you left off |
| **The app, the speech engine and its models** | the app, `runtime/`, `cache/`, `tmp/` | your voices, recordings, results and settings |
| **Everything** | all of the above, plus your voices, recordings, trained models, results, audiobooks and settings | anything else you keep in that folder |

It removes only what Mimvox made in the data folder. A scripted `unins000.exe /VERYSILENT` keeps all data;
`/REMOVE=0`, `1` or `2` picks a choice without the window.

### First launch: setup in the app

The installer holds only the app (about 15-30 MB). The speech engine and the models you choose (13 to 70 GB) are
installed by the app itself on the first start, in its window; there is no script to run and no terminal.

![The welcome screen and the engine status](screenshots/usage-onboarding.png)

1. **Engine and device** says *Runtime missing*.
2. **What to install.** Choose the parts you want; everything is ticked at first, **Only what is required** keeps
   the speech engine and one voice-cloning model, **Everything** ticks all again. At least one of the six
   voice-cloning models stays ticked; the languages Speak, Book and Edit offer are the ones the installed models speak:

   | Part | Size (about) | Gives you |
   | --- | --- | --- |
   | **Speech engine** (always) | 9.7 GB | the engine and Whisper, which the voice models and Edit use |
   | OmniVoice | 3.3 GB | Voice cloning in 70 languages |
   | VoxCPM2 | 6.1 GB | Voice cloning in 30 languages, closest to your voice in other languages |
   | Chatterbox | 3.8 GB | Voice cloning in 23 languages, very close to your voice in English |
   | ZONOS3-Mini | 2.7 GB | Voice cloning in 43 languages, faster than OmniVoice on an RTX 4070; can whisper, shout and sound sad, happy or angry |
   | dots.tts | 5.6 GB | Voice cloning in 53 languages, about 2 times slower than OmniVoice |
   | Qwen3-TTS | 8.9 GB | Voice cloning in 10 languages and new voices from a description, about 3 times slower than OmniVoice |
   | Voice training | 5.3 GB | Voice > Train; voice match and Edit's Convert voice for trained voices (Applio/RVC) |
   | Translation | 1.6 GB | Edit's Translate & dub (Hy-MT3 1.8B) |
   | Better translation | 5.4 GB | fewer mistranslations (Hy-MT3 7B); installed only with an NVIDIA, AMD or Intel GPU |
   | Native accent | 1.1 GB | English with a native accent, and Edit's Convert voice, for voices that are not trained (Chatterbox's voice converter; its file is shared with the Chatterbox module) |
   | Music removal | 0.9 GB | Edit keeps a video's background music; clean references from videos (Mel-Band RoFormer) |
   | Better noise removal | 0.3 GB | cleaner **No noise** takes (Inworld Voice Isolator); not ticked at first; needs a graphics card |
   | Omnilingual ASR | 3.9 GB | right transcripts in 19 languages Whisper writes down badly (Georgian, Burmese, Khmer, Lao, Hebrew, Indian languages and others): better voices made from such a sample and Edit's transcripts in them; not ticked at first |
   | Ukrainian speech | 1.5 GB | Ukrainian with exact word stress in Speak, Book and Edit (HolosTTS) |
   | Character voices | 7.3 GB | men and women of a book in their own voices (Gemma 4 12B finds who speaks) |

   A part left out can be added later in one click: Voice > Train shows **Install** when voice training is missing,
   Edit under **Mode** for Translate & dub and Convert voice, and the same small **Install** appears next to Native
   accent, Voice match, "Keep background music", "Remove background music", on Speak with Ukrainian, "Exact
   Ukrainian stress" and, where a voice's sample or Edit's spoken language is one of those 19 languages, Omnilingual
   ASR. It installs in the background with its
   progress on that screen, and the engine restarts by itself when it is done.

   **Modules:** open **Settings** (the status button at the top right, *Ready*) > **Modules** to see every optional
   part with its size and state.
   **Install** adds a missing one, **Turn off** keeps its files but stops using it (for example to compare Ukrainian
   with and without exact stress), **Turn on** brings it back, and **Remove** deletes it to free the disk. The last voice-cloning model cannot be turned off or removed. Turning a
   part on or off restarts the engine, so it waits while a book is read, a voice trains or speech is made.
3. **Install location** is where everything goes (the data folder). The default:

   | System | Default data folder |
   | --- | --- |
   | Windows | `%LOCALAPPDATA%\mimvox` |
   | macOS | `~/Library/Application Support/mimvox` |
   | Linux | `~/.local/share/mimvox` (or `$XDG_DATA_HOME/mimvox`) |

   Edit the path or press **Change location…** to install on another drive; the free space there is shown below the
   field; it turns yellow when the drive has less room than the chosen parts need.
4. Press **Run setup**. The card shows the steps with a progress bar and what setup is doing right now; **Show
   details** opens its log. The GPU is found by itself (NVIDIA: CUDA; AMD: ROCm; Intel Arc: XPU; Apple Silicon:
   MPS; otherwise the CPU).
5. When setup is done the engine starts by itself: the status button at the top right says *Starting engine…*, then
   *Loading models…*, then **Ready**, and the card shows your device. Press **Get started**.

**Cancel** stops setup; **Run setup again** continues where it stopped (every step skips what is already there and an
interrupted download resumes), so a lost connection costs nothing. Closing the app stops a running setup the same
way. Setup asks for no administrator rights: where ffmpeg is missing it downloads it itself.

On a computer without a GPU the card says that training would take many hours, while a quick (zero-shot) voice still
works.

### From the source code (developers)

Working on Mimvox itself, set up the repository with the setup script instead: it also installs the toolchains the
app is built with (Rust, a C/C++ compiler, the system packages on Linux) and asks where to put the data folder.

```bash
./setup.sh          # Linux and macOS
.\setup.cmd         # Windows
cd crates/desktop && cargo run --release
```

The script installs `uv` if it is missing, then runs `tools/setup/setup.py` (the same program the app runs). Useful
options (all of them: `./setup.sh --help`):

| Option | What it does |
| --- | --- |
| `--data-dir DIR` | Install into `DIR` without asking. |
| `--yes` | Do not ask for confirmation (then `--data-dir` is required). |
| `--cpu` | Set up the CPU backend even when a GPU is present; later runs (the app's included) keep it. |
| `--gpu` | Use the GPU again after a `--cpu` install. |
| `--backend cuda\|rocm\|xpu\|cpu` | Install that backend without looking for a GPU, for a card setup does not find. |
| `--quick-check` | Verify an existing install, download nothing. |
| `--move-to DIR` | Move an existing install to `DIR` (see below). |
| `--better-translation no` | Leave out the better translation model (Hy-MT3 7B); `yes` adds it also without a GPU. |
| `--components LIST` | Install exactly these parts (`speech`, at least one voice-cloning model of `omnivoice,voxcpm,chatterbox,zonos,dots,qwen`, and any of `training,translation,better_translation,native_accent,music_removal,better_noise_removal,omniasr,ukrainian`); later runs keep the same set. |
| `--add LIST` | Add parts to an existing install. |
| `--remove LIST` | Delete these optional parts from an existing install (speech and the last voice-cloning model cannot be removed). |
| `--skip-toolchain` | Install no toolchains or system packages (the app's own setup runs this way, with `--gui`). |

### Moving the data folder later

To move everything (runtime, models and your voices) to another drive:

1. Open **Settings** (the status button at the top right) and unfold **Data folder**. It shows the current folder
   and the free space on its drive.
2. Press **Move data…** and pick an empty folder.
3. The app shows how much it will move and the free space on the new drive, then asks you to confirm. The voice engine
   stops while the files are copied and starts again afterwards. Nothing is deleted from the old folder until the copy
   is complete and checked; if the move fails, your data stays where it was and keeps working.

In a repository checkout the same can be done from a terminal while the app is closed: `./setup.sh --move-to <new
folder>` (or `setup.cmd --move-to <new folder>` on Windows). An interrupted move resumes when you run the same command again. A data folder
fixed by the `MIMVOX_DATA` environment variable cannot be moved from the app.

---

### Updates

An installed app checks once per launch whether a newer version exists. If one does, a banner under the header says
so: **What's new** opens the Updates window, **Skip this version** hides it for good, **Later** until the next launch,
and **Update** downloads it in the background. The download is checked against the project's signature before it is
kept; then **Restart now** installs it and starts the new version (a running training or book pauses and continues
afterwards), or it installs by itself when you close the app.

| Installed from | How it updates |
| --- | --- |
| Windows setup `.exe` | the installer runs with only a progress bar, then the app starts again |
| Linux AppImage | the new AppImage replaces the file you started (a name with the old version, as downloaded, gets the new version) |
| macOS `.dmg` | the new Mimvox.app replaces the one in Applications |
| Linux `.deb` | apt installs the new version from the package source the `.deb` adds; no password is asked |

Your voices, results and the engine runtime are not touched by an update. When a new version needs newer engine
packages or models, a second banner says **This version needs a setup update**: **Run setup** runs setup again into
the same data folder, which installs only what changed, and the engine restarts by itself when it is done. To turn the check off, set
`"check_updates": false` in `settings.json` in your data folder.

The version next to **Mimvox** in the header opens the **Updates** window (when a newer version is waiting, its rim
glows in and out). On the left are the versions you can install, the newest at the top, marked **New** or **Installed**. On the
right are the chosen version's notes and what you can do with it: **Update to …** for a newer one, **Install …** for
an older one, or nothing for the one you have. An older version downloads, is checked and installs the same way. Your
voices, results and settings stay, and the older version offers the newest one again when it starts. When a version's
notes have a **Breaking changes** section, the versions before it are no longer in the list once you have it: they
cannot work with what the new one brought. **Check for updates** asks for the newest version at once, even one you skipped. **Release page** opens the version on GitHub. A
`.deb` install offers only the newest version here; an older one is on its release page.

The `.deb` adds `/etc/apt/sources.list.d/mimvox.sources`, so `sudo apt update && sudo apt upgrade` and the system's own
updater bring new versions too. To turn that off, add the line `Enabled: no` to the file: later updates keep your
change, and the app then opens the download page instead. A `.deb` from before this source was added needs one more
manual install.

![The Updates window](screenshots/usage-updates.png)

## 2. The window at a glance

- **Version pill** next to **Mimvox**: opens the [Updates](#updates) window. Its rim glows in and out while a newer
  version is waiting.
- **Tabs** in the middle of the header: **Voice**, **Speak**, **Edit**, **Design**. Voice holds Record and Train: the
  **1 Record | 2 Train** switch at its top picks one. While a voice trains, the Voice tab shows the progress (for
  example *Paused 115/300*).
- **Personal | Commercial** on the right: the mode, see [Commercial mode](#commercial-mode). In a narrow window it can
  be one button that names the current mode.
- **Status button** on the right, with a sliders icon: the engine's state, *Ready*, *Loading models…*, *Training ·
  speech paused*, *Models missing* or *Engine stopped*; hover it for the device and the models.
  In a narrow window only its dot and icon stay. Press it to open **Settings**: the app's settings, in folded
  sections: **Modules** (see [First launch](#first-launch-setup-in-the-app)), **Data folder** (see
  [Moving the data folder later](#moving-the-data-folder-later)), [the local API](#settings-the-local-api),
  **Commercial licence** (see [Commercial mode](#commercial-mode)) and [Check a file](#check-a-file). The
  same engine state is at the top of Settings, with **Retry** when the engine has stopped. Settings opens on the
  section you left open, or on **Modules** when models are missing or a module the current screen needs is turned off.
- **Voice pill** at the far right: the active voice. Open it to switch voices, see whether each one is *Trained* or
  *Zero-shot*, and reach **Manage voices** (the Voices screen) or **New voice** (the start page of Voice > Record,
  set to make a new voice).
- **Dropping files** anywhere on the window works on every screen. Recordings dropped on the start page of Voice >
  Record, on Speak or on Voice > Train are somebody's voice: a dialog asks whether they are **a new voice** or **more
  recordings of the active one** (see [Use recordings you already have](#use-recordings-you-already-have)). While a
  reading is open on Voice > Record they become the current part's take, on Voices they build a reference from media
  for the active voice, and on Edit a single file is the file to redub.
- **The window** opens where and as large as you closed it, and on the tab you closed it on; the first time it opens
  in the middle of the main display, not maximized, on Speak. Closed maximized, it opens maximized on the same
  display.
- **The player bar** appears at the bottom of the window whenever something plays (see below).

### The player bar

Everything the app plays goes through one player: a result on Speak or Edit, Speak's live playback, Edit's
**Original** and **Result**, a reference clip or a candidate in Voices, a recorded take on Voice > Record. Only one
thing plays at a time; starting another stops the first. While something is loaded, a compact glass bar is docked along
the bottom of the window. It takes its own strip (the screen above it gets a little shorter), so it never covers a
screen's buttons, and messages pop up just above it.

![The player bar under Speak](screenshots/usage-player.png)

- **Play / Pause**, also with **Space** anywhere in the window (except while typing in a text field, which keeps its
  spaces, and on Voice > Record, where Space records). The **×** at the right end ends playback and hides the bar.
- **Video** (only for the sound of a video: Edit's original video or a video result): its picture plays as a
  thumbnail in the bar, left of the title, in step with the sound, also after a seek or a speed change, on every
  screen. Click it to show the picture large, between the window's top bar and the player; **Esc**, a click beside it,
  another tab or the **×** on it puts it back in the bar. A click on the large picture pauses or resumes. Its
  expand button (or a double-click on the picture) takes the window full screen with only the picture, hiding the
  rest of the app; **Esc** or the same button leaves full screen.
- **Volume**: the speaker button mutes and unmutes, the slider beside it sets the level (also with the arrow keys);
  Mimvox keeps both for the next start.
- The **title** of what plays (the start of the text, the file name, the clip) and where it comes from
  (*Speak · result*, *Edit · original*, *Voices · My voice*, *Record*).
- The **time** played and the total, with a **seek bar**: click or drag anywhere on it to jump. With the seek bar
  focused, the Left and Right arrow keys jump 5 seconds.
- **Loop** (the two arrows): when on, the track starts again from the beginning when it ends.
- **Speed**: 0.5×, 0.75×, 1×, 1.25×, 1.5× or 2×. The pitch stays the same, so the voice sounds like itself, only
  slower or faster (the app time-stretches the sound while it plays; switching speed takes effect at once, without
  restarting). Loop and speed stay as you set them for the next things you play, until the app is closed.
- **Space** plays and pauses while the bar has the keyboard focus (after you clicked one of its buttons). On the Voice >
  Record screen Space always starts and stops the recording.

The play buttons on the screens follow the bar: a result's button shows a pause sign while it plays, pressing it pauses
(the bar stays, with its position), and pressing it again continues. When a track has played to its end the bar
stays, so **Play** starts it again; close the bar when you are done.

While Speak is still generating (see [Streaming playback](#streaming-playback)) the seek bar is a loading bar: it
fills with the part made so far (the same share as Speak's progress), the total shows *…*, and there is no knob, so
seeking is off. When generation finishes, the knob appears where the sound is and seeking works.

### Settings: the local API

The **API** section lets scripts and other programs on your computer (or your local network) use Mimvox over HTTP while
the app is open: generate speech, list voices, call any engine method. It is off by default and stops when the app
closes. The app serves it with its own engine, so what the app does and what the API asks share one engine and wait
for each other (a second generation while one runs is refused as busy).

![Settings with the API turned on](screenshots/usage-settings-api.png)

- **Turn on API**: the first time, a short notice asks you to confirm: clone only your own voice or one whose owner
  gave you permission, the OmniVoice weights are for non-commercial use only (CC BY-NC 4.0;
  [Commercial mode](#commercial-mode) leaves them out), and anyone who can reach the address can use your voices and read
  and write files through the API.
- **Address**: **This computer only (127.0.0.1)** or **Local network** (every network interface), and the **Port**
  (8765 by default; press Enter or **Apply**). When it runs, the section says *Listening on http://…*; a port another
  program holds or a failed start says so instead.
- **Token**: hidden until you press **Show**. **Copy** puts it on the clipboard (left out of clipboard histories and
  cleared after two minutes). **New token** asks first: programs that use the current one stop working. It is the
  same token as `mimvox-server`'s, in `api/token` in your data folder; when `MIMVOX_API_TOKEN` is set, that one is
  used and shown instead.
- **Require token**: off, programs on this computer get in without it (web pages never do); on, every request needs
  it. The local network always needs it, so the switch stays on there.
- **API docs**: the link under the switch (`http://127.0.0.1:8765/docs`, or the network address) opens the interactive
  reference in your browser, where you can try every endpoint (paste the token under Authentication when one is
  needed). It works offline; `/openapi.json` is the same description for other tools.

Changes apply at once: the API restarts on the new address without restarting the engine. Use it as an
OpenAI-compatible speech and transcription server with the base URL `http://127.0.0.1:8765/v1` and the token as the API key
(`Authorization: Bearer <token>`); all endpoints are in
[the engine protocol](protocol/09-http-api.md). If `mimvox-server` already runs on the same data
folder, the app's engine cannot start and the API cannot either: stop the server, then press **Retry**.

For example, speech in a voice called *My voice* as a WAV file, and the list of voices through the engine method:

```bash
curl http://127.0.0.1:8765/v1/audio/speech -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "Hello! This is my own voice.", "response_format": "wav"}' \
  -o hello.wav
curl http://127.0.0.1:8765/rpc -H "Content-Type: application/json" -d '{"method": "voices.list"}'
```

With a token, add `-H "Authorization: Bearer <token>"`. `voice` is a voice's name or id, and `response_format` one of
`mp3` (the default), `wav`, `flac`, `opus`, `aac` and `pcm` (24 kHz, as OpenAI's). `model` is `mimvox` (the best
installed model for the language) or one of the installed models that `/v1/models` lists; `quality`, `accent`,
`voice_match`, `expressiveness` and `exact_stress` work as in the app. `/v1/audio/transcriptions` writes down the
speech of a file (`-F file=@talk.mp3 -F language=de`, as OpenAI's, with `response_format` `json`, `text`, `srt`,
`vtt` or `verbose_json`). The interactive reference at `/docs` lists every engine method with an example.

In the Mac App Store version the engine can read only files that were chosen in the app or uploaded to it. A request
that names another path on the Mac is refused with that reason; upload the file with `POST /files` and pass the path
it returns.

### Without the window: `mimvox-server`

`mimvox-server` serves the same API with no window, for a computer without a desktop or a script that starts and
stops it. It is installed next to the app and uses the same data folder, voices and token:

| System | `mimvox-server` |
| --- | --- |
| Windows | `C:\Users\<you>\AppData\Local\Programs\Mimvox\mimvox-server.exe` (the install folder you chose) |
| macOS | `/Applications/Mimvox.app/Contents/MacOS/mimvox-server` |
| Linux `.deb` | `/usr/bin/mimvox-server` |
| Linux AppImage | the AppImage itself with the argument `serve`: `/path/to/Mimvox.AppImage serve` |

```
mimvox-server                          # http://127.0.0.1:8765, this computer only
mimvox-server token show               # print the token (made when there is none)
mimvox-server --bind 0.0.0.0:8765      # the local network: run token show once first, the token is required
mimvox-server --require-token          # ask for the token on this computer too
```

`mimvox serve` with the same arguments runs it from the app (on Windows run `mimvox-server.exe`: `mimvox.exe` has
no console). `--data-dir` picks another data folder, `token new` replaces the token. Ctrl+C stops the server and its
engine. Only one engine runs per data folder, so the server and the open app cannot share one: close the app first.

With a [commercial licence](#commercial-mode), choose the mode with these commands:

```
mimvox-server licence load FILE        # use the licence on this computer; it asks first (--move: yes, without asking)
mimvox-server licence use commercial   # start in Commercial mode from now on
mimvox-server licence use personal     # start in Personal mode; the licence stays
mimvox-server licence status           # the chosen mode, then the state of the licence
mimvox-server licence remove           # take the licence off this computer
```

- `load` does not change the mode: run `use commercial` after it. A server that is running applies a change at its next
  start. Run the commands as the user the server runs as, and with the same `--data-dir`.
- Commercial mode needs a voice model that allows it: `zonos`, `dots`, `voxcpm`, `chatterbox` or `qwen`, chosen
  in `--components` [on a server](#on-a-server). Without one, `load` and `use commercial` warn you and say how to install
  one. The server still starts, with the same warning, but cannot speak.
- With Commercial mode chosen, the server does not start without a valid licence. It says why and which commands help,
  and never goes on in Personal mode instead. Without a connection it starts if the licence was confirmed on this
  computer before. A licence that moves to another computer while the server runs counts from the next start.
- In a container the commands look different, see [In Docker](#in-docker).

### On a server

A server has no screen, so install the `.deb` and set Mimvox up from the terminal instead of in the app. This needs
Python 3.12 or newer, which Ubuntu 24.04 and Debian 13 have:

```bash
sudo apt install ./Mimvox*.deb
python3 /usr/lib/mimvox/tools/setup/setup.py --yes --skip-toolchain \
  --data-dir ~/.local/share/mimvox --components speech,omnivoice
mimvox-server
```

`--components` picks the parts to install; [the table of options](#from-the-source-code-developers) lists them. With an
older Python, install [uv](https://docs.astral.sh/uv/) and write `uv run --no-project --python 3.12 python` in place of
`python3`. `sudo apt update && sudo apt upgrade` brings new versions. One may need new parts: run the same `setup.py`
command again after it.

### In Docker

The image `ghcr.io/tarpetos/mimvox` runs the API and the MCP server on a Linux x64 computer, with an NVIDIA card or on
the processor. It has no window and no web interface: use it through the API, its `/docs` page, a program that takes an
OpenAI-compatible speech server, or an AI assistant.

1. For the card, install the NVIDIA driver and the
   [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).
   Without a card, delete the `deploy` part of the file from step 2.
2. Download [compose.yaml](../docker/compose.yaml) and start it:

   ```bash
   docker compose up -d
   docker compose logs -f
   ```

   The first start downloads the speech engine and the models, about 13 GB, into the `mimvox` volume. It is ready when
   the log says `listening on http://0.0.0.0:8765`; the log also says whether the engine runs on the card or the CPU.
3. Print the token. Every request needs it:

   ```bash
   docker exec mimvox mimvox-server token show
   ```

- **Parts.** `MIMVOX_COMPONENTS` in `compose.yaml` lists what to install, separated by commas: `omnivoice`, `voxcpm`,
  `chatterbox`, `zonos`, `dots`, `qwen`, `training`, `translation`, `better_translation`, `native_accent`,
  `music_removal`, `better_noise_removal`, `omniasr`, `ukrainian`, `cast` (Character voices). Their sizes are in
  [Install and first start](#1-install-and-first-start). Change the line and run `docker compose up -d` again.
- **Network.** The port is open to this computer only. For your local network, change `"127.0.0.1:8765:8765"` to
  `"8765:8765"`.
- **AI assistants.** The MCP server is in the container: `claude mcp add mimvox -- docker exec -i mimvox mimvox-mcp`.
  It sees the container's files, so copy a recording in first: `docker cp recording.wav mimvox:/tmp/`.
- **Update.** `docker compose pull`, then `docker compose up -d`. Voices, results and models stay in the volume.
- **Commercial licence.** [Commercial mode](#commercial-mode) leaves out OmniVoice, so first list another voice model in
  `MIMVOX_COMPONENTS`, for example `omnivoice,voxcpm`, and run `docker compose up -d`. Then, in the folder of
  `compose.yaml`, load the licence file, choose the mode and start the server again:

  ```bash
  docker compose run --rm -v "<full path of the file>:/tmp/licence.mvxlic:ro" mimvox mimvox-server licence load /tmp/licence.mvxlic
  docker compose run --rm mimvox mimvox-server licence use commercial
  docker compose restart
  ```

  The container's user has the id 1000 and must be able to read the file; on Linux run `chmod a+r <file>` if it belongs
  to another user. If the server does not start because the licence is used on another computer, take it back with
  `docker compose run --rm mimvox mimvox-server licence use commercial --move`, or go on without it with
  `docker compose run --rm mimvox mimvox-server licence use personal`, then run `docker compose restart`.
- **The volume holds the licence.** A new container with the same volume keeps it. A copy of the volume carries the
  licence and the device id too: do not share one, and run `docker compose run --rm mimvox mimvox-server licence remove`
  in a copy meant for another computer.
- **The licence without compose.** Write
  `docker run --rm -it -v mimvox:/data ghcr.io/tarpetos/mimvox mimvox-server licence …`, with the volume or folder that
  the server has. For `load`, add the `-v` for the file before the image's name.
- **A folder instead of the volume.** It has to belong to user 1000: `sudo chown 1000:1000 <folder>`.

### Use Mimvox from Claude and other AI assistants (MCP)

`mimvox-mcp` lets an AI assistant that speaks the Model Context Protocol (Claude Desktop, Claude Code and others) use
Mimvox: make and train voices, speak text and get the audio back, read a document as an audiobook, redub and
subtitle files, make videos, follow long jobs, and call any engine method. It only talks to the local API, so **turn
on the API** above first (or run `mimvox serve` without the window). Consent and licence as everywhere: only your own voice or one you have permission for, and
non-commercial use unless the app runs in [Commercial mode](#commercial-mode).

It is installed next to the app:

| System | `mimvox-mcp` |
| --- | --- |
| Windows | `C:\Users\<you>\AppData\Local\Programs\Mimvox\mimvox-mcp.exe` (the install folder you chose) |
| macOS | `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp` |
| Linux `.deb` | `/usr/bin/mimvox-mcp` |
| Linux AppImage | the AppImage itself with the argument `mcp`: `/path/to/Mimvox.AppImage mcp` |

**Claude Desktop**: Settings, Developer, **Edit Config** opens `claude_desktop_config.json`; add Mimvox under
`mcpServers` and restart Claude Desktop. Windows:

```json
{
  "mcpServers": {
    "mimvox": {
      "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe"
    }
  }
}
```

macOS:

```json
{
  "mcpServers": {
    "mimvox": {
      "command": "/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp"
    }
  }
}
```

Linux (`.deb`; for the AppImage use its path as `command` and `"args": ["mcp"]`):

```json
{
  "mcpServers": {
    "mimvox": {
      "command": "/usr/bin/mimvox-mcp"
    }
  }
}
```

**Claude Code**:

```
claude mcp add mimvox -- "C:\Users\<you>\AppData\Local\Programs\Mimvox\mimvox-mcp.exe"
claude mcp add mimvox -- /Applications/Mimvox.app/Contents/MacOS/mimvox-mcp
claude mcp add mimvox -- /usr/bin/mimvox-mcp
claude mcp add mimvox -- /path/to/Mimvox.AppImage mcp
```

(add `--scope user` to have it in every project). Then ask, for example, "List my Mimvox voices" or "Read this
paragraph in my voice and save it as MP3".

The tools:

| Tool | What it does |
| --- | --- |
| `list_voices`, `list_models`, `speak` | your voices; the installed models with their languages and speech marks; text in a voice, saved in your results and handed back to the assistant as audio |
| `create_voice` | a new voice from recordings you already have (audio or video files), as Voice > Record makes it, or from a voice bundle |
| `voice_recordings` | a voice's recordings: list them, add more files, remove one, take the noise out of one |
| `voice_sample` | a voice's sample per language, so speech in that language keeps its native accent |
| `manage_voice` | rename a voice, delete it, or export it as a voice bundle |
| `train_voice` | train a voice (start, pause, resume, cancel, status) for a closer likeness |
| `design_voice`, `list_design_takes`, `keep_design_take`, `delete_design_take` | a new voice from a description, as the Design tab makes it |
| `import_text`, `find_speakers`, `start_book`, `book_status`, `pause_book`, `resume_book`, `manage_book` | a document read as an audiobook, in one voice or with the men and women in their own voices; chapters added or read again, its settings changed |
| `transcribe` | the speech of a file as timed lines, optionally translated |
| `respeak`, `convert_voice`, `dub_video`, `subtitle_video` | Edit's Re-speak, Convert voice, Translate & dub and Subtitle video (photos over the sound, optionally fading), each in one call |
| `export_subtitles` | timed lines (given, or a file transcribed first) saved as an SRT, WebVTT or SBV subtitle file, to upload to YouTube or open in a player |
| `export_video` | a video of a result, or of book chapters joined into one episode with a picture and subtitles per chapter; it answers where each chapter starts, for chapter marks |
| `list_results`, `export_audio`, `delete_result` | your saved results: list them, save one in another format, delete one |
| `job_status`, `wait_job` | long jobs (books, training), with progress |
| `upload_file`, `download_file` | files to and from the computer that runs Mimvox |
| `engine_call` | every other engine method |

- **Token.** On this computer `mimvox-mcp` finds the API's token by itself (`api/token` in your data folder), so
  **Require token** may be on. For another address, or a token kept elsewhere, give it as an environment variable:
  `"env": { "MIMVOX_API_TOKEN": "<token>" }` in the JSON above, or `-e MIMVOX_API_TOKEN=<token>` before `--` with
  `claude mcp add`.
- **Another computer.** Turn on **Local network** on the computer that runs Mimvox and point `mimvox-mcp` at it with
  `--url http://<its address>:8765` (in `args`) or `MIMVOX_URL`, plus the token. Files then live on that computer: the
  assistant uploads yours with `upload_file` and fetches results with `download_file`.
- **Over HTTP.** `mimvox-mcp --http 8766` serves MCP at `http://127.0.0.1:8766/mcp` instead of stdio, for clients
  that connect to a URL (`claude mcp add --transport http mimvox http://127.0.0.1:8766/mcp`).
- When the API is off, every tool answers "cannot reach the Mimvox API ... Turn on the API in Mimvox Settings, or run
  `mimvox serve`". The tools, flags and resources are listed in
  [the engine protocol](protocol/10-mcp.md).

---

## 3. Record

Record is where a voice comes from. Its start page offers two ways, and either one gives a voice that can speak at
once:

![The Record start page: recordings you already have, or a reading](screenshots/usage-record-picker.png)

### Use recordings you already have

No reading and no preset: drop audio or video files of one person on the card at the top (a voice memo, a podcast, a
video), or press **Choose files…**. A dialog asks **whose voice is in these files**:

- **A new voice** (the default): type its name; the files become a voice of their own.
- **More recordings of "<the active voice>"**: only when it is the same person; the files join that voice's
  recordings. (This is the default when the active voice is still empty.)

![The dialog that asks whose voice is in the dropped files](screenshots/usage-record-files.png)

The files are cleaned and joined (silence trimmed, loudness evened out, background music removed when that is turned
on, at most 20 minutes) and stored in the voice. The card then says how much clean speech the voice has: one clean
minute is enough to **Speak with it**; with three minutes or more **Train a closer copy** is offered too. Files with
no clear speech are left out and listed.

The new voice is in the language spoken (or sung) in the files, not in the **Reading language** below: Whisper listens
to several stretches of the cleaned speech, and the card says, for example, *"Language: Chinese (heard in the
files)."* When it is unsure, or Whisper is not installed, the voice keeps the reading language. Files added to an
empty active voice set its language the same way; a voice that already has recordings keeps its own.

### Pick a preset and a reading language

Reading aloud goes into the voice chosen under **This is for**: the active voice, or **A new voice** (type its name;
left empty it is "My voice", then "Voice 2", ...). If you have no voice yet, a new one is made. If the active voice
already has recordings in another language than the **Reading language**, **A new voice** is chosen (left unnamed it
is "My voice (French) #1"), and the active voice keeps its recordings; pick the active voice instead to record over
it: after you confirm, saving the first part replaces its recordings, reference clips and trained model, and it takes
the new language. Reading into a voice that already has recordings or a model in the same language asks too: **Add to
it** keeps them (a part read again replaces its old take), **Record over** replaces them. Until then nothing changes; the × on **Continue** drops an unfinished reading.

At the top, choose the **Reading language** (the menu has a search field): every language an installed speech model
speaks, 70 in all. Each language has its own texts, written for that language, in `presets/<lang>/` (`quick.md`,
`standard.md`, `pro.md`). Then pick a preset:

| Preset | Reading | Parts | What you get |
| --- | --- | --- | --- |
| **Quick** | about 1 minute | 1 | *Ready at once*: no training. Your recording becomes the reference clip and the voice works immediately (zero-shot). |
| **Standard** | about 6-7 minutes | 5 | *Trains your voice*: enough to train a timbre model (RVC) for a close match. The validated setup. |
| **Pro** | about 17 minutes | 13 | *Trains your voice*: more data, the best similarity and the most stable result. |

The voice is created in the language you read. If the active voice already has recordings in another language, the
app keeps it as it is and makes a new voice named, for example, "My voice (Ukrainian)".

**Example: a Standard voice in English.**

1. Open **Voice** > **Record**, set **Reading language** to English and press the **Standard** card.
2. Part 1 of 5 appears in large text. Press **Space** (or the red button) and read it aloud at your normal pace.
3. Press **Space** again when you finish. The take is checked, saved, and the next part opens by itself.
4. Repeat for all five parts. Then press **Ready to train**.

Keys: **Space** starts and stops a recording, **Left** and **Right** move between parts. The **Parts** list on the
right shows which parts are done; you can click any part to go back to it. The bar at the bottom shows the minutes
recorded against the goal. **All presets** goes back to the preset list; **Continue recording** picks up a reading you
started earlier.

![Recording a part of the Standard preset](screenshots/record.png)

### Your own text, with phoneme analysis

Prefer to read something else? On the preset screen press **Paste text** under *Use my own text*.

1. Paste or type the text (a few minutes of text works best). Set **Language** to **Detect** or pick one.
2. Press **Analyze text**. The app shows the word count, the estimated reading time, the number of parts, the
   language, and a level: *Too short*, *Quick clone*, *Trainable* or *Great*.
3. **Speech sound coverage** is the share of the language's speech sounds (phonemes) your text contains. **Missing
   sounds** lists the ones it lacks, and the message under it gives an example word for each. Add a few sentences with
   those words and analyse again: the more sounds the text covers, the more complete the voice. Coverage below 80%
   lowers the level by one step.
4. Press **Record these N parts**. The text is split into parts of about 60-90 seconds, recorded exactly like a preset.

![Analysing your own reading text](screenshots/usage-record-own-text.png)

Write one language per text, and write numbers and abbreviations the way they are said.

### Choose the microphone and check the level

The microphone chip next to *Space record / stop* shows the input in use (*System default* until you choose).

![The microphone list with a live level test](screenshots/usage-record-mic.png)

1. Press the chip. The list shows *System default* and every input device the system offers.
2. While the list is open, a live **Input level** test runs on the selected device: say a few words and watch the bar
   move. Nothing is recorded during this test.
3. Pick a device. The choice is remembered. If it is unplugged later, the app falls back to the system default and
   shows a warning such as *"… is not available, using the system default"*.

While you record, a level meter runs under the text. Aim for the bar to move well into the green and yellow during
speech, without touching red. If it says *"Too loud. Move back from the microphone or lower the input volume."*, do
that and record the part again. You cannot switch microphones while a recording runs.

### Quality verdicts and re-recording

Every take is checked as soon as you stop: duration, peak level, clipping, loudness, background noise,
signal-to-noise ratio and silence. You get one of three verdicts:

| Verdict | Meaning | What happens |
| --- | --- | --- |
| **Sounds good** | No problems. | Saved, and the next part opens automatically. |
| **Usable, with notes** | Saved, with advice (for example *"Background noise: a quieter room or a closer microphone would help"*). | Read the notes; press **Continue** to move on, or **Record again** to improve it. |
| **Please record again** | Not usable (too short, too quiet, clipped, mostly silence, too noisy, or no clear speech). | The take is *Not saved*. Press **Record again**. |

![A saved take with notes](screenshots/usage-record-issues.png)

To redo any part, select it in the **Parts** list and press **Record again**. A new take replaces the older one of that
part. **Play take** plays back what you recorded.

### Remove background noise from a take

Next to **Play take**, a saved take has a switch: **Original | No noise**. **No noise** uses a copy of the take
without the background noise (fan, hum, street, people talking nearby) instead: training, the reference clip cut from
your recordings and Speak all take the copy. The noise is removed while you record (DPDFNet2, on the processor), so
the copy is ready when you stop and switching is instant. A file you imported takes a moment the first time: about a
tenth of its length on a desktop computer, under half on a laptop. **Original** brings the recording back as it was.
Switch while the take plays to compare: playback goes on at the same place.

The optional **Better noise removal** part (Settings > Modules) cleans takes better (Inworld Voice Isolator). With it
the copy is made when you first press **No noise**, in a few seconds on the graphics card. It runs on the graphics card
only: while a voice trains, or when the card has no room, the built-in noise removal makes the copy instead, and a
computer without a graphics card does not offer this part.

The take is checked again on each switch, so a background-noise note can go away. The copy can sound slightly flatter
than the recording; on a clean recording keep **Original**. A take too noisy to be saved (*Please record again*) has
no switch: record it again in a quieter place.

### Import a file instead of recording

You can use existing recordings of yourself instead of reading live.

- **Import file…** (top right of the part card) opens a file picker. Choose one file, and it becomes the take of the
  current part. It goes through the same check as a live take.
- **Drag and drop** a file anywhere on the window while a part is open. The part card lights up with *"Release to use
  this file for part N"*.
- **Several files at once** (picked together, or dropped together) are combined into one take. The engine joins them
  (`media.combine`): each file is cleaned (silence trimmed at both ends, long pauses shortened, loudness evened out),
  then they are joined with a short gap, up to 20 minutes in total. You see *"Combining N files into one recording…"*
  and then, for example, *"3 files combined into one recording (4.2 min)."* Files that cannot be read or have no clear
  speech are skipped and named in that message. Background music is removed as you set **Remove background music**
  on the Voices screen (see [Reference from media](#reference-from-media)); if you never touched that box, it is removed
  from video files that have sound under the voice when you have an NVIDIA GPU. The message then adds *"Background
  music removed from N of them."*

![Dropping a file on a part](screenshots/usage-record-drop.png)

Accepted formats are audio and video: WAV, MP3, M4A, AAC, FLAC, OGG, Opus, AIFF, WMA (when your ffmpeg can decode it),
MP4, MKV, MOV, WebM and AVI. From a video, only the sound is used. Only import recordings of your own voice, or of a
person who has given you permission.

---

## 4. Voices

Open the Voices screen from the voice pill at the top right (**Manage voices**). The round **↻** button at the top
right of the screen (and in the voice menu) reads the voices folder again: a voice folder you copied into
`<data folder>/voices`, or deleted there, shows or leaves without restarting the app.

![Your voices](screenshots/usage-voices.png)

### Create, rename, delete and switch voices

- **Create:** type a name under **New voice** (for example "My voice") and press **Create voice**. A new voice has no
  recordings yet, so the app goes straight on to the start page of Voice > Record for it. (Record also makes a new
  voice by itself: from files, or with **This is for: A new voice**.)
- **Active voice:** the voice with the *Active* badge is the one Voice > Record, Voice > Train, Speak and Edit use.
  Press **Use this voice** on another card, or pick it from the voice pill at the top, to switch.
- **Rename:** press **Rename**, edit the name, press **Save**. Only the shown name changes; the voice's folder keeps its
  original id.
- **Delete:** press **Delete**, then confirm *"Delete this voice and its recordings?"*. This removes the voice's whole
  folder (recordings, reference clips and trained model) and cannot be undone. Back it up first if you might want it
  again (see [Your data folder](#10-your-data-folder)).
- **Save to a file…:** saves the voice, with its reference clips and trained model, as one `.mimvoice` file. Open it
  with **Import voice model…** > **Open a voice file…** in Mimvox on another computer, or in the other version of
  Mimvox on the same Mac (the Mac App Store version keeps its voices apart from the one from the website).

Each card shows *Trained* or *Untrained*, the minutes recorded, and the number of epochs after training. A paused or
interrupted training shows as *Paused 115/300* or *Interrupted 115/300*.

### Import an existing voice model

An RVC voice model you already have (a `.pth` from RVC or Applio, often with an `.index` file) can be used without
training:

1. Press **Import voice model…** next to **New voice**.
2. Type a **Name**, choose the **Model (.pth)** and, if you have it, the **Index**.
3. Choose a **Reference clip**: a short, clean recording of the same voice (10-20 seconds, any format Record imports).
   Speech is cloned from this clip; the model then refines the timbre.
4. Pick the voice's **Language**, tick **This is my voice, or I have the owner's permission to use it**, and press
   **Import**.

The new voice is selected and shows as *Trained* (with the epochs when the file name has them, as in
`anna_300e_9000s.pth`). The files are copied into the voice's folder. A file that is not an RVC voice model is refused
with the reason, for example a `.zip` (unpack it first) or a training checkpoint (`G_…` / `D_…`) instead of the
smaller model RVC and Applio save for inference. To check it, the app only reads the file's structure.

Only import a model of your own voice, or of a person who has given you explicit permission (see
[DISCLAIMER.md](../DISCLAIMER.md)). The box must be ticked before **Import** is enabled.

### The reference clip and "Choose…"

The speech model clones your voice from one short clip of your recordings, the **reference clip**. It copies the pace
and manner of that clip, so a slow or halting clip makes the cloned voice slow. The app picks it automatically from
your best take: a 15-20 second window with a clean signal, a natural pace and few long pauses. (The speech model itself
uses up to 12 seconds of it.)

The active voice's card has a **Reference clip** section showing the clip in use (part, title, and a *Natural pace*,
*Slow* or *Fast* badge) with a play button.

1. Press **Choose…** to see the best candidates from your recordings. The first one is marked *Recommended*.
2. Play a few. Pick one that sounds like your natural, relaxed reading.
3. Press **Use this one**. The next speech uses the new clip. A clip you choose is marked *Chosen by you* and is kept
   until you re-record or remove the part it came from.

![Choosing a reference clip](screenshots/usage-voices-reference.png)

### Reference from media

You can also make the reference from existing audio or video of the same speaker, for example several talks or voice
memos. One noisy source makes a metallic clone, so the app combines many files and picks the cleanest piece.

1. On the active voice, press **Use other recordings** under the reference clip (it opens in a panel over the page), and choose the language
   the media is in (the chip; by default the voice's own language).
2. Leave **Remove background music** ticked if the files have music or effects under the voice (videos usually do).
   The app then keeps only the voice of each file before cleaning it, which makes a cleaner reference: music under the
   reference makes the clone sound metallic. It is a little slower (on an NVIDIA GPU about a second per minute of media;
   on the CPU much longer). The box is ticked by default when the app runs on an NVIDIA GPU, and your choice is
   remembered.
3. Press **Add media…** and pick the files, or drop them on the Voices screen. Many files are fine. (Dropping files on
   Speak, or several files on Voice > Train or Edit, also brings you here.)
4. The app cleans each file (*Removing background music* and *Cleaning · File k of n*), combines them, and looks for
   the best window. You can press **Cancel**; a cancelled run changes nothing.
5. When done it reports, for example, *"12 files combined · 7:32 · reference set: 11.4 s from file 3"* and
   *"Background music removed from 9 of 12 files."*, with a play button for the new reference and a list of skipped
   files with the reason. If the music could not be removed it says why, for example *"Background music not removed:
   Music removal is not installed; install it in Settings > Modules."*: the files are then used as they are.

![A reference made from media files](screenshots/usage-voices-media.png)

Details:

- Up to 20 minutes of the files are used; later files are listed as not used.
- The pool is cut into windows of **8-12 seconds**, scored by signal-to-noise ratio, pace and pauses. The best one
  becomes the reference. The other good windows appear in the **Choose…** list under *From your media*.
- If you chose the voice's own language, the result replaces the voice's main reference clip. If you chose another
  language, it becomes the per-language clip for that language (see below).
- Your recordings for training are never touched: media files are used only for the reference.
- Music removal works on music and sound effects; it cannot take out a second speaker. Use files where only this
  person speaks.
- **Remove combined media** deletes the combined files; the reference clip in use stays.
- Only use media of your own voice, or of a person who has given you permission.

### Per-language reference clips

A voice speaks every language of the speech model, but with the accent of its reference clip: an English reference
gives Ukrainian with a slight English colour. A short clip of you speaking the other language fixes that.

1. Press **Other languages** under the reference clip (it opens in a panel over the page; the line lists the
   languages that already have a clip), then press **Add a language** and pick the language.
2. The app shows a short sample text in that language. Press **Record** and read it at your natural pace (about 10
   seconds), or press **Import file…** to use an existing recording in that language.
3. The take is checked (*Sounds good*, *Usable* or *Not usable*). Press **Use for <language>**.

The clip is used whenever you speak or dub into that language. The voice's card lists the languages that have one;
each can be played or removed. A clip needs 3 to 40 seconds of speech; about 10 seconds is best.

**What your main clip really speaks.** Under the clip in use, the reference section shows the language detected in it,
for example *Ukrainian speech* (the engine transcribes the clip the first time the voice is prepared or speaks; until
then it reads *not checked yet*). This matters more than the language the voice was created with: a voice set to
English whose clip is Ukrainian speech speaks English with a Ukrainian accent. In that case a note says so: *English
will carry this clip's accent. Add an English clip under Other languages, or choose Native accent when it speaks.*

![Per-language reference clips](screenshots/usage-voices-languages.png)

---

## 5. Train

### What training adds

Without training, a voice is **zero-shot**: the speech model imitates you from the reference clip alone. This works at
once (the Quick preset) and sounds similar to you, but not the same. **Training** builds a timbre model (RVC) from all
your recordings. Every phrase is then converted with it, which brings the timbre much closer to your real voice. In
the project's measurements on one speaker, speaker similarity rose from about 0.81 to about 0.94 on an English
paragraph, where 0.93 was the similarity of that speaker's own real recordings to each other
([performance.md](performance.md)).

Training needs at least 3 usable minutes of recordings (the *Trainable* level). With less, the screen offers **Go to
Record**, or **Go to Speak** to use the voice zero-shot.

### Start a training

![Training in progress](screenshots/usage-train.png)

1. Open **Voice** > **Train**. *Your recordings* shows the minutes recorded, the number of parts, the recommended
   epochs and the level.
2. Leave **Epochs** on **Auto** (recommended). Auto picks the number from the length of your recordings: about 300
   for 6-7 minutes, more for less data and fewer for more, between 150 and 450. **Custom** lets you set it yourself.
3. Press **Start training**. The screen shows the stage (*Preparing your recordings*, *Analysing your voice*,
   *Training your voice*, *Building the voice index*), the epoch, the progress, the elapsed time and an estimate of
   the time left.

**How long it takes:** about 55 minutes for 300 epochs on 6.4 minutes of recordings on an RTX 4070 with 12 GB. The
Voice > Train screen shows its own estimate before you start. Expect several hours on an Apple GPU and many hours
without a GPU.

While a voice trains, the GPU belongs to training: Speak and Edit are unavailable (the status button says *Training ·
speech paused*). You can still use the other screens. When training finishes, the speech models reload (about half a
minute) and the voice is marked *Trained*. Press **Go to Speak**.

### Pause and resume

- **Pause** becomes available once the actual learning starts (not during the preparation stages). The app stops at
  the next saved checkpoint, which is written every 5 epochs, so pausing can take up to about a minute. At most a few
  epochs of work are lost.
- While paused, **Speak and Edit work again**. The Voice tab, Voice > Train and the voice card show *Paused 115/300*.
- Press **Resume** (available once the speech models have loaded again) to continue from the saved epoch.
- **Discard** throws the paused run away. **Cancel** during a training stops it and discards its progress; the voice
  keeps its previous model, if it had one.

### Closing the app during training

If you close the window while a voice trains, the app asks first (*Training is running*):

- **Pause and close:** waits for the next checkpoint, then closes. Resume later from Voice > Train.
- **Keep training:** cancels the close.
- **Close anyway:** closes at once. On the next start the run shows as *Interrupted* and can be resumed from the last
  checkpoint (if learning had not started yet, there is no checkpoint and the run starts over).

The same recovery applies after a crash or a power cut.

---

## 6. Speak

![Speaking a Ukrainian text with a voice recorded in English](screenshots/usage-speak.png)

### Generate speech

1. Make sure the voice you want is active (top right). *Speaking as My voice* under the text box confirms it.
2. Type or paste text into **What should I say?**. The line under the text box shows the words and the estimated length of speech.
3. Press **Generate** (or **Ctrl+Enter**).

The arrows at the top of the text box are **Undo** and **Redo** (also Ctrl+Z, and Ctrl+Shift+Z or Ctrl+Y; Cmd on
macOS); the trash button next to them clears the text. Clearing it and opening a text file can be undone too. What you
typed is still there after a restart.

### The Style panel

| Control | What it does |
| --- | --- |
| **Language** | The language the text is written in. Any of the 70 languages; the common ones are listed first and you can search. It defaults to the language the voice was recorded in, and the choice is remembered per voice. |
| **Model** | Shown when two or more voice-cloning models are installed (**Settings** > **Modules**). **Auto** is the installed model that speaks the language most clearly by our measurements (see [voice-benchmark.md](voice-benchmark.md)); of equally clear ones it takes OmniVoice, then the faster one. Beside each model stand how clearly it speaks the chosen language (**Good**, **Fair** or **Weak**) and its speed (*7.8×*: 7.8 seconds of speech made in one second on an RTX 4070); the language list shows the same clarity for each language. Pick a model by name to use that one always; VoxCPM2 often stays closer to your voice in another language and Chatterbox in English, but they take longer. With any model but OmniVoice the first sentence waits 10-20 s while the model loads. With a model picked, the language list shows only its languages. Book and Edit (Translate & dub, Re-speak) use the same choice; in Edit a model that does not speak the language falls back to Auto. |
| **Speed** | 0.8x (*Slower*) to 1.3x (*Faster*), default 1.00x. Relative to the pace of the reference clip. |
| **Expressiveness** | *Steady* to *Lively*, default 0.80. Lower is flatter and steadier, higher varies phrasing and pauses more. Not shown with VoxCPM2 and dots.tts, which do not use it. |
| **Voice match** | *Natural* to *Closest to me*, default 1.00. How strongly the trained timbre model pulls the sound towards your recordings. Applies only to a trained voice. In a language the voice was not recorded in it is capped at 0.3 so the words stay clear. |
| **Quality** | **Best** (32 steps per sentence, the richest detail) or **Fast** (16 steps, about twice as fast, slightly less clean). With the native accent of an untrained voice it also sets the voice converter's steps (10 or 6). Shown only with OmniVoice and VoxCPM2 (10 or 6 steps), and where that converter works. |

The defaults are the validated settings; you do not need to change them.

![The Model menu in the Style panel, with OmniVoice, VoxCPM2 and Chatterbox installed](screenshots/usage-speak-models.png)

### Speech marks: laugh, whisper, slow

Write a mark in square brackets in the text to change how it is read. The **Marks** button at the top of the text
box opens the list of marks and inserts one where the cursor is; **How marks work** at the top of that list is a short
guide to marks, word stress and phonemes. The words are always English, whatever the language of the text.

| Mark | What it does | Models |
| --- | --- | --- |
| `[laugh]` `[sigh]` `[oh]` `[ah]` `[hmm]` | A sound in that place: a laugh, a sigh, a surprised "oh" or "ah", a displeased "hmm". | OmniVoice |
| `[whisper]` `[shout]` `[sad]` `[happy]` `[angry]` | Reads from the mark to the end of its sentence in that style. | VoxCPM2, ZONOS3-Mini |
| `[slow]` `[fast]` | Reads from the mark to the end of its sentence slower or faster. | All |

For example: `Well [laugh] that went better than I thought. [whisper] Don't tell anyone yet.`

When the chosen model (or the model Auto picks) does not use a group of marks, the list says so in yellow under the
group's name and names a model that does; those marks cannot be inserted. A mark already in the text that the model
does not use is left out, and a yellow line under the text box says so (for example *Chatterbox does not use
[whisper]; VoxCPM2 does.*). The marks the model uses are highlighted in the text, the others are greyed out.
Other brackets are read as before: OmniVoice's phonemes such as `[B EY1 S]` and its own tags such as `[laughter]` still
work, and parentheses are ordinary text. Marks work the same in Book, in Edit's re-spoken lines, in the API and in
the MCP server. There is no mark for stressing a single word: none of the models can do it.

### Word stress (Ukrainian)

**With the Ukrainian speech part installed** (setup's "Ukrainian speech", or **Install** next to "Exact Ukrainian
stress" in the Style panel when the language is Ukrainian), Ukrainian is not guessed at all. Mimvox decides the stress of
every word and the model speaks exactly that: it reads phonemes in which the stress is written, not letters (HolosTTS).
The stress comes from a Ukrainian stress dictionary; when a word has two readings (*ру́ки* / *руки́*), the grammar of the
sentence chooses (part of speech, case, number); a word the dictionary does not know gets its stress from a small
model trained for that. Numbers, dates, abbreviations and Roman numerals are spelled out first, with their cases
(*Розділ XII* is read as "розділ дванадцятий", *Людовік XIV* as "Людовік чотирнадцятий"). It works with every
voice, also one recorded in another language: only the timbre comes from the reference clip, never the accent.

HolosTTS keeps less of a voice than the main speech model; a trained voice gets its timbre back from its own model, as
always. HolosTTS is a choice of the **Model** menu for Ukrainian: pick **OmniVoice** there instead and Ukrainian is read by the
main speech model, which sounds closer to the voice but guesses the stress (a **+** fixes a word). A book reads its
next chapters with the model picked when they start.

- If Mimvox stresses a word wrongly anyway (a rare word, a name, a heteronym whose grammar does not decide it, such
  as *за́мок* / *замо́к*), put **+** before the stressed vowel and that word is spoken so: `з+амок`, `зам+ок`.
- It reads evenly, like a narrator: **Expressiveness** and **Quality** do not change it, so they are not shown; **Speed**
  does. It is also fast: about a tenth of a second of work per second of speech.
- A trained voice still gets its voice match (RVC) afterwards, as in any language.

**Without it**, the speech model guesses where the stress goes in each word. In Ukrainian it sometimes guesses wrong, most often on
words stressed on the last syllable (for example *співаком* read as співАком instead of співакОм). You can tell it:

- Type **+** before the stressed vowel: `співак+ом`, `з+амок` (зАмок, a castle), `зам+ок` (замОк, a lock).
- Or write the stressed vowel in capitals inside the word: `співакОм`. An acute accent after the vowel (`співако́м`,
  `співако´м`) is accepted too.

The mark is not read aloud: Mimvox turns it into a capital vowel, the hint the model follows best. When **Language** is
Ukrainian or Russian, Speak shows this as a short hint in both Text and Book (example `м+ука`). Marks work the same way
in Belarusian text. In other languages they are removed, except **+** in a Latin script, where it stays a plus.

A mark is a strong hint, not a guarantee: the model was not trained on stress-marked text and follows the mark most
of the time, not always. If a word stays wrong, generate the phrase again. Mark only the words that come out wrong:
the model gets most words right by itself, and marking every word did not make whole sentences better.

Chatterbox and HolosTTS read every letter in lower case, so they get each of these marks as an acute accent after the
vowel (`му́ка`) instead of a capital. A capital counts as a stress when it is the only one inside the word; in a name such
as `МінОборони` it does not, except at the start of a sentence.

### Streaming playback

Long text is split into segments: the first sentence alone, then growing groups of sentences. Each segment is played
as soon as it is ready while the rest is still being made, so you hear the first words after a few seconds. On slower
hardware the app holds the first segment back a little (*Getting ahead · part k of n*) so playback never stutters.

The playback shows in the [player bar](#the-player-bar), where you can pause it or change its speed while it plays.

The very first phrase after the app starts is slower, because the models load and the voice has to be prepared
(*Preparing voice…*). Later phrases are much faster. After 10 minutes without use the models leave memory (an idle
Mimvox keeps about 0.3 GB of RAM and nothing on the graphics card), so the first phrase after a break loads them
again, in about 10 seconds.

### Results and export

Each finished phrase appears under **Results** with its length and how long it took to make. For each one:

- the **play** button plays it in the [player bar](#the-player-bar) (press it again to pause);
- **Export as…** saves a copy in another format (see below);
- the folder button shows the file in your file manager, and the other button opens it in your default player;
- the **trash** button deletes the result. It asks first (*Delete this result?* **Delete** / **Cancel**); **Delete**
  stops it if it is playing, removes the saved file from `outputs` (and its temporary playback copy) and takes it off
  the list. This cannot be undone. If the file cannot be deleted (for example it is open in another program), a
  message says so and the result stays in the list.

Every result is also saved automatically as one file in the `outputs` folder of your data folder
(`outputs/<date>_<time>.wav`), with a small `<date>_<time>.result.json` next to it that remembers the text, the voice
and the settings. So the Results list survives a restart: when the app starts it shows your latest 50 results, newest
first, and **Show older** at the bottom of the list loads more. Results saved by an older version of the app (without
that file) appear with their file name as the title and without "made in". So do audio and video files you copy
into the outputs folder yourself (`<data folder>/outputs`): audio with Speak's results, a video on its own with
Edit's. The round **↻** button next to the count reads the folder again, so a file you added, renamed or deleted
outside the app shows or leaves at once (opening Speak or Edit does the same). After a restart a result saved as MP3 (or
any format other than WAV) takes a moment to start the first time you play it: the app makes a playback copy first.

**Save as** (the chip next to the Results title, "Save as WAV" at first) chooses the format of that file: WAV, MP3,
FLAC, OGG, Opus, M4A or AIFF, each with a one-line description. The choice is remembered and shared with Edit, and
applies to the next result. WAV is the default and the best for editing; MP3, Opus or M4A make much smaller files
(saved at high quality, for example MP3 at 320 kbps). Playback in the app always works, whatever the format: for a
format other than WAV the app plays a temporary WAV copy that is removed when the app restarts. The folder button,
**Open file** and **Export as…** use the saved file.

**Export as…** offers WAV, MP3, FLAC, OGG, Opus, M4A and AIFF, with a quality of **High**, **Standard** or **Small**
for the lossy formats (for example MP3 at 320, 192 or 128 kbps). Your last choice is remembered.

The same menu also makes a **video** of any result (Speak, Edit, Design): MP4, MKV, WebM or MOV.

Its **Subtitles** formats save the result's spoken text as a subtitle file instead: **SRT** (YouTube, players and
video editors), **WebVTT** (YouTube and web players) or **SBV** (YouTube's own format). The text and its times are
those a video's subtitles would get (below), cut into the same lines of at most two rows.

![Export as a video: subtitles and photos](screenshots/usage-export-video.png)

- **Subtitles** (off by default) draw the spoken text at the **Bottom** or the **Top**. Results made since this
  version know where each sentence is spoken; for older ones the times are estimated from the text and the pauses in
  the audio, so nothing has to be transcribed. A redub made by an older version has no text and gets no subtitles.
- **Pictures:** a black picture, or **Photos**. Photos change at even intervals (10 photos in a 60 s result: every
  6 s); type another start time (seconds or m:ss) for any photo after the first. Each frame is 1920×1080: the photo
  fills the frame blurred behind it and sits on top at its own shape. Phone photos are turned upright. In the photos'
  box, each photo shows a small preview; drag a photo by its grip (≡) to another place (the start times stay where they are, so it takes the time of
  its new place), **Replace…** swaps a photo for another file, and **Even starts** spreads typed start times evenly
  again. **Fade in and between photos** (off by default) fades the first photo in from black and each photo into the
  next over 0.6 s.
- A video takes a few seconds: about 4 s for 6 minutes of speech with photos and subtitles.
- An Edit result that is already a video keeps its own picture: the same container is copied, another one is converted
  (re-encoded when its streams do not fit the new container), and subtitles burn the text in.

![The Export as menu](screenshots/usage-export.png)

### Example: a Ukrainian paragraph with a voice recorded in English

1. Pick your English voice (for example "My voice", recorded with the English Standard preset).
2. Open **Speak** and set **Language** to **Ukrainian**. A hint appears: *"Voice recorded in English: timbre kept, a
   Ukrainian reference clip improves the accent."*
3. Paste the text:

   > Сьогодні вранці я вийшов на прогулянку вздовж річки. Повітря було свіже, а небо ясне, і я подумав, що це
   > слушний момент записати свій голос.

4. Press **Generate**. Numbers, dates, abbreviations and Roman numerals are spelled out in Ukrainian before speaking
   (for example `у 2026 році` is read as "у дві тисячі двадцять шостому році", `Частина II` as "частина друга").
5. The result keeps your timbre but has a slight English accent. To remove it, press **Record a Ukrainian reference**
   in the hint. It opens the Voices screen with the per-language panel ready: read the sample text for about 10
   seconds, press **Use for Ukrainian**, come back and generate again.

### Native accent: English with an American accent

The speech model copies the accent of the clip it clones, so English spoken from a clip of Ukrainian speech has a
Ukrainian accent. What counts is the language actually spoken in the clip (shown in Voices, see above), not the
language the voice was created with. For English, any voice can instead speak with a native American accent: a native
US English speaker (shipped with the app, from the public CMU ARCTIC corpus) says the text, and a voice converter then
gives it your timbre.

**Zero-shot or trained.** A voice you have only recorded is *zero-shot*: the converter is a zero-shot voice converter
(Chatterbox's, installed by setup) that takes your timbre straight from your reference clip, with no training. A *trained*
voice uses its own voice model instead, moved to your own pitch: that is closer to you, so training still pays off.
Without the zero-shot converter (an install that left it out with `--no-zero-shot-vc`, or from before it existed: run
setup again) only trained voices get the native accent.

**Accent** appears in the Style panel when the output language is English and the voice has no English clip: no
English clip under Other languages, and its main clip is in another language (or, while that is not checked yet, the
voice was created with another language):

- **Native (American)** (the default): a native speaker says it, your timbre is kept. The caption says how: *Native
  accent from your reference clip (no training needed)*. It goes through the zero-shot converter for trained voices
  too, which sounds cleaner than a voice model trained on a few minutes; only without the converter does a trained
  voice use its model (*your trained voice model keeps your timbre*). With it, **Speaker** picks the native speaker: **Auto** (the one whose
  pitch is closest to yours), **Male** or **Female**.
- **Like my recordings**: your own reference clip speaks, with its accent. The caption names it (*English gets the
  accent of your Ukrainian reference clip*), and **Add an English clip** is right below.

ZONOS3-Mini has no **Accent** choice: it takes only the timbre from the clip and always reads with the accent of the
language. The converter would also erase its style marks.

When the zero-shot converter is missing, an untrained voice shows the choice but off, with *Run setup to install the
zero-shot voice converter, or train this voice, ...* and the **Add an English clip** button. Native stays the default
until you change it; then your choice is remembered and also applies to **Translate & dub** into English and to
**Re-speak** when the transcript is English (see [Edit](#7-edit)).

When a result is spoken from a clip in another language than the text anyway, a warning says so, for example *The
reference clip is Ukrainian speech, so the English carries that accent.*

Example: a Ukrainian voice speaking English with an American accent, no training.

1. Pick a voice recorded in Ukrainian (the header badge may read *Zero-shot*: a reference clip is enough).
2. Open **Speak**, set **Language** to **English** and leave **Accent** on **Native (American)**.
3. Paste: *The weather was clear this morning, so we walked along the river and talked about our plans for the
   summer.*
4. Press **Generate**. The words come out with native American vowels and rhythm, in your timbre. Switch to **Like my
   recordings** and generate again to hear the difference.

The native speaker's delivery (calm, read speech) replaces the manner of your own clip. With a trained voice, Voice
match is kept low (at most 0.2) so your recordings do not pull the vowels back to your accent; for an untrained voice
Voice match does not apply. The first native result of a session takes about 10 s longer while the converter loads
(selecting the voice prepares it in the background).

### Open a text file

The file button at the top of the text box (or dropping a file on the window, from any screen) reads a document:
TXT in any encoding, Markdown, HTML, EPUB, DOCX, ODT, RTF, FB2, PDF (with a text layer) or subtitles (SRT, VTT). A
short text, up to about 5,000 words, lands in the text box, ready for **Generate**. A longer one opens in **Book**
mode (below). The language of the text is detected and set in the Style panel.

A scanned PDF (pictures of pages, no text layer) cannot be read: run it through OCR first, or use another format of
the book.

### Book mode: an audiobook in your voice

The **Text / Book** switch at the top right of the text box turns Speak into an audiobook maker. It reads a whole
book in the active voice with the Style settings, one file per chapter, and you can pause it and continue later, even
after closing the app.

![Reading a book chapter by chapter](screenshots/book.png)

1. Press **Open book…** (or drop the file on the window). The book opens with the chapters Mimvox found: from the
   EPUB's table of contents, the headings of a DOCX, ODT, FB2, Markdown or HTML file, the PDF's bookmarks, or lines
   such as *Chapter 1*, *CHAPTER IV*, *Розділ 1* in a text file.
2. Check the list. Untick what you do not want read (a table of contents, notes). Click a title to rename it.
   The split button cuts a chapter in two at the paragraph nearest its middle; the join button joins the next chapter
   into this one. A bar above the list shows the chapters, words, about how long the audio will be and how long the
   book takes to make, which shows once this computer has read its first chapter.

   **No chapters, or very long ones?** Many files have no chapter marks Mimvox can see, and a whole novella comes in
   as one chapter of two hours. Then the bottom of the totals panel offers **Split automatically**, and **Undo split** puts the
   chapters of the file back (with any renaming or joining done since). It looks at the shape of the text, so it works
   in every language, and splits each chapter longer than about half an hour by the first of these it finds:
   - **chapter titles that are not marked as headings**: lines such as *Chapter 4*, *Розділ IV*, a bare *XII* or *12*,
     or a short line in capitals. They become the titles; such real chapters stay whole, however long.
   - **scene breaks**: a line of `* * *`, `***`, `⁂` or a dash. Whole scenes are grouped into parts of about 12
     minutes; a scene is never cut.
   - otherwise **parts of about 12 minutes**, cut between paragraphs where the story moves on: where the words change
     most, at the end of a dialogue, never in the middle of a sentence.

   Parts of a file without chapters are named *Частина 1*, *Part 1* and so on in the book's language (just *1* when the
   word is not known), since titles are read aloud; parts of a long chapter keep its title, with (2), (3).
   The draft is kept while you work on it: close the app and the same file opens again with your chapters, names
   and ticks, ready to read. It is forgotten once you press **Read the book** (the book then lives in the list) or
   close the file.
   **Your books** in the Output panel lists every book with the voice it was read with (*voice deleted* when that
   voice is gone), the active voice's books first.
3. Set the voice, language and Style as for Speak. **Expressiveness** has its own value in Book mode, **0.60** by
   default: a steadier narrator for long listening. In the **Output** panel pick the format ("Save as"), and tick
   **Also make an M4B audiobook** if you want a single file for an audiobook player. **Read chapter
   titles** reads the title, then pauses, before the text; a chapter whose text already opens with its
   title (within its first few short lines) is read as it is, so the heading is not heard twice.
4. Press **Read the book**. The panel shows *Chapter k of n*, the percentage, how much audio is made out of the
   expected total, when the whole book will be ready, and the speed (for example *20× faster than real time*: an hour
   of audio takes three minutes). Finished chapters show their length, how long they took to make and a play button
   (the [player bar](#the-player-bar)); when a chapter ends, the next one plays if it is made (not with loop on). The
   one being read shows *part i of n*.
5. **Pause** stops at once and frees the GPU (Speak, Edit and training wait while a book is read); **Resume**
   continues from the sentence where it stopped. **Cancel** stops and drops the unfinished chapter (finished chapters
   stay; Resume starts that chapter again). **Open folder** shows the files.
6. While the book is paused or finished, **Change voice** reads it on with another voice: when chapters are already
   made, choose **Read all chapters again** or keep them and read only the rest with the new voice (an unfinished
   chapter always starts again, so no chapter mixes two voices). The circular arrow on a finished chapter reads that
   chapter again. Either way the book goes on reading at once, and the old chapter files are replaced. A book read
   with several voices asks first which one to change: **Narrator**, **Men** or **Women**.
7. Reading happens in the book you set up: each chapter read gets a ✓ with ▶ to play it and ↻ to read it again, and
   **Read the book** later reads the ticked chapters not read yet into the same book and folder, with the voices set
   then. Files are numbered by the chapter's place in the file, so an M4B made later keeps the book's order.

If the app closes while a book is being read, the book is shown again the next time, marked *Interrupted*: press
**Resume**. The **Your books** list on the right has one line per book, read or not yet (*Draft*, *In progress*,
*Finished*); click one to open it in the same place, as you left it, or the trash button to remove it from the list
(its audio files stay).

How it sounds: Mimvox reads whole sentences (a sentence is cut only when it is very long, and then only at a comma,
semicolon, colon or dash), keeps the punctuation the model uses for intonation, and inserts pauses that follow it:
short after a comma cut, longer after a sentence, longer still after "…" and between paragraphs, and about a second
after a chapter title. A segment that comes out much louder, higher or faster than the ones around it is made again
once, and every chapter is levelled to the same loudness (-18 LUFS), so you do not have to touch the volume between
chapters.

**Time and space.** On an RTX 4070 an untrained voice with Best quality made a book about three to five times faster
than it lasts (a real-time factor of 0.16-0.37 per chapter: 3.5 minutes of audio in 42 seconds); a trained voice or the
native accent adds a voice conversion per segment and is slower. The estimate before the start assumes 0.5 and is
replaced by the measured pace once the book runs. A 350,000-token novel is roughly 28-30 hours of audio: about 5-15
hours of generation, paused whenever you need the computer. As MP3 that is about 2.5 GB (192 kbps); as WAV about 9 GB.

#### Character voices: men and women in their own voices

With the optional **Character voices** component (Settings > Modules, 7.4 GB: llama.cpp and the Gemma 4 12B
language model; it needs a GPU with 10 GB of memory or a Mac), a book can be read by up to three voices.

1. Open the book as above. Under **Voices** choose **One voice** (everything in the active voice, as before), **Two
   voices** (the narrator and one more voice; pick whether the second voice reads the **Men** or the **Women**, and the
   narrator reads everything else) or **Three voices** (a narrator, a voice for every man, a voice for every woman).
2. **Accuracy**: **Fast** reads the book once; **Careful** reads it twice and leaves the lines the two readings
   disagree on to the narrator: fewer lines in the wrong voice, a few more read by the narrator, twice the time.
3. Press **Find who speaks**. The model reads the book on the GPU (the speech models leave the GPU meanwhile) and
   reports how many lines each voice gets and who speaks most. On an RTX 4070 a novel takes about 15-20 minutes; asking
   again for the same chapters and language is instant.
   Chapters Gemma has read get a brain beside them (yellow: no dialogue, nothing to read); only the ones not read yet
   are searched, and **Search again** reads the ticked ones anew.
4. For each role pick a saved voice, or press **Generate**: Mimvox makes a voice that suits the book (the narrator
   calm, the characters ordinary people of the main characters' age) with OmniVoice. **Auto** takes the gender Gemma
   chose; **Male** or **Female** sets it yourself. The voice joins your voices at once as "Book · role", and the next
   Generate makes it anew. Book voices are listed apart, under **Book voices** in the voice menu and on the Voices
   screen, where **Reads** changes the role a voice reads; the same book opened again picks them up for its roles.
5. **Read the book**. Read chapters are marked in the list with ✓, ▶ to play and ↻ to read again; more chapters can be
   ticked and read into the same book later.

![Three voices: the speakers found and a voice for each role](screenshots/book-voices.png)

How the lines are shared: speech goes to the voice of the speaker's gender, the author's words in the same paragraph
(*"Wait, Arthur," he said*, or after a dash, *— Стривайте, Артуре,— мовив він*) stay with the narrator. In a book told
in the first person, the narrator's own lines are the narrator's. Thoughts in quotes (*"He understands," was his
thought*) and letters whose writer never speaks are read by the narrator, a little more expressively; a letter whose
writer speaks elsewhere is read in the writer's voice. A word quoted in narration (*what a "lift" was*) stays
narration. This works in any language the speech models speak: the model finds both the speaker and the remark. On
English, Ukrainian, German, French, Italian and Spanish novels 96-100% of the lines got the right voice and at most 2%
the wrong one (Careful: about 1%); the slips are mostly in long conversations without "he said".

#### Example: an EPUB to MP3 chapters

1. Speak, switch to **Book**, **Open book…**, choose `Meditations.epub`. Three chapters appear, *English (detected)*.
2. In **Output**, "Save as" **MP3**, tick the M4B box.
3. **Read the book**. When it finishes:

```
<data>/outputs/books/Meditations (excerpts)/
  01 - Chapter 1. Time Is Running Out.mp3
  02 - Chapter 2. Do Every Act As Your Last.mp3
  03 - Chapter 3. Get Up In The Morning.mp3
  Meditations (excerpts).m4b
```

---

## 7. Edit

Edit takes an existing audio or video file and says it again in your voice, or puts its words on screen as
subtitles. Open **Edit**, then drop a file on the drop zone (or anywhere on the window) or press **Choose file…**.
The file card shows its length and format, with a button to play the original and a folder button to pick another one.

There are four modes.

| Mode | What it does | Needs |
| --- | --- | --- |
| **Translate & dub** (default) | Transcribes the speech, translates it to the language you choose and speaks it in your voice, each sentence at its original time. | Any voice, trained or not. |
| **Convert voice** | Keeps the original recording, its timing and delivery, and swaps in your voice. | Any voice; a trained one comes closer. |
| **Re-speak** | Transcribes the speech, lets you edit (or translate) the words, then speaks them again in your voice. | Any voice. |
| **Subtitle video** | Transcribes the speech, lets you fix the words, then makes a video with the original sound and your text drawn in as subtitles, over your photos for an audio file. Nothing is spoken again. | No voice. |

The Style panel on the right (Speed, Expressiveness, Voice match, Quality) is the same as on Speak. Speed and
Expressiveness do not apply to Convert voice, which keeps the original pace. Subtitle video, and Convert voice with a
voice that is not trained, hide the panel: none of it applies there.

The options of a mode appear once a file is chosen. Choices that are set once and rarely touched are one line each,
showing what is chosen now: **Accent** (*Native (American) · closest speaker*) and **Output** (*Video with the new
voice · music and sounds kept · original timing*). Press **Change** on a line: its choices open in a small panel
over the page, and nothing else moves. **Done**, or a press outside the panel, closes it.

![The Output choices of a video, open in their panel](screenshots/usage-redub-output.png)

### Example: a Ukrainian video to English in a couple of clicks

1. Open **Edit** and drop `interview.mp4` (a video of you speaking Ukrainian).
2. Keep **Translate & dub**. Set **From** to **Auto-detect** (or Ukrainian) and **To** to **English** (the default).
3. Press **Translate & dub**.

The job reads the audio, loads the speech models (the first time takes longer), transcribes, translates, speaks each
sentence and saves the result. You can use other tabs meanwhile; **Cancel** stops it. As a measured example, a
44-second Ukrainian clip took about 41 seconds end to end on an RTX 4070. The result appears under **Results** with
**Original** and **Result** buttons so you can compare them.

![A finished dub](screenshots/usage-redub-done.png)

**Translation quality.** When setup installed both translation models (the default with an NVIDIA GPU), the options
show **Translation quality**: **Better (7B)** (the default) is the larger, generally more accurate model, and
**Faster (1.8B)** translates about 2 times faster with a third of the GPU memory. The choice is remembered. Without a
GPU only the 1.8B is installed and the choice is hidden. Bosnian is translated as Croatian. Either way, a sentence that Whisper split over several lines is translated as one sentence and the
translation is then shared out over those lines, so each line keeps its own time. Ukrainian gaming slang such as
"перс" or "спавнюється" and spoken times such as "чверть на десяту" (9:15) are rewritten before translating, because
the models get them wrong. Other slang can still come out wrong: use **Review text before dubbing** to fix it.

### Keep original timing

Translate & dub and Re-speak both have **Keep original timing**, under **Output** (press **Change** on that line):

- **On** (the default for a video): *fits each phrase into the original timing; may speed up speech.* A longer
  sentence first uses the pause after it, at your pace; if that is not enough, it is spoken a bit faster, but never
  shorter than 85 % of its natural length (beyond that the speech model starts to swallow short words and the ends of
  phrases; a higher Speed still applies), then sped up slightly by ffmpeg (at most 1.15x, which keeps every sound); if it still does not fit,
  later sentences move a little. Use it for a video: it keeps the new speech in sync with the picture. When the
  output is a video (see [Dub a video and keep its music](#dub-a-video-and-keep-its-music)), it is always on: the box
  is ticked and locked.
- **Off** (the default for an audio file): *natural pace; the result can be longer.* Every sentence is spoken at your
  pace with nothing squeezed. It starts at its original time when the previous one has finished; otherwise right after
  it, with the original pause between them (up to half a second). The result card says how much longer the result is.

The choice is remembered separately for video and audio files once you change it. **Speed** in the Style panel is
your pace in both cases: at 1.3x the speech is that fast on its own, and fitting the timing does not squeeze it
further. Speech is never cut off and sentences never overlap.

### Dub a video and keep its music

When the file is a video, every mode has two more choices, and Translate & dub and Re-speak a third (there they are
under **Output**: press **Change** on that line):

- **Output: Video with new voice / Audio only.** *Video with new voice* (the default for a video, remembered) saves a
  copy of the video with your voice; the picture is copied as it is, not re-encoded (unless you add subtitles,
  below), so it keeps its full quality and takes only a second or two to write, even for 4K. The audio is saved too,
  as usual, in the **Save as** format. *Audio only* saves just the audio, as before.
- **Keep background music and sounds** (on by default, remembered). Edit splits the original sound into the voice
  and the background (music and sound effects) with the music-removal model, puts your voice over the background at
  the loudness of the original voice, and avoids clipping. If the original turned the music down under the speech,
  the music is also turned down where your voice runs past the original speech; otherwise the background is left as
  it is. Off: your voice alone, on silence.
- **Subtitles in *language*** (Translate & dub and Re-speak, with *Video with new voice*; off by default, remembered).
  The words your voice speaks (the translation, or your edited text) are drawn into the picture, each line shown
  exactly while it is spoken, also where a long sentence pushed the next one later. They roll up like YouTube's
  captions: the words appear as they are spoken, a full line moves up, at most two lines show, on a dark box, and a
  pause under 3 s keeps them on screen. **Bottom / Top** (next to the box once it is ticked) picks where
  they go: *Top* keeps them clear of subtitles the video already has at the bottom, as in many music videos.
  Drawing them in means the picture is encoded again (H.264 for MP4, MOV and MKV, VP9 for WebM), so writing the
  video takes longer: about a quarter of the video's length for 1080p on a 16-thread processor, instead of a second
  or two. MKV and WebM also get them as a subtitle track (off by default, the text is already in the picture), and
  an MP4 or MOV whose picture could not be changed gets them as a track that players show. If ffmpeg cannot draw
  subtitles (a build without libass), the video keeps its picture as it is, has the subtitles as a track to turn on
  in the player, and a notice says so.

A video result always keeps the original timing (a natural pace would drift away from the picture and from the
music), so **Keep original timing** is ticked and locked while *Video with new voice* is chosen.

Example: a Ukrainian video into English, keeping the music.

1. Open **Edit** and drop `walkthrough.mp4` (you talking Ukrainian over game music). The app splits it into voice
   and music right away, in the background, while you choose the options; on a GPU this takes about 2 seconds for
   2 minutes of video.
2. Keep **Translate & dub**, **From** Auto-detect (or Ukrainian), **To** English.
3. Leave **Output** as it is: the line reads *Video with the new voice · music and sounds kept · original timing*.
4. Press **Translate & dub**. After the speaking, the progress shows *Mixing your voice with the background* and
   *Writing the video*.
5. The Done card has **Result** to play it in the app (with its picture over the player bar), **Original** to compare, and **Show in folder**. The result is `outputs/redub_<date>_<time>.mp4`, next to the
   audio file of the same name. In **Results** the row has a **Video** badge.

The video keeps its container (MP4, MOV, MKV, WebM, AVI), its subtitles, chapters and metadata; its sound track is
replaced by the new one (AAC for MP4 and MOV, Opus for MKV and WebM, tagged with the spoken language).

**How well it separates.** Measured on a 2-minute 4K MP4 with an English voice over quiet music: the voice left in
the background was about 49 dB under the original voice, which is inaudible under the new voice; separating took
4 seconds on an RTX 4070 (about 100 seconds per 45 seconds of audio on the CPU), mixing 0.6 s and writing the video
1.7 s. Separating the voice did not help the transcription (Whisper made no fewer mistakes on the voice alone, even
with the music 10 dB louder than the voice), so Edit transcribes the original sound.

**What is lost.** Everything the model counts as voice goes with the original speaker: laughs, shouts, singing and
other people's voices are not kept, only music and sound effects. Loud effects that sound like speech can lose a
little too. Without the music-removal model (setup installs it) the video has your voice only, and a notice says why.

**Convert voice** of a video uses the separation too: the converter runs over the separated voice only, so the music
is not garbled by it, and the background is mixed back in.

### The same, with "Review text before dubbing"

Machine translation is not perfect, and names are easy to get wrong. To check the text first:

1. Tick **Review text before dubbing** before you start, then press **Translate & dub**.
2. The job stops after the translation and shows a **Review** table: the original on the left, the English on the
   right, with the time of each line.
3. Fix any line on the right. Empty lines are skipped; the trash button removes a line.
4. Press **Dub it**. Only now is the text spoken in your voice. **Discard review** drops it.

![Reviewing the translation before dubbing](screenshots/usage-redub-review.png)

### Convert voice

1. Choose a file and select **Convert voice**.
2. Press **Render**.

A trained voice is converted with its own model. A voice that is not trained is converted from its short sample with
the zero-shot converter (the **Native accent** module; the mode offers to install it when it is missing). Training
gives a closer match, so the mode recommends it and has a **Go to Train** button.

The converter runs over the whole file, so the result has exactly the original length and timing. For
an audio file, music and background noise are converted along with the voice (they are not separated), so this works
best on a clean recording of speech; for a video, the voice is separated first and the music is kept (see
[Dub a video and keep its music](#dub-a-video-and-keep-its-music)).

### Re-speak

1. Choose a file and select **Re-speak**.
2. Set **Spoken language** (or Auto-detect). Tick **Translate the transcript** and pick **To** if you want it in
   another language.
3. Press **Transcribe**. The transcript appears as editable lines with their times, and the settings above it fold
   into one line each (**Transcription**, **Accent** when it applies, **Output**), so the transcript gets the room.
4. Fix the words, delete lines you do not want, then press **Render**. To transcribe again (another language, or with
   the translation), press **Change** on the **Transcription** line; transcribing again replaces your edits.

**Keep original timing** works as in Translate & dub (see [Keep original timing](#keep-original-timing)): on, each
line is fitted into its original time; off, the lines are spoken at your natural pace one after the other.

When the text is English (spoken or translated) and the voice has no English clip, the options show the same
**Accent** choice as Speak (see [Native accent](#native-accent-english-with-an-american-accent)), and the render uses
it.

### Subtitle video

![Subtitle video over photos at their own times](screenshots/redub-subtitles.png)

1. Choose an audio or video file and select **Subtitle video**. No voice is needed, and the Style panel is hidden.
2. Set **Spoken language** (or Auto-detect) and press **Transcribe**.
3. Fix the words and delete lines you do not want, as in Re-speak. Each line's start and end are fields too (seconds or
   m:ss, to a tenth: `0:29.4`): type new ones to move the subtitle; its words are spread over the new time. Times
   that do not read, or an end before the start, turn orange and are not used. **Transcribed times** (next to the
   segment count, once a time was changed) puts every line back to the times it was transcribed with. To transcribe again, press **Change**
   on the **Transcription** line; that replaces your edits.
4. Pick **Subtitles position**: **Bottom** or **Top** (*Top* keeps them clear of subtitles the video already has).
   The choice is remembered.
5. Pick **Pictures**: for an audio file **Black** or **Photos**; for a video **Video** (its own picture), **Black** or
   **Photos**. Photos show over the sound in the same box as in [Export as…](#results-and-export): **Add photos…**,
   previews, drag to reorder, the folder button to replace one, start times, **Even starts** and **Fade in and
   between**.
6. Press **Make video**, or **Save subtitles…** above the lines to save them as a subtitle file (SRT, WebVTT or
   SBV) to upload with the video to YouTube or open in a player, with nothing burned in.

A video keeps its picture (unless Black or photos replace it), encoded again with the words drawn in, and its original sound,
in its own container. An audio file, or a video with photos, gets a 1920x1080 picture with the words on it, on black or
over your photos.

**Save subtitles…** is above the transcript in every mode, and above the translation in Translate & dub's review, so
a translation can be saved as subtitles too. The file is named after the source file and saved where you choose.

Edit remembers what you were working on: the file, each mode's transcript with your edits (switching modes keeps
them apart), its language and the photos come back after the app restarts (unless the file has been moved or deleted). The sound is also saved as the result's audio, in the
**Save as** format, so **Result** plays it in the app. In this mode **Results** lists only subtitled videos (*No
subtitled videos yet* before the first one); each row says *Subtitled* and has **Result** (the video plays over the player bar) and
**Export as…**, as other video results do.

### Supported formats and exporting

- **Input:** WAV, MP3, M4A, AAC, FLAC, OGG, Opus, AIFF, WMA (when your ffmpeg can decode it), and the video formats
  MP4, MKV, MOV, WebM and AVI. From a video, the first audio track is used.
- **Output:** 44.1 kHz audio (mono, or stereo with a kept stereo background), saved automatically as one file,
  `outputs/redub_<date>_<time>.wav`, or in the format chosen with **Save as** in the Results header (shared with
  Speak, see [Results and export](#results-and-export)). For a video with **Output: Video with new voice**, also
  `outputs/redub_<date>_<time>.mp4` (or the source's container) next to it.
- **Export as…** on a result converts its audio to WAV, MP3, FLAC, OGG, Opus, M4A or AIFF, makes a video (MP4,
  MKV, WebM, MOV) or saves its text as subtitles (SRT, WebVTT, SBV), as on Speak. A result with a video exports that video, in another container when asked.
- The **trash** button on a result in the Results list deletes it, after asking, exactly as on Speak: the saved file
  in `outputs` and its playback copy are removed and the row leaves the list. The original file you dropped is never
  touched.
- **Original** and **Result** play in the [player bar](#the-player-bar); press one again to pause it.
- The Results list survives a restart, as on Speak: your latest 50 redubs, **Show older** for more. **Original** plays
  only for redubs made since the app started (the original file is not kept). A redub saved by an older version of
  the app shows its file name and "Redubbed".

Edit uses the GPU like Speak: only one job runs at a time, and Edit is unavailable while a voice trains.

---

## 8. Tips for quality

- **A clean reference.** The speech model copies whatever is in the reference clip: noise, echo, a tired voice, a slow
  pace. Listen to it on the Voices screen and use **Choose…** to switch to a relaxed, natural-sounding clip.
- **No music, no noise.** Record in a quiet, soft room. For media files and files for Edit, prefer clips with speech
  only: background music and other voices end up in the clone or the conversion. For media references, **Remove
  background music** takes out most music; other voices stay.
- **A consistent microphone.** Use the same microphone, distance (15-20 cm) and room for every part, and for parts
  you add later. Turn off noise suppression and automatic gain in your system if you can.
- **Reference length.** The automatic reference is a 15-20 second window, and the speech model uses up to 12 seconds
  of it; media references are 8-12 seconds; per-language clips need 3-40 seconds, about 10 is best. Longer is not
  better here: clean and natural is what counts.
- **Accent across languages.** The voice keeps the accent of its reference clip, in whatever language that clip is
  spoken (Voices shows it). For the most natural result in another language, add a per-language reference clip in
  that language; for English, any voice can also use the native accent. For trained voices, Voice match is
  capped at 0.3 in other languages so the words stay clear.
- **Quality beats quantity.** Six clean minutes are better than twenty noisy ones. Re-record a part as soon as the check
  says *Please record again*, not after training.

More detail: the [recording guide](recording-guide.md).

---

## 9. Troubleshooting

| Problem | What to do |
| --- | --- |
| **"The voice engine stopped"** (banner under the header, the status button says *Engine stopped*) | Press **Retry** in the banner, or in **Settings** (the status button). The banner shows the last error line. If it keeps stopping, look at the engine log (below) and run `./setup.sh --quick-check` (or `setup.cmd --quick-check`) to verify the install. A *"not set up yet"* message means setup has not completed: run it again. |
| **Generation is slow** | The first phrase after start is always slower (the models and the voice are being prepared). Check the device on the welcome screen or by hovering the *Ready* status button: it should name your NVIDIA GPU. If setup reported the `cpu` backend, re-run setup on a machine with a supported GPU and current NVIDIA driver. Close other programs that use the GPU (games, other AI tools, browsers with hardware acceleration). **Fast** quality is about twice as fast per sentence. Do not train while you want to speak. |
| **"Not enough free GPU memory"** or **"not enough free memory (RAM)"** | Mimvox gives each model only the memory that is free and stops a job that does not fit, so the computer never runs out. Close other programs that use the graphics card or a lot of memory (games, video, browsers) and try again. 8 GB of video memory is the practical minimum. |
| **"... cannot run now: there is not enough free RAM / the graphics card does not have enough free memory".** A model did not fit in what was free at that moment (other programs, or a model too big for this computer); it was unloaded and nothing else stopped. The sentence names the model and how much was free. | Close programs that use the graphics card or a lot of memory and try again, or pick another model in the Model menu (Chatterbox runs on a 4 GB card or 8 GB of RAM). |
| **The API says the port is in use, or "another Mimvox engine"** | Another program holds port 8765: pick another **Port** in Settings > API. "Another Mimvox engine ... is already running" means `mimvox-server` runs on the same data folder: stop it, then press **Retry**. |
| **The microphone is missing** | Open the microphone chip on Voice > Record: the list is refreshed every time it opens. Plug the microphone in before opening it, check that it is enabled and not muted in your system's sound settings, and that the app is allowed to use the microphone (macOS and Windows privacy settings). *"Cannot use this microphone"* shows the system's reason. A remembered microphone that is gone falls back to the system default with a warning. |
| **"No clear speech found"** on every take | The wrong input is selected, or it is muted. Use the level test in the microphone list: the bar must move when you speak. |
| **A file is refused** | *"That kind of file is not supported"*: use one of the formats listed in [Edit](#supported-formats-and-exporting). A video without sound gives *"This file has no audio track."* |
| **Edit says the translation model is not installed** | Run setup again; it downloads the missing Edit models. |

### Where the logs are

All paths are relative to your data folder (see [the table above](#first-launch-setup-in-the-app)):

| File | What is in it |
| --- | --- |
| `logs/engine.log` | Everything the engine writes while it runs (model loading, errors). It is started fresh every time the engine starts, so copy it **before** you press Retry or restart the app if you want to keep it. |
| `tmp/train_<voice id>.log` | The full output of the last training of that voice. The `tmp` folder is emptied at every engine start. |

Setup prints its progress to the terminal it runs in; there is no separate setup log.

---

## 10. Your data folder

Everything the app makes lives in one folder (the one you chose during setup; see the defaults in
[Install](#first-launch-setup-in-the-app)). **Settings** > **Data folder** shows its path.

```
<data folder>/
  voices/
    my-voice/                    one folder per voice (the id is made from the name)
      voice.json                 name, language, training state
      reference.wav              the reference clip
      reference_uk.wav           optional per-language reference clips
      reference_media.wav        optional combined media for "Reference from media"
      dataset/part1.wav ...      your recorded parts
      original/part1.wav ...     a recording kept aside while its part uses No noise
      clean/part1.wav ...        a No noise copy kept aside while its part uses Original
      rvc/model.pth, model.index the trained voice model (after training)
  outputs/                       every generated phrase and redub, one file each (WAV unless "Save as" says otherwise),
                                 each with a <name>.result.json that lets the Results lists come back after a restart
  logs/engine.log                the engine log
  tmp/                           scratch files, emptied at every engine start (tmp/setup: setup's own)
  cache/uv/                      the Python package cache setup installs from (safe to delete; a move leaves it behind)
  settings.json                  your app settings (microphone, last choices, "Save as" format, "Remove background music",
                                 the API section)
  api/token, api/uploads/        the local API's token and the files sent to it (uploads go after 24 hours)
  books/                         each audiobook's progress, so it can be paused and resumed
  engine.lock                    held while an engine runs, so the app and mimvox-server never share the folder
  runtime/, runtime.toml         the installed engine and models (13 to 70 GB)
```

The id of a voice folder is made from its name: lower case, with letters of other scripts transliterated (for example
"My voice" becomes `my-voice`). Renaming a voice in the app does not rename its folder.

### Back up a voice

1. Close the app (so nothing is being written).
2. Copy the voice's folder, for example `voices/my-voice/`, somewhere safe. It holds the recordings, the reference
   clips and the trained model.

To restore it, close the app and copy the folder back into `voices/`. It shows up in the list on the next start. A
paused training is not part of this backup (its checkpoints live in the runtime folder); finish or discard it first.

Your generated speech is in `outputs/`; copy that folder too if you want to keep it.

### Delete a voice

On the Voices screen press **Delete** on the voice's card and confirm. This deletes the voice's folder for good. You can
also delete the folder by hand while the app is closed. To remove everything the app made, delete the whole data
folder (and `location.toml`, if setup created one for a custom location).

---

## 11. Consent and licences

- **Clone only your own voice, or the voice of a person who has given you explicit permission** (ideally in writing). Never
  use recordings of someone else taken from calls, videos or podcasts. This applies to recording, importing files,
  reference from media and Edit alike.
- **Do not use generated speech to deceive anyone**, and say that it is synthetic where the law or common decency
  expects it.
- **Generated speech is marked.** Every voice that Speak, Book, Edit and Design make carries a mark in its sound:
  very small loudness changes in narrow bands, which say "Mimvox, no licence" or carry a licence number.
  Chatterbox adds its own mark (Resemble AI's Perth) as well. Files, exports and videos also carry an "AI-generated with
  Mimvox" tag; raw AAC and PCM from the local API have no place for one. Neither can be turned off; removing them is not
  allowed. [Check a file](#check-a-file) looks for the mark.
- **Non-commercial use only in Personal mode.** For paid work you need a commercial licence and
  [Commercial mode](#commercial-mode).

The full terms are in [DISCLAIMER.md](../DISCLAIMER.md), and the licences of every component in
[THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

### Check a file

**Settings** > **Check a file** looks for Mimvox's mark in the sound of an audio or video file. It works in both modes,
without a licence and without the internet. Choose a file or drop it on the row. A long file can take some minutes; you
can close Settings meanwhile.

- The answer says which licence the mark names, or that it names none, and where in the file it was heard. The times can
  be off by about 12 seconds. A file with speech of several licences has a row for each one that was heard; speech of
  another one can be in it unheard.
- **How much speech it needs:** use at least 90 seconds, and 180 seconds when the copy is strongly compressed. Pauses do
  not count as speech. In our test 26 of 40 readers were recognised from 20 seconds of a YouTube copy, and 11 of 40 from
  10 seconds. For a file shorter than a minute the app says that the mark often cannot be read.
- **Is it valid?** opens the project's website in your browser, with the licence number in the address. **Copy the
  answer** puts it on the clipboard.
- **Only a tag:** anybody can write or change a tag, so it proves nothing, and the app does not show its number.
- **No mark found** does not mean that Mimvox was not used. Files made with version 0.12.3 or earlier have no mark that
  can be read, and a mark can be lost in a short piece or a file that was changed a lot.
- **A mark is evidence, not proof.** Somebody can have added it, and several marks laid over each other can give a
  licence number that is none of theirs. The [test of the mark](mark-test.md) has all results.

### Commercial mode

With a [commercial licence](https://hevlich.com/mimvox/commercial) you may sell what you make: audiobooks, monetised
videos, work for clients. The terms are in [COMMERCIAL-LICENSE.md](../COMMERCIAL-LICENSE.md).

**Before you buy, check your voice models.** OmniVoice does not work in Commercial mode, and neither does HolosTTS. You
need at least one of these, from **Settings** > **Modules**:

| Model | Size (about) | Languages |
| --- | --- | --- |
| ZONOS3-Mini | 2.7 GB | 43 |
| dots.tts | 5.9 GB | 53 |
| VoxCPM2 | 6.6 GB | 30; also makes voices in Design, in all 70 languages when dots.tts is installed too |
| Chatterbox | 4 GB | 23 |
| Qwen3-TTS | 8.9 GB | 10; also makes voices in Design, in all 70 languages when dots.tts is installed too |

Without a licence the app also shows a small card about it in the corner: at most once a day, 5 to 10 minutes after the
start, and never while the app is working. **Don't show again** puts it away for good.

Press **Commercial** without a licence, or open **Settings** > **Commercial licence**: the app lists the models that
Commercial mode can use and says which of them you have. It shows the size of the others for your computer. It can be
several GB more when packages that the models share have to be downloaded again. All of them work in Personal mode too. How
well each one speaks your language is in the [voice model benchmark](voice-benchmark.md).

1. The licence file comes by email after you pay. Save it on your computer.
2. Choose **Commercial** in the switch at the top of the window and press **Load licence file**. This needs the
   internet once on each computer; after that Commercial mode also works without it.
3. If none of these models is installed and turned on, the app shows *Voice models you may use commercially*
   with the list, and stays in Personal mode. Press **Modules**, install one or turn it on, and choose
   **Commercial** again.
4. Make your speech, book or dub. The mode at the time it is made decides.

- **Changing the mode** restarts the engine, so it waits: while speech is made, a book is read, a voice trains or a
  program works through the API, the switch says what is running.
- **Greyed out in Commercial mode**, with the reason: OmniVoice, voices designed with it, exact Ukrainian word stress
  (HolosTTS), and what you made in Personal mode. You can still listen to these voices and results, and delete them.
- **What you made in Personal mode stays non-commercial.** Make it again in Commercial mode. A book has **Make a
  commercial copy**: the same text as a new book, read again from the start. The old one stays.
- **Voices:** one made from recordings of a person works in both modes. One made from speech that Mimvox generated in
  Personal mode does not work in Commercial mode; a voice designed with VoxCPM2 or Qwen3-TTS does, but not the sound file
  of the take itself. The app cannot recognise every such voice, for example when an older clip of it in another language
  came from generated speech. If it does not ask, the voice is still not covered.
- **A voice of unknown origin**, for example an older one, is refused in Commercial mode until you answer the question
  *Did a model make this voice?* The app asks before it uses the voice. If a model made it, it stays refused. Through the
  API the refusal has the reason `voice_origin_unknown` and the voice's id: answer with `voices.rename` and
  `designed_by`, `none` for a recording or `unknown` if a model made it. An AI assistant asks you, then answers with
  `manage_voice`.
- **Another computer:** load the same file there, or press **Use on this computer** in **Settings** > **Commercial
  licence**. The licence is active on one computer at a time, so the old one goes back to Personal mode the next time it
  asks the licence server. You can move it as often as you like.
- **Your licence number** is in the speech you make in Commercial mode: in the sound, as very small changes in loudness,
  and in the file's tag. Raw AAC and PCM from the local API have no tag, and pieces under 0.1 seconds have no mark in
  the sound. Subtitle files carry neither. The mark is evidence. It is not a lock or a registration of copyright, and
  someone with the skill can remove it. The [test of the mark](mark-test.md) says what it survives, and
  [Your mark](https://hevlich.com/mimvox/mark) shows how to use it when a copy of your work turns up.
- **Files joined from speech of several licences** name all of them in the tag and stay licensed. One part made in
  Personal mode makes the whole file non-commercial.
- **What the app sends:** when Commercial mode is switched on, when a licence is loaded or moved, and when the app
  starts with Commercial mode chosen, it sends the licence file (with your name and licence number), a random computer
  id, the app's version, and whether you want to move the licence. They go to the licence server. Once Commercial mode
  is on, a server that does not answer does not turn it off.
