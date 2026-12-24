//! Screens never poll: background work reports through `events::post`, and `settle` reads only `AppState`.

use super::components::{
    Button, Tone, accent_glass, badge, glass_card, glass_edge, icon_button, icon_el, icons, status_dot, toast_stack,
};
use super::licence::{self, Item};
use super::theme::{self, Palette, motion, radius, ty};
use crate::audio::Player;
use crate::engine::path::FullPath;
use crate::engine::protocol::PausedTraining;
use crate::engine::{EngineClient, EngineConfig, EngineMsg, SpawnOptions};
use crate::i18n::{self, Lang, Said, t, tf};
use crate::state::{AppState, Screen};
use mimvox_licence::Mode;
use rune::{Align, ChromeInsets, Color, Cx, El, ScrollSpec, Side, Tx, col, el, row, text};
use serde_json::{Value, json};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::path::PathBuf;
use std::time::{Duration, Instant};

pub use super::components::Toast;

#[derive(Clone, Debug, Default, PartialEq)]
pub enum EngineStatus {
    #[default]
    Idle,
    Starting {
        since: f64,
    },
    Ready {
        device: Option<String>,
        tts: Option<String>,
        rvc: Option<String>,
    },
    Stopped {
        code: Option<i32>,
        detail: Said,
    },
    Unavailable {
        reason: String,
    },
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct VoiceInfo {
    pub id: String,
    pub name: String,
    pub preset: Option<String>,
    pub dataset_minutes: f32,
    pub parts: u32,
    pub trained: bool,
    pub trained_epochs: u32,
    pub paused: Option<PausedTraining>,
    pub language: String,
    /// Languages with their own `reference_<lang>.wav`.
    pub references: Vec<String>,
    /// Detected by the engine; `None` until the speech worker has transcribed the clip.
    pub reference_language: Option<String>,
    /// Made by Book for this book and role ("men", "women", "narrator").
    pub book: Option<String>,
    pub book_role: Option<String>,
    pub not_commercial: bool,
    /// Nothing tells whether a model made it; only the user can.
    pub origin_unknown: bool,
}

impl VoiceInfo {
    pub fn lang(&self) -> &str {
        if self.language.is_empty() { "en" } else { &self.language }
    }

    pub fn reference_lang(&self) -> &str {
        self.reference_language.as_deref().filter(|l| !l.is_empty()).unwrap_or(self.lang())
    }

    pub fn reference_mismatch(&self) -> bool {
        self.reference_language
            .as_deref()
            .is_some_and(|l| !l.is_empty() && super::lang::base(l) != super::lang::base(self.lang()))
    }

    /// Its own `reference_<code>.wav`, or `reference.wav` when that clip is (or is assumed to be) in `code`.
    pub fn has_reference_in(&self, code: &str) -> bool {
        let code = super::lang::base(code);
        self.references.iter().any(|r| super::lang::base(r) == code) || super::lang::base(self.reference_lang()) == code
    }

    pub fn from_json(v: &Value) -> Option<VoiceInfo> {
        Some(VoiceInfo {
            id: v.get("id")?.as_str()?.to_owned(),
            name: v.get("name").and_then(Value::as_str).map_or_else(|| t("voice.untitled"), str::to_owned),
            preset: v.get("preset").and_then(Value::as_str).map(str::to_owned),
            dataset_minutes: v.get("dataset_minutes").and_then(Value::as_f64).unwrap_or(0.0) as f32,
            parts: v.get("parts").and_then(Value::as_u64).unwrap_or(0) as u32,
            trained: v.get("trained").and_then(Value::as_bool).unwrap_or(false),
            trained_epochs: v.get("trained_epochs").and_then(Value::as_u64).unwrap_or(0) as u32,
            paused: v
                .get("training_paused")
                .filter(|p| p.is_object())
                .and_then(|p| serde_json::from_value(p.clone()).ok()),
            language: v.get("language").and_then(Value::as_str).filter(|l| !l.is_empty()).unwrap_or("en").to_owned(),
            references: v
                .get("references")
                .and_then(Value::as_array)
                .map(|a| a.iter().filter_map(|x| x.as_str().map(str::to_owned)).collect())
                .unwrap_or_default(),
            reference_language: v
                .get("reference_language")
                .and_then(Value::as_str)
                .filter(|l| !l.is_empty())
                .map(str::to_owned),
            book: v.get("book").and_then(Value::as_str).filter(|b| !b.is_empty()).map(str::to_owned),
            book_role: v.get("book_role").and_then(Value::as_str).map(str::to_owned),
            not_commercial: v.get("not_commercial").and_then(Value::as_bool).unwrap_or(false),
            origin_unknown: v.get("origin_unknown").and_then(Value::as_bool).unwrap_or(false),
        })
    }
}

pub struct ShellState {
    /// App clock at the last event; outside an event (a press handler) use [`clock_now`].
    pub now: f64,
    /// Wall-clock instant of app clock 0; headless runs keep a virtual clock.
    epoch: Option<Instant>,
    clock_due: Option<f64>,
    pub engine: EngineStatus,
    /// What the engine was last started with, then what it said it runs as; `None` before the first start.
    pub engine_mode: Option<Mode>,
    #[cfg(test)]
    pub engine_starts: Vec<Mode>,
    /// With `Some`, requests are kept here instead of being sent; an id is the request's place, from 1.
    #[cfg(test)]
    pub asked: Option<Vec<(String, Value)>>,
    pub gpu: bool,
    pub voices: Vec<VoiceInfo>,
    pub languages: Vec<crate::engine::protocol::SpeechLanguage>,
    pub speech_models: Vec<crate::engine::protocol::SpeechModel>,
    pub translators: Vec<String>,
    pub zero_shot_vc: bool,
    /// `None` until the engine says.
    pub components: Option<Vec<String>>,
    pub components_off: Vec<String>,
    /// Parts and speech models the engine runs without in Commercial mode.
    pub blocked: Vec<String>,
    pub active_voice: Option<String>,
    pub voice_menu_open: bool,
    pub language_menu_open: bool,
    /// The Voice tab's screen: Record or Train, whichever was shown last.
    pub voice_step: Screen,
    /// Headless previews only (`caption::scenes`); `None` in the real app.
    pub caption_preview: Option<rune::CaptionView>,
    pub icon: Option<rune::Image>,
    /// The language flags, in `Lang::ALL` order.
    pub flags: Vec<rune::Image>,
    icon_cache: Option<rune::ImageCache>,
    pub toasts: Vec<Toast>,
    /// An item just left a list: the others slide into place.
    pub slide: bool,
    pub audio_error: Option<String>,
    pub data_dir: FullPath,
    pub preparing: Option<String>,
    /// So a voice is warmed once per engine start.
    warm_for: Option<String>,
    warm_req: Option<u64>,
    next_toast: u64,
    scripted: bool,
    voices_req: Option<u64>,
    language_req: Option<u64>,
    first_voice_list: bool,
}

impl ShellState {
    pub fn dismiss_toast(&mut self, id: u64) {
        self.toasts.retain(|t| t.id != id);
    }
    pub fn scripted(&self) -> bool {
        self.scripted
    }
    /// Test/scene helper: pretend the engine is in this state.
    pub fn set_engine(&mut self, status: EngineStatus) {
        self.engine = status;
    }
    pub fn preparing_voice(&self) -> bool {
        self.preparing.is_some() && self.preparing == self.active_voice
    }
}

pub fn image_cache(s: &AppState) -> Option<&rune::ImageCache> {
    s.shell.icon_cache.as_ref()
}

/// Decodes before the first frame so the mark never pops in; Rune keeps mip levels, so 512 px stays crisp.
pub fn setup_icon(s: &mut AppState, waker: rune::Waker) {
    let cache = rune::ImageCache::new(waker);
    let icon = cache.load(crate::ICON_PNG);
    let _ = icon.wait();
    s.shell.icon = Some(icon);
    s.shell.flags = crate::i18n::Lang::ALL.map(|lang| cache.load(lang.flag())).to_vec();
    s.shell.icon_cache = Some(cache);
}

pub fn brand_mark(s: &AppState, size: f32) -> El {
    let mark = el().key("brand-mark").size(size, size).a11y_hidden();
    match &s.shell.icon {
        Some(icon) => mark.pixels(icon.pixels()),
        None => mark,
    }
}

/// Headless runs must not start processes or open audio; `--realtime` runs for real (demo recordings).
pub fn headless_run() -> bool {
    let mut args = std::env::args();
    let headless =
        args.any(|a| matches!(a.as_str(), "--snap" | "--tree" | "--script" | "--list-scenes" | "--trace" | "--video"));
    headless && !std::env::args().any(|a| a == "--realtime")
}

impl Default for ShellState {
    fn default() -> Self {
        ShellState {
            now: 0.0,
            epoch: None,
            clock_due: None,
            engine: EngineStatus::Idle,
            engine_mode: None,
            #[cfg(test)]
            engine_starts: Vec::new(),
            #[cfg(test)]
            asked: None,
            voices: Vec::new(),
            languages: Vec::new(),
            translators: Vec::new(),
            speech_models: Vec::new(),
            zero_shot_vc: false,
            components: None,
            components_off: Vec::new(),
            blocked: Vec::new(),
            active_voice: None,
            voice_menu_open: false,
            language_menu_open: false,
            voice_step: Screen::Record,
            caption_preview: None,
            icon: None,
            flags: Vec::new(),
            icon_cache: None,
            toasts: Vec::new(),
            slide: false,
            audio_error: None,
            data_dir: super::onboarding::data_dir(),
            preparing: None,
            warm_for: None,
            warm_req: None,
            next_toast: 0,
            // Tests never write the user's files (the book draft, settings).
            scripted: headless_run() || cfg!(test),
            voices_req: None,
            language_req: None,
            first_voice_list: true,
            gpu: false,
        }
    }
}

/// For start times stamped in press handlers, which get no `Tx`.
pub fn clock_now(s: &AppState) -> f64 {
    match s.shell.epoch {
        Some(e) => e.elapsed().as_secs_f64().max(s.shell.now),
        None => s.shell.now,
    }
}

/// The files the system opens as files; the first that it does not is said, and those are left out.
pub fn openable(s: &mut AppState, files: Vec<PathBuf>) -> Vec<FullPath> {
    if s.shell.scripted() {
        return files.into_iter().filter_map(|file| FullPath::given(file).ok()).collect();
    }
    let mut kept = Vec::with_capacity(files.len());
    let mut said = false;
    for file in files {
        match FullPath::input_file(file) {
            Ok(file) => kept.push(file),
            Err(refused) if !said => {
                said = true;
                toast(s, Tone::Warning, super::errors::logged(&super::errors::cannot_open(&refused), refused));
            }
            Err(refused) => eprintln!("mimvox: {refused}"),
        }
    }
    kept
}

/// A path the app got from elsewhere, as the system takes it; one it does not take is said as a file that cannot be
/// opened.
pub fn checked(s: &mut AppState, path: &std::path::Path) -> Option<FullPath> {
    FullPath::full(path)
        .map_err(|refused| {
            toast(s, Tone::Warning, super::errors::logged(&super::errors::cannot_open(&refused), refused));
        })
        .ok()
}

pub fn toast(s: &mut AppState, tone: Tone, text: impl Into<String>) {
    let now = clock_now(s);
    let sh = &mut s.shell;
    sh.next_toast += 1;
    let text = text.into();
    let base = if tone == Tone::Danger { 7.0 } else { 4.0 };
    let life = (base + text.chars().count() as f64 / 15.0).min(14.0);
    sh.toasts.push(Toast { id: sh.next_toast, tone, text, expires: now + life });
    if sh.toasts.len() > 3 {
        sh.toasts.remove(0);
    }
}

pub fn engine_ready(s: &AppState) -> bool {
    s.engine.is_some() && matches!(s.shell.engine, EngineStatus::Ready { .. })
}

/// Why there is no engine, in place of a text that asks for Retry: setup stops it, or it is not installed.
pub fn engine_away(s: &AppState) -> Option<Said> {
    if super::setuprun::running(s) && !matches!(s.shell.engine, EngineStatus::Ready { .. }) {
        return Some(Said::key("engine.setup_running"));
    }
    match &s.shell.engine {
        EngineStatus::Unavailable { reason } if reason == NOT_INSTALLED => Some(Said::key("engine.not_installed")),
        _ => None,
    }
}

pub fn engine_down(s: &AppState, otherwise: String) -> String {
    engine_away(s).map_or(otherwise, |why| why.to_string())
}

/// Turns a panic (an unimplemented backend) into an error string.
pub fn guard<T>(f: impl FnOnce() -> T) -> Result<T, String> {
    catch_unwind(AssertUnwindSafe(f)).map_err(|p| {
        p.downcast_ref::<&str>()
            .map(|m| (*m).to_owned())
            .or_else(|| p.downcast_ref::<String>().cloned())
            .unwrap_or_else(|| "internal error".into())
    })
}

/// The answer comes to `on_engine` as `EngineMsg::Response`.
pub fn request(s: &mut AppState, method: &str, params: Value) -> Option<u64> {
    #[cfg(test)]
    if let Some(asked) = &mut s.shell.asked {
        asked.push((method.to_owned(), params));
        return Some(asked.len() as u64);
    }
    let client = s.engine.as_ref()?;
    match guard(|| client.request(method, params)) {
        Ok(id) => Some(id),
        Err(_) => {
            s.engine = None;
            s.shell.engine = EngineStatus::Stopped { code: None, detail: Said::key("engine.connection_broke") };
            None
        }
    }
}

/// Something the engine is asked: how it is asked, whether the answer is still waited for, and what is said while a
/// change of the mode waits for it.
#[cfg(test)]
pub(super) struct Asked {
    pub what: &'static str,
    pub ask: fn(&mut AppState),
    #[cfg_attr(
        feature = "appstore",
        expect(dead_code, reason = "read by the licence tests, which this build leaves out")
    )]
    pub asks: fn(&AppState) -> bool,
    pub waits: Option<&'static str>,
}

