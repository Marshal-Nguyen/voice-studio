use std::path::{Path, PathBuf};

use crate::engine::path::FullPath;

use rune::{Cx, El, TextEdit, col, el, row, text};
use serde_json::{Value, json};

use crate::engine::EngineMsg;
use crate::i18n::{t, tf};
use crate::state::{AppState, Screen};
use crate::ui::components::Tone;
use crate::ui::events;
use crate::ui::shell::EngineStatus as ShellEngine;
use crate::ui::theme::{self, Palette, radius, ty};
use crate::ui::voices::kit::{self, BtnKind};

/// Set by a test that runs in a process with a home of its own, so it can use the real lookup.
const OWN_HOME_TEST: &str = "MIMVOX_TEST_OWN_HOME";

fn found_data_dir() -> Result<FullPath, crate::engine::BadPath> {
    // Tests write settings and drafts: never into the user's data folder.
    if cfg!(test) && std::env::var_os(OWN_HOME_TEST).is_none() {
        let dir = match std::env::var_os("MIMVOX_DATA") {
            Some(dir) => FullPath::full(dir),
            None => FullPath::full(std::env::temp_dir())
                .and_then(|tmp| tmp.child(format!("mimvox-test-{}", std::process::id()))),
        };
        return Ok(dir.expect("a full test folder"));
    }
    crate::engine::default_data_dir().map(|dir| dir.unwrap_or_else(own_or_here))
}

fn own_or_here() -> FullPath {
    crate::engine::own_data_dir().or_else(|| FullPath::given(".").ok()).expect("a folder for Mimvox's data")
}

pub fn data_dir() -> FullPath {
    // A pointer that cannot be used keeps onboarding open and the engine off (`pointer_problem`).
    found_data_dir().unwrap_or_else(|_| own_or_here())
}

/// The data folder for the app's own files (settings, drafts, caches); none while the folder setup noted cannot be
/// used, so nothing is made in the default one meanwhile.
pub fn data_dir_in_use() -> Option<FullPath> {
    found_data_dir().ok()
}

#[derive(Debug, PartialEq)]
struct Pointer {
    said: String,
    /// The folder is only not there, as on a drive that is not connected: no setup is offered in its place.
    missing: bool,
}

/// Why the data folder that setup noted cannot be used.
fn pointer_problem() -> Option<Pointer> {
    let bad = found_data_dir().err().filter(|bad| bad.remembered)?;
    let missing = bad.missing;
    Some(Pointer { said: super::errors::logged(&remembered_sentence(&bad), bad), missing })
}

pub fn remembered_sentence(bad: &crate::engine::BadPath) -> String {
    t(if bad.missing { "paths.remembered_missing" } else { "paths.bad_remembered" })
}

pub fn runtime_toml_path() -> FullPath {
    crate::engine::env_path("MIMVOX_RUNTIME").unwrap_or_else(|| data_dir().join("runtime.toml"))
}

fn settings_path() -> FullPath {
    data_dir().join("settings.json")
}

pub(crate) fn read_settings() -> Value {
    settings_path().read_to_string().ok().and_then(|t| serde_json::from_str(&t).ok()).unwrap_or_else(|| json!({}))
}

fn write_settings(path: &FullPath, v: &Value) -> std::io::Result<()> {
    if let Some(dir) = path.parent() {
        let _ = dir.create_dir_all();
    }
    path.write_whole(serde_json::to_string_pretty(v)?)
}

pub(crate) fn update_settings(f: impl FnOnce(&mut Value)) {
    let Some(path) = data_dir_in_use().map(|dir| dir.join("settings.json")) else { return };
    let mut v = read_settings();
    if !v.is_object() {
        v = json!({});
    }
    f(&mut v);
    if let Err(e) = write_settings(&path, &v) {
        let said = super::errors::logged(&settings_not_saved(&e), e);
        events::post(move |s| {
            if !s.shell.toasts.iter().any(|shown| shown.text == said) {
                super::shell::toast(s, Tone::Warning, said);
            }
        });
    }
}

pub(super) fn settings_not_saved(e: &std::io::Error) -> String {
    use std::io::ErrorKind::{QuotaExceeded, StorageFull};
    t(if matches!(e.kind(), StorageFull | QuotaExceeded) {
        "paths.settings_not_saved"
    } else {
        "paths.settings_not_saved_denied"
    })
}

pub fn setting(key: &str) -> Option<Value> {
    read_settings().get(key).cloned()
}

pub fn save_setting(key: &str, value: Value) {
    update_settings(|v| v[key] = value);
}

pub fn saved_active_voice() -> Option<String> {
    read_settings().get("active_voice").and_then(Value::as_str).map(str::to_string)
}

pub fn save_active_voice(id: Option<&str>) {
    update_settings(|v| {
        v["active_voice"] = match id {
            Some(id) => json!(id),
            None => Value::Null,
        }
    });
}

pub fn saved_speed() -> f32 {
    read_settings().get("speed").and_then(Value::as_f64).map_or(1.0, |v| (v as f32).clamp(0.8, 1.3))
}

pub fn save_speed(speed: f32) {
    update_settings(|v| v["speed"] = json!((f64::from(speed) * 100.0).round() / 100.0));
}

/// (mode, spoken language, review before dubbing, translate-to); each `None` when never saved.
pub fn saved_redub_prefs() -> (Option<String>, Option<String>, Option<bool>, Option<String>) {
    let v = read_settings();
    let text = |k: &str| v.get(k).and_then(Value::as_str).filter(|s| !s.is_empty()).map(str::to_string);
    (text("redub_mode"), text("redub_language"), v.get("redub_review").and_then(Value::as_bool), text("redub_target"))
}

pub fn save_redub_prefs(mode: &str, language: &str, review: bool, target: &str) {
    update_settings(|v| {
        v["redub_mode"] = json!(mode);
        v["redub_language"] = json!(language);
        v["redub_review"] = json!(review);
        v["redub_target"] = json!(target);
    });
}

/// `None` = system default.
pub fn saved_microphone() -> Option<String> {
    read_settings().get("microphone").and_then(Value::as_str).filter(|m| !m.is_empty()).map(str::to_string)
}

