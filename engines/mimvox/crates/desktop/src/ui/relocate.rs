use super::components::{Button, Tone};
use super::events;
use super::shell::{self, EngineStatus};
use super::theme::{Palette, radius, ty};
use super::voices::kit::{self, BtnKind};
use crate::i18n::{t, tf};
use crate::state::AppState;
use rune::{El, col, el, row, text};
use std::io::{BufRead, BufReader};
use std::path::{Path, PathBuf};

use crate::engine::path::FullPath;

#[derive(Default)]
struct Shared {
    /// `(percent 0..=100, "a/b GB")` from the latest `[move] NN% ...` line.
    progress: Option<(f32, String)>,
    tail: Vec<String>,
}

#[derive(Clone, Debug, Default)]
struct Facts {
    size: Option<u64>,
    free: Option<u64>,
    done: bool,
}

#[derive(Default)]
enum Phase {
    #[default]
    Idle,
    Picking,
    Confirm {
        target: FullPath,
        facts: Facts,
    },
    Running {
        shared: Shared,
    },
    /// The sentence, and whether the data is still in the folder it was in.
    Failed(String, bool),
}

#[derive(Default)]
pub struct RelocateState {
    phase: Phase,
    /// (folder it was measured for, bytes free on its drive).
    free: Option<(FullPath, Option<u64>)>,
}

impl RelocateState {
    pub fn busy(&self) -> bool {
        !matches!(self.phase, Phase::Idle)
    }
}

pub fn start(s: &mut AppState) {
    if s.relocate.busy() || s.shell.scripted() {
        return;
    }
    s.relocate.phase = Phase::Picking;
    let start = s.shell.data_dir.parent().filter(|d| d.is_dir()).map(|d| d.to_path_buf());
    std::thread::spawn(move || {
        let mut dialog = rfd::FileDialog::new().set_title(t("data.pick_title"));
        if let Some(dir) = start {
            dialog = dialog.set_directory(dir);
        }
        let choice = dialog.pick_folder();
        events::post(move |s| {
            if !matches!(s.relocate.phase, Phase::Picking) {
                return;
            }
            match choice {
                Some(dir) => begin_confirm(s, dir),
                None => s.relocate.phase = Phase::Idle,
            }
        });
    });
}

pub fn measure_free(s: &mut AppState) {
    if s.shell.scripted() {
        return;
    }
    let dir = s.shell.data_dir.clone();
    std::thread::spawn(move || {
        let bytes = super::onboarding::free_bytes(&dir);
        events::post(move |s| s.relocate.free = Some((dir, bytes)));
    });
}

fn dir_size(dir: &FullPath) -> u64 {
    let Ok(rd) = dir.read_dir() else { return 0 };
    rd.map(|(path, e)| match e.file_type() {
        Ok(t) if t.is_dir() => dir_size(&path),
        Ok(t) if t.is_file() => e.metadata().map_or(0, |m| m.len()),
        _ => 0,
    })
    .sum()
}

fn final_target(chosen: &FullPath) -> FullPath {
    if chosen.file_name().is_some_and(|n| n == "mimvox") { chosen.clone() } else { chosen.join("mimvox") }
}

fn begin_confirm(s: &mut AppState, chosen: PathBuf) {
    let Ok(chosen) = FullPath::full(chosen) else {
        s.relocate.phase = Phase::Idle;
        return;
    };
    let target = final_target(&chosen);
    let (from, for_target) = (s.shell.data_dir.clone(), target.clone());
    std::thread::spawn(move || {
        let size = dir_size(&from);
        let free = super::onboarding::free_bytes(&chosen);
        events::post(move |s| {
            if let Phase::Confirm { target, facts } = &mut s.relocate.phase
                && *target == for_target
            {
                *facts = Facts { size: Some(size), free, done: true };
            }
        });
    });
    s.relocate.phase = Phase::Confirm { target, facts: Facts::default() };
}

fn cancel(s: &mut AppState) {
    s.relocate.phase = Phase::Idle;
}

