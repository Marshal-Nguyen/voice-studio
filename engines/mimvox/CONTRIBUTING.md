# Contributing

Bug reports, ideas and pull requests are welcome. Open an issue first for anything larger than a small fix, so the
change can be discussed before you spend time on it.

## Terms for contributions

The project is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE.md), and its author keeps the right to
offer it under other terms, including commercial ones. To keep that possible, every contribution is accepted on these
terms:

- You confirm that you wrote the contribution yourself, or otherwise have the right to submit it under these terms.
- You grant the project's author (tarpetos) a perpetual, worldwide, non-exclusive, royalty-free, irrevocable license
  to use, copy, modify, publish, distribute, sublicense and relicense your contribution, under any terms, including
  commercial ones.
- Your contribution is published in this repository under the project's license.

Opening a pull request means you agree to these terms.

## Ground rules

- Code, comments, documentation and commit messages in English. The app shows its texts in 16 languages: the app's
  are in `crates/desktop/locales/<code>.json`, the engine's in `engine/src/mimvox_engine/locales/<code>.json`. A new
  text goes into every language's file; tests fail when one is missing.
- The app is event-driven: no polling loops, no `while True` with sleeps or timeouts. Background threads post events
  to the UI; the engine runs on one asyncio loop (see [docs/architecture.md](docs/architecture.md)).
- The engine's methods and events (parameters, results, defaults, errors) are described once, in
  [crates/api/openapi/methods.json](crates/api/openapi/methods.json); how they behave is in
  [docs/protocol](docs/protocol/README.md). Change them together with the app and the engine.
- A change that makes setup install something new the app or engine depends on (a Python package, a model, the Applio
  commit) also bumps `tools/setup/runtime_version.txt`: installed apps that update to it then ask the user to run setup
  again.
- The app must stay usable for its purpose only: cloning your own voice, or a voice you have explicit permission for
  (see [DISCLAIMER.md](DISCLAIMER.md)).

## Checks

Pull requests run one workflow, `.github/workflows/ci.yml`: the title check, the linters (`.github/workflows/lint.yml`), the tests (`.github/workflows/test.yml`) and **Paths** (below). Editing the title or text runs every check again. Run the linters and tests locally before pushing:

```
uvx ruff@0.17.5 format --check . && uvx ruff@0.17.5 check .
cargo fmt --all --check && cargo clippy --workspace --all-targets -- -D warnings && cargo test --workspace
uv run --group test pytest
```

To try the app after a change, build it with `cargo build -p mimvox --profile fast` (`target/fast/mimvox`): the
release profile without LTO and with incremental builds, so a rebuild after a change in the app takes seconds instead of
about three minutes. Releases and CI build with `--release`.

`uvx ruff@0.17.5 format .`, `uvx ruff@0.17.5 check --fix .` and `cargo fmt` fix most findings; code is formatted by them, never by hand. Python uses `pathlib` for paths. Ruff's rules are in `pyproject.toml`, rustfmt's in
`rustfmt.toml`.