pub fn save_microphone(name: Option<&str>) {
    update_settings(|v| {
        v["microphone"] = match name {
            Some(n) => json!(n),
            None => Value::Null,
        }
    });
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct DeviceInfo {
    pub backend: Option<String>,
    pub name: Option<String>,
    pub vram_gb: Option<f32>,
    pub version: Option<String>,
    pub vendor: Option<String>,
    pub cpu_fallback: Vec<String>,
}

impl DeviceInfo {
    fn from_hello(h: &crate::engine::protocol::Hello) -> DeviceInfo {
        let some = |v: &str| (!v.is_empty()).then(|| v.to_owned());
        DeviceInfo {
            backend: some(&h.device.backend),
            name: some(&h.device.name),
            vram_gb: (h.device.vram_gb > 0.0).then_some(h.device.vram_gb),
            version: some(&h.version),
            vendor: some(&h.device.vendor),
            cpu_fallback: h.device.cpu_fallback.clone(),
        }
    }

    fn on_cpu(&self, part: &str) -> bool {
        self.cpu_fallback.iter().any(|p| p == "all" || p == part)
    }
}

pub struct OnboardingState {
    pub runtime_present: bool,
    pointer: Option<Pointer>,
    pub runtime_outdated: bool,
    pub device: Option<DeviceInfo>,
    pub setup_note: Option<(Tone, String)>,
    pub setup_started: bool,
    /// Passed to setup as `--data-dir`.
    pub location: TextEdit,
    /// (path it was measured for, bytes).
    free_space: Option<(String, Option<u64>)>,
    free_asked: String,
    free_due: Option<f64>,
    free_seen: String,
    /// The location as typed when the system did not let Mimvox make a file there.
    unwritable: Option<String>,
    picking: bool,
}

/// Measured on `path` or its nearest existing parent.
pub(crate) fn free_bytes(path: &Path) -> Option<u64> {
    let path = FullPath::full(path).ok()?;
    crate::engine::path::free_space(&std::iter::successors(Some(path), FullPath::parent).find(|p| p.is_dir())?)
}

impl Default for OnboardingState {
    fn default() -> Self {
        let pointer = pointer_problem();
        OnboardingState {
            runtime_present: pointer.is_none() && runtime_toml_path().is_file(),
            pointer,
            runtime_outdated: runtime_outdated(),
            device: None,
            setup_note: None,
            setup_started: false,
            location: TextEdit::new(data_dir().display().to_string()),
            free_space: None,
            free_asked: String::new(),
            free_due: None,
            free_seen: String::new(),
            unwritable: None,
            picking: false,
        }
    }
}

pub fn needed(s: &AppState) -> bool {
    !s.onboarding.runtime_present
}

pub fn backend(s: &AppState) -> Option<&str> {
    s.onboarding.device.as_ref().and_then(|d| d.backend.as_deref())
}

/// Where voice training runs: the processor when the Intel GPU failed it.
pub fn training_backend(s: &AppState) -> Option<&str> {
    match &s.onboarding.device {
        Some(d) if d.on_cpu("voice_training") => Some("cpu"),
        _ => backend(s),
    }
}

#[cfg(not(feature = "appstore"))]
const INTEL_ISSUE: &str = "https://github.com/tarpetos/mimvox/issues/233";

fn gpu_fallback_text(parts: &[String]) -> Option<String> {
    let has = |part: &str| parts.iter().any(|p| p == part);
    let text = if has("all") {
        t("gpu_fallback.all")
    } else {
        match (has("speech"), has("voice_training")) {
            (true, true) => t("gpu_fallback.both"),
            (true, false) => t("gpu_fallback.speech"),
            (false, true) => t("gpu_fallback.voice_training"),
            (false, false) => return None,
        }
    };
    Some(text)
}

pub fn gpu_fallback_banner(s: &AppState, p: Palette) -> Option<El> {
    use super::components::{glass_card, icon_el, icons};
    if s.screen == Screen::Onboarding {
        return None;
    }
    let message = gpu_fallback_text(&s.onboarding.device.as_ref()?.cpu_fallback)?;
    let row_ = row()
        .key("gpu-fallback-banner")
        .w_full()
        .px(14.0)
        .py(9.0)
        .gap(12.0)
        .center_y()
        .child(icon_el(&icons::ALERT, 16.0, p.warn))
        .child(text(message).font(ty::CAPTION).color(p.text).wrap().max_lines(3).grow(1.0).min_w(0.0))
        .children(report_button(p));
    Some(el().w_full().px(16.0).child(glass_card(p).w_full().child(row_)))
}

#[cfg(not(feature = "appstore"))]
fn report_button(p: Palette) -> Option<El> {
    use super::components::{Button, icons};
    let report = Button::new(t("gpu_fallback.report")).small().icon(&icons::OPEN).key("gpu-fallback-report");
    Some(
        report
            .on_press_tx(|_, tx| {
                let _ = tx.open_url(INTEL_ISSUE);
            })
            .build(p),
    )
}

#[cfg(feature = "appstore")]
fn report_button(_: Palette) -> Option<El> {
    None
}

/// The data folder setup noted is not there, as on a drive that is not connected: only that is said.
pub fn folder_missing(s: &AppState) -> bool {
    s.onboarding.pointer.as_ref().is_some_and(|pointer| pointer.missing)
        && !s.onboarding.runtime_present
        && s.setup.phase == super::setuprun::Phase::Idle
}

pub fn recheck(s: &mut AppState) -> bool {
    if folder_missing(s) {
        let pointer = pointer_problem();
        if pointer.as_ref().is_some_and(|pointer| pointer.missing) {
            s.onboarding.pointer = pointer;
            return false;
        }
        super::shell::start_again(s);
        return true;
    }
    let was_outdated = s.onboarding.runtime_outdated;
    s.onboarding.runtime_outdated = runtime_outdated();
    if was_outdated && !s.onboarding.runtime_outdated {
        // Setup brought the runtime up to date: the running engine still has the old packages loaded.
        super::shell::restart_engine(s);
        super::shell::toast(s, Tone::Success, t("onboarding.runtime_updated"));
        return true;
    }
    let was = s.onboarding.runtime_present;
    s.onboarding.pointer = pointer_problem();
    s.onboarding.runtime_present = s.onboarding.pointer.is_none() && runtime_toml_path().is_file();
    if s.onboarding.runtime_present && !was {
        // Setup may have moved the data dir (location.toml pointer): follow it.
        let dir = data_dir();
        s.shell.data_dir = dir.clone();
        s.record.data_dir = Some(dir);
    }
    s.onboarding.runtime_present != was
}

/// `tools/setup/runtime_version.txt`, the file setup also reads.
fn required_runtime() -> Option<u32> {
    let text = crate::engine::find_resources()?.join("tools/setup/runtime_version.txt").read_to_string().ok()?;
    text.lines().map(str::trim).find(|l| !l.is_empty() && !l.starts_with('#'))?.parse().ok()
}

fn runtime_outdated() -> bool {
    // Setup up to 0.11.1 left Macs without Homebrew without ffmpeg.
    let no_ffmpeg = || cfg!(target_os = "macos") && super::ffmpeg::path().is_none();
    runtime_toml_path().is_file()
        && (required_runtime()
            .is_some_and(|need| older_than(&runtime_toml_path().read_to_string().unwrap_or_default(), need))
            || no_ffmpeg())
}

/// Runtimes set up before the version was recorded count as 1.
fn older_than(runtime: &str, need: u32) -> bool {
    let runtime = runtime.parse::<toml::Table>().unwrap_or_default();
    let value = |table: &str, key: &str| runtime.get(table)?.get(key).cloned();
    let installed = value("setup", "runtime_version").and_then(|v| v.as_integer()).map_or(1, |v| v.max(0) as u32);
    let intel_training =
        value("device", "backend").is_some_and(|b| b.as_str() == Some("xpu")) && value("python", "rvc").is_some();
    // Version 11 changes only voice training on Intel GPUs.
    installed < if need == 11 && !intel_training { 10 } else { need }
}

/// The parts whose own install card this screen shows: the banner leaves their lines to the card.
fn own_cards(s: &AppState) -> &'static [&'static str] {
    match s.screen {
        Screen::Train => &["training"],
        Screen::Redub => &["translation"],
        Screen::Design if super::design::designers(s).is_empty() => &super::design::DESIGNERS,
        _ => &[],
    }
}