/// Asks as if an engine were there; the toasts of the asking are dropped.
#[cfg(test)]
pub(super) fn recorded(s: &mut AppState, ask: impl FnOnce(&mut AppState)) {
    let asked = s.shell.asked.replace(Vec::new());
    ask(s);
    s.shell.asked = asked;
    s.shell.voices_req = None;
    s.shell.toasts.clear();
}

#[cfg(test)]
pub(super) fn all_asked() -> impl Iterator<Item = &'static Asked> {
    [
        ASKED,
        super::voices::ASKED,
        super::refclip::ASKED,
        super::refmedia::ASKED,
        super::voiceimport::ASKED,
        super::design::ASKED,
        super::record::ASKED,
        super::train::ASKED,
        super::speak::ASKED,
        super::book::ASKED,
        super::modules::ASKED,
        super::redub::ASKED,
        super::formats::ASKED,
        super::trash::ASKED,
        super::history::ASKED,
        super::check::ASKED,
    ]
    .into_iter()
    .flatten()
}

#[cfg(test)]
const ASKED: &[Asked] = &[
    Asked {
        what: "the voices",
        ask: |s| s.shell.voices_req = Some(7),
        asks: |s| s.shell.voices_req.is_some(),
        waits: None,
    },
    Asked {
        what: "the language",
        ask: |s| s.shell.language_req = Some(7),
        asks: |s| s.shell.language_req.is_some(),
        waits: None,
    },
    Asked {
        what: "a warm voice",
        ask: |s| s.shell.warm_req = Some(7),
        asks: |s| s.shell.warm_req.is_some(),
        waits: None,
    },
];

pub fn voices_loading(s: &AppState) -> bool {
    s.shell.voices_req.is_some()
}

pub fn refresh_voices(s: &mut AppState) {
    s.shell.voices_req = request(s, "voices.list", json!({}));
}

/// The engine writes its sentences in the app's language from here on.
pub fn send_language(s: &mut AppState) {
    let (method, params) = crate::engine::protocol::engine_language(i18n::lang().code());
    s.shell.language_req = request(s, method, params);
}

/// After a switch the engine answers in the new language; texts it sent before are asked again, and error lines
/// written in the old language go.
pub(super) fn language_changed(s: &mut AppState) {
    send_language(s);
    super::update::language_changed(s);
    s.record.presets_stale = true;
    s.record.analyze_error = None;
    s.voices.error = None;
    s.voices.refclip.error = None;
    s.voices.refclip.media.error = None;
    s.redub.error = None;
    s.design.error = None;
    s.voiceimport.error = None;
}

pub fn active_voice(s: &AppState) -> Option<&VoiceInfo> {
    let id = s.shell.active_voice.as_deref()?;
    s.shell.voices.iter().find(|v| v.id == id)
}

pub fn set_screen(s: &mut AppState, screen: Screen) {
    if matches!(s.screen, Screen::Record | Screen::Train) {
        s.shell.voice_step = s.screen;
    }
    s.screen = if screen != Screen::Onboarding && !s.shell.scripted && super::onboarding::needed(s) {
        Screen::Onboarding
    } else {
        screen
    };
    s.shell.voice_menu_open = false;
    s.shell.language_menu_open = false;
    s.playbar.video_big = false;
}

pub fn stop_audio(s: &mut AppState) {
    super::playbar::stop(s);
}

pub fn audio_unavailable(s: &AppState) -> String {
    s.shell.audio_error.clone().unwrap_or_else(|| t("audio.none"))
}

/// Marks the engine as not installed; never shown, `engine.not_installed` is.
pub const NOT_INSTALLED: &str = "not installed";

/// Restarts the engine when it runs in another mode than the app; one not started yet starts in the right one.
pub fn engine_follows_mode(s: &mut AppState) {
    if s.shell.engine_mode.is_some_and(|running| running != licence::mode(s)) {
        restart_engine(s);
    }
}

pub fn restart_engine(s: &mut AppState) {
    end_engine(s);
    if s.shell.scripted {
        #[cfg(test)]
        start_for_test(s);
        return;
    }
    if !super::onboarding::runtime_toml_path().is_file() {
        s.shell.engine = EngineStatus::Unavailable { reason: NOT_INSTALLED.into() };
        return;
    }
    s.shell.engine = EngineStatus::Starting { since: clock_now(s) };
    let cfg = match guard(EngineConfig::discover) {
        Ok(Ok(cfg)) => cfg,
        Ok(Err(e)) => {
            let sentence = match e.downcast_ref::<crate::engine::BadPath>().filter(|bad| bad.remembered) {
                Some(bad) => super::onboarding::remembered_sentence(bad),
                None => t("engine.part_missing"),
            };
            s.shell.engine = EngineStatus::Unavailable { reason: super::errors::logged(&sentence, e) };
            return;
        }
        Err(_) => {
            s.shell.engine = EngineStatus::Unavailable { reason: t("engine.no_client") };
            return;
        }
    };
    s.shell.data_dir = cfg.data_dir.clone();
    s.record.data_dir = Some(cfg.data_dir.clone());
    if licence::reading(s) {
        s.shell.engine = EngineStatus::Idle;
        return;
    }
    let mode = licence::mode(s);
    s.shell.engine_mode = Some(mode);
    let commercial = match mode {
        Mode::Commercial { number } => Some(number),
        Mode::Personal => None,
    };
    let opts = SpawnOptions { commercial, ..SpawnOptions::default() };
    let sink = super::api::engine_sink(s);
    match guard(|| EngineClient::spawn_with(&cfg, sink, opts)) {
        Ok(Ok(c)) => super::api::attach(s, c),
        Ok(Err(e)) => {
            let key = if format!("{e:#}").contains("already running") { "engine.other_app" } else { "engine.no_start" };
            super::errors::logged(&t(key), format!("{e:#}"));
            s.shell.engine = EngineStatus::Stopped { code: None, detail: Said::key(key) };
        }
        Err(_) => s.shell.engine = EngineStatus::Unavailable { reason: t("engine.no_client") },
    }
}

pub fn stop_engine(s: &mut AppState) {
    end_engine(s);
    s.shell.engine = EngineStatus::Stopped { code: None, detail: Said::key("engine.no_start") };
}

fn end_engine(s: &mut AppState) {
    if let Some(old) = super::api::detach(s) {
        let _ = guard(|| old.shutdown());
    }
    let toasts = std::mem::take(&mut s.shell.toasts);
    forget_engine(s, &EngineMsg::Exited { code: None, stderr_tail: String::new() });
    s.shell.toasts = toasts;
}

/// What the screens asked an engine that is gone is never answered, and the next one counts its answers from 1 again.
fn forget_engine(s: &mut AppState, exited: &EngineMsg) {
    reset_warm(s);
    (s.shell.voices_req, s.shell.language_req) = (None, None);
    screens_hear(s, exited);
}

#[cfg(test)]
fn start_for_test(s: &mut AppState) {
    let mode = licence::mode(s);
    s.shell.engine = EngineStatus::Starting { since: clock_now(s) };
    s.shell.engine_mode = Some(mode);
    s.shell.engine_starts.push(mode);
}

/// The app goes on in the same window as a start with the data folder as it is now: its settings, its screen and
/// the engine, which `settle` starts.
pub fn start_again(s: &mut AppState) {
    i18n::use_saved();
    let old = std::mem::take(s);
    s.player = old.player;
    s.update = old.update;
    // The API's host keeps the hub it was started with.
    s.api.hub = old.api.hub;
    let (shell, kept) = (&mut s.shell, old.shell);
    shell.now = kept.now;
    shell.epoch = kept.epoch;
    shell.clock_due = kept.clock_due;
    shell.icon = kept.icon;
    shell.flags = kept.flags;
    shell.icon_cache = kept.icon_cache;
    shell.toasts = kept.toasts;
    shell.next_toast = kept.next_toast;
    shell.audio_error = kept.audio_error;
}

/// After sleep or a device change the old stream stays open but never asks for sound: reopen the default device.
pub fn restart_audio(s: &mut AppState) {
    s.player = None;
    s.shell.audio_error = None;
    start_audio(s);
}

