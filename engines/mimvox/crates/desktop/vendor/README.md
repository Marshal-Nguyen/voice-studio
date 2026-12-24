# Vendored crates

## rune-patched

A copy of `crates/rune` from `github.com/anomalyco/rune` at the pinned rev
`2c23e0a197e7024dfa247111e3a484e9d9e5d1bb` (`src/`, `assets/`, `shaders/`, `build/` and `build.rs`), wired in with
`[patch."https://github.com/anomalyco/rune"]` in the root `Cargo.toml`. Its `Cargo.toml` is the upstream one with the
workspace inheritance inlined, the sibling crates (`rune-core`, `rune-text` and the rest) taken from the same git rev,
and the examples, tests and dev-dependencies dropped. Nothing else differs except the patches below; their lines are
marked `PATCH`.

Rune also needs its own forks of nine crates (winit, wgpu-hal, naga and others): `[patch.crates-io]` in the root
`Cargo.toml` takes them from the same rev, except winit, which is vendored too (`winit-patched`, below). Change the rev in all three places together: the root `Cargo.toml`,
`crates/desktop/Cargo.toml` and the vendored `Cargo.toml`.

The rev is the newest one whose full tests passed upstream on Linux, Windows and macOS when it was picked
(2026-12-13). `features = ["tooling"]` keeps `--scene`, `--snap` and `--script` in release builds, which
`cargo xtask shots` uses.

### Patch 1: the app draws the caption buttons itself

Upstream draws the caption buttons itself or, with `Titlebar::controls(false)`, not at all, and then the real
`HTMAXBUTTON` hit test is gone too, which the Windows snap layouts flyout over maximize needs.

- `Titlebar::custom_caption(cell_width)` (+ `custom_caption_width()`): Rune still hit-tests cells `cell_width` wide at
  the trailing edge, tracks hover and press and carries out the actions, but draws nothing in them.
- `ChromeInsets::caption: CaptionView { hovered, pressed, maximized }` and the now public `CaptionButton`: where the
  pointer is with the buttons (the system takes it as non-client input, so the view never sees it otherwise). It is
  part of the memo hash like the other insets.
- On Linux it turns on upstream's `Titlebar::own_frame`, so no system title bar is drawn above the app's header; the
  app's buttons are ordinary elements there.

Touched: `src/window/titlebar.rs`, `src/window/titlebar/caption.rs`, `src/window/chrome.rs`,
`src/platform/win32/frame.rs`, `src/runtime/input/titlebar.rs`, `src/runtime/commit/measure.rs`, `src/lib.rs`.

### Patch 2: no white flash when the window closes (Windows)

Hiding a window that presents through a flip-model swap chain lets DWM play its hide animation on a stale or white
copy of the window, so closing the app flashed white. `Win::hide` (`src/window/surface/win.rs`) cloaks the window while
it hides (`Cloak::hide_quietly`, `src/platform/win32/cloak.rs`). Upstream's `hide_now` is not enough: after it a
maximized window came back for one frame in 6 of 9 closes.

### Patch 3: motion on a fast display draws about 60 frames a second (Windows, Linux)

Upstream asks for the next frame as soon as one presents while anything animates, so on a 165 Hz display a tab switch (then a
0.72 s fade) took about 118 whole-window frames, a burst of GPU load on every click that the owner heard as coil whine.
Upstream's own `ambient_fps` is for macOS only at this rev and lifts its cap for 600 ms after input, which is when
most animations run. With the patch, a frame that only moves things waits for the next step of `motion_interval`: a whole
number of refreshes about 1/60 s long (55 Hz at 165 Hz, 72 Hz at 144 Hz, 60 Hz at 120 or 240 Hz; displays below 105 Hz
keep vsync pacing; an unknown rate takes 60 Hz). The window sleeps until then (`Win::motion_at`, a wake deadline).
Input, state changes, live values and window moves still draw at once, and a pointer move rides on the frame already on
its way unless a button holds the pointer.

Touched, under `src/window/`: `surface/pacing.rs`, `surface/presented.rs`, `surface/win.rs`, `host/draw/frame.rs`,
`host/any_host.rs`, `host/events/window/pointer.rs`, and the `Win` constructors.

### Patch 4: an element without a transition of its own leaves at once

Upstream gives every element a fade in and a fade out. When the app swaps one element for another in the same place
(Turn off / Remove for a delete confirmation, one version's notes for another's), the old one kept fading out over the
new one, and a card that lost children shrank while they were still drawn. The default now fades in as before and
removes at once (`default_transition`). Elements that set `El::transition` (menus, popovers, toasts) keep theirs.

Touched: `src/runtime/commit/apply.rs`, `src/runtime/commit/apply/exits.rs`.

### Patch 5: what the app's tests and video window read

- `Runtime::text_fits` (`src/runtime/elements/fit.rs`): every drawn text with the room it has, for the test that no text
  leaves its box in any language.
- `WindowHandle::is_full_screen` (`src/window/handle.rs`): also on Wayland, where `placement` does not say it.

### Patch 6: no private macOS names (Mac App Store)

Apple refuses apps that call private functions or name private selectors. NSCursor has no public help, zoom (before
macOS 15) or diagonal resize (before macOS 15) cursor, so these come from the system's cursor images
(`HIServices.framework/.../cursors`), as Move and Cell already did. Its busy cursor is private and its image has no
animation, so Wait and Progress show the arrow. The private `SetsCursorInBackground` stays behind the
`macos-background-cursor` feature, which Mimvox does not turn on.

Touched: `src/platform/macos/cursor.rs`.

## winit-patched

A copy of `vendor/winit` (winit 0.30.13 with Rune's changes) from the same rev, without its examples, tests and
dev-dependencies, wired in with `[patch.crates-io]`. Patches, marked `PATCH`:

- `set_blur` does nothing on macOS: it needed `CGSSetWindowBackgroundBlurRadius` and `CGSMainConnectionID`, both
  private. Rune never asks for blur on macOS.
- Ctrl+Tab and Ctrl+Esc reach `keyDown:` through `performKeyEquivalent:` instead of the private
  `_wantsKeyDownForEvent:`.
- The cursors without a public NSCursor method come from the system's cursor images, as in Rune's Patch 6.

`scripts/build/check-mas.sh` refuses a binary that names any of these again.