fn run_setup_update(s: &mut AppState) {
    super::setuprun::update_runtime(s);
}

pub fn runtime_banner(s: &AppState, p: Palette) -> Option<El> {
    use super::components::{Button, glass_card, icon_el, icons, progress_bar};
    use super::setuprun;
    let running = setuprun::running(s);
    let missing = if running { None } else { setuprun::missing_list(s, p, own_cards(s)) };
    if !(s.onboarding.runtime_outdated || running || missing.is_some()) || s.screen == Screen::Onboarding {
        return None;
    }
    let (title, detail) = if running {
        let step = setuprun::current(s).map(setuprun::Step::name).unwrap_or_else(|| t("setup.starting"));
        let title = setuprun::installing(s).unwrap_or_else(|| tf("onboarding.updating", &[("step", &step)]));
        (title, setuprun::status_line(s))
    } else if missing.is_some() {
        (t("onboarding.missing_title"), t("onboarding.missing_parts"))
    } else if let setuprun::Phase::Error(e) = &s.setup.phase {
        (t("onboarding.update_stopped"), e.get())
    } else if s.setup.phase == setuprun::Phase::Stopped {
        (t("onboarding.update_stopped"), t("setup.stopped"))
    } else if let setuprun::Phase::Finished(false) = &s.setup.phase {
        (t("onboarding.update_unfinished"), t("onboarding.update_failed_steps"))
    } else {
        (t("onboarding.update_needed"), tf("onboarding.update_needed_text", &[("version", &env!("CARGO_PKG_VERSION"))]))
    };
    let title = text(title).font(ty::LABEL).color(p.text);
    if let Some(list) = missing {
        let hide = Button::new(t("onboarding.hide"))
            .ghost()
            .small()
            .key("runtime-missing-hide")
            .on_press(|s| s.setup.missing.clear())
            .build(p);
        let info = col()
            .grow(1.0)
            .min_w(0.0)
            .gap(2.0)
            .child(row().w_full().gap(12.0).center_y().child(title.grow(1.0).min_w(0.0)).child(hide))
            .child(text(detail).font(ty::CAPTION).color(p.text_dim).wrap().max_lines(2))
            .child(list.pt(4.0));
        let row_ = row()
            .key("runtime-banner")
            .w_full()
            .px(14.0)
            .py(9.0)
            .gap(12.0)
            .child(icon_el(&icons::ALERT, 16.0, p.warn).mt(4.0))
            .child(info);
        return Some(el().w_full().px(16.0).child(glass_card(p).w_full().child(row_)));
    }
    let mut info = col()
        .grow(1.0)
        .min_w(0.0)
        .gap(2.0)
        .child(title)
        .child(text(detail).font(ty::CAPTION).color(p.text_dim).wrap().max_lines(2));
    if running {
        info = info.child(el().w_full().pt(4.0).child(progress_bar(p, Some(setuprun::progress(s)))));
    }
    let button = if running {
        Button::new(t("onboarding.cancel")).ghost().small().key("runtime-cancel").on_press(setuprun::cancel).build(p)
    } else {
        Button::new(t("onboarding.run_setup"))
            .primary()
            .small()
            .icon(&icons::REFRESH)
            .key("runtime-setup")
            .on_press(run_setup_update)
            .build(p)
    };
    let row_ = row()
        .key("runtime-banner")
        .w_full()
        .px(14.0)
        .py(9.0)
        .gap(12.0)
        .center_y()
        .child(if running {
            icon_el(&super::formats::DOWNLOAD, 16.0, p.accent)
        } else {
            icon_el(&icons::ALERT, 16.0, p.warn)
        })
        .child(info)
        .child(button);
    Some(el().w_full().px(16.0).child(glass_card(p).w_full().child(row_)))
}

/// True when the state changed.
pub fn on_focus(s: &mut AppState) -> bool {
    (!s.onboarding.runtime_present || s.onboarding.runtime_outdated) && !s.shell.scripted() && recheck(s)
}

const FREE_DEBOUNCE_S: f64 = 0.4;

/// The list of what to install.
pub fn shows_sizes(s: &AppState) -> bool {
    s.screen == Screen::Onboarding && !s.onboarding.runtime_present
}