fn start_audio(s: &mut AppState) {
    if s.player.is_some() {
        return;
    }
    match guard(|| Player::new(Some(super::playbar::sink()))) {
        Ok(Ok(p)) => s.player = Some(p),
        Ok(Err(e)) => s.shell.audio_error = Some(super::errors::logged(&t("audio.none_check"), e)),
        Err(_) => s.shell.audio_error = Some(t("audio.no_build")),
    }
}

/// Start the engine this long after launch, so the first frames stay still.
const ENGINE_START_DELAY: f64 = 0.25;

static CENTER_ON_OPEN: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

pub fn center_on_open() {
    CENTER_ON_OPEN.store(true, std::sync::atomic::Ordering::Relaxed);
}

/// Rune runs this only for input, an animation, an event or a due timer (armed by [`settle`]);
/// an idle window never runs it.
pub fn on_frame(s: &mut AppState, clock: f64, tx: &mut Tx) -> bool {
    super::stats::count(&super::stats::HOOKS);
    if CENTER_ON_OPEN.swap(false, std::sync::atomic::Ordering::Relaxed) {
        tx.center_window();
    }
    if let Some(t) = super::stats::quit_at() {
        if clock >= t {
            super::stats::write();
            tx.quit();
            return false;
        }
        tx.wake_at(t);
    }
    if s.shell.epoch.is_none() && !s.shell.scripted {
        s.shell.epoch = Instant::now().checked_sub(Duration::from_secs_f64(clock.max(0.0)));
    }
    settle(s, tx)
}

/// True when what the window shows changed.
pub fn settle(s: &mut AppState, tx: &mut Tx) -> bool {
    let now = tx.clock().max(s.shell.now);
    s.shell.now = now;
    let mut changed = false;

    if !s.shell.scripted && matches!(s.shell.engine, EngineStatus::Idle) {
        if now < ENGINE_START_DELAY {
            tx.wake_at(ENGINE_START_DELAY);
        } else if !licence::reading(s) {
            start_audio(s);
            if s.onboarding.runtime_present {
                restart_engine(s);
            } else {
                s.shell.engine = EngineStatus::Unavailable { reason: NOT_INSTALLED.into() };
            }
            changed = true;
        }
    }

    changed |= super::onboarding::settle(s);
    changed |= super::setuprun::settle(s);
    changed |= super::voices::settle(s);
    // Rune lands what an engine answer changes at once unless asked.
    if std::mem::take(&mut s.shell.slide) {
        tx.animated();
        tx.motion(motion::SNAP);
    }
    changed |= super::record::settle(s);
    changed |= super::train::settle(s);
    changed |= super::speak::settle(s);
    changed |= super::design::settle(s);
    changed |= super::book::settle(s);
    changed |= super::redub::settle(s);
    changed |= super::history::settle(s);
    changed |= super::formats::settle(s);
    if super::train::take_quit(s, tx) {
        return true;
    }
    changed |= ensure_warm(s);
    changed |= super::playbar::settle(s, tx);
    changed |= super::update::settle(s, tx);
    changed |= licence::settle(s);
    changed |= super::api::settle(s);
    changed |= super::settings::settle(s);
    changed |= super::offer::settle(s, tx);

    let before = s.shell.toasts.len();
    s.shell.toasts.retain(|t| t.expires > now);
    changed |= s.shell.toasts.len() != before;
    if let Some(next) = s.shell.toasts.iter().map(|t| t.expires).reduce(f64::min) {
        tx.wake_at(next);
    }

    if s.shell.clock_due.is_some_and(|due| due <= now + 1e-3) {
        super::stats::count(&super::stats::TIMERS);
        s.shell.clock_due = None;
        changed = true;
    }
    match clock_origin(s) {
        Some(origin) => {
            // `fmt_time` rounds, so the shown second changes at k + 0.5 s.
            let k = (now - origin - 0.5).floor() + 1.0;
            let due = origin + k.max(0.0) + 0.5;
            s.shell.clock_due = Some(due);
            tx.wake_at(due);
        }
        None => s.shell.clock_due = None,
    }

    if let Some(due) = super::onboarding::next_due(s) {
        tx.wake_at(due);
    }
    changed
}

fn clock_origin(s: &AppState) -> Option<f64> {
    match s.screen {
        Screen::Speak => super::speak::clock_origin(s),
        Screen::Redub => super::redub::clock_origin(s),
        Screen::Train => super::train::clock_origin(s),
        _ => None,
    }
}

pub fn on_engine_msg(s: &mut AppState, client: u64, m: EngineMsg) {
    if s.engine.as_ref().map(|e| e.id()) != Some(client) {
        return;
    }
    engine_says(s, &m);
}

pub(super) fn engine_says(s: &mut AppState, m: &EngineMsg) {
    if let EngineMsg::Ready(hello) = m
        && !licence::engine_runs_as(s, hello)
    {
        return;
    }
    let refused = matches!(m, EngineMsg::Exited { .. }) && commercial_start_failed(s);
    on_engine(s, m);
    if matches!(m, EngineMsg::Exited { .. }) {
        forget_engine(s, m);
    } else {
        screens_hear(s, m);
    }
    if refused {
        licence::engine_refused(s);
    }
}

fn screens_hear(s: &mut AppState, m: &EngineMsg) {
    super::onboarding::on_engine(s, m);
    super::voices::on_engine(s, m);
    super::voiceimport::on_engine(s, m);
    super::design::on_engine(s, m);
    super::record::on_engine(s, m);
    super::train::on_engine(s, m);
    super::speak::on_engine(s, m);
    super::book::on_engine(s, m);
    super::modules::on_engine(s, m);
    super::redub::on_engine(s, m);
    super::formats::on_engine(s, m);
    super::trash::on_engine(s, m);
    super::history::on_engine(s, m);
    super::check::on_engine(s, m);
    licence::on_engine(s, m);
}

/// The engine ended before it was ready, for no reason of its own that it gave.
fn commercial_start_failed(s: &AppState) -> bool {
    matches!(s.shell.engine, EngineStatus::Starting { .. })
        && matches!(s.shell.engine_mode, Some(Mode::Commercial { .. }))
}

/// A graphics card with memory of its own: NVIDIA (`cuda`), AMD (`rocm`) or Intel (`xpu`).
pub fn is_gpu(backend: &str) -> bool {
    ["cuda", "rocm", "xpu"].iter().any(|b| backend.eq_ignore_ascii_case(b))
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    match msg {
        EngineMsg::Ready(hello) => {
            send_language(s);
            let device = (!hello.device.name.is_empty()).then(|| hello.device.name.clone());
            s.shell.gpu = is_gpu(&hello.device.backend);
            s.shell.engine = EngineStatus::Ready {
                device,
                tts: Some(hello.models.tts.as_str().to_owned()),
                rvc: Some(hello.models.rvc.as_str().to_owned()),
            };
            if !hello.languages.is_empty() {
                s.shell.languages = hello.languages.clone();
            }
            s.shell.translators = hello.translators.clone();
            s.shell.speech_models = [hello.speech_models.clone(), hello.speech_models_blocked.clone()].concat();
            s.shell.zero_shot_vc = hello.zero_shot_vc;
            s.shell.components = Some([hello.components.clone(), hello.components_blocked.clone()].concat());
            let models = hello.speech_models_blocked.iter().map(|m| m.id.clone());
            s.shell.blocked = hello.components_blocked.iter().cloned().chain(models).collect();
            s.shell.components_off = hello.components_off.clone();
            s.redub.can_separate = hello.components.iter().any(|c| c == "music_removal");
            reset_warm(s);
            refresh_voices(s);
        }
        EngineMsg::Response { id, result } if s.shell.voices_req == Some(*id) => {
            s.shell.voices_req = None;
            if let Ok(v) = result {
                let list: Vec<VoiceInfo> = v
                    .get("voices")
                    .and_then(Value::as_array)
                    .map(|a| a.iter().filter_map(VoiceInfo::from_json).collect())
                    .unwrap_or_default();
                apply_voice_list(s, list);
            }
        }
        // Model status changes after `ready` (load finished, GPU handed over to training and back).
        EngineMsg::Event(ev) if ev.event == "models" => {
            let get = |k: &str| ev.data.get(k).and_then(Value::as_str).map(str::to_owned);
            let (new_tts, new_rvc) = (get("tts"), get("rvc"));
            if let EngineStatus::Ready { tts, rvc, .. } = &mut s.shell.engine {
                let was_ready = tts.as_deref() == Some("ready") && rvc.as_deref() == Some("ready");
                if new_tts.is_some() {
                    *tts = new_tts;
                }
                if new_rvc.is_some() {
                    *rvc = new_rvc;
                }
                let now_ready = tts.as_deref() == Some("ready") && rvc.as_deref() == Some("ready");
                if now_ready && !was_ready {
                    // Fresh models lost any warm state: warm the active voice again.
                    reset_warm(s);
                }
            }
        }
        EngineMsg::Response { id, result } if s.shell.language_req == Some(*id) => {
            s.shell.language_req = None;
            if let Err(e) = result {
                eprintln!("mimvox: the engine kept its language: {e} ({})", e.detail.as_deref().unwrap_or(""));
            }
        }
        EngineMsg::Response { id, result } if s.shell.warm_req == Some(*id) => {
            s.shell.warm_req = None;
            let warming = result.as_ref().ok().and_then(|v| v.get("warming")).and_then(Value::as_bool).unwrap_or(false);
            if !warming {
                s.shell.preparing = None;
            }
        }
        EngineMsg::Event(ev) if ev.event == "voice.warm" => {
            let id = ev.data.get("id").and_then(Value::as_str);
            if id.is_some() && id == s.shell.preparing.as_deref() {
                s.shell.preparing = None;
            }
            if let (Some(id), Some(l)) = (id, ev.data.get("reference_language")) {
                set_reference_language(s, id, l);
            }
        }
        EngineMsg::Event(ev) if ev.event == "train.done" => reset_warm(s),
        // Sent instead of `ready` when the data folder cannot be used; the engine then exits.
        EngineMsg::Event(ev) if ev.event == "failed" && ev.job.is_none() => {
            let reason = ev.data.get("reason").and_then(Value::as_str).unwrap_or("");
            eprintln!("mimvox: the engine cannot use the data folder ({reason})");
            s.shell.engine = EngineStatus::Stopped { code: Some(1), detail: Said::key("paths.bad_remembered") };
        }
        EngineMsg::Exited { code, stderr_tail } => {
            s.engine = None;
            let refused = commercial_start_failed(s);
            let tail: Vec<&str> = stderr_tail.lines().rev().take(3).collect();
            eprintln!(
                "mimvox: the engine stopped ({code:?}): {}",
                tail.into_iter().rev().collect::<Vec<_>>().join(" | ")
            );
            let detail = match &s.shell.engine {
                EngineStatus::Stopped { detail, .. } => detail.clone(),
                _ => Said::default(),
            };
            s.shell.engine = EngineStatus::Stopped { code: *code, detail };
            if !refused {
                toast(s, Tone::Danger, t("engine.stopped_title"));
            }
        }
        _ => {}
    }
}