Every release pull request (branch `chore/release-x.y.z`), and every pull request that changes setup (`tools/setup/`,
the uv the installers carry), also runs **Fresh setup**
(`.github/workflows/fresh-setup.yml`): `tools/setup/setup.py` on an empty data folder on Windows and Linux with each
PyTorch build (CPU, CUDA, ROCm, Intel XPU) and on macOS, with the uv the app ships and, on Windows, by the `\\?\` path the installed app uses, without models, then a check of
each environment against `tools/setup/locks`. Its checks show on the release pull request. Merge a release pull request
only after Fresh setup is green on its last commit; to run it again, push an empty commit
(`git commit --allow-empty -m "chore(release): run fresh setup again"`). On another branch, start it by hand with
`gh workflow run fresh-setup.yml --ref <branch>` once the workflow is on `master`.

Every release pull request, and every pull request that changes `tools/paths/`, `crates/path-view/` or
`.github/workflows/ci.yml`, also runs **Paths** on Linux, macOS, Windows Server 2022 and Windows Server 2025. On Linux
it runs in the temporary folder (ext4) and in `/dev/shm` (tmpfs). On Windows it runs as the image is and with long paths
turned off, each time in the temporary folder, which the image gives by a short name (`RUNNER~1`), and in `C:\o`, which
has none, and with long paths off also at the root of the drive (`C:\`): every folder must give the one record.
`tools/paths/oracle.py` creates files with hostile names (`aux.wav`, `Voice.`, a control character, a name too long) in
a new folder, through the calls that take a name as it is written. It works in that folder by the name the system gives
it, so no text of a run depends on how the folder was given, and it refuses a folder on a share or a mapped drive, and a
Python that does not take file names as UTF-8 (exit code 2, with one line that says why). It then asks the system what a
program gets under each name, each path (`..`, links, a link to a device, a link to a pipe of a share, another case, a
short name, a path past 260 characters) and each other shape of a text (relative, `C:name`, `C:/x/y`, `\\?\`, `\??\`, a
volume by its GUID, a share, a mapped drive, a pipe, a bare `nul`, a text that is at the limit only with its dots or
with a last dot or space), and what the plain path creates at the limit (a folder of 247 to 249 units, a file of 259 and
260), and checks its claims about that; it asks Python 3.10 to 3.14 and Rust's standard library (`crates/path-view`,
built with the Rust version the job names) the same and checks that they get what the system gives. Where they give
another error than the system, as under a device path, the record has each to the letter. One thing is not in a record:
what a port or the console answers. A text whose full path is `\\.\aux`, `\\.\COM1`, `\\.\con` or `\\.\conin$` opens the
port where the computer has one, and the console where the process has one, so a record holds `of this computer` there,
also where a path function of Python goes to such a path by its own reading of the text (`realpath` of `.\aux` on Python
3.13 and 3.14), and Python and Rust are only checked to reach no file and no folder; `nul` and pipes are the same on
every computer and stay to the letter. A record holds how many cases each claim checked, and a run must check as many. A
job also fails when anything could not be measured (exit code 4, a partial run), such as the Rust side, a link that
could not be made, or a mapped drive: the job maps `Z:` to `\\localhost\C$` and `Y:` to `\\LOCALHOST\c$` first. The
script calls `os` directly, because `pathlib` rewrites the paths it is asked about; what `pathlib` and `os.path` make of
each text is measured and recorded. A new image or a patch release of Python that changes an answer fails the job on the
next release pull request, before the release, until the record is refreshed.

What each system did is kept in `tools/paths/recorded/<system>.json`, named by the system (on Windows with its build,
on macOS with the major version of its kernel, which is 25 for macOS 26), its file system, whether case tells names
apart and, on Windows, whether long paths are on. Each file has a part for each Python from 3.10 to 3.14. A job fails
when there is no record for its system or its Python (exit code 3, "nothing is recorded"): that is what a new Windows
build, a new macOS, another file system or a new minor version of Python looks like. What changes under the same name
fails the job with a broken `as-recorded` claim (exit code 1), which names each line that differs: an update of an
image, a patch release of Python, a new Rust version in the job (the lines under `rust`), or a new Linux kernel, which
is not in the name because Linux takes a name as bytes whatever its version. The job names its images by version
(`ubuntu-26.04`, `macos-26`) so that both happen in a pull request that changes them. To refresh a record, take the
file from the job's log (the groups "The record ...") or from its `paths-<image>` artifact, read what changed against
the old file, and commit it to `tools/paths/recorded` in a pull request that says what the system now does differently.

The script needs Python 3.10 or newer and nothing else, and writes all it saw to one file, so it runs on any computer:
`python tools/paths/oracle.py --out result.json --recorded tools/paths/recorded --view <mimvox-path-view>`. Without
`--view`, where a symlink cannot be made, or on Windows without a drive letter mapped to a share of this computer (`net
use Z: \\localhost\C$`), the run is partial: it says what it did not measure, ends with exit code 4 and writes no record
(`--record` writes one only for a whole run whose claims about the system held). It removes what it made, also when
SIGINT, SIGTERM or SIGHUP stops it (exit code 2); a signal that comes while Python is still starting ends the script as
it ends any other, with nothing made. A run that is killed outright leaves its folder; the next run reports that folder
(exit code 1) and tells it from the folder of a run that is still going. `tools/paths/beside.py` checks that on each
system, and that a run stopped by SIGTERM says so and leaves nothing.

A pull request that adds lines under `## Unreleased` in `CHANGELOG.md` adds the same lines, translated, under
`## Unreleased` in each `docs/changelog/CHANGELOG_<XX>.md` (the suffixes of `docs/readme`), where the app reads its
notes in the app's language; a test checks that every file has as many entries there.

When nobody should go back from this version to an older one, describe why under `### Breaking changes`, the last part of
the version's section in `CHANGELOG.md` (translate the heading in the other files). Once such a release is installed, the
app's **Updates** window offers no version before it. The releases stay on GitHub.

A release is one command from `origin/master`: `cargo xtask release X.Y.Z`. It makes the branch
`chore/release-X.Y.Z`, sets the version in every crate and `Packager.toml`, turns `## Unreleased` into `## X.Y.Z` in
all changelogs, renders `docs/screenshots` and `docs/media/demo.gif` again when the app's screens changed since the last
version (`--shots` or `--no-shots` to decide), and opens the pull request. Merge it when every check is green, then
tag the merge commit `vX.Y.Z` and push the tag: that builds the installers and publishes the release.
`cargo xtask shots` renders the screenshots alone.

### Licence matters at each release

The commercial licence is sold for money and is a contract, so a wrong sentence costs more here than anywhere else.
Before a release pull request is merged, go through this list against everything that changed since the last version,
and write in the pull request "Licence matters: checked", with what you changed or "nothing to change". When in doubt,
ask the seller before the merge, not after.

- **A new or changed model, voice source or data set:** does its licence allow commercial use? If not, Commercial mode
  must grey it out, and the dialog (`licence.leaves_out`), `site/commercial.html` and `THIRD_PARTY_NOTICES.md` name it.