pub fn settle(s: &mut AppState) -> bool {
    if s.screen != Screen::Onboarding || s.onboarding.runtime_present || s.shell.scripted() {
        s.onboarding.free_due = None;
        return false;
    }
    let now = s.shell.now;
    let o = &mut s.onboarding;
    let path = clean_location(&o.location.text);
    if path == o.free_asked {
        o.free_due = None;
        return false;
    }
    if path != o.free_seen || o.free_due.is_none() {
        o.free_seen = path.clone();
        o.free_due = Some(now + FREE_DEBOUNCE_S);
        return false;
    }
    match o.free_due {
        Some(due) if now + 1e-3 >= due => {
            o.free_due = None;
            o.free_asked = path.clone();
            std::thread::spawn(move || {
                let bytes = free_bytes(Path::new(&path));
                let denied = crate::engine::path::writable(Path::new(&path))
                    .is_err_and(|refused| refused.refusal == crate::engine::path::Refusal::Denied);
                events::post(move |s| {
                    s.onboarding.unwritable = denied.then(|| path.clone());
                    s.onboarding.free_space = Some((path, bytes));
                });
            });
        }
        _ => {}
    }
    false
}

pub fn next_due(s: &AppState) -> Option<f64> {
    s.onboarding.free_due
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    match msg {
        EngineMsg::Ready(h) => {
            s.onboarding.device = Some(DeviceInfo::from_hello(h));
            s.onboarding.runtime_present = true;
        }
        EngineMsg::Event(ev) if ev.event == "device.cpu_fallback" => {
            let parts = ev
                .data
                .get("parts")
                .and_then(Value::as_array)
                .map(|a| a.iter().filter_map(Value::as_str).map(str::to_owned).collect::<Vec<_>>());
            if let (Some(d), Some(parts)) = (s.onboarding.device.as_mut(), parts) {
                d.cpu_fallback = parts;
            }
        }
        _ => {}
    }
}

fn pick_location(s: &mut AppState) {
    if s.onboarding.picking || s.shell.scripted() {
        return;
    }
    s.onboarding.picking = true;
    let start = PathBuf::from(s.onboarding.location.text.trim());
    std::thread::spawn(move || {
        let mut dialog = rfd::FileDialog::new().set_title(crate::i18n::t("dialog.install_location_title"));
        let start = FullPath::full(start).ok().filter(|d| d.is_dir()).map(|d| d.to_path_buf());
        if let Some(dir) = start.or_else(dirs::home_dir) {
            dialog = dialog.set_directory(dir);
        }
        let choice = dialog.pick_folder();
        events::post(move |s| {
            s.onboarding.picking = false;
            if let Some(dir) = choice {
                s.onboarding.location = TextEdit::new(dir.display().to_string());
            }
        });
    });
}

/// The typed location without the spaces and quotes a pasted path often brings.
fn clean_location(typed: &str) -> String {
    typed.trim().trim_matches('"').trim().to_owned()
}

// Setup's own limit: the deepest files go about 175 characters below the data folder, and Windows without long paths
// allows 260.
const LONG_LOCATION: usize = 80;

/// Why setup cannot use the typed location, as a sentence for under the field.
fn location_problem(typed: &str) -> Option<String> {
    let path = clean_location(typed);
    if path.is_empty() {
        return None;
    }
    if let Err(refused) = handed_folder(Path::new(&path)) {
        return Some(folder_refused(&refused));
    }
    (cfg!(windows) && path.chars().count() > LONG_LOCATION && !crate::engine::path::long_paths_enabled())
        .then(|| t("onboarding.location_too_long"))
}

/// [`location_problem`], or that the system did not let Mimvox write there.
fn typed_location_problem(o: &OnboardingState) -> Option<String> {
    location_problem(&o.location.text).or_else(|| {
        (o.unwritable.as_deref() == Some(clean_location(&o.location.text).as_str())).then(|| t("paths.save_denied"))
    })
}

/// A folder for Mimvox's data that setup and the engine can be handed and can put on `PATH`.
pub fn handed_folder(path: &Path) -> Result<(), crate::engine::path::Refused> {
    use crate::engine::path;
    path::folder(path)?;
    path::listable(path)?;
    path::plain(path).map(drop)
}

/// Why a folder cannot hold Mimvox's data, as a sentence.
pub fn folder_refused(refused: &crate::engine::path::Refused) -> String {
    use crate::engine::path::{LIST_SEPARATOR, Refusal};
    match refused.refusal {
        Refusal::NotFull => t("onboarding.location_not_full"),
        Refusal::NotFolder => t("onboarding.location_not_folder"),
        Refusal::Listed => tf("onboarding.location_separator", &[("char", &LIST_SEPARATOR)]),
        Refusal::Denied => t("paths.save_denied"),
        _ => t("onboarding.location_bad_name"),
    }
}

fn run_setup(s: &mut AppState) {
    let location = clean_location(&s.onboarding.location.text);
    s.onboarding.setup_started = true;
    super::setuprun::start(s, &location);
}

fn finish(s: &mut AppState) {
    super::shell::set_screen(s, Screen::Record);
}

pub fn view(s: &AppState, cx: &mut Cx<AppState>) -> El {
    let p = theme::palette(s, cx);
    let o = &s.onboarding;

    let hero = row().w_full().gap(16.0).center_y().child(crate::ui::shell::brand_mark(s, 56.0)).child(
        col()
            .gap(4.0)
            .child(text(t("onboarding.welcome")).font(ty::DISPLAY).color(p.text))
            .child(text("Mimvox").font(ty::TITLE).color(p.text_dim)),
    );

    let intro = text(t("onboarding.intro")).font(ty::BODY).color(p.text_dim).wrap();

    let steps = row()
        .w_full()
        .gap(12.0)
        .child(step(&p, 1, &t("onboarding.step_record"), &t("onboarding.step_record_sub")))
        .child(step(&p, 2, &t("onboarding.step_train"), &t("onboarding.step_train_sub")))
        .child(step(&p, 3, &t("onboarding.step_speak"), &t("onboarding.step_speak_sub")));

    let mut page = col().w_full().gap(18.0).child(kit::panel(&p).gap(18.0).child(hero).child(intro).child(steps));
    page = page.child(engine_card(&p, s));

    if folder_missing(s) {
        return kit::page(page);
    }
    let ready = o.runtime_present;
    let hint = if !o.runtime_present { t("onboarding.hint_setup_first") } else { t("onboarding.hint_ready") };
    page = page.child(
        row()
            .w_full()
            .gap(14.0)
            .center_y()
            .justify_end()
            .child(text(hint).font(ty::CAPTION).color(p.text_dim))
            .child(kit::big_button(&p, &t("onboarding.get_started"), ready, finish)),
    );
    kit::page(page)
}

