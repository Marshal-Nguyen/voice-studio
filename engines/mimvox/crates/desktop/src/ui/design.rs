//! Design: a new voice from a description instead of a recording. Each take is kept; the one you save becomes the
//! voice's reference clip.

use crate::engine::path::FullPath;
use std::path::PathBuf;

use rune::{Color, El, TextEdit, col, el, row, text};
use serde_json::{Value, json};

use super::components::{
    Button, Slider, TextArea, Tone, badge, icon_el, icons, segmented, segmented_help, segmented_licensed,
};
use super::lang;
use super::licence::{self, Item};
use super::playbar;
use super::shell::{self, VoiceInfo};
use super::theme::{Palette, motion, radius, ty};
use super::voices::kit;
use crate::engine::EngineMsg;
use crate::engine::protocol::SpeechModel;
use crate::i18n::{Said, t, tf, tn};
use crate::state::AppState;

/// OmniVoice's own terms (omnivoice/utils/voice_design.py): it refuses any other word.
const GENDER: &[&str] = &["", "male", "female"];
const AGE: &[&str] = &["", "child", "teenager", "young adult", "middle-aged", "elderly"];
const PITCH: &[&str] = &["", "very low pitch", "low pitch", "moderate pitch", "high pitch", "very high pitch"];
const STYLE: &[&str] = &["", "whisper"];
/// OmniVoice lists more accents, but by ear only these two differ; the others sound American or come out as hiss.
const ACCENT: &[&str] = &["", "american accent", "british accent"];

const TEXTS: &[(&str, &str)] = &[
    ("en", "Hello! This is my new voice. I can read anything you type for me."),
    ("uk", "Привіт! Це мій новий голос. Я прочитаю будь-який текст, який ви напишете."),
];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Opt {
    Gender,
    Age,
    Pitch,
    Accent,
    Style,
}

const OPTS: [Opt; 5] = [Opt::Gender, Opt::Age, Opt::Pitch, Opt::Accent, Opt::Style];

impl Opt {
    fn list(self) -> &'static [&'static str] {
        match self {
            Opt::Gender => GENDER,
            Opt::Age => AGE,
            Opt::Pitch => PITCH,
            Opt::Accent => ACCENT,
            Opt::Style => STYLE,
        }
    }

    fn name(self) -> String {
        match self {
            Opt::Gender => t("design.gender"),
            Opt::Age => t("design.age"),
            Opt::Pitch => t("design.pitch"),
            Opt::Accent => t("design.accent"),
            Opt::Style => t("design.style"),
        }
    }

    fn labels(self) -> Vec<String> {
        match self {
            Opt::Gender => vec![t("design.any"), t("design.gender_male"), t("design.gender_female")],
            Opt::Age => vec![
                t("design.any"),
                t("design.age_child"),
                t("design.age_teen"),
                t("design.age_young_adult"),
                t("design.age_middle_aged"),
                t("design.age_elderly"),
            ],
            Opt::Pitch => vec![
                t("design.any"),
                t("design.pitch_very_low"),
                t("design.pitch_low"),
                t("design.pitch_medium"),
                t("design.pitch_high"),
                t("design.pitch_very_high"),
            ],
            Opt::Accent => vec![t("design.any"), t("design.accent_american"), t("design.accent_british")],
            Opt::Style => vec![t("design.style_normal"), t("design.style_whispering")],
        }
    }

    fn id(self) -> &'static str {
        match self {
            Opt::Gender => "gender",
            Opt::Age => "age",
            Opt::Pitch => "pitch",
            Opt::Accent => "accent",
            Opt::Style => "style",
        }
    }

    fn key(self) -> &'static str {
        match self {
            Opt::Gender => "design-gender",
            Opt::Age => "design-age",
            Opt::Pitch => "design-pitch",
            Opt::Accent => "design-accent",
            Opt::Style => "design-style",
        }
    }

    fn slot(self) -> usize {
        OPTS.iter().position(|o| *o == self).unwrap_or(0)
    }
}

/// One generated clip, as `voices.design` and `voices.design_takes` return it.
#[derive(Clone, Debug, PartialEq)]
struct Take {
    id: String,
    path: PathBuf,
    reference: PathBuf,
    /// HolosTTS alone reads Ukrainian over a clip in English.
    reference_language: String,
    duration: f32,
    model: String,
    language: String,
    description: String,
    exact_stress: bool,
    /// Local date and time it was made, to the second.
    when: String,
    /// Whisper did not hear the text in it, even after the engine made it again.
    unclear: bool,
    not_commercial: bool,
    personal: bool,
}

pub struct DesignState {
    model: String,
    language: String,
    description: TextEdit,
    picks: [usize; 5],
    plain_uk: bool,
    /// The model that is not installed, chosen to read Ukrainian: its offer stands in place of the reading.
    reader_offer: Option<&'static str>,
    /// Percent of the usual loudness; the engine gets it as LUFS.
    volume: f32,
    text: TextEdit,
    pending: Option<u64>,
    cancelling: bool,
    listing: Option<u64>,
    saving: Option<u64>,
    takes: Vec<Take>,
    selected: Option<String>,
    deleting: Option<u64>,
    confirm_clear: bool,
    /// The model that made the last take since the engine started, so it is loaded.
    loaded: Option<String>,
    name: TextEdit,
    pub(crate) error: Option<String>,
    /// What `settle` last read or wrote to settings.json; `None` until it has read it.
    saved: Option<Value>,
}

impl Default for DesignState {
    fn default() -> Self {
        Self {
            model: String::new(),
            language: String::new(),
            description: TextEdit::new(""),
            picks: [0; 5],
            plain_uk: false,
            reader_offer: None,
            volume: 100.0,
            text: TextEdit::new(default_text("en")),
            pending: None,
            cancelling: false,
            listing: None,
            saving: None,
            takes: Vec::new(),
            selected: None,
            deleting: None,
            confirm_clear: false,
            loaded: None,
            name: TextEdit::new(""),
            error: None,
            saved: None,
        }
    }
}

const SETTINGS_KEY: &str = "design";
const VOLUME_RANGE: (f32, f32) = (50.0, 150.0);

/// 100 % is -23 LUFS, the broadcast level; a sound 10 LU louder is heard as about twice as loud.
fn lufs(volume: f32) -> f32 {
    -23.0 + 10.0 * (volume / 100.0).log2()
}

fn choices(d: &DesignState) -> Value {
    json!({
        "model": d.model,
        "language": d.language,
        "description": d.description.text,
        "picks": d.picks,
        "plain_uk": d.plain_uk,
        "volume": d.volume,
        "text": d.text.text,
    })
}

fn restore(d: &mut DesignState, v: &Value) {
    let s = |k: &str| v.get(k).and_then(Value::as_str).map(str::to_owned);
    if let Some(m) = s("model") {
        d.model = m;
    }
    if let Some(l) = s("language") {
        d.language = l;
    }
    if let Some(t) = s("description") {
        d.description = TextEdit::new(t);
    }
    if let Some(t) = s("text") {
        d.text = TextEdit::new(t);
    }
    if let Some(p) = v.get("picks").and_then(Value::as_array) {
        for (slot, (o, i)) in d.picks.iter_mut().zip(OPTS.iter().zip(p)) {
            *slot = i.as_u64().map(|i| i as usize).filter(|i| *i < o.list().len()).unwrap_or(0);
        }
    }
    d.plain_uk = v.get("plain_uk").and_then(Value::as_bool).unwrap_or(false);
    d.volume =
        v.get("volume").and_then(Value::as_f64).map_or(100.0, |l| (l as f32).clamp(VOLUME_RANGE.0, VOLUME_RANGE.1));
}

/// Each frame: the choices and texts come back from settings.json once, then are written back when they change.
pub fn settle(s: &mut AppState) -> bool {
    if s.shell.scripted() {
        return false;
    }
    let Some(saved) = &s.design.saved else {
        if let Some(v) = super::onboarding::setting(SETTINGS_KEY) {
            restore(&mut s.design, &v);
        }
        s.design.saved = Some(choices(&s.design));
        return true;
    };
    let now = choices(&s.design);
    if *saved != now {
        super::onboarding::save_setting(SETTINGS_KEY, now.clone());
        s.design.saved = Some(now);
    }
    false
}

pub fn default_text(code: &str) -> &'static str {
    TEXTS.iter().find(|(c, _)| *c == code).map_or("", |(_, t)| t)
}

pub(crate) fn designers(s: &AppState) -> Vec<&SpeechModel> {
    s.shell.speech_models.iter().filter(|m| m.design).collect()
}