pub fn set_reference_language(s: &mut AppState, voice_id: &str, value: &Value) {
    let lang = value.as_str().filter(|l| !l.is_empty()).map(str::to_owned);
    if let Some(v) = s.shell.voices.iter_mut().find(|v| v.id == voice_id) {
        v.reference_language = lang;
    }
}

fn reset_warm(s: &mut AppState) {
    s.shell.warm_for = None;
    s.shell.warm_req = None;
    s.shell.preparing = None;
}

/// Once per engine start, whenever a voice becomes active. True when the "Preparing voice" state appeared.
fn ensure_warm(s: &mut AppState) -> bool {
    if !engine_ready(s) {
        return false;
    }
    let Some(voice) = active_voice(s) else { return false };
    if licence::personal_only(s, Item::Voice(voice)).is_some() {
        return false;
    }
    let id = voice.id.clone();
    if s.shell.warm_for.as_deref() == Some(id.as_str()) {
        return false;
    }
    s.shell.warm_for = Some(id.clone());
    // A voice whose clip is in another language than English also gets the native-accent clip ready (and, untrained,
    // the zero-shot converter).
    let mut params = json!({ "id": id });
    if let Some(v) = super::speak::warm_accent(s) {
        params["accent"] = json!("native-us");
        params["native_voice"] = json!(v.as_str());
    }
    s.shell.warm_req = request(s, "voices.warm", params);
    if s.shell.warm_req.is_some() {
        s.shell.preparing = Some(id);
        return true;
    }
    false
}

fn apply_voice_list(s: &mut AppState, list: Vec<VoiceInfo>) {
    let keep = s.shell.active_voice.as_ref().filter(|id| list.iter().any(|v| &v.id == *id)).cloned();
    s.shell.active_voice = keep.or_else(|| list.iter().find(|v| v.trained).or(list.first()).map(|v| v.id.clone()));
    let first = std::mem::replace(&mut s.shell.first_voice_list, false);
    s.shell.voices = list;
    if first && s.screen == Screen::Onboarding && !s.shell.voices.is_empty() && !super::onboarding::needed(s) {
        s.screen = Screen::Speak;
    }
}

pub fn view(s: &AppState, cx: &mut Cx<AppState>) -> El {
    let p = theme::palette(s, cx);
    // Room for the window controls: macOS traffic lights (leading), the caption buttons (trailing).
    let mut insets = cx.chrome_insets();
    if let Some(preview) = s.shell.caption_preview {
        insets.trailing = 3.0 * super::caption::CELL;
        insets.caption = preview;
    }
    let header_w = cx.layout_with("header", |r| r[2]).unwrap_or(1300.0);
    let trailing = if insets.trailing > 0.0 { insets.trailing + 14.0 } else { 12.0 };
    let leading = 16.0 + insets.leading;
    let fit = if licence::switch_width(s, true).is_some() {
        header_fit(s, header_w, leading, trailing)
    } else {
        let side = |key: &str| cx.layout_with(key, |r| r[2]).unwrap_or(0.0);
        measured_fit(s, header_w, leading + side("brand"), trailing, side("right"))
    };
    let page = body_page(s, cx);
    let mut body = col().key("body").w_full().grow(1.0).min_h(0.0).pt(14.0).gap(12.0);
    if let Some(b) = super::update::banner(s, p) {
        body = body.child(b);
    }
    if let Some(b) = licence::banner(s, p) {
        body = body.child(b);
    }
    if let Some(b) = super::onboarding::runtime_banner(s, p) {
        body = body.child(b);
    }
    if let Some(b) = engine_banner(s, p) {
        body = body.child(b);
    }
    if let Some(b) = super::onboarding::gpu_fallback_banner(s, p) {
        body = body.child(b);
    }
    if let Some(b) = super::handoff::banner(s, p) {
        body = body.child(b);
    }
    // No fade: two tabs blended at 4K took 40 ms a frame, and the sleeping GPU does not wake up in time.
    body = body.child(
        col()
            .key(format!("screen-{:?}", s.screen))
            .w_full()
            .grow(1.0)
            .min_h(0.0)
            .transition(rune::Transition::none())
            .instant_entrances()
            .child(page),
    );
    // Header, background and glass panels are cached textures (`El::cache`): uncached, hovering across the window
    // on a 165 Hz display drew whole frames at 36 W on the GPU against 12 W idle.
    let overlays = overlays(s, p);
    let dock =
        super::playbar::view(s, p, cx.layout_with(super::playbar::RAIL, |r| r), cx.env().scale, !overlays.is_empty());
    let mut root = el().key("root").w_full().h_full().fill(p.bg_top).child(background(p)).child(
        col().key("chrome").w_full().h_full().child(header(s, p, insets, fit).cache()).child(body).children(dock),
    );
    let rounded = cfg!(target_os = "linux")
        && s.shell.caption_preview.is_none()
        && insets.trailing > 0.0
        && !insets.caption.maximized;
    if rounded {
        root = root.radius(WINDOW_RADIUS).clip_rounded(WINDOW_RADIUS);
    }
    // The video's picture floats over the page, under every menu and dialog.
    for layer in super::playbar::overlay(s, p) {
        root = root.child(layer);
    }
    root = root.children(super::offer::card(s, p));
    for overlay in overlays {
        root = root.child(overlay);
    }
    let root = super::formats::window_drops(root, s).child(toast_stack(p, &s.shell.toasts, HEADER_HEIGHT + 14.0));
    if rounded {
        root.child(
            el().key("window-rim")
                .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
                .radius(WINDOW_RADIUS)
                .border(1.0, Color::WHITE.alpha(0.08))
                .inert(),
        )
    } else {
        root
    }
}

/// The open menus and dialogs, lowest first.
pub(super) fn overlays(s: &AppState, p: Palette) -> Vec<El> {
    let mut overlays: Vec<El> = Vec::new();
    if s.shell.voice_menu_open && s.screen != Screen::Onboarding {
        overlays.push(voice_menu(s, p));
    }
    overlays.extend(super::update::overlay(s, &p));
    overlays.extend(super::settings::overlay(s, &p));
    overlays.extend(licence::overlay(s, p));
    overlays.extend(licence::origin_overlay(s, p));
    overlays.extend(super::relocate::overlay(s, &p));
    overlays.extend(super::record::over_dialog(s, &p));
    overlays.extend(super::train::close_overlay(s, &p));
    overlays.extend(super::formats::overlay(s, p));
    overlays.extend(super::book::voice_overlay(s, p));
    overlays.extend(super::formats::output_overlay(s, p));
    overlays.extend(super::speak::model_overlay(s, p));
    overlays.extend(super::marks::overlay(s, p));
    overlays.extend(super::marks::guide(s, p));
    overlays.extend(super::redub::fold_overlay(s, p));
    overlays.extend(super::refclip::more_overlay(s, &p));
    overlays.extend(super::voiceimport::overlay(s, &p));
    overlays.extend(super::lang::overlay(s, &p)); // after the panels: a language chip inside one opens above it
    overlays.extend(super::record::files_overlay(s, &p));
    if s.shell.language_menu_open {
        overlays.push(language_menu(s, p));
    }
    overlays
}

const WINDOW_RADIUS: f32 = 12.0;

fn body_page(s: &AppState, cx: &mut Cx<AppState>) -> El {
    match s.screen {
        Screen::Onboarding => super::onboarding::view(s, cx),
        Screen::Voices => super::voices::view(s, cx),
        Screen::Record => {
            let page = super::record::view(s, cx);
            voice_step(s, cx, page)
        }
        Screen::Train => {
            let page = super::train::view(s, cx);
            voice_step(s, cx, page)
        }
        Screen::Speak => super::speak::view(s, cx),
        Screen::Redub => super::redub::view(s, cx),
        Screen::Design => super::design::view(s, cx),
    }
}

/// The Voice tab: Record or Train under a "1 Record | 2 Train" switch.
fn voice_step(s: &AppState, cx: &mut Cx<AppState>, page: El) -> El {
    let p = theme::palette(s, cx);
    let steps = [format!("1  {}", t("tab.record")), format!("2  {}", t("tab.train"))];
    let switch = super::components::segmented(
        p,
        "voice-step",
        &[&steps[0], &steps[1]],
        usize::from(s.screen == Screen::Train),
        |s, i| set_screen(s, if i == 0 { Screen::Record } else { Screen::Train }),
    );
    col()
        .key("voice-step-page")
        .w_full()
        .h_full()
        .min_h(0.0)
        .gap(12.0)
        .child(row().key("voice-step-bar").w_full().justify_center().child(switch))
        .child(col().key("voice-step-body").w_full().grow(1.0).min_h(0.0).child(page))
}

/// Static on purpose: animating the fields redrew the whole window, blur included, and kept the CPU busy idle.
fn background(p: Palette) -> El {
    const fn field(_period: f32, phase: f32) -> f32 {
        0.55 + 0.35 * phase
    }
    let a = 0.3;
    let blob = |key: &'static str, c: Color, w: f32, h: f32, strength: f32| {
        let a = a * strength;
        el().key(key).size(w, h).inert().radial_gradient(
            [0.5, 0.5],
            [w / 2.0, h / 2.0],
            [(0.0, c.alpha(a)), (0.4, c.alpha(a * 0.5)), (0.75, c.alpha(a * 0.12)), (1.0, c.alpha(0.0))],
        )
    };
    el().key("bg")
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
        .inert()
        .cache()
        .gradient(p.bg_top, p.bg_bottom)
        .child(blob("field-ice", p.aurora[0], 880.0, 620.0, field(29.0, 0.0)).pin(
            Some(-260.0),
            Some(-300.0),
            None,
            None,
        ))
        .child(blob("field-teal", p.aurora[1], 720.0, 560.0, field(37.0, 0.3)).pin(
            None,
            Some(-120.0),
            Some(-240.0),
            None,
        ))
        .child(blob("field-steel", p.aurora[2], 820.0, 600.0, field(33.0, 0.6)).pin(
            Some(-80.0),
            None,
            None,
            Some(-340.0),
        ))
        .child(blob("field-blue", p.aurora[3], 700.0, 520.0, field(41.0, 0.15)).pin(
            None,
            None,
            Some(-60.0),
            Some(-300.0),
        ))
        .child(blob("field-mid", p.aurora[0], 560.0, 420.0, field(47.0, 0.8)).pin(Some(300.0), Some(160.0), None, None))
}

/// Also the window's title bar height (`main.rs` passes it to `Titlebar::new`).
pub const HEADER_HEIGHT: f32 = 56.0;

thread_local! {
    static HEADER_FIT: std::cell::Cell<(bool, f32)> = const { std::cell::Cell::new((false, 0.0)) };
}

#[derive(Clone, Copy, Debug, PartialEq)]
struct HeaderFit {
    /// Tabs show icons only.
    compact: bool,
    /// Tabs show names only.
    names_only: bool,
    /// The engine status shows only its dot.
    tight: bool,
    gap: f32,
    voice_w: f32,
    word: bool,
    /// The licence switch shows both modes, not only the current one.
    both_modes: bool,
    /// Right minus left side width: positive pads the left gap, negative the right one.
    balance: f32,
}

