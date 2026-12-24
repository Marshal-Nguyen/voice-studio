use super::components::{
    Button, Tone, badge, glass_card, glass_edge, icon_button, icon_el, icons, segmented_header, status_dot,
};
use super::modules;
use super::setuprun::{self, SPEECH_MODELS};
use super::shell::{self, EngineStatus, VoiceInfo};
use super::theme::{Palette, radius, ty};
use super::voices::{self, kit};
use super::{book, errors, events, onboarding, settings};
use crate::engine::EngineMsg;
use crate::engine::protocol::{BookSummary, Hello};
use crate::i18n::{Said, t, tf};
use crate::state::{AppState, Screen};
use mimvox_licence::{Licence, Mode, Outcome, State, Store, VerifyingKey};
use rune::{Color, El, Tx, col, el, row, text};
use std::path::{Path, PathBuf};
use std::sync::{LazyLock, Mutex};

#[cfg_attr(not(feature = "appstore"), path = "licence/store_none.rs")]
mod store;
#[cfg(feature = "appstore")]
pub(super) use store::SCENES as STORE_SCENES;

#[cfg(not(feature = "appstore"))]
pub(super) const PAGE: &str = "https://hevlich.com/mimvox/commercial";
#[cfg(not(feature = "appstore"))]
pub(super) const MARK_PAGE: &str = "https://hevlich.com/mimvox/mark";
const RULES_SEEN_KEY: &str = "licence_rules_seen";
/// The engine's reason for refusing a voice that nobody answered for; `detail` is the voice's id.
pub const ORIGIN_UNKNOWN: &str = "voice_origin_unknown";
#[cfg(not(feature = "appstore"))]
const MAX_FILE: u64 = 64 * 1024;

/// One exchange at a time: the receipt of an earlier question must not replace the answer to a later one.
static WORK: Mutex<()> = Mutex::new(());

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Dialog {
    Buy,
    Move,
    First,
    NoModel,
    /// The server has not confirmed the licence for this computer: nothing says that it moved.
    Confirm,
    #[cfg(feature = "appstore")]
    SignIn,
}

/// Why this computer is in Personal mode although Commercial was on.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Notice {
    Moved,
    Revoked,
    /// No valid receipt here; the server has not confirmed the licence yet.
    Unconfirmed,
    NoLicence,
    Engine,
}

/// What goes on once the user said that the voice is their own.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Pick {
    Active,
    Role(book::Role),
    /// It was chosen before Commercial mode was on.
    Nothing,
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Origin {
    voice: String,
    pick: Pick,
}

