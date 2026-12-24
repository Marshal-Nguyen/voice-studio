mod files;
mod fixtures;
mod mic;
mod pick;
mod session;
mod widgets;

pub use pick::over_dialog;

use super::errors;
use super::events::{self, Latest};
use super::shell;
use super::theme;
use crate::audio::{CaptureEvent, MeterSink, Recorder};
use crate::engine::EngineMsg;
use crate::engine::path::FullPath;
use crate::i18n::{Said, t, tf, tn};
use crate::state::{AppState, Screen};
use rune::{Cx, El, Key, KeyEvent, TextEdit, Tx, col, el};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::HashMap;
use std::path::PathBuf;
use widgets::Tone;

pub use fixtures::{
    scene_files_ask, scene_files_done, scene_files_hover, scene_files_working, scene_import_checking,
    scene_import_drop, scene_import_saved, scene_language_menu, scene_language_uk, scene_mic_open, scene_mic_picker,
    scene_mic_warning, scene_new_voice, scene_noise_removed, scene_notice_saved, scene_other_language, scene_own_text,
    scene_own_text_uk, scene_picker, scene_quick_ready, scene_recording, scene_recording_loud, scene_rejected,
    scene_saved_with_issues, scene_session_uk, scene_summary_ready,
};

#[allow(dead_code)]
#[derive(Clone, Debug, Default, Deserialize)]
pub struct PartText {
    #[serde(default)]
    pub index: u32,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub text: String,
    #[serde(default)]
    pub est_seconds: f32,
}

#[derive(Clone, Debug, Default, Deserialize)]
pub struct Preset {
    pub id: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub description: String,
    #[serde(default)]
    pub target_minutes: f32,
    #[serde(default)]
    pub trains_rvc: bool,
    #[serde(default)]
    pub parts: Vec<PartText>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Default)]
pub enum Level {
    #[default]
    TooShort,
    ZeroShot,
    Trainable,
    Great,
}