/// The chosen model, else OmniVoice, else the first model that designs; of those the mode allows.
pub(super) fn model(s: &AppState) -> Option<&SpeechModel> {
    let all: Vec<_> = designers(s).into_iter().filter(|m| super::speak::usable(s, &m.id)).collect();
    all.iter()
        .find(|m| m.id == s.design.model)
        .or_else(|| all.iter().find(|m| m.id == "omnivoice"))
        .or_else(|| all.first())
        .copied()
}

pub(super) const DESIGNERS: [&str; 3] = ["omnivoice", "voxcpm", "qwen"];

/// The designers that are not installed; none before the engine has said.
fn not_installed(s: &AppState) -> impl Iterator<Item = &'static str> {
    DESIGNERS.into_iter().filter(|id| !super::setuprun::has(s, id) && super::speak::usable(s, id))
}

/// The designer to install first: the one chosen, or the only one the mode allows.
fn missing_model(s: &AppState) -> Option<&'static str> {
    let any = model(s).is_none();
    not_installed(s).find(|id| any || *id == s.design.model)
}

/// The other model that reads `code` in the voice the chosen one makes.
fn reader<'a>(s: &'a AppState, code: &str) -> Option<&'a str> {
    model(s)?.design_with.get(code).map(String::as_str)
}

const HOLOS: &str = "ukrainian";

/// The models that can read `code` in the voice the chosen one makes; none when that one alone does.
fn readers<'a>(s: &'a AppState, code: &str) -> Vec<&'a str> {
    let Some(m) = model(s) else { return Vec::new() };
    let holos = (code == "uk" && super::speak::usable(s, "holos")).then_some(HOLOS);
    let own = reader(s, code).or_else(|| holos.map(|_| m.id.as_str()));
    own.into_iter().chain(holos).collect()
}

/// The one of [`readers`] that is chosen: without a choice, one that is installed.
fn chosen_reader<'a>(s: &'a AppState, code: &str) -> Option<&'a str> {
    let all = readers(s, code);
    let offered = s.design.reader_offer.filter(|id| all.contains(id) && !super::setuprun::has(s, id));
    let wanted = if s.design.plain_uk { all.first() } else { all.last() }.copied();
    let installed = |id: &&str| super::setuprun::has(s, id);
    offered
        .or_else(|| wanted.filter(installed))
        .or_else(|| all.iter().copied().find(installed))
        .or_else(|| all.first().copied())
}

fn pick_reader(s: &mut AppState, id: &str) {
    s.design.plain_uk = id != HOLOS;
    s.design.reader_offer = [HOLOS, "dots"].into_iter().find(|known| *known == id);
}

/// [`chosen_reader`], when it has to be installed first.
fn missing_reader<'a>(s: &'a AppState, code: &str) -> Option<&'a str> {
    chosen_reader(s, code).filter(|id| !super::setuprun::has(s, id))
}

fn reader_name(id: &str) -> String {
    if id == HOLOS { "HolosTTS".to_owned() } else { part_name(id) }
}

fn part_name(id: &str) -> String {
    super::setuprun::component(id).map_or_else(|| id.to_owned(), super::setuprun::Component::label)
}

fn reads_language(s: &AppState, reader: &str, code: &str) -> String {
    let maker = model(s).map(|m| m.name.clone()).unwrap_or_default();
    tf("design.reads_language", &[("maker", &maker), ("model", &reader_name(reader)), ("lang", &lang::name(code))])
}

/// What the language list says beside `code`: the other model it takes, and how clearly it is spoken.
pub(super) fn language_tags(s: &AppState, p: Palette, code: &str) -> Vec<El> {
    let Some(m) = model(s) else { return Vec::new() };
    let with = reader(s, code).and_then(|_| chosen_reader(s, code)).map(|id| {
        let (name, reads) = (reader_name(id), reads_language(s, id, code));
        let (tone, help) = if missing_reader(s, code).is_some() {
            (Tone::Accent, format!("{reads}\n{}", tf("setup.card_missing_title", &[("name", &name)])))
        } else {
            (Tone::Neutral, reads)
        };
        badge(p, &format!("+ {name}"), tone).key(format!("reader-{code}")).help(help)
    });
    let clear = m.design_quality.get(code).and_then(|status| super::speak::clarity_badge(p, code, status));
    with.into_iter().chain(clear).collect()
}

fn omnivoice(s: &AppState) -> bool {
    model(s).is_some_and(|m| m.id == "omnivoice")
}

/// With those that need a model that is not installed yet.
pub fn languages(s: &AppState) -> Option<Vec<String>> {
    model(s).map(|m| m.design_languages.iter().chain(m.design_with.keys()).cloned().collect())
}

pub fn language(s: &AppState) -> String {
    let Some(langs) = languages(s) else { return "en".into() };
    let ok = |c: &str| langs.iter().any(|l| l == c);
    if ok(&s.design.language) {
        s.design.language.clone()
    } else if ok("en") {
        "en".into()
    } else {
        langs.first().cloned().unwrap_or_else(|| "en".into())
    }
}

pub fn set_language(s: &mut AppState, code: &str) {
    let was = language(s);
    s.design.language = code.to_owned();
    follow_language(s, &was);
}

fn pick_model(s: &mut AppState, id: &str) {
    let was = language(s);
    s.design.model = id.to_owned();
    follow_language(s, &was);
}

/// The sample sentence of the language before follows the language now; typed text stays.
fn follow_language(s: &mut AppState, was: &str) {
    s.design.reader_offer = None;
    let now = language(s);
    let text = s.design.text.text.trim();
    if now != was && (text.is_empty() || text == default_text(was)) {
        s.design.text = TextEdit::new(default_text(&now));
    }
}

/// What the model is told about the voice: free text, or OmniVoice's terms for OmniVoice.
fn description(s: &AppState) -> String {
    if !omnivoice(s) {
        return s.design.description.text.trim().to_owned();
    }
    let english = language(s) == "en";
    let whisper = whispering(s);
    let terms: Vec<&str> = OPTS
        .iter()
        .zip(s.design.picks)
        .filter(|(o, _)| **o != Opt::Accent || english)
        .filter(|(o, _)| **o != Opt::Pitch || !whisper)
        .map(|(o, i)| o.list().get(i).copied().unwrap_or(""))
        .filter(|v| !v.is_empty())
        .collect();
    terms.join(", ")
}

fn exact_stress(s: &AppState) -> bool {
    chosen_reader(s, &language(s)) == Some(HOLOS)
}

/// fastText's language identification model (lid.176, 176 languages, microseconds a line), which setup puts in
/// `<runtime>/models/lid`; without it there is no warning.
fn lid() -> Option<&'static fasttext::FastText> {
    static MODEL: std::sync::OnceLock<Option<fasttext::FastText>> = std::sync::OnceLock::new();
    MODEL.get_or_init(|| fasttext::FastText::load_model(lid_path()?).ok()).as_ref()
}

/// `[python] engine` is `<runtime>/engine/.venv/bin/python`, and in the App Store build `[paths] root` is the runtime.
fn lid_path() -> Option<PathBuf> {
    let toml: toml::Value = super::onboarding::runtime_toml_path().read_to_string().ok()?.parse().ok()?;
    if let Some(root) = toml.get("paths").and_then(|p| p.get("root")?.as_str()) {
        return Some(FullPath::full(root).ok()?.join("models/lid/lid.176.ftz").to_path_buf());
    }
    let engine = FullPath::full(toml.get("python")?.get("engine")?.as_str()?).ok()?;
    let runtime = std::iter::successors(Some(engine), FullPath::parent).nth(4)?;
    Some(runtime.join("models/lid/lid.176.ftz").to_path_buf())
}

/// Languages short texts are easily taken for one another.
fn close(a: &str, b: &str) -> bool {
    const PAIRS: &[(&str, &str)] = &[
        ("no", "da"),
        ("no", "nn"),
        ("hr", "sr"),
        ("hr", "bs"),
        ("sr", "bs"),
        ("cs", "sk"),
        ("id", "ms"),
        ("bg", "mk"),
        ("sr", "mk"),
        ("zh", "yue"),
        ("zh", "wuu"),
        ("gl", "pt"),
        ("ca", "es"),
    ];
    PAIRS.iter().any(|(x, y)| (*x == a && *y == b) || (*x == b && *y == a))
}

