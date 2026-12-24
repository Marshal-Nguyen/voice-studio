//! "Reference clip" section of the active voice card (Voices screen).

use crate::engine::path::FullPath;
use std::collections::HashMap;
use std::path::{Path, PathBuf};

use rune::{El, col, el, row, text};
use serde_json::{Value, json};

use crate::audio::{CaptureEvent, Recorder};
use crate::engine::EngineMsg;
use crate::i18n::{Said, t, tf, tn};
use crate::state::{AppState, Screen};
use crate::ui::components::{Button, Tone, accent_glass, glass_card, icon_el, icons, level_meter};
use crate::ui::lang;
use crate::ui::playbar;
use crate::ui::shell::{self, VoiceInfo};
use crate::ui::theme::{Palette, motion, radius, ty};
use crate::ui::voices::kit::{self, BtnKind};

#[derive(Clone, Debug, Default)]
#[allow(dead_code)]
pub struct Clip {
    /// `part` (a recorded part) or `media` (a window of the combined media files).
    pub source: String,
    /// 1-based, in the order the files were given.
    pub file: Option<u32>,
    pub part: Option<u32>,
    pub title: Option<String>,
    pub start_s: f32,
    pub end_s: f32,
    pub duration_s: f32,
    /// Syllables per second.
    pub rate: f32,
    /// Fraction of the clip spent in pauses of 400 ms or more.
    pub pauses: f32,
    pub snr_db: f32,
    /// `natural`, `slow` or `fast` (against the voice's median rate).
    pub hint: String,
    pub recommended: bool,
    pub is_current: bool,
    pub manual: bool,
    pub preview_path: String,
}

impl Clip {
    fn from_json(v: &Value) -> Option<Clip> {
        let f = |k: &str| v.get(k).and_then(Value::as_f64).unwrap_or(0.0) as f32;
        let b = |k: &str| v.get(k).and_then(Value::as_bool).unwrap_or(false);
        let st = |k: &str| v.get(k).and_then(Value::as_str).map(str::to_owned);
        Some(Clip {
            source: st("source").unwrap_or_else(|| "part".into()),
            file: v.get("file").and_then(Value::as_u64).map(|p| p as u32),
            part: v.get("part").and_then(Value::as_u64).map(|p| p as u32),
            title: st("title").filter(|t| !t.is_empty()),
            start_s: f("start_s"),
            end_s: f("end_s"),
            duration_s: f("duration_s"),
            rate: f("rate"),
            pauses: f("pauses"),
            snr_db: f("snr_db"),
            hint: st("hint").unwrap_or_else(|| "natural".into()),
            recommended: b("recommended"),
            is_current: b("is_current"),
            manual: b("manual"),
            preview_path: st("preview_path")?,
        })
    }

    pub fn is_media(&self) -> bool {
        self.source == "media"
    }
}

#[derive(Clone, Debug, Default)]
pub struct Pool {
    pub files: usize,
    pub duration_s: f32,
    /// `None`: its clips go to `reference.wav`; else to `reference_<language>.wav`.
    pub language: Option<String>,
}

impl Pool {
    fn from_json(v: &Value) -> Option<Pool> {
        v.is_object().then(|| Pool {
            files: v.get("files").and_then(Value::as_u64).unwrap_or(0) as usize,
            duration_s: v.get("duration_s").and_then(Value::as_f64).unwrap_or(0.0) as f32,
            language: v.get("language").and_then(Value::as_str).map(str::to_owned),
        })
    }
}

