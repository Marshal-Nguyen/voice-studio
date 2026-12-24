//! Speak screen: type text, press Generate, hear it in your voice while it is still being made.

use super::components::{
    Button, Slider, TextArea, Tone, accent_glass, badge, dropdown_chip, empty_state, glass_card, glass_edge,
    glass_panel, icon_button, icon_button_if, icon_el, icons, progress_bar, section_panel, segmented_fill,
    segmented_help, status_dot,
};
use super::lang;
use super::licence::{self, Item};
use super::playbar;
use super::shell::{self, EngineStatus, VoiceInfo};
use super::theme::{self, Palette, motion, ty};
use super::trash;
use crate::engine::EngineMsg;
use crate::engine::protocol::{self, EngineError, EngineEvent, NativeVoice, Quality, TtsChunk, TtsStarted};
use crate::i18n::{Said, t, tf, tn};
use crate::state::{AppState, Screen};
use rune::{Align, Color, Cx, El, Key, KeyEvent, ScrollSpec, Side, TextEdit, Tx, col, el, row, text};
use serde_json::{Value, json};
use std::collections::HashMap;
use std::path::{Path, PathBuf};

#[cfg(not(target_os = "macos"))]
use crate::engine::path;
use crate::engine::path::{FullPath, Refused};

#[derive(Clone, Debug)]
#[allow(dead_code)]
pub struct Take {
    pub id: u64,
    /// For a result saved before sidecars: its file name.
    pub text: String,
    pub voice: String,
    pub path: PathBuf,
    /// A WAV of it to play. A loaded result in another format has none until its play button asks `outputs.play`
    /// (this is the saved file meanwhile).
    pub play: PathBuf,
    pub duration_s: f32,
    /// `None` for a result saved before sidecars.
    pub elapsed_s: Option<f32>,
    /// Unix seconds.
    pub created: f64,
    pub personal: bool,
}

impl Take {
    pub fn from_entry(id: u64, e: protocol::OutputEntry) -> Take {
        let personal = e.personal();
        let text = e.text.filter(|t| !t.trim().is_empty() && !e.legacy).unwrap_or_else(|| e.name.clone());
        let play = e.path_play.filter(|p| !p.as_os_str().is_empty()).unwrap_or_else(|| e.path.clone());
        Take {
            id,
            text,
            voice: e.voice_name.unwrap_or_default(),
            path: e.path,
            play,
            duration_s: e.duration_s.unwrap_or(0.0),
            elapsed_s: e.elapsed_s,
            created: e.created,
            personal,
        }
    }
}

#[derive(Clone, Debug)]
struct Active {
    /// The `tts.generate` request; its answer carries the job id.
    req: u64,
    job: Option<String>,
    started: f64,
    chunks: usize,
    /// Segments expected: the engine's number when it tells us (`exact`), else an estimate from the text.
    total: usize,
    exact: bool,
    /// Characters per segment from `tts.generate`: the weights for progress and the buffering estimate.
    seg_chars: Vec<u32>,
    audio_s: f32,
    /// Generation seconds per audio second from the latest chunk; 0 = unknown.
    rtf: f32,
    held: Vec<PathBuf>,
    audible: bool,
    /// `play()` has been called for this job (later segments use `enqueue`).
    began: bool,
    text: String,
    voice: String,
    /// The voice id and the language spoken (to record the detected reference language from `tts.done`).
    voice_id: String,
    lang: String,
    /// `book::preset` when it started: its timing counts only for that preset.
    preset: String,
    /// The foreign-reference warning was shown already (from the answer; the end event then stays quiet).
    warned: bool,
    /// Stop pressed before the job id arrived: cancel as soon as it does.
    cancel: bool,
}

impl Active {
    fn new(req: u64, now: f64, text: String, voice: String) -> Active {
        Active {
            req,
            job: None,
            started: now,
            chunks: 0,
            total: estimate_segments(&text),
            exact: false,
            seg_chars: Vec::new(),
            audio_s: 0.0,
            rtf: 0.0,
            held: Vec::new(),
            audible: false,
            began: false,
            text,
            voice,
            voice_id: String::new(),
            preset: String::new(),
            lang: String::new(),
            warned: false,
            cancel: false,
        }
    }

    fn buffering(&self) -> bool {
        !self.audible && !self.held.is_empty()
    }
}

/// Whether playback can start with `buffered_s` of audio ready while the `remaining_s` segments are still being
/// generated at `rtf`: true when every remaining segment is done before the audio before it has played out.
fn can_start(buffered_s: f32, rtf: f32, remaining_s: &[f32]) -> bool {
    let (mut need, mut audio) = (0.0f32, buffered_s);
    for d in remaining_s {
        need += rtf * 1.1 * d;
        if need > audio {
            return false;
        }
        audio += d;
    }
    true
}

/// The part of the text generated so far, weighted by characters when the segments are known.
fn generated(a: &Active) -> Option<f32> {
    let total_chars: u32 = a.seg_chars.iter().sum();
    if a.seg_chars.len() == a.total && total_chars > 0 {
        Some((a.seg_chars.iter().take(a.chunks).sum::<u32>() as f32 / total_chars as f32).max(0.03))
    } else {
        (a.total > 1).then(|| (a.chunks as f32 / a.total as f32).max(0.03))
    }
}

fn should_start(a: &Active) -> bool {
    if a.chunks >= a.total || a.rtf <= 0.0 || a.audio_s <= 0.0 {
        return true;
    }
    let done_chars: u32 = a.seg_chars.iter().take(a.chunks).sum();
    let remaining: Vec<f32> = if a.seg_chars.len() == a.total && done_chars > 0 {
        let per_char = a.audio_s / done_chars as f32;
        a.seg_chars[a.chunks..].iter().map(|c| *c as f32 * per_char).collect()
    } else {
        vec![a.audio_s / a.chunks.max(1) as f32; a.total - a.chunks]
    };
    can_start(a.audio_s, a.rtf, &remaining)
}

#[allow(clippy::large_enum_variant)] // one value in the app state: boxing it saves nothing
#[derive(Clone, Debug, Default)]
enum Gen {
    #[default]
    Idle,
    Active(Active),
}

pub struct SpeakState {
    pub text: TextEdit,
    /// 0.4..=1.0, maps to OmniVoice's sampling temperatures.
    pub expressiveness: f32,
    /// 0.3..=1.0, maps to the RVC index rate.
    pub voice_match: f32,
    /// Best (32 decoding steps) or Fast (16).
    pub quality: Quality,
    /// 0.8..=1.3; the engine's `duration_factor = 1 / speed`.
    pub speed: f32,
    /// Ukrainian through HolosTTS when it is installed; off reads Ukrainian with OmniVoice like other languages.
    pub exact_stress: bool,
    pub model: String,
    model_dirty: bool,
    pub(crate) model_menu: bool,
    pub(crate) marks_menu: bool,
    pub(crate) guide: bool,
    speed_loaded: bool,
    /// What `speak-text.txt` holds, so the text is written only when it changed.
    text_saved: Option<String>,
    speed_dirty: bool,
    /// Per voice id, only when it is not the voice's own language.
    pub languages: HashMap<String, String>,
    languages_dirty: bool,
    /// Native (American) accent for English from a voice recorded in another language. Shared with Redub.
    pub native_accent: bool,
    /// `Auto` picks by the voice's pitch.
    pub native_voice: NativeVoice,
    accent_dirty: bool,
    /// The text last sent to `text.language` and that request, then the language the engine found in it.
    lang_asked: Option<String>,
    lang_req: Option<u64>,
    pub(crate) text_language: Option<String>,
    gen_: Gen,
    pub takes: Vec<Take>,
    next_take: u64,
}

impl Default for SpeakState {
    fn default() -> Self {
        let mut text = TextEdit::new("");
        text.focused = true;
        SpeakState {
            text,
            expressiveness: 0.8,
            voice_match: 1.0,
            quality: Quality::Best,
            speed: 1.0,
            exact_stress: super::onboarding::setting("exact_stress").and_then(|v| v.as_bool()).unwrap_or(true),
            model: super::onboarding::setting("speak_model")
                .and_then(|v| v.as_str().map(str::to_owned))
                .unwrap_or_else(|| "auto".into()),
            model_dirty: false,
            model_menu: false,
            marks_menu: false,
            guide: false,
            speed_loaded: false,
            text_saved: None,
            speed_dirty: false,
            languages: HashMap::new(),
            languages_dirty: false,
            native_accent: true,
            native_voice: NativeVoice::Auto,
            accent_dirty: false,
            lang_asked: None,
            lang_req: None,
            text_language: None,
            gen_: Gen::Idle,
            takes: Vec::new(),
            next_take: 0,
        }
    }
}

impl SpeakState {
    pub fn is_generating(&self) -> bool {
        matches!(self.gen_, Gen::Active(_))
    }

    pub fn new_take_id(&mut self) -> u64 {
        self.next_take += 1;
        self.next_take
    }
}

pub fn language(s: &AppState) -> String {
    match shell::active_voice(s) {
        Some(v) => s.speak.languages.get(&v.id).cloned().unwrap_or_else(|| v.lang().to_owned()),
        None => "en".to_owned(),
    }
}

/// The voice's own language is stored as "no choice".
pub fn set_language(s: &mut AppState, code: &str) {
    if s.book.shown
        && let Some(d) = s.book.draft.as_mut()
    {
        d.file.language = code.to_owned();
        return;
    }
    let Some(v) = shell::active_voice(s).cloned() else { return };
    if code == v.lang() {
        s.speak.languages.remove(&v.id);
    } else {
        s.speak.languages.insert(v.id, code.to_owned());
    }
    s.speak.languages_dirty = true;
}

/// English output with no English reference clip, so the voice's clip in another language would lend English
/// its accent.
pub fn accent_applies(s: &AppState, lang: &str) -> bool {
    copies_accent(s, lang)
        && shell::active_voice(s).is_some_and(|v| lang::base(lang) == "en" && !v.has_reference_in("en"))
}

/// Trained (its RVC model gives the timbre), or the engine has the zero-shot converter (timbre from the clip).
pub fn native_possible(s: &AppState) -> bool {
    shell::active_voice(s).is_some_and(|v| (v.trained && super::setuprun::has(s, "training")) || s.shell.zero_shot_vc)
}

/// `None` (the voice's own reference) unless the native accent applies, is chosen and is possible: an untrained
/// voice without the zero-shot converter would lose its timbre.
pub fn accent_param(s: &AppState, lang: &str) -> Option<NativeVoice> {
    (accent_applies(s, lang) && native_possible(s) && s.speak.native_accent).then_some(s.speak.native_voice)
}

/// Native when chosen and possible and the voice has no English reference clip (its English output would use it).
pub fn warm_accent(s: &AppState) -> Option<NativeVoice> {
    (accent_applies(s, "en") && native_possible(s) && s.speak.native_accent).then_some(s.speak.native_voice)
}

pub fn add_reference(s: &mut AppState, code: &str) {
    super::refclip::start_language(s, code);
    shell::set_screen(s, Screen::Voices);
}

/// True when the reference warning was part of the toast.
pub(crate) fn job_notes(s: &mut AppState, accent_note: Option<&str>, reference_note: Option<&str>) -> bool {
    let notes: Vec<&str> = [accent_note, reference_note].into_iter().flatten().filter(|n| !n.is_empty()).collect();
    if !notes.is_empty() {
        shell::toast(s, Tone::Warning, notes.join(" "));
    }
    reference_note.is_some_and(|n| !n.is_empty())
}

/// Records the detected language of `reference.wav` when that clip spoke (not the native clip, not a
/// `reference_<lang>.wav`).
pub(crate) fn note_reference(s: &mut AppState, voice_id: &str, lang: &str, used: &protocol::ReferenceUse) {
    if used.accent.as_deref() == Some("native-us") || used.reference_language.is_none() {
        return;
    }
    let own_clip = s
        .shell
        .voices
        .iter()
        .find(|v| v.id == voice_id)
        .is_some_and(|v| !v.references.iter().any(|r| lang::base(r) == lang::base(lang)));
    if own_clip {
        let value = json!(used.reference_language);
        shell::set_reference_language(s, voice_id, &value);
    }
}