/// What fastText takes the text for, when it is sure (top language at 50 % or more).
fn text_language(text: &str) -> Option<String> {
    let line = text.split_whitespace().collect::<Vec<_>>().join(" ");
    if line.chars().filter(|c| c.is_alphabetic()).count() < 8 {
        return None;
    }
    let top = lid()?.predict(&line, 1, 0.5).into_iter().next()?;
    top.label.strip_prefix("__label__").map(str::to_owned)
}

/// The text looks like another language than the one picked.
fn text_warning(text: &str, code: &str) -> Option<String> {
    warning_for(&text_language(text)?, code)
}

fn warning_for(seen: &str, code: &str) -> Option<String> {
    if seen == code || close(seen, code) {
        return None;
    }
    Some(tf("design.text_language_warning", &[("seen", &lang::name(seen)), ("lang", &lang::name(code))]))
}

fn busy(s: &AppState) -> bool {
    s.design.pending.is_some() || s.design.saving.is_some()
}

/// A take is being made: Speak and Redub wait for it, as the engine would refuse them.
pub fn generating(s: &AppState) -> bool {
    s.design.pending.is_some()
}

pub(super) fn saving(s: &AppState) -> bool {
    s.design.saving.is_some() || s.design.deleting.is_some()
}

/// Another tab holds the engine's one generation slot.
fn other_job(s: &AppState) -> Option<String> {
    if s.speak.is_generating() {
        Some(t("design.busy_speak"))
    } else if s.redub.busy() {
        Some(t("design.busy_redub"))
    } else if s.book.running() {
        Some(t("design.busy_book"))
    } else if super::train::is_training(s) {
        Some(t("design.busy_training"))
    } else if super::book::finding_speakers(s) {
        Some(t("design.busy_finding_speakers"))
    } else {
        None
    }
}

fn can_generate(s: &AppState) -> bool {
    model(s).is_some()
        && missing_model(s).is_none()
        && missing_reader(s, &language(s)).is_none()
        && !busy(s)
        && other_job(s).is_none()
        && !s.design.text.text.trim().is_empty()
        && !too_long(s)
}

/// Over a longer run the voice made from a description drifts and the models add sounds of their own.
const MAX_SPEECH_S: f32 = 30.0;
/// dots.tts stopped before the end in 3 of 8 Ukrainian takes of 15 s and in none of 8 takes of 11 s.
const DOTS_MAX_SPEECH_S: f32 = 12.0;

fn max_speech_s(s: &AppState) -> f32 {
    if chosen_reader(s, &language(s)) == Some("dots") { DOTS_MAX_SPEECH_S } else { MAX_SPEECH_S }
}

fn too_long(s: &AppState) -> bool {
    speech_seconds(&s.design.text.text) > max_speech_s(s)
}

/// Words at Speak's pace; Chinese and Japanese, written without spaces, at five characters a second.
fn speech_seconds(text: &str) -> f32 {
    let dense = |c: &char| matches!(*c as u32, 0x3040..=0x30FF | 0x3400..=0x4DBF | 0x4E00..=0x9FFF | 0xF900..=0xFAFF);
    let chars = text.chars().filter(dense).count() as f32;
    let words = text.chars().map(|c| if dense(&c) { ' ' } else { c }).collect::<String>().split_whitespace().count();
    words as f32 / super::speak::WORDS_PER_S + chars / 5.0
}

fn cancel(s: &mut AppState) {
    if s.design.pending.is_some()
        && !s.design.cancelling
        && shell::request(s, "voices.design_cancel", json!({})).is_some()
    {
        s.design.cancelling = true;
    }
}

fn generate(s: &mut AppState) {
    if !can_generate(s) {
        return;
    }
    let Some(m) = model(s).map(|m| m.id.clone()) else { return };
    let params = json!({
        "model": m,
        "language": language(s),
        "text": s.design.text.text.trim(),
        "description": description(s),
        "exact_stress": exact_stress(s),
        "loudness": (lufs(s.design.volume) * 10.0).round() / 10.0,
    });
    playbar::stop_from(s, playbar::Source::Design);
    match shell::request(s, "voices.design", params) {
        Some(id) => {
            s.design.pending = Some(id);
            s.design.error = None;
        }
        None => s.design.error = Some(shell::engine_down(s, t("design.engine_down"))),
    }
}

fn list_takes(s: &mut AppState) {
    if s.design.listing.is_none() {
        s.design.listing = shell::request(s, "voices.design_takes", json!({}));
    }
}

fn take(s: &AppState, id: &str) -> Option<Take> {
    s.design.takes.iter().find(|t| t.id == id).cloned()
}

fn playing(s: &AppState, t: &Take) -> bool {
    s.playbar.now.as_ref().is_some_and(|n| n.path == t.path && n.status == playbar::Status::Playing)
}

fn play(s: &mut AppState, id: &str) {
    let Some(clip) = take(s, id) else { return };
    let code = clip.language.clone();
    let what = Said::new(move || tf("design.play_source", &[("lang", &lang::name(&code))]));
    let name = title(s, &clip);
    if let Err(e) = playbar::toggle(s, &clip.path, name, what, playbar::Source::Design) {
        s.design.error = Some(e);
    }
}

fn select(s: &mut AppState, id: &str) {
    if s.design.saving.is_some() {
        return;
    }
    let Some(t) = take(s, id) else { return };
    if greyed(s, &t).is_some() {
        return;
    }
    let mut name = TextEdit::new(title(s, &t));
    name.focused = true;
    s.design.selected = Some(id.to_owned());
    s.design.name = name;
}

fn forget(s: &mut AppState, params: Value) {
    if s.design.deleting.is_some() {
        return;
    }
    playbar::stop_from(s, playbar::Source::Design);
    match shell::request(s, "voices.design_delete", params) {
        Some(id) => {
            s.design.deleting = Some(id);
            s.design.confirm_clear = false;
            s.design.error = None;
        }
        None => s.design.error = Some(shell::engine_down(s, t("design.engine_down"))),
    }
}

fn open_folder(s: &mut AppState, id: &str) {
    let Some(t) = take(s, id) else { return };
    if let Err(e) = super::speak::reveal_file(&t.path) {
        shell::toast(s, Tone::Danger, e);
    }
}

pub(super) fn personal_files(s: &AppState) -> impl Iterator<Item = &PathBuf> {
    s.design.takes.iter().filter(|t| t.personal).flat_map(|t| [&t.path, &t.reference])
}

fn greyed(s: &AppState, t: &Take) -> Option<String> {
    licence::personal_only(s, Item::Take { not_commercial: t.not_commercial })
}

fn can_save(s: &AppState) -> bool {
    let clip = s.design.selected.as_deref().and_then(|id| take(s, id));
    clip.is_some_and(|t| greyed(s, &t).is_none()) && s.design.saving.is_none() && !s.design.name.text.trim().is_empty()
}

fn save(s: &mut AppState) {
    if !can_save(s) {
        return;
    }
    let Some(clip) = s.design.selected.clone().and_then(|id| take(s, &id)) else { return };
    let params = json!({
        "name": s.design.name.text.trim(),
        "reference_path": clip.reference,
        "language": clip.reference_language,
    });
    match shell::request(s, "voices.import", params) {
        Some(id) => {
            s.design.saving = Some(id);
            s.design.error = None;
        }
        None => s.design.error = Some(shell::engine_down(s, t("design.engine_down"))),
    }
}