fn step(p: &Palette, n: u32, title: &str, sub: &str) -> El {
    col()
        .grow(1.0)
        .min_w(0.0)
        .gap(8.0)
        .padding(14.0)
        .radius(radius::CARD)
        .fill(p.well)
        .border(1.0, p.well_rim)
        .child(
            el().size(24.0, 24.0)
                .radius(radius::CONTROL)
                .center()
                .fill(p.accent.alpha(0.25))
                .child(text(n.to_string()).font(ty::LABEL).color(p.accent)),
        )
        .child(text(title.to_string()).font(ty::TITLE).color(p.text))
        .child(text(sub.to_string()).font(ty::CAPTION).color(p.text_dim).wrap())
}

/// The App Store build's data folder is its container.
fn choice_of_folder(p: &Palette, o: &OnboardingState) -> Vec<El> {
    if crate::flavour::APP_STORE {
        return Vec::new();
    }
    let field = kit::field(p, &o.location, &t("onboarding.location_placeholder"), |s: &mut AppState| {
        &mut s.onboarding.location
    });
    vec![
        field,
        kit::button(p, &t("onboarding.change_location"), BtnKind::Glass, !o.picking, pick_location)
            .key("location-pick"),
    ]
}

/// `needed_gb`: `None` while it is not known.
fn location_block(p: &Palette, o: &OnboardingState, needed_gb: Option<f32>) -> El {
    let free = o.free_space.clone();
    let (line, tone_ok) = match free {
        Some((path, Some(b))) if path == clean_location(&o.location.text) => {
            let short = needed_gb.filter(|&needed| (b as f64 / 1e9) < f64::from(needed));
            let free = format!("{:.1}", b as f64 / 1e9);
            let line = match short {
                None => tf("onboarding.free", &[("free", &free)]),
                Some(needed) => tf("onboarding.free_short", &[("free", &free), ("needed", &format!("{needed:.0}"))]),
            };
            (line, short.is_none())
        }
        Some((path, None)) if path == clean_location(&o.location.text) => (t("onboarding.free_unknown"), true),
        _ => (t("onboarding.free_checking"), true),
    };
    col()
        .key("location")
        .w_full()
        .gap(8.0)
        .child(text(t("onboarding.location")).font(ty::LABEL).color(p.text))
        .child(row().w_full().gap(10.0).center_y().children(choice_of_folder(p, o)))
        .child(
            text(tf("onboarding.location_hint", &[("free", &line)]))
                .font(ty::CAPTION)
                .color(if tone_ok { p.text_faint } else { p.warn })
                .wrap(),
        )
        .children(match typed_location_problem(o) {
            Some(problem) => Some(text(problem).font(ty::CAPTION).color(p.warn).wrap()),
            None => {
                let path = clean_location(&o.location.text);
                (!path.is_empty() && !FullPath::full(&path).is_ok_and(|dir| dir.is_dir()))
                    .then(|| text(t("onboarding.folder_new")).font(ty::CAPTION).color(p.text_dim).wrap())
            }
        })
}

