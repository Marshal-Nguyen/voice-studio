use super::components::{
    Button, Tone, accent_glass, badge, empty_state, glass_card, icon_button, icon_button_if, icon_el, icons,
    progress_bar, section_panel, segmented_help, status_dot, well,
};
use super::formats;
use super::lang;
use super::licence::{self, Item};
use super::photos::{self, Photos};
use super::playbar;
use super::shell::{self, EngineStatus, VoiceInfo};
use super::speak;
use super::theme::{self, Palette, motion, radius, ty};
use super::trash;
use super::voices::kit;
use crate::engine::EngineMsg;
use crate::engine::protocol::{
    self, EngineError, EngineEvent, JobStarted, RedubDone, RedubDubParams, RedubMode, RedubOutput, RedubProbe,
    RedubReview, RedubSegmentIn, RedubTiming, RedubTranscript, SubtitlePosition, TextLanguage, VideoImage,
};
use crate::i18n::{Said, t, tf, tn};
use crate::state::{AppState, Screen};
use rune::{Cx, El, ScrollSpec, TextEdit, col, edit_access, el, row, text, text_input};
use serde_json::json;
use std::path::{Path, PathBuf};

use crate::engine::path::FullPath;

fn lang_name(code: &str) -> String {
    lang::name(code)
}

/// Offered only when the spoken language picked is one Whisper writes down badly.
fn omniasr_offer(s: &AppState, p: Palette) -> Option<El> {
    let code = s.redub.from.as_str();
    (super::setuprun::OMNIASR_LANGUAGES.contains(&code) && !super::setuprun::has(s, "omniasr")).then(|| {
        super::setuprun::install_line(
            s,
            p,
            "omniasr",
            &tf("components.omniasr.need", &[("language", &lang_name(code))]),
        )
    })
}

fn mode_key(m: RedubMode) -> &'static str {
    m.as_str()
}

fn mode_from_key(k: &str) -> Option<RedubMode> {
    [RedubMode::Dub, RedubMode::Convert, RedubMode::Respeak, RedubMode::Subtitles].into_iter().find(|m| m.as_str() == k)
}

#[derive(Clone, Debug)]
enum Probe {
    Pending,
    Asking(u64),
    Ready(RedubProbe),
    Failed(String),
}

#[derive(Clone, Debug)]
struct Source {
    path: PathBuf,
    name: String,
    probe: Probe,
    prepared: bool,
}

impl Source {
    fn preview(&self) -> Option<PathBuf> {
        if let Probe::Ready(p) = &self.probe
            && let Some(pv) = &p.preview_path
        {
            return Some(pv.clone());
        }
        is_wav(&self.path).then(|| self.path.clone())
    }
}

fn is_wav(p: &Path) -> bool {
    p.extension().is_some_and(|e| e.to_string_lossy().eq_ignore_ascii_case("wav"))
}

struct Seg {
    key: u64,
    start: f32,
    end: f32,
    source: String,
    edit: TextEdit,
    /// Whisper's word times, for subtitles that follow the speech; none for a translation.
    words: Vec<(f32, f32, String)>,
    /// Start and end as typed, in Subtitle video.
    times: [TextEdit; 2],
    /// The times and word times as transcribed, kept once the times are typed over.
    heard: Option<Box<Transcribed>>,
}

/// Start, end and word times.
type Transcribed = (f32, f32, Vec<(f32, f32, String)>);

fn fmt_stamp(t: f32) -> String {
    let tenths = (t.max(0.0) * 10.0).round() as u64;
    format!("{}:{:04.1}", tenths / 600, (tenths % 600) as f32 / 10.0)
}

fn stamps(a: f32, b: f32) -> [TextEdit; 2] {
    [TextEdit::new(fmt_stamp(a)), TextEdit::new(fmt_stamp(b))]
}

fn typed_times(g: &Seg) -> Option<(f32, f32)> {
    let a = photos::parse_start(&g.times[0].text)? as f32;
    let b = photos::parse_start(&g.times[1].text)? as f32;
    (b > a).then_some((a, b))
}

/// Every line back to the times it was transcribed with.
fn reset_times(s: &mut AppState) {
    for g in &mut s.redub.segments {
        if let Some(h) = g.heard.take() {
            (g.start, g.end, g.words) = *h;
            g.times = stamps(g.start, g.end);
        }
    }
}

/// Times typed into a segment move it; its word times are stretched to fit.
fn apply_times(r: &mut RedubState) -> bool {
    let mut changed = false;
    for g in &mut r.segments {
        let Some((a, b)) = typed_times(g) else { continue };
        if (a - g.start).abs() < 0.051 && (b - g.end).abs() < 0.051 {
            continue;
        }
        g.heard.get_or_insert_with(|| Box::new((g.start, g.end, g.words.clone())));
        let k = (b - a) / (g.end - g.start).max(1e-3);
        for w in &mut g.words {
            w.0 = a + (w.0 - g.start) * k;
            w.1 = a + (w.1 - g.start) * k;
        }
        (g.start, g.end) = (a, b);
        changed = true;
    }
    changed
}

#[derive(Clone, Debug)]
struct Run {
    req: u64,
    job: Option<String>,
    started: f64,
    stage: String,
    pct: f32,
    /// (k, n) while a re-spoken transcript renders segment by segment.
    segment: Option<(u32, u32)>,
    /// Cancel pressed before the job id arrived.
    cancel: bool,
    voice_id: String,
    warned: bool,
}

impl Run {
    fn new(req: u64, now: f64) -> Run {
        Run {
            req,
            job: None,
            started: now,
            stage: String::new(),
            pct: 0.0,
            segment: None,
            cancel: false,
            voice_id: String::new(),
            warned: false,
        }
    }

    fn for_voice(req: u64, now: f64, voice_id: &str) -> Run {
        Run { voice_id: voice_id.to_owned(), ..Run::new(req, now) }
    }
}

/// The language Redub's speech is in, for the Model choice (none in Convert voice and Subtitle video).
pub fn speech_language(s: &AppState) -> Option<String> {
    match s.redub.mode {
        RedubMode::Dub => {
            Some(s.redub.transcript_lang.clone().filter(|l| !l.trim().is_empty()).unwrap_or_else(|| s.redub.to.clone()))
        }
        RedubMode::Respeak => respeak_lang(s),
        RedubMode::Convert | RedubMode::Subtitles => None,
    }
}

fn with_model(s: &AppState, params: &mut serde_json::Value) {
    let model = speech_language(s).map(|l| speak::model_for(s, &l)).unwrap_or_else(|| "auto".into());
    if model != "auto" {
        params["model"] = json!(model);
    }
}

fn translating(s: &AppState) -> bool {
    s.redub.mode != RedubMode::Subtitles && s.redub.translate && super::setuprun::has(s, "translation")
}

fn respeak_lang(s: &AppState) -> Option<String> {
    let r = &s.redub;
    if let Some(l) = r.transcript_lang.as_deref().filter(|l| !l.trim().is_empty()) {
        return Some(l.to_owned());
    }
    if translating(s) {
        return Some(r.to.clone());
    }
    (!r.from.eq_ignore_ascii_case("auto")).then(|| r.from.clone())
}

#[derive(Clone, Debug, Default)]
enum Job {
    #[default]
    Idle,
    Transcribing(Run),
    Rendering {
        run: Run,
        mode: RedubMode,
        source: String,
        voice: String,
    },
}

#[derive(Clone, Debug)]
pub struct Redub {
    pub id: u64,
    /// For a result saved before sidecars: its own file name.
    pub name: String,
    pub voice: String,
    /// `None` for a result saved before sidecars.
    pub mode: Option<RedubMode>,
    pub path: PathBuf,
    /// A WAV to play; for a loaded result in another format, the saved file until `outputs.play` makes one.
    pub play: PathBuf,
    /// This session only.
    pub preview: Option<PathBuf>,
    pub duration_s: f32,
    /// `None` for a result saved before sidecars.
    pub elapsed_s: Option<f32>,
    /// Seconds the result ran past the original (a dub only).
    pub drift_s: Option<f32>,
    pub to: Option<String>,
    pub video: Option<PathBuf>,
    /// Unix time.
    pub created: f64,
    pub personal: bool,
}

impl Redub {
    pub fn from_entry(id: u64, e: protocol::OutputEntry) -> Redub {
        let personal = e.personal();
        let name = e.source_name.filter(|n| !n.trim().is_empty() && !e.legacy).unwrap_or_else(|| e.name.clone());
        let mode = e.mode.as_deref().and_then(mode_from_key);
        let play = e.path_play.filter(|p| !p.as_os_str().is_empty()).unwrap_or_else(|| e.path.clone());
        let to = e.to.filter(|l| !l.is_empty() && mode == Some(RedubMode::Dub));
        Redub {
            id,
            name,
            voice: e.voice_name.unwrap_or_default(),
            mode,
            path: e.path,
            play,
            preview: None,
            duration_s: e.duration_s.unwrap_or(0.0),
            elapsed_s: e.elapsed_s,
            drift_s: None,
            to,
            video: e.video_path.filter(|v| !v.as_os_str().is_empty()),
            created: e.created,
            personal,
        }
    }
}

pub struct RedubState {
    pub fold: Option<Fold>,
    file: Option<Source>,
    pub mode: RedubMode,
    /// `auto` or a code.
    pub from: String,
    pub to: String,
    translate: bool,
    review_first: bool,
    /// Hy-MT3 1.8B instead of 7B.
    faster_translation: bool,
    /// Per kind: audio `[0]`, video `[1]`; `None` until the user changes it.
    keep_timing: [Option<bool>; 2],
    video_out: bool,
    keep_bg: bool,
    subtitles: bool,
    subtitles_top: bool,
    photos: Photos,
    pub can_separate: bool,
    segments: Vec<Seg>,
    reviewing: bool,
    /// Never the source language after a translation.
    transcript_lang: Option<String>,
    transcript_from: Option<String>,
    transcript_translated: bool,
    prefs_loaded: bool,
    prefs_dirty: bool,
    /// The transcripts of the other modes, each kept as it was left.
    others: Vec<(RedubMode, ModeText)>,
    /// Fingerprint of the session last saved; `None` until the saved one is read at start.
    session: Option<u64>,
    job: Job,
    pub history: Vec<Redub>,
    result: Option<u64>,
    pub(crate) error: Option<String>,
    picking: bool,
    next_id: u64,
    next_seg: u64,
}

impl Default for RedubState {
    fn default() -> Self {
        RedubState {
            fold: None,
            file: None,
            mode: RedubMode::Dub,
            from: "auto".into(),
            to: "en".into(),
            translate: false,
            review_first: false,
            faster_translation: false,
            keep_timing: [None, None],
            video_out: true,
            keep_bg: true,
            subtitles: false,
            subtitles_top: false,
            photos: Photos::default(),
            can_separate: true,
            segments: Vec::new(),
            reviewing: false,
            transcript_lang: None,
            transcript_from: None,
            transcript_translated: false,
            prefs_loaded: false,
            prefs_dirty: false,
            others: Vec::new(),
            session: None,
            job: Job::Idle,
            history: Vec::new(),
            result: None,
            error: None,
            picking: false,
            next_id: 0,
            next_seg: 0,
        }
    }
}

impl RedubState {
    pub fn new_id(&mut self) -> u64 {
        self.next_id += 1;
        self.next_id
    }

    pub fn busy(&self) -> bool {
        !matches!(self.job, Job::Idle)
    }
    fn kept_segments(&self) -> impl Iterator<Item = &Seg> {
        self.segments.iter().filter(|g| !g.edit.text.trim().is_empty())
    }
    fn clear_text(&mut self) {
        self.segments.clear();
        self.reviewing = false;
        self.transcript_lang = None;
        self.transcript_from = None;
        self.transcript_translated = false;
    }
    fn lang_label(&self) -> Option<String> {
        let l = self.transcript_lang.as_deref().filter(|l| !l.is_empty())?;
        let mut label = lang_name(l);
        if let Some(f) = self.transcript_from.as_deref() {
            let n = lang_name(f);
            if !n.is_empty() && !f.eq_ignore_ascii_case("auto") && !f.eq_ignore_ascii_case(l) {
                label = tf("redub.lang_from", &[("lang", &label), ("from", &n)]);
            }
        }
        Some(label)
    }
    fn text_language(&self) -> TextLanguage {
        match self.transcript_lang.clone().filter(|l| !l.trim().is_empty()) {
            Some(l) if self.transcript_translated => TextLanguage::Translated(l),
            Some(l) => TextLanguage::Spoken(l),
            None => TextLanguage::Unknown,
        }
    }
    fn persist(&mut self) {
        self.prefs_dirty = true;
    }
}

/// A mode's transcript, put aside while another mode is chosen.
#[derive(Default)]
struct ModeText {
    segments: Vec<Seg>,
    reviewing: bool,
    lang: Option<String>,
    from: Option<String>,
    translated: bool,
}

impl RedubState {
    fn take_text(&mut self) -> ModeText {
        ModeText {
            segments: std::mem::take(&mut self.segments),
            reviewing: std::mem::take(&mut self.reviewing),
            lang: self.transcript_lang.take(),
            from: self.transcript_from.take(),
            translated: std::mem::take(&mut self.transcript_translated),
        }
    }

    fn put_text(&mut self, t: ModeText) {
        (self.segments, self.reviewing, self.transcript_lang, self.transcript_from, self.transcript_translated) =
            (t.segments, t.reviewing, t.lang, t.from, t.translated);
    }
}

/// The file, its transcript as edited and the photos, so the tab comes back as it was left after a restart.
#[derive(serde::Serialize, serde::Deserialize, Default)]
#[serde(default)]
struct Session {
    file: PathBuf,
    segments: Vec<SavedSeg>,
    reviewing: bool,
    language: Option<String>,
    from: Option<String>,
    translated: bool,
    photos_on: bool,
    photos_fade: bool,
    photos_black: bool,
    photos: Vec<(PathBuf, String)>,
    /// The other modes' transcripts, by mode.
    others: Vec<(String, SavedText)>,
}

#[derive(serde::Serialize, serde::Deserialize, Default)]
#[serde(default)]
struct SavedText {
    segments: Vec<SavedSeg>,
    reviewing: bool,
    language: Option<String>,
    from: Option<String>,
    translated: bool,
}

fn saved_segs(segments: &[Seg]) -> Vec<SavedSeg> {
    segments
        .iter()
        .map(|g| SavedSeg {
            start: g.start,
            end: g.end,
            source: g.source.clone(),
            text: g.edit.text.clone(),
            words: g.words.clone(),
        })
        .collect()
}

fn segs_from(saved: Vec<SavedSeg>, next: &mut u64) -> Vec<Seg> {
    saved
        .into_iter()
        .map(|g| {
            *next += 1;
            Seg {
                key: *next,
                start: g.start,
                end: g.end,
                source: g.source,
                edit: TextEdit::new(&g.text),
                words: g.words,
                times: stamps(g.start, g.end),
                heard: None,
            }
        })
        .collect()
}

#[derive(serde::Serialize, serde::Deserialize, Default)]
#[serde(default)]
struct SavedSeg {
    start: f32,
    end: f32,
    source: String,
    text: String,
    words: Vec<(f32, f32, String)>,
}

fn session_path() -> Option<FullPath> {
    super::onboarding::data_dir_in_use().map(|dir| dir.join("redub-session.json"))
}

fn session(r: &RedubState) -> Option<Session> {
    let f = r.file.as_ref()?;
    Some(Session {
        file: f.path.clone(),
        segments: saved_segs(&r.segments),
        reviewing: r.reviewing,
        language: r.transcript_lang.clone(),
        from: r.transcript_from.clone(),
        translated: r.transcript_translated,
        photos_on: r.photos.on,
        photos_fade: r.photos.fade,
        photos_black: r.photos.black,
        photos: r.photos.list.iter().map(|p| (p.path.clone(), p.start.text.clone())).collect(),
        others: r
            .others
            .iter()
            .map(|(m, t)| {
                let text = SavedText {
                    segments: saved_segs(&t.segments),
                    reviewing: t.reviewing,
                    language: t.lang.clone(),
                    from: t.from.clone(),
                    translated: t.translated,
                };
                (mode_key(*m).to_owned(), text)
            })
            .collect(),
    })
}

/// False when the file is gone.
fn restore_session(r: &mut RedubState, saved: Session) -> bool {
    if !FullPath::full(&saved.file).is_ok_and(|file| file.is_file()) {
        return false;
    }
    let name =
        saved.file.file_name().map_or_else(|| saved.file.display().to_string(), |n| n.to_string_lossy().into_owned());
    r.file = Some(Source { path: saved.file, name, probe: Probe::Pending, prepared: false });
    r.segments = segs_from(saved.segments, &mut r.next_seg);
    r.reviewing = saved.reviewing && !r.segments.is_empty();
    r.transcript_lang = saved.language;
    r.transcript_from = saved.from;
    r.transcript_translated = saved.translated;
    r.photos.restore(
        saved.photos_on,
        saved.photos.into_iter().filter(|(p, _)| FullPath::full(p).is_ok_and(|p| p.is_file())).collect(),
    );
    (r.photos.fade, r.photos.black) = (saved.photos_fade, saved.photos_black);
    for (key, t) in saved.others {
        let Some(mode) = mode_from_key(&key).filter(|m| *m != r.mode) else { continue };
        let segments = segs_from(t.segments, &mut r.next_seg);
        let text = ModeText {
            reviewing: t.reviewing && !segments.is_empty(),
            segments,
            lang: t.language,
            from: t.from,
            translated: t.translated,
        };
        r.others.push((mode, text));
    }
    true
}

fn fingerprint(r: &RedubState) -> u64 {
    use std::hash::{Hash, Hasher};
    let mut h = std::collections::hash_map::DefaultHasher::new();
    r.file.as_ref().map(|f| &f.path).hash(&mut h);
    for g in &r.segments {
        (g.key, g.start.to_bits(), g.end.to_bits(), &g.edit.text).hash(&mut h);
    }
    (r.reviewing, &r.transcript_lang, &r.transcript_from, r.transcript_translated, r.photos.on, r.photos.fade)
        .hash(&mut h);
    for p in &r.photos.list {
        (&p.path, &p.start.text).hash(&mut h);
    }
    r.photos.black.hash(&mut h);
    for (m, t) in &r.others {
        (mode_key(*m), t.reviewing, &t.lang, t.segments.len()).hash(&mut h);
        for g in &t.segments {
            (g.start.to_bits(), g.end.to_bits(), &g.edit.text).hash(&mut h);
        }
    }
    h.finish()
}