fn take_from(v: &Value) -> Option<Take> {
    let str_of = |k: &str| v.get(k).and_then(Value::as_str).unwrap_or_default().to_owned();
    Some(Take {
        id: v.get("id")?.as_str()?.to_owned(),
        path: PathBuf::from(v.get("path")?.as_str()?),
        reference: PathBuf::from(v.get("reference")?.as_str()?),
        duration: v.get("duration_s").and_then(Value::as_f64).unwrap_or(0.0) as f32,
        model: str_of("model"),
        language: str_of("language"),
        reference_language: str_of(if v.get("reference_language").is_some() {
            "reference_language"
        } else {
            "language"
        }),
        description: str_of("description"),
        exact_stress: v.get("exact_stress").and_then(Value::as_bool).unwrap_or(false),
        when: str_of("when"),
        unclear: v.get("clear").and_then(Value::as_bool) == Some(false),
        not_commercial: v.get("not_commercial").and_then(Value::as_bool).unwrap_or(false),
        personal: v.get("licence").and_then(Value::as_str).is_none(),
    })
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    match msg {
        EngineMsg::Ready(_) => {
            s.design.listing = None;
            s.design.loaded = None;
            list_takes(s);
        }
        EngineMsg::Exited { .. } => {
            (s.design.listing, s.design.deleting) = (None, None);
            s.design.loaded = None;
            if busy(s) {
                s.design.pending = None;
                s.design.cancelling = false;
                s.design.saving = None;
                s.design.error = Some(t("design.engine_stopped"));
            }
        }
        EngineMsg::Response { id, result } if s.design.listing == Some(*id) || s.design.deleting == Some(*id) => {
            s.design.listing = None;
            let deleted = s.design.deleting.take().is_some();
            s.shell.slide |= deleted;
            if deleted && let Err(e) = result {
                s.design.error = Some(super::errors::say_or(e, &t("design.delete_failed")));
            }
            if let Ok(v) = result {
                let takes = v.get("takes").and_then(Value::as_array);
                s.design.takes = takes.map(|a| a.iter().filter_map(take_from).collect()).unwrap_or_default();
                if s.design.selected.as_ref().is_some_and(|id| !s.design.takes.iter().any(|t| &t.id == id)) {
                    s.design.selected = None;
                }
            }
        }
        EngineMsg::Response { id, result } if s.design.pending == Some(*id) => {
            s.design.pending = None;
            s.design.cancelling = false;
            match result.as_ref().map(take_from) {
                Ok(Some(clip)) => {
                    s.design.loaded = Some(clip.model.clone());
                    let id = clip.id.clone();
                    s.design.takes.retain(|x| x.id != id);
                    s.design.takes.insert(0, clip);
                    play(s, &id);
                }
                Ok(None) => s.design.error = Some(t("design.no_take")),
                Err(e) if e.code == "cancelled" => {}
                Err(e) => s.design.error = Some(super::errors::say_or(e, &t("design.make_failed"))),
            }
        }
        EngineMsg::Response { id, result } if s.design.saving == Some(*id) => {
            s.design.saving = None;
            match result.as_ref().map(|v| v.get("voice").and_then(VoiceInfo::from_json)) {
                Ok(Some(info)) => {
                    let id = info.id.clone();
                    s.shell.voices.retain(|v| v.id != id);
                    s.shell.voices.push(info);
                    super::voices::select(s, &id);
                    s.design.selected = None;
                    s.design.name = TextEdit::new("");
                    shell::refresh_voices(s);
                    shell::toast(s, Tone::Success, t("design.saved"));
                }
                Ok(None) => s.design.error = Some(t("design.no_voice")),
                Err(e) => s.design.error = Some(super::errors::say_or(e, &t("design.save_failed"))),
            }
        }
        _ => {}
    }
}

fn caption(p: &Palette, t: impl Into<String>) -> El {
    text(t.into()).font(ty::CAPTION).color(p.text_faint).wrap()
}

fn divider(p: &Palette, key: &str) -> El {
    el().key(format!("design-divider-{key}")).w_full().h(1.0).fill(p.well_rim)
}

/// A titled section: the name above, the control, what it does underneath.
fn line(p: &Palette, id: &str, label: &str, control: El, help: Option<String>) -> El {
    line_with(p, id, label, el(), control, help)
}

/// [`line`] with `aside` at the right end of the label's row.
fn line_with(p: &Palette, id: &str, label: &str, aside: El, control: El, help: Option<String>) -> El {
    col()
        .key(format!("design-section-{id}"))
        .w_full()
        .min_w(0.0)
        .gap(8.0)
        .child(
            row()
                .w_full()
                .justify_between()
                .center_y()
                .child(text(label.to_uppercase()).font(ty::OVERLINE).color(p.text_faint))
                .child(aside),
        )
        .child(control)
        .children(help.map(|h| caption(p, h)))
}

fn model_help(id: &str) -> String {
    match id {
        "omnivoice" => t("design.model_help_omnivoice"),
        "voxcpm" => t("design.model_help_voxcpm"),
        "qwen" => t("design.model_help_qwen"),
        _ => String::new(),
    }
}

/// The designers, installed or not; those for personal use only are last.
fn model_ids(s: &AppState) -> Vec<&'static str> {
    let installed = |id: &str| designers(s).iter().any(|m| m.id == id);
    let mut ids: Vec<_> =
        DESIGNERS.into_iter().filter(|id| installed(id) || not_installed(s).any(|n| n == *id)).collect();
    ids.sort_by_key(|id| !super::speak::usable(s, id));
    ids
}

fn model_control(s: &AppState, p: &Palette) -> El {
    let ids = model_ids(s);
    let personal: Vec<bool> = ids.iter().map(|id| !super::speak::usable(s, id)).collect();
    let chosen = missing_model(s).map(str::to_owned).or_else(|| model(s).map(|m| m.id.clone())).unwrap_or_default();
    let names: Vec<String> = ids.iter().map(|id| part_name(id)).collect();
    let names: Vec<&str> = names.iter().map(String::as_str).collect();
    let helps: Vec<String> =
        ids.iter().map(|id| licence::personal_only(s, Item::Model(id)).unwrap_or_else(|| model_help(id))).collect();
    let helps: Vec<&str> = helps.iter().map(String::as_str).collect();
    let at = ids.iter().position(|i| *i == chosen).unwrap_or(0);
    segmented_licensed(*p, "design-model", &names, &helps, &personal, at, move |s: &mut AppState, i| {
        if !busy(s)
            && let Some(id) = ids.get(i)
        {
            pick_model(s, id);
        }
    })
}

/// The greyed designers' reason as text: a tooltip needs a mouse.
fn greyed_reason(s: &AppState, p: &Palette) -> Option<El> {
    let greyed = designers(s).into_iter().find(|m| !super::speak::usable(s, &m.id))?;
    let why = licence::personal_only(s, Item::Model(&greyed.id))?;
    Some(caption(p, format!("{}: {why}", greyed.name)))
}

/// Which model reads the text, where it is not simply the one that makes the voice: what it does, or an offer to install
/// it.
fn reading_section(s: &AppState, p: &Palette) -> Option<El> {
    let code = language(s);
    let chosen = chosen_reader(s, &code)?;
    let ids: Vec<String> = readers(s, &code).into_iter().map(str::to_owned).collect();
    let names: Vec<String> = ids.iter().map(|id| reader_name(id)).collect();
    let names: Vec<&str> = names.iter().map(String::as_str).collect();
    let at = ids.iter().position(|id| id == chosen).unwrap_or(0);
    let control = segmented(*p, "design-reading", &names, at, move |s: &mut AppState, i| {
        if !busy(s)
            && let Some(id) = ids.get(i)
        {
            pick_reader(s, id);
        }
    });
    let maker = model(s).map(|m| m.name.clone()).unwrap_or_default();
    let own = reader(s, &code);
    let below = if missing_reader(s, &code).is_some() {
        let why = if own.is_some() { reads_language(s, chosen, &code) } else { String::new() };
        super::setuprun::install_card(s, *p, chosen, &why)
    } else if chosen == HOLOS {
        caption(p, tf("design.reading_help_holos", &[("model", &maker)]))
    } else if code != "uk" {
        caption(p, reads_language(s, chosen, &code))
    } else {
        let both = own.map_or_else(|| maker.clone(), |id| format!("{maker} + {}", part_name(id)));
        caption(p, tf("design.reading_help_omnivoice", &[("model", &both)]))
    };
    let body = col().w_full().gap(8.0).child(row().child(control)).child(below);
    Some(line(p, "reading", &t("design.reading"), body, None))
}

/// OmniVoice made only hiss for "very high pitch, whisper" (3 takes of 3): a whisper has no pitch to ask for.
fn whispering(s: &AppState) -> bool {
    s.design.picks[Opt::Style.slot()] == 1
}

fn option_control(s: &AppState, p: &Palette, o: Opt) -> El {
    let labels = o.labels();
    let labels: Vec<&str> = labels.iter().map(String::as_str).collect();
    let helps = match o {
        Opt::Style => vec![t("design.style_normal_help"), t("design.style_whispering_help")],
        _ => vec![t("design.any_help")],
    };
    let helps: Vec<&str> = helps.iter().map(String::as_str).collect();
    let slot = o.slot();
    segmented_help(*p, o.key(), &labels, &helps, s.design.picks[slot], move |s: &mut AppState, i| {
        if !busy(s) {
            s.design.picks[slot] = i;
        }
    })
}