pub(crate) fn active_is_greyed(s: &AppState) -> bool {
    shell::active_voice(s).is_some_and(|v| licence::personal_only(s, Item::Voice(v)).is_some())
}

fn blocker(s: &AppState) -> Option<String> {
    match &s.shell.engine {
        EngineStatus::Idle | EngineStatus::Starting { .. } => return Some(t("speak.wait_engine")),
        EngineStatus::Stopped { .. } | EngineStatus::Unavailable { .. } => {
            return Some(shell::engine_down(s, t("speak.engine_not_running")));
        }
        EngineStatus::Ready { .. } => {}
    }
    if shell::active_voice(s).is_none() {
        return Some(t("speak.add_voice_first"));
    }
    if active_is_greyed(s) {
        return Some(t("licence.choose_voice"));
    }
    if s.book.running() {
        return Some(t("speak.book_reading"));
    }
    if super::book::finding_speakers(s) {
        return Some(t("speak.book_finding"));
    }
    if super::design::generating(s) {
        return Some(t("speak.design_busy"));
    }
    None
}

pub fn generate(s: &mut AppState) {
    if s.speak.is_generating() {
        return;
    }
    let text = s.speak.text.text.trim().to_owned();
    if text.is_empty() {
        return;
    }
    if let Some(why) = blocker(s) {
        shell::toast(s, Tone::Warning, why);
        return;
    }
    if licence::asks_origin_of_active(s) {
        return;
    }
    let Some(voice) = shell::active_voice(s).cloned() else { return };
    let lang = language(s);
    let out = super::formats::output_format(s);
    let accent = accent_param(s, &lang);
    let (method, params) = protocol::tts_generate(
        &voice.id,
        &text,
        s.speak.expressiveness,
        s.speak.voice_match,
        s.speak.quality,
        s.speak.speed,
        &lang,
        &out,
        accent,
        exact_stress(s),
        &model(s),
    );
    shell::stop_audio(s);
    let Some(req) = shell::request(s, method, params) else {
        shell::toast(s, Tone::Danger, shell::engine_down(s, t("speak.no_engine")));
        return;
    };
    let mut a = Active::new(req, shell::clock_now(s), text, voice.name);
    (a.voice_id, a.lang) = (voice.id, lang);
    a.preset = super::book::preset(s, super::book::Job::Speak);
    s.speak.gen_ = Gen::Active(a);
}

pub fn cancel(s: &mut AppState) {
    let job = match &mut s.speak.gen_ {
        Gen::Active(a) => match a.job.clone() {
            Some(j) => Some(j),
            None => {
                a.cancel = true;
                return;
            }
        },
        Gen::Idle => return,
    };
    if let Some(job) = job {
        shell::request(s, "tts.cancel", json!({ "job": job }));
    }
    shell::stop_audio(s);
    s.speak.gen_ = Gen::Idle;
}

pub(crate) fn toggle_take(s: &mut AppState, id: u64) {
    let Some(take) = s.speak.takes.iter().find(|t| t.id == id) else { return };
    let (file, play) = (take.path.clone(), take.play.clone());
    if super::history::fetch_play(s, trash::Kind::Speak, id, &file, &play) {
        return;
    }
    let Some(take) = s.speak.takes.iter().find(|t| t.id == id) else { return };
    let (path, title) = (take.play.clone(), one_line(&take.text));
    if let Err(e) = playbar::toggle(s, &path, title, Said::key("speak.playbar_result"), playbar::Source::Speak) {
        shell::toast(s, Tone::Danger, e);
    }
}

pub fn remove_take(s: &mut AppState, id: u64) {
    s.speak.takes.retain(|t| t.id != id);
}

/// A rough segment count: sentences packed up to ~120 tokens (about 4 characters each).
fn estimate_segments(text: &str) -> usize {
    let (mut segments, mut tokens) = (1usize, 0usize);
    for sentence in text.split_inclusive(['.', '!', '?', '\n']) {
        let t = sentence.trim().chars().count().div_ceil(4);
        if tokens > 0 && tokens + t > 120 {
            segments += 1;
            tokens = 0;
        }
        tokens += t;
    }
    segments
}

fn friendly_error(e: &EngineError) -> String {
    match e.code.as_str() {
        "not_ready" if e.message.is_empty() || e.reason_is("loading") => t("speak.still_loading"),
        "busy" if e.reason_is("book") || e.reason_is("cast") => t("speak.book_reading"),
        "busy" => t("speak.engine_busy"),
        "not_found" => super::errors::say_or(e, &t("speak.voice_not_found")),
        _ => super::errors::say_or(e, &t("speak.generation_failed")),
    }
}

fn ask_language(s: &mut AppState) {
    if s.speak.lang_req.is_some() || s.speak.lang_asked.as_deref() == Some(s.speak.text.text.as_str()) {
        return;
    }
    let text = s.speak.text.text.clone();
    s.speak.lang_req = shell::request(s, "text.language", json!({ "text": text }));
    if s.speak.lang_req.is_some() {
        s.speak.lang_asked = Some(text);
    }
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    match msg {
        EngineMsg::Response { id, result } if s.speak.lang_req == Some(*id) => {
            s.speak.lang_req = None;
            s.speak.text_language = result.as_ref().ok().and_then(|v| v["language"].as_str()).map(str::to_owned);
            return;
        }
        EngineMsg::Ready(_) | EngineMsg::Exited { .. } => (s.speak.lang_asked, s.speak.lang_req) = (None, None),
        _ => {}
    }
    let Gen::Active(mut a) = s.speak.gen_.clone() else { return };
    match msg {
        EngineMsg::Response { id, result } if *id == a.req => match result {
            Ok(v) => {
                let mut notes = (None, None);
                if let Ok(TtsStarted { job, segments, segment_chars, accent_note, reference_note, .. }) =
                    protocol::parse_result(v.clone())
                {
                    a.job = Some(job);
                    if segments > 0 {
                        a.total = segments as usize;
                        a.exact = true;
                    }
                    a.seg_chars = segment_chars;
                    notes = (accent_note, reference_note);
                }
                let stop = a.cancel;
                a.warned = job_notes(s, notes.0.as_deref(), notes.1.as_deref());
                s.speak.gen_ = Gen::Active(a);
                if stop {
                    cancel(s);
                }
            }
            Err(e) => {
                let text = friendly_error(e);
                s.speak.gen_ = Gen::Idle;
                shell::toast(s, Tone::Danger, text);
            }
        },
        EngineMsg::Event(ev) if a.job.is_some() && ev.job == a.job => match ev.parse() {
            EngineEvent::TtsChunk { chunk, .. } => on_chunk(s, a, chunk),
            EngineEvent::TtsDone { done, .. } => {
                flush_held(s, &mut a);
                let play = done.play_path();
                let take = Take {
                    id: s.speak.new_take_id(),
                    text: a.text.clone(),
                    voice: a.voice.clone(),
                    path: done.path.clone(),
                    play,
                    duration_s: done.duration_s,
                    elapsed_s: Some(if ev.data.get("elapsed_s").is_some() {
                        done.elapsed_s
                    } else {
                        (s.shell.now - a.started) as f32
                    }),
                    created: super::history::now_unix(),
                    personal: licence::makes_personal(s),
                };
                if let Some(e) = take.elapsed_s.filter(|_| done.duration_s >= SPEED_SAMPLE_S) {
                    super::book::note_speed(s, a.preset.clone(), e / done.duration_s);
                }
                playbar::finish_live(s, Some((&take.play, one_line(&take.text))));
                s.speak.takes.insert(0, take);
                s.speak.gen_ = Gen::Idle;
                // A clip transcribed for the first time by this job: its language is known only now.
                note_reference(s, &a.voice_id, &a.lang, &done.reference);
                if !a.warned
                    && let Some(n) = done.reference.reference_note.clone().filter(|n| !n.is_empty())
                {
                    shell::toast(s, Tone::Warning, n);
                }
            }
            EngineEvent::TtsError { error, .. } | EngineEvent::JobError { error, .. } => {
                if error.code != "cancelled" {
                    let text = friendly_error(&error);
                    shell::toast(s, Tone::Danger, text);
                }
                s.speak.gen_ = Gen::Idle;
                playbar::finish_live(s, None);
            }
            _ => {}
        },
        EngineMsg::Exited { .. } => {
            s.speak.gen_ = Gen::Idle;
            playbar::finish_live(s, None);
        }
        _ => {}
    }
}

fn on_chunk(s: &mut AppState, mut a: Active, chunk: TtsChunk) {
    a.chunks += 1;
    if chunk.segments > 0 {
        a.total = chunk.segments as usize;
        a.exact = true;
    }
    a.total = a.total.max(a.chunks);
    a.audio_s += chunk.duration_s;
    a.rtf = if chunk.rtf > 0.0 {
        chunk.rtf
    } else if chunk.ready_s > 0.0 && a.audio_s > 0.0 {
        chunk.ready_s / a.audio_s
    } else {
        0.0
    };
    a.held.push(chunk.path);
    if !a.audible && should_start(&a) {
        a.audible = true;
    }
    if a.audible {
        release(s, &mut a);
        playbar::loading(s, generated(&a));
    }
    s.speak.gen_ = Gen::Active(a);
}

fn release(s: &mut AppState, a: &mut Active) {
    for path in std::mem::take(&mut a.held) {
        let first = !a.began;
        let r = if first { playbar::play_live(s, &path, one_line(&a.text)) } else { playbar::enqueue(s, &path) };
        match r {
            Ok(()) => a.began = true,
            Err(e) if first => {
                a.began = true;
                shell::toast(s, Tone::Warning, e);
            }
            Err(_) => {}
        }
    }
}

/// Only an engine without exact counts ends a job with segments still held.
fn flush_held(s: &mut AppState, a: &mut Active) {
    if !a.held.is_empty() {
        a.audible = true;
        release(s, a);
    }
}

fn text_path() -> Option<FullPath> {
    super::onboarding::data_dir_in_use().map(|dir| dir.join("speak-text.txt"))
}

/// The text survives a restart: read once at start, written in the background when it changes.
fn keep_text(s: &mut AppState) -> bool {
    let Some(saved) = s.speak.text_saved.as_ref() else {
        let text = text_path().and_then(|path| path.read_to_string().ok()).unwrap_or_default();
        let restore = s.speak.text.text.is_empty() && !text.is_empty();
        if restore {
            s.speak.text = TextEdit::new(&text);
            s.speak.text.focused = true;
        }
        s.speak.text_saved = Some(if restore { text } else { s.speak.text.text.clone() });
        return restore;
    };
    if *saved == s.speak.text.text {
        return false;
    }
    let text = s.speak.text.text.clone();
    s.speak.text_saved = Some(text.clone());
    std::thread::spawn(move || {
        let Some(path) = text_path() else { return };
        if text.is_empty() {
            let _ = path.remove_file();
            return;
        }
        let _ = path.write_whole(text);
    });
    false
}

pub fn settle(s: &mut AppState) -> bool {
    let mut changed = false;
    if !s.shell.scripted() {
        ask_language(s);
        changed |= keep_text(s);
        if !s.speak.speed_loaded {
            s.speak.speed_loaded = true;
            s.speak.speed = super::onboarding::saved_speed();
            if let Some(Value::Object(m)) = super::onboarding::setting("speak_languages") {
                s.speak.languages = m.into_iter().filter_map(|(k, v)| v.as_str().map(|c| (k, c.to_owned()))).collect();
            }
            if let Some(a) = super::onboarding::setting("accent") {
                s.speak.native_accent = a.as_str() != Some("own");
            }
            if let Some(v) = super::onboarding::setting("native_voice") {
                s.speak.native_voice = NativeVoice::from_str(v.as_str().unwrap_or(""));
            }
            changed = true;
        } else {
            if s.speak.speed_dirty {
                s.speak.speed_dirty = false;
                super::onboarding::save_speed(s.speak.speed);
            }
            if s.speak.languages_dirty {
                s.speak.languages_dirty = false;
                super::onboarding::save_setting("speak_languages", json!(s.speak.languages));
            }
            if s.speak.model_dirty {
                s.speak.model_dirty = false;
                super::onboarding::save_setting("speak_model", json!(s.speak.model));
            }
            if s.speak.accent_dirty {
                s.speak.accent_dirty = false;
                super::onboarding::save_setting(
                    "accent",
                    json!(if s.speak.native_accent { "native-us" } else { "own" }),
                );
                super::onboarding::save_setting("native_voice", json!(s.speak.native_voice.as_str()));
            }
        }
    }
    changed
}