/// Read once at start, written in the background when it changes; true when it was restored.
fn keep_session(r: &mut RedubState) -> bool {
    let Some(saved) = r.session else {
        let restored = r.file.is_none()
            && session_path()
                .and_then(|path| path.read_to_string().ok())
                .and_then(|t| serde_json::from_str::<Session>(&t).ok())
                .is_some_and(|v| restore_session(r, v));
        r.session = Some(fingerprint(r));
        return restored;
    };
    let now = fingerprint(r);
    if now == saved {
        return false;
    }
    r.session = Some(now);
    let body = session(r).and_then(|v| serde_json::to_string(&v).ok());
    std::thread::spawn(move || {
        let Some(path) = session_path() else { return };
        match body {
            Some(b) => {
                let tmp = path.with_extension("json.tmp");
                if tmp.write(b).is_ok() {
                    let _ = tmp.rename(&path);
                }
            }
            None => {
                let _ = path.remove_file();
            }
        }
    });
    false
}

/// Taken as video until `redub.probe` says whether the file has a picture track.
const VIDEO_EXTS: &[&str] = &["mp4", "mkv", "mov", "webm", "avi", "m4v"];

/// Without a file: true.
fn source_is_video(r: &RedubState) -> bool {
    let Some(f) = r.file.as_ref() else { return true };
    if let Probe::Ready(RedubProbe { has_video: Some(v), .. }) = &f.probe {
        return *v;
    }
    f.path.extension().and_then(|e| e.to_str()).is_some_and(|e| VIDEO_EXTS.iter().any(|x| x.eq_ignore_ascii_case(e)))
}

/// From the last results of this kind: their work time for a second of the source, taken at the median.
fn make_estimate(s: &AppState) -> Option<String> {
    let total = source_duration(s);
    let mut rates: Vec<f32> = s
        .redub
        .history
        .iter()
        .filter(|r| r.mode == Some(s.redub.mode) && r.duration_s >= 10.0)
        .filter_map(|r| r.elapsed_s.map(|e| e / r.duration_s))
        .take(5)
        .collect();
    if rates.is_empty() || total <= 0.0 {
        return None;
    }
    rates.sort_by(f32::total_cmp);
    Some(tf("speed.about_here", &[("time", &super::book::fmt_len(total * rates[rates.len() / 2]))]))
}

fn with_estimate(s: &AppState, ready: String) -> String {
    match make_estimate(s) {
        Some(est) => format!("{ready} {est}"),
        None => ready,
    }
}

fn source_duration(s: &AppState) -> f32 {
    match s.redub.file.as_ref().map(|f| &f.probe) {
        Some(Probe::Ready(p)) => p.duration_s,
        _ => 0.0,
    }
}

fn redub_photos(s: &mut AppState) -> &mut Photos {
    &mut s.redub.photos
}

const PHOTOS: photos::Owner = photos::Owner { key: "subtitles", photos: redub_photos, duration: source_duration };

/// Convert voice has no text to show.
fn subtitles_on(r: &RedubState) -> bool {
    r.video_out && r.subtitles && r.mode != RedubMode::Convert
}

fn output(r: &RedubState) -> RedubOutput {
    if source_is_video(r) {
        let at = if r.subtitles_top { SubtitlePosition::Top } else { SubtitlePosition::Bottom };
        RedubOutput {
            video: r.video_out,
            keep_background: r.keep_bg && r.can_separate,
            subtitles: subtitles_on(r).then_some(at),
        }
    } else {
        RedubOutput::default()
    }
}

fn timing_forced(r: &RedubState) -> bool {
    output(r).video
}

fn keep_timing(r: &RedubState) -> bool {
    if timing_forced(r) {
        return true;
    }
    let video = source_is_video(r);
    r.keep_timing[usize::from(video)].unwrap_or(video)
}

fn wants_separation(r: &RedubState) -> bool {
    let o = output(r);
    r.mode != RedubMode::Subtitles && r.can_separate && (o.keep_background || (o.video && r.mode == RedubMode::Convert))
}

fn timing(r: &RedubState) -> RedubTiming {
    if keep_timing(r) { RedubTiming::Keep } else { RedubTiming::Natural }
}

fn toggle_keep_timing(s: &mut AppState) {
    let r = &mut s.redub;
    if r.busy() || timing_forced(r) {
        return;
    }
    let (video, on) = (source_is_video(r), keep_timing(r));
    r.keep_timing[usize::from(video)] = Some(!on);
    r.persist();
}

/// `redub_timing`: `{"audio": "keep"|"natural", "video": ...}`, each only once the user chose.
fn parse_timing_pref(v: Option<serde_json::Value>) -> [Option<bool>; 2] {
    let get = |k: &str| {
        v.as_ref().and_then(|v| v.get(k)).and_then(|x| x.as_str()).and_then(|x| match x {
            "keep" => Some(true),
            "natural" => Some(false),
            _ => None,
        })
    };
    [get("audio"), get("video")]
}

fn timing_pref(t: [Option<bool>; 2]) -> serde_json::Value {
    let mut v = json!({});
    for (k, on) in ["audio", "video"].into_iter().zip(t) {
        if let Some(on) = on {
            v[k] = json!(if on { "keep" } else { "natural" });
        }
    }
    v
}

fn timing_block(s: &AppState, p: Palette, key: &str) -> El {
    let r = &s.redub;
    let on = keep_timing(r);
    let forced = timing_forced(r);
    let hint = match (on, source_is_video(r)) {
        _ if forced => t("redub.timing_forced"),
        (true, true) => t("redub.timing_keep_video"),
        (true, false) => t("redub.timing_keep"),
        (false, true) => t("redub.timing_natural_video"),
        (false, false) => t("redub.timing_natural"),
    };
    col()
        .key(key.to_owned())
        .w_full()
        .gap(3.0)
        .child(kit::checkbox(&p, on, &t("redub.keep_timing"), toggle_keep_timing).opacity(if forced {
            0.55
        } else {
            1.0
        }))
        .child(text(hint).font(ty::CAPTION).color(p.text_faint).wrap().pl(32.0))
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Fold {
    Transcription,
    Accent,
    Output,
}

/// `pinned`: the section is shown in full under the line, which then only names it.
fn fold_row(p: Palette, key: &str, title: &str, summary: &str, open: bool, pinned: bool, which: Fold) -> El {
    let r = row()
        .key(key.to_owned())
        .w_full()
        .gap(10.0)
        .center_y()
        .px(6.0)
        .py(6.0)
        .radius(radius::CONTROL)
        .child(text(title.to_owned()).font(ty::LABEL).color(p.text).a11y_hidden())
        .child(text(summary.to_owned()).font(ty::CAPTION).color(p.text_dim).grow(1.0).min_w(0.0).wrap().a11y_hidden());
    if pinned {
        return r;
    }
    r.role("button")
        .label(title.to_owned())
        .hover(p.glass_hover)
        .focusable(true)
        .fill(if open { p.glass_hover } else { rune::Color::TRANSPARENT })
        .on_press(move |s: &mut AppState| s.redub.fold = if s.redub.fold == Some(which) { None } else { Some(which) })
        .child(text(t("redub.change")).font(ty::CAPTION).color(p.accent).a11y_hidden())
}

fn fold_key(r: &RedubState) -> &'static str {
    match r.mode {
        RedubMode::Respeak => "respeak",
        RedubMode::Subtitles => "subtitles",
        RedubMode::Dub | RedubMode::Convert => "dub",
    }
}

pub fn fold_overlay(s: &AppState, p: Palette) -> Option<El> {
    let r = &s.redub;
    // While a job runs its settings cannot change: an open popover closes.
    let which = r
        .fold
        .filter(|_| s.screen == Screen::Redub && r.file.is_some() && r.mode != RedubMode::Convert && !r.busy())?;
    let key = fold_key(r);
    let (anchor, body) = match which {
        Fold::Accent => (format!("{key}-accent-head"), speak::accent_block(s, p, &format!("{key}-accent"))),
        Fold::Output => {
            let mut c = col().w_full().gap(12.0);
            if source_is_video(r) {
                c = c.child(output_block(s, p, &format!("{key}-output")));
            }
            (format!("{key}-output-head"), c.child(timing_block(s, p, &format!("{key}-timing"))))
        }
        Fold::Transcription => (format!("{key}-transcription-head"), transcription_choices(s, p, true)),
    };
    let done = || {
        Button::new(t("redub.done")).small().key("fold-done").on_press(|s: &mut AppState| s.redub.fold = None).build(p)
    };
    let content = if which == Fold::Transcription {
        body
    } else {
        col().w_full().gap(12.0).child(body).child(row().w_full().justify_end().child(done()))
    };
    Some(super::components::popover(
        p,
        "redub-fold",
        &anchor,
        520.0,
        rune::Align::End,
        |s: &mut AppState| s.redub.fold = None,
        content,
    ))
}

/// `done`: in the popover, its Done button ends the last row.
fn transcription_choices(s: &AppState, p: Palette, done: bool) -> El {
    let r = &s.redub;
    let busy = r.busy();
    let from = lang::chip(&p, "respeak-from", &from_label(&r.from), lang::Target::RedubFrom, !busy);
    let to_name = lang_name(&r.to);
    let installed = super::setuprun::has(s, "translation");
    let on = translating(s);
    let translate = kit::checkbox_if(&p, on, installed, &t("redub.translate_transcript"), |s| {
        if !s.redub.busy() {
            s.redub.translate = !s.redub.translate;
        }
    });
    let mut tr = row().w_full().gap(12.0).center_y().child(el().grow(1.0).min_w(0.0).child(translate));
    if on {
        tr = tr.child(
            row().gap(8.0).center_y().child(text(t("redub.to")).font(ty::LABEL).color(p.text)).child(lang::chip(
                &p,
                "respeak-to",
                &lang::label(&r.to),
                lang::Target::RedubTo,
                !busy,
            )),
        );
    }
    let tr_note = if !installed {
        t("redub.translate_needs_model")
    } else if on {
        tf("redub.translate_note_on", &[("lang", &to_name)])
    } else {
        t("redub.translate_note_off")
    };
    let mut c = col().key("respeak-transcription").w_full().gap(12.0).child(
        row()
            .w_full()
            .gap(10.0)
            .center_y()
            .child(text(t("redub.spoken_language")).font(ty::LABEL).color(p.text))
            .child(from),
    );
    if let Some(offer) = omniasr_offer(s, p) {
        c = c.child(offer);
    }
    if r.mode != RedubMode::Subtitles {
        c = c
            .child(
                col()
                    .w_full()
                    .gap(3.0)
                    .child(tr)
                    .child(text(tr_note).font(ty::CAPTION).color(p.text_faint).wrap().pl(32.0)),
            )
            .children((!installed).then(|| super::setuprun::install_card(s, p, "translation", "")));
    }
    let last = transcribe_row(s, p);
    let last = if done {
        last.child(
            Button::new(t("redub.done"))
                .small()
                .key("fold-done")
                .on_press(|s: &mut AppState| s.redub.fold = None)
                .build(p),
        )
    } else {
        last
    };
    c.child(last)
}

fn accent_section(s: &AppState, p: Palette, key: &str) -> El {
    fold_row(
        p,
        &format!("{key}-head"),
        &t("redub.accent"),
        &speak::accent_summary(s),
        s.redub.fold == Some(Fold::Accent),
        s.redub.busy(),
        Fold::Accent,
    )
}

fn output_section(s: &AppState, p: Palette, key: &str) -> El {
    let r = &s.redub;
    let video = source_is_video(r);
    let mut what: Vec<String> = Vec::new();
    if video {
        what.push(if r.video_out { t("redub.sum_video") } else { t("redub.sum_audio") });
        what.push(if r.keep_bg { t("redub.sum_bg_kept") } else { t("redub.sum_voice_alone") });
        if subtitles_on(r) {
            what.push(match subtitles_lang(s) {
                Some(l) => tf("redub.sum_subtitles_in", &[("lang", &l)]),
                None => t("redub.sum_subtitles"),
            });
        }
    }
    what.push(if keep_timing(r) { t("redub.sum_original_timing") } else { t("redub.sum_natural_pace") });
    fold_row(
        p,
        &format!("{key}-output-head"),
        &t("redub.output"),
        &what.join(" · "),
        r.fold == Some(Fold::Output),
        r.busy(),
        Fold::Output,
    )
}

fn subtitles_lang(s: &AppState) -> Option<String> {
    speech_language(s).filter(|l| !l.trim().is_empty()).map(|l| lang_name(&l))
}

fn subtitles_label(s: &AppState) -> String {
    match subtitles_lang(s) {
        Some(l) => tf("redub.subtitles_in", &[("lang", &l)]),
        None => t("redub.subtitles"),
    }
}

fn subtitles_block(s: &AppState, p: Palette, key: &str) -> El {
    let r = &s.redub;
    let check = kit::checkbox(&p, r.subtitles, &subtitles_label(s), |s| {
        if !s.redub.busy() && !s.redub.reviewing {
            s.redub.subtitles = !s.redub.subtitles;
            s.redub.persist();
        }
    });
    let (at, helps) = ([t("redub.at_bottom"), t("redub.at_top")], [t("redub.at_bottom_help"), t("redub.at_top_help")]);
    let place = segmented_help(
        p,
        &format!("{key}-at"),
        &at.each_ref().map(String::as_str),
        &helps.each_ref().map(String::as_str),
        usize::from(r.subtitles_top),
        |s, i| {
            if !s.redub.busy() && !s.redub.reviewing {
                s.redub.subtitles_top = i == 1;
                s.redub.persist();
            }
        },
    );
    let hint = if r.subtitles { t("redub.subtitles_on_hint") } else { t("redub.subtitles_off_hint") };
    col()
        .key(key.to_owned())
        .w_full()
        .gap(3.0)
        .child(
            row()
                .w_full()
                .center_y()
                .gap(10.0)
                .child(col().grow(1.0).min_w(0.0).child(check))
                .children(r.subtitles.then_some(place)),
        )
        .child(text(hint).font(ty::CAPTION).color(p.text_faint).wrap().pl(32.0))
}

fn output_block(s: &AppState, p: Palette, key: &str) -> El {
    let r = &s.redub;
    let picture = if subtitles_on(r) { t("redub.picture_subtitles") } else { t("redub.picture_copied") };
    let caption = match (r.video_out, r.keep_bg) {
        (true, true) => tf("redub.out_video_bg", &[("picture", &picture)]),
        (true, false) => tf("redub.out_video_alone", &[("picture", &picture)]),
        (false, true) => t("redub.out_audio_bg"),
        (false, false) => t("redub.out_audio_alone"),
    };
    let (options, helps) =
        ([t("redub.pick_video"), t("redub.pick_audio")], [t("redub.pick_video_help"), t("redub.pick_audio_help")]);
    let pick = segmented_help(
        p,
        &format!("{key}-pick"),
        &options.each_ref().map(String::as_str),
        &helps.each_ref().map(String::as_str),
        usize::from(!r.video_out),
        |s, i| {
            if !s.redub.busy() && !s.redub.reviewing {
                s.redub.video_out = i == 0;
                s.redub.persist();
            }
        },
    );
    let bg_hint = if r.keep_bg { t("redub.bg_hint_on") } else { t("redub.bg_hint_off") };
    let keep = kit::checkbox(&p, r.keep_bg, &t("redub.keep_bg"), |s| {
        if !s.redub.busy() && !s.redub.reviewing {
            s.redub.keep_bg = !s.redub.keep_bg;
            s.redub.persist();
        }
    });
    col()
        .key(key.to_owned())
        .w_full()
        .gap(10.0)
        .child(
            row()
                .w_full()
                .center_y()
                .justify_between()
                .gap(10.0)
                .child(
                    col()
                        .grow(1.0)
                        .min_w(0.0)
                        .gap(1.0)
                        .child(text(t("redub.output")).font(ty::LABEL).color(p.text))
                        .child(text(caption).font(ty::CAPTION).color(p.text_faint).wrap()),
                )
                .child(pick),
        )
        .child(if r.can_separate {
            col()
                .w_full()
                .gap(3.0)
                .child(keep)
                .child(text(bg_hint).font(ty::CAPTION).color(p.text_faint).wrap().pl(32.0))
        } else {
            super::setuprun::install_line(s, p, "music_removal", &t("redub.install_keep_bg"))
        })
        .children(
            (r.video_out && r.mode != RedubMode::Convert).then(|| subtitles_block(s, p, &format!("{key}-subtitles"))),
        )
}

const TRANSLATOR_BETTER: &str = "hy-mt3-7b";
const TRANSLATOR_FASTER: &str = "hy-mt3-1.8b";

fn translator_choice(s: &AppState) -> bool {
    let has = |t: &str| s.shell.translators.iter().any(|x| x == t);
    has(TRANSLATOR_BETTER) && has(TRANSLATOR_FASTER)
}

/// `None`: the engine picks the best one installed.
fn translator(s: &AppState) -> Option<&'static str> {
    translator_choice(s).then_some(if s.redub.faster_translation { TRANSLATOR_FASTER } else { TRANSLATOR_BETTER })
}

/// A trained voice converts with its own model, any other with the zero-shot converter.
fn convert_module(s: &AppState) -> &'static str {
    if shell::active_voice(s).is_some_and(|v| !v.trained) { "native_accent" } else { "training" }
}

fn engine_blocker(s: &AppState) -> Option<String> {
    match &s.shell.engine {
        EngineStatus::Idle | EngineStatus::Starting { .. } => return Some(t("redub.wait_engine")),
        EngineStatus::Stopped { .. } | EngineStatus::Unavailable { .. } => {
            return Some(shell::engine_down(s, t("redub.engine_down")));
        }
        EngineStatus::Ready { .. } => {}
    }
    if s.redub.mode == RedubMode::Dub && !super::setuprun::has(s, "translation") {
        return Some(t("redub.dub_needs_translation"));
    }
    if s.redub.mode == RedubMode::Convert {
        match convert_module(s) {
            "training" if !super::setuprun::has(s, "training") => return Some(t("redub.convert_needs_training")),
            "native_accent" if !super::setuprun::has(s, "native_accent") => {
                return Some(t("redub.convert_needs_accent"));
            }
            _ => {}
        }
    }
    if super::train::is_training(s) {
        return Some(t("redub.training_busy"));
    }
    if super::book::finding_speakers(s) {
        return Some(t("redub.book_busy"));
    }
    // A subtitled video of a transcript is ffmpeg only and is made beside a book.
    let video_only = s.redub.mode == RedubMode::Subtitles && s.redub.kept_segments().next().is_some();
    if s.book.running() && !video_only {
        return Some(t("redub.book_reading"));
    }
    if s.speak.is_generating() {
        return Some(t("redub.speak_busy"));
    }
    if super::design::generating(s) {
        return Some(t("redub.design_busy"));
    }
    None
}