fn engine_card(p: &Palette, s: &AppState) -> El {
    let o = &s.onboarding;
    let mut card = kit::card(p).gap(14.0).child(text(t("onboarding.engine_title")).font(ty::TITLE).color(p.text));
    if let Some(pointer) = o.pointer.as_ref().filter(|_| folder_missing(s)) {
        return card.child(kit::notice(p, Tone::Warning, &pointer.said));
    }

    let (badge, line) = if super::setuprun::running(s) {
        (kit::badge(p, &t("onboarding.badge_setting_up"), Tone::Accent), t("onboarding.engine_installing"))
    } else if o.runtime_present {
        (kit::badge(p, &t("onboarding.badge_found"), Tone::Success), t("onboarding.engine_installed"))
    } else {
        (kit::badge(p, &t("onboarding.badge_missing"), Tone::Warning), t("onboarding.engine_missing"))
    };
    card =
        card.child(row().w_full().gap(10.0).center_y().child(badge).child(text(line).font(ty::BODY).color(p.text_dim)));

    let run = &s.setup;
    let running = super::setuprun::running(s);
    if !o.runtime_present || running || run.phase != super::setuprun::Phase::Idle {
        if !o.runtime_present && run.phase == super::setuprun::Phase::Idle {
            if let Some(pointer) = &o.pointer {
                card = card.child(kit::notice(p, Tone::Warning, &pointer.said));
            }
            card = card
                .child(text(t("onboarding.setup_intro")).font(ty::CAPTION).color(p.text_dim).wrap())
                .child(super::setuprun::chooser(s, *p))
                .child(location_block(p, o, super::setuprun::chosen_gb(s).map(|gb| gb + 4.0)));
        } else {
            if run.phase == super::setuprun::Phase::Finished(true) && !run.missing.is_empty() {
                card = card
                    .child(kit::notice(p, Tone::Warning, &t("onboarding.missing_parts")))
                    .children(super::setuprun::missing_list(s, *p, &[]));
            }
            card = card.child(super::setuprun::panel(s, *p));
        }
        match &run.phase {
            super::setuprun::Phase::Error(e) => card = card.child(kit::notice(p, Tone::Danger, &e.get())),
            super::setuprun::Phase::Stopped => card = card.child(kit::notice(p, Tone::Neutral, &t("setup.stopped"))),
            super::setuprun::Phase::Finished(true) if !run.missing.is_empty() => {}
            super::setuprun::Phase::Finished(true) => {
                card = card.child(kit::notice(p, Tone::Success, &t("onboarding.setup_finished")))
            }
            super::setuprun::Phase::Finished(false) => {
                card = card.child(kit::notice(p, Tone::Danger, &t("onboarding.steps_failed")))
            }
            _ => {}
        }
        let mut buttons = row().gap(10.0);
        if running {
            buttons =
                buttons.child(kit::button(p, &t("onboarding.cancel"), BtnKind::Glass, true, super::setuprun::cancel));
        } else if !o.runtime_present || !matches!(run.phase, super::setuprun::Phase::Finished(true)) {
            let label = if o.setup_started { t("onboarding.run_setup_again") } else { t("onboarding.run_setup") };
            let ok = typed_location_problem(o).is_none();
            buttons = buttons.child(kit::button(p, &label, BtnKind::Primary, ok, run_setup));
        }
        let failed = matches!(run.phase, super::setuprun::Phase::Error(_) | super::setuprun::Phase::Finished(false));
        if failed && run.log_file.is_some() {
            buttons =
                buttons.child(kit::button(p, &t("setup.open_log"), BtnKind::Glass, true, super::setuprun::open_log));
        }
        if !run.log.is_empty() {
            let label = if run.show_log { t("onboarding.hide_details") } else { t("onboarding.show_details") };
            buttons = buttons.child(kit::button(p, &label, BtnKind::Glass, true, super::setuprun::toggle_log));
        }
        card = card.child(buttons);
    }
    if let Some((tone, msg)) = &o.setup_note {
        card = card.child(kit::notice(p, *tone, msg));
    }

    match &s.shell.engine {
        ShellEngine::Idle | ShellEngine::Starting { .. } if o.runtime_present => {
            card = card.child(text(t("onboarding.engine_starting")).font(ty::CAPTION).color(p.text_faint));
        }
        ShellEngine::Stopped { detail, .. } if !running => {
            let text = tf("onboarding.engine_stopped", &[("detail", detail)]);
            card = card.child(kit::notice(p, Tone::Danger, text.trim_end()));
        }
        ShellEngine::Unavailable { reason } if reason != super::shell::NOT_INSTALLED => {
            card = card.child(kit::notice(p, Tone::Warning, reason));
        }
        _ => {}
    }

    if let Some(d) = &o.device {
        card = card.child(el().w_full().h(1.0).fill(p.rim_bottom));
        let backend = d.backend.as_deref().map_or_else(|| t("onboarding.backend_unknown"), backend_label);
        let mut rows = col().gap(6.0);
        rows = rows.child(kv(
            p,
            &t("onboarding.device"),
            d.name.clone().unwrap_or_else(|| t("onboarding.device_unknown")),
        ));
        if let Some(v) = d.vram_gb {
            rows = rows.child(kv(p, &t("onboarding.video_memory"), format!("{v:.0} GB")));
        }
        rows = rows.child(kv(p, &t("onboarding.backend"), backend));
        card = card.child(rows);
        match d.backend.as_deref() {
            Some("cpu") => {
                card = card.child(kit::notice(p, Tone::Warning, &t("onboarding.no_gpu")));
            }
            Some("mps") => card = card.child(kit::notice(p, Tone::Warning, &t("onboarding.mps"))),
            _ => {
                if d.vram_gb.is_some_and(|v| v < 6.0) {
                    card = card.child(kit::notice(p, Tone::Warning, &t("onboarding.low_vram")));
                }
            }
        }
    }
    card
}

fn backend_label(backend: &str) -> String {
    match backend {
        "cuda" => "CUDA".into(),
        "rocm" => "ROCm".into(),
        "xpu" => "Intel XPU".into(),
        other => other.to_uppercase(),
    }
}

fn kv(p: &Palette, k: &str, v: String) -> El {
    row()
        .w_full()
        .gap(12.0)
        .child(text(k.to_string()).font(ty::CAPTION).color(p.text_faint).w(110.0))
        .child(text(v).font(ty::BODY).color(p.text).grow(1.0).min_w(0.0).truncate())
}

fn base(s: &mut AppState) {
    s.screen = Screen::Onboarding;
    s.shell.set_engine(ShellEngine::Unavailable { reason: super::shell::NOT_INSTALLED.into() });
    s.onboarding = OnboardingState {
        runtime_present: false,
        pointer: None,
        device: None,
        setup_note: None,
        setup_started: false,
        ..OnboardingState::default()
    };
    let loc = "/home/me/.local/share/mimvox".to_string();
    s.onboarding.location = TextEdit::new(loc.clone());
    s.onboarding.free_asked = loc.clone();
    s.onboarding.free_space = Some((loc, Some(412_300_000_000)));
}

fn device(backend: &str, name: &str, vram: f32) -> Option<DeviceInfo> {
    Some(DeviceInfo {
        backend: Some(backend.into()),
        name: Some(name.into()),
        vram_gb: Some(vram),
        version: Some("0.1.0".into()),
        vendor: None,
        cpu_fallback: Vec::new(),
    })
}

fn scene_welcome(s: &mut AppState) {
    base(s);
}
fn scene_setup_missing(s: &mut AppState) {
    base(s);
}

fn scene_install_training(s: &mut AppState) {
    scene_ready_gpu(s);
    s.shell.components = Some(vec!["speech".into(), "translation".into()]);
    s.screen = Screen::Train;
}

fn scene_setup_running(s: &mut AppState) {
    base(s);
    s.onboarding.setup_started = true;
    super::setuprun::scene_running(s);
}
fn scene_setup_missing_part(s: &mut AppState) {
    base(s);
    s.onboarding.setup_started = true;
    s.onboarding.runtime_present = true;
    super::setuprun::scene_finished_missing(s);
}

fn scene_missing_banner(s: &mut AppState) {
    scene_ready_gpu(s);
    s.screen = Screen::Record;
    s.setup.phase = super::setuprun::Phase::Finished(true);
    s.setup.missing = vec![("cast".into(), "server".into()), ("ukrainian".into(), "incomplete".into())];
}

fn scene_missing_retry_failed(s: &mut AppState) {
    scene_install_training(s);
    s.setup.phase = super::setuprun::Phase::Finished(true);
    s.setup.adding = Some("training".into());
    s.setup.missing = vec![("training".into(), "server".into()), ("cast".into(), "disk".into())];
}

fn scene_setup_stopped(s: &mut AppState) {
    base(s);
    s.onboarding.setup_started = true;
    s.setup.phase = super::setuprun::Phase::Error(super::setuprun::stopped_message(None));
}