pub fn clock_origin(s: &AppState) -> Option<f64> {
    match &s.speak.gen_ {
        Gen::Active(a) => Some(a.started),
        Gen::Idle => None,
    }
}

pub fn on_key(s: &mut AppState, ev: &KeyEvent, _tx: &mut Tx) -> bool {
    if s.screen == Screen::Speak && ev.key == Key::Enter && ev.mods.cmd {
        generate(s);
        return true;
    }
    false
}

#[cfg(not(target_os = "macos"))]
fn spawn(mut cmd: std::process::Command) -> Result<(), String> {
    cmd.spawn().map(|_| ()).map_err(|e| super::errors::logged(&t("speak.open_failed"), e))
}

fn not_handed(refused: Refused) -> String {
    super::errors::logged(&t("speak.open_failed"), refused)
}

/// The App Store build's sandbox does not let it start `open`; NSWorkspace works in both builds.
#[cfg(target_os = "macos")]
fn workspace(path: &FullPath, reveal: bool) -> Result<(), String> {
    use objc2_app_kit::NSWorkspace;
    use objc2_foundation::{NSArray, NSString, NSURL};
    let plain = path.plain().map_err(not_handed)?;
    let url = NSURL::fileURLWithPath(&NSString::from_str(&plain.to_string_lossy()));
    let workspace = NSWorkspace::sharedWorkspace();
    if reveal {
        workspace.activateFileViewerSelectingURLs(&NSArray::from_retained_slice(&[url]));
        return Ok(());
    }
    if workspace.openURL(&url) {
        Ok(())
    } else {
        Err(super::errors::logged(&t("speak.open_failed"), format!("NSWorkspace did not open {}", plain.display())))
    }
}

#[cfg(target_os = "macos")]
pub fn open_file(path: &Path) -> Result<(), String> {
    workspace(&FullPath::full(path).map_err(not_handed)?, false)
}

#[cfg(not(target_os = "macos"))]
pub fn open_file(path: &Path) -> Result<(), String> {
    let path = FullPath::full(path).map_err(not_handed)?;
    #[cfg(target_os = "windows")]
    let mut c = path::program("explorer");
    #[cfg(not(target_os = "windows"))]
    let mut c = path::program("xdg-open");
    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        // Explorer splits its command line at commas unless the path is in quotes.
        c.raw_arg(format!("\"{}\"", path.plain().map_err(not_handed)?.display()));
    }
    #[cfg(not(target_os = "windows"))]
    path::PathArgs::path_arg(&mut c, &path).map_err(not_handed)?;
    spawn(c)
}

pub fn reveal_file(path: &Path) -> Result<(), String> {
    let path = FullPath::full(path).map_err(not_handed)?;
    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        let mut c = path::program("explorer");
        // Quoted by Rust as a whole, "/select,..." is not read as /select (rust-lang/rust#29494).
        c.raw_arg(format!("/select,\"{}\"", path.plain().map_err(not_handed)?.display()));
        spawn(c)
    }
    #[cfg(target_os = "macos")]
    {
        workspace(&path, true)
    }
    #[cfg(not(any(target_os = "windows", target_os = "macos")))]
    {
        let mut c = path::program("xdg-open");
        path::PathArgs::path_arg(&mut c, &path.parent().unwrap_or_else(|| path.clone())).map_err(not_handed)?;
        spawn(c)
    }
}

fn fmt_time(secs: f32) -> String {
    let t = secs.max(0.0).round() as u32;
    format!("{}:{:02}", t / 60, t % 60)
}

pub fn view(s: &AppState, cx: &mut Cx<AppState>) -> El {
    let p = theme::palette(s, cx);
    let r = row().key("speak").w_full().h_full().px(16.0).pb(16.0).gap(16.0);
    if s.book.shown {
        return r
            .child(super::book::panel(s, p))
            .child(side_column(s, p, cx, |own_scroll| super::book::side_panel(s, p, own_scroll)));
    }
    r.child(text_panel(s, p, cx)).child(side_column(s, p, cx, |own_scroll| results_panel(s, p, own_scroll)))
}

const RESULTS_MIN_H: f32 = 240.0;

/// With `own_scroll` the Results list scrolls inside its panel; without it the whole column scrolls (one scroller,
/// so the wheel works anywhere over it).
pub(crate) fn side_column(s: &AppState, p: Palette, cx: &mut Cx<AppState>, results: impl Fn(bool) -> El) -> El {
    let side_h = cx.layout_with("side", |r| r[3]);
    let show_style = !super::redub::no_style(s);
    let style_h = if show_style { cx.layout_with("side-style", |r| r[3]).unwrap_or(0.0) } else { 0.0 };
    let cramped = side_h.is_some_and(|h| h < style_h + 16.0 + RESULTS_MIN_H);
    let style = show_style.then(|| col().key("side-style").w_full().child(style_panel(s, p)));
    // One tree in both layouts: switching while the window resizes only changes sizes and the scroll, and nothing
    // remounts (it blinked).
    let list = col().key("side-results").w_full();
    let list = if cramped { list.min_h(RESULTS_MIN_H) } else { list.grow(1.0).min_h(0.0) };
    let inner = col().key("side-inner").w_full().gap(16.0).children(style).child(list.child(results(!cramped)));
    let side = col().key("side").w(320.0).h_full();
    if cramped { side.scroll(ScrollSpec { stick_bottom: false }).child(inner) } else { side.child(inner.h_full()) }
}

const UNDO_KEYS: &str = if cfg!(target_os = "macos") { "Cmd+Z" } else { "Ctrl+Z" };
const REDO_KEYS: &str = if cfg!(target_os = "macos") { "Cmd+Shift+Z" } else { "Ctrl+Shift+Z" };

// Rune keeps the undo history but has no can_undo: try it on a copy (the history's snapshots are shared).
fn can_undo(t: &TextEdit) -> bool {
    let mut probe = t.clone();
    probe.undo();
    probe.text != t.text
}

fn can_redo(t: &TextEdit) -> bool {
    let mut probe = t.clone();
    probe.redo();
    probe.text != t.text
}

/// Replaces the whole text as one undo step, so a clear or an opened file can be undone.
pub fn replace_text(t: &mut TextEdit, text: &str) {
    t.undo_group(|t| {
        t.set_selection(0, t.text.len());
        t.insert(text);
    });
    t.focused = true;
}

pub(super) const WORDS_PER_S: f32 = 2.6;
/// A take shorter than this is mostly start-up time: it says little about the speed.
const SPEED_SAMPLE_S: f32 = 30.0;
/// Speech shorter than this is made in seconds on any computer that has a measured speed.
const MAKE_HINT_S: f32 = 60.0;

/// The word count and about how long reading the text takes.
pub fn speech_estimate(text: &str) -> Option<String> {
    let words = text.split_whitespace().count();
    (words > 0)
        .then(|| tn("speak.estimate", words as u64, &[("time", &fmt_time((words as f32 / WORDS_PER_S).round()))]))
}

fn make_estimate(s: &AppState) -> Option<String> {
    let speech_s = s.speak.text.text.split_whitespace().count() as f32 / WORDS_PER_S / s.speak.speed.max(0.5);
    let rate = super::book::make_rate(s, super::book::Job::Speak).filter(|_| speech_s >= MAKE_HINT_S)?;
    Some(tf("speak.estimate_make", &[("time", &rate.label(speech_s))]))
}

fn text_panel(s: &AppState, p: Palette, cx: &mut Cx<AppState>) -> El {
    // An icon like the others: with a label the head row ran past the panel in longer languages.
    let open_help = format!("{}: {}", t("speak.open_file").trim_end_matches(['…', '.']), t("speak.open_file_help"));
    let open =
        icon_button_if(p, "speak-open-file", &icons::FILE, &open_help, true, |s| super::book::choose_file(s, false));
    let undo = icon_button_if(
        p,
        "speak-undo",
        &icons::UNDO,
        &tf("speak.undo", &[("keys", &UNDO_KEYS)]),
        can_undo(&s.speak.text),
        |s| {
            s.speak.text.undo();
            s.speak.text.focused = true;
        },
    );
    let redo = icon_button_if(
        p,
        "speak-redo",
        &icons::REDO,
        &tf("speak.redo", &[("keys", &REDO_KEYS)]),
        can_redo(&s.speak.text),
        |s| {
            s.speak.text.redo();
            s.speak.text.focused = true;
        },
    );
    let clear =
        icon_button_if(p, "speak-clear", &icons::TRASH, &t("speak.clear"), !s.speak.text.text.is_empty(), |s| {
            replace_text(&mut s.speak.text, "")
        });
    let head = row()
        .key("speak-head")
        .pin(None, Some(14.5), Some(22.0), None)
        .gap(20.0)
        .center_y()
        .instant_changes()
        .child(row().gap(8.0).center_y().child(undo).child(redo))
        .child(row().gap(8.0).center_y().child(clear).child(open))
        .child(super::marks::button(p))
        .child(super::book::mode_switch(s, p));
    // The head is pinned over the panel's top edge: in a narrow window it stops short of the title.
    let panel_w = cx.layout_with("text-panel", |r| r[2]);
    let title_w = cx.layout_with("text-panel-title", |r| r[2]);
    let head = match (panel_w, title_w) {
        (Some(panel), Some(title)) => head.max_w((panel - 2.0 * 22.0 - title - 16.0).max(0.0)),
        _ => head,
    };
    let editor = TextArea::new("speak-text", &s.speak.text, |s| &mut s.speak.text)
        .placeholder(tf("speak.placeholder", &[("lang", &lang::name(&language(s)))]))
        .on_submit(generate)
        .spans(super::marks::spans(s, p))
        .build(p);
    let note = super::marks::note(s).map(|n| super::marks::warning(p, "speak-marks-note", n));
    glass_panel(p)
        .padding(22.0)
        .key("text-panel")
        .grow(1.0)
        .min_w(0.0)
        .h_full()
        .gap(12.0)
        .child(row().child(text(t("speak.title")).key("text-panel-title").font(ty::TITLE).color(p.text)))
        .child(head)
        .child(editor)
        .children(note)
        .child(action_bar(s, p))
}