/// The bool: whether it deserves the warning colour.
fn transcribe_blocker(s: &AppState) -> Option<(String, bool)> {
    if let Some(b) = engine_blocker(s) {
        return Some((b, true));
    }
    match s.redub.file.as_ref().map(|f| &f.probe) {
        None => Some((t("redub.choose_first"), false)),
        Some(Probe::Failed(m)) => Some((m.clone(), true)),
        Some(Probe::Pending | Probe::Asking(_)) => Some((t("redub.reading_file"), false)),
        Some(Probe::Ready(_)) => None,
    }
}

/// The chosen file is a result that Mimvox made in Personal mode, as far as the lists tell.
pub(super) fn source_is_personal(s: &AppState) -> bool {
    let Some(path) = s.redub.file.as_ref().map(|f| &f.path) else { return false };
    let mut takes = s.speak.takes.iter().filter(|t| t.personal);
    let mut results = s.redub.history.iter().filter(|r| r.personal);
    takes.any(|t| t.path == *path || t.play == *path)
        || results.any(|r| r.path == *path || r.play == *path || r.video.as_ref() == Some(path))
        || super::design::personal_files(s).any(|made| made == path)
}

/// The bool: whether it deserves the warning colour.
fn render_blocker(s: &AppState) -> Option<(String, bool)> {
    if let Some(b) = transcribe_blocker(s) {
        return Some(b);
    }
    if let Some(why) = licence::personal_only(s, Item::Result { personal: source_is_personal(s) }) {
        return Some((why, true));
    }
    if s.redub.mode == RedubMode::Subtitles {
        return s.redub.kept_segments().next().is_none().then(|| (empty_transcript_hint(&s.redub), false));
    }
    if shell::active_voice(s).is_none() {
        return Some((t("redub.add_voice_first"), true));
    }
    if speak::active_is_greyed(s) {
        return Some((t("licence.choose_voice"), true));
    }
    match s.redub.mode {
        RedubMode::Dub if s.redub.reviewing && s.redub.kept_segments().next().is_none() => {
            Some((t("redub.lines_empty"), false))
        }
        RedubMode::Respeak if s.redub.kept_segments().next().is_none() => {
            Some((empty_transcript_hint(&s.redub), false))
        }
        RedubMode::Respeak => unspeakable_lang(s).map(|l| (tf("redub.cannot_speak", &[("lang", &l)]), true)),
        _ => None,
    }
}

fn empty_transcript_hint(r: &RedubState) -> String {
    if r.segments.is_empty() { t("redub.transcribe_first") } else { t("redub.segments_empty") }
}

fn unspeakable_lang(s: &AppState) -> Option<String> {
    let r = &s.redub;
    if r.segments.is_empty() || r.transcript_translated {
        return None;
    }
    let l = r.transcript_lang.as_deref()?;
    (!l.trim().is_empty() && !lang::is_spoken(s, l)).then(|| lang_name(l))
}

pub fn set_from(s: &mut AppState, code: &str) {
    if s.redub.busy() || s.redub.reviewing {
        return;
    }
    s.redub.from = code.to_owned();
    s.redub.persist();
}

pub fn set_to(s: &mut AppState, code: &str) {
    if s.redub.busy() || s.redub.reviewing {
        return;
    }
    s.redub.to = code.to_owned();
    s.redub.persist();
}

pub fn set_file(s: &mut AppState, path: FullPath) {
    if s.redub.busy() {
        shell::toast(s, Tone::Warning, t("redub.wait_job"));
        return;
    }
    s.redub.fold = None;
    if !path.is_file() && !s.shell.scripted() {
        shell::toast(s, Tone::Warning, t("redub.file_missing"));
        return;
    }
    stop_play(s);
    let name = path.file_name().map_or_else(|| path.display().to_string(), |n| n.to_string_lossy().into_owned());
    let r = &mut s.redub;
    r.file = Some(Source { path: path.to_path_buf(), name, probe: Probe::Pending, prepared: false });
    r.photos.clear();
    r.clear_text();
    r.others.clear();
    r.result = None;
    r.error = None;
}

fn clear_file(s: &mut AppState) {
    if s.redub.busy() {
        return;
    }
    s.redub.fold = None;
    stop_play(s);
    let r = &mut s.redub;
    r.file = None;
    r.photos.clear();
    r.clear_text();
    r.others.clear();
    r.result = None;
    r.error = None;
}

pub fn choose_file(s: &mut AppState) {
    if s.redub.picking || s.redub.busy() || s.shell.scripted() {
        return;
    }
    s.redub.picking = true;
    let exts = formats::import_extensions(s);
    let start = s
        .redub
        .file
        .as_ref()
        .and_then(|f| FullPath::full(&f.path).ok()?.parent())
        .filter(|d| d.is_dir())
        .map(|d| d.to_path_buf());
    let (title, filter) = (t("redub.pick_title"), t("redub.pick_filter"));
    std::thread::spawn(move || {
        let mut dialog = rfd::FileDialog::new().set_title(title).add_filter(filter, &exts);
        if let Some(d) = start {
            dialog = dialog.set_directory(d);
        }
        let choice = dialog.pick_file();
        crate::ui::events::post(move |s| {
            s.redub.picking = false;
            if let Some(path) = choice {
                super::handoff::bring_in(s, vec![path], |s, files| {
                    if let Some(path) = files.into_iter().next() {
                        set_file(s, path);
                    }
                });
            }
        });
    });
}

fn set_mode(s: &mut AppState, mode: RedubMode) {
    if s.redub.busy() {
        return;
    }
    s.redub.fold = None;
    let r = &mut s.redub;
    if r.mode != mode {
        let left = r.take_text();
        let back = r.others.iter().position(|(m, _)| *m == mode).map(|i| r.others.remove(i).1).unwrap_or_default();
        if !left.segments.is_empty() {
            r.others.push((r.mode, left));
        }
        r.put_text(back);
    }
    s.redub.mode = mode;
    s.redub.error = None;
    s.redub.persist();
}

fn start_transcribe(s: &mut AppState) {
    if s.redub.busy() {
        return;
    }
    s.redub.fold = None;
    if let Some((why, _)) = transcribe_blocker(s) {
        shell::toast(s, Tone::Warning, why);
        return;
    }
    let Some(path) = s.redub.file.as_ref().map(|f| f.path.clone()) else { return };
    let to = s.redub.to.clone();
    let (method, params) =
        protocol::redub_transcribe(&path, &s.redub.from, translating(s).then_some(to.as_str()), translator(s));
    let Some(req) = shell::request(s, method, params) else {
        shell::toast(s, Tone::Danger, shell::engine_down(s, t("redub.no_engine")));
        return;
    };
    stop_play(s);
    let now = shell::clock_now(s);
    let r = &mut s.redub;
    r.clear_text();
    r.result = None;
    r.error = None;
    r.job = Job::Transcribing(Run::new(req, now));
}

fn start_primary(s: &mut AppState) {
    match s.redub.mode {
        RedubMode::Dub if !s.redub.reviewing => start_dub(s),
        RedubMode::Subtitles => start_subtitles(s),
        _ => start_render(s),
    }
}

fn start_dub(s: &mut AppState) {
    if s.redub.busy() {
        return;
    }
    if let Some((why, _)) = render_blocker(s) {
        shell::toast(s, Tone::Warning, why);
        return;
    }
    if licence::asks_origin_of_active(s) {
        return;
    }
    let (Some(src), Some(voice)) = (s.redub.file.clone(), shell::active_voice(s).cloned()) else { return };
    let out = formats::output_format(s);
    let Some(path) = shell::checked(s, &src.path) else { return };
    let (method, mut params) = protocol::redub_dub(&RedubDubParams {
        path: &path,
        voice_id: &voice.id,
        source_language: &s.redub.from,
        target_language: &s.redub.to,
        translator: translator(s),
        review: s.redub.review_first,
        voice_match: s.speak.voice_match,
        expressiveness: s.speak.expressiveness,
        quality: s.speak.quality,
        speed: s.speak.speed,
        output_format: &out,
        accent: speak::accent_param(s, &s.redub.to),
        timing: timing(&s.redub),
        output: output(&s.redub),
    });
    with_model(s, &mut params);
    let Some(req) = shell::request(s, method, params) else {
        shell::toast(s, Tone::Danger, shell::engine_down(s, t("redub.no_engine")));
        return;
    };
    stop_play(s);
    let now = shell::clock_now(s);
    let r = &mut s.redub;
    r.clear_text();
    r.result = None;
    r.error = None;
    r.job = Job::Rendering {
        run: Run::for_voice(req, now, &voice.id),
        mode: RedubMode::Dub,
        source: src.name,
        voice: voice.name,
    };
}

fn start_render(s: &mut AppState) {
    if s.redub.busy() {
        return;
    }
    if let Some((why, _)) = render_blocker(s) {
        shell::toast(s, Tone::Warning, why);
        return;
    }
    if licence::asks_origin_of_active(s) {
        return;
    }
    let (Some(src), Some(voice)) = (s.redub.file.clone(), shell::active_voice(s).cloned()) else { return };
    let mode = s.redub.mode;
    // A reviewed dub is finished as a re-speak of the edited translation; the history still calls it a dub.
    let wire = if mode == RedubMode::Dub { RedubMode::Respeak } else { mode };
    let segs = segments_in(&s.redub);
    let out = formats::output_format(s);
    // A reviewed dub and a Re-speak in English offer the accent choice (Convert keeps the original speech).
    let accent = match mode {
        RedubMode::Dub => speak::accent_param(s, s.redub.transcript_lang.as_deref().unwrap_or(&s.redub.to)),
        RedubMode::Respeak => respeak_lang(s).and_then(|l| speak::accent_param(s, &l)),
        RedubMode::Convert | RedubMode::Subtitles => None,
    };
    let (method, mut params) = protocol::redub_render(
        &voice.id,
        &src.path,
        wire,
        (wire == RedubMode::Respeak).then_some(segs.as_slice()),
        &s.redub.text_language(),
        s.speak.voice_match,
        s.speak.expressiveness,
        s.speak.quality,
        s.speak.speed,
        &out,
        accent,
        timing(&s.redub),
        output(&s.redub),
    );
    if mode == RedubMode::Dub {
        params["result_mode"] = json!("dub");
    }
    with_model(s, &mut params);
    let Some(req) = shell::request(s, method, params) else {
        shell::toast(s, Tone::Danger, shell::engine_down(s, t("redub.no_engine")));
        return;
    };
    stop_play(s);
    s.redub.result = None;
    s.redub.error = None;
    s.redub.job = Job::Rendering {
        run: Run::for_voice(req, shell::clock_now(s), &voice.id),
        mode,
        source: src.name,
        voice: voice.name,
    };
}

fn segments_in(r: &RedubState) -> Vec<RedubSegmentIn> {
    r.kept_segments()
        .map(|g| RedubSegmentIn {
            start: g.start,
            end: g.end,
            text: g.edit.text.trim().to_owned(),
            words: g.words.clone(),
        })
        .collect()
}

/// Photos, when chosen, take the place of a video's own picture.
fn subtitles_request(s: &AppState, path: &Path) -> Result<protocol::Request, String> {
    let r = &s.redub;
    let at = if r.subtitles_top { SubtitlePosition::Top } else { SubtitlePosition::Bottom };
    let lang = r.transcript_lang.as_deref().filter(|l| !l.trim().is_empty());
    let images: Vec<VideoImage> = r.photos.chosen(source_duration(s))?;
    let black = source_is_video(r) && !r.photos.on && r.photos.black;
    let picture = protocol::SubtitlePicture { images: &images, fade: r.photos.fades(), black };
    Ok(protocol::redub_subtitles(path, &segments_in(r), lang, at, &picture, &formats::output_format(s)))
}

fn start_subtitles(s: &mut AppState) {
    if s.redub.busy() {
        return;
    }
    if let Some((why, _)) = render_blocker(s) {
        shell::toast(s, Tone::Warning, why);
        return;
    }
    let Some(src) = s.redub.file.clone() else { return };
    let (method, params) = match subtitles_request(s, &src.path) {
        Ok(r) => r,
        Err(why) => {
            shell::toast(s, Tone::Warning, why);
            return;
        }
    };
    let Some(req) = shell::request(s, method, params) else {
        shell::toast(s, Tone::Danger, shell::engine_down(s, t("redub.no_engine")));
        return;
    };
    stop_play(s);
    s.redub.result = None;
    s.redub.error = None;
    s.redub.job = Job::Rendering {
        run: Run::new(req, shell::clock_now(s)),
        mode: RedubMode::Subtitles,
        source: src.name,
        voice: String::new(),
    };
}

fn cancel(s: &mut AppState) {
    let run = match &mut s.redub.job {
        Job::Idle => return,
        Job::Transcribing(r) | Job::Rendering { run: r, .. } => r,
    };
    match run.job.clone() {
        Some(job) => {
            shell::request(s, "redub.cancel", json!({ "job": job }));
            s.redub.job = Job::Idle;
        }
        None => run.cancel = true,
    }
}

fn remove_segment(s: &mut AppState, key: u64) {
    s.redub.segments.retain(|g| g.key != key);
}

/// A result without a WAV first gets one from the engine (`ui::history`), which then comes back here.
pub(crate) fn play_result(s: &mut AppState, id: u64) {
    let Some(r) = s.redub.history.iter().find(|r| r.id == id) else { return };
    let (file, play) = (r.path.clone(), r.play.clone());
    if super::history::fetch_play(s, trash::Kind::Redub, id, &file, &play) {
        return;
    }
    let Some(r) = s.redub.history.iter().find(|r| r.id == id) else { return };
    let (path, name) = (r.play.clone(), r.name.clone());
    let video = r.video.clone();
    toggle_play(s, &path, name, Said::key("redub.what_result"), video);
}

/// `video`: the video the sound belongs to, whose picture can show over the player.
fn toggle_play(s: &mut AppState, path: &Path, title: String, what: Said, video: Option<PathBuf>) {
    match playbar::toggle(s, path, title, what, playbar::Source::Redub) {
        Ok(()) => playbar::set_video(s, path, video),
        Err(e) => shell::toast(s, Tone::Danger, e),
    }
}

fn stop_play(s: &mut AppState) {
    playbar::stop_from(s, playbar::Source::Redub);
}

fn export_menu(r: &Redub, anchor: String) -> formats::Menu {
    formats::Menu {
        anchor,
        src: r.path.clone(),
        audio: r.play.clone(),
        video: r.video.clone(),
        duration_s: r.duration_s,
        sidecar: None,
        lines: None,
    }
}

pub fn remove_result(s: &mut AppState, id: u64) {
    s.redub.history.retain(|r| r.id != id);
    if s.redub.result == Some(id) {
        s.redub.result = None;
    }
}

fn friendly_error(e: &EngineError) -> String {
    match e.code.as_str() {
        "not_ready" if e.message.is_empty() || e.reason_is("loading") => t("redub.err_loading"),
        "busy" => t("redub.err_busy"),
        "not_found" => super::errors::say_or(e, &t("redub.err_not_found")),
        "no_audio" => t("redub.err_no_audio"),
        _ => super::errors::say_or(e, &t("redub.err_failed")),
    }
}

fn fail(s: &mut AppState, text: String) {
    s.redub.job = Job::Idle;
    s.redub.error = Some(text.clone());
    shell::toast(s, Tone::Danger, text);
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    if matches!(msg, EngineMsg::Exited { .. })
        && let Some(f) = s.redub.file.as_mut()
    {
        f.prepared = false;
    }
    on_probe(s, msg);
    let run = match &s.redub.job {
        Job::Idle => return,
        Job::Transcribing(r) | Job::Rendering { run: r, .. } => r.clone(),
    };
    match msg {
        EngineMsg::Response { id, result } if *id == run.req => match result {
            Ok(v) => {
                let mut run = run;
                if let Ok(JobStarted { job }) = protocol::parse_result(v.clone()) {
                    run.job = Some(job);
                }
                let stop = run.cancel;
                let note = |k: &str| v.get(k).and_then(|n| n.as_str()).map(str::to_owned);
                run.warned = speak::job_notes(s, note("accent_note").as_deref(), note("reference_note").as_deref());
                set_run(s, run);
                if stop {
                    cancel(s);
                }
            }
            Err(e) => {
                let text = friendly_error(e);
                fail(s, text);
            }
        },
        EngineMsg::Event(ev) if run.job.is_some() && ev.job == run.job => match ev.parse() {
            EngineEvent::RedubProgress { progress, .. } => {
                let mut run = run;
                if !progress.stage.is_empty() {
                    run.stage = progress.stage;
                }
                run.pct = progress.pct.clamp(0.0, 100.0);
                if let (Some(k), Some(n)) = (progress.segment, progress.segments) {
                    run.segment = Some((k, n));
                }
                set_run(s, run);
            }
            EngineEvent::RedubTranscript { transcript, .. } => on_transcript(s, transcript),
            EngineEvent::RedubReview { review, .. } => on_review(s, review),
            EngineEvent::RedubDone { done, .. } => on_done(s, done),
            EngineEvent::RedubError { error, .. } | EngineEvent::JobError { error, .. } => {
                if error.code == "cancelled" {
                    s.redub.job = Job::Idle;
                } else {
                    let text = friendly_error(&error);
                    fail(s, text);
                }
            }
            _ => {}
        },
        EngineMsg::Exited { .. } => fail(s, t("redub.err_engine_stopped")),
        _ => {}
    }
}

fn set_run(s: &mut AppState, run: Run) {
    match &mut s.redub.job {
        Job::Transcribing(r) | Job::Rendering { run: r, .. } => *r = run,
        Job::Idle => {}
    }
}