fn blocked(s: &AppState, target: &Path) -> Option<String> {
    let cur = &s.shell.data_dir;
    if crate::engine::path::same(target, cur) {
        return Some(t("data.same_folder"));
    }
    if crate::engine::path::within(target, cur) {
        return Some(t("data.inside"));
    }
    if let Err(refused) = super::onboarding::handed_folder(target) {
        return Some(super::onboarding::folder_refused(&refused));
    }
    if std::env::var_os("MIMVOX_DATA").is_some_and(|v| !v.is_empty()) {
        return Some(t("data.fixed"));
    }
    if super::train::is_training(s) {
        return Some(t("data.training"));
    }
    if s.speak.is_generating() {
        return Some(t("data.speaking"));
    }
    None
}

fn run(s: &mut AppState) {
    let Phase::Confirm { target, .. } = &s.relocate.phase else { return };
    let target = target.clone();
    if blocked(s, &target).is_some() {
        return;
    }
    let Ok(target) = target.plain() else { return };
    // Not the data folder: it is what moves.
    let args: Vec<std::ffi::OsString> = vec!["--move-to".into(), target.into_os_string(), "--yes".into()];
    let mut cmd = match super::setuprun::command(&args) {
        Ok(c) => c,
        Err(e) => {
            s.relocate.phase = Phase::Failed(super::errors::logged(&t("data.part_missing"), e), true);
            return;
        }
    };
    super::setuprun::stop_measuring();
    // Stop the engine first: it holds files in the data folder open.
    if let Some(old) = super::api::detach(s) {
        let _ = shell::guard(|| old.shutdown());
    }
    s.shell.engine = EngineStatus::Starting { since: shell::clock_now(s) };
    s.shell.preparing = None;

    let log = super::setuplog::SetupLog::begin_config(&args);
    let mut child = match cmd.spawn() {
        Ok(c) => c,
        Err(e) => {
            super::setuplog::line(&log, &format!("Setup could not start: {e}"));
            super::setuplog::end(&log, None, None);
            fail(s, super::errors::logged(&t("data.no_start"), e));
            return;
        }
    };
    let (out, err) = (child.stdout.take(), child.stderr.take());
    let mut readers = Vec::new();
    for stream in [
        out.map(|o| Box::new(o) as Box<dyn std::io::Read + Send>),
        err.map(|e| Box::new(e) as Box<dyn std::io::Read + Send>),
    ]
    .into_iter()
    .flatten()
    {
        let log = log.clone();
        readers.push(std::thread::spawn(move || {
            for line in BufReader::new(stream).split(b'\n').flatten() {
                // Progress bars rewrite one line with \r: look at the last piece.
                let line = String::from_utf8_lossy(&line).into_owned();
                let line = line.rsplit('\r').next().unwrap_or("").trim().to_owned();
                if !line.is_empty() {
                    super::setuplog::line(&log, &line);
                    events::post(move |s| on_line(s, line));
                }
            }
        }));
    }
    std::thread::spawn(move || {
        let status = child.wait().ok();
        let code = status.as_ref().and_then(|st| st.code());
        // Every line is posted before the exit, so the error message sees the last of them.
        for r in readers {
            let _ = r.join();
        }
        super::setuplog::end(&log, code, status.as_ref().and_then(super::setuplog::signal));
        events::post(move |s| on_exit(s, code));
    });
    s.relocate.phase = Phase::Running { shared: Shared::default() };
}

/// `[move] 42% 8.1/19.3 GB` -> `(42.0, "8.1/19.3 GB")`.
fn parse_progress(line: &str) -> Option<(f32, String)> {
    let rest = line.trim().strip_prefix("[move]")?.trim();
    let (pct, detail) = rest.split_once(char::is_whitespace).unwrap_or((rest, ""));
    let pct: f32 = pct.strip_suffix('%')?.parse().ok()?;
    Some((pct.clamp(0.0, 100.0), detail.trim().to_owned()))
}

fn fail(s: &mut AppState, why: String) {
    let old = s.shell.data_dir.clone();
    shell::restart_engine(s);
    // Setup notes in location.toml where the data is after a failed move: almost always where it was.
    let still_there = super::onboarding::data_dir() == old;
    s.relocate.phase = Phase::Failed(why, still_there);
}

fn on_line(s: &mut AppState, line: String) {
    let Phase::Running { shared } = &mut s.relocate.phase else { return };
    if let Some(p) = parse_progress(&line) {
        shared.progress = Some(p);
    }
    shared.tail.push(line);
    if shared.tail.len() > 12 {
        shared.tail.remove(0);
    }
}