#[derive(Clone, Copy)]
pub enum Item<'a> {
    /// An id of a model picker: an engine model, or "holos" for HolosTTS.
    Model(&'a str),
    Module(&'a str),
    Voice(&'a VoiceInfo),
    Take {
        not_commercial: bool,
    },
    /// The sound of a design take, not the voice kept from it.
    TakeFile {
        personal: bool,
    },
    Result {
        personal: bool,
    },
    Book(&'a BookSummary),
}

pub struct LicenceState {
    available: bool,
    /// Where the device id lives; `None` in headless runs and tests, which then touch no file and no network.
    config: Option<PathBuf>,
    keys: Vec<VerifyingKey>,
    server: String,
    /// The data folder that the fields below were read from.
    read: Option<PathBuf>,
    reading: bool,
    licence: Option<Licence>,
    active: bool,
    commercial: bool,
    dialog: Option<Dialog>,
    #[cfg(not(feature = "appstore"))]
    picking: bool,
    checking: bool,
    /// A licence file opened from outside the app, until [`settle`] can take it.
    opened: Option<PathBuf>,
    asking: bool,
    confirm_remove: bool,
    rules_seen: bool,
    said: Option<Said>,
    /// These three wait for the end of what runs; [`settle`] applies each once.
    arrived: Option<Licence>,
    lost: Option<Notice>,
    entering: bool,
    /// Commercial was on and comes back, unasked, once the licence is confirmed.
    wished: bool,
    notice: Option<Notice>,
    origin: Option<Origin>,
    purchase: store::Purchase,
}

impl Default for LicenceState {
    fn default() -> Self {
        let scripted = shell::headless_run() || cfg!(test);
        LicenceState {
            available: mimvox_licence::available(),
            config: (!scripted).then(crate::engine::config_dir).flatten().map(|dir| dir.to_path_buf()),
            keys: mimvox_licence::keys(),
            server: mimvox_licence::server(),
            read: None,
            reading: false,
            licence: None,
            active: false,
            commercial: false,
            dialog: None,
            #[cfg(not(feature = "appstore"))]
            picking: false,
            opened: None,
            checking: false,
            asking: false,
            confirm_remove: false,
            rules_seen: !scripted && onboarding::setting(RULES_SEEN_KEY).and_then(|v| v.as_bool()).unwrap_or(false),
            said: None,
            arrived: None,
            lost: None,
            entering: false,
            wished: false,
            notice: None,
            origin: None,
            purchase: store::Purchase::new(scripted),
        }
    }
}

#[derive(Clone)]
struct Link {
    data: PathBuf,
    config: PathBuf,
    keys: Vec<VerifyingKey>,
    server: String,
}

impl Link {
    fn store(&self) -> Store {
        Store::new(&self.data, &self.config)
    }

    /// Runs `f` on the UI thread unless the data folder changed meanwhile.
    fn post(&self, f: impl FnOnce(&mut AppState) + Send + 'static) {
        let data = self.data.clone();
        events::post(move |s| {
            if s.licence.read.as_deref() == Some(data.as_path()) {
                f(s);
            }
        });
    }
}

struct Stored {
    licence: Option<Licence>,
    state: Option<State>,
    wanted: bool,
    bought: Option<store::Kept>,
}

pub fn available(s: &AppState) -> bool {
    s.licence.available
}

/// The licence on this computer, in use or not.
pub fn number(s: &AppState) -> Option<u32> {
    if store::held(s).is_some() {
        return store::own_number(s);
    }
    s.licence.licence.as_ref().map(|l| l.number)
}

#[cfg(test)]
pub fn without_key(s: &mut AppState) {
    s.licence.available = false;
}

#[cfg(test)]
pub fn without_licence(s: &mut AppState) {
    s.licence.licence = None;
}

pub fn mode(s: &AppState) -> Mode {
    match store::in_use(s).or(s.licence.licence.as_ref().map(|l| l.number)) {
        Some(number) if s.licence.available && s.licence.commercial => Mode::Commercial { number },
        _ => Mode::Personal,
    }
}

/// Whether Commercial mode may be switched on: an App Store purchase, or a licence active on this computer.
fn usable(s: &AppState) -> bool {
    store::held(s).is_some() || s.licence.active
}

fn commercial(s: &AppState) -> bool {
    mode(s) != Mode::Personal
}

/// The mode is not known until the data folder has been read; the engine starts after that.
pub fn reading(s: &AppState) -> bool {
    s.licence.available
        && link(s)
            .is_some_and(|link| s.licence.reading || s.licence.read.as_ref() != Some(&link.data) || store::awaited(s))
}

/// Why `item` cannot be used in Commercial mode; `None` in Personal mode and for everything that can.
pub fn personal_only(s: &AppState, item: Item) -> Option<String> {
    if !commercial(s) {
        return None;
    }
    match item {
        Item::Model("holos") | Item::Module("ukrainian") => Some(t("licence.why_stress")),
        Item::Model(id) | Item::Module(id) => forbidden(s, id).then(|| t("licence.why_model")),
        Item::Voice(v) => v.not_commercial.then(|| t("licence.why_voice")),
        Item::Take { not_commercial } => not_commercial.then(|| t("licence.why_voice")),
        Item::TakeFile { personal } => personal.then(|| t("licence.why_take")),
        Item::Result { personal } => personal.then(|| t("licence.why_made")),
        Item::Book(b) => b.licence.is_none().then(|| t("licence.why_made")),
    }
}

/// The engine names what it blocks in Commercial mode only; the API's table holds for both modes.
fn forbidden(s: &AppState, id: &str) -> bool {
    static ALLOWED: LazyLock<Vec<String>> = LazyLock::new(mimvox_api::commercial_voice_models);
    SPEECH_MODELS.contains(&id) && !ALLOWED.iter().any(|a| a == id) || s.shell.blocked.iter().any(|b| b == id)
}

fn allowed_models(s: &AppState) -> impl Iterator<Item = &'static str> {
    SPEECH_MODELS.into_iter().filter(|id| !forbidden(s, id))
}

pub fn makes_personal(s: &AppState) -> bool {
    !commercial(s)
}

pub fn label(s: &AppState) -> Option<String> {
    match mode(s) {
        Mode::Commercial { number } => Some(mimvox_licence::label(number)),
        Mode::Personal => None,
    }
}

pub fn made_commercially(s: &AppState, b: &BookSummary) -> bool {
    !commercial(s) && b.licence.is_some()
}

pub fn personal_badge(p: Palette) -> El {
    badge(p, &t("licence.personal_only"), Tone::Neutral)
}

/// The badge of a row whose other buttons still work: Tab reaches it, and the reason with it.
pub fn personal_note(p: Palette, key: String, why: String) -> El {
    personal_badge(p).key(key).role("note").label(t("licence.personal_only")).focusable(true).help(why)
}

pub const GREYED: f32 = 0.42;

/// Commercial mode has to know whether a model made a voice that does not tell. True when the question is open, and
/// the voice is not to be used yet.
pub fn asks_origin(s: &mut AppState, id: &str, pick: Pick) -> bool {
    let unknown = s.shell.voices.iter().any(|v| v.id == id && v.origin_unknown && !v.not_commercial);
    if !commercial(s) || !unknown {
        return false;
    }
    s.licence.origin = Some(Origin { voice: id.to_owned(), pick });
    true
}

pub fn asks_origin_of_active(s: &mut AppState) -> bool {
    let Some(id) = s.shell.active_voice.clone() else { return false };
    asks_origin(s, &id, Pick::Nothing)
}

/// Another client can change a voice that the app has already asked about.
pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    let EngineMsg::Response { result: Err(e), .. } = msg else { return };
    if !e.reason_is(ORIGIN_UNKNOWN) || !commercial(s) {
        return;
    }
    let id = e.detail.as_deref().unwrap_or_default();
    if let Some(v) = s.shell.voices.iter_mut().find(|v| v.id == id) {
        v.origin_unknown = true;
    }
    asks_origin(s, id, Pick::Nothing);
    shell::refresh_voices(s);
}

fn answer_origin(s: &mut AppState, designed: bool) {
    let Some(Origin { voice, pick }) = s.licence.origin.take() else { return };
    if !voices::set_origin(s, &voice, designed) || designed {
        return;
    }
    match pick {
        Pick::Active => voices::select(s, &voice),
        Pick::Role(role) => book::set_role_voice(s, role, &voice),
        Pick::Nothing => {}
    }
}

/// The list of a running engine: an older one misses what was installed, removed or turned off since.
fn parts_known(s: &AppState) -> bool {
    matches!(s.shell.engine, EngineStatus::Ready { .. }) && s.shell.components.is_some()
}

fn usable_model(s: &AppState) -> bool {
    allowed_models(s).any(|id| modules::status(s, id) == modules::Status::On)
}

fn link(s: &AppState) -> Option<Link> {
    let l = &s.licence;
    let data: &Path = &s.shell.data_dir;
    Some(Link { data: data.into(), config: l.config.clone()?, keys: l.keys.clone(), server: l.server.clone() })
}

/// Nothing runs in an engine that stopped, so only one that starts or works holds the mode.
fn waits(s: &AppState) -> Option<String> {
    match s.shell.engine {
        EngineStatus::Stopped { .. } | EngineStatus::Unavailable { .. } => modules::busy_job(s),
        _ => modules::busy_reason(s),
    }
}

pub fn choose(s: &mut AppState, on: bool) {
    store::unhoped(s);
    if on == commercial(s) {
        s.licence.entering = false;
        if !on && s.licence.wished {
            set_mode(s, false);
            s.licence.notice = None;
        }
        return;
    }
    if let Some(why) = waits(s) {
        say_wait(s, why);
        return;
    }
    if !on {
        set_mode(s, false);
        return;
    }
    s.licence.said = None;
    setuprun::ask_sizes_again(s);
    match &s.licence.licence {
        _ if usable(s) => enter(s),
        None => {
            s.licence.dialog = Some(Dialog::Buy);
            store::offered(s);
        }
        Some(_) => {
            let unconfirmed = s.licence.notice == Some(Notice::Unconfirmed);
            s.licence.dialog = Some(if unconfirmed { Dialog::Confirm } else { Dialog::Move });
        }
    }
}

fn say_wait(s: &mut AppState, why: String) {
    if !s.shell.toasts.iter().any(|shown| shown.text == why) {
        shell::toast(s, Tone::Neutral, why);
    }
}

/// The way into Commercial mode, whoever asks for it. While something runs it waits for the end.
fn enter(s: &mut AppState) {
    s.licence.dialog = None;
    s.licence.entering = false;
    if !usable(s) || commercial(s) {
        return;
    }
    if let Some(why) = waits(s) {
        s.licence.entering = true;
        if !s.licence.wished {
            say_wait(s, why);
        }
    } else if !s.licence.wished && !usable_model(s) {
        if parts_known(s) {
            s.licence.dialog = Some(Dialog::NoModel);
        } else {
            let why = shell::engine_down(s, t("voices.engine_not_running"));
            say_wait(s, why);
        }
    } else if !s.licence.wished && !s.licence.rules_seen {
        s.licence.dialog = Some(Dialog::First);
    } else if set_mode(s, true) {
        // Beside the switch, not before it: switching works without the internet.
        ask(s);
    }
}

fn accept_rules(s: &mut AppState) {
    s.licence.rules_seen = true;
    if !s.shell.scripted() {
        onboarding::save_setting(RULES_SEEN_KEY, serde_json::json!(true));
    }
    enter(s);
}

/// The only place that changes the mode, or the licence of Commercial mode; the engine follows. False when the mode
/// stays, because it could not be saved.
fn set_mode(s: &mut AppState, on: bool) -> bool {
    let store = link(s).map(|link| link.store()).filter(|store| store.wants_commercial() != on);
    if let Some(Err(e)) = store.map(|store| store.set_commercial(on)) {
        shell::toast(s, Tone::Warning, errors::logged(&onboarding::settings_not_saved(&e), e));
        if on {
            return false;
        }
    }
    s.licence.commercial = on;
    (s.licence.entering, s.licence.wished) = (false, false);
    if on {
        s.licence.notice = None;
    }
    s.licence.origin = None;
    shell::engine_follows_mode(s);
    true
}

/// False when the engine that just started runs in another mode than the app, and this one is not to be used.
pub fn engine_runs_as(s: &mut AppState, hello: &Hello) -> bool {
    let wanted = label(s);
    if hello.commercial == wanted.is_some() && (wanted.is_none() || hello.licence == wanted) {
        return true;
    }
    eprintln!("mimvox: the engine runs as {:?}, not as {wanted:?}", hello.licence);
    if wanted.is_none() {
        shell::stop_engine(s);
        return false;
    }
    if !hello.commercial {
        s.shell.engine_mode = Some(Mode::Personal);
    }
    engine_refused(s);
    !hello.commercial
}

pub fn engine_refused(s: &mut AppState) {
    set_mode(s, false);
    s.licence.notice = Some(Notice::Engine);
}

fn ask(s: &mut AppState) {
    if store::ask(s) || s.licence.asking {
        return;
    }
    let (Some(link), Some(licence)) = (link(s), &s.licence.licence) else { return };
    let id = licence.id.clone();
    s.licence.asking = true;
    std::thread::spawn(move || {
        let outcome = check(&link, false);
        link.post(move |s| {
            s.licence.asking = false;
            answered(s, &id, false, outcome);
        });
    });
}

/// With `take` the licence moves to this computer: only [`use_here`] and [`load`] do that.
fn check(link: &Link, take: bool) -> Outcome {
    let _one = WORK.lock().unwrap_or_else(|e| e.into_inner());
    mimvox_licence::check(&link.store(), &link.keys, &link.server, take)
}

fn answered(s: &mut AppState, id: &str, take: bool, outcome: Outcome) {
    if s.licence.licence.as_ref().is_none_or(|l| l.id != id) {
        return;
    }
    if let Outcome::Unreachable(why) = &outcome {
        eprintln!("mimvox: the licence was not checked: {why}");
    }
    if take {
        s.licence.said = match &outcome {
            Outcome::Active => None,
            Outcome::Moved => Some(Said::key("licence.moved")),
            Outcome::Revoked => Some(Said::key("licence.revoked")),
            Outcome::NotAccepted => Some(Said::key("licence.not_accepted")),
            Outcome::Unreachable(_) => Some(Said::key("licence.no_server")),
        };
    }
    let lost = match outcome {
        Outcome::Active => {
            s.licence.active = true;
            (s.licence.lost, s.licence.notice) = (None, None);
            if s.licence.wished {
                enter(s);
            } else if take {
                taken(s);
            }
            return;
        }
        Outcome::Moved => Notice::Moved,
        Outcome::Revoked => Notice::Revoked,
        Outcome::NotAccepted | Outcome::Unreachable(_) => return,
    };
    if store::in_use(s).is_some() {
        s.licence.active = false;
        return;
    }
    if commercial(s) {
        s.licence.lost = Some(lost);
        return;
    }
    (s.licence.active, s.licence.entering) = (false, false);
    if s.licence.wished {
        set_mode(s, false);
        s.licence.notice = Some(lost);
    }
}

/// The dialog the licence was taken from was a step on the way to Commercial mode.
fn taken(s: &mut AppState) {
    match s.licence.dialog.take() {
        Some(Dialog::Buy) => accept_rules(s),
        Some(_) => enter(s),
        None => {}
    }
}

fn use_here(s: &mut AppState) {
    let (false, Some(link), Some(licence)) = (s.licence.checking, link(s), &s.licence.licence) else { return };
    let id = licence.id.clone();
    s.licence.checking = true;
    s.licence.said = None;
    std::thread::spawn(move || {
        let outcome = check(&link, true);
        link.post(move |s| {
            s.licence.checking = false;
            answered(s, &id, true, outcome);
        });
    });
}

#[cfg(not(feature = "appstore"))]
fn load(s: &mut AppState) {
    if s.licence.picking || s.licence.checking {
        return;
    }
    let Some(link) = link(s) else { return };
    s.licence.picking = true;
    s.licence.said = None;
    std::thread::spawn(move || {
        let file = rfd::FileDialog::new()
            .set_title(t("licence.pick_title"))
            .add_filter(t("licence.file_kind"), &[mimvox_licence::EXTENSION, "json"])
            .pick_file();
        let Some(file) = file else {
            link.post(|s| s.licence.picking = false);
            return;
        };
        link.post(|s| {
            s.licence.picking = false;
            s.licence.checking = true;
        });
        let result = take_file(&link, file);
        link.post(|s| loaded(s, result));
    });
}

#[cfg(feature = "appstore")]
pub fn open_files(_: &mut AppState, _: &[PathBuf]) {}

/// A double click on a licence file, or one dropped on the app. Other files are not ours.
#[cfg(not(feature = "appstore"))]
pub fn open_files(s: &mut AppState, files: &[PathBuf]) {
    let ours =
        |file: &&PathBuf| file.extension().is_some_and(|end| end.eq_ignore_ascii_case(mimvox_licence::EXTENSION));
    if let Some(file) = files.iter().find(ours).filter(|_| s.licence.available) {
        s.licence.opened = Some(file.clone());
    }
}

/// Waits until the stored licence is read, so that the right dialog shows what came of it.
#[cfg(not(feature = "appstore"))]
fn take_opened(s: &mut AppState) -> bool {
    let l = &s.licence;
    if l.opened.is_none() || l.reading || l.picking || l.checking {
        return false;
    }
    let Some(link) = link(s) else { return false };
    let Some(file) = s.licence.opened.take() else { return false };
    if s.licence.licence.is_none() && !commercial(s) {
        s.licence.dialog = Some(Dialog::Buy);
    }
    let enters = s.licence.licence.is_some() && !commercial(s);
    (s.licence.checking, s.licence.said) = (true, None);
    std::thread::spawn(move || {
        let result = take_file(&link, file);
        link.post(move |s| took_opened(s, result, enters));
    });
    true
}

#[cfg(not(feature = "appstore"))]
fn took_opened(s: &mut AppState, result: Result<(Licence, Outcome), Said>, enters: bool) {
    loaded(s, result);
    if enters && s.licence.said.is_none() {
        enter(s);
    }
    if s.licence.dialog.is_none()
        && let Some(said) = s.licence.said.as_ref().map(Said::get)
    {
        shell::toast(s, Tone::Warning, said);
    }
}

/// The stored licence stays until the server confirms the one in `file`.
#[cfg(not(feature = "appstore"))]
fn take_file(link: &Link, file: PathBuf) -> Result<(Licence, Outcome), Said> {
    use crate::engine::path::FullPath;
    use mimvox_licence::Refused;
    use std::io::Read;
    let file = FullPath::input_file(file).map_err(|refused| {
        eprintln!("mimvox: {refused}");
        Said::new(move || errors::cannot_open(&refused))
    })?;
    let mut text = String::new();
    let read = file.open().and_then(|f| f.take(MAX_FILE).read_to_string(&mut text));
    let opened = read.map_err(|_| Refused::NotALicence);
    let opened = opened.and_then(|_| mimvox_licence::open::<Licence>(&text, &link.keys));
    let licence = opened.map_err(|why| {
        if why == Refused::TooNew { Said::key("licence.too_new") } else { Said::key("licence.bad_file") }
    })?;
    let _one = WORK.lock().unwrap_or_else(|e| e.into_inner());
    let outcome = mimvox_licence::take(&link.store(), &link.keys, &link.server, &text);
    Ok((licence, outcome))
}

#[cfg(not(feature = "appstore"))]
fn loaded(s: &mut AppState, result: Result<(Licence, Outcome), Said>) {
    s.licence.checking = false;
    match result {
        Err(said) => s.licence.said = Some(said),
        Ok((licence, Outcome::Active)) => {
            s.licence.arrived = Some(licence);
            if !commercial(s) || waits(s).is_none() {
                arrive(s);
            }
        }
        Ok((licence, outcome)) if s.licence.licence.as_ref().is_some_and(|l| l.id == licence.id) => {
            answered(s, &licence.id, true, outcome);
        }
        Ok((_, Outcome::Unreachable(why))) => {
            eprintln!("mimvox: the licence was not checked: {why}");
            s.licence.said = Some(Said::key("licence.no_server"));
        }
        Ok(_) => s.licence.said = Some(Said::key("licence.not_accepted")),
    }
}

/// Commercial mode goes on under a new licence; in Personal mode the dialog may go on to the switch.
fn arrive(s: &mut AppState) {
    let Some(licence) = s.licence.arrived.take() else { return };
    let id = licence.id.clone();
    let replaced = s.licence.licence.replace(licence);
    if commercial(s) && replaced.is_some_and(|old| old.id != id) {
        set_mode(s, true);
    }
    answered(s, &id, true, Outcome::Active);
}

fn remove(s: &mut AppState) {
    s.licence.confirm_remove = false;
    if waits(s).is_some() || s.licence.checking {
        return;
    }
    if let Some(Err(e)) = link(s).map(|link| link.store().forget()) {
        shell::toast(s, Tone::Warning, errors::logged(&onboarding::settings_not_saved(&e), e));
        return;
    }
    let goes_on = commercial(s) && store::held(s).is_some();
    store::stands_alone(s);
    if !goes_on || !set_mode(s, true) {
        set_mode(s, false);
    }
    let l = &mut s.licence;
    (l.licence, l.arrived, l.active, l.lost, l.notice, l.said) = (None, None, false, None, None, None);
}

pub fn settle(s: &mut AppState) -> bool {
    store::watch(s);
    if let Some(link) = link(s).filter(|link| s.licence.available && s.licence.read.as_ref() != Some(&link.data)) {
        follow(s, &link);
        std::thread::spawn(move || {
            let stored = stored(&link);
            link.post(|s| started(s, stored));
        });
    }
    #[cfg(not(feature = "appstore"))]
    let opened = take_opened(s);
    #[cfg(feature = "appstore")]
    let opened = false;
    let l = &s.licence;
    let nothing = l.arrived.is_none() && l.lost.is_none() && !l.entering && !store::has_next(s);
    if nothing || waits(s).is_some() {
        return opened;
    }
    arrive(s);
    store::arrive(s);
    if let Some(lost) = s.licence.lost.take() {
        s.licence.active &= store::ends(s);
        store::stands_alone(s);
        let goes_on = usable(s);
        set_mode(s, goes_on);
        s.licence.notice = (!goes_on).then_some(lost);
    }
    if s.licence.entering {
        enter(s);
    }
    true
}

fn follow(s: &mut AppState, link: &Link) {
    let (available, rules_seen, opened) = (s.licence.available, s.licence.rules_seen, s.licence.opened.take());
    let purchase = std::mem::take(&mut s.licence.purchase).in_another_folder();
    s.licence = LicenceState {
        available,
        rules_seen,
        opened,
        config: Some(link.config.clone()),
        keys: link.keys.clone(),
        server: link.server.clone(),
        read: Some(link.data.clone()),
        reading: true,
        purchase,
        ..Default::default()
    };
}

fn stored(link: &Link) -> Stored {
    let _one = WORK.lock().unwrap_or_else(|e| e.into_inner());
    let store = link.store();
    Stored {
        licence: store.licence(&link.keys),
        state: store.receipt_state(&link.keys),
        wanted: store.wants_commercial(),
        bought: store::kept(link),
    }
}

fn started(s: &mut AppState, stored: Stored) {
    s.licence.reading = false;
    s.licence.licence = stored.licence;
    s.licence.active = stored.state == Some(State::Active);
    s.licence.wished = stored.wanted;
    store::read(s, stored.bought);
    if stored.wanted && !store::delays(s, stored.state) {
        restore(s, stored.state);
    }
}

/// Commercial mode comes back at the start, or the app says why it does not. `state`: what the stored receipt says.
fn restore(s: &mut AppState, state: Option<State>) {
    let state = if store::held(s).is_some() { Some(State::Active) } else { state };
    let lost = match state {
        Some(State::Active) => {
            set_mode(s, true);
            ask(s);
            return;
        }
        Some(State::Moved) => Notice::Moved,
        Some(State::Revoked) => Notice::Revoked,
        None => {
            let known = s.licence.licence.is_some();
            s.licence.notice = Some(if known { Notice::Unconfirmed } else { Notice::NoLicence });
            ask(s);
            return;
        }
    };
    set_mode(s, false);
    s.licence.notice = Some(lost);
}

static SWAP: rune::Icon = rune::Icon {
    name: "swap",
    view: 16.0,
    body: concat!(
        r#"<g fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">"#,
        r#"<path d="M2.6 5.4H13M10.4 2.8L13 5.4L10.4 8M13.4 10.6H3M5.6 8L3 10.6L5.6 13.2"/>"#,
        "</g>"
    ),
};

fn names() -> [String; 2] {
    [t("licence.personal"), t("licence.commercial")]
}

fn shown(s: &AppState) -> bool {
    s.licence.available && s.screen != Screen::Onboarding
}

/// How wide [`switch`] is, `None` when there is none. The same in both modes, so switching moves nothing.
pub fn switch_width(s: &AppState, both: bool) -> Option<f32> {
    let [personal, commercial] = names().map(|name| rune::text::measure(&name, &[], ty::LABEL, None).0.ceil());
    let both_w = personal + commercial + 4.0 * 14.0 + 2.0 + 2.0 * 3.0;
    let one_w = personal.max(commercial) + 2.0 * 13.0 + 7.0 + 14.0;
    shown(s).then_some(if both { both_w } else { one_w })
}

pub fn switch(s: &AppState, p: Palette, both: bool) -> Option<El> {
    let width = switch_width(s, both)?;
    let on = commercial(s);
    let names = names();
    let other = usize::from(!on);
    let help = waits(s).unwrap_or_else(|| tf("licence.press", &[("mode", &names[other])]));
    if !both {
        let pill = row()
            .key("licence-switch")
            .role("button")
            .label(tf("licence.mode_is", &[("mode", &names[usize::from(on)])]))
            .size(width, 32.0)
            .gap(7.0)
            .center()
            .radius(16.0)
            .fill(if on { p.lens } else { p.glass })
            .gradient(p.glass_top, p.glass_bottom)
            .border_gradient(1.0, p.rim_top, if on { p.accent.alpha(0.4) } else { p.rim_bottom })
            .shadow(3.0, 10.0, p.shadow_soft);
        return Some(
            glass_edge(p, pill)
                .hover(p.glass_hover)
                .focusable(true)
                .help(help)
                .on_press(move |s: &mut AppState| choose(s, !on))
                .child(text(names[usize::from(on)].clone()).font(ty::LABEL).color(p.text).a11y_hidden())
                .child(icon_el(&SWAP, 14.0, p.text_dim).a11y_hidden()),
        );
    }
    let mut helps = [""; 2];
    helps[other] = &help;
    let strip = segmented_header(p, "licence-switch", &[&names[0], &names[1]], &helps, usize::from(on), |s, i| {
        choose(s, i == 1);
    });
    Some(strip.role("group").label(t("licence.mode")))
}

pub fn banner(s: &AppState, p: Palette) -> Option<El> {
    let notice = s.licence.notice?;
    let said = match notice {
        Notice::Moved => t("licence.moved"),
        Notice::Revoked => t("licence.revoked"),
        Notice::Unconfirmed => t("licence.unconfirmed"),
        Notice::NoLicence => t("licence.file_lost"),
        Notice::Engine => t("licence.engine_refused"),
    };
    let button = match notice {
        Notice::Moved | Notice::Unconfirmed => Some(
            Button::new(t("licence.use_here")).small().key("licence-banner-use").on_press(|s| choose(s, true)).build(p),
        ),
        #[cfg(feature = "appstore")]
        Notice::NoLicence => Some(
            Button::new(t("licence.turn_on")).small().key("licence-banner-on").on_press(|s| choose(s, true)).build(p),
        ),
        #[cfg(not(feature = "appstore"))]
        Notice::NoLicence => Some(
            Button::new(t("licence.load"))
                .small()
                .key("licence-banner-load")
                .disabled(s.licence.picking || s.licence.checking)
                .on_press(load)
                .build(p),
        ),
        Notice::Engine => Some(
            Button::new(t("licence.turn_on"))
                .small()
                .key("licence-banner-again")
                .on_press(|s| {
                    s.licence.notice = None;
                    choose(s, true);
                })
                .build(p),
        ),
        Notice::Revoked => None,
    };
    let row_ = row()
        .key("licence-banner")
        .w_full()
        .px(14.0)
        .py(9.0)
        .gap(12.0)
        .center_y()
        .child(icon_el(&icons::ALERT, 16.0, p.warn))
        .child(text(said).font(ty::LABEL).color(p.text).wrap().grow(1.0).min_w(0.0))
        .children(button)
        .child(icon_button(p, "licence-banner-close", &icons::CLOSE, &t("settings.close"), |s| {
            s.licence.notice = None
        }));
    Some(el().w_full().px(16.0).child(glass_card(p).w_full().child(row_)))
}

fn close(s: &mut AppState) {
    s.licence.dialog = None;
    s.licence.said = None;
    store::closed(s);
}

#[cfg(not(feature = "appstore"))]
fn mark_link(p: Palette) -> Option<El> {
    let how = Button::new(t("licence.mark_how")).icon(&icons::OPEN).key("licence-mark-how");
    let how = how.on_press_tx(|_, tx| {
        let _ = tx.open_url(MARK_PAGE);
    });
    Some(row().child(how.build(p)))
}

/// Its page sells licences too.
#[cfg(feature = "appstore")]
fn mark_link(_: Palette) -> Option<El> {
    None
}

/// The App Store build loads no licence file and names no other shop.
#[cfg(not(feature = "appstore"))]
fn load_button(s: &AppState, p: Palette, key: &str, enabled: bool) -> Option<El> {
    let button = Button::new(t("licence.load")).icon(&icons::FILE).key(key);
    Some(button.disabled(!enabled || s.licence.picking || s.licence.checking).on_press(load).build(p))
}

#[cfg(feature = "appstore")]
fn load_button(_: &AppState, _: Palette, _: &str, _: bool) -> Option<El> {
    None
}

fn use_button(s: &AppState, p: Palette, key: &str, enabled: bool) -> El {
    Button::new(t("licence.use_here"))
        .primary()
        .key(key)
        .disabled(!enabled || s.licence.checking)
        .on_press(use_here)
        .build(p)
}

#[cfg(not(feature = "appstore"))]
fn buy_button(p: Palette, key: &str) -> Option<El> {
    let button = Button::new(t("licence.buy")).primary().icon(&icons::OPEN).key(key);
    Some(
        button
            .on_press_tx(|_, tx| {
                let _ = tx.open_url(PAGE);
            })
            .build(p),
    )
}

#[cfg(feature = "appstore")]
fn buy_button(_: Palette, _: &str) -> Option<El> {
    None
}

/// What the last attempt came to, or that one is under way.
fn progress(s: &AppState, p: Palette) -> Option<El> {
    let shopping = store::shopping(s);
    if s.licence.checking || shopping {
        let said = if shopping { t("licence.shop_waits") } else { t("licence.checking") };
        return Some(kit::notice(&p, Tone::Accent, &said).key("licence-said").role("status"));
    }
    let no_product = || store::no_product(s).filter(|_| s.licence.dialog == Some(Dialog::Buy));
    let said = s.licence.said.as_ref().map(Said::get).or_else(no_product)?;
    Some(kit::notice(&p, Tone::Warning, &said).key("licence-said").role("status"))
}

pub fn shows_sizes(s: &AppState) -> bool {
    let section = s.settings.open && s.settings.fold == Some(settings::Section::Licence);
    matches!(s.licence.dialog, Some(Dialog::Buy | Dialog::NoModel))
        || section && available(s) && s.licence.licence.is_none()
}

/// The models Commercial mode can use, then which of them are here, if that is known.
fn models_said(s: &AppState) -> (String, Vec<String>) {
    let name = |id: &str| setuprun::component(id).map_or_else(|| id.to_owned(), setuprun::Component::label);
    let join = |names: Vec<String>| names.join(&t("common.list_separator"));
    let with = |status| join(allowed_models(s).filter(|id| modules::status(s, id) == status).map(name).collect());
    let known = parts_known(s);
    let all = allowed_models(s).map(|id| {
        let here = known && modules::status(s, id) != modules::Status::Missing;
        if here { name(id) } else { setuprun::with_size(&name(id), setuprun::measured(s, id)) }
    });
    let needed = tf("licence.models", &[("models", &join(all.collect()))]);
    if !known {
        return (needed, Vec::new());
    }
    let (on, off) = (with(modules::Status::On), with(modules::Status::Off));
    let here = [
        (!on.is_empty()).then(|| tf("licence.models_on", &[("models", &on)])),
        (!off.is_empty()).then(|| tf("licence.models_off", &[("models", &off)])),
        (on.is_empty() && off.is_empty()).then(|| t("licence.models_none")),
    ];
    (needed, here.into_iter().flatten().collect())
}

pub fn overlay(s: &AppState, p: Palette) -> Option<El> {
    let dialog = s.licence.dialog?;
    let title = match dialog {
        Dialog::Buy => t("licence.buy_title"),
        Dialog::Move => t("licence.move_title"),
        Dialog::Confirm => t("licence.confirm_title"),
        Dialog::First | Dialog::NoModel => t("licence.first_title"),
        #[cfg(feature = "appstore")]
        Dialog::SignIn => t("licence.sign_in_title"),
    };
    let para = |said: String| text(said).font(ty::BODY).color(p.text_dim).wrap();
    let limits = || {
        col()
            .w_full()
            .gap(8.0)
            .child(settings::point(p, &t("licence.leaves_out")))
            .child(settings::point(p, &t("licence.not_covered")))
    };
    let mark = || {
        let said = text(t("licence.mark_benefit")).font(ty::BODY).color(p.text).wrap();
        col().key("licence-mark").w_full().gap(6.0).child(said).children(mark_link(p))
    };
    let models = || {
        let (needed, here) = models_said(s);
        let here = here.into_iter().map(|said| text(said).font(ty::BODY).color(p.text).wrap());
        col().key("licence-models").w_full().gap(4.0).child(para(needed)).children(here)
    };
    let mut card = dialog_card(p, title, close);
    let cancel = Button::new(t("data.cancel")).key("licence-cancel").on_press(close).build(p);
    let mut buttons = row().w_full().gap(8.0).pt(4.0).justify_end().child(cancel);
    match dialog {
        Dialog::Buy => {
            card = card.child(para(t("licence.buy_text"))).child(mark()).child(models()).child(limits());
            card = card.children(store::other_ways(s, p));
            buttons = buttons.children(load_button(s, p, "licence-load", true)).children(buy_button(p, "licence-buy"));
            buttons = buttons.children(store::buy_button(s, p));
        }
        Dialog::Move => {
            card = card.child(para(t("licence.move_text")));
            buttons = buttons.child(use_button(s, p, "licence-use", true));
        }
        Dialog::Confirm => {
            card = card.child(para(t("licence.confirm_text")));
            buttons = buttons.child(use_button(s, p, "licence-use", true));
        }
        #[cfg(feature = "appstore")]
        Dialog::SignIn => {
            card = card.child(store::sign_in_form(s, p));
            buttons = buttons.child(store::sign_in_button(s, p));
        }
        Dialog::First => {
            card = card.child(limits().child(settings::point(p, &t("licence.mark_note"))));
            buttons = buttons.child(
                Button::new(t("licence.turn_on")).primary().key("licence-turn-on").on_press(accept_rules).build(p),
            );
        }
        Dialog::NoModel => {
            card = card.child(models());
            buttons = buttons.child(
                Button::new(t("setup.modules"))
                    .primary()
                    .key("licence-modules")
                    .on_press_tx(|s, tx: &mut Tx| {
                        close(s);
                        settings::open_modules(s, tx);
                        if let Some(first) = allowed_models(s).next() {
                            tx.scroll_key_to(format!("module-{first}"), 0.0);
                        }
                    })
                    .build(p),
            );
        }
    }
    Some(dialog_layer(card.children(progress(s, p)).child(buttons)))
}

fn dialog_card(p: Palette, title: String, close: impl Fn(&mut AppState) + 'static) -> El {
    col()
        .key("licence-dialog")
        .role("dialog")
        .label(title.clone())
        .w(560.0)
        .padding(22.0)
        .gap(12.0)
        .radius(radius::PANEL)
        .fill(rune::oklcha(0.21, 0.03, 255.0, 1.0))
        .border_gradient(1.0, p.rim_top, p.rim_bottom)
        .shadow(18.0, 50.0, p.shadow)
        .modal(true, close)
        .child(text(title).font(ty::TITLE).color(p.text))
}

fn dialog_layer(card: El) -> El {
    el().key("licence-layer")
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
        .center()
        .fill(Color::BLACK.alpha(0.55))
        .child(card)
}

pub fn origin_overlay(s: &AppState, p: Palette) -> Option<El> {
    let name = voices::voice_name(s, &s.licence.origin.as_ref()?.voice)?;
    let cancel = |s: &mut AppState| s.licence.origin = None;
    let answer = |label: String, key: &str, designed: bool| {
        Button::new(label).key(key).on_press(move |s| answer_origin(s, designed)).build(p)
    };
    let buttons = row()
        .w_full()
        .gap(8.0)
        .pt(4.0)
        .justify_end()
        .child(Button::new(t("data.cancel")).ghost().key("licence-origin-cancel").on_press(cancel).build(p))
        .child(answer(t("licence.origin_yes"), "licence-origin-yes", true))
        .child(answer(t("licence.origin_no"), "licence-origin-no", false));
    let card = dialog_card(p, t("licence.origin_title"), cancel)
        .child(text(name.to_owned()).key("licence-origin-name").font(ty::LABEL).color(p.text).truncate())
        .child(text(t("licence.origin_text")).font(ty::BODY).color(p.text_dim).wrap())
        .child(buttons);
    Some(dialog_layer(card))
}

pub fn summary(s: &AppState) -> String {
    if let Some(said) = store::summary(s) {
        return said;
    }
    match &s.licence.licence {
        None => t("licence.none"),
        Some(l) => format!("{} · {}", mimvox_licence::label(l.number), state_name(s)),
    }
}

fn state_name(s: &AppState) -> String {
    if s.licence.active { t("licence.active") } else { t("licence.inactive") }
}

pub fn section(s: &AppState, p: Palette) -> El {
    let busy = waits(s);
    let free = busy.is_none();
    let mut body = col().key("licence-section").w_full().gap(12.0).px(6.0).pb(6.0);
    let caption = |said: String| text(said).font(ty::CAPTION).color(p.text_dim).wrap();
    if let Some(why) = &busy {
        body = body.child(kit::notice(&p, Tone::Neutral, why));
    }
    if let Some(next) = &s.licence.arrived {
        let said = tf("licence.next", &[("number", &mimvox_licence::label(next.number))]);
        body = body.child(kit::notice(&p, Tone::Accent, &said).key("licence-next").role("status"));
    }
    if let Some(bought) = store::section(s, p) {
        return body.child(bought);
    }
    let Some(l) = &s.licence.licence else {
        let (needed, here) = models_said(s);
        let said = [t("licence.buy_text"), needed].into_iter().chain(here);
        return body.children(said.map(caption)).children(progress(s, p)).child(
            row()
                .gap(8.0)
                .children(load_button(s, p, "licence-section-load", free))
                .children(buy_button(p, "licence-section-buy"))
                .children(store::section_buttons(s, p)),
        );
    };
    let fact = |name: String, value: El| {
        row()
            .w_full()
            .gap(12.0)
            .child(text(name).font(ty::LABEL).color(p.text_dim).wrap().w(150.0))
            .child(value.grow(1.0).min_w(0.0))
    };
    let said = |value: String| text(value).font(ty::LABEL).color(p.text).wrap();
    let tone = if s.licence.active { Tone::Success } else { Tone::Neutral };
    let state = row().gap(8.0).center_y().child(status_dot(p, tone, false)).child(said(state_name(s)).min_w(0.0));
    body = body
        .child(
            col()
                .key("licence-facts")
                .w_full()
                .gap(8.0)
                .child(fact(t("licence.number"), said(mimvox_licence::label(l.number))))
                .child(fact(t("licence.name"), said(l.name.clone())))
                .child(fact(t("licence.issued"), said(l.issued.clone())))
                .child(fact(t("licence.state"), state)),
        )
        .child(caption(t("licence.mark_note")))
        .children(progress(s, p));
    let mut buttons = row().key("licence-actions").w_full().gap(8.0).center_y().instant_changes();
    if s.licence.confirm_remove {
        buttons = buttons
            .child(text(t("licence.remove_ask")).font(ty::CAPTION).color(p.text_dim).wrap().grow(1.0).min_w(0.0))
            .child(
                Button::new(t("modules.keep"))
                    .key("licence-keep")
                    .on_press(|s| s.licence.confirm_remove = false)
                    .build(p),
            )
            .child(
                Button::new(t("modules.remove"))
                    .danger()
                    .icon(&icons::TRASH)
                    .key("licence-remove-yes")
                    .disabled(!free || s.licence.checking)
                    .on_press(remove)
                    .build(p),
            );
        return body.child(buttons);
    }
    buttons = buttons
        .children((!s.licence.active).then(|| use_button(s, p, "licence-section-use", free)))
        .children(load_button(s, p, "licence-section-load", free))
        .child(
            Button::new(t("licence.remove"))
                .icon(&icons::TRASH)
                .key("licence-remove")
                .disabled(!free || s.licence.checking)
                .on_press(|s| s.licence.confirm_remove = true)
                .build(p),
        );
    body.child(buttons)
}

pub fn reset(s: &mut AppState) {
    s.licence.confirm_remove = false;
    s.licence.said = None;
}

pub(super) fn demo(s: &mut AppState, active: bool, commercial: bool) {
    let all = super::setuprun::COMPONENTS.iter().map(|c| c.id.to_owned()).collect();
    s.shell.components = Some(all);
    let l = &mut s.licence;
    (l.available, l.active, l.commercial) = (true, active, commercial);
    l.licence = Some(Licence {
        v: 1,
        id: "demo".into(),
        number: 427193,
        name: "Test Buyer".into(),
        issued: "2026-12-16".into(),
    });
}

/// A build that can sell a licence, without one.
#[cfg(not(feature = "appstore"))]
pub(super) fn demo_none(s: &mut AppState) {
    demo(s, false, false);
    s.licence.licence = None;
}

#[cfg(all(test, not(feature = "appstore")))]
pub(super) fn no_key(s: &mut AppState) {
    s.licence.available = false;
}

fn scene_switch(s: &mut AppState) {
    super::speak::scene_models(s);
    demo(s, true, true);
}

fn scene_switch_personal(s: &mut AppState) {
    super::speak::scene_models(s);
    demo(s, true, false);
}

fn scene_greyed_models(s: &mut AppState) {
    super::speak::scene_model_menu(s);
    super::speak::set_language(s, "uk");
    demo(s, true, true);
    s.speak.model = "omnivoice".into();
}

fn scene_greyed_design(s: &mut AppState) {
    super::design::scene_omnivoice(s);
    demo(s, true, true);
}

fn scene_greyed_design_only(s: &mut AppState) {
    scene_greyed_design(s);
    s.shell.speech_models.retain(|m| m.id != "voxcpm");
    s.shell.components = Some(vec!["speech".into(), "omnivoice".into(), "zonos".into()]);
}

fn scene_greyed_modules(s: &mut AppState) {
    settings::scene_modules(s);
    demo(s, true, true);
}

fn scene_dialog(s: &mut AppState, dialog: Dialog) {
    super::speak::scene_models(s);
    demo(s, dialog != Dialog::Move, false);
    s.licence.dialog = Some(dialog);
}

/// Setup measured these sizes on 2026-12-16.
fn demo_models(s: &mut AppState, installed: &[&str]) {
    let parts = ["speech", "omnivoice"].iter().chain(installed).map(|id| (*id).to_owned()).collect();
    s.shell.components = Some(parts);
    s.shell.speech_models.retain(|m| m.id == "omnivoice" || installed.contains(&m.id.as_str()));
    let gb = [("voxcpm", 5.963), ("chatterbox", 3.84), ("zonos", 2.648), ("dots", 5.553), ("qwen", 8.85)];
    s.setup.sizes = gb.map(|(id, gb)| (id.to_owned(), gb)).into();
}

fn scene_dialog_buy(s: &mut AppState) {
    scene_dialog(s, Dialog::Buy);
    s.licence.licence = None;
    demo_models(s, &[]);
}

fn scene_dialog_buy_one(s: &mut AppState) {
    scene_dialog_buy(s);
    demo_models(s, &["chatterbox"]);
}

fn scene_dialog_move(s: &mut AppState) {
    scene_dialog(s, Dialog::Move);
}

fn scene_dialog_no_server(s: &mut AppState) {
    scene_dialog(s, Dialog::Move);
    s.licence.said = Some(Said::key("licence.no_server"));
}

fn scene_dialog_first(s: &mut AppState) {
    scene_dialog(s, Dialog::First);
}

fn scene_dialog_no_model(s: &mut AppState) {
    scene_dialog(s, Dialog::NoModel);
    demo_models(s, &[]);
}

fn scene_settings(s: &mut AppState) {
    settings::scene_licence(s);
    demo(s, true, true);
}

fn scene_settings_inactive(s: &mut AppState) {
    settings::scene_licence(s);
    demo(s, false, false);
    s.licence.said = Some(Said::key("licence.bad_file"));
}

fn scene_settings_none(s: &mut AppState) {
    settings::scene_licence(s);
    s.licence.available = true;
    demo_models(s, &[]);
}

fn scene_settings_next(s: &mut AppState) {
    scene_settings(s);
    s.book.start_req = Some(1);
    let shown = s.licence.licence.clone();
    s.licence.arrived = shown.map(|l| Licence { number: 531_206, ..l });
}

fn scene_unconfirmed(s: &mut AppState) {
    scene_moved(s);
    s.licence.notice = Some(Notice::Unconfirmed);
}

fn scene_file_lost(s: &mut AppState) {
    scene_moved(s);
    s.licence.licence = None;
    s.licence.notice = Some(Notice::NoLicence);
}

fn scene_settings_remove(s: &mut AppState) {
    scene_settings(s);
    s.licence.confirm_remove = true;
}

fn scene_moved(s: &mut AppState) {
    super::speak::scene_models(s);
    demo(s, false, false);
    s.licence.notice = Some(Notice::Moved);
}

fn grey_voices(s: &mut AppState, ids: &[&str]) {
    for v in &mut s.shell.voices {
        v.not_commercial = ids.contains(&v.id.as_str());
    }
}

fn scene_greyed_voices(s: &mut AppState) {
    voices::scene_book_voices_menu(s);
    demo(s, true, true);
    grey_voices(s, &["narrator", "martin-eden-narrator"]);
}

fn scene_greyed_voices_screen(s: &mut AppState) {
    voices::scene_book_voices(s);
    demo(s, true, true);
    grey_voices(s, &["narrator", "martin-eden-narrator"]);
}

fn scene_greyed_takes(s: &mut AppState) {
    super::design::scene_takes_of_both_modes(s);
    demo(s, true, true);
}

fn scene_greyed_history(s: &mut AppState) {
    super::speak::scene_history(s);
    demo(s, true, true);
    for (i, take) in s.speak.takes.iter_mut().enumerate() {
        take.personal = i != 1;
    }
}

fn scene_greyed_books(s: &mut AppState) {
    book::scene_paused(s);
    super::speak::demo_models(s);
    demo(s, true, true);
    s.book.recent[1].licence = label(s);
}

fn scene_commercial_book(s: &mut AppState) {
    book::scene_paused(s);
    super::speak::demo_models(s);
    demo(s, true, false);
    let licence = Some(mimvox_licence::label(427193));
    s.book.recent[0].licence = licence.clone();
    if let Some(b) = &mut s.book.project {
        b.licence = licence;
    }
}

fn scene_origin_question(s: &mut AppState) {
    super::speak::scene_typed(s);
    demo(s, true, true);
    s.shell.voices[0].origin_unknown = true;
    asks_origin_of_active(s);
}

fn scene_choose_voice(s: &mut AppState) {
    super::speak::scene_typed(s);
    demo(s, true, true);
    s.shell.voices[0].not_commercial = true;
}

fn scene_dialog_confirm(s: &mut AppState) {
    scene_dialog(s, Dialog::Confirm);
}

fn scene_engine_refused(s: &mut AppState) {
    super::speak::scene_models(s);
    demo(s, true, false);
    s.licence.notice = Some(Notice::Engine);
}

pub fn scenes() -> &'static [super::Scene] {
    &[
        ("licence-greyed-voices", scene_greyed_voices),
        ("licence-greyed-voices-screen", scene_greyed_voices_screen),
        ("licence-greyed-takes", scene_greyed_takes),
        ("licence-greyed-history", scene_greyed_history),
        ("licence-greyed-books", scene_greyed_books),
        ("licence-commercial-book", scene_commercial_book),
        ("licence-origin-question", scene_origin_question),
        ("licence-choose-voice", scene_choose_voice),
        ("licence-dialog-confirm", scene_dialog_confirm),
        ("licence-engine-refused", scene_engine_refused),
        ("licence-switch", scene_switch),
        ("licence-switch-personal", scene_switch_personal),
        ("licence-greyed-models", scene_greyed_models),
        ("licence-greyed-design", scene_greyed_design),
        ("licence-greyed-design-only", scene_greyed_design_only),
        ("licence-greyed-modules", scene_greyed_modules),
        ("licence-dialog-buy", scene_dialog_buy),
        ("licence-dialog-buy-one", scene_dialog_buy_one),
        ("licence-dialog-move", scene_dialog_move),
        ("licence-dialog-no-server", scene_dialog_no_server),
        ("licence-dialog-first", scene_dialog_first),
        ("licence-dialog-no-model", scene_dialog_no_model),
        ("licence-settings", scene_settings),
        ("licence-settings-inactive", scene_settings_inactive),
        ("licence-settings-none", scene_settings_none),
        ("licence-settings-remove", scene_settings_remove),
        ("licence-settings-next", scene_settings_next),
        ("licence-moved", scene_moved),
        ("licence-unconfirmed", scene_unconfirmed),
        ("licence-file-lost", scene_file_lost),
    ]
}