impl Level {
    fn parse(s: &str) -> Level {
        match s {
            "zero_shot" => Level::ZeroShot,
            "trainable" => Level::Trainable,
            "great" => Level::Great,
            _ => Level::TooShort,
        }
    }
    pub fn label(self) -> String {
        match self {
            Level::TooShort => t("record.level_too_short"),
            Level::ZeroShot => t("record.level_quick_clone"),
            Level::Trainable => t("record.level_trainable"),
            Level::Great => t("record.level_great"),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Verdict {
    Ok,
    Warn,
    Bad,
}

impl Verdict {
    fn parse(s: &str) -> Verdict {
        match s {
            "warn" => Verdict::Warn,
            "bad" => Verdict::Bad,
            _ => Verdict::Ok,
        }
    }
}

#[derive(Clone, Debug, Default, Deserialize)]
pub struct RecLang {
    pub code: String,
    #[serde(default)]
    pub name: String,
    #[serde(default)]
    pub native: String,
}

#[derive(Clone, Debug, Default)]
pub struct Analysis {
    pub language: String,
    pub detected: bool,
    pub words: u32,
    /// "words", or "characters" in a language written without spaces.
    pub unit: String,
    pub est_minutes: f32,
    /// None for a language without a phoneme inventory.
    pub coverage: Option<f32>,
    pub missing: Vec<String>,
    pub level: Level,
    pub message: String,
    pub parts: Vec<PartText>,
}

#[derive(Clone, Debug)]
pub struct SummaryPart {
    pub index: u32,
    pub duration_s: f32,
    pub verdict: Verdict,
    pub issues: Vec<String>,
    pub clean: bool,
}

#[allow(dead_code)]
#[derive(Clone, Debug, Default)]
pub struct Summary {
    pub total_minutes: f32,
    /// Excludes parts with a "bad" verdict.
    pub usable_minutes: f32,
    pub has_reference: bool,
    pub parts: Vec<SummaryPart>,
    pub level: Level,
    pub message: String,
    pub recommended_epochs: Option<u32>,
}

#[allow(dead_code)]
#[derive(Clone, Debug, Default)]
pub struct Plan {
    pub id: String,
    pub language: String,
    pub title: String,
    pub target_minutes: f32,
    pub trains_rvc: bool,
    pub parts: Vec<PartText>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
pub enum TakeStatus {
    #[default]
    Empty,
    Checking,
    Saving,
    Saved,
    Rejected,
    Failed,
}

#[derive(Clone, Debug, Default)]
pub struct Take {
    pub status: TakeStatus,
    pub duration_s: f32,
    pub verdict: Option<Verdict>,
    pub issues: Vec<String>,
    pub path: Option<PathBuf>,
    pub error: Option<String>,
    pub imported: Option<String>,
    /// The part holds its copy without background noise.
    pub clean: bool,
    pub cleaning: bool,
    /// The engine removed the noise while this take was recorded (`recording.live`); `dataset.add` saves that copy.
    pub live: Option<String>,
}

#[derive(Clone, Debug, Default)]
pub enum Load<T> {
    #[default]
    NotAsked,
    Loading,
    Ready(T),
    Failed(String),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
pub enum Phase {
    #[default]
    Pick,
    Own,
    Session,
    Summary,
}

#[derive(Default)]
pub struct FilesFlow {
    pub stage: FilesStage,
    pub name: TextEdit,
    pub into_current: bool,
    picking: bool,
}

#[derive(Clone, Debug, Default)]
pub enum FilesStage {
    #[default]
    Idle,
    Asking {
        paths: Vec<PathBuf>,
    },
    Working {
        voice: String,
        note: Said,
    },
    Done {
        voice: String,
        minutes: f32,
        level: Level,
        notes: Vec<Said>,
    },
    Failed {
        message: String,
    },
}

enum Pending {
    FilesCreate { paths: Vec<PathBuf>, name: String },
    FilesCombine { voice_id: String, name: String },
    FilesAdd { name: String, notes: Vec<Said> },
    Presets,
    Analyze,
    CreateVoice,
    Check { part: usize, path: PathBuf },
    Add { part: usize, dest: PathBuf },
    Combine { part: usize },
    Clean { part: usize, resume: Option<f32> },
    Live { id: String },
    Summary,
}

/// The samples of a recording go to the engine about once a second, so the take is without noise when it stops.
struct Live {
    id: String,
    path: FullPath,
    sent: usize,
    on: bool,
}

const LIVE_PIECE_S: f32 = 1.0;

pub struct Active {
    recorder: Option<Recorder>,
    live: Option<Live>,
    /// Tells this capture's level events from those of an earlier one.
    seq: u64,
    pub part: usize,
    pub level: f32,
    pub peak: f32,
    pub elapsed_s: f32,
    pub clipped: bool,
}

#[derive(Default)]
pub struct RecordState {
    pub voice_id: Option<String>,
    /// `None` = system default; persisted as `microphone` in settings.json.
    pub input_device: Option<String>,
    pub mic: mic::MicState,
    /// Set with the app's data folder as soon as the state is made.
    pub data_dir: Option<FullPath>,

    pub phase: Phase,
    /// `""` until the saved choice is read.
    pub language: String,
    pub languages: Vec<RecLang>,
    /// `None` = detect it.
    pub own_language: Option<String>,
    prefs_loaded: bool,
    pub presets: Load<Vec<Preset>>,
    /// The language changed: `presets` still holds the cards of the one before.
    pub(crate) presets_stale: bool,
    /// The language of the request in flight, then of `presets`.
    presets_asked: String,
    presets_lang: String,
    pub plan: Option<Plan>,
    pub current: usize,
    pub takes: Vec<Take>,
    pub summary: Option<Summary>,

    pub own: TextEdit,
    pub analysis: Option<Analysis>,
    pub analyzing: bool,
    pub analyze_error: Option<String>,

    pub active: Option<Active>,
    pub notice: Option<(Said, Tone)>,
    pub playing: bool,
    pub creating_voice: bool,
    new_voice_name: Option<String>,
    pub for_new: bool,
    /// The active voice was picked although it has recordings in another language: they are replaced.
    pub replace: bool,
    /// A reading plan waiting for "Record over" in the dialog.
    pub confirm_over: Option<Plan>,
    /// Recording over the voice: the first saved part replaces its recordings, references and trained model.
    pub over: bool,
    pub new_name: TextEdit,
    pub files: FilesFlow,
    pub import_over: bool,
    importing: bool,
    /// Numbers captures so late level events of a stopped one are ignored.
    capture_seq: u64,
    pending: HashMap<u64, Pending>,
    outbox: Vec<(String, Value, Pending)>,
    /// After switching a take between its recording and its copy without noise: play it on from here.
    resume: Option<(usize, f32)>,
    voices_dirty: bool,
}

fn guard<T>(f: impl FnOnce() -> anyhow::Result<T>) -> Result<T, String> {
    match std::panic::catch_unwind(std::panic::AssertUnwindSafe(f)) {
        Ok(Ok(v)) => Ok(v),
        Ok(Err(e)) => Err(e.to_string()),
        Err(_) => Err("Audio is not available yet".to_string()),
    }
}

fn f(v: &Value, k: &str) -> f32 {
    v.get(k).and_then(Value::as_f64).unwrap_or(0.0) as f32
}

fn st<'a>(v: &'a Value, k: &str) -> &'a str {
    v.get(k).and_then(Value::as_str).unwrap_or("")
}

fn str_list(v: &Value, k: &str) -> Vec<String> {
    v.get(k)
        .and_then(Value::as_array)
        .map(|a| a.iter().filter_map(|x| x.as_str().map(String::from)).collect())
        .unwrap_or_default()
}

fn parse_summary(v: &Value) -> Summary {
    let total = f(v, "total_minutes");
    Summary {
        total_minutes: total,
        usable_minutes: v.get("usable_minutes").and_then(Value::as_f64).map_or(total, |m| m as f32),
        has_reference: v.get("has_reference").and_then(Value::as_bool).unwrap_or(false),
        parts: v
            .get("parts")
            .and_then(Value::as_array)
            .map(|a| {
                a.iter()
                    .map(|p| SummaryPart {
                        index: f(p, "index") as u32,
                        duration_s: f(p, "duration_s"),
                        verdict: Verdict::parse(st(p, "verdict")),
                        issues: str_list(p, "issues"),
                        clean: p.get("clean").and_then(Value::as_bool).unwrap_or(false),
                    })
                    .collect()
            })
            .unwrap_or_default(),
        level: Level::parse(st(v, "level")),
        message: st(v, "message").to_string(),
        recommended_epochs: v.get("recommended_epochs").and_then(Value::as_u64).map(|e| e as u32),
    }
}

impl RecordState {
    pub(super) fn busy(&self) -> bool {
        self.active.is_some() || !self.pending.is_empty()
    }

    fn data_dir(&self) -> FullPath {
        self.data_dir.clone().unwrap_or_else(super::onboarding::data_dir)
    }

    pub fn part(&self) -> Option<&PartText> {
        self.plan.as_ref().and_then(|p| p.parts.get(self.current))
    }

    pub fn recording(&self) -> bool {
        self.active.is_some()
    }

    /// Always accepted: `settle` sends it, and a dead engine fails it there.
    fn request(&mut self, method: &str, params: Value, what: Pending) -> bool {
        self.outbox.push((method.to_string(), params, what));
        true
    }

    pub fn lang(&self) -> &str {
        if self.language.is_empty() { "en" } else { &self.language }
    }

    fn ensure_voice(&mut self) {
        if self.voice_id.is_none() && !self.creating_voice {
            let language = self.plan.as_ref().map_or_else(|| self.lang().to_owned(), |p| p.language.clone());
            let name = self.new_voice_name.take().unwrap_or_else(|| t("record.default_voice_name"));
            self.creating_voice =
                self.request("voices.create", json!({"name": name, "language": language}), Pending::CreateVoice);
        }
    }

    fn set_voice(&mut self, id: Option<String>) {
        self.voice_id = id;
        if let Some(plan) = &self.plan {
            self.takes = vec![Take::default(); plan.parts.len()];
            self.summary = None;
            self.notice = None;
            self.refresh_summary();
        }
    }

    fn send_failed(&mut self, what: Pending, why: Said) {
        match what {
            Pending::Presets => self.presets = Load::Failed(why.to_string()),
            Pending::Analyze => {
                self.analyzing = false;
                self.analyze_error = Some(why.to_string());
            }
            Pending::CreateVoice => {
                self.creating_voice = false;
                self.notice = Some((why, Tone::Danger));
            }
            Pending::Check { part, .. } | Pending::Add { part, .. } => self.set_take_failed(part, &why.to_string()),
            Pending::Combine { .. } => {
                self.importing = false;
                self.notice = Some((why, Tone::Danger));
            }
            Pending::FilesCreate { .. } | Pending::FilesCombine { .. } | Pending::FilesAdd { .. } => {
                self.creating_voice = false;
                self.files.stage = FilesStage::Failed { message: why.to_string() };
            }
            Pending::Clean { part, .. } => self.clean_failed(part, &why.to_string()),
            Pending::Live { .. } | Pending::Summary => {}
        }
    }

    /// `fresh_active`: the active voice has no recordings yet, so the files are most likely meant for it.
    pub fn files_offer(&mut self, paths: Vec<PathBuf>, fresh_active: bool) {
        if paths.is_empty() || matches!(self.files.stage, FilesStage::Working { .. }) {
            return;
        }
        let stem = paths[0].file_stem().map(|n| n.to_string_lossy().replace(['_', '-'], " ")).unwrap_or_default();
        let name: String = stem.split_whitespace().collect::<Vec<_>>().join(" ").chars().take(60).collect();
        self.files.name = TextEdit::new(name);
        self.files.into_current = fresh_active;
        self.files.stage = FilesStage::Asking { paths };
    }

    pub fn files_cancel(&mut self) {
        if matches!(self.files.stage, FilesStage::Asking { .. } | FilesStage::Done { .. } | FilesStage::Failed { .. }) {
            self.files.stage = FilesStage::Idle;
        }
    }

    /// `current`: the active voice (id, name), when there is one.
    pub fn files_confirm(&mut self, current: Option<(String, String)>) {
        let FilesStage::Asking { paths } = std::mem::take(&mut self.files.stage) else { return };
        if self.files.into_current
            && let Some((id, name)) = current
        {
            self.files_combine(id, name, &paths);
            return;
        }
        let typed = self.files.name.text.trim();
        let name = if typed.is_empty() { t("record.default_voice_name") } else { typed.to_owned() };
        // A stand-in: media.combine gives the new voice the language heard in the files.
        let language = self.lang().to_owned();
        if self.request(
            "voices.create",
            json!({ "name": name, "language": language }),
            Pending::FilesCreate { paths, name: name.clone() },
        ) {
            self.creating_voice = true;
            self.files.stage = FilesStage::Working { voice: name, note: Said::key("record.files_creating") };
        }
    }

    fn files_combine(&mut self, voice_id: String, name: String, paths: &[PathBuf]) {
        let mut params = json!({ "paths": paths, "voice_id": voice_id, "language": "auto" });
        if let Some(on) = super::refmedia::saved_remove_music() {
            params["remove_music"] = json!(on);
        }
        let n = paths.len() as u64;
        let note = if n == 1 {
            Said::key("record.files_checking_one")
        } else {
            Said::new(move || tn("record.files_checking", n, &[]))
        };
        if self.request("media.combine", params, Pending::FilesCombine { voice_id, name: name.clone() }) {
            self.files.stage = FilesStage::Working { voice: name, note };
        }
    }

    pub fn refresh_summary(&mut self) {
        if let Some(v) = self.voice_id.clone() {
            self.request("dataset.summary", json!({ "voice_id": v }), Pending::Summary);
        }
    }

    pub fn choose_preset(&mut self, id: &str) {
        let Load::Ready(list) = &self.presets else { return };
        let Some(p) = list.iter().find(|p| p.id == id) else { return };
        let plan = Plan {
            id: p.id.clone(),
            language: self.lang().to_owned(),
            title: p.title.clone(),
            target_minutes: p.target_minutes,
            trains_rvc: p.trains_rvc,
            parts: p.parts.clone(),
        };
        self.begin(plan);
    }

    pub fn begin(&mut self, plan: Plan) {
        self.takes = vec![Take::default(); plan.parts.len()];
        self.plan = Some(plan);
        self.current = 0;
        self.summary = None;
        self.notice = None;
        self.phase = Phase::Session;
        self.ensure_voice();
        self.refresh_summary();
    }

    pub fn analyze_own(&mut self) {
        let text = self.own.text.trim().to_string();
        if text.is_empty() || self.analyzing {
            return;
        }
        self.analyze_error = None;
        let language = self.own_language.clone();
        self.analyzing = self.request("text.analyze", json!({ "text": text, "language": language }), Pending::Analyze);
        if !self.analyzing {
            self.analyze_error = Some(t("record.engine_starting"));
        }
    }

    pub fn back_to_pick(&mut self) {
        self.cancel_recording();
        self.phase = Phase::Pick;
    }

    pub fn goto(&mut self, part: usize) {
        if self.active.is_some() {
            return;
        }
        let n = self.plan.as_ref().map_or(0, |p| p.parts.len());
        if part < n {
            self.current = part;
            self.notice = None;
            self.phase = Phase::Session;
        }
    }

    pub fn cancel_recording(&mut self) {
        if let Some(mut a) = self.active.take()
            && let Some(r) = a.recorder.take()
        {
            let path = self.tmp_path(a.part);
            let _ = guard(|| r.stop(&path));
            if let Some(live) = a.live {
                let _ = live.path.remove_file();
            }
        }
    }

    /// Appends what the microphone gave since the last piece to the live file and tells the engine; `min` samples at
    /// least.
    fn send_live(&mut self, min: usize) {
        let Some(a) = self.active.as_mut() else { return };
        let (Some(rec), Some(live)) = (a.recorder.as_ref(), a.live.as_mut()) else { return };
        if !live.on || rec.captured().saturating_sub(live.sent) < min.max(1) {
            return;
        }
        let new = rec.samples_from(live.sent);
        let bytes: Vec<u8> = new.iter().flat_map(|v| v.to_le_bytes()).collect();
        let written = live
            .path
            .open_with(std::fs::OpenOptions::new().create(true).append(true))
            .and_then(|mut f| std::io::Write::write_all(&mut f, &bytes));
        if let Err(e) = written {
            eprintln!("mimvox: live noise removal stopped: {e}");
            live.on = false;
            return;
        }
        live.sent += new.len();
        let params = json!({
            "id": live.id, "path": live.path, "sample_rate": rec.sample_rate(), "frames": live.sent,
        });
        let id = live.id.clone();
        self.request("recording.live", params, Pending::Live { id });
    }

    fn tmp_path(&self, part: usize) -> FullPath {
        let stamp = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_millis());
        let dir = self.data_dir().join("tmp");
        let _ = dir.create_dir_all();
        dir.child(format!("record-part{}-{stamp}.wav", part + 1)).unwrap_or_else(|_| dir.join("record.wav"))
    }

    pub fn toggle_recording(&mut self) {
        if self.active.is_some() {
            self.stop_recording();
        } else {
            self.start_recording();
        }
    }

    fn start_recording(&mut self) {
        // the level test must not hold the microphone while recording
        self.mic_set_open(false);
        if self.plan.is_none() || self.voice_id.is_none() {
            self.notice = Some((Said::key("record.preparing_voice"), widgets::Tone::Neutral));
            return;
        }
        self.capture_seq += 1;
        let seq = self.capture_seq;
        match guard(|| Recorder::start(self.input_device.as_deref(), Some(meter_sink(seq, on_capture)))) {
            Ok(rec) => {
                self.notice = None;
                let wav = self.tmp_path(self.current);
                let id = wav.file_stem().map_or_else(String::new, |n| n.to_string_lossy().into_owned());
                let live = Live { path: wav.with_extension("f32"), id, sent: 0, on: true };
                self.active = Some(Active {
                    recorder: Some(rec),
                    live: Some(live),
                    seq,
                    part: self.current,
                    level: 0.0,
                    peak: 0.0,
                    elapsed_s: 0.0,
                    clipped: false,
                });
            }
            Err(e) => self.notice = Some((errors::logged(&errors::no_mic(), e).into(), widgets::Tone::Danger)),
        }
    }

    fn stop_recording(&mut self) {
        if let Some(rec) = self.active.as_mut().and_then(|a| a.recorder.as_mut()) {
            rec.end_capture();
        }
        self.send_live(0);
        let Some(mut a) = self.active.take() else { return };
        let part = a.part;
        let Some(rec) = a.recorder.take() else { return };
        let live = a.live.filter(|l| l.on && l.sent > 0).map(|l| l.id);
        let path = self.tmp_path(part);
        match guard(|| rec.stop(&path)) {
            Ok(info) => {
                if let Some(t) = self.takes.get_mut(part) {
                    *t = Take {
                        status: TakeStatus::Checking,
                        duration_s: info.duration_s,
                        path: Some(info.path.clone()),
                        live,
                        ..Take::default()
                    };
                }
                let p = info.path.clone();
                let expected =
                    self.plan.as_ref().and_then(|pl| pl.parts.get(part)).map(|x| x.est_seconds).filter(|e| *e > 0.0);
                if !self.request(
                    "recording.check",
                    json!({ "path": p, "expected_s": expected }),
                    Pending::Check { part, path: info.path },
                ) {
                    self.set_take_failed(part, &t("record.engine_not_running"));
                }
            }
            Err(e) => self.set_take_failed(part, &errors::logged(&errors::not_saved(), e)),
        }
    }

    /// `remove_music` as remembered on the Voices screen; never set, the engine decides (`"auto"`).
    fn import_many(&mut self, paths: Vec<FullPath>) {
        if self.active.is_some() || self.importing {
            return;
        }
        if self.plan.is_none() || self.voice_id.is_none() {
            self.notice = Some((Said::key("record.preparing_voice"), Tone::Neutral));
            return;
        }
        let n = paths.len();
        let part = self.current;
        let mut params = json!({ "paths": paths });
        if let Some(on) = super::refmedia::saved_remove_music() {
            params["remove_music"] = json!(on);
        }
        if self.request("media.combine", params, Pending::Combine { part }) {
            self.importing = true;
            let n = n as u64;
            self.notice = Some((Said::new(move || tn("record.combining", n, &[])), Tone::Neutral));
        }
    }

    fn on_combined(&mut self, part: usize, v: &Value) {
        let used = v.get("files").and_then(Value::as_array).map_or(0, Vec::len);
        let skipped: Vec<String> = v
            .get("skipped")
            .and_then(Value::as_array)
            .map(|a| a.iter().map(|x| format!("{} ({})", st(x, "name"), st(x, "reason"))).collect())
            .unwrap_or_default();
        if self.current != part || self.active.is_some() {
            return; // the user moved on meanwhile
        }
        let path = match FullPath::full(st(v, "path")) {
            Ok(path) => path,
            Err(refused) => {
                self.set_take_failed(part, &super::errors::cannot_open(&refused));
                return;
            }
        };
        self.import_take(path);
        let mins = format!("{:.1}", f(v, "duration_s") / 60.0);
        let music = v.get("music_files").and_then(Value::as_u64).unwrap_or(0);
        let kept = v
            .get("music_reason")
            .and_then(Value::as_str)
            .filter(|_| matches!(v.get("music_reason_code").and_then(Value::as_str), Some("not_installed" | "failed")))
            .map(str::to_owned);
        let tone = if skipped.is_empty() { Tone::Neutral } else { Tone::Warning };
        let text = Said::new(move || {
            let mut msg = vec![tn("record.combined", used as u64, &[("minutes", &mins)])];
            if music > 0 {
                msg.push(tn("record.combined_music", music, &[]));
            } else if let Some(why) = &kept {
                msg.push(tf("record.combined_music_kept", &[("why", why)]));
            }
            if !skipped.is_empty() {
                msg.push(tf("record.combined_skipped", &[("files", &skipped.join(&t("common.list_separator")))]));
            }
            msg.join(" ")
        });
        self.notice = Some((text, tone));
    }

    fn import_take(&mut self, path: FullPath) {
        if self.active.is_some() {
            return;
        }
        if self.plan.is_none() || self.voice_id.is_none() {
            self.notice = Some((Said::key("record.preparing_voice"), Tone::Neutral));
            return;
        }
        if self.phase == Phase::Summary {
            self.phase = Phase::Session;
        }
        let part = self.current;
        let had_saved = self.takes.get(part).is_some_and(|t| t.status == TakeStatus::Saved);
        if had_saved && let Some(v) = self.voice_id.clone() {
            self.request("dataset.remove", json!({"voice_id": v, "part_index": part + 1}), Pending::Summary);
        }
        let name = path.file_name().map(|n| n.to_string_lossy().into_owned());
        if let Some(t) = self.takes.get_mut(part) {
            *t = Take {
                status: TakeStatus::Checking,
                path: Some(path.to_path_buf()),
                imported: name,
                ..Take::default()
            };
        }
        self.notice = None;
        let expected = self.plan.as_ref().and_then(|pl| pl.parts.get(part)).map(|x| x.est_seconds).filter(|e| *e > 0.0);
        self.request(
            "recording.check",
            json!({ "path": path, "expected_s": expected }),
            Pending::Check { part, path: path.to_path_buf() },
        );
    }

    fn clean_failed(&mut self, part: usize, msg: &str) {
        if let Some(t) = self.takes.get_mut(part) {
            t.cleaning = false;
        }
        self.notice = Some((msg.into(), Tone::Danger));
    }

    fn set_take_failed(&mut self, part: usize, msg: &str) {
        if let Some(t) = self.takes.get_mut(part) {
            t.status = TakeStatus::Failed;
            t.error = Some(msg.to_string());
        }
    }

    pub fn rerecord(&mut self) {
        if self.active.is_some() {
            return;
        }
        let part = self.current;
        let had_saved = self.takes.get(part).is_some_and(|t| t.status == TakeStatus::Saved);
        if let Some(t) = self.takes.get_mut(part) {
            *t = Take::default();
        }
        if had_saved && let Some(v) = self.voice_id.clone() {
            self.request("dataset.remove", json!({"voice_id": v, "part_index": part + 1}), Pending::Summary);
        }
        self.start_recording();
    }

    fn next_open(&self, from: usize) -> Option<usize> {
        (from + 1..self.takes.len()).find(|&i| self.takes[i].status != TakeStatus::Saved)
    }

    pub fn total_minutes(&self) -> f32 {
        match &self.summary {
            Some(s) => s.usable_minutes,
            None => {
                self.takes
                    .iter()
                    .filter(|t| t.status == TakeStatus::Saved && t.verdict != Some(Verdict::Bad))
                    .map(|t| t.duration_s)
                    .sum::<f32>()
                    / 60.0
            }
        }
    }

    pub fn saved_count(&self) -> usize {
        self.takes.iter().filter(|t| t.status == TakeStatus::Saved).count()
    }

    fn apply_summary(&mut self, sum: Summary) {
        if self.over {
            return;
        }
        let stored = |this: &Self, n: u32| {
            this.voice_id
                .as_ref()
                .and_then(|v| this.data_dir().join("voices").child(v).ok())
                .and_then(|voice| voice.join("dataset").child(format!("part{n}.wav")).ok())
                .map(|path| path.to_path_buf())
        };
        for p in &sum.parts {
            let path = stored(self, p.index);
            if let Some(t) = (p.index as usize).checked_sub(1).and_then(|i| self.takes.get_mut(i))
                && (t.status == TakeStatus::Empty || t.status == TakeStatus::Failed)
            {
                t.status = if p.verdict == Verdict::Bad { TakeStatus::Rejected } else { TakeStatus::Saved };
                t.duration_s = p.duration_s;
                t.verdict = Some(p.verdict);
                t.issues = p.issues.clone();
                t.path = path;
            }
        }
        for p in &sum.parts {
            if let Some(t) = (p.index as usize).checked_sub(1).and_then(|i| self.takes.get_mut(i)) {
                t.clean = p.clean;
            }
        }
        let have: Vec<usize> = sum.parts.iter().map(|p| p.index as usize).collect();
        for (i, t) in self.takes.iter_mut().enumerate() {
            if t.status == TakeStatus::Saved && !have.contains(&(i + 1)) {
                *t = Take::default();
            }
        }
        self.summary = Some(sum);
    }

    /// Returns the id of a voice this screen just created.
    fn on_response(&mut self, id: u64, result: &Result<Value, crate::engine::protocol::EngineError>) -> Option<String> {
        let what = self.pending.remove(&id)?;
        let mut created = None;
        match (what, result) {
            (Pending::Presets, Ok(v)) => {
                let list = v
                    .get("presets")
                    .cloned()
                    .and_then(|p| serde_json::from_value::<Vec<Preset>>(p).ok())
                    .unwrap_or_default();
                if let Some(langs) = v
                    .get("languages")
                    .cloned()
                    .and_then(|l| serde_json::from_value::<Vec<RecLang>>(l).ok())
                    .filter(|l| !l.is_empty())
                {
                    self.languages = langs;
                }
                self.presets = Load::Ready(list);
                self.presets_lang.clone_from(&self.presets_asked);
            }
            (Pending::Presets, Err(e)) => self.presets = Load::Failed(errors::say_or(e, &t("record.presets_failed"))),
            (Pending::FilesCreate { paths, name }, r) => {
                self.creating_voice = false;
                match r.as_ref().ok().and_then(|v| v.pointer("/voice/id")).and_then(Value::as_str) {
                    Some(id) => {
                        created = Some(id.to_owned());
                        self.voice_id = created.clone();
                        self.voices_dirty = true;
                        self.for_new = false;
                        self.files_combine(id.to_owned(), name, &paths);
                    }
                    None => {
                        let message = r.as_ref().err().map_or_else(
                            || t("record.voice_not_made"),
                            |e| errors::say_or(e, &t("record.voice_not_made")),
                        );
                        self.files.stage = FilesStage::Failed { message };
                    }
                }
            }
            (Pending::FilesCombine { voice_id, name }, Ok(v)) => {
                let mut notes = Vec::new();
                let skipped: Vec<String> = v
                    .get("skipped")
                    .and_then(Value::as_array)
                    .map(|a| a.iter().map(|x| format!("{} ({})", st(x, "name"), st(x, "reason"))).collect())
                    .unwrap_or_default();
                if !skipped.is_empty() {
                    notes.push(Said::new(move || {
                        tf("record.files_left_out", &[("files", &skipped.join(&t("common.list_separator")))])
                    }));
                }
                let music = v.get("music_files").and_then(Value::as_u64).unwrap_or(0);
                if music > 0 {
                    notes.push(Said::new(move || tn("record.files_music_removed", music, &[])));
                }
                if v.get("language_set").and_then(Value::as_bool).unwrap_or(false) {
                    let code = st(v, "language").to_owned();
                    notes.push(Said::new(move || tf("record.files_language", &[("lang", &super::lang::name(&code))])));
                    self.voices_dirty = true;
                }
                // A part number of its own, away from the reading parts (1, 2, ...), so neither replaces the other.
                let part = 1000
                    + std::time::SystemTime::now()
                        .duration_since(std::time::UNIX_EPOCH)
                        .map_or(0, |d| d.as_secs() % 1_000_000);
                let params = json!({ "voice_id": voice_id, "part_index": part, "path": st(v, "path") });
                if self.request("dataset.add", params, Pending::FilesAdd { name: name.clone(), notes }) {
                    self.files.stage = FilesStage::Working { voice: name, note: Said::key("record.files_saving") };
                }
            }
            (Pending::FilesCombine { .. }, Err(e)) => {
                self.files.stage = FilesStage::Failed { message: errors::say_or(e, &t("record.files_unusable")) };
            }
            (Pending::FilesAdd { name, mut notes }, Ok(v)) => {
                let sum = parse_summary(v.get("summary").unwrap_or(v));
                notes.extend(str_list(v.get("part").unwrap_or(&Value::Null), "issues").into_iter().map(Said::plain));
                self.files.stage =
                    FilesStage::Done { voice: name, minutes: sum.usable_minutes.max(0.0), level: sum.level, notes };
                self.voices_dirty = true;
                if self.plan.is_some() {
                    self.apply_summary(sum);
                }
            }
            (Pending::FilesAdd { .. }, Err(e)) => {
                self.files.stage = FilesStage::Failed { message: errors::say_or(e, &errors::not_saved()) };
            }
            (Pending::Analyze, Ok(v)) => {
                self.analyzing = false;
                self.analysis = Some(Analysis {
                    language: st(v, "language").to_string(),
                    detected: v.get("language_detected").and_then(Value::as_bool).unwrap_or(false),
                    words: f(v, "words") as u32,
                    unit: v.get("unit").and_then(Value::as_str).unwrap_or("words").to_owned(),
                    est_minutes: f(v, "est_minutes"),
                    coverage: v.get("phoneme_coverage").and_then(Value::as_f64).map(|c| c as f32),
                    missing: str_list(v, "missing_phonemes"),
                    level: Level::parse(st(v, "level")),
                    message: st(v, "message").to_string(),
                    parts: v.get("parts").cloned().and_then(|p| serde_json::from_value(p).ok()).unwrap_or_default(),
                });
            }
            (Pending::Analyze, Err(e)) => {
                self.analyzing = false;
                self.analyze_error = Some(errors::say_or(e, &t("record.text_not_checked")));
            }
            (Pending::CreateVoice, r) => {
                self.creating_voice = false;
                match r {
                    Ok(v) => {
                        created = v.pointer("/voice/id").and_then(Value::as_str).map(String::from);
                        self.voice_id = created.clone();
                        self.voices_dirty = true;
                        self.refresh_summary();
                    }
                    Err(e) => {
                        let text = errors::say_or(e, &t("record.voice_not_made"));
                        self.notice = Some((text.into(), widgets::Tone::Danger))
                    }
                }
            }
            (Pending::Check { part, path }, Ok(v)) => self.on_check(part, path, v),
            (Pending::Check { part, .. }, Err(e)) => {
                self.set_take_failed(part, &errors::say_or(e, &t("record.take_not_checked")))
            }
            (Pending::Add { part, dest }, Ok(v)) => self.on_added(part, dest, v),
            (Pending::Add { part, .. }, Err(e)) => self.set_take_failed(part, &errors::say_or(e, &errors::not_saved())),
            (Pending::Combine { part }, r) => {
                self.importing = false;
                match r {
                    Ok(v) => self.on_combined(part, v),
                    Err(e) => {
                        let text = errors::say_or(e, &t("record.files_not_combined"));
                        self.notice = Some((text.into(), Tone::Danger))
                    }
                }
            }
            (Pending::Clean { part, resume }, Ok(v)) => {
                if let Some(t) = self.takes.get_mut(part) {
                    t.cleaning = false;
                    t.clean = v.pointer("/part/clean").and_then(Value::as_bool).unwrap_or(t.clean);
                    if let Some(vd) = v.pointer("/part/verdict").and_then(Value::as_str) {
                        t.verdict = Some(Verdict::parse(vd));
                    }
                    if let Some(p) = v.get("part") {
                        t.issues = str_list(p, "issues");
                    }
                }
                if let Some(s) = v.get("summary") {
                    self.summary = Some(parse_summary(s));
                    self.voices_dirty = true;
                }
                self.resume = resume.map(|pos| (part, pos));
            }
            (Pending::Clean { part, .. }, Err(e)) => {
                self.clean_failed(part, &errors::say_or(e, &t("record.noise_not_removed")))
            }
            (Pending::Live { id }, answer) => {
                if answer.as_ref().map_or(true, |v| v.get("live").and_then(Value::as_bool) != Some(true))
                    && let Some(live) = self.active.as_mut().and_then(|a| a.live.as_mut()).filter(|l| l.id == id)
                {
                    live.on = false;
                }
            }
            (Pending::Summary, Ok(v)) => {
                let s = parse_summary(v.get("summary").unwrap_or(v));
                self.apply_summary(s);
                self.voices_dirty = true;
            }
            (Pending::Summary, Err(_)) => {}
        }
        created
    }

    fn on_check(&mut self, part: usize, path: PathBuf, v: &Value) {
        let verdict = Verdict::parse(st(v, "verdict"));
        let issues = str_list(v, "issues");
        let duration = if f(v, "duration_s") > 0.0 {
            f(v, "duration_s")
        } else {
            self.takes.get(part).map_or(0.0, |t| t.duration_s)
        };
        let Some(take) = self.takes.get_mut(part) else { return };
        take.verdict = Some(verdict);
        take.issues = issues;
        take.duration_s = duration;
        if verdict == Verdict::Bad {
            take.status = TakeStatus::Rejected;
            return;
        }
        take.status = TakeStatus::Saving;
        let Some(voice) = self.voice_id.clone() else {
            self.set_take_failed(part, &t("record.no_voice_to_save"));
            return;
        };
        let dataset = self.data_dir().join("voices").child(&voice).map(|voice| voice.join("dataset"));
        let Ok(dest) = dataset.and_then(|d| d.child(format!("part{}.wav", part + 1))).map(|d| d.to_path_buf()) else {
            self.set_take_failed(part, &t("record.no_voice_to_save"));
            return;
        };
        let expected = self.plan.as_ref().and_then(|pl| pl.parts.get(part)).map(|x| x.est_seconds).filter(|e| *e > 0.0);
        let mut params = json!({"voice_id": voice, "part_index": part + 1, "path": path, "expected_s": expected});
        params["language"] = json!(self.plan.as_ref().map_or_else(|| self.lang().to_owned(), |p| p.language.clone()));
        if self.over {
            params["start_over"] = json!(true);
        }
        if let Some(id) = self.takes.get(part).and_then(|t| t.live.clone()) {
            params["live_id"] = json!(id);
        }
        if !self.request("dataset.add", params, Pending::Add { part, dest }) {
            self.set_take_failed(part, &t("record.engine_not_running"));
        }
    }

    fn on_added(&mut self, part: usize, dest: PathBuf, v: &Value) {
        if self.over {
            self.over = false;
            self.voices_dirty = true;
        }
        let verdict = v.pointer("/part/verdict").and_then(Value::as_str).map(Verdict::parse);
        let dur = v.pointer("/part/duration_s").and_then(Value::as_f64).map(|d| d as f32);
        let issues = v.pointer("/part").map(|p| str_list(p, "issues"));
        let mut rejected = false;
        if let Some(t) = self.takes.get_mut(part) {
            t.status = TakeStatus::Saved;
            t.path = Some(dest);
            t.clean = v.pointer("/part/clean").and_then(Value::as_bool).unwrap_or(false);
            if let Some(d) = dur {
                t.duration_s = d;
            }
            // the engine judges the trimmed take against the expected length: its verdict and tips win
            if let Some(vd) = verdict {
                t.verdict = Some(vd);
                if let Some(i) = issues {
                    t.issues = i;
                }
                if vd == Verdict::Bad {
                    t.status = TakeStatus::Rejected;
                    rejected = true;
                }
            }
        }
        if rejected {
            // a bad part is not counted anyway, take it out so the dataset only holds usable audio
            if let Some(v) = self.voice_id.clone() {
                self.request("dataset.remove", json!({"voice_id": v, "part_index": part + 1}), Pending::Summary);
            }
            return;
        }
        if let Some(s) = v.get("summary") {
            let s = parse_summary(s);
            self.summary = Some(s);
            self.voices_dirty = true;
        }
        let (verdict, dur) = self.takes.get(part).map_or((None, 0.0), |t| (t.verdict, t.duration_s));
        if verdict == Some(Verdict::Ok) && part == self.current {
            let duration = widgets::fmt_dur(dur);
            let text = Said::new(move || tf("record.part_saved", &[("part", &(part + 1)), ("duration", &duration)]));
            self.notice = Some((text, widgets::Tone::Success));
            match self.next_open(part) {
                Some(n) => self.current = n,
                None => self.phase = Phase::Summary,
            }
        }
    }
}

/// Level events reach `apply` on the UI thread, newest only.
pub(crate) fn meter_sink(seq: u64, apply: fn(&mut AppState, u64, CaptureEvent) -> bool) -> MeterSink {
    let feed = Latest::new(move |s: &mut AppState, ev: CaptureEvent| apply(s, seq, ev));
    std::sync::Arc::new(move |ev| feed.send(ev))
}

fn on_capture(s: &mut AppState, seq: u64, ev: CaptureEvent) -> bool {
    let Some(a) = s.record.active.as_mut().filter(|a| a.seq == seq) else { return false };
    match ev {
        CaptureEvent::Level { level, peak, elapsed_s } => {
            a.level = if level > a.level { level } else { a.level * 0.82 + level * 0.18 };
            a.peak = a.peak.max(peak);
            a.elapsed_s = elapsed_s;
            if peak >= 0.99 {
                a.clipped = true;
            }
            let piece = a.recorder.as_ref().map_or(0, |r| (r.sample_rate() as f32 * LIVE_PIECE_S) as usize);
            s.record.send_live(piece);
            true
        }
        // Stop reports it ("nothing was recorded" or a short take); keep the capture until then.
        CaptureEvent::Error(_) => false,
    }
}

pub fn view(s: &AppState, cx: &mut Cx<AppState>) -> El {
    let p = theme::palette(s, cx);
    let body = match s.record.phase {
        Phase::Pick => pick::presets(s, p),
        Phase::Own => pick::own_text(&s.record, p),
        Phase::Session | Phase::Summary => session::view(&s.record, p),
    };
    let mut root = col()
        .key("record")
        .w_full()
        .h_full()
        .min_h(0.0)
        .focusable(true)
        .no_focus_ring()
        .on_key(|s: &mut AppState, ev: &KeyEvent, tx: &mut Tx| on_key(s, ev, tx))
        .child(body)
        .child(el().h(0.0));
    if let Some(menu) = mic::overlay(&s.record, p) {
        root = root.child(menu);
    }
    root
}

pub fn import_file(s: &mut AppState) {
    if s.record.importing || s.record.active.is_some() || s.shell.scripted() {
        return;
    }
    s.record.importing = true;
    let exts = super::formats::import_extensions(s);
    std::thread::spawn(move || {
        let dialog = rfd::FileDialog::new()
            .set_title(t("dialog.part_recordings_title"))
            .add_filter(t("dialog.filter_audio_video"), &exts);
        let choice = dialog.pick_files().unwrap_or_default();
        events::post(move |s| {
            s.record.importing = false;
            super::handoff::bring_in(s, choice, import_paths);
        });
    });
}

/// While a reading is open the files become the current part's take; on the start page a dialog asks whose voice.
pub fn import_dropped(s: &mut AppState, files: Vec<FullPath>) {
    s.record.import_over = false;
    if matches!(s.record.phase, Phase::Session | Phase::Summary) && s.record.plan.is_some() {
        shell::stop_audio(s);
        import_paths(s, files);
        return;
    }
    offer_files(s, files);
}

fn offer_files(s: &mut AppState, files: Vec<FullPath>) {
    let fresh_active = shell::active_voice(s).is_some_and(|v| v.parts == 0 && !v.trained);
    s.record.phase = Phase::Pick;
    s.record.files_offer(files.iter().map(|f| f.to_path_buf()).collect(), fresh_active);
}

pub fn choose_files(s: &mut AppState) {
    if s.record.files.picking || s.shell.scripted() {
        return;
    }
    s.record.files.picking = true;
    let exts = super::formats::import_extensions(s);
    std::thread::spawn(move || {
        let dialog = rfd::FileDialog::new()
            .set_title(t("dialog.voice_recordings_title"))
            .add_filter(t("dialog.filter_audio_video"), &exts);
        let choice = dialog.pick_files().unwrap_or_default();
        events::post(move |s| {
            s.record.files.picking = false;
            super::handoff::bring_in(s, choice, offer_files);
        });
    });
}

pub fn confirm_files(s: &mut AppState) {
    let current = shell::active_voice(s).map(|v| (v.id.clone(), v.name.clone()));
    s.record.files_confirm(current);
}

pub fn files_overlay(s: &AppState, p: &theme::Palette) -> Option<El> {
    (s.screen == Screen::Record).then(|| files::overlay(s, p)).flatten()
}

pub fn start_new_voice(s: &mut AppState) {
    s.record.back_to_pick();
    s.record.for_new = true;
    s.record.files_cancel();
    shell::set_screen(s, Screen::Record);
}

fn import_paths(s: &mut AppState, mut paths: Vec<FullPath>) {
    match paths.len() {
        0 => {}
        1 => s.record.import_take(paths.remove(0)),
        _ => s.record.import_many(paths),
    }
}

pub fn toggle_recording(s: &mut AppState) {
    if s.record.active.is_none() {
        shell::stop_audio(s);
    }
    s.record.toggle_recording();
}

pub fn rerecord(s: &mut AppState) {
    shell::stop_audio(s);
    s.record.rerecord();
}

fn current_take(s: &AppState) -> Option<PathBuf> {
    s.record.takes.get(s.record.current).and_then(|t| t.path.clone())
}

/// The current take's recording (`false`) or its copy without background noise (`true`) becomes the part; playback
/// goes on at the same place in the other one.
pub fn use_clean(s: &mut AppState, clean: bool) {
    let part = s.record.current;
    let Some(take) = s.record.takes.get(part) else { return };
    let (Some(path), Some(voice)) = (take.path.clone(), s.record.voice_id.clone()) else { return };
    if take.clean == clean || take.cleaning || take.status != TakeStatus::Saved {
        return;
    }
    let resume =
        s.playbar.now.as_ref().filter(|n| n.path == path && super::playbar::playing(s, &path)).map(|n| n.pos_s);
    super::playbar::stop_path(s, &[&path]);
    if let Some(t) = s.record.takes.get_mut(part) {
        t.cleaning = true;
    }
    let params = json!({"voice_id": voice, "part_index": part + 1, "clean": clean});
    s.record.request("dataset.clean", params, Pending::Clean { part, resume });
}

pub fn toggle_play(s: &mut AppState) {
    let Some(path) = current_take(s) else { return };
    let part = s.record.current + 1;
    let title = Said::new(move || tf("record.play_title", &[("part", &part)]));
    let what = match s.record.part().map(|p| p.title.clone()) {
        Some(title) => Said::new(move || tf("record.play_source_part", &[("title", &title)])),
        None => Said::key("record.play_source"),
    };
    if let Err(e) = super::playbar::toggle(s, &path, title, what, super::playbar::Source::Record) {
        s.record.notice = Some((e.into(), Tone::Danger));
    }
    s.record.playing = current_take(s).is_some_and(|p| super::playbar::playing(s, &p));
}

/// Returns true when it took the key.
pub fn on_key(s: &mut AppState, ev: &KeyEvent, _tx: &mut Tx) -> bool {
    if s.screen != Screen::Record || !matches!(s.record.phase, Phase::Session | Phase::Summary) {
        return false;
    }
    if ev.mods.cmd || ev.mods.ctrl || ev.mods.alt {
        return false;
    }
    match &ev.key {
        Key::Text(t) if t == " " => {
            if s.record.phase == Phase::Summary {
                s.record.phase = Phase::Session;
            }
            toggle_recording(s);
            true
        }
        Key::Right => {
            let n = s.record.current + 1;
            s.record.goto(n);
            true
        }
        Key::Left => {
            if s.record.current > 0 {
                let n = s.record.current - 1;
                s.record.goto(n);
            }
            true
        }
        _ => false,
    }
}

pub fn set_text_language(s: &mut AppState, code: &str) {
    let pick = (code != "auto").then(|| code.to_owned());
    if s.record.own_language != pick {
        s.record.own_language = pick;
        s.record.analysis = None;
    }
}

pub fn set_language(s: &mut AppState, code: &str) {
    if s.record.lang() == code || s.record.recording() {
        return;
    }
    s.record.language = code.to_owned();
    s.record.presets_stale = true;
    s.record.replace = false;
    if !s.shell.scripted() {
        super::onboarding::save_setting("record_language", json!(code));
    }
}

/// The active voice when it already has recordings in another language than the one read: those go to a new voice.
pub fn kept_voice(s: &AppState) -> Option<&shell::VoiceInfo> {
    shell::active_voice(s).filter(|v| v.lang() != s.record.lang() && (v.parts > 0 || v.trained))
}

/// "My voice (French) #2": the name of a new voice nobody typed a name for.
pub fn plain_name(s: &AppState, lang: &str) -> String {
    let base = tf("record.plain_name", &[("lang", &super::lang::name(lang))]);
    let n = s.shell.voices.iter().filter(|v| v.name.starts_with(&base)).count() + 1;
    format!("{base} #{n}")
}

fn begin_in_language(s: &mut AppState, plan: Plan) {
    let lang = plan.language.clone();
    let active = shell::active_voice(s).cloned();
    let kept = active.as_ref().filter(|v| v.lang() != lang && (v.parts > 0 || v.trained)).cloned();
    let new = active.is_none() || if kept.is_some() { !s.record.replace } else { s.record.for_new };
    if new {
        s.record.for_new = false;
        s.record.replace = false;
        let typed = s.record.new_name.text.trim().to_owned();
        let name = if typed.is_empty() { plain_name(s, &lang) } else { typed };
        let notice = kept.map(|v| {
            let (voice, code, new) = (v.name.clone(), v.lang().to_owned(), name.clone());
            let text = Said::new(move || {
                tf(
                    "record.stays_in_goes_into",
                    &[("voice", &voice), ("lang", &super::lang::name(&code)), ("new", &new)],
                )
            });
            (text, Tone::Neutral)
        });
        s.record.voice_id = None;
        s.record.new_voice_name = Some(name);
        s.record.new_name = TextEdit::default();
        s.record.begin(plan);
        if notice.is_some() {
            s.record.notice = notice;
        }
        return;
    }
    if kept.is_some() || active.as_ref().is_some_and(|v| v.parts > 0 || v.trained) {
        s.record.confirm_over = Some(plan);
        return;
    }
    // An empty voice takes the reading language with its first saved part (`dataset.add` `language`).
    s.record.begin(plan);
}

/// "Record over" in the dialog: nothing changes until the first part is saved.
pub fn record_over(s: &mut AppState) {
    let Some(plan) = s.record.confirm_over.take() else { return };
    let Some(v) = shell::active_voice(s).cloned() else { return };
    s.record.replace = false;
    s.record.voice_id = Some(v.id.clone());
    s.record.over = true;
    s.record.begin(plan);
    let (voice, code) = (v.name.clone(), v.lang().to_owned());
    let text =
        Said::new(move || tf("record.recording_over", &[("voice", &voice), ("lang", &super::lang::name(&code))]));
    s.record.notice = Some((text, Tone::Warning));
}

/// "Add to it" in the dialog (same language only): the new parts join the voice's recordings.
pub fn add_to_voice(s: &mut AppState) {
    let Some(plan) = s.record.confirm_over.take() else { return };
    s.record.replace = false;
    s.record.begin(plan);
}

pub fn cancel_over(s: &mut AppState) {
    s.record.confirm_over = None;
}

/// The × on "Continue": the unfinished reading is dropped; parts already saved stay in the voice.
pub fn drop_plan(s: &mut AppState) {
    s.record.cancel_recording();
    s.record.plan = None;
    s.record.takes.clear();
    s.record.over = false;
    s.record.notice = None;
    s.record.phase = Phase::Pick;
}

pub fn choose_preset(s: &mut AppState, id: &str) {
    let Load::Ready(list) = &s.record.presets else { return };
    if !s.record.presets_lang.is_empty() && s.record.presets_lang != s.record.lang() {
        return;
    }
    let Some(p) = list.iter().find(|p| p.id == id) else { return };
    let plan = Plan {
        id: p.id.clone(),
        language: s.record.lang().to_owned(),
        title: p.title.clone(),
        target_minutes: p.target_minutes,
        trains_rvc: p.trains_rvc,
        parts: p.parts.clone(),
    };
    begin_in_language(s, plan);
}

pub fn record_own(s: &mut AppState) {
    let Some(a) = s.record.analysis.clone() else { return };
    let language = if a.language.is_empty() { "en".to_owned() } else { a.language.clone() };
    let plan = Plan {
        id: "custom".into(),
        language,
        title: t("record.own_text"),
        target_minutes: a.est_minutes,
        trains_rvc: a.level >= Level::Trainable,
        parts: a.parts,
    };
    begin_in_language(s, plan);
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    match msg {
        EngineMsg::Response { id, result } => {
            if let Some(voice) = s.record.on_response(*id, result) {
                super::voices::select(s, &voice);
            }
        }
        EngineMsg::Exited { .. } => {
            // requests in flight will never be answered
            let lost: Vec<Pending> = s.record.pending.drain().map(|(_, w)| w).collect();
            for w in lost {
                s.record.send_failed(w, Said::key("record.engine_not_running"));
            }
        }
        _ => {}
    }
}

pub fn settle(s: &mut AppState) -> bool {
    let mut changed = false;
    if s.record.import_over != (s.formats.over && s.screen == Screen::Record) {
        s.record.import_over = s.formats.over && s.screen == Screen::Record;
        changed = true;
    }
    changed |= mic::settle(s);
    if let Some((part, pos)) = s.record.resume.take()
        && part == s.record.current
    {
        toggle_play(s);
        super::playbar::seek(s, pos);
    }
    let playing = current_take(s).is_some_and(|p| super::playbar::playing(s, &p));
    if playing != s.record.playing {
        s.record.playing = playing;
        changed = true;
    }

    if s.shell.active_voice != s.record.voice_id && !s.record.creating_voice && s.record.active.is_none() {
        let active = s.shell.active_voice.clone();
        s.record.set_voice(active);
        changed = true;
    }
    if s.record.plan.is_some() && s.record.voice_id.is_none() && shell::engine_ready(s) {
        s.record.ensure_voice();
    }
    if !s.record.prefs_loaded && !s.shell.scripted() {
        s.record.prefs_loaded = true;
        if let Some(l) = super::onboarding::setting("record_language")
            .and_then(|v| v.as_str().map(str::to_owned))
            .filter(|l| !l.is_empty())
        {
            s.record.language = l;
        }
    }
    let stale = std::mem::take(&mut s.record.presets_stale);
    if (stale || matches!(s.record.presets, Load::NotAsked)) && shell::engine_ready(s) {
        // The cards of the language before stay until the new ones come: the page does not jump.
        if !matches!(s.record.presets, Load::Ready(_)) {
            s.record.presets = Load::Loading;
        }
        let language = s.record.lang().to_owned();
        s.record.presets_asked.clone_from(&language);
        s.record.request("presets.list", json!({ "language": language }), Pending::Presets);
        changed = true;
    }

    if !s.record.outbox.is_empty() {
        let queued = std::mem::take(&mut s.record.outbox);
        for (method, params, what) in queued {
            match shell::engine_ready(s).then(|| shell::request(s, &method, params)).flatten() {
                Some(id) => {
                    s.record.pending.insert(id, what);
                }
                None => {
                    let why = shell::engine_away(s).unwrap_or(Said::key("record.engine_not_running"));
                    s.record.send_failed(what, why);
                }
            }
        }
        changed = true;
    }
    if s.record.voices_dirty && shell::engine_ready(s) {
        s.record.voices_dirty = false;
        shell::refresh_voices(s);
    }
    changed
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[
    shell::Asked {
        what: "a part",
        ask: |s| drop(s.record.pending.insert(7, Pending::Clean { part: 0, resume: None })),
        asks: |s| !s.record.pending.is_empty(),
        waits: Some("modules.busy_record"),
    },
    shell::Asked {
        what: "recordings from files",
        ask: |s| drop(s.record.pending.insert(7, Pending::FilesCombine { voice_id: "a".into(), name: "A".into() })),
        asks: |s| !s.record.pending.is_empty(),
        waits: Some("modules.busy_record"),
    },
];

#[cfg(test)]
mod language_tests {
    use super::*;

    fn state(parts: u32) -> AppState {
        let mut s = AppState::default();
        s.shell.active_voice = Some("huyang".into());
        s.record.voice_id = Some("huyang".into());
        s.shell.voices = vec![shell::VoiceInfo {
            id: "huyang".into(),
            name: "HUYANG".into(),
            language: "en".into(),
            parts,
            ..Default::default()
        }];
        s.record.language = "es".into();
        s
    }

    fn plan() -> Plan {
        Plan {
            id: "quick".into(),
            language: "es".into(),
            title: "Quick".into(),
            target_minutes: 1.0,
            trains_rvc: false,
            parts: vec![PartText { index: 1, title: "Uno".into(), text: "Hola.".into(), est_seconds: 60.0 }],
        }
    }

    #[test]
    fn recordings_in_another_language_start_a_voice_with_a_plain_name() {
        let mut s = state(3);
        assert!(kept_voice(&s).is_some());
        begin_in_language(&mut s, plan());
        let (method, params, _) = s.record.outbox.last().expect("a voice is created");
        assert_eq!(
            (method.as_str(), &params["name"], &params["language"]),
            ("voices.create", &json!("My voice (Spanish) #1"), &json!("es"))
        );
        assert_eq!(s.record.voice_id, None);
        assert!(s.record.notice.as_ref().is_some_and(|(t, _)| t.get().contains("“HUYANG” stays in English")));
    }

    #[test]
    fn recording_over_asks_first_and_changes_nothing_before_the_first_part() {
        let mut s = state(3);
        s.record.replace = true;
        begin_in_language(&mut s, plan());
        assert!(s.record.confirm_over.is_some());
        assert!(s.record.outbox.is_empty());
        cancel_over(&mut s);
        assert!(s.record.confirm_over.is_none() && s.record.plan.is_none());
        assert_eq!(s.shell.voices[0].language, "en");

        begin_in_language(&mut s, plan());
        assert!(s.record.confirm_over.is_some(), "a cancelled dialog asks again");
        record_over(&mut s);
        assert!(s.record.outbox.iter().all(|(m, ..)| m != "voices.rename" && m != "voices.create"));
        assert_eq!(s.shell.voices[0].language, "en");
        s.record.on_check(0, PathBuf::from("/t/take.wav"), &json!({"verdict": "ok", "duration_s": 5.0}));
        let (m, p, _) = s.record.outbox.last().unwrap();
        assert_eq!((m.as_str(), &p["start_over"], &p["language"]), ("dataset.add", &json!(true), &json!("es")));
        drop_plan(&mut s);
        assert!(!s.record.over && s.record.plan.is_none());
    }

    #[test]
    fn an_empty_voice_takes_the_reading_language_with_its_first_part() {
        let mut s = state(0);
        assert!(kept_voice(&s).is_none());
        begin_in_language(&mut s, plan());
        assert!(s.record.outbox.iter().all(|(m, ..)| m != "voices.create" && m != "voices.rename"));
        assert_eq!(s.shell.voices[0].language, "en");
        s.record.on_check(0, PathBuf::from("/t/take.wav"), &json!({"verdict": "ok", "duration_s": 5.0}));
        let (m, p, _) = s.record.outbox.last().unwrap();
        assert_eq!((m.as_str(), &p["language"], p.get("start_over")), ("dataset.add", &json!("es"), None));
    }

    #[test]
    fn a_voice_with_recordings_in_the_same_language_asks_add_or_over() {
        let mut s = state(3);
        s.shell.voices[0].language = "es".into();
        s.record.for_new = false;
        begin_in_language(&mut s, plan());
        assert!(s.record.confirm_over.is_some() && s.record.plan.is_none());
        add_to_voice(&mut s);
        assert!(s.record.plan.is_some() && !s.record.over);
        assert!(s.record.outbox.iter().all(|(m, ..)| m != "voices.create"));
    }

    #[test]
    fn a_trained_voice_without_recordings_is_kept_too() {
        let mut s = state(0);
        s.shell.voices[0].trained = true;
        assert!(kept_voice(&s).is_some());
    }

    #[test]
    fn plain_names_count_up() {
        let mut s = state(0);
        assert_eq!(plain_name(&s, "fr"), "My voice (French) #1");
        s.shell.voices[0].name = "My voice (French) #1".into();
        assert_eq!(plain_name(&s, "fr"), "My voice (French) #2");
    }

    #[test]
    fn a_take_cleaned_while_recording_is_saved_with_its_live_copy() {
        let mut s = state(0);
        s.record.plan = Some(plan());
        s.record.takes = vec![Take { live: Some("record-part1-7".into()), ..Take::default() }];
        s.record.on_check(0, PathBuf::from("/t/take.wav"), &json!({"verdict": "ok", "duration_s": 5.0}));
        let (m, p, _) = s.record.outbox.last().unwrap();
        assert_eq!((m.as_str(), &p["live_id"]), ("dataset.add", &json!("record-part1-7")));

        s.record.takes = vec![Take::default()];
        s.record.on_check(0, PathBuf::from("/t/take.wav"), &json!({"verdict": "ok", "duration_s": 5.0}));
        assert_eq!(s.record.outbox.last().unwrap().1.get("live_id"), None);
    }

    #[test]
    fn the_engine_saying_no_stops_the_live_pieces() {
        let mut s = state(0);
        let path = FullPath::full(std::env::temp_dir()).unwrap().join("a.f32");
        let live = Live { id: "a".into(), path, sent: 48000, on: true };
        s.record.active = Some(Active {
            recorder: None,
            live: Some(live),
            seq: 0,
            part: 0,
            level: 0.0,
            peak: 0.0,
            elapsed_s: 1.0,
            clipped: false,
        });
        s.record.pending.insert(1, Pending::Live { id: "other".into() });
        s.record.on_response(1, &Ok(json!({"live": false})));
        assert!(s.record.active.as_ref().unwrap().live.as_ref().unwrap().on);
        s.record.pending.insert(2, Pending::Live { id: "a".into() });
        s.record.on_response(2, &Ok(json!({"live": true})));
        assert!(s.record.active.as_ref().unwrap().live.as_ref().unwrap().on);
        s.record.pending.insert(3, Pending::Live { id: "a".into() });
        s.record.on_response(3, &Ok(json!({"live": false})));
        assert!(!s.record.active.as_ref().unwrap().live.as_ref().unwrap().on);
    }

    #[test]
    fn a_take_goes_back_to_its_recording_and_ignores_clicks_meanwhile() {
        let mut s = state(1);
        let take = Take { status: TakeStatus::Saved, path: Some("part1.wav".into()), clean: true, ..Take::default() };
        s.record.takes = vec![take];
        use_clean(&mut s, true);
        assert!(s.record.outbox.is_empty());

        use_clean(&mut s, false);
        let (method, params, what) = s.record.outbox.pop().unwrap();
        assert_eq!(method, "dataset.clean");
        assert_eq!(params, json!({"voice_id": "huyang", "part_index": 1, "clean": false}));
        assert!(s.record.takes[0].cleaning);
        use_clean(&mut s, false);
        assert!(s.record.outbox.is_empty());

        s.record.pending.insert(7, what);
        let part = json!({"index": 1, "verdict": "warn", "issues": ["Background noise"], "clean": false});
        s.record.on_response(7, &Ok(json!({ "part": part })));
        let t = &s.record.takes[0];
        assert!(!t.cleaning && !t.clean);
        assert_eq!((t.verdict, t.issues.as_slice()), (Some(Verdict::Warn), ["Background noise".to_owned()].as_slice()));
        assert_eq!(s.record.resume, None);
    }
}