fn voice_rows(s: &AppState, p: &Palette) -> El {
    if !omnivoice(s) {
        let field = kit::field(
            p,
            &s.design.description,
            "A deep, calm male voice, like a documentary narrator",
            |s: &mut AppState| &mut s.design.description,
        )
        .key("design-description");
        return line(p, "voice", &t("design.voice"), row().w_full().child(field), Some(t("design.describe_help")));
    }
    let sub = |o: Opt| {
        row()
            .key(format!("design-row-{}", o.id()))
            .w_full()
            .gap(12.0)
            .center_y()
            .child(text(o.name()).font(ty::LABEL).color(p.text_dim).w(64.0))
            .child(option_control(s, p, o))
    };
    let mut grid = col().w_full().gap(8.0);
    for o in [Opt::Gender, Opt::Age, Opt::Pitch, Opt::Style] {
        if o == Opt::Pitch && whispering(s) {
            continue;
        }
        grid = grid.child(sub(o));
    }
    if language(s) == "en" {
        grid = grid.child(sub(Opt::Accent));
    }
    line(p, "voice", &t("design.voice"), grid, Some(t("design.voice_help")))
}

fn loudness_row(s: &AppState, p: &Palette) -> El {
    let slider = Slider::new("design-loudness", t("design.loudness"), s.design.volume, VOLUME_RANGE.0, VOLUME_RANGE.1)
        .step(10.0)
        .decimals(0)
        .unit("%")
        .ends(t("design.quieter"), t("design.louder"))
        .on_change(|s, v| {
            if !busy(s) {
                s.design.volume = v;
            }
        })
        .build(*p);
    col().key("design-section-loudness").w_full().gap(8.0).child(slider).child(caption(p, t("design.loudness_help")))
}

fn labelled(p: &Palette, id: &str, label: &str, control: El) -> El {
    col()
        .key(format!("design-field-{id}"))
        .gap(8.0)
        .child(text(label.to_uppercase()).font(ty::OVERLINE).color(p.text_faint))
        .child(control)
}

fn model_section(s: &AppState, p: &Palette, language: Option<El>) -> El {
    let mut top = row().key("design-top").w_full().gap(40.0).justify_between();
    let mut top_help = None;
    if model_ids(s).len() > 1 {
        let id = missing_model(s).or_else(|| model(s).map(|m| m.id.as_str())).unwrap_or_default();
        top = top.child(labelled(p, "model", &t("design.model"), model_control(s, p)));
        top_help = Some(model_help(id));
    }
    let language = language.map(|chip| labelled(p, "language", &t("design.language"), chip).items_end());
    col()
        .key("design-section-model")
        .w_full()
        .min_w(0.0)
        .gap(8.0)
        .child(top.children(language))
        .children(top_help.map(|h| caption(p, h)))
        .children(greyed_reason(s, p))
}

fn form(s: &AppState, p: &Palette) -> El {
    let code = language(s);
    let lang_chip = lang::chip(p, "design-lang", &lang::label(&code), lang::Target::Design, !busy(s));
    let text_field = TextArea::new("design-text", &s.design.text, |s| &mut s.design.text)
        .placeholder(tf("design.text_placeholder", &[("lang", &lang::name(&code))]))
        .grow_lines(3, 10)
        .on_submit(generate)
        .build(*p)
        .key("design-text-well");
    let name = model(s).map(|m| m.id.clone()).unwrap_or_default();
    let loaded = omnivoice(s) || s.design.loaded.as_ref() == Some(&name);
    let label = match (s.design.pending.is_some(), loaded) {
        (false, _) => t("design.generate"),
        (true, true) => t("design.generating"),
        (true, false) => tf("design.generating_loading", &[("model", &part_name(&name))]),
    };
    let mut actions = row().w_full().justify_center().gap(12.0).pt(4.0).child(
        Button::new(label)
            .primary()
            .large()
            .key("design-generate")
            .help(
                other_job(s)
                    .or_else(|| {
                        let name = part_name(missing_reader(s, &code)?);
                        Some(tf("setup.card_missing_title", &[("name", &name)]))
                    })
                    .unwrap_or_else(|| t("design.generate_help")),
            )
            .disabled(!can_generate(s))
            .on_press(generate)
            .build(*p)
            .min_w(280.0),
    );
    if s.design.pending.is_some() {
        actions = actions.child(
            Button::new(if s.design.cancelling { t("design.cancelling") } else { t("design.cancel") })
                .secondary()
                .large()
                .icon(&icons::CLOSE)
                .key("design-cancel")
                .help(t("design.cancel_help"))
                .disabled(s.design.cancelling)
                .on_press(cancel)
                .build(*p),
        );
    }
    let mut sections: Vec<(&str, El)> = vec![("model", model_section(s, p, Some(lang_chip)))];
    sections.extend(reading_section(s, p).map(|e| ("reading", e)));
    sections.push(("voice", voice_rows(s, p)));
    sections.push(("loudness", loudness_row(s, p)));
    let mut text_block = col().w_full().gap(8.0).child(row().w_full().child(text_field));
    if let Some(w) = text_warning(&s.design.text.text, &code) {
        text_block = text_block.child(kit::notice(p, Tone::Warning, &w).key("design-text-warning"));
    }
    if too_long(s) {
        let seconds = format!("{}", max_speech_s(s));
        let note = tf("design.too_long", &[("seconds", &seconds)]);
        text_block = text_block.child(kit::notice(p, Tone::Warning, &note).key("design-too-long"));
    }
    let estimate = super::speak::speech_estimate(&s.design.text.text).unwrap_or_default();
    sections.push((
        "text",
        line_with(
            p,
            "text",
            &t("design.text"),
            text(estimate).font(ty::CAPTION).color(p.text_faint),
            text_block,
            Some(t("design.text_help")),
        ),
    ));
    let mut card = kit::card(p).key("design-form").gap(18.0).padding(22.0);
    for (i, (key, sec)) in sections.into_iter().enumerate() {
        if i > 0 {
            card = card.child(divider(p, key));
        }
        card = card.child(sec);
    }
    card.child(divider(p, "actions")).child(actions)
}

fn summary(clip: &Take) -> String {
    let d = clip.description.trim();
    if d.is_empty() {
        return t("design.random_voice");
    }
    let mut c = d.chars();
    c.next().map_or_else(String::new, |f| f.to_uppercase().collect::<String>() + c.as_str())
}

/// "Male, elderly #3": takes with the same description are numbered from the oldest.
fn title(s: &AppState, clip: &Take) -> String {
    let base = summary(clip);
    let at = s.design.takes.iter().position(|x| x.id == clip.id).unwrap_or(0);
    let n = s.design.takes[at..].iter().filter(|x| summary(x) == base).count();
    format!("{base} #{n}")
}