/// These test the licence file and the shop link, which the App Store build does not have.
#[cfg(all(test, not(feature = "appstore")))]
mod tests {
    use super::*;
    use crate::engine::path::FullPath;
    use mimvox_licence::{Receipt, SigningKey, seal};
    use std::io::Read;

    const ID: &str = "lic-1";
    const ON: Mode = Mode::Commercial { number: 427193 };

    fn state() -> AppState {
        let mut s = AppState::default();
        super::super::speak::scene_models(&mut s);
        s.shell.components = Some(super::super::setuprun::COMPONENTS.iter().map(|c| c.id.to_owned()).collect());
        s.licence.available = true;
        s
    }

    fn with_licence(active: bool) -> AppState {
        let mut s = state();
        s.licence.licence = Some(Licence {
            v: 1,
            id: ID.into(),
            number: 427193,
            name: "Test Buyer".into(),
            issued: "2026-12-16".into(),
        });
        s.licence.active = active;
        s
    }

    fn commercial() -> AppState {
        let mut s = with_licence(true);
        s.licence.rules_seen = true;
        choose(&mut s, true);
        assert_eq!(mode(&s), ON);
        s
    }

    #[test]
    fn no_key_means_no_switch() {
        let p = Palette::new();
        let mut s = commercial();
        assert!(switch(&s, p, false).is_some() && switch(&s, p, true).is_some());
        s.screen = Screen::Onboarding;
        assert!(switch(&s, p, false).is_none(), "the start screen has no switch");
        s.screen = Screen::Speak;
        s.licence.available = false;
        assert!(switch(&s, p, false).is_none() && switch(&s, p, true).is_none());
        assert_eq!(mode(&s), Mode::Personal);
        assert_eq!(AppState::default().licence.available, mimvox_licence::available());
    }