fn on_probe(s: &mut AppState, msg: &EngineMsg) {
    let Some(Source { probe, .. }) = s.redub.file.as_mut() else { return };
    let Probe::Asking(req) = probe else { return };
    match msg {
        EngineMsg::Response { id, result } if id == req => {
            *probe = match result {
                Ok(v) => match protocol::parse_result::<RedubProbe>(v.clone()) {
                    Ok(p) if !p.has_audio => Probe::Failed(t("redub.no_audio_track")),
                    Ok(p) => Probe::Ready(p),
                    Err(e) => Probe::Failed(friendly_error(&e)),
                },
                Err(e) => Probe::Failed(friendly_error(e)),
            };
        }
        // The engine went away before it answered: ask again once it is back.
        EngineMsg::Exited { .. } => *probe = Probe::Pending,
        _ => {}
    }
}

fn on_transcript(s: &mut AppState, tr: RedubTranscript) {
    // A dub with "Review text before dubbing" ends with its transcript (the engine sends no separate review event).
    let review = tr.review.unwrap_or(false) || matches!(s.redub.job, Job::Rendering { mode: RedubMode::Dub, .. });
    let r = &mut s.redub;
    let target = tr.target_language.clone().filter(|l| !l.is_empty()).unwrap_or_else(|| r.to.clone());
    let same = |l: &str| l.trim().eq_ignore_ascii_case(&target);
    // An engine that does not say whether it translated is taken at the request.
    let translated =
        tr.segments.iter().any(|g| g.translated) || tr.translated.unwrap_or(r.translate && !same(&tr.language));
    r.segments = tr
        .segments
        .into_iter()
        .map(|g| {
            r.next_seg += 1;
            Seg {
                key: r.next_seg,
                start: g.start,
                end: g.end.max(g.start),
                source: g.source_text.unwrap_or_default().trim().to_owned(),
                edit: TextEdit::new(g.text.trim()),
                words: if g.translated { Vec::new() } else { g.words },
                times: stamps(g.start, g.end.max(g.start)),
                heard: None,
            }
        })
        .collect();
    r.reviewing = review && !r.segments.is_empty();
    r.transcript_translated = translated;
    if translated {
        r.transcript_lang = Some(target.clone());
        let from = tr.source_language.filter(|l| !l.is_empty()).unwrap_or(tr.language);
        r.transcript_from = Some(from).filter(|l| !l.is_empty() && !same(l));
    } else {
        r.transcript_lang = Some(tr.language).filter(|l| !l.is_empty());
        r.transcript_from = None;
    }
    r.job = Job::Idle;
    if r.segments.is_empty() {
        fail(s, t("redub.no_speech"));
    }
}

fn on_review(s: &mut AppState, rv: RedubReview) {
    if !matches!(s.redub.job, Job::Rendering { mode: RedubMode::Dub, .. }) {
        return;
    }
    s.redub.job = Job::Idle;
    let r = &mut s.redub;
    r.segments = rv
        .segments
        .into_iter()
        .map(|g| {
            r.next_seg += 1;
            Seg {
                key: r.next_seg,
                start: g.start,
                end: g.end.max(g.start),
                source: g.source_text.trim().to_owned(),
                edit: TextEdit::new(g.text.trim()),
                words: Vec::new(),
                times: stamps(g.start, g.end.max(g.start)),
                heard: None,
            }
        })
        .collect();
    let lang = Some(rv.language).filter(|l| !l.trim().is_empty()).unwrap_or_else(|| r.to.clone());
    r.transcript_from = Some(rv.source_language)
        .filter(|l| !l.trim().is_empty() && !l.eq_ignore_ascii_case("auto") && !l.eq_ignore_ascii_case(&lang));
    r.transcript_lang = Some(lang);
    r.transcript_translated = true;
    r.reviewing = true;
    if r.segments.is_empty() {
        r.reviewing = false;
        fail(s, t("redub.no_speech"));
    }
}

fn on_done(s: &mut AppState, done: RedubDone) {
    let Job::Rendering { mode, source, voice, run } = std::mem::take(&mut s.redub.job) else { return };
    let to = (mode == RedubMode::Dub).then(|| {
        done.target_language
            .clone()
            .filter(|l| !l.is_empty())
            .or_else(|| s.redub.transcript_lang.clone())
            .unwrap_or_else(|| s.redub.to.clone())
    });
    if let Some(spoken) = to.clone().or_else(|| done.language.clone()).filter(|l| !l.is_empty()) {
        speak::note_reference(s, &run.voice_id, &spoken, &done.reference);
    }
    if !run.warned
        && let Some(n) = done.reference.reference_note.clone().filter(|n| !n.is_empty())
    {
        shell::toast(s, Tone::Warning, n);
    }
    if mode == RedubMode::Dub {
        s.redub.clear_text();
    }
    for n in [&done.background_note, &done.subtitle_note].into_iter().flatten().filter(|n| !n.is_empty()) {
        shell::toast(s, Tone::Warning, n.clone());
    }
    let video = done.video_path.clone().filter(|v| !v.as_os_str().is_empty());
    let (path, play) = (done.path.clone(), done.play_path());
    let preview = s.redub.file.as_ref().filter(|f| f.name == source).and_then(Source::preview);
    let id = s.redub.new_id();
    let elapsed = if done.elapsed_s > 0.0 { done.elapsed_s } else { (s.shell.now - run.started) as f32 };
    let created = super::history::now_unix();
    // Subtitles change no sound: their result is what its source was.
    let personal = if mode == RedubMode::Subtitles { source_is_personal(s) } else { licence::makes_personal(s) };
    s.redub.history.insert(
        0,
        Redub {
            id,
            name: source,
            voice,
            mode: Some(mode),
            path,
            play,
            preview,
            duration_s: done.duration_s,
            elapsed_s: Some(elapsed),
            drift_s: done.drift_s.filter(|d| d.abs() >= 0.5),
            to,
            video,
            created,
            personal,
        },
    );
    s.redub.result = Some(id);
}

pub fn settle(s: &mut AppState) -> bool {
    let mut changed = apply_times(&mut s.redub);
    photos::settle(s, PHOTOS);

    if !s.shell.scripted() {
        if !s.redub.prefs_loaded {
            s.redub.prefs_loaded = true;
            let (mode, from, review, to) = super::onboarding::saved_redub_prefs();
            if let Some(m) = mode.as_deref().and_then(mode_from_key) {
                s.redub.mode = m;
            }
            if let Some(l) = from {
                s.redub.from = l.to_ascii_lowercase();
            }
            if let Some(r) = review {
                s.redub.review_first = r;
            }
            if let Some(l) = to.filter(|l| lang::is_spoken(s, l)) {
                s.redub.to = l.to_ascii_lowercase();
            }
            if let Some(t) = super::onboarding::setting("redub_translator") {
                // "nllb-600m": the faster choice as 0.11 and older saved it.
                s.redub.faster_translation = matches!(t.as_str(), Some(TRANSLATOR_FASTER | "nllb-600m"));
            }
            s.redub.keep_timing = parse_timing_pref(super::onboarding::setting("redub_timing"));
            if let Some(o) = super::onboarding::setting("redub_output") {
                s.redub.video_out = o.as_str() != Some("audio");
            }
            if let Some(k) = super::onboarding::setting("redub_keep_background").and_then(|v| v.as_bool()) {
                s.redub.keep_bg = k;
            }
            if let Some(on) = super::onboarding::setting("redub_subtitles").and_then(|v| v.as_bool()) {
                s.redub.subtitles = on;
            }
            if let Some(at) = super::onboarding::setting("redub_subtitle_position") {
                s.redub.subtitles_top = at.as_str() == Some(SubtitlePosition::Top.as_str());
            }
            changed = true;
        } else if s.redub.prefs_dirty {
            s.redub.prefs_dirty = false;
            super::onboarding::save_redub_prefs(
                mode_key(s.redub.mode),
                &s.redub.from,
                s.redub.review_first,
                &s.redub.to,
            );
            let t = if s.redub.faster_translation { TRANSLATOR_FASTER } else { TRANSLATOR_BETTER };
            super::onboarding::save_setting("redub_translator", json!(t));
            if s.redub.keep_timing.iter().any(Option::is_some) {
                super::onboarding::save_setting("redub_timing", timing_pref(s.redub.keep_timing));
            }
            super::onboarding::save_setting("redub_output", json!(if s.redub.video_out { "video" } else { "audio" }));
            super::onboarding::save_setting("redub_keep_background", json!(s.redub.keep_bg));
            super::onboarding::save_setting("redub_subtitles", json!(s.redub.subtitles));
            let at = if s.redub.subtitles_top { SubtitlePosition::Top } else { SubtitlePosition::Bottom };
            super::onboarding::save_setting("redub_subtitle_position", json!(at.as_str()));
        }
        changed |= keep_session(&mut s.redub);
    }

    if shell::engine_ready(s)
        && !s.shell.scripted()
        && matches!(s.redub.file.as_ref().map(|f| &f.probe), Some(Probe::Pending))
    {
        let path = s.redub.file.as_ref().and_then(|f| FullPath::full(&f.path).ok());
        if let Some((method, params)) = path.map(|path| protocol::redub_probe(&path))
            && let Some(req) = shell::request(s, method, params)
        {
            if let Some(f) = s.redub.file.as_mut() {
                f.probe = Probe::Asking(req);
            }
            changed = true;
        }
    }

    // Preload so the first click does not wait; failures do not matter, the job loads what it needs anyway.
    let want_prepare = s.redub.file.as_ref().is_some_and(|f| !f.prepared && !matches!(f.probe, Probe::Failed(_)));
    if want_prepare
        && shell::engine_ready(s)
        && !s.shell.scripted()
        && !s.redub.busy()
        && !super::train::is_training(s)
        && !s.speak.is_generating()
    {
        let path = s.redub.file.as_ref().and_then(|f| FullPath::full(&f.path).ok());
        if let Some((method, params)) = path.map(|path| protocol::redub_prepare(&path, wants_separation(&s.redub)))
            && shell::request(s, method, params).is_some()
            && let Some(f) = s.redub.file.as_mut()
        {
            f.prepared = true;
        }
    }

    changed
}

pub fn clock_origin(s: &AppState) -> Option<f64> {
    match &s.redub.job {
        Job::Idle => None,
        Job::Transcribing(run) | Job::Rendering { run, .. } => Some(run.started),
    }
}

pub(super) fn fmt_time(secs: f32) -> String {
    let t = secs.max(0.0).round() as u32;
    if t >= 3600 {
        format!("{}:{:02}:{:02}", t / 3600, (t / 60) % 60, t % 60)
    } else {
        format!("{}:{:02}", t / 60, t % 60)
    }
}

pub fn view(s: &AppState, cx: &mut Cx<AppState>) -> El {
    let p = theme::palette(s, cx);
    row().key("redub").w_full().h_full().px(16.0).pb(16.0).gap(16.0).child(main_panel(s, p)).child(speak::side_column(
        s,
        p,
        cx,
        |own_scroll| results_panel(s, p, own_scroll),
    ))
}

fn main_panel(s: &AppState, p: Palette) -> El {
    let mut body = col()
        .key("redub-body")
        .w_full()
        .grow(1.0)
        .min_h(0.0)
        .gap(16.0)
        .scroll(ScrollSpec { stick_bottom: false })
        .scroll_edge_fade(14.0)
        .child(source_card(s, p))
        .child(mode_block(s, p));
    if let Some(e) = &s.redub.error {
        body = body.child(kit::notice(&p, Tone::Danger, e));
    }
    body = if s.redub.file.is_none() {
        body.child(text(t("redub.choose_above")).font(ty::CAPTION).color(p.text_dim).wrap())
    } else {
        match s.redub.mode {
            RedubMode::Dub => body.child(dub_block(s, p)),
            RedubMode::Convert => body.child(convert_block(s, p)),
            RedubMode::Respeak => body.child(respeak_block(s, p)),
            RedubMode::Subtitles => body.child(subtitles_only_block(s, p)),
        }
    };
    let mut bottom = col().key("redub-bottom").w_full().gap(12.0);
    if let Some(r) = s.redub.result.and_then(|id| s.redub.history.iter().find(|h| h.id == id))
        && !s.redub.busy()
    {
        bottom = bottom.child(result_card(s, p, r));
    }
    bottom = bottom.child(action_bar(s, p));
    section_panel(p, &t("redub.title"))
        .key("redub-panel")
        .grow(1.0)
        .min_w(0.0)
        .h_full()
        .gap(14.0)
        .child(body)
        .child(bottom)
}

fn source_card(s: &AppState, p: Palette) -> El {
    let over = s.formats.over;
    match &s.redub.file {
        None => drop_zone(s, p, over),
        Some(f) => file_card(s, p, f, over),
    }
}

fn badge_circle(p: Palette, glyph: &'static rune::Icon, ink: rune::Color) -> El {
    let b = el()
        .size(44.0, 44.0)
        .radius(22.0)
        .center()
        .fill(p.glass)
        .gradient(p.glass_top, p.glass_bottom)
        .border_gradient(1.0, p.rim_top, p.rim_bottom)
        .child(icon_el(glyph, 19.0, ink));
    super::components::glass_edge(p, b)
}

fn drop_zone(s: &AppState, p: Palette, over: bool) -> El {
    let (title, sub) = if over {
        (t("redub.drop_release"), t("redub.drop_stays"))
    } else {
        (t("redub.drop_title"), formats::import_hint(s))
    };
    col()
        .key("drop-zone")
        .role("button")
        .label(t("redub.choose_a_file"))
        .w_full()
        .h(172.0)
        .center()
        .gap(9.0)
        .radius(radius::CARD)
        .continuous_corners()
        .fill(if over { p.accent.alpha(0.13) } else { p.well })
        .border(if over { 2.0 } else { 1.0 }, if over { p.accent } else { p.well_rim.alpha(p.well_rim.a * 1.8) })
        .motion(motion::UI)
        .on_press(choose_file)
        .child(badge_circle(p, &icons::FILE, if over { p.accent } else { p.text_dim }))
        .child(text(title).font(ty::TITLE).color(p.text))
        .child(text(sub).font(ty::CAPTION).color(p.text_faint))
        .child(Button::new(t("redub.choose_file")).small().key("choose-file").on_press(choose_file).build(p))
}

fn file_card(s: &AppState, p: Palette, f: &Source, over: bool) -> El {
    let (meta, tone) = match &f.probe {
        Probe::Pending | Probe::Asking(_) => (t("redub.reading_file"), Tone::Neutral),
        Probe::Failed(m) => (m.clone(), Tone::Danger),
        Probe::Ready(pr) => {
            let khz = pr.sample_rate as f32 / 1000.0;
            let ch = match pr.channels {
                1 => t("redub.mono"),
                2 => t("redub.stereo"),
                0 => String::new(),
                n => tn("redub.channels", u64::from(n), &[]),
            };
            let mut parts = vec![fmt_time(pr.duration_s)];
            if !pr.format.is_empty() {
                parts.push(pr.format.to_uppercase());
            }
            if pr.sample_rate > 0 {
                parts.push(format!("{khz:.1} kHz").replace(".0 kHz", " kHz"));
            }
            if !ch.is_empty() {
                parts.push(ch);
            }
            (parts.join(" · "), Tone::Neutral)
        }
    };
    let busy = s.redub.busy();
    let preview = f.preview();
    let play: El = match preview {
        Some(path) => {
            let on = playbar::playing(s, &path);
            let name = f.name.clone();
            let video = source_is_video(&s.redub).then(|| f.path.clone());
            let b = el()
                .key("play-original")
                .role("button")
                .label(if on { t("redub.pause_original") } else { t("redub.play_original") })
                .help(if on { t("redub.pause") } else { t("redub.play_the_original") })
                .size(40.0, 40.0)
                .radius(20.0)
                .center()
                .hover(rune::Color::WHITE.alpha(0.1))
                .focusable(true)
                .motion(motion::UI)
                .on_press(move |s: &mut AppState| {
                    toggle_play(s, &path, name.clone(), Said::key("redub.what_original"), video.clone())
                })
                .child(icon_el(if on { &icons::PAUSE } else { &icons::PLAY }, 16.0, p.on_accent));
            accent_glass(p, b)
        }
        None => icon_button(p, "play-original", &icons::PLAY, &t("redub.preview_needs_wav"), |_| {}).opacity(0.4),
    };
    let meta_color = if tone == Tone::Danger { p.bad } else { p.text_faint };
    let change = icon_button_if(p, "change-file", &icons::FOLDER, &t("redub.change_file"), !busy, choose_file);
    let remove = icon_button(p, "remove-file", &icons::CLOSE, &t("redub.remove_file"), clear_file).opacity(if busy {
        0.4
    } else {
        1.0
    });
    glass_card(p)
        .key("file-card")
        .w_full()
        .padding(14.0)
        .border_gradient(
            if over { 2.0 } else { 1.0 },
            if over { p.accent } else { p.rim_top.alpha(p.rim_top.a * 0.7) },
            if over { p.accent.alpha(0.5) } else { p.rim_bottom },
        )
        .child(
            row()
                .w_full()
                .gap(14.0)
                .center_y()
                .child(badge_circle(p, &icons::FILE, p.accent))
                .child(
                    col()
                        .grow(1.0)
                        .min_w(0.0)
                        .gap(2.0)
                        .child(text(f.name.clone()).font(ty::TITLE).color(p.text).truncate())
                        .child(
                            row()
                                .gap(8.0)
                                .center_y()
                                .children(
                                    matches!(f.probe, Probe::Pending | Probe::Asking(_))
                                        .then(|| status_dot(p, Tone::Accent, true)),
                                )
                                .child(
                                    text(if over { t("redub.drop_replace") } else { meta })
                                        .font(ty::CAPTION)
                                        .color(meta_color),
                                ),
                        ),
                )
                .child(play)
                .child(change)
                .child(remove),
        )
}

fn mode_card(p: Palette, key: &str, title: &str, sub: &str, on: bool, mode: RedubMode) -> El {
    col()
        .key(key.to_owned())
        .role("button")
        .label(title.to_owned())
        .checked(on)
        .focusable(true)
        .grow(1.0)
        .min_w(0.0)
        .gap(3.0)
        .padding(12.0)
        .radius(radius::CARD)
        .continuous_corners()
        .fill(if on { p.accent.alpha(0.16) } else { p.well })
        .border(if on { 1.5 } else { 1.0 }, if on { p.accent.alpha(0.7) } else { p.well_rim.alpha(p.well_rim.a * 1.5) })
        .hover(if on { p.accent.alpha(0.22) } else { p.glass_hover })
        .motion(motion::UI)
        .on_press(move |s: &mut AppState| set_mode(s, mode))
        .child(text(title.to_owned()).font(ty::TITLE).color(if on { p.text } else { p.text_dim }).wrap().a11y_hidden())
        .child(text(sub.to_owned()).font(ty::CAPTION).color(p.text_faint).wrap().a11y_hidden())
}