fn take_row(s: &AppState, p: &Palette, clip: &Take) -> El {
    let id = clip.id.clone();
    let on = playing(s, clip);
    let play_id = id.clone();
    let play = row()
        .key(format!("design-play-{id}"))
        .role("button")
        .label(if on { t("design.pause") } else { t("design.play") })
        .focusable(true)
        .size(34.0, 34.0)
        .center()
        .radius(17.0)
        .fill(if on { p.accent.alpha(0.22) } else { p.well })
        .border(1.0, p.accent.alpha(0.35))
        .hover(p.glass_hover)
        .motion(motion::UI)
        .on_press(move |s: &mut AppState| play(s, &play_id))
        .child(icon_el(if on { &icons::PAUSE } else { &icons::PLAY }, 14.0, p.accent));
    let model_name =
        s.shell.speech_models.iter().find(|m| m.id == clip.model).map_or(clip.model.clone(), |m| m.name.clone());
    let mut meta = Vec::new();
    if !clip.when.is_empty() {
        meta.push(clip.when.clone());
    }
    meta.extend([model_name, lang::name(&clip.language), format!("{:.1} s", clip.duration)]);
    if clip.exact_stress {
        meta.push(t("design.take_holos_stress"));
    }
    if clip.unclear {
        meta.push(t("design.take_unclear"));
    }
    let meta = meta.join(" · ");
    let why = greyed(s, clip);
    let no_export = why.clone().or_else(|| licence::personal_only(s, Item::TakeFile { personal: clip.personal }));
    let chosen = s.design.selected.as_deref() == Some(clip.id.as_str()) && why.is_none();
    let pick_id = id.clone();
    let mut r = row().key(format!("design-take-{id}")).w_full().gap(12.0).center_y().child(play).child(
        col()
            .grow(1.0)
            .min_w(0.0)
            .gap(2.0)
            .child(
                text(title(s, clip))
                    .key("design-take-name")
                    .font(ty::LABEL)
                    .color(p.text)
                    .opacity(if why.is_some() { licence::GREYED } else { 1.0 })
                    .truncate(),
            )
            .child(text(meta).font(ty::CAPTION).color(p.text_dim).wrap())
            .children(
                no_export
                    .clone()
                    .map(|why| row().pt(2.0).child(licence::personal_note(*p, format!("design-personal-{id}"), why))),
            ),
    );
    if !chosen {
        let mut keep = Button::new(t("design.keep"))
            .secondary()
            .small()
            .key(format!("design-keep-{id}"))
            .disabled(s.design.saving.is_some() || why.is_some())
            .on_press(move |s: &mut AppState| select(s, &pick_id));
        if let Some(why) = &why {
            keep = keep.help(why.clone());
        }
        r = r.child(keep.build(*p));
    }
    let folder_id = id.clone();
    let menu = super::formats::Menu {
        anchor: format!("design-export-{id}"),
        src: clip.path.clone(),
        audio: clip.path.clone(),
        video: None,
        duration_s: clip.duration,
        sidecar: FullPath::full(&clip.path).ok().and_then(|p| p.parent()).map(|d| d.join("take.json").to_path_buf()),
        lines: None,
    };
    r = r.child(super::formats::export_button(*p, menu, false, no_export)).child(super::components::icon_button(
        *p,
        &format!("design-folder-{id}"),
        &icons::FOLDER,
        &t("design.show_files"),
        move |s: &mut AppState| open_folder(s, &folder_id),
    ));
    let trash_id = id.clone();
    r = r.child(super::components::icon_button_if(
        *p,
        &format!("design-delete-{id}"),
        &icons::TRASH,
        &t("design.delete_take"),
        s.design.deleting.is_none(),
        move |s: &mut AppState| forget(s, json!({"id": trash_id})),
    ));
    let mut c = col()
        .key(format!("design-take-row-{id}"))
        .w_full()
        .gap(10.0)
        .padding(10.0)
        .radius(radius::CONTROL)
        .fill(if chosen { p.accent.alpha(0.08) } else { Color::TRANSPARENT })
        .child(r);
    if chosen {
        let name =
            kit::submit_field(p, &s.design.name, &t("design.name_voice"), |s: &mut AppState| &mut s.design.name, save)
                .key("design-name");
        c = c.child(
            row()
                .key("design-keep-row")
                .w_full()
                .gap(8.0)
                .center_y()
                .child(name)
                .child(
                    Button::new(t("design.cancel"))
                        .ghost()
                        .small()
                        .key("design-keep-cancel")
                        .disabled(s.design.saving.is_some())
                        .on_press(|s: &mut AppState| s.design.selected = None)
                        .build(*p),
                )
                .child(
                    Button::new(if s.design.saving.is_some() { t("design.saving") } else { t("design.save_voice") })
                        .primary()
                        .small()
                        .key("design-save")
                        .disabled(!can_save(s))
                        .on_press(save)
                        .build(*p),
                ),
        );
    }
    c
}

fn takes(s: &AppState, p: &Palette) -> El {
    let mut list = col().key("design-take-list").w_full().gap(2.0);
    for clip in &s.design.takes {
        list = list.child(take_row(s, p, clip));
    }
    let head = row()
        .w_full()
        .gap(8.0)
        .center_y()
        .child(text(t("design.takes")).font(ty::TITLE).color(p.text).grow(1.0))
        .child(
            Button::new(t("design.clear_all"))
                .secondary()
                .small()
                .icon(&icons::TRASH)
                .key("design-clear")
                .disabled(s.design.deleting.is_some())
                .on_press(|s: &mut AppState| s.design.confirm_clear = true)
                .build(*p),
        );
    let mut card = kit::card(p).key("design-takes").gap(10.0).child(head).child(caption(p, t("design.takes_help")));
    if s.design.confirm_clear {
        let n = s.design.takes.len();
        card = card.child(
            row()
                .key("design-clear-confirm")
                .w_full()
                .gap(10.0)
                .padding(12.0)
                .center_y()
                .radius(radius::CONTROL)
                .fill(p.bad.alpha(0.12))
                .border(1.0, p.bad.alpha(0.35))
                .child(
                    text(tn("design.clear_ask", n as u64, &[]))
                        .font(ty::BODY)
                        .color(p.text)
                        .grow(1.0)
                        .min_w(0.0)
                        .wrap(),
                )
                .child(
                    Button::new(t("design.cancel"))
                        .ghost()
                        .small()
                        .key("design-clear-cancel")
                        .on_press(|s: &mut AppState| s.design.confirm_clear = false)
                        .build(*p),
                )
                .child(
                    Button::new(t("design.delete_all"))
                        .danger()
                        .small()
                        .key("design-clear-yes")
                        .on_press(|s: &mut AppState| forget(s, json!({"all": true})))
                        .build(*p),
                ),
        );
    }
    card.child(list)
}

pub fn view(s: &AppState, cx: &mut rune::Cx<AppState>) -> El {
    let p = super::theme::palette(s, cx);
    let mut body = col().w_full().gap(18.0).child(kit::header(&p, &t("design.title"), &t("design.subtitle")));
    if designers(s).is_empty() {
        let none_installed = s.shell.components.is_some() && !DESIGNERS.iter().any(|c| super::setuprun::has(s, c));
        if shell::engine_ready(s) || none_installed {
            for id in DESIGNERS.into_iter().filter(|id| super::speak::usable(s, id)) {
                body = body.child(super::setuprun::install_card(s, p, id, &t("design.needed_for")));
            }
        } else {
            body = body.child(kit::notice(&p, Tone::Neutral, &shell::engine_down(s, t("design.waiting_engine"))));
        }
        return kit::page(body);
    }
    body = match missing_model(s) {
        Some(id) => body
            .child(kit::card(&p).key("design-form").padding(22.0).child(model_section(s, &p, None)))
            .child(super::setuprun::install_card(s, p, id, &t("design.needed_for"))),
        None => body.child(form(s, &p)),
    };
    if let Some(err) = &s.design.error {
        body = body.child(kit::notice(&p, Tone::Danger, err).key("design-error"));
    }
    if !s.design.takes.is_empty() {
        body = body.child(takes(s, &p));
    }
    kit::page(body)
}

pub static ICON: rune::Icon = rune::Icon {
    name: "design",
    view: 16.0,
    body: concat!(
        r#"<g fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">"#,
        r#"<path d="M2 7V9.6M4.6 4.8V11.8M7.2 3V13.6M9.8 7.4V12.2"/>"#,
        r#"<path d="M12.6 1.6L13.3 3.7L15.4 4.4L13.3 5.1L12.6 7.2L11.9 5.1L9.8 4.4L11.9 3.7Z"/>"#,
        "</g>"
    ),
};

fn models(s: &mut AppState, ids: &[&str]) {
    s.shell.speech_models = ids
        .iter()
        .map(|id| {
            let (name, langs): (&str, &[&str]) = match *id {
                "omnivoice" => ("OmniVoice", &["de", "en", "es", "fr", "pl", "uk"]),
                "voxcpm" => ("VoxCPM2", &["de", "en", "es", "fr", "pl", "zh"]),
                "zonos" => ("ZONOS3-Mini", &["de", "en", "es", "fr", "pl", "uk"]),
                "qwen" => ("Qwen3-TTS", &["de", "en", "es", "fr", "zh"]),
                "dots" => ("dots.tts", &["de", "en", "es", "fr", "pl", "uk"]),
                _ => ("Chatterbox", &["en", "de"]),
            };
            SpeechModel {
                id: (*id).into(),
                name: name.into(),
                languages: langs.iter().map(|l| (*l).to_string()).collect(),
                auto: Vec::new(),
                quality: Default::default(),
                speed: 0.0,
                design: DESIGNERS.contains(id),
                design_languages: match *id {
                    "voxcpm" | "qwen" if ids.contains(&"dots") => {
                        langs.iter().chain(&["cy", "uk"]).map(|l| (*l).to_string()).collect()
                    }
                    "omnivoice" | "voxcpm" | "qwen" => langs.iter().map(|l| (*l).to_string()).collect(),
                    _ => Vec::new(),
                },
                design_with: if matches!(*id, "voxcpm" | "qwen") {
                    [("cy", "dots"), ("uk", "dots")].map(|(l, m)| (l.to_owned(), m.to_owned())).into()
                } else {
                    Default::default()
                },
                design_quality: ["cy", "de", "en", "es", "fr", "pl", "uk", "zh"]
                    .map(|l| (l.to_owned(), if l == "cy" { "weak" } else { "good" }.to_owned()))
                    .into(),
                marks: Vec::new(),
            }
        })
        .collect();
}