/// `None` code = killed by a signal.
fn on_exit(s: &mut AppState, code: Option<i32>) {
    let Phase::Running { shared } = &s.relocate.phase else { return };
    if code == Some(0) {
        // Success: the pointer file now names the new folder, so discover() finds it.
        s.relocate.phase = Phase::Idle;
        super::onboarding::recheck(s);
        shell::restart_engine(s);
        measure_free(s);
        shell::toast(s, Tone::Success, t("data.moved"));
        return;
    }
    eprintln!("mimvox: the data move ended with {code:?}: {}", shared.tail.join(" | "));
    let reason = shared.tail.last().and_then(|l| l.strip_prefix("[move] failed: ")).map(str::trim);
    let undone = shared.tail.iter().any(|l| l.trim() == "[move] undone");
    let why = match reason.filter(|r| !r.is_empty() && !super::errors::technical(r)) {
        _ if undone => t("data.undone"),
        Some(r) => tf("data.failed_why", &[("why", &shell::sentence(r))]),
        None => t("data.stopped"),
    };
    fail(s, why);
}

pub fn summary(s: &AppState) -> String {
    s.shell.data_dir.display().to_string()
}

pub fn section(s: &AppState, p: &Palette) -> El {
    let free = match &s.relocate.free {
        Some((dir, Some(b))) if *dir == s.shell.data_dir => tf("data.free", &[("size", &gb(*b))]),
        Some((dir, None)) if *dir == s.shell.data_dir => t("data.free_unknown"),
        _ => t("data.free_checking"),
    };
    let place = col()
        .grow(1.0)
        .min_w(0.0)
        .gap(2.0)
        .child(text(s.shell.data_dir.display().to_string()).key("data-path").font(ty::LABEL).color(p.text).wrap())
        .child(text(free).key("data-free").font(ty::CAPTION).color(p.text_dim));
    col()
        .key("data-section")
        .w_full()
        .gap(12.0)
        .px(6.0)
        .pb(6.0)
        .child(text(t("data.intro")).font(ty::CAPTION).color(p.text_dim).wrap())
        .child(row().w_full().gap(16.0).center_y().child(place).children((!crate::flavour::APP_STORE).then(|| {
            Button::new(t("data.move_button"))
                .key("data-move")
                .disabled(s.relocate.busy() || !shell::engine_ready(s))
                .on_press(start)
                .build(*p)
        })))
}

fn gb(b: u64) -> String {
    format!("{:.1} GB", b as f64 / 1e9)
}

pub fn overlay(s: &AppState, p: &Palette) -> Option<El> {
    let card = match &s.relocate.phase {
        Phase::Idle | Phase::Picking => return None,
        Phase::Confirm { target, facts } => {
            let f = facts.clone();
            let block = blocked(s, target);
            let short = matches!((f.size, f.free), (Some(sz), Some(fr)) if fr < sz + sz / 20);
            let measured = if f.done {
                tf(
                    "data.measured",
                    &[
                        ("size", &f.size.map_or_else(|| t("data.size_unknown"), gb)),
                        ("free", &f.free.map_or_else(|| t("data.space_unknown"), gb)),
                    ],
                )
            } else {
                t("data.measuring")
            };
            let mut c = dialog(p, &t("data.confirm_title"))
                .child(text(t("data.moves_to")).font(ty::BODY).color(p.text_dim))
                .child(text(target.display().to_string()).font(ty::LABEL).color(p.text).wrap())
                .child(text(measured).font(ty::BODY).color(p.text_dim).wrap())
                .child(text(t("data.engine_stops")).font(ty::CAPTION).color(p.text_faint).wrap());
            if short {
                c = c.child(kit::notice(p, Tone::Danger, &t("data.no_space")));
            }
            if let Some(why) = &block {
                c = c.child(kit::notice(p, Tone::Warning, why));
            }
            c.child(
                row()
                    .w_full()
                    .justify_end()
                    .gap(10.0)
                    .child(kit::button(p, &t("data.cancel"), BtnKind::Glass, true, cancel))
                    .child(kit::button(p, &t("data.move"), BtnKind::Primary, f.done && !short && block.is_none(), run)),
            )
        }
        Phase::Running { shared } => {
            let (pct, detail) = shared.progress.clone().unwrap_or((0.0, String::new()));
            dialog(p, &t("data.moving"))
                .child(kit::progress(p, (pct / 100.0).max(0.02)))
                .child(
                    text(if detail.is_empty() { format!("{pct:.0}%") } else { format!("{pct:.0}%  ·  {detail}") })
                        .font(ty::NUM)
                        .color(p.text_dim),
                )
                .child(text(t("data.keep_open")).font(ty::CAPTION).color(p.text_faint).wrap())
        }
        Phase::Failed(msg, still_there) => dialog(p, &t("data.failed_title"))
            .child(kit::notice(p, Tone::Danger, msg))
            .children(still_there.then(|| text(t("data.still_there")).font(ty::BODY).color(p.text_dim).wrap()))
            .child(row().w_full().justify_end().child(kit::button(
                p,
                &t("data.close"),
                BtnKind::Primary,
                true,
                cancel,
            ))),
    };
    Some(
        el().key("relocate-layer")
            .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
            .center()
            .fill(rune::Color::BLACK.alpha(0.55))
            .on_press(|_: &mut AppState| {})
            .child(card),
    )
}