fn action_bar(s: &AppState, p: Palette) -> El {
    match &s.speak.gen_ {
        Gen::Active(a) => {
            let elapsed = (s.shell.now - a.started).max(0.0) as f32;
            let k = (a.chunks + 1).min(a.total);
            let of = if a.exact { format!("{}", a.total) } else { format!("~{}", a.total) };
            let (label, sub) = if a.buffering() {
                (tf("speak.getting_ahead", &[("k", &k), ("total", &of)]), t("speak.getting_ahead_sub"))
            } else if a.chunks == 0 {
                (
                    if a.total > 1 {
                        tf("speak.generating_part", &[("k", &1), ("total", &of)])
                    } else {
                        t("speak.generating")
                    },
                    t("speak.first_words"),
                )
            } else if a.chunks >= a.total {
                (t("speak.finishing"), t("speak.almost_done"))
            } else {
                (tf("speak.generating_part", &[("k", &k), ("total", &of)]), t("speak.playing_as_arrives"))
            };
            let frac = generated(a);
            let info = col()
                .grow(1.0)
                .min_w(0.0)
                .gap(8.0)
                .child(
                    row()
                        .w_full()
                        .center_y()
                        .justify_between()
                        .child(text(label).font(ty::LABEL).color(p.text))
                        .child(text(fmt_time(elapsed)).font(ty::NUM).color(p.text_dim)),
                )
                .child(progress_bar(p, frac))
                .child(text(sub).font(ty::CAPTION).color(p.text_faint).wrap());
            row()
                .key("bar-active")
                .w_full()
                .gap(20.0)
                .center_y()
                .child(info)
                .child(Button::new(t("speak.stop")).large().icon(&icons::STOP).key("stop").on_press(cancel).build(p))
        }
        Gen::Idle => {
            let block = blocker(s);
            let empty = s.speak.text.text.trim().is_empty();
            let voice_line = match shell::active_voice(s) {
                Some(v) => col()
                    .w_full()
                    .gap(2.0)
                    .child(
                        row()
                            .w_full()
                            .flex_wrap()
                            .gap(8.0)
                            .center_y()
                            .child(text(tf("speak.speaking_as", &[("voice", &v.name)])).font(ty::LABEL).color(p.text))
                            .child(badge(
                                p,
                                &if v.trained { t("voice.trained") } else { t("voice.zero_shot") },
                                if v.trained { Tone::Success } else { Tone::Accent },
                            ))
                            .child(
                                Button::new(t("speak.more_recordings"))
                                    .ghost()
                                    .small()
                                    .icon(&icons::PLUS)
                                    .key("speak-ref-media")
                                    .on_press(|s| {
                                        shell::set_screen(s, Screen::Voices);
                                        super::refmedia::pick_files(s);
                                    })
                                    .build(p),
                            ),
                    )
                    .child(hint_line(s, p, block.as_deref())),
                None => col()
                    .gap(2.0)
                    .child(text(t("speak.no_voice")).font(ty::LABEL).color(p.text))
                    .child(text(block.clone().unwrap_or_default()).font(ty::CAPTION).color(p.warn).wrap()),
            };
            let go = Button::new(t("speak.generate"))
                .primary()
                .large()
                .icon(&icons::SPARKLE)
                .key("generate")
                .disabled(empty || block.is_some())
                .on_press(generate)
                .build(p);
            let mut r =
                row().key("bar-idle").w_full().gap(20.0).center_y().child(col().grow(1.0).min_w(0.0).child(voice_line));
            if block.is_some()
                && shell::active_voice(s).is_none()
                && matches!(s.shell.engine, EngineStatus::Ready { .. })
            {
                r = r.child(
                    Button::new(t("speak.add_voice"))
                        .key("go-record")
                        .on_press(super::record::start_new_voice)
                        .build(p),
                );
            }
            r.child(go)
        }
    }
}

fn hint_line(s: &AppState, p: Palette, block: Option<&str>) -> El {
    if let Some(b) = block {
        return text(b).font(ty::CAPTION).color(p.warn).wrap();
    }
    if s.shell.preparing_voice() {
        return row()
            .key("preparing")
            .gap(6.0)
            .center_y()
            .child(status_dot(p, Tone::Accent, true))
            .child(text(t("speak.preparing")).font(ty::CAPTION).color(p.text_dim));
    }
    // Here, not in the head row: the head's buttons left it no room in a window of the default size.
    let hint = match (speech_estimate(&s.speak.text.text), make_estimate(s)) {
        (Some(meta), Some(make)) => format!("{} · {meta} · {make}", t("speak.shortcut_hint")),
        (Some(meta), None) => format!("{} · {meta}", t("speak.shortcut_hint")),
        (None, _) => t("speak.shortcut_hint"),
    };
    text(hint).font(ty::CAPTION).color(p.text_faint)
}

/// The language the Style panel is for: the book's in Book mode, else the text's.
pub(crate) fn style_language(s: &AppState) -> String {
    if s.screen == Screen::Speak && s.book.shown { super::book::book_language(s) } else { language(s) }
}

/// The saved choice, off where HolosTTS cannot be used.
pub(crate) fn exact_stress(s: &AppState) -> bool {
    s.speak.exact_stress && licence::personal_only(s, Item::Model("holos")).is_none()
}

/// HolosTTS reads: Ukrainian with exact stress, and a model that hands it over (Auto or OmniVoice).
pub(crate) fn exact_ukrainian(s: &AppState) -> bool {
    let lang = style_language(s);
    lang == "uk"
        && super::setuprun::has(s, "ukrainian")
        && exact_stress(s)
        && matches!(model_for(s, &lang).as_str(), "auto" | "omnivoice")
}

/// VoxCPM2 and dots.tts have nothing to set the liveliness with; HolosTTS reads like a narrator.
fn takes_expressiveness(s: &AppState) -> bool {
    let holos = s.screen == Screen::Speak && exact_ukrainian(s);
    !holos && model_language(s).is_none_or(|l| !matches!(reads(s, &l).as_str(), "voxcpm" | "dots"))
}

/// Only these models have decoding steps; the converter for the native accent of an untrained voice has its own.
fn takes_quality(s: &AppState) -> bool {
    if s.screen == Screen::Speak && exact_ukrainian(s) {
        return false;
    }
    model_language(s).is_none_or(|l| {
        matches!(reads(s, &l).as_str(), "auto" | "omnivoice" | "voxcpm")
            || (accent_param(s, &l).is_some() && shell::active_voice(s).is_some_and(|v| !v.trained))
    })
}

pub(crate) fn style_panel(s: &AppState, p: Palette) -> El {
    let trained = shell::active_voice(s).is_some_and(|v: &VoiceInfo| v.trained);
    let speed = Slider::new("speed", t("speak.speed"), s.speak.speed, 0.8, 1.3)
        .step(0.05)
        .decimals(2)
        .unit("×")
        .ends(t("speak.speed_slower"), t("speak.speed_faster"))
        .on_change(|s, v| {
            s.speak.speed = (v * 100.0).round() / 100.0;
            s.speak.speed_dirty = true;
        })
        .build(p);
    // Book mode keeps its own, calmer expressiveness.
    let book = s.screen == Screen::Speak && s.book.shown;
    let expr = Slider::new(
        "expr",
        t("speak.expressiveness"),
        if book { s.book.expressiveness } else { s.speak.expressiveness },
        0.4,
        1.0,
    )
    .step(0.05)
    .ends(t("speak.expressiveness_steady"), t("speak.expressiveness_lively"))
    .on_change(move |s, v| {
        if book {
            s.book.expressiveness = v;
            s.book.settings_dirty = true;
        } else {
            s.speak.expressiveness = v;
        }
    })
    .build(p);
    let m = Slider::new("match", t("speak.voice_match"), s.speak.voice_match, 0.3, 1.0)
        .step(0.05)
        .ends(t("speak.voice_match_natural"), t("speak.voice_match_closest"))
        .on_change(|s, v| s.speak.voice_match = v)
        .build(p);
    // The captions and the help name OmniVoice's steps.
    let omnivoice = model_language(s).is_none_or(|l| matches!(reads(s, &l).as_str(), "auto" | "omnivoice"));
    let mut about = col().grow(1.0).min_w(0.0).gap(1.0).child(text(t("speak.quality")).font(ty::LABEL).color(p.text));
    let mut helps = Vec::new();
    if omnivoice {
        let caption = if s.speak.quality == Quality::Best {
            t("speak.quality_best_caption")
        } else {
            t("speak.quality_fast_caption")
        };
        about = about.child(text(caption).font(ty::CAPTION).color(p.text_faint).wrap());
        helps = vec![t("speak.quality_best_help"), t("speak.quality_fast_help")];
    }
    let quality =
        row().key("quality").w_full().center_y().justify_between().gap(10.0).child(about).child(segmented_help(
            p,
            "quality-pick",
            &[&t("speak.quality_best"), &t("speak.quality_fast")],
            &helps.iter().map(String::as_str).collect::<Vec<_>>(),
            usize::from(s.speak.quality == Quality::Fast),
            |s, i| s.speak.quality = if i == 1 { Quality::Fast } else { Quality::Best },
        ));
    let mut c = section_panel(p, &t("speak.style")).key("style-panel").w_full().gap(14.0);
    // Redub shares this panel but chooses its languages itself.
    if s.screen == Screen::Speak {
        c = c.child(language_row(s, p));
    }
    if let Some(row) = model_row(s, p) {
        c = c.child(row);
    }
    if s.screen == Screen::Speak && accent_applies(s, &style_language(s)) {
        c = c.child(accent_block(s, p, "speak-accent"));
    }
    // Voice match needs a trained voice: what does not apply is not shown.
    if !super::redub::converting(s) {
        c = c.child(speed);
        if takes_expressiveness(s) {
            c = c.child(expr);
        }
    }
    if trained {
        c = c.child(m);
    }
    if !super::redub::converting(s) && takes_quality(s) {
        c = c.child(quality);
    }
    if trained && !super::setuprun::has(s, "training") {
        c = c.child(super::setuprun::install_line(s, p, "training", &t("speak.voice_match")));
    }
    c
}

pub fn model(s: &AppState) -> String {
    model_for(s, &style_language(s))
}

pub(super) fn usable(s: &AppState, id: &str) -> bool {
    licence::personal_only(s, Item::Model(id)).is_none()
}

/// The Model choice for text in `code`: Auto when the chosen model does not speak it or is for personal use only.
pub fn model_for(s: &AppState, code: &str) -> String {
    let ok = s.shell.speech_models.iter().any(|m| m.id == s.speak.model && m.languages.iter().any(|l| l == code))
        && usable(s, &s.speak.model);
    if ok { s.speak.model.clone() } else { "auto".into() }
}

/// The id of the model that reads `code`: the one Auto takes, when Auto is chosen.
pub fn reads(s: &AppState, code: &str) -> String {
    let model = model_for(s, code);
    if model != "auto" {
        return model;
    }
    let auto = s.shell.speech_models.iter().find(|m| m.auto.iter().any(|l| l == code) && usable(s, &m.id));
    auto.map_or(model, |m| m.id.clone())
}

/// ZONOS3-Mini takes only the timbre from the reference clip, and reads every language with its own accent.
pub fn copies_accent(s: &AppState, code: &str) -> bool {
    reads(s, code) != "zonos"
}

/// How clearly `code` sounds in the model that reads it: `good`, `fair` or `weak`.
pub fn clarity<'a>(s: &'a AppState, code: &str) -> Option<&'a str> {
    if exact_stress(s) && holos_offered(s, code) && matches!(model_for(s, code).as_str(), "auto" | "omnivoice") {
        return None;
    }
    let id = reads(s, code);
    s.shell.speech_models.iter().find(|m| m.id == id)?.quality.get(code).map(String::as_str)
}

/// `of` is the language or the model it stands beside.
pub fn clarity_badge(p: Palette, of: &str, status: &str) -> Option<El> {
    let (label, help, tone) = match status {
        "good" => (t("speak.quality_good"), t("speak.quality_good_help"), Tone::Success),
        "fair" => (t("speak.quality_fair"), t("speak.quality_fair_help"), Tone::Warning),
        "weak" => (t("speak.quality_weak"), t("speak.quality_weak_help"), Tone::Danger),
        _ => return None,
    };
    Some(badge(p, &label, tone).key(format!("clarity-{of}")).help(help))
}

/// Speak's language, or the language Redub speaks (none in Convert voice).
fn model_language(s: &AppState) -> Option<String> {
    match s.screen {
        Screen::Speak => Some(style_language(s)),
        Screen::Redub => super::redub::speech_language(s),
        _ => None,
    }
}

fn model_help(id: &str) -> String {
    match id {
        "omnivoice" => t("speak.model_omnivoice"),
        "voxcpm" => t("speak.model_voxcpm"),
        "chatterbox" => t("speak.model_chatterbox"),
        "zonos" => t("speak.model_zonos"),
        "dots" => t("speak.model_dots"),
        "qwen" => t("speak.model_qwen"),
        _ => String::new(),
    }
}