const WIDE: HeaderFit = HeaderFit {
    compact: false,
    names_only: false,
    tight: false,
    gap: 14.0,
    voice_w: 110.0,
    word: true,
    both_modes: true,
    balance: 0.0,
};
const NAMES: HeaderFit = HeaderFit { names_only: true, ..WIDE };
/// With the licence switch, whose names give way last. Each step is narrower than the one before it.
const SWITCH_FITS: [HeaderFit; 7] = {
    let dot = HeaderFit { tight: true, gap: 4.0, ..NAMES };
    let short_voice = HeaderFit { voice_w: 64.0, ..dot };
    let icons = HeaderFit { compact: true, ..short_voice };
    let no_word = HeaderFit { word: false, ..icons };
    [WIDE, NAMES, dot, short_voice, icons, no_word, HeaderFit { both_modes: false, ..no_word }]
};

fn text_width(said: &str, style: rune::TextStyle) -> f32 {
    rune::text::measure(said, &[], style, None).0.ceil()
}

fn brand_width(fit: HeaderFit) -> f32 {
    let word = if fit.word { text_width("Mimvox", ty::TITLE) + 10.0 } else { 0.0 };
    32.0 + 10.0 + word + super::update::version_width()
}

fn right_width(s: &AppState, fit: HeaderFit, engine: f32, voice: f32) -> f32 {
    let language = 11.0 + 21.0 + 7.0 + text_width(&language_code(), ty::LABEL) + 7.0 + 12.0 + 10.0;
    let engine = 13.0 + 8.0 + if fit.tight { 0.0 } else { 8.0 + engine } + 8.0 + 14.0 + 11.0;
    let voice = 12.0 + 14.0 + 8.0 + voice + 8.0 + 12.0 + 12.0;
    licence::switch_width(s, fit.both_modes).unwrap_or(0.0) + language + engine + voice + 3.0 * 8.0
}

fn right_now(s: &AppState, fit: HeaderFit) -> f32 {
    let label = |said: &str| text_width(said, ty::LABEL);
    right_width(s, fit, label(&engine_look(s).label), label(&voice_name(s)).min(fit.voice_w))
}

/// The fit with the licence switch. Its step leaves room for the longest engine label and voice name, so that only the
/// window and the language choose it. The tabs stand still for every engine label but the two long ones of a pause.
fn header_fit(s: &AppState, width: f32, leading: f32, trailing: f32) -> HeaderFit {
    let widest = |labels: &[String]| labels.iter().map(|said| text_width(said, ty::LABEL)).fold(0.0, f32::max);
    let usual = widest(&usual_engine_labels());
    let longest = usual.max(widest(&paused_engine_labels()));
    let free = |fit: HeaderFit, right: f32| {
        let tabs = tab_widths(s, fit.compact || !fit.names_only, !fit.compact).iter().sum::<f32>() + 8.0;
        width - leading - brand_width(fit) - trailing - 6.0 * fit.gap - tabs - right
    };
    let fits = SWITCH_FITS.iter().find(|fit| free(**fit, right_width(s, **fit, longest, fit.voice_w)) >= 8.0);
    let fit = *fits.unwrap_or(&SWITCH_FITS[SWITCH_FITS.len() - 1]);
    let now = right_now(s, fit);
    let right = right_width(s, fit, usual, text_width(&voice_name(s), ty::LABEL).min(fit.voice_w)).max(now);
    let room = free(fit, right).max(0.0);
    let uneven = trailing + right - leading - brand_width(fit);
    HeaderFit { balance: uneven.clamp(-room, room) - (right - now), ..fit }
}

/// The fit without the switch, from what the last frame laid out. `left` ends with the brand.
fn measured_fit(s: &AppState, width: f32, left: f32, trailing: f32, right_now: f32) -> HeaderFit {
    let (was_tight, mut right_full) = HEADER_FIT.get();
    if !was_tight || right_full == 0.0 {
        right_full = right_now;
    }
    let tabs = |icons, names| tab_widths(s, icons, names).iter().sum::<f32>() + 8.0;
    let (tabs_full, tabs_names, tabs_icons) = (tabs(true, true), tabs(false, true), tabs(true, false));
    let fixed = left + trailing + 6.0 * 14.0 + 8.0;
    let names_only = width < fixed + right_full + tabs_full;
    let compact = width < fixed + right_full + tabs_names;
    let tight = width < fixed + right_full + tabs_icons;
    HEADER_FIT.set((tight, right_full));
    let tabs_now = if compact {
        tabs_icons
    } else if names_only {
        tabs_names
    } else {
        tabs_full
    };
    let free = (width - left - trailing - 6.0 * 14.0 - tabs_now - right_now).max(0.0);
    let balance = (trailing + right_now - left).clamp(-free, free);
    HeaderFit { compact, names_only, tight, balance, ..WIDE }
}

fn header(s: &AppState, p: Palette, insets: ChromeInsets, fit: HeaderFit) -> El {
    let mark = brand_mark(s, 32.0);
    let brand = row()
        .key("brand")
        .gap(10.0)
        .center_y()
        .window_drag()
        .child(mark)
        .children(fit.word.then(|| text("Mimvox").font(ty::TITLE).color(p.text)))
        .child(super::update::version_button(s, p));
    let right = row()
        .key("right")
        .gap(8.0)
        .center_y()
        .window_drag()
        .children(licence::switch(s, p, fit.both_modes))
        .child(language_pill(s, p))
        .children((!super::onboarding::folder_missing(s)).then(|| engine_pill(s, p, fit.tight)))
        .children((s.screen != Screen::Onboarding).then(|| voice_pill(s, p, fit.voice_w)));
    col()
        .key("header")
        .w_full()
        .h(HEADER_HEIGHT)
        .fill(p.glass)
        .gradient(p.glass_top, p.glass_bottom)
        .shadow(6.0, 24.0, p.shadow_soft)
        .window_drag()
        .child(
            row()
                .key("header-row")
                .w_full()
                .h_full()
                .center_y()
                .gap(fit.gap)
                .pl(16.0 + insets.leading)
                .pr(if insets.trailing > 0.0 { insets.trailing + 14.0 } else { 12.0 })
                .child(brand)
                .child(el().key("header-pad-l").w(fit.balance.max(0.0)).h_full().window_drag())
                .child(el().key("header-gap-l").grow(1.0).h_full().window_drag())
                .child(if s.screen == Screen::Onboarding { el() } else { tabs(s, p, fit.compact, fit.names_only) })
                .child(el().key("header-gap-r").grow(1.0).h_full().window_drag())
                .child(el().key("header-pad-r").w((-fit.balance).max(0.0)).h_full().window_drag())
                .child(right),
        )
        .children((insets.trailing > 0.0).then(|| super::caption::buttons(p, insets.caption, HEADER_HEIGHT)))
        .child(
            el().key("header-rim")
                .pin(Some(0.0), None, Some(0.0), Some(0.0))
                .h(1.0)
                .inert()
                .fill(p.rim_bottom.alpha(0.16)),
        )
        .child(
            el().key("header-sheen")
                .pin(Some(0.0), Some(0.0), Some(0.0), None)
                .h(1.0)
                .inert()
                .fill(p.sheen.alpha(0.12)),
        )
}

const STEPS: [(Screen, &str, &rune::Icon); 4] = [
    (Screen::Record, "Voice", &icons::MIC),
    (Screen::Speak, "Speak", &icons::VOLUME),
    (Screen::Redub, "Edit", &super::redub::ICON),
    (Screen::Design, "Design", &super::design::ICON),
];
const TAB_ICON_W: f32 = 52.0;
const TAB_PAD: f32 = 12.0;
const TAB_GAP: f32 = 7.0;

/// The tab that shows `screen`: Record and Train are both the Voice tab.
fn tab_of(screen: Screen) -> Screen {
    if screen == Screen::Train { Screen::Record } else { screen }
}

fn tab_name(screen: Screen) -> String {
    match screen {
        Screen::Record | Screen::Train => t("tab.voice"),
        Screen::Redub => t("tab.redub"),
        Screen::Design => t("tab.design"),
        _ => t("tab.speak"),
    }
}

fn badge_label(badge: &super::train::Badge) -> String {
    match badge {
        super::train::Badge::Paused { epoch, total } => format!("{epoch}/{total}"),
        super::train::Badge::Training(pct) => format!("{pct:.0}%"),
        super::train::Badge::Busy => "…".to_owned(),
    }
}

/// Each tab as wide as its icon (with `icons`), name (with `names`) and the Voice tab's training badge.
fn tab_widths(s: &AppState, icons: bool, names: bool) -> Vec<f32> {
    let measure = |t: &str, style| rune::text::measure(t, &[], style, None).0;
    STEPS
        .iter()
        .map(|(screen, ..)| {
            if !names {
                let badge = (*screen == Screen::Record).then(|| super::train::badge(s)).flatten();
                // Paused shows only its icon here.
                let pill = match badge {
                    None => return TAB_ICON_W,
                    Some(super::train::Badge::Paused { .. }) => 11.0,
                    Some(b) => measure(&badge_label(&b), ty::CAPTION),
                };
                return (2.0 * TAB_PAD + 15.0 + 5.0 + 12.0 + pill).ceil();
            }
            let name = measure(&tab_name(*screen), ty::LABEL);
            let badge = (*screen == Screen::Record && super::train::status_line(s).is_some())
                .then(|| super::train::badge(s))
                .flatten();
            let w = match badge {
                Some(b) => {
                    let icon = if matches!(b, super::train::Badge::Paused { .. }) { 14.0 } else { 0.0 };
                    let glyph = if icons { 15.0 + 5.0 } else { 0.0 };
                    glyph + name + 5.0 + 12.0 + icon + measure(&badge_label(&b), ty::CAPTION)
                }
                None if icons => 15.0 + TAB_GAP + name,
                None => name,
            };
            (w + 2.0 * TAB_PAD).ceil()
        })
        .collect()
}