fn mode_block(s: &AppState, p: Palette) -> El {
    let m = s.redub.mode;
    let missing = match m {
        RedubMode::Dub if !super::setuprun::has(s, "translation") => Some(("translation", "")),
        RedubMode::Convert if !super::setuprun::has(s, convert_module(s)) => Some((convert_module(s), "")),
        _ => None,
    };
    col()
        .key("mode-block")
        .w_full()
        .gap(8.0)
        .child(text(t("redub.mode")).font(ty::TITLE).color(p.text))
        .child(
            row()
                .w_full()
                .gap(10.0)
                .child(mode_card(
                    p,
                    "mode-dub",
                    &t("redub.mode_dub"),
                    &t("redub.mode_dub_sub"),
                    m == RedubMode::Dub,
                    RedubMode::Dub,
                ))
                .child(mode_card(
                    p,
                    "mode-convert",
                    &t("redub.mode_convert"),
                    &t("redub.mode_convert_sub"),
                    m == RedubMode::Convert,
                    RedubMode::Convert,
                ))
                .child(mode_card(
                    p,
                    "mode-respeak",
                    &t("redub.mode_respeak"),
                    &t("redub.mode_respeak_sub"),
                    m == RedubMode::Respeak,
                    RedubMode::Respeak,
                ))
                .child(mode_card(
                    p,
                    "mode-subtitles",
                    &t("redub.mode_subtitles"),
                    &t("redub.mode_subtitles_sub"),
                    m == RedubMode::Subtitles,
                    RedubMode::Subtitles,
                )),
        )
        .children(missing.map(|(id, why)| super::setuprun::install_card(s, p, id, why)))
}

fn voice_chip(p: Palette, v: &VoiceInfo) -> El {
    row()
        .gap(8.0)
        .center_y()
        .child(icon_el(&icons::USER, 14.0, p.accent))
        .child(text(v.name.clone()).font(ty::LABEL).color(p.text))
        .child(badge(
            p,
            &if v.trained { t("voice.trained") } else { t("voice.zero_shot") },
            if v.trained { Tone::Success } else { Tone::Accent },
        ))
}

fn convert_block(s: &AppState, p: Palette) -> El {
    let mut c = col()
        .key("convert-block")
        .w_full()
        .gap(10.0)
        .child(text(t("redub.convert_intro")).font(ty::CAPTION).color(p.text_dim).wrap());
    match shell::active_voice(s) {
        None => {
            c = c.child(kit::notice(&p, Tone::Warning, &t("redub.no_voice_notice"))).child(
                row().child(
                    Button::new(t("redub.add_voice"))
                        .small()
                        .key("convert-record")
                        .on_press(super::record::start_new_voice)
                        .build(p),
                ),
            );
        }
        Some(v) => {
            c = c.child(glass_card(p).w_full().padding(12.0).child(
                row().w_full().gap(12.0).center_y().child(voice_chip(p, v)).child(el().grow(1.0)).children(
                    v.trained.then(|| {
                        text(tn("redub.epochs", u64::from(v.trained_epochs), &[])).font(ty::CAPTION).color(p.text_faint)
                    }),
                ),
            ));
            if !v.trained {
                c = c
                    .child(kit::notice(&p, Tone::Accent, &tf("redub.convert_untrained", &[("voice", &v.name)])))
                    .child(
                        row().child(
                            Button::new(t("redub.go_train"))
                                .small()
                                .icon(&icons::CHIP)
                                .key("convert-train")
                                .on_press(|s| shell::set_screen(s, Screen::Train))
                                .build(p),
                        ),
                    );
            }
            if source_is_video(&s.redub) {
                c = c.child(
                    glass_card(p)
                        .key("convert-options")
                        .w_full()
                        .padding(14.0)
                        .opacity(if s.redub.busy() { 0.6 } else { 1.0 })
                        .child(output_block(s, p, "convert-output")),
                );
            }
        }
    }
    c
}

fn from_label(code: &str) -> String {
    if code.eq_ignore_ascii_case("auto") { t("redub.auto_detect") } else { lang::label(code) }
}

fn foreign_note(s: &AppState, to: &str) -> Option<String> {
    let v = shell::active_voice(s)?;
    if v.lang() == lang::base(to) || !speak::copies_accent(s, to) {
        return None;
    }
    let (rec, target) = (lang::name(v.lang()), lang::name(to));
    if speak::accent_param(s, to).is_some() {
        return None;
    }
    let args: &[(&str, &dyn std::fmt::Display)] = &[("rec", &rec), ("target", &target)];
    let has_ref = v.references.iter().any(|r| *r == lang::base(to));
    Some(match (v.trained, has_ref) {
        (false, false) => tf("redub.foreign_add_ref", args),
        (false, true) => tf("redub.foreign_ref", args),
        (true, false) => tf("redub.foreign_capped_add_ref", args),
        (true, true) => tf("redub.foreign_capped_ref", args),
    })
}

fn dub_block(s: &AppState, p: Palette) -> El {
    let r = &s.redub;
    let busy = r.busy();
    let locked = busy || r.reviewing;
    let from = lang::chip(&p, "dub-from", &from_label(&r.from), lang::Target::RedubFrom, !locked);
    let to = lang::chip(&p, "dub-to", &lang::label(&r.to), lang::Target::RedubTo, !locked);
    let review = kit::checkbox(&p, r.review_first, &t("redub.review_first"), |s| {
        if !s.redub.busy() && !s.redub.reviewing {
            s.redub.review_first = !s.redub.review_first;
            s.redub.persist();
        }
    });
    let to_name = lang_name(&r.to);
    let pair = row()
        .w_full()
        .gap(12.0)
        .center_y()
        .flex_wrap()
        .child(row().gap(8.0).center_y().child(text(t("redub.from")).font(ty::LABEL).color(p.text)).child(from))
        .child(icon_el(&ARROW, 14.0, p.text_faint))
        .child(row().gap(8.0).center_y().child(text(t("redub.to")).font(ty::LABEL).color(p.text)).child(to));
    let mut options = glass_card(p)
        .key("dub-options")
        .w_full()
        .padding(14.0)
        .gap(12.0)
        .opacity(if locked { 0.6 } else { 1.0 })
        .child(pair);
    if let Some(offer) = omniasr_offer(s, p) {
        options = options.child(offer);
    }
    if let Some(note) = foreign_note(s, &r.to) {
        options = options.child(text(note).font(ty::CAPTION).color(p.text_faint).wrap());
    }
    if speak::accent_applies(s, &r.to) {
        options = options.child(accent_section(s, p, "dub-accent"));
    }
    if translator_choice(s) {
        options = options.child(translation_quality(r, p));
    } else if super::setuprun::has(s, "translation") && !super::setuprun::has(s, "better_translation") {
        options = options.child(super::setuprun::install_line(
            s,
            p,
            "better_translation",
            &t("redub.install_better_translation"),
        ));
    }
    options = options.child(output_section(s, p, "dub"));
    options = options.child(
        col().w_full().gap(3.0).child(review).child(
            text(tf("redub.review_first_hint", &[("lang", &to_name)]))
                .font(ty::CAPTION)
                .color(p.text_faint)
                .wrap()
                .pl(32.0),
        ),
    );
    let mut c = col().key("dub-block").w_full().gap(12.0);
    if !r.reviewing {
        c = c.child(options);
    }
    if shell::active_voice(s).is_none() {
        c = c.child(kit::notice(&p, Tone::Warning, &t("redub.no_voice_notice"))).child(
            row().child(
                Button::new(t("redub.add_voice"))
                    .small()
                    .key("dub-record")
                    .on_press(super::record::start_new_voice)
                    .build(p),
            ),
        );
    }
    if r.reviewing {
        c = c.child(review_table(s, p));
    }
    c
}

fn translation_quality(r: &RedubState, p: Palette) -> El {
    let caption = if r.faster_translation { t("redub.tq_faster_caption") } else { t("redub.tq_better_caption") };
    let (options, helps) =
        ([t("redub.tq_better"), t("redub.tq_faster")], [t("redub.tq_better_help"), t("redub.tq_faster_help")]);
    row()
        .key("translation-quality")
        .w_full()
        .center_y()
        .justify_between()
        .gap(10.0)
        .child(
            col()
                .grow(1.0)
                .min_w(0.0)
                .gap(1.0)
                .child(text(t("redub.translation_quality")).font(ty::LABEL).color(p.text))
                .child(text(caption).font(ty::CAPTION).color(p.text_faint).wrap()),
        )
        .child(segmented_help(
            p,
            "translator-pick",
            &options.each_ref().map(String::as_str),
            &helps.each_ref().map(String::as_str),
            usize::from(r.faster_translation),
            |s, i| {
                if !s.redub.busy() && !s.redub.reviewing {
                    s.redub.faster_translation = i == 1;
                    s.redub.persist();
                }
            },
        ))
}

fn review_table(s: &AppState, p: Palette) -> El {
    let r = &s.redub;
    let total: f32 = r.kept_segments().map(|g| (g.end - g.start).max(0.0)).sum();
    let n = r.segments.len();
    let mut head = row().w_full().gap(10.0).center_y().child(text(t("redub.review")).font(ty::TITLE).color(p.text));
    if let Some(l) = r.lang_label() {
        head = head.child(badge(p, &l, Tone::Neutral));
    }
    head = head
        .child(el().grow(1.0))
        .child(
            text(tn("redub.review_lines", n as u64, &[("time", &fmt_time(total))]))
                .font(ty::CAPTION)
                .color(p.text_faint),
        )
        .child(subtitles_file_button(s, p));
    let cols = row()
        .w_full()
        .gap(10.0)
        .child(el().w(84.0))
        .child(text(t("redub.col_original")).font(ty::OVERLINE).color(p.text_faint).grow(1.0))
        .child(
            text(tf("redub.col_edit", &[("lang", &lang_name(r.transcript_lang.as_deref().unwrap_or(&r.to)))]))
                .font(ty::OVERLINE)
                .color(p.text_faint)
                .grow(1.0),
        )
        .child(el().w(32.0));
    let rows = r.segments.iter().enumerate().map(|(i, g)| segment_row(p, i, g, r.busy(), true, false));
    col()
        .key("review")
        .w_full()
        .gap(10.0)
        .child(head)
        .child(text(t("redub.review_hint")).font(ty::CAPTION).color(p.text_dim).wrap())
        .child(cols)
        .child(col().w_full().gap(8.0).children(rows))
        .child(
            row().child(
                Button::new(t("redub.discard_review"))
                    .ghost()
                    .small()
                    .key("review-discard")
                    .on_press(|s| {
                        if !s.redub.busy() {
                            s.redub.clear_text();
                        }
                    })
                    .build(p),
            ),
        )
}

fn respeak_block(s: &AppState, p: Palette) -> El {
    let r = &s.redub;
    let busy = r.busy();
    let to_name = lang_name(&r.to);
    let mut options =
        glass_card(p).key("respeak-options").w_full().padding(14.0).gap(12.0).opacity(if busy { 0.6 } else { 1.0 });
    let mut c = col().key("respeak-block").w_full().gap(12.0);
    if r.segments.is_empty() {
        options = options.child(transcription_choices(s, p, false));
        c = c.child(text(t("redub.respeak_intro")).font(ty::CAPTION).color(p.text_dim).wrap());
    } else {
        let pinned = matches!(r.job, Job::Transcribing(_)) || unspeakable_lang(s).is_some();
        let heard = heard_label(r);
        let summary = if translating(s) {
            tf("redub.heard_translated", &[("heard", &heard), ("lang", &to_name)])
        } else {
            tf("redub.heard_not_translated", &[("heard", &heard)])
        };
        options = options.gap(6.0).child(fold_row(
            p,
            "respeak-transcription-head",
            &t("redub.transcription"),
            &summary,
            r.fold == Some(Fold::Transcription),
            pinned || r.busy(),
            Fold::Transcription,
        ));
        if pinned {
            options = options.child(el().w_full().pb(6.0).child(transcription_choices(s, p, false)));
        }
        if respeak_lang(s).is_some_and(|l| speak::accent_applies(s, &l)) {
            options = options.child(accent_section(s, p, "respeak-accent"));
        }
        options = options.child(output_section(s, p, "respeak"));
    }
    c = c.child(options);
    if let Some(l) = unspeakable_lang(s) {
        c = c.child(kit::notice(&p, Tone::Warning, &tf("redub.respeak_foreign", &[("lang", &l)]))).child(
            row().child(
                Button::new(t("redub.use_dub"))
                    .small()
                    .key("respeak-use-dub")
                    .on_press(|s| set_mode(s, RedubMode::Dub))
                    .build(p),
            ),
        );
    }
    if !r.segments.is_empty() {
        c = c.child(transcript_list(s, p));
    }
    c
}

fn heard_label(r: &RedubState) -> String {
    r.transcript_lang.as_deref().filter(|l| !l.trim().is_empty()).map(lang_name).unwrap_or_else(|| from_label(&r.from))
}

fn subtitles_only_block(s: &AppState, p: Palette) -> El {
    let r = &s.redub;
    let mut options = glass_card(p).key("subtitles-options").w_full().padding(14.0).gap(12.0).opacity(if r.busy() {
        0.6
    } else {
        1.0
    });
    let mut c = col().key("subtitles-mode-block").w_full().gap(12.0);
    if r.segments.is_empty() {
        options = options.child(transcription_choices(s, p, false));
        c = c.child(text(t("redub.subtitles_intro")).font(ty::CAPTION).color(p.text_dim).wrap());
    } else {
        let pinned = matches!(r.job, Job::Transcribing(_));
        options = options.gap(6.0).child(fold_row(
            p,
            "subtitles-transcription-head",
            &t("redub.transcription"),
            &heard_label(r),
            r.fold == Some(Fold::Transcription),
            pinned || r.busy(),
            Fold::Transcription,
        ));
        if pinned {
            options = options.child(el().w_full().pb(6.0).child(transcription_choices(s, p, false)));
        }
        options = options.child(subtitle_position(s, p));
        options = options.children(photos::block(p, PHOTOS, &r.photos, source_duration(s), source_is_video(r)));
    }
    c = c.child(options);
    if !r.segments.is_empty() {
        c = c.child(transcript_list(s, p));
    }
    c
}

fn subtitle_position(s: &AppState, p: Palette) -> El {
    let r = &s.redub;
    let caption = if source_is_video(r) && !r.photos.on && r.photos.black {
        t("redub.pos_black")
    } else if r.photos.on {
        t("redub.pos_photos")
    } else if source_is_video(r) {
        t("redub.pos_video")
    } else {
        t("redub.pos_black")
    };
    let (at, helps) = ([t("redub.at_bottom"), t("redub.at_top")], [t("redub.at_bottom_help"), t("redub.at_top_help")]);
    row()
        .key("subtitles-position")
        .w_full()
        .center_y()
        .justify_between()
        .gap(10.0)
        .child(
            col()
                .grow(1.0)
                .min_w(0.0)
                .gap(1.0)
                .child(text(t("redub.subtitles_position")).font(ty::LABEL).color(p.text))
                .child(text(caption).font(ty::CAPTION).color(p.text_faint).wrap()),
        )
        .child(segmented_help(
            p,
            "subtitles-at",
            &at.each_ref().map(String::as_str),
            &helps.each_ref().map(String::as_str),
            usize::from(r.subtitles_top),
            |s, i| {
                if !s.redub.busy() {
                    s.redub.subtitles_top = i == 1;
                    s.redub.persist();
                }
            },
        ))
}

fn transcribe_row(s: &AppState, p: Palette) -> El {
    if let Job::Transcribing(run) = &s.redub.job {
        let pct = format!("{:.0}", run.pct);
        let (label, frac) = match run.stage.as_str() {
            "decode" => (t("redub.stage_decode"), None),
            "load_model" => (t("redub.stage_load_model"), None),
            "transcribe" => (tf("redub.stage_transcribe", &[("pct", &pct)]), Some((run.pct / 100.0).max(0.03))),
            _ => (t("redub.stage_starting"), None),
        };
        let elapsed = (s.shell.now - run.started).max(0.0) as f32;
        return row()
            .key("transcribing")
            .w_full()
            .gap(16.0)
            .center_y()
            .child(
                col()
                    .grow(1.0)
                    .min_w(0.0)
                    .gap(7.0)
                    .child(
                        row()
                            .w_full()
                            .center_y()
                            .justify_between()
                            .child(text(label).font(ty::LABEL).color(p.text))
                            .child(text(fmt_time(elapsed)).font(ty::NUM).color(p.text_dim)),
                    )
                    .child(progress_bar(p, frac)),
            )
            .child(
                Button::new(t("redub.cancel"))
                    .small()
                    .icon(&icons::STOP)
                    .key("cancel-transcribe")
                    .on_press(cancel)
                    .build(p),
            );
    }
    let block = transcribe_blocker(s);
    let again = !s.redub.segments.is_empty();
    let go = Button::new(if again { t("redub.transcribe_again") } else { t("redub.transcribe") })
        .small()
        .icon(&icons::WAVE)
        .key("transcribe")
        .disabled(block.is_some() || s.redub.busy());
    let go = if again { go } else { go.primary() }.on_press(start_transcribe).build(p);
    let hint = match &block {
        Some((b, warn)) => text(b.clone()).font(ty::CAPTION).color(if *warn { p.warn } else { p.text_faint }),
        None => text(if again { t("redub.transcribe_again_hint") } else { t("redub.transcribe_hint") })
            .font(ty::CAPTION)
            .color(p.text_faint),
    };
    row().key("transcribe-row").w_full().gap(14.0).center_y().child(go).child(hint.wrap().grow(1.0).min_w(0.0))
}

const SUBTITLES_FILE: &str = "redub-subtitles-file";

fn subtitles_file_button(s: &AppState, p: Palette) -> El {
    Button::new(t("redub.save_subtitles"))
        .small()
        .icon(&formats::DOWNLOAD)
        .key(SUBTITLES_FILE)
        .disabled(s.redub.file.is_none() || s.redub.kept_segments().next().is_none())
        .on_press(open_subtitles_file)
        .build(p)
}

fn open_subtitles_file(s: &mut AppState) {
    let Some(src) = s.redub.file.as_ref().map(|f| f.path.clone()) else { return };
    let menu =
        formats::Menu { anchor: SUBTITLES_FILE.into(), src, lines: Some(segments_in(&s.redub)), ..Default::default() };
    formats::toggle_menu(s, menu);
}