enum Kind {
    List(String),
    /// `voices.set_reference`; the language it wrote when it was a media clip for another language.
    Set(Option<String>),
    Sample(String),
    Check(PathBuf),
    Add(String, String),
    Remove(String, String),
    /// `voices.rename` with the language of a voice.
    Language,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum AddPhase {
    #[default]
    Ready,
    Recording,
    Checking,
    Checked,
    Saving,
}

#[derive(Default)]
pub struct LangRef {
    pub voice: String,
    pub lang: String,
    /// About 10 s of text in that language, when one is known.
    pub sample: Option<String>,
    pub phase: AddPhase,
    recorder: Option<Recorder>,
    seq: u64,
    pub level: f32,
    pub peak: f32,
    pub elapsed_s: f32,
    pub take: Option<PathBuf>,
    pub verdict: Option<String>,
    pub issues: Vec<String>,
    pub duration_s: f32,
    pub error: Option<String>,
    importing: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum More {
    Media,
    Languages,
}

#[derive(Default)]
pub struct RefState {
    pending: HashMap<u64, Kind>,
    voice: Option<String>,
    /// The voice the last request was for, so a missing answer does not loop requests.
    asked: Option<String>,
    stale: bool,
    pub current: Option<Clip>,
    pub candidates: Vec<Clip>,
    pub loading: bool,
    pub applying: bool,
    pub open: bool,
    pub more: Option<More>,
    pub error: Option<String>,
    pub adding: Option<LangRef>,
    capture_seq: u64,
    pub pool: Option<Pool>,
    pub media: super::refmedia::MediaState,
}

/// A clip is being cut, checked, added or removed, the pool it comes from emptied, or a voice's language changed.
pub(super) fn saving(s: &AppState) -> bool {
    let r = &s.voices.refclip;
    r.media.clearing() || r.pending.values().any(|kind| !matches!(kind, Kind::List(_) | Kind::Sample(_)))
}

impl RefState {
    pub fn mark_stale(&mut self) {
        self.stale = true;
    }
}

fn request_list(s: &mut AppState, id: &str) {
    s.voices.refclip.asked = Some(id.to_owned());
    s.voices.refclip.stale = false;
    match shell::request(s, "voices.reference_candidates", json!({ "id": id })) {
        Some(req) => {
            s.voices.refclip.loading = true;
            s.voices.refclip.pending.insert(req, Kind::List(id.to_owned()));
        }
        None => s.voices.refclip.loading = false,
    }
}

fn toggle_open(s: &mut AppState) {
    stop_preview(s);
    s.voices.refclip.open = !s.voices.refclip.open;
    s.voices.refclip.error = None;
}

pub(super) fn stop_preview(s: &mut AppState) {
    playbar::stop_from(s, playbar::Source::Voices);
}

pub(super) fn previewing(s: &AppState, path: &str) -> bool {
    playbar::playing(s, Path::new(path))
}

fn preview_title(s: &AppState, path: &str) -> Said {
    if let Some(c) = s.voices.refclip.candidates.iter().find(|c| c.preview_path == path) {
        let c = c.clone();
        return Said::new(move || where_line(&c));
    }
    if let Some(code) = Path::new(path).file_stem().and_then(|n| n.to_str()).and_then(|n| n.strip_prefix("reference_"))
    {
        let code = code.to_owned();
        return Said::new(move || tf("refclip.lang_reference", &[("lang", &lang::label(&code))]));
    }
    Said::key("refclip.title")
}

fn toggle_play(s: &mut AppState, path: &str) {
    let title = preview_title(s, path);
    let what = match shell::active_voice(s).map(|v| v.name.clone()) {
        Some(voice) => Said::new(move || tf("refclip.player_voice", &[("voice", &voice)])),
        None => Said::key("refclip.player_voices"),
    };
    if let Err(e) = playbar::toggle(s, Path::new(path), title, what, playbar::Source::Voices) {
        shell::toast(s, Tone::Danger, e);
    }
}

fn use_clip(s: &mut AppState, i: usize) {
    let (Some(id), Some(c)) = (s.shell.active_voice.clone(), s.voices.refclip.candidates.get(i).cloned()) else {
        return;
    };
    if s.voices.refclip.applying {
        return;
    }
    let (params, lang_code) = if c.is_media() {
        let code = s.voices.refclip.pool.as_ref().and_then(|p| p.language.clone());
        (json!({ "id": id, "source": "media", "start_s": c.start_s, "end_s": c.end_s }), code)
    } else {
        let Some(part) = c.part else { return };
        (json!({ "id": id, "part": part, "start_s": c.start_s, "end_s": c.end_s }), None)
    };
    stop_preview(s);
    match shell::request(s, "voices.set_reference", params) {
        Some(req) => {
            s.voices.refclip.applying = true;
            s.voices.refclip.error = None;
            s.voices.refclip.pending.insert(req, Kind::Set(lang_code));
        }
        None => s.voices.refclip.error = Some(shell::engine_down(s, t("refclip.engine_off"))),
    }
}

/// The first sentences of a reading text, about `secs` seconds of it (`est_s` is the whole text's reading time).
fn first_sentences(text: &str, est_s: f32, secs: f32) -> String {
    let chars = text.chars().count().max(1) as f32;
    let per_char = if est_s > 0.0 { est_s / chars } else { 0.07 };
    let mut out = String::new();
    for sentence in text.split_inclusive(['.', '!', '?', '。', '！', '？', '।', '။', '។', '؟']) {
        out.push_str(sentence);
        if out.chars().count() as f32 * per_char >= secs {
            break;
        }
    }
    out.split_whitespace().collect::<Vec<_>>().join(" ")
}

pub fn start_language(s: &mut AppState, code: &str) {
    stop_preview(s);
    cancel_adding(s);
    s.voices.refclip.more = Some(More::Languages);
    let code = lang::base(code);
    let voice = s.shell.active_voice.clone().unwrap_or_default();
    s.voices.refclip.adding = Some(LangRef { voice, lang: code.clone(), ..Default::default() });
    s.voices.refclip.error = None;
    if let Some(req) = shell::request(s, "presets.list", json!({ "language": code })) {
        s.voices.refclip.pending.insert(req, Kind::Sample(code));
    }
}

fn cancel_adding(s: &mut AppState) {
    if let Some(mut a) = s.voices.refclip.adding.take()
        && let Some(r) = a.recorder.take()
    {
        let _ = shell::guard(|| drop(r));
    }
}

fn adding_tmp(s: &AppState, code: &str) -> FullPath {
    let stamp = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_millis());
    let dir = s.shell.data_dir.join("tmp");
    let _ = dir.create_dir_all();
    dir.child(format!("reference-{code}-{stamp}.wav")).unwrap_or_else(|_| dir.join("reference.wav"))
}

fn toggle_capture(s: &mut AppState) {
    let recording = s.voices.refclip.adding.as_ref().is_some_and(|a| a.recorder.is_some());
    if recording { stop_capture(s) } else { start_capture(s) }
}

fn start_capture(s: &mut AppState) {
    stop_preview(s);
    s.voices.refclip.capture_seq += 1;
    let seq = s.voices.refclip.capture_seq;
    let device = s.record.input_device.clone();
    let started = shell::guard(|| Recorder::start(device.as_deref(), Some(super::record::meter_sink(seq, on_capture))))
        .map_err(|e| e.to_string())
        .and_then(|r| r.map_err(|e| e.to_string()));
    let Some(a) = s.voices.refclip.adding.as_mut() else { return };
    match started {
        Ok(rec) => {
            *a = LangRef {
                voice: a.voice.clone(),
                lang: a.lang.clone(),
                sample: a.sample.take(),
                phase: AddPhase::Recording,
                recorder: Some(rec),
                seq,
                ..Default::default()
            };
        }
        Err(e) => a.error = Some(super::errors::logged(&super::errors::no_mic(), e)),
    }
}

fn stop_capture(s: &mut AppState) {
    let path = match s.voices.refclip.adding.as_ref() {
        Some(a) => adding_tmp(s, &a.lang),
        None => return,
    };
    let Some(a) = s.voices.refclip.adding.as_mut() else { return };
    let Some(rec) = a.recorder.take() else { return };
    match shell::guard(|| rec.stop(&path)) {
        Ok(Ok(info)) => {
            a.duration_s = info.duration_s;
            check_take(s, info.path);
        }
        Ok(Err(e)) => fail_adding(s, super::errors::logged(&super::errors::not_saved(), e)),
        Err(e) => fail_adding(s, super::errors::logged(&super::errors::not_saved(), e)),
    }
}

fn fail_adding(s: &mut AppState, msg: String) {
    if let Some(a) = s.voices.refclip.adding.as_mut() {
        a.phase = AddPhase::Ready;
        a.error = Some(msg);
    }
}

fn check_take(s: &mut AppState, path: PathBuf) {
    match shell::request(s, "recording.check", json!({ "path": path, "expected_s": 10.0 })) {
        Some(req) => {
            s.voices.refclip.pending.insert(req, Kind::Check(path.clone()));
            if let Some(a) = s.voices.refclip.adding.as_mut() {
                a.phase = AddPhase::Checking;
                a.take = Some(path);
                a.error = None;
            }
        }
        None => fail_adding(s, shell::engine_down(s, t("refclip.engine_off"))),
    }
}

fn import_take(s: &mut AppState) {
    if s.shell.scripted() || s.voices.refclip.adding.as_ref().is_none_or(|a| a.importing || a.recorder.is_some()) {
        return;
    }
    if let Some(a) = s.voices.refclip.adding.as_mut() {
        a.importing = true;
    }
    let exts = super::formats::import_extensions(s);
    std::thread::spawn(move || {
        let choice = rfd::FileDialog::new()
            .set_title(t("dialog.lang_clip_title"))
            .add_filter(t("dialog.filter_audio_video"), &exts)
            .pick_file();
        super::events::post(move |s| {
            if let Some(a) = s.voices.refclip.adding.as_mut() {
                a.importing = false;
            }
            if let Some(path) = choice {
                super::handoff::bring_in(s, vec![path], |s, files| {
                    if let Some(path) = files.into_iter().next() {
                        check_take(s, path.to_path_buf());
                    }
                });
            }
        });
    });
}

fn save_take(s: &mut AppState) {
    let (Some(id), Some(a)) = (s.shell.active_voice.clone(), s.voices.refclip.adding.as_ref()) else { return };
    let (Some(path), code) = (a.take.clone(), a.lang.clone()) else { return };
    stop_preview(s);
    match shell::request(s, "voices.add_reference", json!({ "id": id, "language": code, "path": path })) {
        Some(req) => {
            s.voices.refclip.pending.insert(req, Kind::Add(id, code));
            if let Some(a) = s.voices.refclip.adding.as_mut() {
                a.phase = AddPhase::Saving;
            }
        }
        None => fail_adding(s, shell::engine_down(s, t("refclip.engine_off"))),
    }
}

fn remove_lang(s: &mut AppState, code: &str) {
    let Some(id) = s.shell.active_voice.clone() else { return };
    stop_preview(s);
    if let Some(req) = shell::request(s, "voices.remove_reference", json!({ "id": id, "language": code })) {
        s.voices.refclip.pending.insert(req, Kind::Remove(id, code.to_owned()));
    }
}

fn set_refs(s: &mut AppState, id: &str, v: &Value) {
    if let Some(list) = v.get("references").and_then(Value::as_array) {
        let refs: Vec<String> = list.iter().filter_map(|x| x.as_str().map(str::to_owned)).collect();
        if let Some(info) = s.shell.voices.iter_mut().find(|x| x.id == id) {
            info.references = refs;
        }
    }
}

fn on_capture(s: &mut AppState, seq: u64, ev: CaptureEvent) -> bool {
    let Some(a) = s.voices.refclip.adding.as_mut().filter(|a| a.seq == seq && a.recorder.is_some()) else {
        return false;
    };
    match ev {
        CaptureEvent::Level { level, peak, elapsed_s } => {
            a.level = if level > a.level { level } else { a.level * 0.82 + level * 0.18 };
            a.peak = a.peak.max(peak);
            a.elapsed_s = elapsed_s;
            true
        }
        CaptureEvent::Error(_) => false,
    }
}

fn ref_path(s: &AppState, id: &str, code: &str) -> PathBuf {
    let voice = s.shell.data_dir.join("voices").child(id);
    voice.and_then(|v| v.child(format!("reference_{code}.wav"))).map(|p| p.to_path_buf()).unwrap_or_default()
}

fn friendly(e: &crate::engine::protocol::EngineError) -> String {
    match e.code.as_str() {
        "busy" => t("refclip.busy"),
        "not_found" => t("refclip.not_found"),
        _ => super::errors::say_or(e, &t("refclip.change_failed")),
    }
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    super::refmedia::on_engine(s, msg);
    match msg {
        EngineMsg::Response { id, result } => {
            let Some(kind) = s.voices.refclip.pending.remove(id) else { return };
            match (kind, result) {
                (Kind::List(voice), Ok(v)) => {
                    let r = &mut s.voices.refclip;
                    r.loading = false;
                    r.voice = Some(voice);
                    r.current = v.get("current").and_then(Clip::from_json);
                    r.candidates = v
                        .get("candidates")
                        .and_then(Value::as_array)
                        .map(|a| a.iter().filter_map(Clip::from_json).collect())
                        .unwrap_or_default();
                    r.pool = v.get("media").and_then(Pool::from_json);
                }
                (Kind::List(_), Err(_)) => s.voices.refclip.loading = false,
                (Kind::Set(code), Ok(_)) => {
                    let r = &mut s.voices.refclip;
                    r.applying = false;
                    r.open = false;
                    r.stale = true;
                    match code {
                        Some(c) => {
                            shell::toast(s, Tone::Success, tf("refclip.lang_changed", &[("lang", &lang::name(&c))]))
                        }
                        None => shell::toast(s, Tone::Success, t("refclip.changed")),
                    }
                }
                (Kind::Set(..), Err(e)) => {
                    s.voices.refclip.applying = false;
                    s.voices.refclip.error = Some(friendly(e));
                }
                (Kind::Sample(code), Ok(v)) => {
                    let quick = v.get("presets").and_then(Value::as_array).and_then(|a| {
                        a.iter().find(|p| p.get("id").and_then(Value::as_str) == Some("quick")).or(a.first()).cloned()
                    });
                    let part = quick
                        .as_ref()
                        .and_then(|p| p.get("parts"))
                        .and_then(Value::as_array)
                        .and_then(|a| a.first())
                        .cloned();
                    if let (Some(a), Some(part)) = (s.voices.refclip.adding.as_mut().filter(|a| a.lang == code), part) {
                        let t = part.get("text").and_then(Value::as_str).unwrap_or("");
                        let est = part.get("est_seconds").and_then(Value::as_f64).unwrap_or(0.0) as f32;
                        if !t.trim().is_empty() {
                            a.sample = Some(first_sentences(t, est, 10.0));
                        }
                    }
                }
                (Kind::Sample(_), Err(_)) => {}
                (Kind::Check(path), Ok(v)) => {
                    if let Some(a) = s.voices.refclip.adding.as_mut().filter(|a| a.take.as_ref() == Some(&path)) {
                        a.phase = AddPhase::Checked;
                        a.verdict = v.get("verdict").and_then(Value::as_str).map(str::to_owned);
                        a.issues = v
                            .get("issues")
                            .and_then(Value::as_array)
                            .map(|x| x.iter().filter_map(|i| i.as_str().map(str::to_owned)).collect())
                            .unwrap_or_default();
                        a.duration_s = v.get("duration_s").and_then(Value::as_f64).map_or(a.duration_s, |d| d as f32);
                    }
                }
                (Kind::Check(_), Err(e)) => fail_adding(s, friendly(e)),
                (Kind::Add(id, code), Ok(v)) => {
                    set_refs(s, &id, v);
                    s.voices.refclip.adding = None;
                    shell::toast(s, Tone::Success, tf("refclip.lang_saved", &[("lang", &lang::name(&code))]));
                    shell::refresh_voices(s);
                }
                (Kind::Add(..), Err(e)) => {
                    let msg = friendly(e);
                    if let Some(a) = s.voices.refclip.adding.as_mut() {
                        a.phase = AddPhase::Checked;
                        a.error = Some(msg);
                    }
                }
                (Kind::Remove(id, code), Ok(v)) => {
                    set_refs(s, &id, v);
                    shell::toast(s, Tone::Neutral, tf("refclip.lang_removed", &[("lang", &lang::name(&code))]));
                }
                (Kind::Remove(..), Err(e)) => s.voices.refclip.error = Some(friendly(e)),
                (Kind::Language, _) => {}
            }
        }
        EngineMsg::Exited { .. } => {
            let r = &mut s.voices.refclip;
            r.pending.clear();
            r.loading = false;
            r.applying = false;
            r.asked = None;
            if let Some(a) = r.adding.as_mut().filter(|a| matches!(a.phase, AddPhase::Checking | AddPhase::Saving)) {
                a.phase = AddPhase::Ready;
                a.error = Some(t("refclip.engine_stopped"));
            }
        }
        _ => {}
    }
}

pub fn settle(s: &mut AppState) -> bool {
    let mut changed = false;
    if s.shell.scripted() {
        return changed;
    }
    changed |= super::refmedia::settle(s);
    if s.screen != Screen::Voices {
        // A preview keeps playing in the player bar.
        if s.voices.refclip.open {
            s.voices.refclip.open = false;
            changed = true;
        }
        if s.voices.refclip.adding.as_ref().is_some_and(|a| a.recorder.is_some()) {
            cancel_adding(s);
            changed = true;
        }
        return changed;
    }
    if let Some(id) = s.shell.active_voice.clone() {
        let other = s.voices.refclip.voice.as_deref() != Some(id.as_str());
        if s.voices.refclip.adding.as_ref().is_some_and(|a| a.voice != id) {
            cancel_adding(s);
            changed = true;
        }
        if other && s.voices.refclip.voice.is_some() {
            changed = true;
            stop_preview(s);
            let r = &mut s.voices.refclip;
            r.voice = None;
            r.current = None;
            r.candidates.clear();
            r.pool = None;
            r.open = false;
        }
        let want = s.voices.refclip.stale || s.voices.refclip.asked.as_deref() != Some(id.as_str());
        if want && !s.voices.refclip.loading && shell::engine_ready(s) {
            request_list(s, &id);
            changed = true;
        }
    }
    changed
}

fn clock(secs: f32) -> String {
    let t = secs.max(0.0).round() as u32;
    format!("{}:{:02}", t / 60, t % 60)
}

fn pace_badge(p: &Palette, c: &Clip) -> El {
    let (label, tone) = match c.hint.as_str() {
        "slow" => (t("refclip.pace_slow"), Tone::Warning),
        "fast" => (t("refclip.pace_fast"), Tone::Accent),
        _ => (t("refclip.pace_natural"), Tone::Success),
    };
    kit::badge(p, &label, tone)
}

fn pause_note(c: &Clip) -> String {
    if c.pauses >= 0.12 {
        t("refclip.pauses_many")
    } else if c.pauses >= 0.05 {
        t("refclip.pauses_some")
    } else {
        t("refclip.pauses_few")
    }
}

fn where_line(c: &Clip) -> String {
    let span = format!("{}-{}", clock(c.start_s), clock(c.end_s));
    if c.is_media() {
        return match (c.file, c.title.as_deref()) {
            (Some(n), Some(title)) => tf("refclip.media_file_title", &[("file", &n), ("title", &title)]),
            (Some(n), None) => tf("refclip.media_file", &[("file", &n)]),
            (None, Some(title)) => tf("refclip.media_title", &[("title", &title)]),
            (None, None) => t("refclip.from_media"),
        };
    }
    match (c.part, c.title.as_deref()) {
        // The app numbers a recording added from files 1000 + a timestamp (record.rs).
        (Some(n), title) if n >= 1000 => tf("refclip.from_files", &[("what", &title.map_or(span, str::to_owned))]),
        (Some(n), Some(title)) => tf("refclip.part_title", &[("part", &n), ("title", &title)]),
        (Some(n), None) => tf("refclip.part_title", &[("part", &n), ("title", &span)]),
        (None, _) => t("refclip.imported"),
    }
}

pub(super) fn play_button(p: &Palette, key: String, path: String, on: bool) -> El {
    let b = el()
        .key(key)
        .role("button")
        .label(if on { t("refclip.pause") } else { t("refclip.play") })
        .size(36.0, 36.0)
        .radius(18.0)
        .center()
        .hover(rune::Color::WHITE.alpha(0.1))
        .focusable(true)
        .motion(motion::UI)
        .on_press(move |s: &mut AppState| toggle_play(s, &path))
        .child(icon_el(if on { &icons::PAUSE } else { &icons::PLAY }, 15.0, p.on_accent));
    accent_glass(*p, b)
}

fn clip_row(s: &AppState, p: &Palette, key: &str, c: &Clip, action: Option<El>) -> El {
    let on = previewing(s, &c.preview_path);
    let mut badges = row().gap(8.0).center_y().flex_wrap().child(pace_badge(p, c));
    if c.recommended {
        badges = badges.child(kit::badge(p, &t("refclip.recommended"), Tone::Accent));
    }
    if c.manual {
        badges = badges.child(kit::badge(p, &t("refclip.chosen"), Tone::Neutral));
    }
    badges = badges.child(text(pause_note(c)).font(ty::CAPTION).color(p.text_dim));
    let span = if c.is_media() {
        format!("{:.0} s · SNR {:.0} dB", c.duration_s, c.snr_db)
    } else {
        format!("{}-{} · {:.0} s", clock(c.start_s), clock(c.end_s), c.duration_s)
    };
    let mut r = row()
        .w_full()
        .gap(10.0)
        .center_y()
        .child(play_button(p, format!("{key}-play"), c.preview_path.clone(), on))
        .child(
            col()
                .grow(1.0)
                .min_w(0.0)
                .gap(3.0)
                .child(text(where_line(c)).font(ty::LABEL).color(p.text).truncate())
                .child(text(span).font(ty::CAPTION).color(p.text_faint))
                .child(badges),
        );
    if let Some(a) = action {
        r = r.child(a);
    }
    glass_card(*p).key(key.to_owned()).w_full().padding(10.0).child(r)
}

fn languages_block(s: &AppState, p: &Palette, info: &VoiceInfo) -> El {
    let r = &s.voices.refclip;
    let own = lang::name(info.lang());
    let busy = r.adding.as_ref().is_some_and(|a| a.phase != AddPhase::Ready && a.phase != AddPhase::Checked);
    let head =
        row()
            .w_full()
            .gap(10.0)
            .center_y()
            .justify_between()
            .child(
                col().gap(1.0).min_w(0.0).grow(1.0).child(
                    text(tf("refclip.recorded_in", &[("lang", &own)])).font(ty::CAPTION).color(p.text_faint).wrap(),
                ),
            )
            .child(lang::chip(p, "refclip-add-lang", &t("refclip.add_language"), lang::Target::Reference, !busy));
    let mut c = col().key("refclip-langs").w_full().gap(8.0).child(head);
    if !info.references.is_empty() {
        let mut pills = row().w_full().gap(8.0).flex_wrap();
        for code in &info.references {
            let path = ref_path(s, &info.id, code).to_string_lossy().into_owned();
            let on = previewing(s, &path);
            let (pp, rc) = (path.clone(), code.clone());
            pills = pills.child(
                row()
                    .key(format!("refclip-lang-{code}"))
                    .h(32.0)
                    .pl(4.0)
                    .pr(4.0)
                    .gap(6.0)
                    .center_y()
                    .radius(16.0)
                    .fill(p.glass)
                    .border(1.0, p.rim_top)
                    .child(
                        el().key(format!("refclip-lang-play-{code}"))
                            .role("button")
                            .label(if on { t("refclip.pause") } else { t("refclip.play") })
                            .size(24.0, 24.0)
                            .radius(12.0)
                            .center()
                            .fill(p.accent.alpha(0.25))
                            .hover(p.accent.alpha(0.4))
                            .focusable(true)
                            .on_press(move |s: &mut AppState| toggle_play(s, &pp))
                            .child(icon_el(if on { &icons::PAUSE } else { &icons::PLAY }, 11.0, p.text)),
                    )
                    .child(text(lang::label(code)).font(ty::LABEL).color(p.text))
                    .child(
                        el().key(format!("refclip-lang-del-{code}"))
                            .role("button")
                            .label(t("refclip.remove"))
                            .help(t("refclip.remove_help"))
                            .size(24.0, 24.0)
                            .radius(12.0)
                            .center()
                            .hover(p.glass_hover)
                            .focusable(true)
                            .on_press(move |s: &mut AppState| remove_lang(s, &rc))
                            .child(icon_el(&icons::CLOSE, 10.0, p.text_dim)),
                    ),
            );
        }
        c = c.child(pills);
    }
    if let Some(a) = r.adding.as_ref().filter(|a| a.voice == info.id) {
        c = c.child(adding_panel(s, p, a));
    }
    c
}

fn verdict_badge(p: &Palette, v: Option<&str>) -> El {
    match v {
        Some("ok") => kit::badge(p, &t("refclip.verdict_ok"), Tone::Success),
        Some("warn") => kit::badge(p, &t("refclip.verdict_warn"), Tone::Warning),
        Some("bad") => kit::badge(p, &t("refclip.verdict_bad"), Tone::Danger),
        _ => kit::badge(p, &t("refclip.verdict_checked"), Tone::Neutral),
    }
}

fn adding_panel(s: &AppState, p: &Palette, a: &LangRef) -> El {
    let name = lang::name(&a.lang);
    let head = row()
        .w_full()
        .gap(10.0)
        .center_y()
        .child(
            text(tf("refclip.reference_for", &[("lang", &lang::label(&a.lang))]))
                .font(ty::TITLE)
                .color(p.text)
                .grow(1.0)
                .min_w(0.0)
                .truncate(),
        )
        .child(Button::new(t("refclip.cancel")).ghost().small().key("refadd-cancel").on_press(cancel_adding).build(*p));
    let intro = match &a.sample {
        Some(_) => tf("refclip.read_sample", &[("lang", &name)]),
        None => tf("refclip.read_own", &[("lang", &name)]),
    };
    let mut c = col()
        .key("refadd")
        .w_full()
        .gap(10.0)
        .padding(12.0)
        .radius(radius::CONTROL)
        .fill(p.accent.alpha(0.06))
        .border(1.0, p.accent.alpha(0.25))
        .child(head)
        .child(text(intro).font(ty::CAPTION).color(p.text_dim).wrap());
    if let Some(t) = &a.sample {
        c = c.child(
            col()
                .key("refadd-sample")
                .w_full()
                .padding(12.0)
                .radius(radius::CONTROL)
                .fill(p.glass)
                .border(1.0, p.rim_top.alpha(p.rim_top.a * 0.6))
                .child(text(t.clone()).font(ty::BODY).color(p.text).wrap()),
        );
    }
    match a.phase {
        AddPhase::Recording => {
            c = c.child(
                row()
                    .w_full()
                    .gap(12.0)
                    .center_y()
                    .child(
                        Button::new(t("refclip.stop"))
                            .primary()
                            .small()
                            .icon(&icons::STOP)
                            .key("refadd-stop")
                            .on_press(toggle_capture)
                            .build(*p),
                    )
                    .child(el().grow(1.0).min_w(0.0).child(level_meter(*p, a.level, Some(a.peak))))
                    .child(text(clock(a.elapsed_s)).font(ty::NUM).color(if a.elapsed_s >= 8.0 {
                        p.ok
                    } else {
                        p.text_dim
                    })),
            );
        }
        AddPhase::Checking | AddPhase::Saving => {
            let what = if a.phase == AddPhase::Checking { t("refclip.checking_take") } else { t("refclip.saving") };
            c = c.child(
                row()
                    .gap(8.0)
                    .center_y()
                    .child(crate::ui::components::status_dot(*p, Tone::Accent, true))
                    .child(text(what).font(ty::CAPTION).color(p.text_dim)),
            );
        }
        AddPhase::Checked => {
            let take = a.take.as_ref().map(|t| t.to_string_lossy().into_owned()).unwrap_or_default();
            let on = previewing(s, &take);
            let mut line = row()
                .w_full()
                .gap(10.0)
                .center_y()
                .child(play_button(p, "refadd-play".into(), take, on))
                .child(verdict_badge(p, a.verdict.as_deref()))
                .child(text(format!("{:.0} s", a.duration_s)).font(ty::CAPTION).color(p.text_faint))
                .child(el().grow(1.0));
            line = line.child(
                Button::new(t("refclip.record_again"))
                    .small()
                    .icon(&icons::MIC)
                    .key("refadd-again")
                    .on_press(toggle_capture)
                    .build(*p),
            );
            let ok = a.verdict.as_deref() != Some("bad");
            line = line.child(
                Button::new(tf("refclip.use_for", &[("lang", &name)]))
                    .primary()
                    .small()
                    .key("refadd-save")
                    .disabled(!ok)
                    .on_press(save_take)
                    .build(*p),
            );
            c = c.child(line);
            for i in &a.issues {
                c = c.child(text(format!("• {i}")).font(ty::CAPTION).color(if ok { p.text_dim } else { p.bad }).wrap());
            }
        }
        AddPhase::Ready => {
            c = c.child(
                row()
                    .w_full()
                    .gap(10.0)
                    .center_y()
                    .child(
                        Button::new(t("refclip.record"))
                            .primary()
                            .small()
                            .icon(&icons::MIC)
                            .key("refadd-record")
                            .on_press(toggle_capture)
                            .build(*p),
                    )
                    .child(
                        Button::new(t("refclip.import_file"))
                            .small()
                            .key("refadd-import")
                            .disabled(a.importing)
                            .on_press(import_take)
                            .build(*p),
                    )
                    .child(text(t("refclip.quiet_room")).font(ty::CAPTION).color(p.text_faint)),
            );
        }
    }
    if let Some(e) = &a.error {
        c = c.child(kit::notice(p, Tone::Danger, e));
    }
    c
}

fn media_heading(p: &Palette, pool: Option<&Pool>, after_parts: bool) -> El {
    let mut parts = vec![t("refclip.from_media")];
    if let Some(pool) = pool {
        parts.push(tn("refclip.pool_files", pool.files as u64, &[]));
        parts.push(clock(pool.duration_s));
        if let Some(code) = &pool.language {
            parts.push(tf("refclip.pool_for", &[("lang", &lang::name(code))]));
        }
    }
    let line = parts.join(" · ");
    let h = row()
        .key("refclip-media-head")
        .w_full()
        .gap(8.0)
        .center_y()
        .child(icon_el(&icons::FOLDER, 12.0, p.text_faint))
        .child(text(line.to_uppercase()).font(ty::OVERLINE).color(p.text_faint).truncate());
    if after_parts { h.pt(6.0) } else { h }
}

fn language_line(p: &Palette, info: &VoiceInfo, zero_shot_vc: bool) -> El {
    let Some(code) = info.reference_language.as_deref() else {
        return row()
            .key("refclip-spoken")
            .w_full()
            .min_h(20.0)
            .center_y()
            .child(text(t("refclip.spoken_unknown")).font(ty::CAPTION).color(p.text_faint).wrap());
    };
    let mismatch =
        info.reference_mismatch() && !info.references.iter().any(|r| lang::base(r) == lang::base(info.lang()));
    let head = row()
        .key("refclip-spoken")
        .w_full()
        .gap(8.0)
        .center_y()
        .child(kit::badge(
            p,
            &tf("refclip.spoken", &[("lang", &lang::name(code))]),
            if mismatch { Tone::Warning } else { Tone::Neutral },
        ))
        .child(text(t("refclip.spoken_detected")).font(ty::CAPTION).color(p.text_faint));
    if !mismatch {
        return head;
    }
    let own = lang::name(info.lang());
    let note = if lang::base(info.lang()) == "en" {
        if info.trained || zero_shot_vc { t("refclip.accent_en_native") } else { t("refclip.accent_en_train") }
    } else {
        tf("refclip.accent_other", &[("lang", &own)])
    };
    let mut c = col()
        .w_full()
        .gap(6.0)
        .child(head)
        .child(text(note).key("refclip-spoken-note").font(ty::CAPTION).color(p.warn).wrap());
    // The voice's language decides which output counts as foreign (the accent choice, and how strongly the
    // voice model applies).
    if lang::base(code) != lang::base(info.lang()) {
        let (id, to) = (info.id.clone(), lang::base(code));
        let label = tf("refclip.set_language", &[("lang", &lang::name(&to))]);
        c = c.child(
            row()
                .key("refclip-set-lang")
                .gap(10.0)
                .center_y()
                .child(kit::button(p, &label, BtnKind::Glass, true, move |s: &mut AppState| {
                    set_voice_language(s, &id, &to)
                }))
                .child(
                    text(t("refclip.set_language_note"))
                        .font(ty::CAPTION)
                        .color(p.text_faint)
                        .wrap()
                        .grow(1.0)
                        .min_w(0.0),
                ),
        );
    }
    c
}

fn set_voice_language(s: &mut AppState, id: &str, code: &str) {
    if let Some(v) = s.shell.voices.iter_mut().find(|v| v.id == id) {
        v.language = code.to_owned();
    }
    if let Some(req) = shell::request(s, "voices.rename", json!({ "id": id, "language": code })) {
        s.voices.refclip.pending.insert(req, Kind::Language);
        shell::refresh_voices(s);
        shell::toast(s, Tone::Success, tf("refclip.language_set", &[("lang", &lang::name(code))]));
    } else {
        shell::toast(s, Tone::Danger, shell::engine_down(s, t("refclip.engine_not_ready")));
    }
}

pub fn section(s: &AppState, p: &Palette, info: &VoiceInfo) -> El {
    let r = &s.voices.refclip;
    let head_action = if r.candidates.is_empty() && !r.open {
        None
    } else if r.open {
        Some(kit::button(p, &t("refclip.close"), BtnKind::Ghost, true, toggle_open))
    } else {
        Some(kit::button(p, &t("refclip.choose"), BtnKind::Glass, !r.loading, toggle_open))
    };
    let mut head = row().w_full().gap(10.0).center_y().justify_between().child(
        col()
            .gap(1.0)
            .child(text(t("refclip.title")).font(ty::LABEL).color(p.text))
            .child(text(t("refclip.subtitle")).font(ty::CAPTION).color(p.text_faint)),
    );
    if let Some(a) = head_action {
        head = head.child(a);
    }

    let waiting = r.loading && r.voice.as_deref() != Some(info.id.as_str());
    let mut c = col().key("refclip").w_full().gap(10.0).child(head);
    match &r.current {
        Some(cur) => {
            c = c.child(clip_row(s, p, "refclip-current", cur, None)).child(language_line(
                p,
                info,
                s.shell.zero_shot_vc,
            ))
        }
        // As tall as a clip, or the cards below jump up and back down when it arrives.
        None if waiting => {
            c = c
                .child(
                    el().key("refclip-waiting")
                        .w_full()
                        .child(
                            clip_row(s, p, "refclip-blank", &Clip::default(), None).opacity(0.0).inert().a11y_hidden(),
                        )
                        .child(
                            row()
                                .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
                                .center_y()
                                .child(text(t("refclip.checking")).font(ty::CAPTION).color(p.text_dim)),
                        ),
                )
                .child(language_line(p, info, s.shell.zero_shot_vc))
        }
        None if r.loading => c = c.child(text(t("refclip.checking")).font(ty::CAPTION).color(p.text_dim)),
        None => c = c.child(text(t("refclip.none")).font(ty::CAPTION).color(p.text_dim)),
    }
    if let Some(e) = &r.error {
        c = c.child(kit::notice(p, Tone::Danger, e));
    }
    if r.open {
        if r.candidates.is_empty() {
            c = c.child(text(t("refclip.no_others")).font(ty::CAPTION).color(p.text_dim));
        } else {
            c = c.child(text(t("refclip.tips")).font(ty::CAPTION).color(p.text_dim).wrap());
            let mut list = col().key("refclip-list").w_full().gap(8.0);
            let parts = r.candidates.iter().any(|c| !c.is_media());
            let mut media_head = false;
            for (i, cand) in r.candidates.iter().enumerate() {
                if cand.is_media() && !media_head {
                    media_head = true;
                    list = list.child(media_heading(p, r.pool.as_ref(), parts));
                }
                let action = if cand.is_current {
                    kit::badge(p, &t("refclip.in_use"), Tone::Success)
                } else {
                    kit::button(
                        p,
                        &if r.applying { t("refclip.switching") } else { t("refclip.use_this") },
                        BtnKind::Primary,
                        !r.applying,
                        move |s: &mut AppState| use_clip(s, i),
                    )
                };
                list = list.child(clip_row(s, p, &format!("refclip-c{i}"), cand, Some(action)));
            }
            c = c.child(list);
        }
    }
    let media = &r.media;
    let mine = media.voice.as_deref() == Some(info.id.as_str());
    let media_note = if mine && media.busy() {
        t("refclip.media_working")
    } else if mine && media.error.is_some() {
        t("refclip.media_failed")
    } else if mine && media.outcome.is_some() {
        t("refclip.media_ready")
    } else if r.pool.is_some() {
        t("refclip.media_in_use")
    } else {
        t("refclip.media_hint")
    };
    c = c.child(el().w_full().h(1.0).fill(p.well_rim)).child(more_row(
        p,
        "more-media",
        &t("refclip.other_recordings"),
        &media_note,
        media_open(s),
        More::Media,
    ));
    if r.current.is_some() || waiting || !info.references.is_empty() || r.adding.is_some() {
        let have: Vec<String> = info.references.iter().map(|c| super::lang::label(c)).collect();
        let note = match &r.adding {
            Some(a) => tf("refclip.adding", &[("lang", &super::lang::label(&a.lang))]),
            None if have.is_empty() => t("refclip.languages_hint"),
            None => have.join(&t("common.list_separator")),
        };
        c = c.child(el().w_full().h(1.0).fill(p.well_rim)).child(more_row(
            p,
            "more-langs",
            &t("refclip.other_languages"),
            &note,
            r.more == Some(More::Languages),
            More::Languages,
        ));
    }
    el().w_full().padding(12.0).radius(radius::CONTROL).fill(p.well).border(1.0, p.well_rim).child(c)
}

fn media_open(s: &AppState) -> bool {
    s.voices.refclip.more == Some(More::Media) || (s.formats.over && s.screen == Screen::Voices)
}

fn more_row(p: &Palette, key: &str, title: &str, note: &str, open: bool, which: More) -> El {
    row()
        .key(key.to_owned())
        .role("button")
        .label(title.to_owned())
        .w_full()
        .gap(10.0)
        .center_y()
        .px(6.0)
        .py(7.0)
        .radius(radius::CONTROL)
        .fill(if open { p.glass_hover } else { rune::Color::TRANSPARENT })
        .hover(p.glass_hover)
        .focusable(true)
        .on_press(move |s: &mut AppState| {
            let r = &mut s.voices.refclip;
            r.more = if r.more == Some(which) { None } else { Some(which) };
        })
        .child(text(title.to_owned()).font(ty::LABEL).color(p.text).a11y_hidden())
        .child(
            text(note.to_owned()).font(ty::CAPTION).color(p.text_faint).grow(1.0).min_w(0.0).truncate().a11y_hidden(),
        )
        .child(text(t("refclip.open")).font(ty::CAPTION).color(p.accent).a11y_hidden())
}

pub fn more_overlay(s: &AppState, p: &Palette) -> Option<El> {
    if s.screen != Screen::Voices {
        return None;
    }
    let r = &s.voices.refclip;
    let info = shell::active_voice(s)?;
    let which = if media_open(s) { More::Media } else { r.more? };
    let (anchor, title, body) = match which {
        More::Media => {
            ("more-media", t("refclip.other_recordings"), super::refmedia::block(s, p, info, r.pool.is_some()))
        }
        More::Languages => ("more-langs", t("refclip.other_languages"), languages_block(s, p, info)),
    };
    let content = col()
        .w_full()
        .gap(12.0)
        .child(
            row()
                .w_full()
                .center_y()
                .justify_between()
                .child(text(title).font(ty::TITLE).color(p.text))
                .child(kit::button(p, &t("refclip.done"), BtnKind::Glass, true, close_more)),
        )
        .child(body);
    Some(crate::ui::components::popover(*p, "voice-more", anchor, 640.0, rune::Align::Start, close_more, content))
}

/// A clip that is being recorded keeps it open: the recording would go on unseen.
fn close_more(s: &mut AppState) {
    let r = &mut s.voices.refclip;
    if r.more == Some(More::Languages) && r.adding.as_ref().is_some_and(|a| a.recorder.is_some()) {
        return;
    }
    r.more = None;
}

fn clip(part: u32, title: &str, start: f32, end: f32, rate: f32, pauses: f32, hint: &str) -> Clip {
    Clip {
        part: Some(part),
        title: Some(title.into()),
        start_s: start,
        end_s: end,
        duration_s: end - start,
        rate,
        pauses,
        snr_db: 38.0,
        hint: hint.into(),
        preview_path: format!("/tmp/demo/part{part}.wav"),
        ..Default::default()
    }
}

fn demo(s: &mut AppState) {
    super::voices::scene_list(s);
    let own = s.shell.voices[0].lang().to_owned();
    s.shell.voices[0].reference_language = Some(own);
    let r = &mut s.voices.refclip;
    r.voice = Some("my-voice".into());
    let mut current = clip(5, "Questions, questions", 31.6, 50.9, 3.4, 0.17, "slow");
    current.preview_path = "/tmp/demo/reference.wav".into();
    r.current = Some(current);
    let mut best = clip(4, "Two friends, one argument", 8.2, 26.4, 4.7, 0.03, "natural");
    best.recommended = true;
    let mut cur = clip(5, "Questions, questions", 31.6, 50.9, 3.4, 0.17, "slow");
    cur.is_current = true;
    r.candidates = vec![
        best,
        clip(3, "The lighthouse keeper", 14.0, 31.5, 4.5, 0.05, "natural"),
        clip(1, "A slow Sunday morning", 40.1, 58.0, 4.2, 0.08, "natural"),
        clip(8, "Cooking dinner", 3.0, 21.9, 5.6, 0.02, "fast"),
        cur,
    ];
}

fn scene_current(s: &mut AppState) {
    demo(s);
}

pub(super) fn scene_demo(s: &mut AppState) {
    demo(s);
}

pub(super) fn scene_demo_media(s: &mut AppState) {
    demo(s);
    let r = &mut s.voices.refclip;
    let media = |file: u32, title: &str, start: f32, end: f32, rate: f32, snr: f32, hint: &str| Clip {
        source: "media".into(),
        file: Some(file),
        title: Some(title.into()),
        start_s: start,
        end_s: end,
        duration_s: end - start,
        rate,
        pauses: 0.0,
        snr_db: snr,
        hint: hint.into(),
        preview_path: format!("/tmp/demo/cand_media{file}.wav"),
        ..Default::default()
    };
    let mut cur = media(3, "podcast-ep-14.m4a", 131.2, 142.6, 4.6, 41.0, "natural");
    cur.manual = true;
    cur.preview_path = "/tmp/demo/reference.wav".into();
    r.current = Some(cur);
    let mut best = media(3, "podcast-ep-14.m4a", 131.2, 142.6, 4.6, 41.0, "natural");
    best.recommended = true;
    best.is_current = true;
    r.candidates.truncate(2);
    r.candidates.extend([
        best,
        media(7, "conference-talk-2024.mp4", 288.0, 298.4, 4.8, 37.5, "natural"),
        media(1, "interview-radio.mp3", 12.5, 23.9, 5.4, 33.0, "fast"),
    ]);
    r.pool = Some(Pool { files: 12, duration_s: 452.0, language: None });
    r.open = true;
}

fn scene_choose(s: &mut AppState) {
    demo(s);
    s.voices.refclip.open = true;
    playbar::scene_now(
        s,
        "/tmp/demo/part3.wav",
        "Part 3 · The lighthouse keeper",
        "Voices · My voice",
        playbar::Source::Voices,
        playbar::Status::Playing,
        6.0,
        19.0,
    );
}

fn scene_choose_busy(s: &mut AppState) {
    demo(s);
    s.voices.refclip.open = true;
    s.voices.refclip.error = Some(friendly(&crate::engine::protocol::EngineError::new("busy", "")));
}

fn scene_loading(s: &mut AppState) {
    super::voices::scene_list(s);
    s.voices.refclip.loading = true;
}

fn scene_none(s: &mut AppState) {
    super::voices::scene_list(s);
}

fn scene_langs(s: &mut AppState) {
    demo(s);
    s.voices.refclip.more = Some(More::Languages);
    s.shell.voices[0].references = vec!["uk".into(), "de".into()];
    s.voices.refclip.adding = Some(LangRef {
        voice: "my-voice".into(),
        lang: "pl".into(),
        sample: Some("Wczoraj wieczorem usiadłem przy oknie z kubkiem herbaty i patrzyłem, jak deszcz spływa po szybie. Na ulicy było cicho, tylko czasem przejeżdżał tramwaj.".into()),
        phase: AddPhase::Checked,
        take: Some("/tmp/demo/reference-pl.wav".into()),
        verdict: Some("ok".into()),
        duration_s: 10.4,
        ..Default::default()
    });
}

fn scene_langs_recording(s: &mut AppState) {
    demo(s);
    s.voices.refclip.more = Some(More::Languages);
    s.shell.voices[0].references = vec!["de".into()];
    s.voices.refclip.adding = Some(LangRef {
        voice: "my-voice".into(),
        lang: "uk".into(),
        sample: Some("Сьогодні вранці я вийшов на прогулянку вздовж річки. Повітря було свіже, небо ясне, і я подумав, що це слушна мить записати свій голос.".into()),
        phase: AddPhase::Recording,
        level: 0.55,
        peak: 0.7,
        elapsed_s: 6.4,
        ..Default::default()
    });
}

fn scene_langs_picker(s: &mut AppState) {
    demo(s);
    s.voices.refclip.more = Some(More::Languages);
    s.shell.voices[0].references = vec!["uk".into()];
    s.langpick.open = Some((lang::Target::Reference, "refclip-add-lang".into()));
}

fn scene_spoken_mismatch(s: &mut AppState) {
    demo(s);
    s.shell.voices[0].language = "en".into();
    s.shell.voices[0].trained = false;
    s.shell.voices[0].reference_language = Some("uk".into());
    s.shell.voices[0].references = vec!["uk".into()];
}

fn scene_spoken_match(s: &mut AppState) {
    demo(s);
    s.shell.voices[0].reference_language = Some("en".into());
}

fn scene_spoken_unknown(s: &mut AppState) {
    demo(s);
    s.shell.voices[0].reference_language = None;
}

pub fn scenes() -> &'static [super::Scene] {
    &[
        ("voices_reference_spoken_mismatch", scene_spoken_mismatch),
        ("voices_reference_spoken_match", scene_spoken_match),
        ("voices_reference_spoken_unknown", scene_spoken_unknown),
        ("voices-reference", scene_current),
        ("voices-reference-choose", scene_choose),
        ("voices-reference-error", scene_choose_busy),
        ("voices-reference-loading", scene_loading),
        ("voices-reference-none", scene_none),
        ("voices_reference_langs", scene_langs),
        ("voices_reference_langs_recording", scene_langs_recording),
        ("voices_reference_langs_picker", scene_langs_picker),
    ]
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[
    shell::Asked {
        what: "the clips",
        ask: |s| drop(s.voices.refclip.pending.insert(7, Kind::List("a".into()))),
        asks: |s| !s.voices.refclip.pending.is_empty(),
        waits: None,
    },
    shell::Asked {
        what: "a new clip",
        ask: |s| drop(s.voices.refclip.pending.insert(7, Kind::Set(None))),
        asks: |s| !s.voices.refclip.pending.is_empty(),
        waits: Some("modules.busy_saving"),
    },
    shell::Asked {
        what: "a voice's language",
        ask: |s| shell::recorded(s, |s| set_voice_language(s, "a", "uk")),
        asks: saving,
        waits: Some("modules.busy_saving"),
    },
];