fn model_label(s: &AppState, id: &str) -> String {
    if id == "auto" {
        return t("speak.model_auto");
    }
    if id == "holos" {
        return "HolosTTS".to_owned();
    }
    s.shell.speech_models.iter().find(|m| m.id == id).map_or_else(|| id.to_owned(), |m| m.name.clone())
}

/// HolosTTS is offered for Ukrainian when it is installed: it is picked as a model, not a checkbox.
fn holos_offered(s: &AppState, code: &str) -> bool {
    code == "uk" && s.screen == Screen::Speak && super::setuprun::has(s, "ukrainian")
}

fn model_row(s: &AppState, p: Palette) -> Option<El> {
    let code = model_language(s)?;
    if s.shell.speech_models.len() < 2 && !holos_offered(s, &code) {
        return None;
    }
    let chosen = if exact_ukrainian(s) { "holos".to_owned() } else { model_for(s, &code) };
    let unsupported = (s.speak.model != "auto" && chosen == "auto" && usable(s, &s.speak.model))
        .then(|| s.shell.speech_models.iter().find(|m| m.id == s.speak.model))
        .flatten()
        .map(|m| tf("speak.model_unsupported", &[("model", &m.name), ("lang", &lang::name(&code))]));
    let label = model_label(s, &chosen);
    let head = row()
        .key("speak-model")
        .w_full()
        .center_y()
        .justify_between()
        .gap(10.0)
        .child(
            col()
                .grow(1.0)
                .gap(1.0)
                .min_w(0.0)
                .child(text(t("speak.model")).font(ty::LABEL).color(p.text))
                .child(text(t("speak.model_caption")).font(ty::CAPTION).color(p.text_faint).wrap()),
        )
        .child(dropdown_chip(
            p,
            "speak-model-chip",
            &icons::SPARKLE,
            &label,
            tf("speak.model_chip", &[("model", &label)]),
            true,
            |s: &mut AppState| s.speak.model_menu = !s.speak.model_menu,
        ));
    let mut c = col().w_full().gap(8.0).child(head);
    if let Some(note) = unsupported {
        c = c.child(text(note).font(ty::CAPTION).color(p.text_faint).wrap());
    }
    Some(c)
}

/// The Model menu's items: HolosTTS first when it is offered, then Auto and the installed models; those for personal
/// use only are last.
fn model_ids(s: &AppState, code: &str) -> Vec<String> {
    let holos = holos_offered(s, code).then(|| "holos".to_owned());
    let all = holos.into_iter().chain(["auto".to_owned()]).chain(s.shell.speech_models.iter().map(|m| m.id.clone()));
    let (usable, greyed): (Vec<_>, Vec<_>) = all.partition(|id| usable(s, id));
    [usable, greyed].concat()
}

pub fn model_overlay(s: &AppState, p: Palette) -> Option<El> {
    if !s.speak.model_menu {
        return None;
    }
    let code = model_language(s)?;
    let scrim = el()
        .key("speak-model-scrim")
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
        .on_press(|s: &mut AppState| s.speak.model_menu = false);
    let chosen = if exact_ukrainian(s) { "holos".to_owned() } else { model_for(s, &code) };
    let mut list = col().w_full().gap(2.0);
    for id in model_ids(s, &code) {
        let on = chosen == id;
        let help = match id.as_str() {
            "auto" => t("speak.model_auto_help"),
            "holos" => t("speak.model_holos"),
            _ => model_help(&id),
        };
        let label = model_label(s, &id);
        let model = s.shell.speech_models.iter().find(|m| m.id == id);
        let clear = model.and_then(|m| m.quality.get(&code)).and_then(|status| clarity_badge(p, &id, status));
        let speed = model.filter(|m| m.speed > 0.0).map(|m| {
            badge(p, &format!("{}×", m.speed), Tone::Neutral)
                .key(format!("speed-{id}"))
                .help(tf("speak.model_speed_help", &[("x", &m.speed)]))
        });
        let why = licence::personal_only(s, Item::Model(&id));
        let dim = if why.is_some() { 0.42 } else { 1.0 };
        let facts: Vec<El> = if why.is_some() { Vec::new() } else { clear.into_iter().chain(speed).collect() };
        let item = row()
            .key(format!("speak-model-{id}"))
            .role("button")
            .label(label.clone())
            .checked(on)
            .w_full()
            .min_h(40.0)
            .px(12.0)
            .py(6.0)
            .gap(10.0)
            .center_y()
            .radius(16.0)
            .fill(if on { p.accent.alpha(0.16) } else { Color::TRANSPARENT })
            .motion(motion::UI)
            .child(
                col()
                    .grow(1.0)
                    .min_w(0.0)
                    .gap(1.0)
                    .child(
                        row()
                            .gap(6.0)
                            .center_y()
                            .child(text(label).font(ty::LABEL).color(p.text).opacity(dim).a11y_hidden())
                            .children(facts),
                    )
                    .child(
                        text(why.clone().unwrap_or(help)).font(ty::CAPTION).color(p.text_faint).wrap().a11y_hidden(),
                    ),
            )
            .child(el().w(16.0).children(on.then(|| icon_el(&icons::CHECK, 14.0, p.accent))));
        list = list.child(match why {
            Some(why) => item.aria_disabled(true).focusable(true).help(why),
            None => item.hover(p.glass_hover).focusable(true).on_press(move |s: &mut AppState| {
                s.speak.model_menu = false;
                pick_model(s, &id);
            }),
        });
    }
    let panel = col()
        .key("speak-model-menu")
        .w(340.0)
        .padding(10.0)
        .radius(theme::radius::PANEL + 4.0)
        .fill(rune::oklcha(0.2, 0.03, 255.0, 0.97))
        .gradient(p.glass_top, p.glass_bottom)
        .border_gradient(1.0, p.rim_top, p.rim_bottom)
        .shadow(18.0, 50.0, p.shadow)
        .backdrop_blur(28.0)
        .min_h(0.0)
        // A press on a greyed model stays here: it would reach the scrim and close the menu.
        .on_press(|_: &mut AppState| {})
        .anchored_fit("speak-model-chip", Side::Bottom, Align::End, 8.0)
        .transition(rune::Transition::scale(0.98))
        .child(
            col()
                .key("speak-model-list")
                .w_full()
                .shrink()
                .min_h(0.0)
                .scroll(ScrollSpec { stick_bottom: false })
                .scroll_edge_fade(12.0)
                .child(list),
        );
    Some(
        el().key("speak-model-layer")
            .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
            .child(scrim)
            .child(glass_edge(p, panel)),
    )
}

pub fn model_languages(s: &AppState) -> Option<&[String]> {
    s.shell.speech_models.iter().find(|m| m.id == s.speak.model && usable(s, &m.id)).map(|m| m.languages.as_slice())
}

pub(super) fn take_settings(s: &mut AppState, was: &Value) {
    let number = |key: &str| was[key].as_f64().map(|n| n as f32);
    if let Some(speed) = number("speed") {
        (s.speak.speed, s.speak.speed_dirty) = (speed, true);
    }
    s.speak.voice_match = number("voice_match").unwrap_or(s.speak.voice_match);
    match was["quality"].as_str() {
        Some("fast") => s.speak.quality = Quality::Fast,
        Some("best") => s.speak.quality = Quality::Best,
        _ => {}
    }
    let model = was["model"].as_str().filter(|id| usable(s, id)).unwrap_or("auto").to_owned();
    // A greyed choice reads as Auto already, and comes back in Personal mode.
    if model != "auto" || usable(s, &s.speak.model) {
        (s.speak.model, s.speak.model_dirty) = (model, true);
    }
    // "own" is also what the engine keeps where the accent is no choice.
    let native = was["accent"] == "native-us";
    if native || accent_param(s, was["language"].as_str().unwrap_or_default()).is_some() {
        (s.speak.native_accent, s.speak.accent_dirty) = (native, true);
    }
}

fn pick_model(s: &mut AppState, id: &str) {
    // HolosTTS is OmniVoice's place with exact stress on; another model turns exact stress off.
    let holos = id == "holos";
    if s.speak.exact_stress != holos && usable(s, "holos") && holos_offered(s, &style_language(s)) {
        s.speak.exact_stress = holos;
        if !s.shell.scripted() {
            super::onboarding::save_setting("exact_stress", serde_json::json!(holos));
        }
    }
    let id = if holos { "omnivoice" } else { id };
    s.speak.model = id.to_owned();
    s.speak.model_dirty = true;
    // A book keeps its language: a model that does not speak it gives way to Auto, as the note under Model says.
    if s.screen != Screen::Speak || s.book.shown {
        return;
    }
    let Some(langs) = model_languages(s).map(<[String]>::to_vec) else { return };
    if langs.contains(&style_language(s)) {
        return;
    }
    let own = shell::active_voice(s).map(|v| v.lang().to_owned());
    let next = own
        .filter(|v| langs.contains(v))
        .or_else(|| langs.iter().find(|l| *l == "en").cloned())
        .or_else(|| langs.first().cloned());
    if let Some(next) = next {
        set_language(s, &next);
    }
}

fn language_row(s: &AppState, p: Palette) -> El {
    let code = style_language(s);
    let voice = shell::active_voice(s);
    let head = row()
        .key("speak-lang")
        .w_full()
        .center_y()
        .justify_between()
        .gap(10.0)
        .child(
            col()
                .grow(1.0)
                .gap(1.0)
                .min_w(0.0)
                .child(text(t("speak.language")).font(ty::LABEL).color(p.text))
                .child(text(t("speak.language_caption")).font(ty::CAPTION).color(p.text_faint).wrap()),
        )
        .child(lang::chip(&p, "speak-lang-chip", &lang::label(&code), lang::Target::Speak, voice.is_some()));
    let mut c = col().w_full().gap(8.0).child(head);
    if let Some(found) = s
        .speak
        .text_language
        .clone()
        .filter(|f| !(s.screen == Screen::Speak && s.book.shown) && !code.starts_with(f.as_str()))
    {
        let note = tf("speak.text_language", &[("lang", &lang::name(&found)), ("picked", &lang::name(&code))]);
        c = c.child(
            col()
                .key("speak-text-lang")
                .w_full()
                .gap(8.0)
                .padding(10.0)
                .radius(super::theme::radius::CONTROL)
                .fill(p.warn.alpha(0.08))
                .border(1.0, p.warn.alpha(0.25))
                .child(text(note).font(ty::CAPTION).color(p.warn).wrap())
                .child(
                    row().child(
                        Button::new(t("speak.switch_language"))
                            .small()
                            .icon(&lang::GLOBE)
                            .key("speak-text-lang-switch")
                            .on_press(move |s| set_language(s, &found))
                            .build(p),
                    ),
                ),
        );
    }
    if exact_ukrainian(s) {
        c = c.child(text(t("speak.stress_exact")).font(ty::CAPTION).color(p.text_faint).wrap());
    } else if code == "uk" {
        c = c.child(
            text(tf("speak.stress_hint", &[("word", &"співак+ом")])).font(ty::CAPTION).color(p.text_faint).wrap(),
        );
        if !super::setuprun::has(s, "ukrainian") && usable(s, "holos") {
            c = c.child(super::setuprun::install_line(s, p, "ukrainian", &t("speak.exact_stress")));
        }
    } else if code == "ru" {
        c = c.child(text(tf("speak.stress_hint", &[("word", &"м+ука")])).font(ty::CAPTION).color(p.text_faint).wrap());
    }
    // The voice is copied from its clip and the clip's words, which Whisper writes down badly in these languages.
    if let Some(clip) = voice.map(|v| if v.references.contains(&code) { code.as_str() } else { v.lang() })
        && super::setuprun::OMNIASR_LANGUAGES.contains(&clip)
        && !super::setuprun::has(s, "omniasr")
    {
        c = c.child(super::setuprun::install_line(
            s,
            p,
            "omniasr",
            &tf("components.omniasr.need", &[("language", &lang::name(clip))]),
        ));
    }
    // HolosTTS takes only the timbre from the reference clip, never its accent: a clip in another language is fine.
    if let Some(v) = voice.filter(|v| v.lang() != code && !exact_ukrainian(s) && copies_accent(s, &code)) {
        let (rec, target) = (lang::name(v.lang()), lang::name(&code));
        let has_ref = v.references.contains(&code);
        if accent_applies(s, &code) {
            // The Accent choice below says what happens and offers the English clip.
            return c;
        }
        let hint = if has_ref {
            tf("speak.recorded_in_has_ref", &[("recorded", &rec), ("lang", &target)])
        } else {
            tf("speak.recorded_in_no_ref", &[("recorded", &rec), ("lang", &target)])
        };
        let mut box_ = col()
            .key("speak-lang-hint")
            .w_full()
            .gap(8.0)
            .padding(10.0)
            .radius(super::theme::radius::CONTROL)
            .fill(p.accent.alpha(0.07))
            .border(1.0, p.accent.alpha(0.2))
            .child(text(hint).font(ty::CAPTION).color(p.text_dim).wrap());
        if !has_ref {
            let c2 = code.clone();
            box_ = box_.child(
                row().child(
                    Button::new(tf("speak.record_reference", &[("lang", &target)]))
                        .small()
                        .icon(&icons::MIC)
                        .key("speak-lang-ref")
                        .on_press(move |s| {
                            super::refclip::start_language(s, &c2);
                            shell::set_screen(s, Screen::Voices);
                        })
                        .build(p),
                ),
            );
        }
        c = c.child(box_);
    }
    c
}