fn transcript_list(s: &AppState, p: Palette) -> El {
    let r = &s.redub;
    let total: f32 = r.kept_segments().map(|g| (g.end - g.start).max(0.0)).sum();
    let n = r.segments.len();
    let mut head = row().w_full().gap(10.0).center_y().child(text(t("redub.transcript")).font(ty::TITLE).color(p.text));
    if let Some(l) = r.lang_label() {
        head = head.child(badge(p, &l, Tone::Neutral));
    }
    head = head.child(el().grow(1.0));
    if r.mode == RedubMode::Subtitles && r.segments.iter().any(|g| g.heard.is_some()) {
        head = head.child(
            Button::new(t("redub.transcribed_times"))
                .small()
                .icon(&icons::REFRESH)
                .key("seg-times-reset")
                .disabled(r.busy())
                .on_press(reset_times)
                .build(p),
        );
    }
    head = head.child(
        text(tn("redub.segments_of_speech", n as u64, &[("time", &fmt_time(total))]))
            .font(ty::CAPTION)
            .color(p.text_faint),
    );
    head = head.child(subtitles_file_button(s, p));
    let busy = r.busy();
    let rows =
        r.segments.iter().enumerate().map(|(i, g)| segment_row(p, i, g, busy, false, r.mode == RedubMode::Subtitles));
    col().key("transcript").w_full().gap(10.0).child(head).child(col().w_full().gap(8.0).children(rows))
}

fn segment_row(p: Palette, i: usize, g: &Seg, busy: bool, with_source: bool, timed: bool) -> El {
    let key = g.key;
    let focused = g.edit.focused;
    let field = text_input(&g.edit, ty::BODY)
        .key(format!("seg-text-{key}"))
        .w_full()
        .color(p.text)
        .placeholder(t("redub.seg_placeholder"), p.text_faint)
        .caret(p.accent, p.accent.alpha(0.3))
        .on_edit(edit_access(move |s: &mut AppState| {
            let last = s.redub.segments.len().saturating_sub(1);
            &mut s.redub.segments[i.min(last)].edit
        }));
    let well_ = well(p)
        .key(format!("seg-well-{key}"))
        .grow(1.0)
        .min_w(0.0)
        .px(12.0)
        .py(8.0)
        .border(1.0, if focused { p.accent.alpha(0.8) } else { p.well_rim })
        .child(field);
    let stamp = if timed {
        let ok = typed_times(g).is_some();
        let field = |j: usize, help: &str| {
            let t = &g.times[j];
            well(p)
                .key(format!("seg-time-{j}-{key}"))
                .w(70.0)
                .px(8.0)
                .py(4.0)
                .border(1.0, if t.focused { p.accent.alpha(0.8) } else { p.well_rim })
                .help(help.to_owned())
                .child(
                    text_input(t, ty::NUM)
                        .key(format!("seg-time-in-{j}-{key}"))
                        .label(help.to_owned())
                        .single_line()
                        .w_full()
                        .color(if ok { p.text_dim } else { p.warn })
                        .caret(p.accent, p.accent.alpha(0.3))
                        .on_edit(edit_access(move |s: &mut AppState| {
                            let last = s.redub.segments.len().saturating_sub(1);
                            &mut s.redub.segments[i.min(last)].times[j]
                        })),
                )
        };
        row()
            .key(format!("seg-times-{key}"))
            .gap(4.0)
            .center_y()
            .child(field(0, &t("redub.seg_starts")))
            .child(icon_el(&icons::ARROW_RIGHT, 14.0, p.text_faint))
            .child(field(1, &t("redub.seg_ends")))
    } else {
        col()
            .w(84.0)
            .pt(8.0)
            .gap(1.0)
            .child(text(fmt_time(g.start)).font(ty::NUM).color(p.text_dim))
            .child(text(tf("redub.seg_to", &[("time", &fmt_time(g.end))])).font(ty::CAPTION).color(p.text_faint))
    };
    let del = icon_button(p, &format!("seg-del-{key}"), &icons::TRASH, &t("redub.seg_remove"), move |s| {
        remove_segment(s, key)
    })
    .opacity(if busy { 0.4 } else { 1.0 });
    let line = row().key(format!("seg-{key}")).w_full().gap(10.0);
    let mut line = if timed { line.center_y() } else { line.items_start() }.child(stamp);
    if with_source {
        let src = if g.source.is_empty() { t("redub.no_original") } else { g.source.clone() };
        line = line.child(
            col()
                .key(format!("seg-src-{key}"))
                .grow(1.0)
                .min_w(0.0)
                .px(12.0)
                .py(8.0)
                .radius(radius::CONTROL + 2.0)
                .continuous_corners()
                .fill(p.glass)
                .border(1.0, p.rim_top.alpha(p.rim_top.a * 0.5))
                .child(text(src).font(ty::BODY).color(p.text_dim).wrap()),
        );
    }
    line.child(well_).child(if timed { del } else { del.mt(4.0) })
}

fn open_reveal(p: Palette, id: u64, tag: &str, r: &Redub) -> (El, El) {
    let (a, b) = (r.video.as_deref().unwrap_or(&r.path).to_path_buf(), r.path.to_path_buf());
    let reveal = icon_button(p, &format!("reveal-{tag}{id}"), &icons::FOLDER, &t("redub.show_in_folder"), move |s| {
        if let Err(e) = speak::reveal_file(&a) {
            shell::toast(s, Tone::Danger, e);
        }
    });
    let open = icon_button(
        p,
        &format!("open-{tag}{id}"),
        &icons::OPEN,
        &if r.video.is_some() { t("redub.open_audio") } else { t("redub.open_file") },
        move |s| {
            if let Err(e) = speak::open_file(&b) {
                shell::toast(s, Tone::Danger, e);
            }
        },
    );
    (reveal, open)
}

fn ab_buttons(s: &AppState, p: Palette, r: &Redub, tag: &str) -> El {
    let id = r.id;
    let mk = |label: &str, key: String, path: Option<PathBuf>, lead: bool| -> El {
        let on = path.as_ref().is_some_and(|x| playbar::playing(s, x));
        let mut b = Button::new(label).small().grow().key(key).icon(if on { &icons::PAUSE } else { &icons::PLAY });
        if lead && !on {
            b = b.primary();
        }
        let (name, what) = (r.name.clone(), Said::key(if lead { "redub.what_result" } else { "redub.what_original" }));
        match path {
            Some(_) if lead => b.on_press(move |s| play_result(s, id)).build(p),
            Some(path) => b.on_press(move |s| toggle_play(s, &path, name.clone(), what.clone(), None)).build(p),
            None => b.disabled(true).build(p),
        }
    };
    row()
        .w_full()
        .gap(8.0)
        .child(mk(&t("redub.ab_original"), format!("ab-orig-{tag}{id}"), r.preview.clone(), false))
        .child(mk(&t("redub.ab_result"), format!("ab-res-{tag}{id}"), Some(r.play.clone()), true))
}

fn mode_past(r: &Redub) -> String {
    match r.mode {
        Some(RedubMode::Dub) => tf("redub.past_dub", &[("lang", &lang_name(r.to.as_deref().unwrap_or("en")))]),
        Some(RedubMode::Convert) => t("redub.past_convert"),
        Some(RedubMode::Respeak) => t("redub.past_respeak"),
        Some(RedubMode::Subtitles) => t("redub.past_subtitles"),
        None => t("redub.past_other"),
    }
}

/// [`mode_past`] at the start of a line.
fn mode_past_first(r: &Redub) -> String {
    match r.mode {
        Some(RedubMode::Dub) => tf("redub.past_dub_first", &[("lang", &lang_name(r.to.as_deref().unwrap_or("en")))]),
        Some(RedubMode::Convert) => t("redub.past_convert_first"),
        Some(RedubMode::Respeak) => t("redub.past_respeak_first"),
        Some(RedubMode::Subtitles) => t("redub.past_subtitles_first"),
        None => t("redub.past_other_first"),
    }
}

fn result_card(s: &AppState, p: Palette, r: &Redub) -> El {
    let why = licence::personal_only(s, Item::Result { personal: r.personal });
    let (reveal, open) = open_reveal(p, r.id, "main", r);
    let mut meta = vec![fmt_time(r.duration_s)];
    meta.extend(r.elapsed_s.map(|e| tf("redub.made_in", &[("secs", &format!("{e:.1}"))])));
    meta.push(mode_past(r));
    meta.extend(r.drift_s.map(|d| tf("redub.longer", &[("secs", &format!("{d:.1}"))])));
    let meta = meta.join(" · ");
    let head = row().w_full().gap(10.0).center_y().child(badge(p, &t("redub.done_badge"), Tone::Success)).child(
        col()
            .grow(1.0)
            .min_w(0.0)
            .gap(1.0)
            .child(text(tf("redub.ready_title", &[("name", &r.name)])).font(ty::LABEL).color(p.text).wrap_anywhere())
            .child(text(meta).font(ty::CAPTION).color(p.text_faint).wrap())
            .children(
                why.clone()
                    .map(|why| row().pt(3.0).child(licence::personal_note(p, format!("result-personal{}", r.id), why))),
            ),
    );
    glass_card(p)
        .key("result-card")
        .w_full()
        .padding(12.0)
        .gap(10.0)
        .child(
            head.child(formats::export_button(p, export_menu(r, format!("export-main{}", r.id)), false, why))
                .child(reveal)
                .children(r.video.is_none().then_some(open))
                .child(icon_button(p, "result-close", &icons::CLOSE, &t("redub.close_result"), |s| {
                    s.redub.result = None;
                })),
        )
        .child(ab_buttons(s, p, r, "main"))
}

fn stage_label(run: &Run, mode: RedubMode) -> (String, Option<f32>) {
    let frac = (run.pct > 0.0).then(|| (run.pct / 100.0).max(0.03));
    let pct = format!("{:.0}", run.pct);
    let pct: &[(&str, &dyn std::fmt::Display)] = &[("pct", &pct)];
    match run.stage.as_str() {
        "decode" => (t("redub.stage_decode"), None),
        "load_model" => (t("redub.stage_load_models"), None),
        "transcribe" => (tf("redub.stage_transcribe", pct), frac),
        "translate" => (t("redub.stage_translate"), frac),
        "save" => (t("redub.stage_save"), frac),
        "separate" => (tf("redub.stage_separate", pct), frac),
        "mix" => (t("redub.stage_mix"), frac),
        "mux" => (t("redub.stage_mux"), frac),
        "convert" => (tf("redub.stage_convert", pct), frac),
        "subtitles" => (t("redub.stage_subtitles"), frac),
        "encode" => (tf("redub.stage_encode", pct), frac),
        _ => match run.segment {
            Some((k, n)) => {
                let k = k.clamp(1, n.max(1));
                let by_part = (k.saturating_sub(1)) as f32 / n.max(1) as f32;
                (
                    tf("redub.stage_part", &[("part", &k), ("parts", &n)]),
                    Some(if run.pct > 0.0 { run.pct / 100.0 } else { by_part }.max(0.03)),
                )
            }
            None if run.pct > 0.0 => (
                if mode == RedubMode::Convert {
                    tf("redub.stage_convert", pct)
                } else {
                    tf("redub.stage_working", pct)
                },
                frac,
            ),
            None => (t("redub.stage_starting"), None),
        },
    }
}

fn action_bar(s: &AppState, p: Palette) -> El {
    if let Job::Rendering { run, mode, voice, .. } = &s.redub.job {
        let elapsed = (s.shell.now - run.started).max(0.0) as f32;
        let (label, frac) = stage_label(run, *mode);
        let sub = match mode {
            RedubMode::Subtitles => t("redub.bar_video"),
            RedubMode::Dub => tf("redub.bar_dub", &[("voice", voice)]),
            _ => tf("redub.bar_speak", &[("voice", voice)]),
        };
        return row()
            .key("bar-rendering")
            .w_full()
            .gap(20.0)
            .center_y()
            .child(
                col()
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
                    .child(text(sub).font(ty::CAPTION).color(p.text_faint).wrap()),
            )
            .child(
                Button::new(t("redub.cancel"))
                    .large()
                    .icon(&icons::STOP)
                    .key("cancel-render")
                    .on_press(cancel)
                    .build(p),
            );
    }
    let block = render_blocker(s);
    let working = s.redub.busy();
    let caption =
        |b: &(String, bool)| text(b.0.clone()).font(ty::CAPTION).color(if b.1 { p.warn } else { p.text_faint });
    let voice_line = match shell::active_voice(s) {
        _ if s.redub.mode == RedubMode::Subtitles => {
            col().gap(2.0).child(text(t("redub.subtitles_line")).font(ty::LABEL).color(p.text)).child(
                block
                    .as_ref()
                    .map_or_else(
                        || text(with_estimate(s, t("redub.ready_video"))).font(ty::CAPTION).color(p.text_faint),
                        caption,
                    )
                    .wrap(),
            )
        }
        Some(v) => col()
            .gap(2.0)
            .child(
                row()
                    .gap(8.0)
                    .center_y()
                    .child(
                        text(if s.redub.mode == RedubMode::Dub {
                            tf("redub.dubbing_as", &[("voice", &v.name)])
                        } else {
                            tf("redub.redubbing_as", &[("voice", &v.name)])
                        })
                        .font(ty::LABEL)
                        .color(p.text),
                    )
                    .child(badge(
                        p,
                        &if v.trained { t("voice.trained") } else { t("voice.zero_shot") },
                        if v.trained { Tone::Success } else { Tone::Accent },
                    )),
            )
            .child(
                match &block {
                    Some(b) => caption(b),
                    None if s.shell.preparing_voice() => {
                        text(t("redub.preparing_voice")).font(ty::CAPTION).color(p.text_dim)
                    }
                    None if s.redub.mode == RedubMode::Dub && !s.redub.reviewing => text(if s.redub.review_first {
                        tf("redub.ready_review", &[("lang", &lang_name(&s.redub.to))])
                    } else {
                        with_estimate(s, tf("redub.ready_dub", &[("lang", &lang_name(&s.redub.to))]))
                    })
                    .font(ty::CAPTION)
                    .color(p.text_faint),
                    None => text(with_estimate(s, t("redub.ready_render"))).font(ty::CAPTION).color(p.text_faint),
                }
                .wrap(),
            ),
        None => col()
            .gap(2.0)
            .child(text(t("redub.no_voice")).font(ty::LABEL).color(p.text))
            .child(text(t("redub.add_voice_first")).font(ty::CAPTION).color(p.warn).wrap()),
    };
    let label = match (s.redub.mode, s.redub.reviewing) {
        (RedubMode::Dub, false) => t("redub.go_dub"),
        (RedubMode::Dub, true) => t("redub.go_dub_it"),
        (RedubMode::Subtitles, _) => t("redub.go_video"),
        _ => t("redub.go_render"),
    };
    let go = Button::new(label)
        .primary()
        .large()
        .icon(&icons::SPARKLE)
        .key("render")
        .disabled(block.is_some() || working)
        .on_press(start_primary)
        .build(p);
    row().key("bar-idle").w_full().gap(20.0).center_y().child(col().grow(1.0).min_w(0.0).child(voice_line)).child(go)
}

/// The results made in the chosen mode; a result whose mode is unknown shows in every mode.
fn shown_results(s: &AppState) -> Vec<&Redub> {
    s.redub.history.iter().filter(|r| r.mode.is_none_or(|m| m == s.redub.mode)).collect()
}

pub fn converting(s: &AppState) -> bool {
    s.screen == Screen::Redub && s.redub.mode == RedubMode::Convert
}

/// Nothing of the Style panel applies.
pub fn no_style(s: &AppState) -> bool {
    s.screen == Screen::Redub
        && match s.redub.mode {
            RedubMode::Subtitles => true,
            RedubMode::Convert => !shell::active_voice(s).is_some_and(|v| v.trained),
            _ => false,
        }
}

fn results_panel(s: &AppState, p: Palette, own_scroll: bool) -> El {
    let h = shown_results(s);
    let more = super::history::has_older(s, trash::Kind::Redub);
    let head = speak::results_head(s, p, trash::Kind::Redub, h.len(), more, "redub-outfmt");
    let body = if h.is_empty() {
        let title = match s.redub.mode {
            RedubMode::Dub => t("redub.empty_dub"),
            RedubMode::Convert => t("redub.empty_convert"),
            RedubMode::Respeak => t("redub.empty_respeak"),
            RedubMode::Subtitles => t("redub.empty_subtitles"),
        };
        col().key("redubs-empty").w_full().grow(1.0).justify_center().child(empty_state(
            p,
            &ICON,
            &title,
            &t("redub.empty_hint"),
        ))
    } else {
        let list = col()
            .w_full()
            .gap(8.0)
            .children(h.into_iter().map(|r| history_row(s, p, r)))
            .children(more.then(|| super::history::older_button(s, p, trash::Kind::Redub)));
        if own_scroll {
            col()
                .key("redubs")
                .w_full()
                .grow(1.0)
                .min_h(0.0)
                .scroll(ScrollSpec { stick_bottom: false })
                .scroll_edge_fade(14.0)
                .child(list)
        } else {
            col().key("redubs").w_full().child(list)
        }
    };
    section_panel(p, &t("redub.results"))
        .key("results-panel")
        .w_full()
        .grow(1.0)
        .min_h(0.0)
        .gap(10.0)
        .child(head)
        .child(body)
}