fn dialog(p: &Palette, title: &str) -> El {
    col()
        .key("relocate-dialog")
        .w(480.0)
        .padding(22.0)
        .gap(12.0)
        .radius(radius::PANEL)
        .fill(rune::oklcha(0.2, 0.03, 255.0, 0.96))
        .border_gradient(1.0, p.rim_top, p.rim_bottom)
        .shadow(18.0, 50.0, p.shadow)
        .child(text(title.to_owned()).font(ty::TITLE).color(p.text))
}

pub fn demo(s: &mut AppState) {
    s.shell.data_dir = FullPath::given("/home/me/.local/share/mimvox").expect("a full path");
    s.relocate.free = Some((s.shell.data_dir.clone(), Some(84_600_000_000)));
}

pub fn scenes() -> &'static [super::Scene] {
    &[("move_confirm", scene_confirm), ("move_running", scene_running), ("move_failed", scene_failed)]
}

pub fn scene_confirm(s: &mut AppState) {
    super::settings::scene_data(s);
    let facts = Facts { size: Some(31_400_000_000), free: Some(212_000_000_000), done: true };
    s.relocate.phase = Phase::Confirm { target: FullPath::given("/mnt/d/Voices/mimvox").expect("a full path"), facts };
}

pub fn scene_running(s: &mut AppState) {
    super::settings::scene_data(s);
    let shared = Shared { progress: Some((42.0, "13.2/31.4 GB".into())), ..Shared::default() };
    s.relocate.phase = Phase::Running { shared };
}

pub fn scene_failed(s: &mut AppState) {
    super::settings::scene_data(s);
    s.relocate.phase = Phase::Failed("The move failed: Not enough free space on the target drive.".into(), true);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_move_that_stops_half_way_leaves_mimvox_on_the_old_folder() {
        let mut s = AppState::default();
        let old = s.shell.data_dir.clone();
        let plain = "There is not enough free space on the new drive";
        let failed = format!("[move] failed: {plain}");
        for (last, said) in [
            (
                "[move] failed: [Errno 28] No space left on device: '/mnt/usb/mimvox/voices/anna/model.pth'. Run the \
                 same command again to resume.",
                t("data.stopped"),
            ),
            (failed.as_str(), tf("data.failed_why", &[("why", &shell::sentence(plain))])),
            (
                "[move] undone\n[move] failed: runtime.toml not written: the engine interpreter \
                 /mnt/usb/mimvox/runtime/engine/.venv/bin/python does not exist.",
                t("data.undone"),
            ),
        ] {
            s.relocate.phase = Phase::Running { shared: Shared::default() };
            on_line(&mut s, "[move] 42% 8.1/19.3 GB".into());
            for line in last.lines() {
                on_line(&mut s, line.into());
            }
            on_exit(&mut s, Some(1));
            assert!(matches!(&s.relocate.phase, Phase::Failed(msg, true) if *msg == said), "{last}");
            assert_eq!(s.shell.data_dir, old);
        }
    }
}