fn tabs(s: &AppState, p: Palette, compact: bool, names_only: bool) -> El {
    let (h, pad) = (38.0, 4.0);
    let widths = tab_widths(s, compact || !names_only, !compact);
    let idx = STEPS.iter().position(|(sc, ..)| *sc == tab_of(s.screen));
    let on_lens = p.on_accent;
    let mut strip = row().key("tab-strip");
    for (i, (screen, key, glyph)) in STEPS.iter().enumerate() {
        let on = idx == Some(i);
        let screen = *screen;
        let name = tab_name(screen);
        let ink = if on { on_lens } else { p.text_dim };
        let mut tab = row()
            .key(*key)
            .role("tab")
            .label(name.clone())
            .checked(on)
            .focusable(true)
            .size(widths[i], h)
            .gap(TAB_GAP)
            .center()
            .radius(h / 2.0)
            .hover(if on { Color::TRANSPARENT } else { p.glass_hover })
            .on_press_tx(move |s: &mut AppState, tx: &mut Tx| {
                let to = match screen {
                    Screen::Record if tab_of(s.screen) == Screen::Record => s.screen,
                    Screen::Record => s.shell.voice_step,
                    _ => screen,
                };
                set_screen(s, to);
                tx.color_motion(motion::SCREEN);
            })
            .children((!names_only || compact).then(|| icon_el(glyph, 15.0, ink).a11y_hidden()))
            .children((!compact).then(|| text(name.clone()).font(ty::LABEL).color(ink).a11y_hidden()));
        if compact {
            tab = tab.help(name);
        }
        if screen == Screen::Record
            && let (Some(line), Some(badge)) = (super::train::status_line(s), super::train::badge(s))
        {
            tab = tab.gap(5.0).child(train_badge(p, &line, &badge, on, compact));
        }
        strip = strip.child(tab);
    }
    let i = idx.unwrap_or(0);
    let lens = el()
        .key("tab-indicator")
        .size(widths[i], h)
        .absolute(pad + widths[..i].iter().sum::<f32>(), pad)
        .radius(h / 2.0)
        .opacity(if idx.is_some() { 1.0 } else { 0.0 })
        .motion(motion::BOUNCY)
        .lead(motion::TAB_LEAD, motion::SCREEN)
        .a11y_hidden();
    let lens = accent_glass(p, lens);
    let bar = el()
        .key("tabs")
        .size(widths.iter().sum::<f32>() + pad * 2.0, h + pad * 2.0)
        .padding(pad)
        .radius((h + pad * 2.0) / 2.0)
        .fill(p.well)
        .border_gradient(1.0, Color::BLACK.alpha(0.35), p.well_rim)
        .box_shadow(rune::Shadow {
            x: 0.0,
            y: 2.0,
            blur: 8.0,
            spread: 0.0,
            color: Color::BLACK.alpha(0.35),
            inset: true,
        });
    bar.child(lens).child(strip)
}

fn train_badge(p: Palette, line: &str, badge: &super::train::Badge, on_lens: bool, compact: bool) -> El {
    use super::train::Badge;
    let paused = matches!(badge, Badge::Paused { .. });
    let label = badge_label(badge);
    let mut pill = row()
        .key("train-badge")
        .role("status")
        .label(line.to_owned())
        .h(18.0)
        .px(6.0)
        .gap(3.0)
        .center()
        .radius(9.0)
        .fill(if on_lens { p.on_accent.alpha(0.85) } else { p.accent.alpha(0.2) });
    if paused {
        pill = pill.child(icon_el(&icons::PAUSE, 11.0, p.accent).a11y_hidden());
        if compact {
            return pill;
        }
    }
    pill.child(text(label).font(ty::CAPTION).color(p.accent).a11y_hidden())
}

pub struct EngineLook {
    pub tone: Tone,
    pub label: String,
    pub pulse: bool,
    pub retry: bool,
}

/// RVC is "missing" by design when voice training is not installed.
pub fn models_missing(s: &AppState) -> bool {
    let EngineStatus::Ready { tts, rvc, .. } = &s.shell.engine else { return false };
    tts.as_deref() == Some("missing") || (super::setuprun::has(s, "training") && rvc.as_deref() == Some("missing"))
}

/// With [`paused_engine_labels`] everything that [`engine_look`] says beside the licence switch.
fn usual_engine_labels() -> [String; 8] {
    [
        t("engine.setting_up"),
        tf("engine.setting_up_pct", &[("pct", &100)]),
        t("engine.starting"),
        t("engine.models_missing"),
        t("engine.loading"),
        t("engine.ready"),
        t("engine.not_installed_short"),
        t("engine.stopped_short"),
    ]
}

fn paused_engine_labels() -> [String; 2] {
    [t("engine.finding_speakers"), t("engine.training")]
}

pub fn engine_look(s: &AppState) -> EngineLook {
    let look = |tone, label: String, pulse, retry| EngineLook { tone, label, pulse, retry };
    if super::setuprun::running(s) {
        let label = match s.setup.steps.is_empty() {
            true => t("engine.setting_up"),
            false => tf("engine.setting_up_pct", &[("pct", &format!("{:.0}", super::setuprun::progress(s) * 100.0))]),
        };
        return EngineLook { tone: Tone::Accent, label, pulse: true, retry: false };
    }
    if s.screen == Screen::Onboarding && s.setup.phase == super::setuprun::Phase::Stopped {
        return look(Tone::Neutral, t("engine.setup_stopped"), false, false);
    }
    match &s.shell.engine {
        EngineStatus::Idle | EngineStatus::Starting { .. } => look(Tone::Warning, t("engine.starting"), true, false),
        EngineStatus::Ready { tts, rvc, .. } => {
            let any = |want: &str| [tts, rvc].iter().any(|m| m.as_deref() == Some(want));
            if models_missing(s) {
                look(Tone::Danger, t("engine.models_missing"), false, false)
            } else if any("paused") && super::book::finding_speakers(s) {
                look(Tone::Neutral, t("engine.finding_speakers"), false, false)
            } else if any("paused") {
                look(Tone::Neutral, t("engine.training"), false, false)
            } else if any("loading") {
                look(Tone::Warning, t("engine.loading"), true, false)
            } else {
                look(Tone::Success, t("engine.ready"), false, false)
            }
        }
        EngineStatus::Unavailable { reason } if reason == NOT_INSTALLED => {
            look(Tone::Neutral, t("engine.not_installed_short"), false, false)
        }
        EngineStatus::Stopped { .. } | EngineStatus::Unavailable { .. } => {
            look(Tone::Danger, t("engine.stopped_short"), false, true)
        }
    }
}

pub fn engine_details(s: &AppState) -> (String, Vec<String>) {
    if super::setuprun::running(s) && !matches!(s.shell.engine, EngineStatus::Ready { .. }) {
        return (t("engine.setup_running"), Vec::new());
    }
    let finding = super::book::finding_speakers(s);
    engine_help(&s.shell.engine, super::setuprun::has(s, "training"), finding)
}

fn engine_pill(s: &AppState, p: Palette, tight: bool) -> El {
    let look = engine_look(s);
    let (summary, facts) = engine_details(s);
    let mut help = summary;
    for f in facts {
        help.push('\n');
        help.push_str(&f);
    }
    // On the start screen it only shows the state: Settings needs the engine, and moving the data folder while
    // setup writes into it would break the install.
    let settings = s.screen != Screen::Onboarding;
    let pill = glass_edge(
        p,
        row()
            .key("engine-pill")
            .role(if settings { "button" } else { "status" })
            .label(if settings { tf("engine.pill", &[("state", &look.label)]) } else { look.label.clone() })
            .h(32.0)
            .pl(13.0)
            .pr(if settings { 11.0 } else { 13.0 })
            .gap(8.0)
            .center()
            .radius(16.0)
            .fill(p.glass)
            .gradient(p.glass_top, p.glass_bottom)
            .border_gradient(1.0, p.rim_top, p.rim_bottom)
            .shadow(3.0, 10.0, p.shadow_soft),
    )
    .motion(motion::UI)
    .help(help)
    .child(status_dot(p, look.tone, look.pulse))
    .children((!tight).then(|| text(look.label).font(ty::LABEL).color(p.text).a11y_hidden()));
    if !settings {
        return pill;
    }
    pill.hover(p.glass_hover)
        .focusable(true)
        .on_press(super::settings::open)
        .child(icon_el(&icons::SLIDERS, 14.0, p.text_dim).a11y_hidden())
}

/// `finding`: Book's speaker search, not training, has paused the speech models.
fn engine_help(engine: &EngineStatus, training: bool, finding: bool) -> (String, Vec<String>) {
    let model = |m: &Option<String>| match m.as_deref() {
        Some("ready") => t("engine.model_ready"),
        Some("loading") => t("engine.model_loading"),
        Some("paused") if finding => t("engine.model_paused_book"),
        Some("paused") => t("engine.model_paused_training"),
        Some("missing") => t("engine.model_missing"),
        Some(other) => other.to_owned(),
        None => t("engine.model_not_loaded"),
    };
    match engine {
        EngineStatus::Idle | EngineStatus::Starting { .. } => (t("engine.starting_help"), Vec::new()),
        EngineStatus::Ready { device, tts, rvc } => {
            let any = |want: &str| [tts, rvc].iter().any(|m| m.as_deref() == Some(want));
            let missing = tts.as_deref() == Some("missing") || (training && rvc.as_deref() == Some("missing"));
            let summary = if missing {
                t("engine.help_missing")
            } else if any("paused") && finding {
                t("engine.help_book")
            } else if any("paused") {
                t("engine.help_training")
            } else if any("loading") {
                t("engine.help_loading")
            } else {
                t("engine.help_ready")
            };
            let mut facts = Vec::new();
            if let Some(d) = device {
                facts.push(tf("engine.device", &[("device", &d)]));
            }
            let conversion = if training { model(rvc) } else { t("engine.conversion_missing") };
            facts.push(tf("engine.speech_model", &[("state", &model(tts))]));
            facts.push(tf("engine.conversion", &[("state", &conversion)]));
            (summary, facts)
        }
        EngineStatus::Stopped { detail, .. } => {
            let mut text = t("engine.stopped");
            if !detail.is_empty() {
                text.push_str(&format!(" {detail}"));
            }
            (text, vec![t("engine.retry_hint")])
        }
        EngineStatus::Unavailable { reason } if reason == NOT_INSTALLED => {
            (tf("engine.not_installed_help", &[("why", &t("engine.not_installed"))]), Vec::new())
        }
        EngineStatus::Unavailable { reason } => (reason.clone(), Vec::new()),
    }
}

/// An engine message (lower case, no full stop) as a sentence.
pub fn sentence(message: &str) -> String {
    let mut chars = message.trim().chars();
    let mut out: String = chars.next().map(|c| c.to_uppercase().chain(chars).collect()).unwrap_or_default();
    if !out.ends_with(['.', '!', '?', '。', '।']) {
        out.push('.');
    }
    out
}

fn voice_name(s: &AppState) -> String {
    active_voice(s).map(|v| v.name.clone()).unwrap_or_else(|| t("voice.none_yet"))
}

fn voice_pill(s: &AppState, p: Palette, name_w: f32) -> El {
    let name = voice_name(s);
    let has = active_voice(s).is_some();
    let why = active_voice(s).and_then(|v| licence::personal_only(s, Item::Voice(v)));
    let dim = if why.is_some() { licence::GREYED } else { 1.0 };
    let open = s.shell.voice_menu_open;
    let chip = row()
        .key("voice-pill")
        .role("button")
        .label(t("voice.choose"))
        .h(32.0)
        .pl(12.0)
        .pr(12.0)
        .gap(8.0)
        .center()
        .radius(16.0)
        .fill(if open { p.lens } else { p.glass })
        .gradient(p.glass_top, p.glass_bottom)
        .border_gradient(1.0, p.rim_top, if open { p.accent.alpha(0.4) } else { p.rim_bottom })
        .shadow(3.0, 10.0, p.shadow_soft);
    let mut pill = glass_edge(p, chip)
        .hover(p.glass_hover)
        .focusable(true)
        .motion(motion::UI)
        .on_press(|s: &mut AppState| s.shell.voice_menu_open = !s.shell.voice_menu_open);
    if let Some(why) = why {
        pill = pill.help(why);
    }
    pill.child(icon_el(&icons::USER, 14.0, if has { p.accent } else { p.text_dim }).opacity(dim))
        .child(
            text(name)
                .key("voice-pill-name")
                .font(ty::LABEL)
                .color(if has { p.text } else { p.text_dim })
                .opacity(dim)
                .max_w(name_w)
                .truncate()
                .a11y_hidden(),
        )
        .child(icon_el(&icons::CHEVRON_DOWN, 12.0, p.text_dim))
}

