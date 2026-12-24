# App Store release profile: Mimvox

Facts and the owners' standing choices only; the order of a release is in the `app-store-release` skill.

## The app

| | |
| --- | --- |
| App Store Connect app id | 6849600099 |
| Bundle identifier | `com.hevlich.mimvox` |
| Team id | 73L32W9C88 |
| Store platforms | macOS only: Apple silicon, macOS 14 or later. No iPad version is planned |
| In-app purchase | `com.hevlich.mimvox.commercial`, non-consumable, Family Sharing off |
| Languages of the listing | English and Ukrainian drafted; the app itself has 16 |

## GitHub release

- Tag `vX.Y.Z` on `origin` (<https://github.com/tarpetos/mimvox>), made with `cargo xtask release X.Y.Z` as in
  `CONTRIBUTING.md`, "Commit messages" and the paragraphs after it.
- A pushed tag builds the normal installers and publishes the release. It uploads nothing to Apple.
- `CONTRIBUTING.md`, "Licence matters at each release", also covers `APP-STORE-LICENSE.md`, `site/privacy.html` and
  `docs/app-store/listing.md`.

## Build and upload

- Before the tag: `./scripts/build/build-mas.sh`, signed for this Mac only. Tests of the store version:
  `MACOSX_DEPLOYMENT_TARGET=14.0 cargo test -p mimvox --no-default-features --features appstore --target-dir target/mas-test`.
- For the store, in a checkout of the tag, after the first three steps in `scripts/build/README.md`:
  `MAS_PROFILE=<profile> ./scripts/build/build-mas.sh --identity distribution --build N`.
- Upload from this Mac with Xcode's Transporter or `xcrun altool --upload-package`. Not from GitHub Actions: the
  repository is public and holds no certificates.
- A build number must be higher than the last one uploaded; App Store Connect lists them.
- Last Mac build: 3 (version 0.13.2, uploaded 2026-12-20).
- The processed build: install it from TestFlight on an account that never had Mimvox and go through
  `docs/app-store-test.md`. Purchases there are free.

## Standing choices of the owners

- Manual release after the approval. No phased release for the first version.
- Merging, tagging, submitting and releasing each wait for an owner's word, every time.
- Countries: to be decided; the suggestion is all but mainland China.
- No attribution lines in commits or pull requests.
- The reviewer's test address and code stay out of every repository.
- Screenshots and texts are shown to an owner before they are uploaded.

## First submission

Not done yet. Texts: `docs/app-store/listing.md`, `docs/app-store/review-notes.md`.

## Lessons

- 2026-12-19: Applio wrote its training logs into the read-only app; only a run inside the sandbox showed it.