    #[test]
    fn without_a_licence_the_switch_opens_the_dialog() {
        let mut s = state();
        choose(&mut s, true);
        assert_eq!((s.licence.dialog, mode(&s)), (Some(Dialog::Buy), Mode::Personal));
        let mut s = with_licence(false);
        choose(&mut s, true);
        assert_eq!((s.licence.dialog, mode(&s)), (Some(Dialog::Move), Mode::Personal));
    }

    #[test]
    fn the_rules_are_shown_the_first_time_only() {
        let mut s = with_licence(true);
        choose(&mut s, true);
        assert_eq!((s.licence.dialog, mode(&s)), (Some(Dialog::First), Mode::Personal));
        accept_rules(&mut s);
        assert_eq!((s.licence.dialog, mode(&s)), (None, ON));
        choose(&mut s, false);
        assert_eq!((s.licence.dialog, mode(&s)), (None, Mode::Personal), "going back never asks");
        choose(&mut s, true);
        assert_eq!((s.licence.dialog, mode(&s)), (None, ON));
    }

    #[test]
    fn the_mode_is_kept_on_disk() {
        let dir = std::env::temp_dir().join(format!("mimvox-licence-mode-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let mut s = with_licence(true);
        s.shell.data_dir = FullPath::full(dir.join("data")).unwrap();
        s.licence.config = Some(dir.join("config"));
        s.licence.rules_seen = true;
        choose(&mut s, true);
        assert!(link(&s).unwrap().store().wants_commercial());
        choose(&mut s, false);
        assert!(!link(&s).unwrap().store().wants_commercial());
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn switching_waits_for_a_running_book() {
        for on in [false, true] {
            let mut s = commercial();
            s.licence.commercial = on;
            let before = mode(&s);
            s.book.start_req = Some(1);
            choose(&mut s, !on);
            assert_eq!((mode(&s), s.licence.dialog), (before, None));
            assert!(s.shell.toasts.iter().any(|shown| shown.text == t("modules.busy_book")));
            s.book.start_req = None;
            choose(&mut s, !on);
            assert_ne!(mode(&s), before);
        }
    }

    #[test]
    fn a_stopped_engine_does_not_block_the_switch() {
        let mut s = commercial();
        s.shell.set_engine(EngineStatus::Stopped { code: None, detail: Said::default() });
        choose(&mut s, false);
        assert_eq!(mode(&s), Mode::Personal);
    }

    #[test]
    fn only_omnivoice_installed_explains_instead_of_switching() {
        let mut s = with_licence(true);
        s.licence.rules_seen = true;
        s.shell.components = Some(vec!["speech".into(), "omnivoice".into(), "ukrainian".into()]);
        choose(&mut s, true);
        assert_eq!((s.licence.dialog, mode(&s)), (Some(Dialog::NoModel), Mode::Personal));
        s.shell.components = Some(vec!["speech".into(), "omnivoice".into(), "zonos".into()]);
        choose(&mut s, true);
        assert_eq!(mode(&s), ON);
    }

    fn texts(rt: &rune::runtime::Runtime<AppState>) -> Vec<(String, [f32; 4])> {
        rt.elements().into_iter().filter_map(|e| Some((e.text?, e.rect))).collect()
    }

    fn place(rt: &rune::runtime::Runtime<AppState>, key: &str) -> [f32; 4] {
        rt.elements().iter().find(|e| e.key.as_deref() == Some(key)).unwrap_or_else(|| panic!("no {key}")).rect
    }

    const NEEDED: &str = "Voice models you may use commercially: ";
    const NONE_YET: &str = "None of them is installed here yet. They are free, in Settings → Modules.";

    /// Where a licence is sold or a model is missing, and the button that follows the text.
    const SOLD: [(Scene, &str); 3] = [
        (scene_dialog_buy, "licence-buy"),
        (scene_dialog_no_model, "licence-modules"),
        (scene_settings_none, "licence-section-buy"),
    ];

    fn models_said(scene: Scene, button: &str, change: impl Fn(&mut AppState)) -> Vec<String> {
        let mut s = AppState::default();
        scene(&mut s);
        change(&mut s);
        let rt = window(s, 1040.0);
        let all = texts(&rt);
        let at = all.iter().position(|(said, _)| said.starts_with(NEEDED)).expect("the models are named");
        assert!(all[at].1[1] < place(&rt, button)[1], "before the button");
        let after = |said: &String| {
            [NONE_YET, "Installed and ready: ", "Turned off in Settings"].iter().any(|start| said.starts_with(start))
        };
        let status = all.iter().map(|(said, _)| said).filter(|said| after(said)).cloned();
        [all[at].0.trim_start_matches(NEEDED).to_owned()].into_iter().chain(status).collect()
    }

    #[test]
    fn the_models_of_commercial_mode_are_named_before_buying() {
        let all = "VoxCPM2 · 6.0 GB, Chatterbox · 3.8 GB, ZONOS3-Mini · 2.6 GB, dots.tts · 5.6 GB, Qwen3-TTS · 8.9 GB.";
        for (scene, button) in SOLD {
            assert_eq!(models_said(scene, button, |_| ()), [all, NONE_YET]);
            let one = |s: &mut AppState| demo_models(s, &["chatterbox"]);
            assert_eq!(
                models_said(scene, button, one),
                [
                    "VoxCPM2 · 6.0 GB, Chatterbox, ZONOS3-Mini · 2.6 GB, dots.tts · 5.6 GB, Qwen3-TTS · 8.9 GB.",
                    "Installed and ready: Chatterbox."
                ],
                "what an installed one takes on the drive is not a download"
            );
            let off = |s: &mut AppState| {
                demo_models(s, &["zonos", "chatterbox"]);
                s.shell.components = Some(vec!["speech".into(), "omnivoice".into(), "zonos".into()]);
                s.shell.components_off = vec!["chatterbox".into()];
            };
            let said = models_said(scene, button, off);
            assert_eq!(
                said[1..],
                ["Installed and ready: ZONOS3-Mini.", "Turned off in Settings → Modules: Chatterbox."]
            );
        }
    }

    #[test]
    fn what_is_not_known_yet_is_not_said() {
        for (scene, button) in SOLD {
            let starting = models_said(scene, button, |s| s.shell.components = None);
            assert_eq!(starting.len(), 1, "nothing about this computer: {starting:?}");
            let unmeasured = models_said(scene, button, |s| s.setup.sizes.clear());
            assert_eq!(unmeasured, ["VoxCPM2, Chatterbox, ZONOS3-Mini, dots.tts, Qwen3-TTS.", NONE_YET]);
        }
    }

    #[test]
    fn an_old_list_of_modules_is_not_the_present_state() {
        let hello = |on: &[&str], off: &[&str]| {
            let ids = |ids: &[&str]| ids.iter().map(|id| (*id).to_owned()).collect();
            let components = [vec!["speech".to_owned(), "omnivoice".to_owned()], ids(on)].concat();
            EngineMsg::Ready(Box::new(Hello { components, components_off: ids(off), ..Default::default() }))
        };
        let all = "VoxCPM2 · 6.0 GB, Chatterbox · 3.8 GB, ZONOS3-Mini · 2.6 GB, dots.tts · 5.6 GB, Qwen3-TTS · 8.9 GB.";
        type Parts = &'static [&'static str];
        let changes: [(&str, Parts, (Parts, Parts), &str); 3] = [
            ("install", &[], (&["chatterbox"], &[]), "Installed and ready: Chatterbox."),
            ("removal", &["chatterbox"], (&[], &[]), NONE_YET),
            ("turn-off", &["chatterbox"], (&[], &["chatterbox"]), "Turned off in Settings → Modules: Chatterbox."),
        ];
        for (scene, button) in SOLD {
            for (what, before, (on, off), then) in changes {
                let went: [fn(&mut AppState); 3] = [shell::restart_engine, shell::stop_engine, |s| {
                    s.shell.set_engine(EngineStatus::Unavailable { reason: String::new() })
                }];
                for (i, gone) in went.into_iter().enumerate() {
                    let said = models_said(scene, button, |s| {
                        demo_models(s, before);
                        gone(s);
                    });
                    assert_eq!(said, [all], "{what} {i}");
                }
                let said = models_said(scene, button, |s| {
                    demo_models(s, before);
                    shell::restart_engine(s);
                    shell::engine_says(s, &hello(on, off));
                });
                assert_eq!(said[1..], [then], "{what}");
            }
        }
    }

    #[test]
    fn without_an_engine_nobody_is_told_that_a_model_is_missing() {
        let stopped = EngineStatus::Stopped { code: Some(1), detail: Said::default() };
        let missing = EngineStatus::Unavailable { reason: shell::NOT_INSTALLED.into() };
        let only_omnivoice = Some(vec!["speech".to_owned(), "omnivoice".to_owned()]);
        for (engine, why) in [(stopped, "voices.engine_not_running"), (missing, "engine.not_installed")] {
            for list in [None, only_omnivoice.clone()] {
                let mut s = with_licence(true);
                s.licence.rules_seen = true;
                s.shell.components = list;
                s.shell.set_engine(engine.clone());
                choose(&mut s, true);
                assert_eq!((s.licence.dialog, mode(&s)), (None, Mode::Personal), "{why}");
                let said: Vec<_> = s.shell.toasts.iter().map(|shown| shown.text.clone()).collect();
                assert_eq!(said, [t(why)]);
                choose(&mut s, true);
                assert_eq!(s.shell.toasts.len(), 1, "said once");
            }
        }
    }

    #[test]
    fn the_models_offered_are_the_ones_the_api_names() {
        let mut offered: Vec<_> = allowed_models(&AppState::default()).collect();
        let mut named = mimvox_api::commercial_voice_models();
        offered.sort();
        named.sort();
        assert_eq!(offered, named);
    }

    #[test]
    fn a_model_the_engine_leaves_out_is_not_offered() {
        for (scene, button) in SOLD {
            let said = models_said(scene, button, |s| s.shell.blocked = vec!["dots".into()]);
            assert_eq!(said[0], "VoxCPM2 · 6.0 GB, Chatterbox · 3.8 GB, ZONOS3-Mini · 2.6 GB, Qwen3-TTS · 8.9 GB.");
        }
        let mut s = with_licence(true);
        s.licence.rules_seen = true;
        s.shell.components = Some(vec!["speech".into(), "omnivoice".into(), "dots".into()]);
        s.shell.blocked = vec!["dots".into()];
        choose(&mut s, true);
        assert_eq!(s.licence.dialog, Some(Dialog::NoModel));
    }

    #[test]
    fn the_sizes_are_measured_where_a_licence_is_sold() {
        for (scene, _) in SOLD {
            let mut s = AppState::default();
            scene(&mut s);
            assert!(shows_sizes(&s));
        }
        let mut s = AppState::default();
        scene_settings(&mut s);
        assert!(!shows_sizes(&s) && !shows_sizes(&AppState::default()));
    }

    #[test]
    fn the_missing_model_is_one_press_away() {
        let mut s = AppState::default();
        scene_dialog_no_model(&mut s);
        let mut rt = window(s, 1040.0);
        rt.click("licence-modules");
        settle_frames(&mut rt);
        assert_eq!(rt.state.settings.fold, Some(settings::Section::Modules));
        let (list, install) = (place(&rt, "settings-list"), place(&rt, "module-install-voxcpm"));
        assert!(install[1] >= list[1] && install[1] + install[3] <= list[1] + list[3], "{install:?} in {list:?}");
        let omnivoice = place(&rt, "module-omnivoice");
        assert!(omnivoice[1] + omnivoice[3] <= list[1] + 12.0, "the list begins at the models that can be used");
    }

    #[test]
    fn the_buy_button_is_in_the_smallest_window_in_every_language() {
        let _heavy = super::super::CPU_HEAVY.read().unwrap_or_else(|e| e.into_inner());
        for lang in crate::i18n::Lang::ALL {
            crate::i18n::set_for_thread(lang);
            let mut s = AppState::default();
            scene_dialog_buy(&mut s);
            s.licence.said = Some(Said::key("licence.no_server"));
            let rt = window(s, 1040.0);
            let (card, buy) = (place(&rt, "licence-dialog"), place(&rt, "licence-buy"));
            assert!(card[1] >= 0.0 && card[1] + card[3] <= 620.0, "{} {card:?}", lang.code());
            assert!(buy[1] + buy[3] <= 620.0, "{} {buy:?}", lang.code());
        }
    }

    #[test]
    fn moved_is_applied_after_the_book_ends() {
        for (outcome, notice) in [(Outcome::Moved, Notice::Moved), (Outcome::Revoked, Notice::Revoked)] {
            let mut s = commercial();
            s.book.start_req = Some(1);
            answered(&mut s, ID, false, outcome);
            settle(&mut s);
            assert_eq!((mode(&s), &s.licence.notice), (ON, &None));
            s.book.start_req = None;
            assert!(settle(&mut s));
            assert_eq!((mode(&s), &s.licence.notice), (Mode::Personal, &Some(notice)));
            assert!(!s.licence.active && !s.licence.commercial);
            assert!(!settle(&mut s), "applied once");
        }
    }

    #[test]
    fn unreachable_changes_nothing() {
        for outcome in [Outcome::Unreachable("no network".into()), Outcome::NotAccepted] {
            let mut s = commercial();
            answered(&mut s, ID, false, outcome);
            assert!(!settle(&mut s));
            assert_eq!((mode(&s), &s.licence.notice), (ON, &None));
            assert!(s.licence.said.is_none() && s.shell.toasts.is_empty());
        }
    }

    #[test]
    fn an_answer_about_a_replaced_licence_is_dropped() {
        let mut s = commercial();
        answered(&mut s, "lic-0", false, Outcome::Moved);
        assert!(!settle(&mut s));
        assert_eq!(mode(&s), ON);
    }

    #[test]
    fn taking_the_licence_goes_on_to_the_switch() {
        let mut s = with_licence(false);
        choose(&mut s, true);
        answered(&mut s, ID, true, Outcome::Unreachable("no network".into()));
        assert_eq!(s.licence.dialog, Some(Dialog::Move));
        assert_eq!(s.licence.said, Some(Said::key("licence.no_server")));
        answered(&mut s, ID, true, Outcome::Active);
        assert_eq!((s.licence.dialog, s.licence.active), (Some(Dialog::First), true));
        accept_rules(&mut s);
        assert_eq!(mode(&s), ON);
    }

    #[test]
    fn taking_it_with_the_dialog_closed_does_not_switch() {
        let mut s = with_licence(false);
        s.licence.rules_seen = true;
        answered(&mut s, ID, true, Outcome::Active);
        assert_eq!((s.licence.active, s.licence.dialog, mode(&s)), (true, None, Mode::Personal));
    }

    #[test]
    fn only_the_non_commercial_parts_are_greyed() {
        let (personal, s) = (state(), commercial());
        for (id, why) in [("omnivoice", "licence.why_model"), ("holos", "licence.why_stress")] {
            assert_eq!(personal_only(&s, Item::Model(id)), Some(crate::i18n::t(why)), "{id}");
            assert_eq!(personal_only(&personal, Item::Model(id)), None, "{id}");
        }
        for id in ["auto", "voxcpm", "chatterbox", "zonos", "dots", "qwen"] {
            assert_eq!(personal_only(&s, Item::Model(id)), None, "{id}");
        }
        for c in super::super::setuprun::COMPONENTS {
            let greyed = matches!(c.id, "omnivoice" | "ukrainian");
            assert_eq!(personal_only(&s, Item::Module(c.id)).is_some(), greyed, "{}", c.id);
            assert_eq!(personal_only(&personal, Item::Module(c.id)), None, "{}", c.id);
        }
    }

    #[test]
    fn a_saved_omnivoice_choice_reads_as_auto_and_comes_back() {
        use super::super::{book, design, redub, speak};
        let mut s = commercial();
        choose(&mut s, false);
        s.speak.model = "omnivoice".into();
        s.speak.exact_stress = true;
        speak::set_language(&mut s, "uk");
        let seen = |s: &mut AppState| {
            s.screen = Screen::Speak;
            s.book.shown = false;
            let speak = speak::model(s);
            let exact = (speak::exact_ukrainian(s), speak::exact_stress(s), book::preset(s, book::Job::Speak));
            s.book.shown = true;
            let book = speak::model(s);
            let edit = speak::model_for(s, &redub::speech_language(s).expect("Edit speaks a language"));
            let design = design::model(s).map(|m| m.id.clone()).unwrap_or_default();
            ([speak, book, edit, design], exact)
        };
        let before = seen(&mut s);
        assert_eq!(before.0, ["omnivoice"; 4]);
        assert!(before.1.0 && before.1.1 && before.1.2.contains("holos"), "{before:?}");
        choose(&mut s, true);
        let there = seen(&mut s);
        assert_eq!(there.0, ["auto", "auto", "auto", "voxcpm"]);
        assert!(!there.1.0 && !there.1.1 && !there.1.2.contains("holos"), "{there:?}");
        assert_eq!((s.speak.model.as_str(), s.speak.exact_stress), ("omnivoice", true));
        choose(&mut s, false);
        assert_eq!(seen(&mut s), before);
    }

    fn window(s: AppState, width: f32) -> rune::runtime::Runtime<AppState> {
        sized(s, (width, 620.0))
    }

    fn sized(s: AppState, size: (f32, f32)) -> rune::runtime::Runtime<AppState> {
        let text = rune::text::TextSystem::new(&[crate::NOTO_REGULAR, crate::NOTO_BOLD], ("Noto Sans", "Noto Sans"));
        let env = rune::runtime::Env::new(true, 1.0);
        let mut rt = rune::runtime::Runtime::with_text(s, super::super::view, size, env, text);
        rt.frame(0.0);
        settle_frames(&mut rt);
        rt
    }

    fn settle_frames(rt: &mut rune::runtime::Runtime<AppState>) {
        for _ in 0..40 {
            if !rt.frame(0.1) {
                break;
            }
        }
    }

    fn key(rt: &mut rune::runtime::Runtime<AppState>, key: rune::Key) {
        rt.key(rune::KeyEvent { key, mods: Default::default() });
        settle_frames(rt);
    }

    /// The paths Tab goes through, from the first one until it comes round.
    fn tab_stops(rt: &mut rune::runtime::Runtime<AppState>) -> Vec<String> {
        let mut seen = Vec::new();
        for _ in 0..80 {
            key(rt, rune::Key::Tab);
            let now = rt.elements().into_iter().find(|e| e.focused).map(|e| e.path);
            match now {
                Some(path) if !seen.contains(&path) => seen.push(path),
                _ => break,
            }
        }
        seen
    }

    #[test]
    fn the_switch_names_both_modes_in_the_smallest_window() {
        let _alone = super::super::CPU_HEAVY.write().unwrap_or_else(|e| e.into_inner());
        let mut wrong = Vec::new();
        for lang in crate::i18n::Lang::ALL {
            crate::i18n::set_for_thread(lang);
            rune::text::set_language(Some(lang.code()));
            for (on, long_name, buttons) in [
                (false, false, false),
                (true, false, false),
                (true, true, false),
                (true, false, true),
                (true, true, true),
            ] {
                let mut s = state();
                demo(&mut s, true, on);
                if long_name {
                    s.shell.voices[0].name = "Wilhelmina from the recordings of 2019".into();
                }
                s.shell.caption_preview = buttons.then(rune::CaptionView::default);
                let rt = window(s, 1040.0);
                let all = rt.elements();
                let case = format!("{} on={on} long={long_name} buttons={buttons}", lang.code());
                for name in [t("licence.personal"), t("licence.commercial")] {
                    let shown = all
                        .iter()
                        .any(|e| e.path.contains("licence-switch") && e.text.as_deref() == Some(&name) && !e.text_cut);
                    if !shown {
                        wrong.push(format!("{case}: no {name}"));
                    }
                }
                let rect = |key: &str| {
                    all.iter().find(|e| e.key.as_deref() == Some(key)).map(|e| [e.rect[0], e.rect[0] + e.rect[2]])
                };
                let (brand, tabs, right) = (rect("brand").unwrap(), rect("tabs").unwrap(), rect("right").unwrap());
                let end = 1040.0 - if buttons { 3.0 * super::super::caption::CELL + 14.0 } else { 12.0 };
                let (gap_l, gap_r, over) = (tabs[0] - brand[1], right[0] - tabs[1], right[1] - end);
                if gap_l < 11.5 || gap_r < 11.5 || over > 0.5 {
                    wrong.push(format!("{case}: gaps {gap_l:.0} {gap_r:.0}, {over:.0} over the edge"));
                }
            }
        }
        assert!(wrong.is_empty(), "{}", wrong.join("\n"));
    }

    #[test]
    fn the_keyboard_reaches_greyed_items_and_their_reason() {
        let cases: [(Scene, &[&str]); 3] = [
            (scene_greyed_models, &["speak-model-holos", "speak-model-omnivoice"]),
            (scene_greyed_design, &["design-model-1"]),
            (scene_greyed_modules, &["module-greyed-omnivoice", "module-greyed-ukrainian"]),
        ];
        for (scene, greyed) in cases {
            let mut s = AppState::default();
            scene(&mut s);
            let mut rt = window(s, 1320.0);
            let stops = tab_stops(&mut rt);
            for key in greyed {
                assert!(stops.iter().any(|path| path.ends_with(key)), "Tab misses {key}: {stops:#?}");
            }
            for key in greyed {
                let stress = key.ends_with("holos") || key.ends_with("ukrainian");
                let why = if stress { t("licence.why_stress") } else { t("licence.why_model") };
                let said = |e: &rune::runtime::ElementInfo| e.text.as_deref().is_some_and(|said| said.ends_with(&why));
                assert!(rt.elements().iter().any(said), "{key} does not say why");
            }
        }
    }

    #[test]
    fn tab_scrolls_a_greyed_model_and_its_reason_into_view() {
        let mut s = AppState::default();
        scene_greyed_models(&mut s);
        let mut rt = window(s, 1040.0);
        for model in ["speak-model-holos", "speak-model-omnivoice"] {
            let focused = |rt: &rune::runtime::Runtime<AppState>| {
                rt.elements().iter().any(|e| e.focused && e.key.as_deref() == Some(model))
            };
            for _ in 0..80 {
                if focused(&rt) {
                    break;
                }
                key(&mut rt, rune::Key::Tab);
            }
            assert!(focused(&rt), "{model}");
            let all = rt.elements();
            let rect = |key: &str| all.iter().find(|e| e.key.as_deref() == Some(key)).expect(key).rect;
            let (menu, row) = (rect("speak-model-menu"), rect(model));
            assert!(
                row[1] >= menu[1] - 0.5 && row[1] + row[3] <= menu[1] + menu[3] + 0.5,
                "{model}: {row:?} outside {menu:?}"
            );
        }
    }

    #[test]
    fn a_greyed_model_is_not_picked_and_leaves_the_menu_open() {
        let mut s = AppState::default();
        scene_greyed_models(&mut s);
        s.speak.model = "zonos".into();
        let mut rt = window(s, 1320.0);
        let _ = rt.try_click("speak-model-omnivoice");
        settle_frames(&mut rt);
        assert_eq!((rt.state.speak.model.as_str(), rt.state.speak.model_menu), ("zonos", true));
    }

    #[test]
    fn tab_and_escape_stay_with_the_dialog() {
        let mut s = AppState::default();
        scene_dialog_buy(&mut s);
        let mut rt = window(s, 1040.0);
        let stops = tab_stops(&mut rt);
        assert!(stops.len() >= 2 && stops.iter().all(|path| path.contains("licence-dialog")), "{stops:#?}");
        key(&mut rt, rune::Key::Escape);
        assert_eq!(rt.state.licence.dialog, None);
    }

    /// A folder with a licence of its own, and the key that signs it.
    struct Disk {
        dir: PathBuf,
        key: SigningKey,
        link: Link,
    }

    impl Drop for Disk {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.dir);
        }
    }