fn demo_take(n: usize, model: &str, language: &str, description: &str, stress: bool) -> Take {
    Take {
        id: format!("take-{n}"),
        path: PathBuf::from(format!("/tmp/design/take-{n}/speech.wav")),
        reference: PathBuf::from(format!("/tmp/design/take-{n}/voice.wav")),
        duration: 4.2 + n as f32 * 0.4,
        model: model.into(),
        language: language.into(),
        reference_language: language.into(),
        description: description.into(),
        exact_stress: stress,
        when: format!("2026-11-29 00:1{n}:0{n}"),
        unclear: false,
        not_commercial: model == "omnivoice",
        personal: true,
    }
}

fn scene_base(s: &mut AppState) {
    super::voices::scenes()[0].1(s);
    s.screen = crate::state::Screen::Design;
    s.design = DesignState::default();
    models(s, &["omnivoice", "voxcpm", "chatterbox", "zonos", "dots", "qwen"]);
}

pub(super) fn scene_omnivoice(s: &mut AppState) {
    scene_base(s);
    s.design.picks = [2, 4, 2, 2, 0];
}

fn scene_voxcpm(s: &mut AppState) {
    scene_base(s);
    pick_model(s, "voxcpm");
    s.design.description = TextEdit::new("A low, husky female voice, confident, like a late-night radio host");
}

fn scene_ukrainian(s: &mut AppState) {
    scene_base(s);
    set_language(s, "uk");
    s.design.picks = [1, 5, 2, 0, 0];
}

fn scene_generating(s: &mut AppState) {
    scene_voxcpm(s);
    s.design.pending = Some(1);
}

pub(super) fn scene_takes(s: &mut AppState) {
    scene_ukrainian(s);
    s.design.takes = vec![
        demo_take(4, "omnivoice", "uk", "male, elderly, low pitch", true),
        demo_take(3, "omnivoice", "uk", "male, elderly, low pitch", true),
        demo_take(2, "voxcpm", "en", "A deep, calm male voice, like a documentary narrator", false),
        demo_take(1, "omnivoice", "en", "", false),
    ];
}

pub(super) fn scene_takes_of_both_modes(s: &mut AppState) {
    scene_takes(s);
    let made = demo_take(5, "voxcpm", "en", "A bright young woman, quick and cheerful", false);
    s.design.takes.insert(0, Take { personal: false, ..made });
}

fn scene_keep(s: &mut AppState) {
    scene_takes(s);
    s.design.selected = Some("take-2".into());
    s.design.name = TextEdit::new("Narrator");
}

fn scene_whisper(s: &mut AppState) {
    scene_omnivoice(s);
    s.design.picks[Opt::Style.slot()] = 1;
}

fn scene_clear(s: &mut AppState) {
    scene_takes(s);
    s.design.confirm_clear = true;
}

fn scene_wrong_text(s: &mut AppState) {
    scene_omnivoice(s);
    s.design.text =
        TextEdit::new("Привіт! Це мій новий голос.\nВін читає цей текст українською, хоча мова вибрана англійська.");
}

fn scene_error(s: &mut AppState) {
    scene_voxcpm(s);
    s.design.error = Some("VoxCPM2 does not speak Ukrainian. Choose another model.".into());
}

fn without(s: &mut AppState, missing: &[&str]) {
    let all = DESIGNERS.into_iter().chain(["dots", HOLOS]);
    s.shell.components = Some(all.filter(|id| !missing.contains(id)).map(str::to_owned).collect());
}

fn scene_reader(s: &mut AppState) {
    scene_voxcpm(s);
    set_language(s, "cy");
}

fn scene_reader_missing(s: &mut AppState) {
    scene_base(s);
    models(s, &["omnivoice", "voxcpm"]);
    without(s, &["dots", HOLOS]);
    pick_model(s, "voxcpm");
    set_language(s, "uk");
}

fn scene_languages(s: &mut AppState) {
    scene_reader_missing(s);
    lang::open_design(s);
}

fn scene_holos_missing(s: &mut AppState) {
    scene_ukrainian(s);
    without(s, &[HOLOS]);
    pick_reader(s, HOLOS);
}

fn scene_holos_alone(s: &mut AppState) {
    scene_reader_missing(s);
    without(s, &["dots"]);
}

fn scene_voxcpm_missing(s: &mut AppState) {
    scene_base(s);
    models(s, &["omnivoice"]);
    without(s, &["voxcpm", "dots"]);
    pick_model(s, "voxcpm");
}

fn scene_not_installed(s: &mut AppState) {
    scene_base(s);
    models(s, &["chatterbox"]);
    s.shell.components = Some(vec!["speech".into(), "chatterbox".into()]);
}