fn scene_ready_gpu(s: &mut AppState) {
    base(s);
    s.onboarding.runtime_present = true;
    s.shell.set_engine(ShellEngine::Ready { device: None, tts: Some("ready".into()), rvc: Some("ready".into()) });
    s.onboarding.device = device("cuda", "NVIDIA GeForce RTX 4070", 12.0);
}
fn scene_cpu_warning(s: &mut AppState) {
    scene_ready_gpu(s);
    s.onboarding.device = device("cpu", "CPU", 0.0);
    s.onboarding.device.as_mut().unwrap().vram_gb = None;
}
fn scene_intel_fallback(s: &mut AppState) {
    scene_ready_gpu(s);
    s.screen = Screen::Record;
    s.onboarding.device = device("xpu", "Intel Arc A770 Graphics", 16.0);
    s.onboarding.device.as_mut().unwrap().cpu_fallback = vec!["speech".into(), "voice_training".into()];
}
fn scene_engine_stopped(s: &mut AppState) {
    scene_ready_gpu(s);
    s.onboarding.device = None;
    s.shell.set_engine(ShellEngine::Stopped { code: Some(1), detail: crate::i18n::Said::key("engine.no_start") });
}

pub fn scenes() -> &'static [super::Scene] {
    &[
        ("onboarding-welcome", scene_welcome),
        ("onboarding-setup", scene_setup_missing),
        ("onboarding-setup-running", scene_setup_running),
        ("install-training", scene_install_training),
        ("onboarding-setup-missing", scene_setup_missing_part),
        ("setup-missing-banner", scene_missing_banner),
        ("setup-missing-retry-failed", scene_missing_retry_failed),
        ("setup-stopped", scene_setup_stopped),
        ("onboarding-ready", scene_ready_gpu),
        ("onboarding-cpu", scene_cpu_warning),
        ("onboarding-stopped", scene_engine_stopped),
        ("intel-fallback", scene_intel_fallback),
    ]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn version_11_asks_for_setup_only_where_voice_training_uses_an_intel_gpu() {
        let runtime = |python: &str, backend: &str, version: u32| {
            format!(
                "[python]\n{python} = \"python\"\n[device]\nbackend = \"{backend}\"\n[setup]\nruntime_version = {version}\n"
            )
        };
        assert!(older_than(&runtime("rvc", "xpu", 10), 11));
        assert!(!older_than(&runtime("rvc", "xpu", 11), 11));
        assert!(!older_than(&runtime("engine", "xpu", 10), 11));
        assert!(!older_than(&runtime("rvc", "cuda", 10), 11));
        assert!(older_than(&runtime("rvc", "cuda", 9), 11));
        assert!(older_than(&runtime("rvc", "cuda", 10), 12));
        assert!(older_than("", 11));
    }

    #[test]
    fn a_pasted_location_loses_its_quotes_and_a_relative_one_is_refused() {
        let full = std::env::temp_dir().join("Mimvox");
        assert_eq!(clean_location(&format!("  \"{}\" ", full.display())), full.display().to_string());
        assert_eq!(location_problem(&format!("\"{}\"", full.display())), None);
        assert_eq!(location_problem("Mimvox data"), Some(t("onboarding.location_not_full")));
        assert_eq!(location_problem("  "), None);
        let long = std::env::temp_dir().join("x".repeat(LONG_LOCATION)).display().to_string();
        let refused = cfg!(windows) && !crate::engine::path::long_paths_enabled();
        assert_eq!(location_problem(&long), refused.then(|| t("onboarding.location_too_long")));
        let sep = crate::engine::path::LIST_SEPARATOR;
        let listed = std::env::temp_dir().join(format!("Voices{sep} old")).join("Mimvox");
        let said = tf("onboarding.location_separator", &[("char", &sep)]);
        assert_eq!(location_problem(&listed.display().to_string()), Some(said.clone()));
        assert!(said.contains(sep) && !crate::ui::errors::technical(&said), "{said}");
    }

    #[test]
    fn a_location_the_system_does_not_let_mimvox_write_in_holds_install_back() {
        let place = std::env::temp_dir().join("Mimvox").display().to_string();
        let mut o = OnboardingState { location: TextEdit::new(place.clone()), ..OnboardingState::default() };
        assert_eq!(typed_location_problem(&o), None);
        o.unwritable = Some(place);
        assert_eq!(typed_location_problem(&o), Some(t("paths.save_denied")));
        o.location = TextEdit::new(std::env::temp_dir().join("Other").display().to_string());
        assert_eq!(typed_location_problem(&o), None);
    }

    #[test]
    fn the_intel_notice_names_the_parts_on_the_processor() {
        let parts = |v: &[&str]| v.iter().map(|p| (*p).to_owned()).collect::<Vec<_>>();
        assert_eq!(gpu_fallback_text(&[]), None);
        assert_eq!(gpu_fallback_text(&parts(&["speech"])), Some(t("gpu_fallback.speech")));
        assert_eq!(gpu_fallback_text(&parts(&["voice_training"])), Some(t("gpu_fallback.voice_training")));
        assert_eq!(gpu_fallback_text(&parts(&["voice_training", "speech"])), Some(t("gpu_fallback.both")));
        assert_eq!(gpu_fallback_text(&parts(&["speech", "all"])), Some(t("gpu_fallback.all")));
    }

    #[test]
    fn a_cpu_fallback_event_moves_the_training_estimate_to_the_processor() {
        let mut s = AppState::default();
        s.onboarding.device = device("xpu", "Intel Arc A770 Graphics", 16.0);
        assert_eq!(training_backend(&s), Some("xpu"));
        let event = |parts: Value| {
            EngineMsg::Event(crate::engine::protocol::Event {
                event: "device.cpu_fallback".into(),
                job: None,
                data: json!({"parts": parts}),
            })
        };
        on_engine(&mut s, &event(json!(["speech"])));
        assert_eq!(training_backend(&s), Some("xpu"));
        on_engine(&mut s, &event(json!(["speech", "voice_training"])));
        assert_eq!(s.onboarding.device.as_ref().unwrap().cpu_fallback, ["speech", "voice_training"]);
        assert_eq!(training_backend(&s), Some("cpu"));
        s.onboarding.device.as_mut().unwrap().cpu_fallback = vec!["all".into()];
        assert_eq!(training_backend(&s), Some("cpu"));
    }

    #[test]
    fn writing_settings_leaves_no_tmp_behind_and_the_file_parses() {
        let dir = std::env::temp_dir().join(format!("mimvox-settings-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = FullPath::full(dir.join("settings.json")).unwrap();
        // a stale part the writer leaves by crashing between write and rename
        let part = dir.join("settings.json.part");
        std::fs::write(&part, "{\"spe").unwrap();
        write_settings(&path, &json!({"speed": 1.25})).unwrap();
        let got: Value = serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
        assert_eq!(got, json!({"speed": 1.25}));
        assert!(!part.exists());
        let _ = std::fs::remove_dir_all(&dir);
    }

    // The pointer file and the default folder are found through HOME, which only a process of its own can be given.
    #[cfg(target_os = "linux")]
    #[test]
    fn a_data_drive_that_is_not_connected_is_asked_for_and_nothing_is_made_in_its_place() {
        const NAME: &str =
            "ui::onboarding::tests::a_data_drive_that_is_not_connected_is_asked_for_and_nothing_is_made_in_its_place";
        if let Some(chosen) = std::env::var_os(OWN_HOME_TEST) {
            let chosen = FullPath::full(chosen).unwrap();
            let asked = || Some(Pointer { said: t("paths.remembered_missing"), missing: true });
            let mut s = AppState::default();
            assert_eq!(s.onboarding.pointer, asked());
            assert!(needed(&s));
            let shown = crate::ui::language_tests::texts(AppState::default());
            assert!(shown.contains(&t("paths.remembered_missing")), "{shown:?}");
            let contradicting = [
                "onboarding.setup_intro",
                "onboarding.run_setup",
                "onboarding.location",
                "onboarding.badge_missing",
                "onboarding.engine_missing",
                "onboarding.hint_setup_first",
                "onboarding.get_started",
                "engine.not_installed_short",
                "engine.starting",
            ];
            for said in contradicting {
                assert!(!shown.contains(&t(said)), "{said}: {shown:?}");
            }
            save_speed(1.1);
            let picture = chosen.parent().unwrap().parent().unwrap().join("photo.png");
            picture.write(b"png").unwrap();
            assert!(crate::ui::ffmpeg::thumbnail(&picture).is_none());
            assert!(!recheck(&mut s));
            assert_eq!(s.onboarding.pointer, asked());

            chosen.create_dir_all().unwrap();
            chosen
                .join("runtime.toml")
                .write("[python]\nengine = \"python\"\n[setup]\nruntime_version = 999\n")
                .unwrap();
            chosen.join("settings.json").write(r#"{"screen": "speak"}"#).unwrap();
            chosen.join("voices/mine").create_dir_all().unwrap();
            chosen.join("voices/mine/voice.json").write("{}").unwrap();
            assert!(recheck(&mut s));
            assert_eq!(s.onboarding.pointer, None);
            assert_eq!((&s.shell.data_dir, s.record.data_dir.as_ref()), (&chosen, Some(&chosen)));
            // As a start with the folder there: its saved screen, and an engine `settle` starts.
            assert!(!needed(&s));
            assert_eq!(s.screen, Screen::Speak);
            assert!(matches!(s.shell.engine, ShellEngine::Idle));
            save_speed(1.1);
            assert!(chosen.join("settings.json").is_file());
            return;
        }
        let base = std::env::temp_dir().join(format!("mimvox-unplugged-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&base);
        let (home, chosen) = (base.join("home"), base.join("drive").join("mimvox"));
        std::fs::create_dir_all(home.join(".config/mimvox")).unwrap();
        let line = format!("data_dir = {}\n", toml::Value::String(chosen.display().to_string()));
        std::fs::write(home.join(".config/mimvox/location.toml"), line).unwrap();
        let out = std::process::Command::new(std::env::current_exe().unwrap())
            .args(["--exact", NAME])
            .env(OWN_HOME_TEST, &chosen)
            .env("MIMVOX_LANG", "en")
            .env("HOME", &home)
            .env_remove("XDG_CONFIG_HOME")
            .env_remove("XDG_DATA_HOME")
            .env_remove("XDG_CACHE_HOME")
            .env_remove("MIMVOX_DATA")
            .env_remove("MIMVOX_RUNTIME")
            .output()
            .unwrap();
        let said = String::from_utf8_lossy(&out.stdout);
        assert!(out.status.success() && said.contains("1 passed"), "{said}{}", String::from_utf8_lossy(&out.stderr));
        assert!(!home.join(".local/share/mimvox").exists());
        let _ = std::fs::remove_dir_all(&base);
    }

    #[test]
    fn settings_on_a_full_disk_ask_for_free_space() {
        let full = std::io::Error::from(std::io::ErrorKind::StorageFull);
        assert_eq!(settings_not_saved(&full), t("paths.settings_not_saved"));
    }

    #[cfg(unix)]
    #[test]
    fn settings_the_system_does_not_let_be_written_stay_as_they_were() {
        use std::os::unix::fs::PermissionsExt;
        let dir = std::env::temp_dir().join(format!("mimvox-settings-denied-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let path = FullPath::full(dir.join("settings.json")).unwrap();
        write_settings(&path, &json!({"speed": 1.25})).unwrap();
        std::fs::set_permissions(&dir, std::fs::Permissions::from_mode(0o555)).unwrap();
        // A user the system lets write anywhere (root) cannot meet this case.
        if std::fs::write(dir.join("probe"), b"").is_err() {
            let refused = write_settings(&path, &json!({"speed": 0.9})).unwrap_err();
            assert_eq!(settings_not_saved(&refused), t("paths.settings_not_saved_denied"));
            let got: Value = serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
            assert_eq!(got, json!({"speed": 1.25}));
            assert_eq!(std::fs::read_dir(&dir).unwrap().count(), 1);
        }
        std::fs::set_permissions(&dir, std::fs::Permissions::from_mode(0o755)).unwrap();
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn every_backend_is_shown_by_its_own_name() {
        let shown: Vec<String> = ["cuda", "rocm", "xpu", "mps", "cpu"].into_iter().map(backend_label).collect();
        assert_eq!(shown, ["CUDA", "ROCm", "Intel XPU", "MPS", "CPU"]);
    }
}