pub(crate) fn accent_summary(s: &AppState) -> String {
    if !native_possible(s) {
        return t("speak.summary_own_not_set_up");
    }
    if !s.speak.native_accent {
        return t("speak.summary_own");
    }
    match s.speak.native_voice {
        NativeVoice::Auto => t("speak.summary_native_closest"),
        NativeVoice::Male => t("speak.summary_native_male"),
        NativeVoice::Female => t("speak.summary_native_female"),
    }
}

pub(crate) fn accent_block(s: &AppState, p: Palette, key: &str) -> El {
    let voice = shell::active_voice(s);
    let trained = voice.is_some_and(|v| v.trained);
    let possible = native_possible(s);
    let rec = voice.map(|v| lang::name(v.reference_lang())).unwrap_or_default();
    let detected = voice.is_some_and(|v| v.reference_language.is_some());
    let native = possible && s.speak.native_accent;
    let pick = segmented_fill(
        p,
        &format!("{key}-pick"),
        &[&t("speak.accent_native"), &t("speak.accent_own")],
        &[
            &if trained && !s.shell.zero_shot_vc {
                t("speak.accent_native_help_trained")
            } else if possible {
                t("speak.accent_native_help_zero_shot")
            } else {
                t("speak.accent_native_help_missing")
            },
            &t("speak.accent_own_help"),
        ],
        usize::from(!native),
        possible,
        |s, i| {
            s.speak.native_accent = i == 0;
            s.speak.accent_dirty = true;
        },
    );
    let caption = if native && trained && !s.shell.zero_shot_vc {
        t("speak.accent_caption_trained")
    } else if native {
        t("speak.accent_caption_zero_shot")
    } else if detected {
        tf("speak.accent_caption_clip", &[("lang", &rec)])
    } else {
        tf("speak.accent_caption_recordings", &[("lang", &rec)])
    };
    let mut c = col()
        .key(key.to_owned())
        .w_full()
        .gap(8.0)
        .child(text(t("speak.accent")).font(ty::LABEL).color(p.text))
        .child(pick)
        .child(text(caption).font(ty::CAPTION).color(p.text_faint).wrap());
    if !native {
        let hint = if possible { t("speak.accent_hint") } else { t("speak.accent_hint_missing") };
        c = c.child(
            col()
                .key(format!("{key}-hint"))
                .w_full()
                .gap(8.0)
                .padding(10.0)
                .radius(theme::radius::CONTROL)
                .fill(p.warn.alpha(0.08))
                .border(1.0, p.warn.alpha(0.25))
                .child(text(hint).font(ty::CAPTION).color(if possible { p.text_dim } else { p.warn }).wrap())
                .child(
                    row().gap(8.0).child(
                        Button::new(t("speak.add_english_clip"))
                            .small()
                            .icon(&icons::MIC)
                            .key(format!("{key}-add-en"))
                            .on_press(|s| add_reference(s, "en"))
                            .build(p),
                    ),
                )
                .children(
                    (!s.shell.zero_shot_vc)
                        .then(|| super::setuprun::install_line(s, p, "native_accent", &t("speak.native_accent"))),
                ),
        );
    }
    // A book's voices each get the native speaker closest to their own pitch.
    if native && !(s.screen == Screen::Speak && s.book.shown) {
        let v = s.speak.native_voice;
        let sel = match v {
            NativeVoice::Auto => 0,
            NativeVoice::Male => 1,
            NativeVoice::Female => 2,
        };
        let pick = segmented_fill(
            p,
            &format!("{key}-speaker-pick"),
            &[&t("speak.speaker_auto"), &t("speak.speaker_male"), &t("speak.speaker_female")],
            &[&t("speak.speaker_auto_help"), &t("speak.speaker_male_help"), &t("speak.speaker_female_help")],
            sel,
            true,
            |s, i| {
                s.speak.native_voice = [NativeVoice::Auto, NativeVoice::Male, NativeVoice::Female][i.min(2)];
                s.speak.accent_dirty = true;
            },
        );
        c = c.child(
            row()
                .key(format!("{key}-speaker"))
                .w_full()
                .center_y()
                .gap(10.0)
                .child(text(t("speak.speaker")).font(ty::LABEL).color(p.text))
                .child(el().grow(1.0).min_w(0.0).child(pick)),
        );
    }
    c
}

pub(crate) fn results_head(
    s: &AppState,
    p: Palette,
    kind: trash::Kind,
    count: usize,
    more: bool,
    chip_key: &str,
) -> El {
    row()
        .key(format!("{chip_key}-head"))
        .pin(None, Some(16.5), Some(22.0), None)
        .gap(8.0)
        .center_y()
        .children((count > 0).then(|| badge(p, &format!("{count}{}", if more { "+" } else { "" }), Tone::Neutral)))
        .child(super::history::refresh_button(s, p, kind))
        .child(super::formats::output_chip(s, p, chip_key))
}

fn results_panel(s: &AppState, p: Palette, own_scroll: bool) -> El {
    let more = super::history::has_older(s, trash::Kind::Speak);
    let head = results_head(s, p, trash::Kind::Speak, s.speak.takes.len(), more, "speak-outfmt");
    let body = if s.speak.takes.is_empty() {
        col().key("takes-empty").w_full().grow(1.0).justify_center().child(empty_state(
            p,
            &icons::WAVE,
            &t("speak.results_empty"),
            &t("speak.results_empty_sub"),
        ))
    } else {
        let list = col()
            .w_full()
            .gap(8.0)
            .children(s.speak.takes.iter().map(|t| take_row(s, p, t)))
            .children(more.then(|| super::history::older_button(s, p, trash::Kind::Speak)));
        if own_scroll {
            col()
                .key("takes")
                .w_full()
                .grow(1.0)
                .min_h(0.0)
                .scroll(ScrollSpec { stick_bottom: false })
                .scroll_edge_fade(14.0)
                .child(list)
        } else {
            col().key("takes").w_full().child(list)
        }
    };
    section_panel(p, &t("speak.results"))
        .key("results-panel")
        .w_full()
        .grow(1.0)
        .min_h(0.0)
        .gap(10.0)
        .child(head)
        .child(body)
}

/// Line breaks would make the truncated label as tall as the paragraph.
fn one_line(text: &str) -> String {
    let flat = text.split_whitespace().collect::<Vec<_>>().join(" ");
    match flat.char_indices().nth(140) {
        Some((i, _)) => format!("{}…", &flat[..i]),
        None => flat,
    }
}

fn take_row(s: &AppState, p: Palette, take: &Take) -> El {
    let id = take.id;
    let on = playbar::playing(s, &take.play);
    let play = el()
        .key(format!("play{id}"))
        .role("button")
        .label(if on { t("speak.pause") } else { t("speak.play") })
        .size(36.0, 36.0)
        .radius(18.0)
        .center()
        .hover(rune::Color::WHITE.alpha(0.1))
        .focusable(true)
        .motion(motion::UI)
        .on_press(move |s: &mut AppState| toggle_take(s, id))
        .child(icon_el(if on { &icons::PAUSE } else { &icons::PLAY }, 15.0, p.on_accent));
    let play = accent_glass(p, play);
    let path = take.path.clone();
    let path2 = take.path.clone();
    let reveal = icon_button(p, &format!("reveal{id}"), &icons::FOLDER, &t("speak.show_in_folder"), move |s| {
        if let Err(e) = reveal_file(&path) {
            shell::toast(s, Tone::Danger, e);
        }
    });
    let open = icon_button(p, &format!("open{id}"), &icons::OPEN, &t("speak.open_take"), move |s| {
        if let Err(e) = open_file(&path2) {
            shell::toast(s, Tone::Danger, e);
        }
    });
    let meta = match take.elapsed_s {
        Some(e) => tf("speak.take_meta", &[("length", &fmt_time(take.duration_s)), ("secs", &format!("{e:.1}"))]),
        None => fmt_time(take.duration_s),
    };
    let menu = super::formats::Menu {
        anchor: format!("export-take{id}"),
        src: take.path.clone(),
        audio: take.play.clone(),
        duration_s: take.duration_s,
        ..Default::default()
    };
    let why = licence::personal_only(s, Item::Result { personal: take.personal });
    let export = super::formats::export_button(p, menu, true, why.clone());
    glass_card(p)
        .key(format!("take{id}"))
        .w_full()
        .padding(10.0)
        .gap(10.0)
        .child(
            row().w_full().gap(10.0).center_y().child(play).child(
                col()
                    .grow(1.0)
                    .min_w(0.0)
                    .gap(1.0)
                    .child(
                        text(one_line(&take.text))
                            .key("take-name")
                            .font(ty::LABEL)
                            .color(p.text)
                            .opacity(if why.is_some() { licence::GREYED } else { 1.0 })
                            .truncate(),
                    )
                    .child(
                        row()
                            .w_full()
                            .flex_wrap()
                            .gap(8.0)
                            .center_y()
                            .child(text(meta).font(ty::CAPTION).color(p.text_faint))
                            .children(why.map(|why| licence::personal_note(p, format!("take-personal{id}"), why))),
                    ),
            ),
        )
        .child(if trash::confirming(s, trash::Kind::Speak, id) {
            trash::confirm_row(s, p, trash::Kind::Speak, id, &take.path, &take.play)
        } else {
            row().w_full().gap(8.0).center_y().child(export).child(reveal).child(open).child(trash::button(
                p,
                trash::Kind::Speak,
                id,
            ))
        })
}

const SAMPLE: &str = "Welcome back. In a few seconds this paragraph will be read in my own voice, one sentence after another, \
starting to play before the last sentence has even been generated.";

fn demo_voice(s: &mut AppState, trained: bool) {
    s.screen = Screen::Speak;
    s.shell.voices = vec![
        VoiceInfo {
            id: "me".into(),
            name: "My voice".into(),
            preset: Some("standard".into()),
            dataset_minutes: 6.4,
            parts: 5,
            trained,
            trained_epochs: if trained { 300 } else { 0 },
            ..Default::default()
        },
        VoiceInfo {
            id: "pro".into(),
            name: "Studio take".into(),
            preset: Some("pro".into()),
            dataset_minutes: 15.0,
            parts: 12,
            trained: true,
            trained_epochs: 300,
            ..Default::default()
        },
    ];
    s.shell.active_voice = Some("me".into());
    s.shell.set_engine(EngineStatus::Ready {
        device: Some("NVIDIA GeForce RTX 4070".into()),
        tts: Some("ready".into()),
        rvc: Some("ready".into()),
    });
}