fn history_row(s: &AppState, p: Palette, r: &Redub) -> El {
    let why = licence::personal_only(s, Item::Result { personal: r.personal });
    let (reveal, open) = open_reveal(p, r.id, "h", r);
    let title = r
        .video
        .as_ref()
        .and_then(|v| v.file_name())
        .map(|n| n.to_string_lossy().into_owned())
        .filter(|_| r.name.starts_with("redub_"))
        .unwrap_or_else(|| r.name.clone());
    let mut meta = format!("{} · {}", mode_past_first(r), fmt_time(r.duration_s));
    if let Some(e) = r.elapsed_s {
        meta = format!("{meta} · {e:.0} s");
    }
    if !r.voice.is_empty() {
        meta = format!("{meta} · {}", r.voice);
    }
    glass_card(p)
        .key(format!("redub{}", r.id))
        .w_full()
        .padding(10.0)
        .gap(8.0)
        .child(
            col()
                .w_full()
                .gap(1.0)
                .child(
                    row()
                        .w_full()
                        .gap(8.0)
                        .center_y()
                        .child(
                            text(title)
                                .key("redub-name")
                                .font(ty::LABEL)
                                .color(p.text)
                                .opacity(if why.is_some() { licence::GREYED } else { 1.0 })
                                .truncate()
                                .grow(1.0)
                                .min_w(0.0),
                        )
                        .children(r.video.is_some().then(|| badge(p, &t("redub.video_badge"), Tone::Accent))),
                )
                .child(text(meta).font(ty::CAPTION).color(p.text_faint).wrap())
                .children(
                    why.clone().map(|why| {
                        row().pt(3.0).child(licence::personal_note(p, format!("redub-personal{}", r.id), why))
                    }),
                ),
        )
        .child(ab_buttons(s, p, r, "h"))
        .child(if trash::confirming(s, trash::Kind::Redub, r.id) {
            trash::confirm_row(s, p, trash::Kind::Redub, r.id, &r.path, &r.play)
        } else {
            row()
                .w_full()
                .gap(8.0)
                .center_y()
                .child(formats::export_button(p, export_menu(r, format!("export-h{}", r.id)), true, why))
                .child(reveal)
                .child(open)
                .child(trash::button(p, trash::Kind::Redub, r.id))
        })
}

static ARROW: rune::Icon = rune::Icon {
    name: "arrow-right",
    view: 16.0,
    body: r#"<g fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8H13M9.5 4.5L13 8L9.5 11.5"/></g>"#,
};

pub static ICON: rune::Icon = rune::Icon {
    name: "redub",
    view: 16.0,
    body: concat!(
        r#"<g fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">"#,
        r#"<path d="M2.2 5.4Q3.8 2.8 5.4 5.4T8.6 5.4T11.8 5.4"/><path d="M10 3.2L12.4 5.4L10 7.6"/>"#,
        r#"<path d="M13.8 10.6Q12.2 8 10.6 10.6T7.4 10.6T4.2 10.6"/><path d="M6 8.4L3.6 10.6L6 12.8"/>"#,
        "</g>"
    ),
};

const SAMPLE_PATH: &str = "/tmp/interview-take-2.mp3";