    impl Disk {
        fn new(name: &str) -> Disk {
            static MADE: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
            let made = MADE.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
            let dir = std::env::temp_dir().join(format!("mimvox-licence-{name}-{}-{made}", std::process::id()));
            let _ = std::fs::remove_dir_all(&dir);
            std::fs::create_dir_all(&dir).unwrap();
            let key = SigningKey::from_bytes(&[7; 32]);
            let link = Link {
                data: dir.join("data"),
                config: dir.join("config"),
                keys: vec![key.verifying_key()],
                server: "http://127.0.0.1:9".into(),
            };
            Disk { dir, key, link }
        }

        fn licence(id: &str, number: u32) -> Licence {
            Licence { v: 1, id: id.into(), number, name: "Test Buyer".into(), issued: "2026-12-16".into() }
        }

        fn receipt(&self, id: &str, state: State) -> String {
            let device = self.link.store().device().unwrap();
            seal(&Receipt { v: 1, licence: id.into(), device, state, at: "now".into() }, &self.key)
        }

        fn file(&self, id: &str, number: u32) -> PathBuf {
            let file = self.dir.join(format!("{id}.json"));
            std::fs::write(&file, seal(&Self::licence(id, number), &self.key)).unwrap();
            file
        }

        /// Licence `ID` with the receipt `state`, saved in Commercial mode.
        fn saved(self, state: State) -> Disk {
            let store = self.link.store();
            store.replace(&seal(&Self::licence(ID, 427193), &self.key), &self.receipt(ID, state)).unwrap();
            store.set_commercial(true).unwrap();
            self
        }

        fn serve(mut self, id: &str, state: State) -> Disk {
            self.link.server = answering(self.receipt(id, state)).0;
            self
        }

        fn app(&self) -> AppState {
            let mut s = state();
            s.licence.rules_seen = true;
            s.licence.config = Some(self.link.config.clone());
            s.licence.keys = self.link.keys.clone();
            s.licence.server = self.link.server.clone();
            s.shell.data_dir = FullPath::full(&self.link.data).unwrap();
            s.licence.read = Some(self.link.data.clone());
            s
        }

        fn started(&self) -> AppState {
            let mut s = self.app();
            started(&mut s, stored(&self.link));
            s
        }

        fn on_disk(&self) -> Mode {
            self.link.store().mode(&self.link.keys)
        }
    }