- **What Commercial mode allows or greys out:** does `COMMERCIAL-LICENSE.md` still describe it, and do the app's texts
  under `licence.*` and `check.*` in all 16 languages, `site/commercial.html`, `site/mark.html` and the section
  "Sell what you make" in `site/index.html` say the same?
- **Price, taxes, refunds, the seller's details:** the same in `site/commercial.html`, the app (`licence.offer_text`)
  and the licence server's texts.
- **The licence text:** `COMMERCIAL-LICENSE.md` and the copy the licence server mails are the same text with the same
  "Valid from" day. A change to it is the seller's decision and needs a new day; licences sold before keep their text.
- **The mark and "Check a file":** a change to the mark, its strength or what the app reads needs new numbers in
  `docs/mark-test.md` and `site/commercial.html`. Claim only what was measured. `site/mark.html` tells buyers how to
  use the mark: it names no way to weaken one.
- **The licence file, the public key, the server's answers:** an old licence file must still load, and the released
  version of the app must still work with the server that is running.
- **What the app sends:** a new request to any server belongs in "What the app sends, and what we keep" on
  `site/commercial.html` and in the privacy page.

## Paths

Every path that comes from outside the program (a request, a setting, an environment variable, a command line, a
file dialog) is asked of the operating system before it is used: whether it is there, what it is, the full path the
system makes of it (on Windows by `GetFullPathNameW`), and what a handle opened on it says. The system decides; there
are no tables of forbidden names or characters. The checks are in `engine/src/mimvox_engine/pathcheck.py` (standard
library only: setup loads the same file) and in `crates/engine-client/src/path.rs` and `path/full.rs`. A refusal has a
`path.*` key, which the app, the engine and setup each turn into a plain sentence.

What each system does with a path is checked by the **Paths** job (see [Checks](#checks)).

## Comments

Code explains itself through names, types and structure. A comment is the exception, written only when it is
fully justified: when a reader would otherwise get something wrong and the code cannot say it.

- **Write one** for a reason the code cannot show: a workaround for a bug or a platform quirk, a constraint from
  outside (the protocol, a thread, `unsafe`, a file format), or where a number comes from when it was measured or
  tuned (one line, with the number).
- **Do not write one** that repeats what the code or a name already says, describes a field or a function whose
  signature is clear, narrates history ("used to", "now", "since 0.3"), or explains the feature to a user.
  Architecture and behaviour belong in `docs/`, not in module headers.
- Keep it short: one or two lines. No essays, no lists of measurements, no cross-references to other files unless the
  link is the point.
- Doc comments (`///`, `//!`, Python docstrings) only on items whose contract is not obvious from the signature.
- When in doubt, leave it out.

## Commit messages

Pull requests are squash-merged: the pull request's title becomes the one commit on `master` (the pull request number
is added to it), and its description becomes the commit body. A check (`PR title`) refuses a title that does not
follow this convention ([Conventional Commits](https://www.conventionalcommits.org/)):

```
type(scope): summary
```

- **type**, one of:
  - `feat`: something new the user can do;
  - `fix`: something that did not work and now does;
  - `perf`: the same, faster or lighter;
  - `refactor`: code changed, behaviour not;
  - `docs`: documentation only;
  - `build`: installers, build scripts, dependencies;
  - `ci`: GitHub workflows;
  - `chore`: the rest (version bumps, housekeeping);
  - `revert`: undoes an earlier commit.
- **scope**, optional, one of:
  - `app`: the Rust desktop app;
  - `desktop`: what the system shows for the app outside its window (menu entry, macOS bundle texts);
  - `engine`: the Python engine;
  - `api`: the HTTP API (`crates/api`, `mimvox-server`);
  - `mcp`: the MCP server (`crates/mcp`);
  - `setup`: `setup.sh` / `setup.cmd` and `tools/setup`;
  - `site`: the project page (`site/`, `.github/workflows/pages.yml`);
  - `build`, `ci`, `docs`, `release`, `deps`.
- **summary**: what changes, as seen by a user where there is one. It has no full stop at the end. Keep it short;
  details belong in the description.
- **Breaking change**: `!` before the colon (`feat(engine)!: ...`), with the details in the description and under
  `### Breaking changes` in the changelogs (see above).

Examples:

```
feat(app): update the app from inside it on every platform
fix(setup): find setup.sh in AppImage, .deb and macOS installs
docs: explain the Book mode's chapter controls
chore(release): 0.1.6
```

Direct commits to `master` (maintainers only) follow the same convention.

## Branch names

`type/what`, with the commit types above and a few lowercase words joined by `-`: `feat/setup-locks`,
`fix/llama-unpack-rmtree`, `ci/fresh-setup`, `chore/release-0.9.2`. No tool prefix and no random suffix: a branch
made with one (`claude/name-0c5889`) is renamed before its pull request is opened.

Bring a branch up to date with `git rebase origin/master`, never by merging `master` into it. A check
(`No merge commits`) refuses a pull request that has a merge commit.