fn demo(s: &mut AppState, trained: bool) {
    s.screen = Screen::Redub;
    s.formats.scene_ready();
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

fn demo_file(s: &mut AppState) {
    s.redub.file = Some(Source {
        path: SAMPLE_PATH.into(),
        name: "interview-take-2.mp3".into(),
        probe: Probe::Ready(RedubProbe {
            duration_s: 161.0,
            sample_rate: 44100,
            channels: 2,
            has_audio: true,
            has_video: Some(false),
            format: "mp3".into(),
            preview_path: Some("/tmp/interview-take-2-preview.wav".into()),
        }),
        prepared: true,
    });
}

fn demo_segments(s: &mut AppState) {
    let lines = [
        (0.0, 4.2, "Hello everyone, and welcome back to the show."),
        (4.6, 9.8, "Today we are going to talk about how voices are cloned from just a few minutes of speech."),
        (10.3, 15.1, "It sounds like magic, but it is mostly careful recording and a bit of patience."),
        (15.8, 19.0, "Let's get started."),
    ];
    s.redub.segments = lines
        .iter()
        .enumerate()
        .map(|(i, (a, b, t))| Seg {
            key: i as u64 + 1,
            start: *a,
            end: *b,
            source: String::new(),
            edit: TextEdit::new(*t),
            words: Vec::new(),
            times: stamps(*a, *b),
            heard: None,
        })
        .collect();
    s.redub.next_seg = lines.len() as u64;
    s.redub.transcript_lang = Some("en".into());
}

fn demo_history(s: &mut AppState) {
    let mk = |id, name: &str, mode, d, e| Redub {
        id,
        name: name.into(),
        voice: "My voice".into(),
        mode: Some(mode),
        path: format!("/tmp/redub{id}.wav").into(),
        play: format!("/tmp/redub{id}.wav").into(),
        preview: Some(format!("/tmp/orig{id}.wav").into()),
        duration_s: d,
        elapsed_s: Some(e),
        drift_s: None,
        to: None,
        video: None,
        created: 0.0,
        personal: true,
    };
    s.redub.history = vec![
        mk(2, "podcast-intro.wav", RedubMode::Respeak, 48.0, 31.0),
        mk(1, "interview-take-1.mp3", RedubMode::Convert, 161.0, 74.0),
    ];
    s.redub.next_id = 2;
}

fn scene_empty(s: &mut AppState) {
    demo(s, true);
}

fn scene_file(s: &mut AppState) {
    demo(s, true);
    demo_file(s);
}

fn scene_history(s: &mut AppState) {
    demo(s, true);
    let page = serde_json::json!({ "more": true, "results": [
        { "id": "redub_20261113_140210", "kind": "redub", "legacy": false, "name": "redub_20261113_140210.mp3", "created": 1_794_578_530.2,
          "path": "/data/outputs/redub_20261113_140210.mp3", "path_play": null, "video_path": "/data/outputs/redub_20261113_140210.mp4",
          "duration_s": 119.4, "elapsed_s": 88.0, "format": "mp3", "voice_id": "me", "voice_name": "My voice", "mode": "dub",
          "source_name": "game-tour.mp4", "language": "uk", "to": "en", "accent": "native-us" },
        { "id": "redub_20261113_120501", "kind": "redub", "legacy": false, "name": "redub_20261113_120501.wav", "created": 1_794_571_501.0,
          "path": "/data/outputs/redub_20261113_120501.wav", "path_play": "/data/outputs/redub_20261113_120501.wav", "video_path": null,
          "duration_s": 161.0, "elapsed_s": 70.2, "format": "wav", "voice_id": "me", "voice_name": "My voice", "mode": "convert",
          "source_name": "interview-take-1.mp3" },
        { "id": "redub_20261113_013139", "kind": "redub", "legacy": true, "name": "redub_20261113_013139.mp3", "created": 1_794_533_499.0,
          "path": "/data/outputs/redub_20261113_013139.mp3", "path_play": null, "video_path": "/data/outputs/redub_20261113_013139.mp4",
          "duration_s": 119.403, "elapsed_s": null, "format": "mp3" },
        { "id": "redub_20261112_194055", "kind": "redub", "legacy": true, "name": "redub_20261112_194055.mp3", "created": 1_794_512_455.0,
          "path": "/data/outputs/redub_20261112_194055.mp3", "path_play": null, "video_path": null,
          "duration_s": 29.274, "elapsed_s": null, "format": "mp3" }
    ]});
    let page: protocol::OutputsPage = serde_json::from_value(page).expect("scene page");
    super::history::scene_page(s, trash::Kind::Redub, page.results, page.more);
}

fn scene_transcribing(s: &mut AppState) {
    demo(s, true);
    demo_file(s);
    s.redub.mode = RedubMode::Respeak;
    let mut run = Run::new(1, -14.0);
    run.job = Some("job1".into());
    run.stage = "transcribe".into();
    run.pct = 42.0;
    s.redub.job = Job::Transcribing(run);
}

fn scene_transcript(s: &mut AppState) {
    demo(s, true);
    demo_file(s);
    s.redub.mode = RedubMode::Respeak;
    demo_segments(s);
    s.redub.segments[1].edit =
        TextEdit::new("Today we are going to talk about how a voice is cloned from only a few minutes of speech.");
    demo_history(s);
}

fn scene_rendering(s: &mut AppState) {
    demo(s, true);
    demo_file(s);
    s.redub.mode = RedubMode::Respeak;
    demo_segments(s);
    let mut run = Run::new(2, -52.0);
    run.job = Some("job2".into());
    run.stage = "speak".into();
    run.segment = Some((3, 4));
    run.pct = 58.0;
    s.redub.job = Job::Rendering {
        run,
        mode: RedubMode::Respeak,
        source: "interview-take-2.mp3".into(),
        voice: "My voice".into(),
    };
    demo_history(s);
}

fn scene_done(s: &mut AppState) {
    demo(s, true);
    demo_file(s);
    s.redub.mode = RedubMode::Convert;
    demo_history(s);
    s.redub.history.insert(
        0,
        Redub {
            id: 3,
            name: "interview-take-2.mp3".into(),
            voice: "My voice".into(),
            mode: Some(RedubMode::Convert),
            path: "/tmp/redub3.wav".into(),
            play: "/tmp/redub3.wav".into(),
            preview: Some("/tmp/interview-take-2-preview.wav".into()),
            duration_s: 161.0,
            elapsed_s: Some(68.4),
            drift_s: None,
            to: None,
            video: None,
            created: 0.0,
            personal: true,
        },
    );
    s.redub.next_id = 3;
    s.redub.result = Some(3);
}

fn scene_convert_untrained(s: &mut AppState) {
    demo(s, false);
    demo_file(s);
    s.redub.mode = RedubMode::Convert;
}

fn scene_convert_untrained_missing(s: &mut AppState) {
    scene_convert_untrained(s);
    s.shell.components = Some(["speech", "omnivoice", "training", "translation"].map(String::from).to_vec());
}

fn scene_installing(s: &mut AppState) {
    demo(s, false);
    demo_file(s);
    s.redub.mode = RedubMode::Respeak;
    super::setuprun::demo_adding(s);
}

fn scene_training_busy(s: &mut AppState) {
    demo(s, true);
    demo_file(s);
    s.redub.mode = RedubMode::Respeak;
    s.train.phase = super::train::Phase::Running;
    s.train.pct = 37.0;
}

fn scene_drop_hover(s: &mut AppState) {
    demo(s, true);
    s.formats.over = true;
}

fn scene_export_menu(s: &mut AppState) {
    scene_done(s);
    s.formats.menu = Some(formats::Menu {
        anchor: "export-main3".into(),
        src: "/tmp/redub3.wav".into(),
        audio: "/tmp/redub3.wav".into(),
        duration_s: 161.0,
        ..Default::default()
    });
    s.formats.format = "mp3".into();
}

fn scene_export_video(s: &mut AppState) {
    scene_export_menu(s);
    formats::scene_video(s);
}

fn scene_output_menu(s: &mut AppState) {
    scene_done(s);
    s.formats.scene_ready();
    for r in &mut s.redub.history {
        r.path = r.path.with_extension("flac");
    }
    s.formats.output = "flac".into();
    s.formats.output_menu = Some("redub-outfmt".into());
}

const DUB_LINES: [(f32, f32, &str, &str); 4] = [
    (0.0, 4.2, "Привіт усім, і ласкаво просимо назад на шоу.", "Hello everyone, and welcome back to the show."),
    (
        4.6,
        9.8,
        "Сьогодні ми поговоримо про те, як клонують голос лише з кількох хвилин мовлення.",
        "Today we will talk about how a voice is cloned from just a few minutes of speech.",
    ),
    (
        10.3,
        15.1,
        "Це звучить як магія, але насправді це уважний запис і трохи терпіння.",
        "It sounds like magic, but it is really careful recording and a bit of patience.",
    ),
    (15.8, 19.0, "Почнімо.", "Let's begin."),
];

fn demo_dub_file(s: &mut AppState) {
    demo(s, true);
    demo_file(s);
    s.redub.mode = RedubMode::Dub;
    s.redub.from = "uk".into();
}

fn scene_dub_ready(s: &mut AppState) {
    demo_dub_file(s);
    demo_history(s);
}

fn scene_model_menu(s: &mut AppState) {
    scene_dub_ready(s);
    speak::demo_models(s);
    s.speak.model = "voxcpm".into();
    s.speak.model_menu = true;
}

fn demo_video(s: &mut AppState) {
    if let Some(f) = s.redub.file.as_mut() {
        f.path = "/tmp/game-tour.mp4".into();
        f.name = "game-tour.mp4".into();
        if let Probe::Ready(p) = &mut f.probe {
            p.has_video = Some(true);
            p.format = "mp4".into();
        }
    }
}

fn scene_dub_timing_video(s: &mut AppState) {
    scene_dub_ready(s);
    demo_video(s);
    s.redub.fold = Some(Fold::Output);
}

fn scene_dub_timing_video_off(s: &mut AppState) {
    scene_dub_timing_video(s);
    s.redub.video_out = false;
    s.redub.keep_timing = [None, Some(false)];
}

fn scene_dub_subtitles(s: &mut AppState) {
    scene_dub_timing_video(s);
    s.redub.subtitles = true;
    s.redub.subtitles_top = true;
}

fn scene_dub_video_voice_only(s: &mut AppState) {
    scene_dub_timing_video(s);
    s.redub.keep_bg = false;
}

fn scene_convert_video(s: &mut AppState) {
    demo(s, true);
    demo_file(s);
    demo_video(s);
    s.redub.mode = RedubMode::Convert;
    demo_history(s);
}

fn scene_respeak_video_audio(s: &mut AppState) {
    scene_transcript(s);
    demo_video(s);
    s.redub.video_out = false;
    s.redub.fold = Some(Fold::Output);
}

fn scene_dub_separating(s: &mut AppState) {
    demo_dub_file(s);
    demo_video(s);
    let mut run = Run::new(3, -18.0);
    run.job = Some("job3".into());
    run.stage = "separate".into();
    run.pct = 36.0;
    s.redub.job =
        Job::Rendering { run, mode: RedubMode::Dub, source: "game-tour.mp4".into(), voice: "My voice".into() };
    demo_history(s);
}

fn scene_dub_done_video(s: &mut AppState) {
    demo_dub_file(s);
    demo_video(s);
    demo_history(s);
    s.redub.history.insert(
        0,
        Redub {
            id: 3,
            name: "game-tour.mp4".into(),
            voice: "My voice".into(),
            mode: Some(RedubMode::Dub),
            path: "/tmp/redub3.mp3".into(),
            play: "/tmp/redub3.wav".into(),
            preview: Some("/tmp/game-tour-preview.wav".into()),
            duration_s: 119.4,
            elapsed_s: Some(96.0),
            drift_s: None,
            to: Some("en".into()),
            video: Some("/tmp/redub3.mp4".into()),
            created: 0.0,
            personal: true,
        },
    );
    s.redub.next_id = 3;
    s.redub.result = Some(3);
}

fn scene_respeak_timing_keep(s: &mut AppState) {
    scene_transcript(s);
    s.redub.keep_timing = [Some(true), None];
    s.redub.fold = Some(Fold::Output);
}

fn scene_dub_translator(s: &mut AppState) {
    scene_dub_ready(s);
    s.shell.translators = vec![TRANSLATOR_BETTER.into(), TRANSLATOR_FASTER.into()];
}

fn scene_dub_translator_faster(s: &mut AppState) {
    scene_dub_translator(s);
    s.redub.faster_translation = true;
}

fn scene_dub_running(s: &mut AppState) {
    demo_dub_file(s);
    let mut run = Run::new(3, -21.0);
    run.job = Some("job3".into());
    run.stage = "translate".into();
    run.pct = 34.0;
    s.redub.job =
        Job::Rendering { run, mode: RedubMode::Dub, source: "interview-take-2.mp3".into(), voice: "My voice".into() };
    demo_history(s);
}

fn scene_dub_review(s: &mut AppState) {
    demo_dub_file(s);
    s.redub.review_first = true;
    s.redub.segments = DUB_LINES
        .iter()
        .enumerate()
        .map(|(i, (a, b, src, en))| Seg {
            key: i as u64 + 1,
            start: *a,
            end: *b,
            source: (*src).into(),
            edit: TextEdit::new(*en),
            words: Vec::new(),
            times: stamps(*a, *b),
            heard: None,
        })
        .collect();
    s.redub.next_seg = DUB_LINES.len() as u64;
    s.redub.reviewing = true;
    s.redub.transcript_lang = Some("en".into());
    s.redub.transcript_from = Some("uk".into());
    s.redub.transcript_translated = true;
    demo_history(s);
}

fn scene_dub_done(s: &mut AppState) {
    demo_dub_file(s);
    demo_history(s);
    s.redub.history.insert(
        0,
        Redub {
            id: 3,
            name: "interview-take-2.mp3".into(),
            voice: "My voice".into(),
            mode: Some(RedubMode::Dub),
            path: "/tmp/redub3.wav".into(),
            play: "/tmp/redub3.wav".into(),
            preview: Some("/tmp/interview-take-2-preview.wav".into()),
            duration_s: 163.2,
            elapsed_s: Some(92.0),
            drift_s: Some(2.2),
            to: Some("en".into()),
            video: None,
            created: 0.0,
            personal: true,
        },
    );
    s.redub.next_id = 3;
    s.redub.result = Some(3);
}

fn scene_dub_to_uk(s: &mut AppState) {
    demo(s, true);
    demo_file(s);
    s.redub.mode = RedubMode::Dub;
    s.redub.from = "en".into();
    s.redub.to = "uk".into();
    demo_history(s);
    s.redub.history.insert(
        0,
        Redub {
            id: 3,
            name: "podcast-intro.wav".into(),
            voice: "My voice".into(),
            mode: Some(RedubMode::Dub),
            path: "/tmp/redub3.wav".into(),
            play: "/tmp/redub3.wav".into(),
            preview: Some("/tmp/orig3.wav".into()),
            duration_s: 49.5,
            elapsed_s: Some(41.0),
            drift_s: None,
            to: Some("uk".into()),
            video: None,
            created: 0.0,
            personal: true,
        },
    );
    s.redub.next_id = 3;
}

fn scene_dub_to_uk_picker(s: &mut AppState) {
    scene_dub_to_uk(s);
    s.langpick.open = Some((lang::Target::RedubTo, "dub-to".into()));
}

fn scene_dub_review_uk(s: &mut AppState) {
    demo_dub_file(s);
    s.redub.from = "en".into();
    s.redub.to = "uk".into();
    s.redub.review_first = true;
    s.redub.segments = DUB_LINES
        .iter()
        .enumerate()
        .map(|(i, (a, b, uk, en))| Seg {
            key: i as u64 + 1,
            start: *a,
            end: *b,
            source: (*en).into(),
            edit: TextEdit::new(*uk),
            words: Vec::new(),
            times: stamps(*a, *b),
            heard: None,
        })
        .collect();
    s.redub.next_seg = DUB_LINES.len() as u64;
    s.redub.reviewing = true;
    s.redub.transcript_lang = Some("uk".into());
    s.redub.transcript_from = Some("en".into());
    s.redub.transcript_translated = true;
}

fn scene_dub_accent(s: &mut AppState) {
    demo_dub_file(s);
    for v in &mut s.shell.voices {
        v.language = "uk".into();
    }
    demo_history(s);
    s.redub.fold = Some(Fold::Accent);
}

fn scene_dub_accent_zero_shot(s: &mut AppState) {
    scene_dub_accent_untrained(s);
    s.shell.zero_shot_vc = true;
    s.redub.fold = Some(Fold::Accent);
}

fn scene_dub_accent_untrained(s: &mut AppState) {
    demo(s, false);
    demo_file(s);
    s.redub.mode = RedubMode::Dub;
    s.redub.from = "uk".into();
    for v in &mut s.shell.voices {
        v.language = "uk".into();
    }
}

fn scene_respeak_transcription(s: &mut AppState) {
    scene_transcript(s);
    s.redub.fold = Some(Fold::Transcription);
}

fn scene_respeak_no_translation(s: &mut AppState) {
    scene_respeak_transcription(s);
    s.shell.components = Some(vec!["speech".into(), "chatterbox".into()]);
    s.redub.translate = true;
}

fn scene_respeak_foreign(s: &mut AppState) {
    scene_transcript(s);
    s.redub.transcript_lang = Some("he".into());
    for (g, (_, _, src, _)) in s.redub.segments.iter_mut().zip(DUB_LINES.iter()) {
        g.edit = TextEdit::new(*src);
    }
}

fn scene_dub_accent_foreign_ref(s: &mut AppState) {
    demo(s, false);
    demo_file(s);
    s.redub.mode = RedubMode::Dub;
    s.redub.from = "uk".into();
    s.shell.voices[0].reference_language = Some("uk".into());
}

fn scene_respeak_accent(s: &mut AppState) {
    scene_transcript(s);
    s.shell.voices[0].reference_language = Some("uk".into());
    s.redub.fold = Some(Fold::Accent);
}

fn scene_respeak_accent_untrained(s: &mut AppState) {
    scene_respeak_accent(s);
    s.shell.voices[0].trained = false;
    s.shell.voices[0].trained_epochs = 0;
}

fn scene_respeak_accent_zero_shot(s: &mut AppState) {
    scene_respeak_accent_untrained(s);
    s.shell.zero_shot_vc = true;
}

fn scene_subtitles_transcript(s: &mut AppState) {
    scene_transcript(s);
    demo_video(s);
    s.redub.mode = RedubMode::Subtitles;
}

fn scene_subtitles_file(s: &mut AppState) {
    scene_subtitles_transcript(s);
    open_subtitles_file(s);
}

fn scene_subtitles_photos(s: &mut AppState) {
    scene_transcript(s);
    s.redub.mode = RedubMode::Subtitles;
    let photos = ["/tmp/photos/studio-desk.jpg", "/tmp/photos/microphone.png", "/tmp/photos/city-at-dusk.webp"];
    s.redub.photos.on = true;
    s.redub.photos.add(photos.map(PathBuf::from).to_vec(), 161.0);
    s.redub.photos.list[1].start = TextEdit::new("0:30");
}

fn scene_subtitles_done(s: &mut AppState) {
    scene_subtitles_transcript(s);
    s.redub.history.insert(
        0,
        Redub {
            id: 3,
            name: "game-tour.mp4".into(),
            voice: String::new(),
            mode: Some(RedubMode::Subtitles),
            path: "/tmp/redub3.wav".into(),
            play: "/tmp/redub3.wav".into(),
            preview: Some("/tmp/game-tour-preview.wav".into()),
            duration_s: 119.4,
            elapsed_s: Some(38.0),
            drift_s: None,
            to: None,
            video: Some("/tmp/redub3.mp4".into()),
            created: 0.0,
            personal: true,
        },
    );
    s.redub.next_id = 3;
    s.redub.result = Some(3);
}

fn scene_trash_confirm(s: &mut AppState) {
    scene_file(s);
    s.redub.mode = RedubMode::Respeak;
    demo_history(s);
    trash::scene_confirm(s, trash::Kind::Redub, 2);
    playbar::scene_now(
        s,
        "/tmp/redub1.wav",
        "interview-take-1.mp3",
        "Redub · result",
        playbar::Source::Redub,
        playbar::Status::Paused,
        97.0,
        161.0,
    );
}

pub fn scenes() -> &'static [super::Scene] {
    &[
        ("redub_trash_confirm", scene_trash_confirm),
        ("redub_dub_accent_foreign_ref", scene_dub_accent_foreign_ref),
        ("redub_respeak_accent", scene_respeak_accent),
        ("redub_respeak_accent_untrained", scene_respeak_accent_untrained),
        ("redub_respeak_accent_zero_shot", scene_respeak_accent_zero_shot),
        ("redub_dub_ready", scene_dub_ready),
        ("redub_dub_timing_video", scene_dub_timing_video),
        ("redub_dub_timing_video_off", scene_dub_timing_video_off),
        ("redub_dub_video_voice_only", scene_dub_video_voice_only),
        ("redub_dub_subtitles", scene_dub_subtitles),
        ("redub_convert_video", scene_convert_video),
        ("redub_respeak_video_audio", scene_respeak_video_audio),
        ("redub_dub_separating", scene_dub_separating),
        ("redub_dub_done_video", scene_dub_done_video),
        ("redub_respeak_timing_keep", scene_respeak_timing_keep),
        ("redub_dub_accent", scene_dub_accent),
        ("redub_dub_accent_untrained", scene_dub_accent_untrained),
        ("redub_dub_accent_zero_shot", scene_dub_accent_zero_shot),
        ("redub_dub_translator", scene_dub_translator),
        ("redub_dub_translator_faster", scene_dub_translator_faster),
        ("redub_dub_to_uk", scene_dub_to_uk),
        ("redub_dub_to_uk_picker", scene_dub_to_uk_picker),
        ("redub_dub_review_uk", scene_dub_review_uk),
        ("redub_dub_running", scene_dub_running),
        ("redub_dub_review", scene_dub_review),
        ("redub_dub_done", scene_dub_done),
        ("redub_respeak_foreign", scene_respeak_foreign),
        ("redub_respeak_transcription", scene_respeak_transcription),
        ("redub_model_menu", scene_model_menu),
        ("redub_respeak_no_translation", scene_respeak_no_translation),
        ("redub_empty", scene_empty),
        ("redub_drop_hover", scene_drop_hover),
        ("redub_file", scene_file),
        ("redub_history", scene_history),
        ("redub_transcribing", scene_transcribing),
        ("redub_transcript", scene_transcript),
        ("redub_rendering", scene_rendering),
        ("redub_done", scene_done),
        ("redub_convert_untrained", scene_convert_untrained),
        ("redub_convert_untrained_missing", scene_convert_untrained_missing),
        ("redub_installing", scene_installing),
        ("redub_training_busy", scene_training_busy),
        ("redub_export_menu", scene_export_menu),
        ("redub_export_video", scene_export_video),
        ("redub_output_menu", scene_output_menu),
        ("redub_subtitles_transcript", scene_subtitles_transcript),
        ("redub_subtitles_done", scene_subtitles_done),
        ("redub_subtitles_photos", scene_subtitles_photos),
        ("redub_subtitles_file", scene_subtitles_file),
    ]
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[shell::Asked {
    what: "an edit",
    ask: |s| s.redub.job = Job::Transcribing(Run::new(7, 0.0)),
    asks: |s| s.redub.busy(),
    waits: Some("modules.busy_redub"),
}];

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn each_mode_keeps_its_own_transcript() {
        let mut s = AppState::default();
        s.redub.mode = RedubMode::Subtitles;
        s.redub.segments = segs_from(vec![SavedSeg { text: "mine".into(), end: 1.0, ..Default::default() }], &mut 0);
        s.redub.transcript_lang = Some("zh".into());
        set_mode(&mut s, RedubMode::Respeak);
        assert!(s.redub.segments.is_empty() && s.redub.transcript_lang.is_none());
        set_mode(&mut s, RedubMode::Dub);
        set_mode(&mut s, RedubMode::Subtitles);
        assert_eq!(s.redub.segments[0].edit.text, "mine");
        assert_eq!(s.redub.transcript_lang.as_deref(), Some("zh"));
        assert!(s.redub.others.is_empty());
    }

    #[test]
    fn a_session_comes_back_with_its_file_transcript_and_photos() {
        let dir = std::env::temp_dir().join(format!("mimvox-redub-session-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let (clip, photo) = (dir.join("clip.mp4"), dir.join("a.jpg"));
        std::fs::write(&clip, b"x").unwrap();
        std::fs::write(&photo, b"x").unwrap();
        let mut r = RedubState {
            file: Some(Source { path: clip.clone(), name: "clip.mp4".into(), probe: Probe::Pending, prepared: false }),
            transcript_lang: Some("uk".into()),
            ..Default::default()
        };
        r.segments = vec![Seg {
            key: 1,
            start: 0.5,
            end: 2.0,
            source: String::new(),
            edit: TextEdit::new("edited words"),
            words: vec![(0.5, 1.0, "edited".into())],
            times: stamps(0.5, 2.0),
            heard: None,
        }];
        r.photos.restore(true, vec![(photo.clone(), "0:12".into())]);
        let other = segs_from(vec![SavedSeg { text: "other".into(), end: 1.0, ..Default::default() }], &mut r.next_seg);
        r.others.push((RedubMode::Subtitles, ModeText { segments: other, ..Default::default() }));
        let text = serde_json::to_string(&session(&r).unwrap()).unwrap();

        let mut back = RedubState::default();
        assert!(restore_session(&mut back, serde_json::from_str(&text).unwrap()));
        assert_eq!(back.file.as_ref().map(|f| f.path.clone()), Some(clip.clone()));
        assert_eq!(back.segments[0].edit.text, "edited words");
        assert_eq!(back.segments[0].words, r.segments[0].words);
        assert_eq!(back.transcript_lang.as_deref(), Some("uk"));
        assert!(back.photos.on && back.photos.list[0].start.text == "0:12");
        assert_eq!(back.others[0].0, RedubMode::Subtitles);
        assert_eq!(back.others[0].1.segments[0].edit.text, "other");
        assert_eq!(
            fingerprint(&back),
            fingerprint(&{
                let mut again = RedubState::default();
                restore_session(&mut again, serde_json::from_str(&text).unwrap());
                again
            })
        );

        std::fs::remove_file(&clip).unwrap();
        assert!(!restore_session(&mut RedubState::default(), serde_json::from_str(&text).unwrap()));
        let _ = std::fs::remove_dir_all(&dir);
    }

    fn sent(r: &RedubState) -> serde_json::Value {
        let segs = [RedubSegmentIn { start: 0.0, end: 1.0, text: "Привіт.".into(), words: Vec::new() }];
        let lang = TextLanguage::Spoken("uk".into());
        let (_, params) = protocol::redub_render(
            "v1",
            Path::new("/tmp/a.mp4"),
            RedubMode::Respeak,
            Some(&segs),
            &lang,
            1.0,
            0.8,
            protocol::Quality::default(),
            1.0,
            "wav",
            None,
            RedubTiming::Keep,
            output(r),
        );
        params
    }

    #[test]
    fn subtitles_go_with_a_spoken_video_only() {
        let mut r = RedubState { mode: RedubMode::Respeak, subtitles: true, subtitles_top: true, ..Default::default() };
        let p = sent(&r);
        assert_eq!((p["subtitles"].as_bool(), p["subtitle_position"].as_str()), (Some(true), Some("top")));
        r.subtitles_top = false;
        assert_eq!(sent(&r)["subtitle_position"], "bottom");
        r.video_out = false;
        assert!(sent(&r).get("subtitles").is_none());
        r.video_out = true;
        r.mode = RedubMode::Convert;
        assert_eq!(output(&r).subtitles, None);
        r.mode = RedubMode::Dub;
        r.subtitles = false;
        assert_eq!(output(&r).subtitles, None);
    }

    #[test]
    fn results_follow_the_chosen_mode() {
        let mut s = AppState::default();
        demo_history(&mut s);
        s.redub.history.push(Redub { id: 7, mode: Some(RedubMode::Subtitles), ..s.redub.history[0].clone() });
        s.redub.history.push(Redub { id: 9, mode: None, ..s.redub.history[0].clone() });
        let ids = |s: &AppState| shown_results(s).iter().map(|r| r.id).collect::<Vec<_>>();
        s.redub.mode = RedubMode::Convert;
        assert_eq!(ids(&s), [1, 9]);
        s.redub.mode = RedubMode::Respeak;
        assert_eq!(ids(&s), [2, 9]);
        s.redub.mode = RedubMode::Subtitles;
        assert_eq!(ids(&s), [7, 9]);
        s.redub.mode = RedubMode::Dub;
        assert_eq!(ids(&s), [9]);
    }

    #[test]
    fn subtitles_only_sends_the_edited_lines_and_the_position() {
        let mut s = AppState::default();
        scene_subtitles_transcript(&mut s);
        s.redub.segments[2].edit = TextEdit::new("  ");
        s.redub.subtitles_top = true;
        let (method, p) = subtitles_request(&s, Path::new("/tmp/game-tour.mp4")).unwrap();
        assert_eq!(method, "redub.render");
        assert_eq!((p["mode"].as_str(), p["subtitle_position"].as_str()), (Some("subtitles"), Some("top")));
        assert_eq!((p["path"].as_str(), p["language"].as_str()), (Some("/tmp/game-tour.mp4"), Some("en")));
        assert_eq!(p["output_format"], "wav");
        assert!(p.get("voice_id").is_none());
        let texts: Vec<_> = p["segments"].as_array().unwrap().iter().map(|g| g["text"].as_str().unwrap()).collect();
        assert_eq!(
            texts,
            [
                "Hello everyone, and welcome back to the show.",
                "Today we are going to talk about how a voice is cloned from only a few minutes of speech.",
                "Let's get started.",
            ]
        );
        s.redub.subtitles_top = false;
        assert_eq!(subtitles_request(&s, Path::new("/tmp/a.wav")).unwrap().1["subtitle_position"], "bottom");
        assert!(p.get("images").is_none());
    }

    #[test]
    fn a_transcript_saves_its_kept_lines_as_subtitles() {
        let mut s = AppState::default();
        scene_subtitles_transcript(&mut s);
        s.redub.segments[2].edit = TextEdit::new("  ");
        open_subtitles_file(&mut s);
        let m = s.formats.menu.clone().unwrap();
        assert_eq!((m.anchor.as_str(), m.src.clone()), (SUBTITLES_FILE, s.redub.file.as_ref().unwrap().path.clone()));
        let texts: Vec<_> = m.lines.unwrap().into_iter().map(|g| g.text).collect();
        assert_eq!(texts, segments_in(&s.redub).into_iter().map(|g| g.text).collect::<Vec<_>>());
        assert_eq!(texts.len(), 3);
        open_subtitles_file(&mut s);
        assert!(s.formats.menu.is_none());
    }

    #[test]
    fn subtitles_send_the_photos_over_a_sound_or_a_video() {
        let mut s = AppState::default();
        scene_subtitles_photos(&mut s);
        let images = |s: &AppState| subtitles_request(s, Path::new("/tmp/talk.mp3")).map(|(_, p)| p["images"].clone());
        assert_eq!(
            images(&s).unwrap(),
            json!([
                {"path": "/tmp/photos/studio-desk.jpg", "start": 0.0},
                {"path": "/tmp/photos/microphone.png", "start": 30.0},
                {"path": "/tmp/photos/city-at-dusk.webp", "start": 107.0},
            ])
        );
        s.redub.photos.list[1].start = TextEdit::new("2:00");
        assert!(images(&s).unwrap_err().contains("after the photo above"));
        s.redub.photos.list[1].start = TextEdit::new("0:54");
        let even = json!([
            {"path": "/tmp/photos/studio-desk.jpg"},
            {"path": "/tmp/photos/microphone.png"},
            {"path": "/tmp/photos/city-at-dusk.webp"},
        ]);
        assert_eq!(images(&s).unwrap(), even);
        let id = s.redub.photos.list[0].id;
        s.redub.photos.remove(id, source_duration(&s));
        let starts: Vec<_> = s.redub.photos.list.iter().map(|p| p.start.text.clone()).collect();
        assert_eq!(starts, ["0:00", "1:21"]);
        s.redub.photos.on = false;
        assert_eq!(images(&s).unwrap(), serde_json::Value::Null);
        s.redub.photos.on = true;
        demo_video(&mut s);
        let over_video = json!([{"path": "/tmp/photos/microphone.png"}, {"path": "/tmp/photos/city-at-dusk.webp"}]);
        assert_eq!(images(&s).unwrap(), over_video);
        clear_file(&mut s);
        assert!(s.redub.photos.list.is_empty() && !s.redub.photos.on);
    }

    #[test]
    fn an_untrained_voice_converts_when_the_zero_shot_converter_is_there() {
        let mut s = AppState::default();
        scene_convert_untrained(&mut s);
        assert_eq!(render_blocker(&s), None);
        scene_convert_untrained_missing(&mut s);
        assert_eq!(render_blocker(&s), Some((t("redub.convert_needs_accent"), true)));
        s.shell.voices[0].trained = true;
        assert_eq!(render_blocker(&s), None);
    }

    #[test]
    fn subtitles_only_needs_no_voice() {
        let mut s = AppState::default();
        scene_subtitles_transcript(&mut s);
        s.shell.voices.clear();
        s.shell.active_voice = None;
        assert_eq!(render_blocker(&s), None);
        s.redub.segments.clear();
        assert_eq!(render_blocker(&s), Some((t("redub.transcribe_first"), false)));
        assert!(!wants_separation(&s.redub));
    }

    #[test]
    fn every_mode_round_trips() {
        for m in [RedubMode::Dub, RedubMode::Convert, RedubMode::Respeak, RedubMode::Subtitles] {
            assert_eq!(mode_from_key(mode_key(m)), Some(m));
            assert_eq!(serde_json::from_value::<RedubMode>(serde_json::to_value(m).unwrap()).unwrap(), m);
        }
        let e: protocol::OutputEntry = serde_json::from_value(json!({
            "id": "redub_1", "kind": "redub", "path": "/o/redub_1.wav", "video_path": "/o/redub_1.mp4",
            "mode": "subtitles", "source_name": "talk.mp4"
        }))
        .unwrap();
        let r = Redub::from_entry(1, e);
        assert_eq!(
            (r.mode, mode_past(&r), r.name.as_str()),
            (Some(RedubMode::Subtitles), t("redub.past_subtitles"), "talk.mp4")
        );
    }
}