fn flag(s: &ShellState, lang: Lang) -> El {
    let flag = el().size(21.0, 14.0).radius(3.0).border(1.0, Color::WHITE.alpha(0.27)).a11y_hidden();
    match s.flags.get(lang as usize) {
        Some(image) => flag.pixels(image.pixels()),
        None => flag,
    }
}

fn language_code() -> String {
    // "UK" reads as Britain beside the Ukrainian flag; Ukrainian sites write UA.
    match i18n::lang() {
        Lang::Uk => "UA".into(),
        lang => lang.code().split('-').next().unwrap_or_default().to_uppercase(),
    }
}

fn language_pill(s: &AppState, p: Palette) -> El {
    let open = s.shell.language_menu_open;
    let lang = i18n::lang();
    let chip = row()
        .key("language-pill")
        .role("button")
        .label(t("language.choose"))
        .h(32.0)
        .pl(11.0)
        .pr(10.0)
        .gap(7.0)
        .center()
        .radius(16.0)
        .fill(if open { p.lens } else { p.glass })
        .gradient(p.glass_top, p.glass_bottom)
        .border_gradient(1.0, p.rim_top, if open { p.accent.alpha(0.4) } else { p.rim_bottom })
        .shadow(3.0, 10.0, p.shadow_soft);
    glass_edge(p, chip)
        .hover(p.glass_hover)
        .focusable(true)
        .motion(motion::UI)
        .help(lang.name().to_owned())
        .on_press(|s: &mut AppState| s.shell.language_menu_open = !s.shell.language_menu_open)
        .child(flag(&s.shell, lang))
        .child(text(language_code()).font(ty::LABEL).color(p.text).a11y_hidden())
        .child(icon_el(&icons::CHEVRON_DOWN, 12.0, p.text_dim))
}

fn language_menu(s: &AppState, p: Palette) -> El {
    let scrim = el()
        .key("language-scrim")
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
        .on_press(|s: &mut AppState| s.shell.language_menu_open = false);
    let system = i18n::follows_system();
    let chosen = i18n::lang();
    let item = |key: String, choice: Option<Lang>, name: String, on: bool, lead: El, note: Option<String>| {
        row()
            .key(key)
            .role("radio")
            .label(name.clone())
            .checked(on)
            .w_full()
            .h(34.0)
            .px(12.0)
            .gap(10.0)
            .center_y()
            .radius(17.0)
            .fill(if on { p.accent.alpha(0.14) } else { Color::TRANSPARENT })
            .hover(p.glass_hover)
            .focusable(true)
            .on_press(move |s: &mut AppState| {
                i18n::choose(choice);
                language_changed(s);
                let saved = choice.map_or("system", Lang::code);
                super::onboarding::save_setting(i18n::SAVED_KEY, json!(saved));
                s.shell.language_menu_open = false;
            })
            .child(lead)
            .child(text(name).font(ty::LABEL).color(p.text).grow(1.0).truncate().a11y_hidden())
            .children(note.map(|n| text(n).font(ty::CAPTION).color(p.text_faint).a11y_hidden()))
            .child(el().w(16.0).children(on.then(|| icon_el(&icons::CHECK, 14.0, p.accent))))
    };
    let globe = el().w(21.0).center().child(icon_el(&super::lang::GLOBE, 15.0, p.text_dim)).a11y_hidden();
    let follow = item(
        "language-system".into(),
        None,
        t("language.system"),
        system,
        globe,
        Some(i18n::system().name().to_owned()),
    );
    let langs = Lang::ALL.map(|lang| {
        let on = !system && lang == chosen;
        item(format!("language-{}", lang.code()), Some(lang), lang.name().to_owned(), on, flag(&s.shell, lang), None)
    });
    let panel = col()
        .key("language-menu")
        .role("radiogroup")
        .label(t("language.choose"))
        .w(260.0)
        .min_h(0.0)
        .padding(6.0)
        .gap(2.0)
        .radius(radius::PANEL + 4.0)
        .fill(rune::oklcha(0.2, 0.03, 255.0, 1.0))
        .gradient(p.glass_top, p.glass_bottom)
        .border_gradient(1.0, p.rim_top, p.rim_bottom)
        .shadow(18.0, 50.0, p.shadow)
        .anchored_fit("language-pill", Side::Bottom, Align::End, 8.0)
        .transition(rune::Transition::scale(0.98))
        .child(follow)
        .child(el().w_full().h(1.0).my(4.0).fill(p.rim_bottom.alpha(0.3)))
        .child(
            col()
                .key("language-list")
                .w_full()
                .shrink()
                .min_h(0.0)
                .gap(2.0)
                .scroll(ScrollSpec { stick_bottom: false })
                .scroll_edge_fade(10.0)
                .children(langs),
        );
    el().key("language-menu-layer").pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0)).child(scrim).child(panel)
}

pub fn scene_language_menu(s: &mut AppState) {
    s.screen = Screen::Speak;
    s.shell.language_menu_open = true;
}

/// The user's own voices, then the ones Book made for its books.
pub fn by_kind(voices: &[VoiceInfo]) -> (Vec<&VoiceInfo>, Vec<&VoiceInfo>) {
    voices.iter().partition(|v| v.book.is_none())
}

/// [`by_kind`] for a menu: in each group the voices for personal use only come last.
pub fn voices_for_choice(s: &AppState) -> (Vec<&VoiceInfo>, Vec<&VoiceInfo>) {
    let (mut own, mut book) = by_kind(&s.shell.voices);
    for group in [&mut own, &mut book] {
        group.sort_by_key(|v| licence::personal_only(s, Item::Voice(v)).is_some());
    }
    (own, book)
}

pub fn group_heading(p: Palette, title: &str) -> El {
    text(title.to_owned()).font(ty::OVERLINE).color(p.text_faint).px(12.0).pt(8.0).pb(2.0)
}

fn voice_menu(s: &AppState, p: Palette) -> El {
    let scrim = el()
        .key("voice-scrim")
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
        .on_press(|s: &mut AppState| s.shell.voice_menu_open = false);
    let mut list = col().key("voice-list").w_full().shrink().min_h(0.0).gap(2.0);
    let (own, book) = voices_for_choice(s);
    let (trained, zero_shot) = (t("voice.trained"), t("voice.zero_shot"));
    for (i, v) in own.iter().chain(&book).enumerate() {
        if i == own.len() {
            list = list.child(group_heading(p, &t("voice.book_voices")));
        }
        let id = v.id.clone();
        let on = s.shell.active_voice.as_deref() == Some(v.id.as_str());
        let why = licence::personal_only(s, Item::Voice(v));
        let dim = if why.is_some() { licence::GREYED } else { 1.0 };
        let kind = match (&why, v.trained) {
            (Some(_), _) => licence::personal_badge(p).a11y_hidden(),
            (None, true) => badge(p, &trained, Tone::Success),
            (None, false) => badge(p, &zero_shot, Tone::Accent),
        };
        let item = row()
            .key(format!("voice-{}", v.id))
            .w_full()
            .h(38.0)
            .px(12.0)
            .gap(10.0)
            .center_y()
            .radius(19.0)
            .fill(if on { p.accent.alpha(0.14) } else { Color::TRANSPARENT })
            .focusable(true)
            .child(
                text(v.name.clone())
                    .key("voice-name")
                    .font(ty::LABEL)
                    .color(p.text)
                    .opacity(dim)
                    .grow(1.0)
                    .min_w(0.0)
                    .truncate(),
            )
            .child(kind)
            .child(el().w(16.0).children(on.then(|| icon_el(&icons::CHECK, 14.0, p.accent))))
            .help_when_descendant_truncated("voice-name", v.name.clone(), why.as_deref());
        list = list.child(match why {
            Some(_) => item.role("button").label(v.name.clone()).aria_disabled(true),
            None => item.hover(p.glass_hover).on_press(move |s: &mut AppState| {
                super::voices::select(s, &id);
                s.shell.voice_menu_open = false;
            }),
        });
    }
    if s.shell.voices.is_empty() {
        list = list.child(text(t("voice.none")).font(ty::CAPTION).color(p.text_faint).px(12.0).py(10.0));
    }
    let manage = Button::new(t("voice.manage"))
        .ghost()
        .small()
        .key("menu-manage")
        .on_press(|s| set_screen(s, Screen::Voices))
        .build(p);
    let reload = icon_button(p, "menu-refresh", &icons::REFRESH, &t("voice.reload"), refresh_voices);
    let create = Button::new(t("voice.new"))
        .primary()
        .small()
        .icon(&icons::PLUS)
        .key("menu-new")
        .on_press(|s| {
            s.shell.voice_menu_open = false;
            super::record::start_new_voice(s);
        })
        .build(p);
    let panel = col()
        .key("voice-menu")
        .w(340.0)
        .min_h(0.0)
        // A press on a greyed voice stays here: it would reach the scrim and close the menu.
        .on_press(|_: &mut AppState| {})
        .padding(8.0)
        .gap(6.0)
        .radius(radius::PANEL + 4.0)
        .fill(rune::oklcha(0.2, 0.03, 255.0, 1.0))
        .gradient(p.glass_top, p.glass_bottom)
        .border_gradient(1.0, p.rim_top, p.rim_bottom)
        .shadow(18.0, 50.0, p.shadow)
        .anchored_fit("voice-pill", Side::Bottom, Align::End, 8.0)
        .transition(rune::Transition::scale(0.98))
        .child(list.scroll(ScrollSpec { stick_bottom: false }).scroll_edge_fade(10.0))
        .child(row().w_full().gap(6.0).center_y().child(manage).child(el().grow(1.0)).child(reload).child(create));
    el().key("voice-menu-layer").pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0)).child(scrim).child(panel)
}