    fn answering(body: String) -> (String, std::sync::mpsc::Receiver<()>) {
        use std::io::{BufRead, BufReader, Write};
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let url = format!("http://{}", listener.local_addr().unwrap());
        let (asked, count) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            for mut conn in listener.incoming().flatten() {
                let _ = asked.send(());
                let mut reader = BufReader::new(conn.try_clone().unwrap());
                let mut length = 0;
                let mut line = String::new();
                while reader.read_line(&mut line).is_ok_and(|_| !line.trim().is_empty()) {
                    if let Some(n) = line.to_lowercase().strip_prefix("content-length:") {
                        length = n.trim().parse().unwrap();
                    }
                    line.clear();
                }
                let _ = reader.read_exact(&mut vec![0; length]);
                let _ = write!(
                    conn,
                    "HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: {}\r\n\r\n{body}",
                    body.len()
                );
            }
        });
        (url, count)
    }

    #[test]
    fn a_second_licence_that_cannot_be_confirmed_changes_nothing() {
        let disk = Disk::new("second-offline").saved(State::Active);
        let mut s = disk.started();
        assert_eq!(mode(&s), ON);
        let result = take_file(&disk.link, disk.file("lic-2", 7));
        loaded(&mut s, result);
        settle(&mut s);
        assert_eq!((mode(&s), disk.on_disk()), (ON, ON));
        assert_eq!(s.licence.said, Some(Said::key("licence.no_server")));
        assert!(s.licence.active && !s.licence.checking);
    }

    #[test]
    fn a_second_licence_the_server_refuses_changes_nothing() {
        for state in [State::Revoked, State::Moved] {
            let disk = Disk::new("second-refused").saved(State::Active).serve("lic-2", state);
            let mut s = disk.started();
            let result = take_file(&disk.link, disk.file("lic-2", 7));
            loaded(&mut s, result);
            settle(&mut s);
            assert_eq!((mode(&s), disk.on_disk()), (ON, ON));
            assert_eq!(s.licence.said, Some(Said::key("licence.not_accepted")));
        }
    }

    #[test]
    fn a_confirmed_second_licence_takes_over_when_the_book_ends() {
        let disk = Disk::new("second").saved(State::Active).serve("lic-2", State::Active);
        let mut s = disk.started();
        let result = take_file(&disk.link, disk.file("lic-2", 7));
        s.book.start_req = Some(1);
        loaded(&mut s, result);
        assert!(!settle(&mut s));
        assert_eq!(mode(&s), ON, "the book ends under the licence it began with");
        s.book.start_req = None;
        assert!(settle(&mut s));
        let second = Mode::Commercial { number: 7 };
        assert_eq!((mode(&s), disk.on_disk()), (second, second));
        assert!(!settle(&mut s), "applied once");
    }

    #[test]
    fn a_loaded_licence_goes_on_from_the_dialog_to_commercial_mode() {
        let disk = Disk::new("first").serve("lic-2", State::Active);
        let mut s = disk.app();
        choose(&mut s, true);
        assert_eq!(s.licence.dialog, Some(Dialog::Buy));
        let result = take_file(&disk.link, disk.file("lic-2", 7));
        loaded(&mut s, result);
        assert_eq!((mode(&s), s.licence.dialog), (Mode::Commercial { number: 7 }, None));
        assert_eq!(disk.on_disk(), Mode::Commercial { number: 7 });
    }

    #[test]
    fn a_licence_file_opened_from_outside_is_taken_once_the_stored_one_is_read() {
        let disk = Disk::new("opened").serve("lic-2", State::Active);
        let mut s = disk.app();
        let file = disk.file("lic-2", 7).with_extension(mimvox_licence::EXTENSION);
        open_files(&mut s, &[disk.dir.join("book.epub")]);
        assert_eq!(s.licence.opened, None);
        open_files(&mut s, &[disk.dir.join("book.epub"), file.clone()]);
        assert_eq!(s.licence.opened, Some(file));

        s.licence.reading = true;
        assert!(!take_opened(&mut s) && s.licence.dialog.is_none());
        s.licence.reading = false;
        assert!(take_opened(&mut s));
        assert_eq!((s.licence.dialog, s.licence.checking, &s.licence.opened), (Some(Dialog::Buy), true, &None));
        assert!(!take_opened(&mut s));

        let mut without_key = disk.app();
        without_key.licence.available = false;
        open_files(&mut without_key, &[disk.dir.join("a.mvxlic")]);
        assert_eq!(without_key.licence.opened, None);
    }

    #[test]
    fn an_opened_file_of_the_stored_licence_goes_to_commercial_mode() {
        let disk = Disk::new("opened-stored").saved(State::Active).serve(ID, State::Active);
        let mut s = disk.started();
        choose(&mut s, false);
        assert_eq!(mode(&s), Mode::Personal);
        took_opened(&mut s, take_file(&disk.link, disk.file(ID, 427193)), true);
        assert_eq!((mode(&s), s.licence.dialog, disk.on_disk()), (ON, None, ON));

        let mut s = disk.started();
        choose(&mut s, false);
        std::fs::write(disk.dir.join("bad.mvxlic"), "{}").unwrap();
        took_opened(&mut s, take_file(&disk.link, disk.dir.join("bad.mvxlic")), true);
        assert_eq!((mode(&s), s.licence.said.clone()), (Mode::Personal, Some(Said::key("licence.bad_file"))));
    }

    #[test]
    fn a_bad_file_says_what_is_wrong() {
        let disk = Disk::new("bad-file").saved(State::Active);
        let file = disk.dir.join("bad.json");
        let newer = r#"{"mimvox_licence":2,"payload":"","signature":""}"#;
        for (text, said) in [("<html>", "licence.bad_file"), ("{}", "licence.bad_file"), (newer, "licence.too_new")] {
            std::fs::write(&file, text).unwrap();
            let mut s = disk.started();
            loaded(&mut s, take_file(&disk.link, file.clone()));
            let expected =
                if said == "licence.too_new" { Said::key("licence.too_new") } else { Said::key("licence.bad_file") };
            assert_eq!((s.licence.said.clone(), mode(&s)), (Some(expected), ON), "{text}");
        }
        std::fs::remove_file(&file).unwrap();
        assert!(take_file(&disk.link, file).is_err());
        assert_eq!(disk.on_disk(), ON);
    }

    #[test]
    fn the_start_restores_the_mode_or_says_why_it_cannot() {
        for (state, expected, notice) in [
            (State::Active, ON, None),
            (State::Moved, Mode::Personal, Some(Notice::Moved)),
            (State::Revoked, Mode::Personal, Some(Notice::Revoked)),
        ] {
            let disk = Disk::new("start").saved(state);
            let mut s = disk.started();
            assert_eq!((mode(&s), &s.licence.notice), (expected, &notice));
            assert_eq!(disk.link.store().wants_commercial(), expected == ON, "the saved mode agrees");
            let id = ID.to_owned();
            answered(&mut s, &id, true, Outcome::Active);
            settle(&mut s);
            assert_eq!((mode(&s), &s.licence.notice), (expected, &None), "active again, but nobody asked to switch");
        }
    }

    #[test]
    fn the_start_reads_the_folder_once_and_again_when_it_changes() {
        let disk = Disk::new("folder").saved(State::Active);
        let mut s = disk.started();
        assert_eq!(mode(&s), ON);
        settle(&mut s);
        assert_eq!(mode(&s), ON, "the same folder is not read again");
        let other = disk.dir.join("other");
        s.shell.data_dir = FullPath::full(&other).unwrap();
        settle(&mut s);
        assert_eq!((mode(&s), s.licence.licence.is_none()), (Mode::Personal, true));
        assert_eq!(s.licence.read.as_deref(), Some(other.as_path()));
        assert!(s.licence.available && s.licence.rules_seen && s.licence.keys == disk.link.keys);
        assert_eq!(disk.on_disk(), ON, "the folder left behind keeps its mode");
    }

    #[test]
    fn a_mode_that_cannot_be_saved_does_not_change_and_asks_nobody() {
        let disk = Disk::new("full").saved(State::Active);
        let mut s = disk.started();
        choose(&mut s, false);
        let (server, asked) = answering(String::new());
        s.licence.server = server;
        s.licence.asking = false;
        std::fs::create_dir_all(disk.link.data.join("licence/mode/in-the-way")).unwrap();
        choose(&mut s, true);
        assert_eq!((mode(&s), s.licence.asking), (Mode::Personal, false));
        assert_eq!(s.shell.toasts.len(), 1);
        assert!(asked.recv_timeout(std::time::Duration::from_millis(300)).is_err());
    }

    #[test]
    fn one_check_at_a_time() {
        let disk = Disk::new("one-check").saved(State::Active);
        let mut s = disk.app();
        let (server, asked) = answering(disk.receipt(ID, State::Active));
        s.licence.server = server;
        s.licence.licence = Some(Disk::licence(ID, 427193));
        s.licence.active = true;
        for on in [true, false, true, false, true] {
            choose(&mut s, on);
        }
        assert!(asked.recv_timeout(std::time::Duration::from_secs(20)).is_ok());
        assert!(asked.recv_timeout(std::time::Duration::from_millis(500)).is_err());
    }

    #[test]
    fn an_active_answer_never_switches_by_itself() {
        let mut s = commercial();
        answered(&mut s, ID, false, Outcome::Moved);
        settle(&mut s);
        assert_eq!((mode(&s), s.licence.commercial), (Mode::Personal, false));
        answered(&mut s, ID, true, Outcome::Active);
        settle(&mut s);
        assert_eq!((mode(&s), &s.licence.notice), (Mode::Personal, &None), "and the banner is gone");
    }

    #[test]
    fn the_first_time_dialog_waits_for_the_job_and_switches_once() {
        for from in [Dialog::First, Dialog::Move, Dialog::Buy] {
            let mut s = with_licence(from == Dialog::First);
            s.licence.rules_seen = from == Dialog::Move;
            s.licence.dialog = Some(from);
            s.book.start_req = Some(1);
            if from == Dialog::First {
                accept_rules(&mut s);
            } else {
                answered(&mut s, ID, true, Outcome::Active);
            }
            assert_eq!((mode(&s), s.licence.dialog), (Mode::Personal, None), "{from:?}");
            assert!(s.shell.toasts.iter().any(|shown| shown.text == t("modules.busy_book")));
            assert!(!settle(&mut s));
            s.book.start_req = None;
            assert!(settle(&mut s));
            assert_eq!(mode(&s), ON, "{from:?}");
            choose(&mut s, false);
            assert!(!settle(&mut s), "applied once");
            assert_eq!(mode(&s), Mode::Personal);
        }
    }

    #[test]
    fn accepting_the_rules_of_a_lost_licence_does_not_switch() {
        let mut s = with_licence(true);
        choose(&mut s, true);
        assert_eq!(s.licence.dialog, Some(Dialog::First));
        answered(&mut s, ID, false, Outcome::Moved);
        accept_rules(&mut s);
        assert_eq!((mode(&s), s.licence.dialog), (Mode::Personal, None));
    }

    #[test]
    fn a_licence_lost_while_the_switch_waits_does_not_switch() {
        let mut s = with_licence(true);
        s.licence.rules_seen = true;
        s.book.start_req = Some(1);
        enter(&mut s);
        answered(&mut s, ID, false, Outcome::Revoked);
        s.book.start_req = None;
        settle(&mut s);
        assert_eq!((mode(&s), s.licence.active), (Mode::Personal, false));
    }

    /// Saved Commercial modes without a receipt that counts, and the number each should come back with.
    fn broken() -> Vec<(&'static str, Disk, u32)> {
        let disk = |name: &str| Disk::new(name).saved(State::Active);
        let receipt = |disk: &Disk| disk.link.data.join("licence/receipt");
        let (gone, damaged, half) = (disk("receipt-gone"), disk("receipt-damaged"), disk("half-replaced"));
        std::fs::remove_file(receipt(&gone)).unwrap();
        std::fs::write(receipt(&damaged), "<html>").unwrap();
        half.link.store().save_licence(&seal(&Disk::licence("lic-2", 7), &half.key)).unwrap();
        vec![
            ("receipt gone", gone, 427193),
            ("receipt damaged", damaged, 427193),
            ("only the licence replaced", half, 7),
        ]
    }

    /// What the thread of [`ask`] posts, done here.
    fn reply(s: &mut AppState, link: &Link) {
        assert!(s.licence.asking, "the server is asked");
        let outcome = check(link, false);
        s.licence.asking = false;
        let id = s.licence.licence.as_ref().unwrap().id.clone();
        answered(s, &id, false, outcome);
    }

    #[test]
    fn a_lost_receipt_keeps_the_wish_until_the_server_confirms_it() {
        for (name, disk, number) in broken() {
            for start in 1..=2 {
                let mut s = disk.started();
                reply(&mut s, &disk.link);
                settle(&mut s);
                assert_eq!(mode(&s), Mode::Personal, "{name}, start {start}");
                assert!(s.licence.notice.is_some(), "{name}, start {start}: nothing says why");
                assert!(disk.link.store().wants_commercial(), "{name}, start {start}: the wish is lost");
            }
            let disk = disk.serve(if number == 7 { "lic-2" } else { ID }, State::Active);
            let mut s = disk.started();
            reply(&mut s, &disk.link);
            let on = Mode::Commercial { number };
            assert_eq!((mode(&s), disk.on_disk()), (on, on), "{name}");
            assert!(s.licence.notice.is_none() && s.licence.dialog.is_none(), "{name}");
            assert_eq!(mode(&disk.started()), on, "{name}: the next start needs no server");
        }
    }

    #[test]
    fn a_lost_receipt_of_a_moved_licence_ends_the_wish_and_says_so() {
        let mut disks = broken();
        let disk = disks.remove(0).1.serve(ID, State::Moved);
        let mut s = disk.started();
        reply(&mut s, &disk.link);
        settle(&mut s);
        assert_eq!(mode(&s), Mode::Personal);
        assert!(!disk.link.store().wants_commercial());
        assert_eq!(s.licence.notice, Some(Notice::Moved));
    }

    #[test]
    fn a_lost_licence_file_keeps_the_wish_until_it_is_back() {
        let disk = Disk::new("licence-gone").saved(State::Active).serve(ID, State::Active);
        let file = disk.link.data.join("licence/licence");
        let good = std::fs::read(&file).unwrap();
        for bad in [None, Some("<html>")] {
            std::fs::remove_file(&file).unwrap();
            if let Some(bad) = bad {
                std::fs::write(&file, bad).unwrap();
            }
            for _ in 0..2 {
                let s = disk.started();
                assert_eq!((mode(&s), s.licence.asking), (Mode::Personal, false));
                assert!(s.licence.notice.is_some(), "nothing says why");
                assert!(disk.link.store().wants_commercial(), "the wish is lost");
            }
            std::fs::write(&file, &good).unwrap();
            assert_eq!(mode(&disk.started()), ON);
        }
        std::fs::remove_file(&file).unwrap();
        let mut s = disk.started();
        let result = take_file(&disk.link, disk.file(ID, 427193));
        loaded(&mut s, result);
        assert_eq!((mode(&s), disk.on_disk(), s.licence.dialog), (ON, ON, None), "loading it again is enough");
    }

    #[test]
    fn a_late_confirmation_waits_for_the_engine_and_choosing_personal_ends_the_wish() {
        for personal in [false, true] {
            let mut disks = broken();
            let disk = disks.remove(0).1.serve(ID, State::Active);
            let mut s = disk.app();
            let ready = std::mem::take(&mut s.shell.engine);
            s.shell.components = None;
            started(&mut s, stored(&disk.link));
            reply(&mut s, &disk.link);
            assert!(!settle(&mut s));
            assert_eq!((mode(&s), s.licence.dialog), (Mode::Personal, None));
            assert!(s.shell.toasts.is_empty(), "nobody pressed anything");
            if personal {
                choose(&mut s, false);
            }
            s.shell.engine = ready;
            settle(&mut s);
            assert_eq!(mode(&s), if personal { Mode::Personal } else { ON });
            assert_eq!(disk.link.store().wants_commercial(), !personal);
            assert!(s.licence.dialog.is_none());
        }
    }

    #[test]
    fn removing_the_licence_drops_the_one_that_waits() {
        let mut s = commercial();
        s.licence.arrived = Some(Disk::licence("lic-2", 7));
        remove(&mut s);
        settle(&mut s);
        assert!(s.licence.licence.is_none() && !s.licence.active);
    }

    #[test]
    fn the_banner_says_why_it_is_personal_and_offers_the_way_back() {
        let cases: [(Scene, String, &str, Option<Dialog>); 4] = [
            (scene_moved, t("licence.moved"), "licence-banner-use", Some(Dialog::Move)),
            (scene_unconfirmed, t("licence.unconfirmed"), "licence-banner-use", Some(Dialog::Confirm)),
            (scene_file_lost, t("licence.file_lost"), "licence-banner-load", None),
            (scene_engine_refused, t("licence.engine_refused"), "licence-banner-again", Some(Dialog::First)),
        ];
        for (scene, said, button, dialog) in cases {
            let mut s = AppState::default();
            scene(&mut s);
            let mut rt = window(s, 1040.0);
            assert!(rt.elements().iter().any(|e| e.text.as_deref() == Some(&said)), "{said}");
            assert!(rt.elements().iter().any(|e| e.key.as_deref() == Some(button)), "{button}");
            if dialog.is_some() {
                rt.click(button);
                assert_eq!(rt.state.licence.dialog, dialog);
            }
        }
    }

    #[test]
    fn settings_say_that_the_second_licence_waits() {
        let mut s = AppState::default();
        scene_settings_next(&mut s);
        let rt = window(s, 1040.0);
        let said = tf("licence.next", &[("number", &"MVX-0531206")]);
        assert!(rt.elements().iter().any(|e| e.text.as_deref() == Some(&said)), "{said}");
    }

    struct Seen {
        key: String,
        name: String,
        help: String,
        disabled: bool,
    }

    fn seen(rt: &rune::runtime::Runtime<AppState>) -> Vec<Seen> {
        fn walk(node: &serde_json::Value, out: &mut Vec<Seen>) {
            let get = |key: &str| node[key].as_str().unwrap_or_default().to_owned();
            let disabled = node["states"].as_array().is_some_and(|all| all.iter().any(|state| state == "disabled"));
            out.push(Seen { key: get("key"), name: get("name"), help: get("description"), disabled });
            node["children"].as_array().into_iter().flatten().for_each(|child| walk(child, out));
        }
        let mut out = Vec::new();
        walk(&rt.accessibility_json(), &mut out);
        out
    }

    type Scene = fn(&mut AppState);
    type Place = (&'static str, Scene, Vec<(&'static str, String)>, Vec<&'static str>);

    /// Each place with a list: what is greyed there and why, then what still works.
    fn greyed_places() -> Vec<Place> {
        let (voice, made) = (t("licence.why_voice"), t("licence.why_made"));
        vec![
            (
                "voice menu",
                scene_greyed_voices,
                vec![("voice-narrator", voice.clone()), ("voice-martin-eden-narrator", voice.clone())],
                vec!["voice-my-voice", "voice-quick", "voice-martin-eden-men"],
            ),
            (
                "voices",
                scene_greyed_voices_screen,
                vec![("voice-use-narrator", voice.clone()), ("voice-use-martin-eden-narrator", voice.clone())],
                vec!["voice-use-quick", "voice-use-martin-eden-men"],
            ),
            (
                "takes",
                scene_greyed_takes,
                vec![
                    ("design-keep-take-4", voice.clone()),
                    ("design-export-take-4", voice),
                    ("design-export-take-2", t("licence.why_take")),
                ],
                vec![
                    "design-play-take-4",
                    "design-folder-take-4",
                    "design-keep-take-2",
                    "design-keep-take-5",
                    "design-export-take-5",
                ],
            ),
            (
                "history",
                scene_greyed_history,
                vec![("export-take1", made.clone())],
                vec!["play1", "reveal1", "trash-take1", "export-take2"],
            ),
            (
                "edit history",
                |s| {
                    super::super::redub::scenes().iter().find(|(name, _)| *name == "redub_history").unwrap().1(s);
                    demo(s, true, true);
                    s.redub.history[0].personal = true;
                },
                vec![("export-h1", made)],
                vec!["ab-res-h1", "reveal-h1", "open-h1", "trash-redub1", "export-h3"],
            ),
        ]
    }

    fn shown(scene: Scene, on: bool) -> (Vec<Seen>, usize) {
        let mut s = AppState::default();
        scene(&mut s);
        s.licence.commercial = on;
        let rt = sized(s, (1320.0, 2400.0));
        let badge = t("licence.personal_only");
        (seen(&rt), rt.elements().iter().filter(|e| e.text.as_deref() == Some(&badge)).count())
    }

    #[test]
    fn every_place_greys_what_is_personal_only() {
        for (place, scene, greyed, usable) in greyed_places() {
            let (all, badges) = shown(scene, true);
            let find = |key: &str| {
                let keys = || all.iter().map(|e| e.key.as_str()).collect::<Vec<_>>();
                all.iter().find(|e| e.key == key).unwrap_or_else(|| panic!("{place}: no {key} in {:?}", keys()))
            };
            for (key, why) in &greyed {
                let e = find(key);
                assert!(
                    e.disabled && e.help == *why && !e.name.is_empty(),
                    "{place}: {key} {:?}",
                    (e.disabled, &e.help)
                );
            }
            for key in usable {
                assert!(!find(key).disabled, "{place}: {key} is for both modes");
            }
            assert!(badges > 0, "{place}: no badge");
        }
    }

    #[test]
    fn nothing_is_greyed_in_personal() {
        for (place, scene, greyed, usable) in greyed_places() {
            let (all, badges) = shown(scene, false);
            for key in greyed.iter().map(|(key, _)| *key).chain(usable) {
                let e = all.iter().find(|e| e.key == key).unwrap_or_else(|| panic!("{place}: no {key}"));
                assert!(!e.disabled, "{place}: {key}");
            }
            assert_eq!(badges, 0, "{place}");
        }
    }

    #[test]
    fn renaming_and_deleting_a_greyed_voice_work() {
        let (all, _) = shown(scene_greyed_voices_screen, true);
        for what in [t("voices.rename"), t("voices.delete")] {
            let buttons: Vec<_> = all.iter().filter(|e| e.name == what).collect();
            assert!(buttons.len() >= 6 && buttons.iter().all(|e| !e.disabled), "{what}");
        }
    }

    #[test]
    fn tab_reaches_every_greyed_row() {
        let cases: [(Scene, &str); 6] = [
            (scene_greyed_voices, "voice-narrator"),
            (scene_greyed_voices_screen, "voice-personal-narrator"),
            (scene_greyed_takes, "design-personal-take-4"),
            (scene_greyed_takes, "design-personal-take-2"),
            (scene_greyed_history, "take-personal1"),
            (scene_greyed_books, "book-personal-under-the-old-lime-tree-20261113-101500"),
        ];
        for (scene, key) in cases {
            let mut s = AppState::default();
            scene(&mut s);
            let stops = tab_stops(&mut sized(s, (1320.0, 2400.0)));
            assert!(stops.iter().any(|path| path.ends_with(key)), "Tab misses {key}: {stops:#?}");
        }
    }

    #[test]
    fn a_greyed_voice_is_not_picked_and_leaves_the_menu_open() {
        let mut s = AppState::default();
        scene_greyed_voices(&mut s);
        let mut rt = window(s, 1320.0);
        let _ = rt.try_click("voice-narrator");
        settle_frames(&mut rt);
        assert_eq!((rt.state.shell.active_voice.as_deref(), rt.state.shell.voice_menu_open), (Some("my-voice"), true));
        voices::select(&mut rt.state, "narrator");
        assert_eq!(rt.state.shell.active_voice.as_deref(), Some("my-voice"));
        rt.click("voice-quick");
        assert_eq!((rt.state.shell.active_voice.as_deref(), rt.state.shell.voice_menu_open), (Some("quick"), false));
    }

    #[test]
    fn a_name_cut_short_by_the_badge_is_whole_in_the_tooltip() {
        let mut s = AppState::default();
        scene_greyed_voices(&mut s);
        for v in &mut s.shell.voices {
            v.name += " from the recordings of the second summer by the sea";
        }
        let (_, book) = shell::voices_for_choice(&s);
        let names: Vec<_> =
            book.iter().map(|v| (format!("voice-{}", v.id), v.name.clone(), v.not_commercial)).collect();
        let rt = window(s, 1320.0);
        let all = rt.elements();
        assert!(names.iter().any(|(.., greyed)| *greyed) && names.iter().any(|(.., greyed)| !greyed));
        for (key, name, greyed) in names {
            let row = all.iter().find(|e| e.key.as_deref() == Some(&key)).expect(&key);
            let help = format!("{:?}", row.help);
            assert!(help.contains(&name) && help.contains(&t("licence.why_voice")) == greyed, "{key}: {help}");
        }
    }

    #[test]
    fn a_long_voice_menu_scrolls_and_lists_the_greyed_last() {
        let mut s = AppState::default();
        scene_greyed_voices(&mut s);
        for i in 0..200 {
            let id = format!("old-{i}");
            s.shell
                .voices
                .insert(0, VoiceInfo { name: id.clone(), id, not_commercial: i % 2 == 0, ..Default::default() });
        }
        let (own, _) = shell::voices_for_choice(&s);
        let first = own.iter().position(|v| v.not_commercial).unwrap();
        assert!(own[first..].iter().all(|v| v.not_commercial));
        let rt = window(s, 1040.0);
        let all = rt.elements();
        let rect = |key: &str| all.iter().find(|e| e.key.as_deref() == Some(key)).expect(key).rect;
        let (menu, last) = (rect("voice-menu"), rect("menu-new"));
        assert!(menu[1] + menu[3] <= 620.0 && last[1] + last[3] <= 620.0, "{menu:?} {last:?}");
    }

    #[test]
    fn a_greyed_active_voice_is_not_replaced() {
        use super::super::{redub, speak};
        let mut s = commercial();
        choose(&mut s, false);
        s.shell.voices[0].not_commercial = true;
        s.shell.asked = Some(Vec::new());
        s.speak.text = rune::TextEdit::new("Hello.");
        let id = s.shell.active_voice.clone();
        assert!(id.is_some() && !speak::active_is_greyed(&s));
        choose(&mut s, true);
        assert_eq!(s.shell.active_voice, id);
        assert!(speak::active_is_greyed(&s));
        speak::generate(&mut s);
        assert_eq!(s.shell.toasts.last().unwrap().text, t("licence.choose_voice"));
        assert!(s.shell.asked.as_ref().unwrap().is_empty(), "the engine was asked");
        let why = t("licence.why_voice");
        let rt = window(s, 1320.0);
        let all = rt.elements();
        let pill = all.iter().find(|e| e.key.as_deref() == Some("voice-pill")).unwrap();
        let name = all.iter().find(|e| e.key.as_deref() == Some("voice-pill-name")).unwrap();
        assert_eq!((pill.help.as_deref(), name.opacity), (Some(why.as_str()), GREYED));
        let mut s = rt.state;
        redub::scenes().iter().find(|(name, _)| *name == "redub_dub_ready").unwrap().1(&mut s);
        demo(&mut s, true, true);
        s.shell.voices[0].not_commercial = true;
        assert!(seen(&window(s, 1320.0)).iter().any(|e| e.name == t("licence.choose_voice")), "Edit says it too");
    }

    fn running() -> AppState {
        let mut s = with_licence(true);
        s.licence.rules_seen = true;
        s.shell.engine_mode = Some(Mode::Personal);
        s
    }

    fn hello(commercial: bool, licence: Option<&str>) -> EngineMsg {
        EngineMsg::Ready(Box::new(Hello { commercial, licence: licence.map(str::to_owned), ..Default::default() }))
    }

    fn exited() -> EngineMsg {
        EngineMsg::Exited { code: Some(1), stderr_tail: String::new() }
    }

    fn starts(s: &mut AppState) -> Vec<Mode> {
        std::mem::take(&mut s.shell.engine_starts)
    }

    #[test]
    fn changing_the_mode_restarts_the_engine_once() {
        let mut s = running();
        choose(&mut s, true);
        assert_eq!(starts(&mut s), [ON]);
        choose(&mut s, true);
        settle(&mut s);
        assert!(starts(&mut s).is_empty());
        shell::engine_says(&mut s, &hello(true, Some("MVX-0427193")));
        assert!(matches!(s.shell.engine, EngineStatus::Ready { .. }));
        assert!(starts(&mut s).is_empty() && mode(&s) == ON);
        choose(&mut s, false);
        assert_eq!(starts(&mut s), [Mode::Personal]);
    }

    #[test]
    fn the_engine_restarts_only_when_the_book_has_ended() {
        let mut s = running();
        s.book.start_req = Some(1);
        choose(&mut s, true);
        settle(&mut s);
        assert_eq!((mode(&s), starts(&mut s)), (Mode::Personal, vec![]));
        s.book.start_req = None;
        choose(&mut s, true);
        assert_eq!(starts(&mut s), [ON]);
    }

    #[test]
    fn every_kind_of_work_holds_the_mode() {
        let mut wrong = Vec::new();
        for asked in shell::all_asked() {
            let mut s = commercial();
            (asked.ask)(&mut s);
            assert!((asked.asks)(&s), "{}", asked.what);
            let (said, wanted) = (waits(&s), asked.waits.map(t));
            if said != wanted {
                wrong.push(format!("{}: {said:?}, not {wanted:?}", asked.what));
            }
        }
        assert!(wrong.is_empty(), "{wrong:#?}");
    }

    #[test]
    fn the_mode_waits_for_an_export_and_a_voice_import() {
        for what in ["an export", "a video", "a voice import"] {
            for unasked in [false, true] {
                let asked = shell::all_asked().find(|a| a.what == what).expect(what);
                let mut s = running();
                if unasked {
                    s.licence.commercial = true;
                    s.shell.engine_mode = Some(ON);
                }
                let before = mode(&s);
                (asked.ask)(&mut s);
                if unasked {
                    answered(&mut s, ID, false, Outcome::Moved);
                } else {
                    choose(&mut s, true);
                }
                assert!(!settle(&mut s));
                assert_eq!((mode(&s), starts(&mut s)), (before, vec![]), "{what}, unasked {unasked}");
                let refused = Err(crate::engine::protocol::EngineError::new("internal", "no"));
                shell::engine_says(&mut s, &EngineMsg::Response { id: 7, result: refused });
                assert!(!(asked.asks)(&s), "{what}");
                if !unasked {
                    choose(&mut s, true);
                }
                assert_eq!(settle(&mut s), unasked);
                let after = if unasked { Mode::Personal } else { ON };
                assert_eq!((mode(&s), starts(&mut s)), (after, vec![after]), "{what}, unasked {unasked}");
            }
        }
    }

    #[test]
    fn the_mode_waits_for_a_program_that_uses_the_api() {
        use crate::engine::{EngineClient, EngineConfig};
        let python = std::env::split_paths(&std::env::var_os("PATH").unwrap_or_default())
            .flat_map(|dir| ["python3", "python", "python.exe"].map(|name| dir.join(name)))
            .find(|p| {
                p.is_file() && std::process::Command::new(p).arg("--version").output().is_ok_and(|o| o.status.success())
            })
            .expect("python3 on PATH");
        let disk = Disk::new("api");
        let runtime = disk.dir.join("runtime.toml");
        let python = python.display().to_string().replace('\\', "/");
        std::fs::write(&runtime, format!("[python]\nengine = \"{python}\"\n")).unwrap();
        let data = disk.dir.join("data");
        std::fs::create_dir_all(&data).unwrap();
        let cfg = EngineConfig {
            runtime_toml: FullPath::full(runtime).unwrap(),
            engine_src: FullPath::full(Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/fake_engine_src")).unwrap(),
            data_dir: FullPath::full(data).unwrap(),
        };
        let mut s = commercial();
        s.shell.engine_mode = Some(ON);
        let hub = s.api.hub.clone();
        let client = EngineClient::spawn(&cfg, hub.sink()).unwrap();
        hub.attach(client);
        let rt = tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap();
        let mut events = hub.subscribe();
        let text = serde_json::json!({ "text": "One.", "voice_id": "fake-voice" });
        rt.block_on(hub.call("tts.generate", text)).unwrap();

        answered(&mut s, ID, false, Outcome::Moved);
        assert!(!settle(&mut s));
        assert_eq!((waits(&s), starts(&mut s)), (Some(t("modules.busy_api")), vec![]));
        rt.block_on(async { while events.recv().await.unwrap().event != "tts.done" {} });
        assert!(settle(&mut s));
        assert_eq!((mode(&s), starts(&mut s)), (Mode::Personal, vec![Mode::Personal]));
        assert!(s.api.hub.take_engine().is_none(), "the old engine is let go");
    }

    #[test]
    fn nothing_waits_for_a_job_the_engine_ended_itself() {
        use super::super::train;
        use crate::engine::protocol::Event;
        let mut wrong = Vec::new();
        for what in [
            "speech",
            "an edit",
            "a video",
            "a clip from media",
            "a training",
            "the speakers",
            "a check of a file",
            "a book",
        ] {
            for code in ["cancelled", "internal"] {
                let mut s = running();
                match what {
                    "a training" => (s.train.phase, s.train.job) = (train::Phase::Running, Some("job-7".into())),
                    "a book" => {
                        let job = Some("job-7".into());
                        s.book.project =
                            Some(BookSummary { id: "b".into(), status: "running".into(), job, ..Default::default() });
                    }
                    _ => (shell::all_asked().find(|a| a.what == what).expect(what).ask)(&mut s),
                }
                let started = serde_json::json!({ "key": "k", "job": "job-7" });
                shell::engine_says(&mut s, &EngineMsg::Response { id: 7, result: Ok(started) });
                let mut end = Event {
                    event: "job.error".into(),
                    job: Some("job-6".into()),
                    data: serde_json::json!({ "code": code, "message": "Stopped." }),
                };
                shell::engine_says(&mut s, &EngineMsg::Event(end.clone()));
                assert!(waits(&s).is_some(), "{what}: another job ended");
                end.job = Some("job-7".into());
                shell::engine_says(&mut s, &EngineMsg::Event(end));
                if let Some(why) = waits(&s) {
                    wrong.push(format!("{what}, {code}: {why}"));
                }
            }
        }
        assert!(wrong.is_empty(), "{wrong:#?}");
    }

    #[test]
    fn nothing_waits_for_a_change_that_was_answered() {
        for what in ["a book forgotten", "a paused book cancelled", "a book's settings", "a voice's language"] {
            for result in [Ok(serde_json::json!({})), Err(crate::engine::protocol::EngineError::new("internal", "no"))]
            {
                let mut s = running();
                (shell::all_asked().find(|a| a.what == what).expect(what).ask)(&mut s);
                assert!(waits(&s).is_some(), "{what}");
                shell::engine_says(&mut s, &EngineMsg::Response { id: 1, result });
                assert_eq!(waits(&s), None, "{what}");
            }
        }
    }

    #[test]
    fn nothing_waits_for_an_engine_that_is_gone() {
        let ends: [(&str, Scene, bool); 3] = [
            ("a restart", shell::restart_engine, false),
            ("a stop", shell::stop_engine, false),
            ("a crash", |s| shell::engine_says(s, &exited()), true),
        ];
        let mut wrong = Vec::new();
        for (end, stop, told) in ends {
            for asked in shell::all_asked() {
                let mut s = running();
                (asked.ask)(&mut s);
                stop(&mut s);
                if (asked.asks)(&s) {
                    wrong.push(format!("{} waits after {end}", asked.what));
                }
                let said: Vec<_> = s.shell.toasts.iter().map(|shown| shown.text.clone()).collect();
                if told != said.contains(&t("engine.stopped_title")) || (!told && !said.is_empty()) {
                    wrong.push(format!("{} after {end}: {said:?}", asked.what));
                }
            }
        }
        assert!(wrong.is_empty(), "{wrong:#?}");
    }

    #[test]
    fn an_engine_not_started_yet_is_not_restarted() {
        let mut s = running();
        s.shell.engine_mode = None;
        choose(&mut s, true);
        assert_eq!((mode(&s), starts(&mut s)), (ON, vec![]));
        assert_eq!(s.shell.engine_mode, None);
    }

    #[test]
    fn an_engine_that_does_not_start_in_commercial_goes_on_in_personal() {
        let mut s = running();
        choose(&mut s, true);
        starts(&mut s);
        shell::engine_says(&mut s, &exited());
        assert_eq!((mode(&s), &s.licence.notice), (Mode::Personal, &Some(Notice::Engine)));
        assert_eq!(starts(&mut s), [Mode::Personal]);
        shell::engine_says(&mut s, &hello(false, None));
        assert!(matches!(s.shell.engine, EngineStatus::Ready { .. }));
        let rt = window(s, 1320.0);
        assert!(rt.elements().iter().any(|e| e.text.as_deref() == Some(&t("licence.engine_refused"))));
        let mut s = rt.state;
        choose(&mut s, false);
        s.shell.engine = EngineStatus::Starting { since: 0.0 };
        shell::engine_says(&mut s, &exited());
        assert!(starts(&mut s).is_empty(), "a Personal engine that does not start is not tried again by itself");
        assert!(matches!(s.shell.engine, EngineStatus::Stopped { .. }));
    }

    #[cfg(unix)]
    #[test]
    fn an_engine_that_does_not_start_ends_commercial_even_when_the_folder_is_read_only() {
        use std::os::unix::fs::PermissionsExt;
        let disk = Disk::new("refused-read-only").saved(State::Active);
        let mut s = disk.started();
        s.shell.engine_mode = Some(ON);
        let folder = disk.link.data.join("licence");
        let allow = |mode| std::fs::set_permissions(&folder, std::fs::Permissions::from_mode(mode)).unwrap();
        allow(0o500);
        engine_refused(&mut s);
        allow(0o700);
        assert!(disk.link.store().wants_commercial(), "the mode was saved after all");
        assert_eq!((mode(&s), starts(&mut s)), (Mode::Personal, vec![Mode::Personal]));
    }

    #[test]
    fn a_crash_is_followed_by_a_restart_in_the_same_mode() {
        for on in [true, false] {
            let mut s = running();
            choose(&mut s, on);
            let wanted = mode(&s);
            let licence = label(&s);
            shell::engine_says(&mut s, &hello(on, licence.as_deref()));
            starts(&mut s);
            shell::engine_says(&mut s, &exited());
            assert_eq!((mode(&s), &s.licence.notice), (wanted, &None), "a crash does not change the mode");
            assert!(starts(&mut s).is_empty());
            shell::restart_engine(&mut s);
            assert_eq!(starts(&mut s), [wanted]);
        }
    }

    #[test]
    fn the_header_never_claims_a_mode_the_engine_is_not_in() {
        let mut s = running();
        choose(&mut s, true);
        starts(&mut s);
        shell::engine_says(&mut s, &hello(false, None));
        assert_eq!((mode(&s), &s.licence.notice), (Mode::Personal, &Some(Notice::Engine)));
        assert!(matches!(s.shell.engine, EngineStatus::Ready { .. }) && starts(&mut s).is_empty());

        let mut s = running();
        choose(&mut s, true);
        starts(&mut s);
        shell::engine_says(&mut s, &hello(true, Some("MVX-0000007")));
        assert_eq!((mode(&s), starts(&mut s)), (Mode::Personal, vec![Mode::Personal]), "another licence");

        let mut s = running();
        shell::engine_says(&mut s, &hello(true, Some("MVX-0427193")));
        assert_eq!(mode(&s), Mode::Personal);
        assert!(matches!(s.shell.engine, EngineStatus::Stopped { .. }) && starts(&mut s).is_empty());
    }

    #[test]
    fn the_engine_waits_for_the_folder_to_be_read() {
        let disk = Disk::new("reading").saved(State::Active);
        let mut s = disk.app();
        s.licence.read = None;
        assert!(reading(&s));
        settle(&mut s);
        assert!(reading(&s), "the thread has not answered");
        started(&mut s, stored(&disk.link));
        assert_eq!((reading(&s), mode(&s)), (false, ON));
        s.licence.available = false;
        s.licence.read = None;
        assert!(!reading(&s), "without a key nothing waits");
    }

    #[test]
    fn what_the_engine_leaves_out_is_greyed_too() {
        let mut s = commercial();
        let blocked = crate::engine::protocol::SpeechModel { id: "next".into(), ..Default::default() };
        let msg = EngineMsg::Ready(Box::new(Hello {
            commercial: true,
            licence: label(&s),
            components: vec!["speech".into(), "zonos".into()],
            components_blocked: vec!["next_part".into()],
            speech_models_blocked: vec![blocked],
            ..Default::default()
        }));
        shell::engine_says(&mut s, &msg);
        assert!(
            personal_only(&s, Item::Model("next")).is_some() && personal_only(&s, Item::Module("next_part")).is_some()
        );
        assert!(s.shell.speech_models.iter().any(|m| m.id == "next"), "it stays in the list");
        assert_eq!(personal_only(&s, Item::Module("zonos")), None);
    }

    /// In Commercial mode, with a voice "old" of unknown origin beside the active one.
    fn with_old_voice() -> AppState {
        let mut s = commercial();
        s.shell.asked = Some(Vec::new());
        s.shell.voices.push(VoiceInfo {
            id: "old".into(),
            name: "Old".into(),
            origin_unknown: true,
            ..Default::default()
        });
        s
    }

    fn old(s: &AppState) -> (bool, bool) {
        let v = s.shell.voices.iter().find(|v| v.id == "old").unwrap();
        (v.origin_unknown, personal_only(s, Item::Voice(v)).is_some())
    }

    #[test]
    fn a_voice_of_unknown_origin_is_asked_about_once() {
        for (answer, word, chosen) in [("licence-origin-yes", "unknown", false), ("licence-origin-no", "none", true)] {
            let mut s = with_old_voice();
            let before = s.shell.active_voice.clone();
            voices::select(&mut s, "old");
            assert_eq!(s.shell.active_voice, before, "nothing is chosen before the answer");
            let mut rt = window(s, 1320.0);
            rt.click(answer);
            let mut s = rt.state;
            let (method, params) = s.shell.asked.as_ref().unwrap()[0].clone();
            assert_eq!(
                (method.as_str(), &params["id"], &params["designed_by"]),
                ("voices.rename", &"old".into(), &word.into())
            );
            assert_eq!(s.shell.active_voice.as_deref() == Some("old"), chosen, "{answer}");
            assert_eq!(old(&s), (false, !chosen));
            voices::select(&mut s, "old");
            assert!(s.licence.origin.is_none(), "asked twice");
        }
    }

    #[test]
    fn the_answer_decides_the_voice_of_a_role_too() {
        for designed in [true, false] {
            let mut s = with_old_voice();
            assert!(asks_origin(&mut s, "old", Pick::Role(book::Role::Men)));
            answer_origin(&mut s, designed);
            assert_eq!(book::role_voice(&s, book::Role::Men).is_some_and(|v| v.id == "old"), !designed);
        }
    }

    #[test]
    fn cancelling_the_question_chooses_nothing_and_it_comes_again() {
        let mut s = with_old_voice();
        let before = s.shell.active_voice.clone();
        voices::select(&mut s, "old");
        let mut rt = window(s, 1320.0);
        rt.click("licence-origin-cancel");
        assert!(rt.state.licence.origin.is_none());
        assert_eq!((&rt.state.shell.active_voice, old(&rt.state)), (&before, (true, false)));
        assert!(rt.state.shell.asked.as_ref().unwrap().iter().all(|(method, _)| method != "voices.rename"));
        voices::select(&mut rt.state, "old");
        assert!(rt.state.licence.origin.is_some());
    }

    #[test]
    fn the_question_is_for_commercial_mode_only() {
        let mut s = with_old_voice();
        choose(&mut s, false);
        voices::select(&mut s, "old");
        assert_eq!((s.shell.active_voice.as_deref(), &s.licence.origin), (Some("old"), &None));
        choose(&mut s, true);
        s.speak.text = rune::TextEdit::new("Hello.");
        super::super::speak::generate(&mut s);
        assert_eq!(s.licence.origin, Some(Origin { voice: "old".into(), pick: Pick::Nothing }));
        answer_origin(&mut s, true);
        assert!(super::super::speak::active_is_greyed(&s), "it stays chosen, greyed");
        assert!(s.shell.asked.as_ref().unwrap().iter().all(|(method, _)| method == "voices.rename"));
    }

    fn refused_origin(id: u64, voice: &str) -> EngineMsg {
        let said = r#"Answer with voices.rename: designed_by "none" or "unknown"."#;
        let mut e = crate::engine::protocol::EngineError::new("bad_request", said).with_detail(voice);
        e.reason = Some(ORIGIN_UNKNOWN.into());
        EngineMsg::Response { id, result: Err(e) }
    }

    #[test]
    fn a_refusal_for_an_unknown_origin_opens_the_question() {
        let mut s = with_old_voice();
        s.shell.voices.iter_mut().for_each(|v| v.origin_unknown = false);
        shell::engine_says(&mut s, &refused_origin(99, "old"));
        assert_eq!(s.licence.origin, Some(Origin { voice: "old".into(), pick: Pick::Nothing }));
        assert!(old(&s).0 && s.shell.asked.as_ref().unwrap().iter().any(|(method, _)| method == "voices.list"));
        answer_origin(&mut s, false);
        assert_eq!(s.shell.asked.as_ref().unwrap().last().unwrap().1["designed_by"], "none");

        shell::engine_says(&mut s, &refused_origin(99, "made by another client"));
        assert_eq!(s.licence.origin, None, "a voice the app does not know yet is read first");

        let mut s = with_old_voice();
        choose(&mut s, false);
        assert_eq!(mode(&s), Mode::Personal);
        shell::engine_says(&mut s, &refused_origin(99, "old"));
        assert_eq!(s.licence.origin, None, "Personal mode asks nothing");
    }

    #[test]
    fn every_screen_says_in_words_that_the_origin_is_not_known() {
        use super::super::train;
        let why = t("licence.origin_refused");
        for what in ["speech", "an edit", "a new book", "a paused book", "chapters read again", "more chapters"] {
            let mut s = with_old_voice();
            (shell::all_asked().find(|a| a.what == what).expect(what).ask)(&mut s);
            shell::engine_says(&mut s, &refused_origin(7, "old"));
            let toasts = s.shell.toasts.iter().map(|toast| toast.text.as_str());
            let said: Vec<_> = toasts.chain(s.redub.error.as_deref()).collect();
            assert!(!said.is_empty() && said.iter().all(|text| *text == why), "{what}: {said:?}");
            assert!(s.licence.origin.is_some(), "{what}");
        }
        let mut s = AppState::default();
        train::scenes().iter().find(|(name, _)| *name == "train-idle").unwrap().1(&mut s);
        demo(&mut s, true, true);
        s.shell.asked = Some(Vec::new());
        let mut rt = sized(s, (1320.0, 1200.0));
        rt.click(&format!("big-{}", t("train.start")));
        let asked = rt.state.shell.asked.clone().unwrap();
        let id = asked.iter().position(|(method, _)| method == "train.start").expect("asked") + 1;
        shell::engine_says(&mut rt.state, &refused_origin(id as u64, "old"));
        assert_eq!(rt.state.train.phase, train::Phase::Failed(why));
    }

    #[test]
    fn without_an_engine_the_question_stays_open() {
        let mut s = with_old_voice();
        s.shell.asked = None;
        voices::select(&mut s, "old");
        answer_origin(&mut s, false);
        assert_eq!(old(&s), (true, false));
        assert_ne!(s.shell.active_voice.as_deref(), Some("old"));
        assert_eq!(s.shell.toasts.len(), 1);
    }

    #[test]
    fn a_refusal_of_the_engine_is_shown_in_its_words() {
        let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../engine/src/mimvox_engine/locales");
        let mut seen = 0;
        for file in std::fs::read_dir(dir).unwrap().flatten() {
            let texts: std::collections::BTreeMap<String, String> =
                serde_json::from_slice(&std::fs::read(file.path()).unwrap()).unwrap();
            for (key, said) in texts.iter().filter(|(key, _)| key.starts_with("licence.")) {
                let said = said.replace("{model}", "OmniVoice").replace("{language}", "English");
                let e = crate::engine::protocol::EngineError::new("bad_request", said.clone());
                assert_eq!(errors::say(&e), said, "{key} in {:?}", file.file_name());
                seen += 1;
            }
        }
        assert!(seen >= 15 * 6, "{seen}");
    }

    #[test]
    fn a_personal_result_is_not_taken_as_a_source() {
        use super::super::{redub, speak};
        let mut s = AppState::default();
        redub::scenes().iter().find(|(name, _)| *name == "redub_dub_ready").unwrap().1(&mut s);
        demo(&mut s, true, true);
        s.shell.asked = Some(Vec::new());
        let mut from = AppState::default();
        speak::scene_history(&mut from);
        s.speak.takes = from.speak.takes;
        let file = FullPath::full(std::env::temp_dir().join("mimvox-personal-take.mp3")).unwrap();
        s.speak.takes[0].path = file.as_path().to_path_buf();
        redub::set_file(&mut s, file);
        let said = |s: &AppState| redub::source_is_personal(s);
        assert!(said(&s));
        s.speak.takes[0].personal = false;
        assert!(!said(&s));
    }
}