pub fn scenes() -> &'static [super::Scene] {
    &[
        ("design-omnivoice", scene_omnivoice),
        ("design-voxcpm", scene_voxcpm),
        ("design-ukrainian", scene_ukrainian),
        ("design-generating", scene_generating),
        ("design-takes", scene_takes),
        ("design-keep", scene_keep),
        ("design-clear", scene_clear),
        ("design-whisper", scene_whisper),
        ("design-wrong-text", scene_wrong_text),
        ("design-error", scene_error),
        ("design-reader", scene_reader),
        ("design-reader-missing", scene_reader_missing),
        ("design-languages", scene_languages),
        ("design-holos-missing", scene_holos_missing),
        ("design-holos-alone", scene_holos_alone),
        ("design-voxcpm-missing", scene_voxcpm_missing),
        ("design-not-installed", scene_not_installed),
    ]
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[
    shell::Asked {
        what: "a take",
        ask: |s| s.design.pending = Some(7),
        asks: |s| s.design.pending.is_some(),
        waits: Some("modules.busy_speech"),
    },
    shell::Asked {
        what: "a take saved as a voice",
        ask: |s| s.design.saving = Some(7),
        asks: |s| s.design.saving.is_some(),
        waits: Some("modules.busy_saving"),
    },
    shell::Asked {
        what: "a take deleted",
        ask: |s| s.design.deleting = Some(7),
        asks: |s| s.design.deleting.is_some(),
        waits: Some("modules.busy_saving"),
    },
    shell::Asked {
        what: "the takes",
        ask: |s| s.design.listing = Some(7),
        asks: |s| s.design.listing.is_some(),
        waits: None,
    },
];

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::Path;

    #[test]
    fn a_text_over_thirty_seconds_of_speech_is_not_read() {
        let words = |n: usize| vec!["word"; n].join(" ");
        let over = |text: &str| speech_seconds(text) > MAX_SPEECH_S;
        assert!(!over(&words(77)));
        assert!(over(&words(79)));
        assert!(!over(&"声".repeat(150)));
        assert!(over(&"声".repeat(151)));
        assert!(over(&format!("{} {}", "声".repeat(100), words(30))), "Japanese with Latin words");
    }

    fn state(ids: &[&str]) -> AppState {
        let mut s = AppState::default();
        models(&mut s, ids);
        s
    }

    #[test]
    fn omnivoice_is_the_default_and_voxcpm_the_next() {
        let s = state(&["omnivoice", "voxcpm", "chatterbox"]);
        assert_eq!(model(&s).map(|m| m.id.as_str()), Some("omnivoice"));
        let s = state(&["voxcpm", "chatterbox"]);
        assert_eq!(model(&s).map(|m| m.id.as_str()), Some("voxcpm"));
        let s = state(&["chatterbox", "zonos", "dots"]);
        assert!(model(&s).is_none());
        let mut s = state(&["omnivoice", "voxcpm"]);
        pick_model(&mut s, "voxcpm");
        assert_eq!(model(&s).map(|m| m.id.as_str()), Some("voxcpm"));
    }

    #[test]
    fn the_language_follows_the_model() {
        let mut s = state(&["omnivoice", "voxcpm"]);
        pick_model(&mut s, "voxcpm");
        set_language(&mut s, "zh");
        assert_eq!(language(&s), "zh");
        assert_eq!(s.design.text.text, default_text("zh"));
        pick_model(&mut s, "omnivoice");
        assert_eq!(language(&s), "en");
        assert_eq!(s.design.text.text, default_text("en"));
    }

    #[test]
    fn dots_tts_reads_a_shorter_text_than_the_designers() {
        let mut s = state(&["voxcpm", "dots"]);
        without(&mut s, &[]);
        s.design.text = TextEdit::new(vec!["word"; 40].join(" "));
        set_language(&mut s, "de");
        assert!(can_generate(&s), "VoxCPM2 reads German itself");
        set_language(&mut s, "cy");
        assert!(too_long(&s) && !can_generate(&s), "dots.tts reads Welsh");
        s.design.text = TextEdit::new(vec!["word"; 30].join(" "));
        assert!(can_generate(&s));
    }

    #[test]
    fn a_language_that_needs_dots_tts_waits_for_it() {
        let mut s = state(&["voxcpm", "dots"]);
        without(&mut s, &[]);
        set_language(&mut s, "cy");
        s.design.text = TextEdit::new("Helo");
        assert_eq!((language(&s).as_str(), chosen_reader(&s, "cy")), ("cy", Some("dots")));
        assert!(can_generate(&s));
        models(&mut s, &["voxcpm"]);
        without(&mut s, &["dots"]);
        assert_eq!((language(&s).as_str(), missing_reader(&s, "cy")), ("cy", Some("dots")));
        assert!(!can_generate(&s));
        set_language(&mut s, "de");
        assert_eq!(chosen_reader(&s, "de"), None);
        assert!(can_generate(&s));
    }

    #[test]
    fn either_reader_is_enough_for_ukrainian() {
        for (model, own) in [("voxcpm", "dots"), ("omnivoice", "omnivoice")] {
            let mut s = state(&["omnivoice", "voxcpm"]);
            pick_model(&mut s, model);
            set_language(&mut s, "uk");
            let mut reads = |missing: &[&str], pick: Option<&str>| {
                (s.design.plain_uk, s.design.reader_offer) = (false, None);
                without(&mut s, missing);
                if let Some(id) = pick {
                    pick_reader(&mut s, id);
                }
                (chosen_reader(&s, "uk").unwrap().to_owned(), can_generate(&s), exact_stress(&s))
            };
            assert_eq!(reads(&[], None), (HOLOS.into(), true, true));
            assert_eq!(reads(&[], Some(own)), (own.into(), true, false));
            assert_eq!(reads(&[HOLOS], None), (own.into(), true, false), "what is installed, without a choice");
            assert_eq!(reads(&[HOLOS], Some(HOLOS)), (HOLOS.into(), false, true));
            if model == "voxcpm" {
                assert_eq!(reads(&["dots"], None), (HOLOS.into(), true, true));
                assert_eq!(reads(&["dots"], Some("dots")), ("dots".into(), false, false));
                assert_eq!(reads(&["dots", HOLOS], None), ("dots".into(), false, false));
            }
        }
    }

    #[test]
    fn a_designer_that_is_not_installed_can_be_chosen_to_install_it() {
        let mut s = state(&["omnivoice"]);
        assert_eq!((model_ids(&s).len(), missing_model(&s)), (1, None), "before the engine has said what is there");
        without(&mut s, &["voxcpm"]);
        assert_eq!(model_ids(&s), ["omnivoice", "voxcpm"]);
        assert_eq!(missing_model(&s), None);
        pick_model(&mut s, "voxcpm");
        assert_eq!(missing_model(&s), Some("voxcpm"));
        assert!(!can_generate(&s));
        models(&mut s, &["omnivoice", "voxcpm"]);
        without(&mut s, &[]);
        assert_eq!((missing_model(&s), model(&s).map(|m| m.id.as_str())), (None, Some("voxcpm")));
    }

    #[test]
    fn typed_text_stays_when_the_language_changes() {
        let mut s = state(&["omnivoice"]);
        s.design.text = TextEdit::new("My own words");
        set_language(&mut s, "uk");
        assert_eq!(s.design.text.text, "My own words");
        s.design.text = TextEdit::new("");
        set_language(&mut s, "de");
        assert_eq!(s.design.text.text, "");
    }

    #[test]
    fn omnivoice_hears_its_own_terms() {
        let mut s = state(&["omnivoice", "voxcpm"]);
        assert_eq!(description(&s), "");
        s.design.picks = [2, 5, 1, 2, 1];
        assert_eq!(description(&s), "female, elderly, british accent, whisper");
        set_language(&mut s, "uk");
        assert_eq!(description(&s), "female, elderly, whisper");
        s.design.picks[Opt::Style.slot()] = 0;
        assert_eq!(description(&s), "female, elderly, very low pitch");
        s.design.description = TextEdit::new("  a warm voice ");
        pick_model(&mut s, "voxcpm");
        assert_eq!(description(&s), "a warm voice");
    }

    #[test]
    fn generate_needs_text_and_no_running_request() {
        let mut s = state(&["omnivoice"]);
        assert!(can_generate(&s));
        s.design.text = TextEdit::new("  ");
        assert!(!can_generate(&s));
        s.design.text = TextEdit::new("Hi");
        s.design.pending = Some(3);
        assert!(!can_generate(&s));
        assert!(!can_generate(&state(&["chatterbox"])));
    }

    #[test]
    fn the_volume_is_sent_as_lufs() {
        assert_eq!(lufs(100.0), -23.0);
        assert!((lufs(50.0) + 33.0).abs() < 1e-4);
        assert!((lufs(150.0) + 17.15).abs() < 0.01);
    }

    #[test]
    fn the_choices_come_back_after_a_restart() {
        let mut d = DesignState {
            model: "voxcpm".into(),
            language: "pl".into(),
            plain_uk: true,
            volume: 130.0,
            ..Default::default()
        };
        d.picks = [2, 5, 1, 2, 1];
        d.text = TextEdit::new("Dzień dobry");
        d.description = TextEdit::new("a warm voice");
        let saved = choices(&d);
        let mut back = DesignState::default();
        restore(&mut back, &saved);
        assert_eq!(choices(&back), saved);
        restore(&mut back, &json!({"picks": [99, 1], "volume": 10}));
        assert_eq!(back.picks[..2], [0, 1]);
        assert_eq!(back.volume, VOLUME_RANGE.0);
    }

    #[test]
    fn another_language_is_named() {
        assert!(warning_for("en", "es").is_some_and(|w| w.contains("English") && w.contains("Spanish")));
        assert!(warning_for("uk", "uk").is_none());
        assert!(warning_for("da", "no").is_none());
        assert!(warning_for("ru", "uk").is_some_and(|w| w.contains("Russian")));
    }

    #[test]
    fn fasttext_names_the_language_when_setup_installed_it() {
        if lid().is_none() {
            return;
        }
        assert_eq!(text_language("i like eating bread").as_deref(), Some("en"));
        assert_eq!(text_language("Это мой новый голос").as_deref(), Some("ru"));
        assert_eq!(text_language("Це мій новий голос, привіт").as_deref(), Some("uk"));
        assert_eq!(text_language("OK"), None);
    }

    #[test]
    fn the_engine_reply_becomes_a_take() {
        let v = json!({"id": "20261128-1", "path": "/d/design/a/speech.wav", "reference": "/d/design/a/voice.wav",
            "duration_s": 5.7, "model": "omnivoice", "language": "uk", "description": "male", "exact_stress": true});
        let t = take_from(&v).unwrap();
        assert_eq!(t.path, Path::new("/d/design/a/speech.wav"));
        assert_eq!(t.reference, Path::new("/d/design/a/voice.wav"));
        assert!(t.exact_stress && t.language == "uk");
        assert!(t.personal, "an older take does not say its licence");
        for (licence, personal) in [(json!(null), true), (json!("MVX-0427193"), false)] {
            let mut v = v.clone();
            v["licence"] = licence;
            assert_eq!(take_from(&v).unwrap().personal, personal);
        }
        assert_eq!(summary(&t), "Male");
        let mut s = state(&["omnivoice"]);
        s.design.takes = vec![
            demo_take(3, "omnivoice", "en", "male", false),
            demo_take(2, "omnivoice", "en", "female", false),
            demo_take(1, "omnivoice", "en", "male", false),
        ];
        let titles: Vec<String> = s.design.takes.iter().map(|t| title(&s, t)).collect();
        assert_eq!(titles, ["Male #2", "Female #1", "Male #1"]);
        assert!(take_from(&json!({"path": "/a.wav"})).is_none());
    }

    #[test]
    fn keeping_saves_the_designed_clip() {
        let mut s = state(&["omnivoice"]);
        s.design.takes = vec![demo_take(1, "omnivoice", "uk", "", true)];
        select(&mut s, "take-1");
        assert_eq!(s.design.name.text, "Random voice #1");
        assert!(can_save(&s));
        s.design.name = TextEdit::new(" ");
        assert!(!can_save(&s));
        assert_eq!(summary(&s.design.takes[0]), "Random voice");
    }
}