fn engine_banner(s: &AppState, p: Palette) -> Option<El> {
    let (title, detail) = match &s.shell.engine {
        EngineStatus::Stopped { .. } if super::setuprun::running(s) => return None,
        EngineStatus::Stopped { detail, .. } => (
            t("engine.stopped_title"),
            if detail.is_empty() { t("engine.retry_hint") } else { format!("{detail} {}", t("engine.retry_hint")) },
        ),
        EngineStatus::Unavailable { reason }
            if reason == NOT_INSTALLED || s.screen == Screen::Onboarding || super::setuprun::running(s) =>
        {
            return None;
        }
        EngineStatus::Unavailable { reason } => {
            (t("engine.not_set_up"), tf("engine.not_installed_help", &[("why", reason)]))
        }
        _ => return None,
    };
    let row_ = row()
        .key("engine-banner")
        .w_full()
        .px(14.0)
        .py(9.0)
        .gap(12.0)
        .center_y()
        .child(icon_el(&icons::ALERT, 16.0, p.warn))
        .child(
            col()
                .grow(1.0)
                .min_w(0.0)
                .gap(2.0)
                .child(text(title).font(ty::LABEL).color(p.text))
                .child(text(detail).font(ty::CAPTION).color(p.text_dim).wrap().max_lines(2)),
        )
        .child(
            Button::new(t("settings.retry"))
                .small()
                .icon(&icons::REFRESH)
                .key("banner-retry")
                .on_press(restart_engine)
                .build(p),
        );
    Some(el().w_full().px(16.0).child(glass_card(p).w_full().child(row_)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_headers_parts_are_as_wide_as_the_fit_expects() {
        let _alone = super::super::CPU_HEAVY.write().unwrap_or_else(|e| e.into_inner());
        let mut wrong = Vec::new();
        for lang in Lang::ALL {
            i18n::set_for_thread(lang);
            rune::text::set_language(Some(lang.code()));
            for name in ["licence-switch", "licence-greyed-design", "licence-settings-none"] {
                for width in [1040.0, 1180.0, 1320.0, 1900.0] {
                    let mut s = AppState::default();
                    scene(name)(&mut s);
                    let noto = rune::text::TextSystem::new(
                        &[crate::NOTO_REGULAR, crate::NOTO_BOLD],
                        ("Noto Sans", "Noto Sans"),
                    );
                    let env = rune::runtime::Env::new(true, 1.0);
                    let mut rt = rune::runtime::Runtime::with_text(s, super::super::view, (width, 620.0), env, noto);
                    for _ in 0..4 {
                        rt.frame(0.1);
                    }
                    let fit = header_fit(&rt.state, width, 16.0, 12.0);
                    let expected = [brand_width(fit), right_now(&rt.state, fit)];
                    let said = format!("{} {name} {width}", lang.code());
                    let all = rt.elements();
                    let laid = ["brand", "right"]
                        .map(|key| all.iter().find(|e| e.key.as_deref() == Some(key)).expect(key).rect[2]);
                    for (laid, expected) in laid.into_iter().zip(expected) {
                        if !(-6.0..=0.5).contains(&(laid - expected)) {
                            wrong.push(format!("{said}: {laid} laid out, {expected} expected"));
                        }
                    }
                }
            }
        }
        assert!(wrong.is_empty(), "{}", wrong.join("\n"));
    }

    /// Leading and trailing room for the window's buttons: macOS, then Windows and Linux.
    const BUTTONS: [(f32, f32); 2] = [(16.0 + 80.0, 12.0), (16.0, 3.0 * super::super::caption::CELL + 14.0)];

    #[test]
    fn the_smallest_header_names_both_modes_and_stays_still() {
        for lang in Lang::ALL {
            i18n::set_for_thread(lang);
            for (leading, trailing) in BUTTONS {
                let fit = |name: &str, engine: Option<EngineStatus>, voice: &str| {
                    let mut s = AppState::default();
                    scene(name)(&mut s);
                    if let Some(engine) = engine {
                        s.shell.set_engine(engine);
                    }
                    s.shell.voices[0].name = voice.into();
                    header_fit(&s, 1040.0, leading, trailing)
                };
                for voice in ["My voice", "Wilhelmina from the recordings of 2019"] {
                    let commercial = fit("licence-switch", None, voice);
                    assert!(commercial.both_modes, "{} {leading} {voice}", lang.code());
                    let stopped = EngineStatus::Stopped { code: None, detail: Said::default() };
                    assert_eq!(fit("licence-switch-personal", None, voice), commercial);
                    for engine in [EngineStatus::Idle, stopped] {
                        let there = fit("licence-switch", Some(engine), voice);
                        assert!(there.both_modes, "{}", lang.code());
                    }
                }
            }
        }
    }

    fn scene(name: &str) -> fn(&mut AppState) {
        super::super::all_scenes().iter().find(|(n, _)| *n == name).unwrap_or_else(|| panic!("no scene {name}")).1
    }

    fn engines() -> [EngineStatus; 5] {
        let ready = |tts: &str| EngineStatus::Ready { device: None, tts: Some(tts.into()), rvc: None };
        let stopped = EngineStatus::Stopped { code: None, detail: Said::default() };
        [ready("ready"), EngineStatus::Starting { since: 0.0 }, ready("loading"), ready("paused"), stopped]
    }

    /// The header drawn at `width`: its elements and the state it was drawn from.
    fn drawn(s: AppState, width: f32, mac: bool) -> rune::runtime::Runtime<AppState> {
        let noto = rune::text::TextSystem::new(&[crate::NOTO_REGULAR, crate::NOTO_BOLD], ("Noto Sans", "Noto Sans"));
        let env = rune::runtime::Env::new(true, 1.0);
        let mut rt = rune::runtime::Runtime::with_text(s, super::super::view, (width, 620.0), env, noto);
        if mac {
            let mut insets = ChromeInsets::default();
            insets.leading = 80.0;
            rt.set_chrome_insets(insets);
        }
        for _ in 0..5 {
            rt.frame(0.1);
        }
        rt
    }

    fn rect(rt: &rune::runtime::Runtime<AppState>, key: &str) -> [f32; 4] {
        rt.elements().iter().find(|e| e.key.as_deref() == Some(key)).unwrap_or_else(|| panic!("no {key}")).rect
    }

    /// Each language on a thread of its own, which the last fit belongs to. No other test may run beside it: they set
    /// the text system's language, one for the whole process, and Han text then changes its width.
    fn in_each_language(f: impl Fn(&mut Vec<String>) + Sync) {
        let _alone = super::super::CPU_HEAVY.write().unwrap_or_else(|e| e.into_inner());
        let wrong: Vec<String> = std::thread::scope(|scope| {
            let threads = Lang::ALL.map(|lang| {
                let f = &f;
                scope.spawn(move || {
                    i18n::set_for_thread(lang);
                    let mut wrong = Vec::new();
                    f(&mut wrong);
                    wrong.into_iter().map(|said| format!("{}: {said}", lang.code())).collect::<Vec<_>>()
                })
            });
            threads.into_iter().flat_map(|t| t.join().unwrap()).collect()
        });
        assert!(wrong.is_empty(), "{} wrong\n{}", wrong.len(), wrong.join("\n"));
    }

    #[test]
    fn without_the_switch_the_header_takes_the_steps_it_always_took() {
        in_each_language(|wrong| {
            for mac in [true, false] {
                for engine in engines() {
                    let app = || {
                        let mut s = AppState::default();
                        scene("speak_models")(&mut s);
                        licence::without_key(&mut s);
                        s.shell.set_engine(engine.clone());
                        s.shell.caption_preview = (!mac).then(rune::CaptionView::default);
                        s
                    };
                    let wide = drawn(app(), 2400.0, mac);
                    let tabs = |icons, names| tab_widths(&wide.state, icons, names).iter().sum::<f32>() + 8.0;
                    let (leading, trailing) =
                        if mac { (96.0, 12.0) } else { (16.0, 3.0 * super::super::caption::CELL + 14.0) };
                    let fixed =
                        leading + trailing + 6.0 * 14.0 + 8.0 + rect(&wide, "brand")[2] + rect(&wide, "right")[2];
                    let ends = [tabs(true, true), tabs(false, true), tabs(true, false)].map(|tabs| fixed + tabs);
                    let mut widths: Vec<f32> = ends.iter().flat_map(|end| [end.ceil(), end.ceil() - 1.0]).collect();
                    widths.push(1040.0);
                    widths.sort_by(|a, b| b.total_cmp(a));
                    for width in widths.into_iter().filter(|width| *width >= 1040.0) {
                        let rt = drawn(app(), width, mac);
                        let all = rt.elements();
                        let says = |part: &str, said: &str| {
                            all.iter().any(|e| e.path.contains(part) && e.text.as_deref() == Some(said))
                        };
                        let strip = rect(&rt, "tab-strip")[2];
                        let compact = !says("/tabs/", &tab_name(Screen::Speak));
                        let names_only = compact || strip < tabs(true, true) - 8.0 - 1.0;
                        let tight = !says("engine-pill", &engine_look(&rt.state).label);
                        let now = [names_only, compact, tight];
                        let before = ends.map(|end| width < end);
                        if now != before {
                            wrong.push(format!("{width} mac={mac} {engine:?}: {now:?}, before {before:?}"));
                        }
                    }
                }
            }
        });
    }

    #[test]
    fn with_the_switch_only_the_window_and_the_language_choose_the_step() {
        in_each_language(|wrong| {
            for mac in [true, false] {
                for width in (1040..=1700).step_by(20) {
                    let mut seen = Vec::new();
                    for engine in engines() {
                        for voice in ["I", "Wilhelmina from the recordings of 2019"] {
                            let mut s = AppState::default();
                            scene("licence-switch")(&mut s);
                            s.shell.set_engine(engine.clone());
                            s.shell.voices[0].name = voice.into();
                            let (leading, trailing) = BUTTONS[usize::from(!mac)];
                            let fit = header_fit(&s, width as f32, leading, trailing);
                            seen.push(HeaderFit { balance: 0.0, ..fit });
                        }
                    }
                    if seen.iter().any(|fit| *fit != seen[0]) {
                        wrong.push(format!("{width} mac={mac}"));
                    }
                }
                for width in [1040.0, 1180.0, 1320.0, 1500.0] {
                    let mut at = Vec::new();
                    for engine in engines() {
                        let mut s = AppState::default();
                        scene("licence-switch")(&mut s);
                        s.shell.set_engine(engine);
                        s.shell.caption_preview = (!mac).then(rune::CaptionView::default);
                        let said = engine_look(&s).label;
                        if usual_engine_labels().contains(&said) {
                            at.push(rect(&drawn(s, width, mac), "tab-strip")[0]);
                        } else {
                            assert!(paused_engine_labels().contains(&said), "{said}");
                        }
                    }
                    if at.len() != 4 || at.iter().any(|x| (x - at[0]).abs() > 1.0) {
                        wrong.push(format!("{width} mac={mac}: the tabs move, {at:?}"));
                    }
                }
            }
        });
    }

    #[test]
    fn an_engine_that_cannot_use_the_data_folder_says_why_after_it_exits() {
        let mut s = AppState::default();
        let data = json!({ "reason": "path.denied", "message": "Mimvox cannot use its data folder." });
        on_engine(
            &mut s,
            &EngineMsg::Event(crate::engine::protocol::Event { event: "failed".into(), job: None, data }),
        );
        on_engine(&mut s, &EngineMsg::Exited { code: Some(1), stderr_tail: String::new() });
        let detail = Said::key("paths.bad_remembered");
        assert_eq!(s.shell.engine, EngineStatus::Stopped { code: Some(1), detail });
    }

    #[test]
    fn nvidia_amd_and_intel_cards_count_as_a_gpu_but_apple_and_the_cpu_do_not() {
        for backend in ["cuda", "rocm", "xpu", "CUDA"] {
            assert!(is_gpu(backend), "{backend}");
        }
        for backend in ["mps", "cpu", ""] {
            assert!(!is_gpu(backend), "{backend}");
        }
    }
}