fn demo_takes(s: &mut AppState) {
    let mk = |id, text: &str, d, e| Take {
        id,
        text: text.into(),
        voice: "My voice".into(),
        path: format!("/tmp/out{id}.wav").into(),
        play: format!("/tmp/out{id}.wav").into(),
        duration_s: d,
        elapsed_s: Some(e),
        created: 0.0,
        personal: true,
    };
    s.speak.takes = vec![
        mk(
            3,
            "Welcome back. In a few seconds this paragraph will be read in my own voice.\n\nA second paragraph follows after an empty line, and a third one after it.\n\nThat is all.",
            14.2,
            9.1,
        ),
        mk(2, "The quick brown fox jumps over the lazy dog.", 3.8, 2.6),
        mk(1, "Hello, this is a test of my cloned voice.", 3.1, 2.2),
    ];
}

pub fn scene_idle(s: &mut AppState) {
    demo_voice(s, true);
}

pub fn scene_typed(s: &mut AppState) {
    demo_voice(s, true);
    s.speak.text = TextEdit::new(SAMPLE);
}

const SAMPLE_UK: &str = "Привіт! За хвилину цей абзац прозвучить моїм власним голосом, речення за реченням, і почне грати ще до того, як буде готове останнє.";

pub fn scene_language_uk(s: &mut AppState) {
    demo_voice(s, true);
    s.speak.text = TextEdit::new(SAMPLE_UK);
    s.speak.languages.insert("me".into(), "uk".into());
}

pub fn scene_text_language(s: &mut AppState) {
    demo_voice(s, true);
    s.speak.text = TextEdit::new(SAMPLE_UK);
    s.speak.text_language = Some("uk".into());
}

fn demo_status(id: &str, lang: &str) -> &'static str {
    match (id, lang) {
        ("voxcpm", "he") => "fair",
        (_, "he") => "weak",
        _ => "good",
    }
}

pub(crate) fn demo_models(s: &mut AppState) {
    use crate::engine::protocol::SpeechModel;
    let model = |id: &str, name: &str, langs: &[&str]| SpeechModel {
        id: id.into(),
        name: name.into(),
        languages: langs.iter().map(|c| (*c).to_owned()).collect(),
        auto: if id == "omnivoice" { langs.iter().map(|c| (*c).to_owned()).collect() } else { Vec::new() },
        quality: langs.iter().map(|c| ((*c).to_owned(), demo_status(id, c).to_owned())).collect(),
        speed: match id {
            "omnivoice" => 7.8,
            "voxcpm" => 1.1,
            "chatterbox" => 2.8,
            "zonos" => 13.7,
            "qwen" => 3.6,
            _ => 5.0,
        },
        design: matches!(id, "omnivoice" | "voxcpm" | "qwen"),
        design_languages: match id {
            "omnivoice" | "voxcpm" | "qwen" => langs.iter().map(|c| (*c).to_owned()).collect(),
            _ => Vec::new(),
        },
        design_with: Default::default(),
        design_quality: Default::default(),
        marks: match id {
            "omnivoice" => ["laugh", "sigh", "oh", "ah", "hmm", "slow", "fast"].as_slice(),
            "voxcpm" | "zonos" => &["whisper", "shout", "sad", "happy", "angry", "slow", "fast"],
            _ => &["slow", "fast"],
        }
        .iter()
        .map(|m| (*m).to_owned())
        .collect(),
    };
    s.shell.speech_models = vec![
        model("omnivoice", "OmniVoice", &["en", "uk", "de", "pl", "he"]),
        model("voxcpm", "VoxCPM2", &["en", "de", "pl", "he"]),
        model("chatterbox", "Chatterbox", &["en", "de", "pl", "he"]),
        model("zonos", "ZONOS3-Mini", &["en", "uk", "de", "pl", "he"]),
        model("dots", "dots.tts", &["en", "uk", "de", "pl", "he"]),
        model("qwen", "Qwen3-TTS", &["en", "de"]),
    ];
}

pub fn scene_models(s: &mut AppState) {
    demo_voice(s, true);
    demo_models(s);
    s.speak.text = TextEdit::new(SAMPLE);
    s.speak.model = "voxcpm".into();
}

pub fn scene_model_menu(s: &mut AppState) {
    scene_models(s);
    s.speak.model_menu = true;
}

const SAMPLE_MARKS: &str = "Well [laugh] that went better than I thought. [whisper] Don't tell anyone yet. \
[slow] We start on Monday.";

pub fn scene_marks(s: &mut AppState) {
    scene_models(s);
    s.speak.model = "chatterbox".into();
    s.speak.text = TextEdit::new(SAMPLE_MARKS);
}

pub fn scene_marks_menu(s: &mut AppState) {
    scene_marks(s);
    s.speak.model = "omnivoice".into();
    s.speak.marks_menu = true;
}

pub fn scene_marks_menu_voxcpm(s: &mut AppState) {
    scene_marks_menu(s);
    s.speak.model = "voxcpm".into();
}

pub fn scene_marks_menu_chatterbox(s: &mut AppState) {
    scene_marks_menu(s);
    s.speak.model = "chatterbox".into();
}

pub fn scene_guide(s: &mut AppState) {
    scene_marks(s);
    s.speak.guide = true;
}

pub fn scene_model_unsupported(s: &mut AppState) {
    scene_language_uk(s);
    demo_models(s);
    s.speak.model = "chatterbox".into();
}

pub fn scene_language_uk_no_extension(s: &mut AppState) {
    scene_language_uk(s);
    s.shell.components = Some(
        ["speech", "omnivoice", "training", "translation", "native_accent", "music_removal"].map(String::from).to_vec(),
    );
}

fn demo_voice_uk(s: &mut AppState, trained: bool) {
    demo_voice(s, trained);
    for v in &mut s.shell.voices {
        v.language = "uk".into();
    }
    s.speak.languages.insert("me".into(), "en".into());
    s.speak.text = TextEdit::new(SAMPLE);
}

pub fn scene_history(s: &mut AppState) {
    demo_voice(s, true);
    let id = s.speak.new_take_id();
    s.speak.takes.push(Take {
        id,
        text: "Good morning! This one was made just now, after the restart.".into(),
        voice: "My voice".into(),
        path: "/data/outputs/20261113_150102.mp3".into(),
        play: "/data/tmp/play/20261113_150102.wav".into(),
        duration_s: 4.2,
        elapsed_s: Some(3.1),
        created: 1_794_582_062.0,
        personal: true,
    });
    let page = json!({ "more": true, "results": [
        { "id": "20261113_141500", "kind": "speak", "legacy": false, "name": "20261113_141500.mp3", "created": 1_794_578_900.5,
          "path": "/data/outputs/20261113_141500.mp3", "path_play": null, "video_path": null, "duration_s": 14.2, "elapsed_s": 9.1,
          "format": "mp3", "voice_id": "me", "voice_name": "My voice", "language": "en", "accent": "own",
          "text": "Welcome back. In a few seconds this paragraph will be read in my own voice.\n\nA second paragraph follows." },
        { "id": "20261113_101010", "kind": "speak", "legacy": false, "name": "20261113_101010.wav", "created": 1_794_564_610.0,
          "path": "/data/outputs/20261113_101010.wav", "path_play": "/data/outputs/20261113_101010.wav", "video_path": null,
          "duration_s": 3.8, "elapsed_s": 2.6, "format": "wav", "voice_id": "me", "voice_name": "My voice", "language": "uk",
          "text": "Привіт! Це перевірка мого голосу." },
        { "id": "20261112_193613", "kind": "speak", "legacy": true, "name": "20261112_193613.mp3", "created": 1_794_512_173.0,
          "path": "/data/outputs/20261112_193613.mp3", "path_play": null, "video_path": null, "duration_s": 81.37, "elapsed_s": null, "format": "mp3" },
        { "id": "20261112_182807", "kind": "speak", "legacy": true, "name": "20261112_182807.mp3", "created": 1_794_508_087.0,
          "path": "/data/outputs/20261112_182807.mp3", "path_play": null, "video_path": null, "duration_s": 81.41, "elapsed_s": null, "format": "mp3" }
    ]});
    let page: protocol::OutputsPage = serde_json::from_value(page).expect("scene page");
    super::history::scene_page(s, trash::Kind::Speak, page.results, page.more);
}

pub fn scene_accent_native(s: &mut AppState) {
    demo_voice_uk(s, true);
    demo_takes(s);
}

pub fn scene_accent_own(s: &mut AppState) {
    demo_voice_uk(s, true);
    s.speak.native_accent = false;
}

pub fn scene_accent_untrained(s: &mut AppState) {
    demo_voice_uk(s, false);
}

pub fn scene_accent_zero_shot(s: &mut AppState) {
    demo_voice_uk(s, false);
    s.shell.zero_shot_vc = true;
    demo_takes(s);
}

pub fn scene_accent_foreign_ref(s: &mut AppState) {
    demo_voice(s, false);
    s.shell.voices[0].reference_language = Some("uk".into());
    s.shell.voices[0].references = vec!["uk".into()];
    s.speak.text = TextEdit::new(SAMPLE);
}

pub fn scene_accent_foreign_ref_zero_shot(s: &mut AppState) {
    scene_accent_foreign_ref(s);
    s.shell.zero_shot_vc = true;
}

pub fn scene_accent_foreign_ref_trained(s: &mut AppState) {
    scene_accent_foreign_ref(s);
    s.shell.voices[0].trained = true;
    s.shell.voices[0].trained_epochs = 300;
}

pub fn scene_language_picker(s: &mut AppState) {
    scene_language_uk(s);
    s.langpick.open = Some((lang::Target::Speak, "speak-lang-chip".into()));
}

pub fn scene_generating(s: &mut AppState) {
    demo_voice(s, true);
    s.speak.text = TextEdit::new(SAMPLE);
    demo_takes(s);
    s.speak.takes.truncate(2);
    let mut a = Active::new(1, -6.6, SAMPLE.into(), "My voice".into());
    a.job = Some("job1".into());
    (a.chunks, a.total, a.exact, a.audible, a.began, a.audio_s) = (1, 3, true, true, true, 9.0);
    a.seg_chars = vec![80, 70, 60];
    let loaded = generated(&a);
    s.speak.gen_ = Gen::Active(a);
    super::playbar::scene_live(s, &one_line(SAMPLE), 3.4, 9.0, loaded);
}

pub fn scene_buffering(s: &mut AppState) {
    demo_voice(s, true);
    s.speak.text = TextEdit::new(SAMPLE);
    demo_takes(s);
    s.speak.takes.truncate(2);
    let mut a = Active::new(1, -4.2, SAMPLE.into(), "My voice".into());
    a.job = Some("job1".into());
    (a.chunks, a.total, a.exact, a.audio_s, a.rtf) = (1, 4, true, 8.0, 1.2);
    a.seg_chars = vec![90, 80, 85, 70];
    a.held = vec!["/tmp/c0.wav".into()];
    s.speak.gen_ = Gen::Active(a);
}

pub fn scene_preparing(s: &mut AppState) {
    demo_voice(s, true);
    s.speak.text = TextEdit::new(SAMPLE);
    s.shell.preparing = Some("me".into());
}

pub fn scene_done(s: &mut AppState) {
    demo_voice(s, true);
    s.speak.text = TextEdit::new(SAMPLE);
    demo_takes(s);
}

pub fn scene_trash_confirm(s: &mut AppState) {
    scene_done(s);
    trash::scene_confirm(s, trash::Kind::Speak, 2);
    let take = &s.speak.takes[0];
    let (path, title) = (take.play.to_string_lossy().into_owned(), one_line(&take.text));
    playbar::scene_now(
        s,
        &path,
        title,
        Said::key("speak.playbar_result"),
        playbar::Source::Speak,
        playbar::Status::Playing,
        4.0,
        14.2,
    );
}

pub fn scene_toast_long(s: &mut AppState) {
    scene_done(s);
    shell::toast(
        s,
        Tone::Warning,
        "The reference clip is Ukrainian speech, so the English carries that accent. Add an English clip under Other languages in Voices, or choose Native (American) in Accent.",
    );
}

pub fn scene_export_menu(s: &mut AppState) {
    demo_voice(s, true);
    s.formats.scene_ready();
    s.speak.text = TextEdit::new(SAMPLE);
    demo_takes(s);
    s.formats.menu = Some(super::formats::Menu {
        anchor: "export-take3".into(),
        src: "/tmp/out3.wav".into(),
        audio: "/tmp/out3.wav".into(),
        duration_s: 14.2,
        ..Default::default()
    });
    s.formats.format = "opus".into();
}

pub fn scene_export_video(s: &mut AppState) {
    scene_export_menu(s);
    super::formats::scene_video(s);
}

pub fn scene_output_menu(s: &mut AppState) {
    demo_voice(s, true);
    s.formats.scene_ready();
    s.speak.text = TextEdit::new(SAMPLE);
    demo_takes(s);
    s.formats.output = "mp3".into();
    s.formats.output_menu = Some("speak-outfmt".into());
}

pub fn scene_no_voice(s: &mut AppState) {
    s.screen = Screen::Speak;
    s.shell.set_engine(EngineStatus::Ready { device: None, tts: Some("ready".into()), rvc: Some("ready".into()) });
}

pub fn scene_engine_starting(s: &mut AppState) {
    s.screen = Screen::Speak;
    s.speak.text = TextEdit::new("Hello there.");
    s.shell.set_engine(EngineStatus::Starting { since: 0.0 });
}

pub fn scene_engine_stopped(s: &mut AppState) {
    s.screen = Screen::Speak;
    s.speak.text = TextEdit::new("Hello there.");
    s.shell.set_engine(EngineStatus::Stopped { code: Some(1), detail: Said::default() });
}

pub fn scene_error(s: &mut AppState) {
    scene_typed(s);
    let e =
        EngineError::new("bad_request", "No installed voice model speaks Polish. Install one in Settings > Modules.")
            .with_detail("no voice model speaks 'pl' (available: en, uk)");
    let text = friendly_error(&e);
    shell::toast(s, Tone::Danger, text);
}

pub fn models_missing() -> EngineStatus {
    EngineStatus::Ready {
        device: Some("NVIDIA GeForce RTX 4070".into()),
        tts: Some("missing".into()),
        rvc: Some("ready".into()),
    }
}

pub fn scene_engine_models_missing(s: &mut AppState) {
    demo_voice(s, true);
    s.speak.text = TextEdit::new("Hello there.");
    s.shell.set_engine(models_missing());
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[
    shell::Asked {
        what: "speech",
        ask: |s| s.speak.gen_ = Gen::Active(Active::new(7, 0.0, "Hello.".into(), "a".into())),
        asks: |s| s.speak.is_generating(),
        waits: Some("modules.busy_speech"),
    },
    shell::Asked {
        what: "the language of the text",
        ask: |s| s.speak.lang_req = Some(7),
        asks: |s| s.speak.lang_req.is_some(),
        waits: None,
    },
];

#[cfg(test)]
mod text_tests {
    use super::*;

    #[test]
    fn a_code_without_its_own_text_shows_the_engine_message() {
        let msg = "OmniVoice cannot run now: there is not enough free RAM for it. Close other programs, or pick another model.";
        assert_eq!(friendly_error(&EngineError::new("no_memory", msg)), msg);
    }

    #[test]
    fn a_language_shows_the_clarity_of_the_model_that_reads_it() {
        let mut s = AppState::default();
        demo_models(&mut s);
        s.speak.model = "auto".into();
        assert_eq!(clarity(&s, "he"), Some("weak"));
        s.speak.model = "voxcpm".into();
        assert_eq!(clarity(&s, "he"), Some("fair"));
        assert_eq!(clarity(&s, "uk"), Some("good"));
        assert_eq!(clarity(&s, "eo"), None);
    }

    #[test]
    fn zonos_reads_english_without_the_accent_converter() {
        let mut s = AppState::default();
        scene_accent_native(&mut s);
        demo_models(&mut s);
        s.speak.model = "omnivoice".into();
        assert!(accent_param(&s, "en").is_some());
        s.speak.model = "zonos".into();
        assert!(accent_param(&s, "en").is_none() && !accent_applies(&s, "en"));
    }

    #[test]
    fn auto_stays_in_the_model_menu_beside_holos() {
        let mut s = AppState::default();
        scene_language_uk(&mut s);
        demo_models(&mut s);
        assert_eq!(
            model_ids(&s, "uk"),
            ["holos", "auto", "omnivoice", "voxcpm", "chatterbox", "zonos", "dots", "qwen"]
        );
        s.speak.exact_stress = true;
        let saved = super::super::onboarding::setting("exact_stress");
        pick_model(&mut s, "auto");
        assert!(!s.speak.exact_stress);
        assert_eq!(super::super::onboarding::setting("exact_stress"), saved);
        assert_eq!(s.speak.model, "auto");
        assert_eq!(model_ids(&s, "en")[0], "auto");
    }

    #[test]
    fn the_text_language_comes_from_its_own_answer() {
        let mut s = AppState::default();
        s.speak.lang_req = Some(7);
        on_engine(&mut s, &EngineMsg::Response { id: 8, result: Ok(json!({ "language": "de" })) });
        assert_eq!(s.speak.text_language, None);
        on_engine(&mut s, &EngineMsg::Response { id: 7, result: Ok(json!({ "language": "uk" })) });
        assert_eq!((s.speak.text_language.as_deref(), s.speak.lang_req), (Some("uk"), None));
    }

    #[test]
    fn text_comes_back_after_a_restart() {
        let dir = std::env::temp_dir().join(format!("mimvox-speak-text-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        // SAFETY: the only test in this binary that reads MIMVOX_DATA.
        unsafe { std::env::set_var("MIMVOX_DATA", &dir) };
        std::fs::write(dir.join("speak-text.txt"), "Доброго ранку!").unwrap();
        let mut s = AppState::default();
        assert!(keep_text(&mut s));
        assert_eq!(s.speak.text.text, "Доброго ранку!");
        s.speak.text = TextEdit::new("Нічого");
        assert!(!keep_text(&mut s));
        for _ in 0..50 {
            if std::fs::read_to_string(dir.join("speak-text.txt")).ok().as_deref() == Some("Нічого") {
                break;
            }
            std::thread::sleep(std::time::Duration::from_millis(20));
        }
        assert_eq!(std::fs::read_to_string(dir.join("speak-text.txt")).unwrap(), "Нічого");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn the_stress_hint_follows_the_language_in_style() {
        let _heavy = crate::ui::CPU_HEAVY.read().unwrap_or_else(|e| e.into_inner());
        crate::i18n::set_for_thread(crate::i18n::Lang::En);
        let shown = |lang: &str, book: bool| {
            let mut s = AppState::default();
            if book {
                crate::ui::book::scene_imported(&mut s);
                s.book.draft.as_mut().unwrap().file.language = lang.into();
            } else {
                scene_language_uk(&mut s);
                let voice = shell::active_voice(&s).map(|v| v.id.clone()).unwrap();
                s.speak.languages.insert(voice, lang.into());
            }
            crate::ui::language_tests::texts(s)
        };
        let ru = tf("speak.stress_hint", &[("word", &"м+ука")]);
        let uk = [tf("speak.stress_hint", &[("word", &"співак+ом")]), t("speak.stress_exact")];
        for book in [false, true] {
            let texts = shown("ru", book);
            assert!(texts.contains(&ru) && !texts.iter().any(|x| uk.contains(x)), "book {book}: {texts:?}");
            assert!(!shown("en", book).contains(&ru), "book {book}");
            let texts = shown("uk", book);
            assert!(texts.iter().any(|x| uk.contains(x)) && !texts.contains(&ru), "book {book}: {texts:?}");
        }
    }

    #[test]
    fn style_shows_only_what_the_model_that_reads_takes() {
        let _heavy = crate::ui::CPU_HEAVY.read().unwrap_or_else(|e| e.into_inner());
        crate::i18n::set_for_thread(crate::i18n::Lang::En);
        let shown = |model: &str| {
            let mut s = AppState::default();
            scene_models(&mut s);
            let voice = shell::active_voice(&s).map(|v| v.id.clone()).unwrap();
            s.speak.languages.insert(voice, "de".into());
            s.speak.model = model.into();
            assert_eq!(model_for(&s, "de"), model);
            let texts = crate::ui::language_tests::texts(s);
            ["speak.expressiveness", "speak.quality", "speak.quality_best_caption"].map(|k| texts.contains(&t(k)))
        };
        for (model, expected) in [
            ("auto", [true, true, true]),
            ("omnivoice", [true, true, true]),
            ("voxcpm", [false, true, false]),
            ("chatterbox", [true, false, false]),
            ("zonos", [true, false, false]),
            ("dots", [false, false, false]),
            ("qwen", [true, false, false]),
        ] {
            assert_eq!(shown(model), expected, "{model}");
        }
    }
}

#[cfg(test)]
mod undo_tests {
    use super::*;
    use rune::Mods;

    fn press(t: &mut TextEdit, key: Key, mods: Mods) {
        t.key(&KeyEvent { key, mods }, None);
    }

    fn type_text(t: &mut TextEdit, s: &str) {
        for c in s.chars() {
            press(t, Key::Text(c.to_string()), Mods::default());
        }
    }

    fn primary(shift: bool) -> Mods {
        Mods { cmd: true, shift, ..Mods::default() }
    }

    #[test]
    fn a_typing_run_is_one_step_and_a_caret_move_starts_another() {
        let mut t = TextEdit::new("");
        assert!(!can_undo(&t) && !can_redo(&t));
        type_text(&mut t, "Hello there");
        press(&mut t, Key::Left, Mods::default());
        type_text(&mut t, "X");
        assert_eq!(t.text, "Hello therXe");
        t.undo();
        assert_eq!(t.text, "Hello there");
        t.undo();
        assert_eq!(t.text, "");
        assert!(!can_undo(&t) && can_redo(&t));
        t.redo();
        t.redo();
        assert_eq!(t.text, "Hello therXe");
    }

    #[test]
    fn the_history_is_capped() {
        let mut t = TextEdit::new("");
        for i in 0..300 {
            t.insert(&format!("w{i} "));
        }
        let mut steps = 0;
        while can_undo(&t) {
            t.undo();
            steps += 1;
        }
        assert!((100..300).contains(&steps), "{steps} steps kept");
        assert!(t.text.starts_with("w0 w1 "), "the oldest edits stay in the text");
    }

    #[test]
    fn a_clear_and_an_opened_file_can_be_undone() {
        let mut t = TextEdit::new("Hello there.");
        type_text(&mut t, " More");
        replace_text(&mut t, "");
        assert_eq!(t.text, "");
        assert!(t.focused);
        t.undo();
        assert_eq!(t.text, "Hello there. More");
        assert_eq!(t.range(), (17, 17), "the caret comes back where it was");
        replace_text(&mut t, "From a file.\n\nSecond paragraph.");
        t.undo();
        assert_eq!(t.text, "Hello there. More");
        t.redo();
        assert_eq!(t.text, "From a file.\n\nSecond paragraph.");
    }

    #[test]
    fn new_typing_drops_the_redo() {
        let mut t = TextEdit::new("");
        type_text(&mut t, "one");
        t.undo();
        assert!(can_redo(&t));
        type_text(&mut t, "two");
        assert!(!can_redo(&t));
        t.redo();
        assert_eq!(t.text, "two");
    }

    #[test]
    fn the_shortcuts_use_the_same_history() {
        let mut t = TextEdit::new("");
        type_text(&mut t, "abc");
        replace_text(&mut t, "");
        press(&mut t, Key::Command('z'), primary(false));
        assert_eq!(t.text, "abc");
        press(&mut t, Key::Command('z'), primary(true));
        assert_eq!(t.text, "");
        press(&mut t, Key::Command('z'), primary(false));
        if !cfg!(target_os = "macos") {
            press(&mut t, Key::Command('y'), primary(false));
            assert_eq!(t.text, "");
        }
    }
}
