use rune::{El, col, el, row, text};
use serde_json::{Value, json};

use crate::engine::EngineMsg;
use crate::engine::path::FullPath;
use crate::engine::protocol::EngineError;
use crate::i18n::{t, tf, tn};
use crate::state::{AppState, Screen};
use crate::ui::components::{Button, Tone, icon_el, icons, progress_bar, status_dot};
use crate::ui::errors;
use crate::ui::lang;
use crate::ui::shell::{self, VoiceInfo};
use crate::ui::theme::{Palette, motion, radius, ty};
use crate::ui::voices::kit;

#[derive(Clone, Debug, Default)]
pub struct Skipped {
    pub name: String,
    pub reason: String,
}

#[derive(Clone, Debug, Default)]
pub struct Outcome {
    pub files: usize,
    pub duration_s: f32,
    /// `None`: the voice's own language (`reference.wav`).
    pub language: Option<String>,
    pub applied: bool,
    pub ref_duration_s: f32,
    pub ref_file: Option<u32>,
    pub ref_title: Option<String>,
    pub preview_path: Option<String>,
    pub message: Option<String>,
    pub skipped: Vec<Skipped>,
    pub truncated: Vec<String>,
    /// Files whose background music was removed; `music_reason` says why when none was.
    pub music_files: usize,
    pub music_reason: Option<String>,
    pub music_reason_code: Option<String>,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub enum Phase {
    #[default]
    Idle,
    Starting,
    Running,
}

#[derive(Default)]
pub struct MediaState {
    pub voice: Option<String>,
    /// `None`: the voice's own.
    pub lang: Option<String>,
    pub phase: Phase,
    req: Option<u64>,
    clear_req: Option<u64>,
    pub job: Option<String>,
    pub picking: bool,
    pub cancelling: bool,
    /// `file` is 1-based.
    pub files: usize,
    pub file: usize,
    pub name: String,
    pub stage: String,
    pub pct: f32,
    pub outcome: Option<Outcome>,
    pub error: Option<String>,
    pub skipped: Vec<Skipped>,
    /// `None`: never set.
    pub remove_music: Option<bool>,
    prefs_loaded: bool,
}

impl MediaState {
    pub fn busy(&self) -> bool {
        self.phase != Phase::Idle
    }
    pub(super) fn clearing(&self) -> bool {
        self.clear_req.is_some()
    }
}

fn m(s: &mut AppState) -> &mut MediaState {
    &mut s.voices.refclip.media
}

pub fn language(s: &AppState) -> String {
    s.voices
        .refclip
        .media
        .lang
        .clone()
        .unwrap_or_else(|| shell::active_voice(s).map(|v| v.lang().to_owned()).unwrap_or_else(|| "en".into()))
}

pub fn set_language(s: &mut AppState, code: &str) {
    let own = shell::active_voice(s).map(|v| lang::base(v.lang()));
    let code = lang::base(code);
    m(s).lang = if own.as_deref() == Some(code.as_str()) { None } else { Some(code) };
}

pub fn remove_music(s: &AppState) -> bool {
    super::setuprun::has(s, "music_removal") && s.voices.refclip.media.remove_music.unwrap_or(s.shell.gpu)
}

/// `None` when never set: the engine then decides (`"auto"`).
pub fn saved_remove_music() -> Option<bool> {
    super::onboarding::setting("remove_music").and_then(|v| v.as_bool())
}

fn toggle_music(s: &mut AppState) {
    let on = !remove_music(s);
    m(s).remove_music = Some(on);
    if !s.shell.scripted() {
        super::onboarding::save_setting("remove_music", json!(on));
    }
}

pub fn pick_files(s: &mut AppState) {
    if s.shell.scripted() || m(s).picking || m(s).busy() {
        return;
    }
    m(s).picking = true;
    let exts = super::formats::import_extensions(s);
    std::thread::spawn(move || {
        let choice = rfd::FileDialog::new()
            .set_title(t("dialog.speaker_media_title"))
            .add_filter(t("dialog.filter_audio_video"), &exts)
            .pick_files();
        super::events::post(move |s| {
            m(s).picking = false;
            super::handoff::bring_in(s, choice.unwrap_or_default(), |s, paths| {
                if !paths.is_empty() {
                    start(s, paths);
                }
            });
        });
    });
}

pub fn drop_files(s: &mut AppState, files: &[FullPath]) {
    if files.is_empty() {
        return;
    }
    if shell::active_voice(s).is_none() {
        shell::toast(s, Tone::Warning, t("refmedia.pick_voice_first"));
        return;
    }
    start(s, files.to_vec());
}

fn start(s: &mut AppState, paths: Vec<FullPath>) {
    let Some(id) = s.shell.active_voice.clone() else { return };
    if m(s).busy() {
        shell::toast(s, Tone::Warning, t("refmedia.already_running"));
        return;
    }
    super::refclip::stop_preview(s);
    s.voices.refclip.more = Some(super::refclip::More::Media);
    let mut params = json!({ "id": id, "paths": paths, "remove_music": remove_music(s) });
    if let Some(code) = m(s).lang.clone() {
        params["language"] = json!(code);
    }
    let n = paths.len();
    match shell::request(s, "voices.reference_from_media", params) {
        Some(req) => {
            let st = m(s);
            *st = MediaState {
                voice: Some(id),
                lang: st.lang.clone(),
                phase: Phase::Starting,
                req: Some(req),
                files: n,
                stage: "start".into(),
                remove_music: st.remove_music,
                prefs_loaded: st.prefs_loaded,
                ..Default::default()
            };
        }
        None => m(s).error = Some(shell::engine_down(s, t("voices.engine_not_running"))),
    }
}

fn cancel(s: &mut AppState) {
    let Some(job) = m(s).job.clone() else { return };
    if shell::request(s, "voices.media_cancel", json!({ "job": job })).is_some() {
        m(s).cancelling = true;
    }
}

fn dismiss(s: &mut AppState) {
    super::refclip::stop_preview(s);
    let st = m(s);
    st.outcome = None;
    st.error = None;
    st.skipped.clear();
}

/// Deletes the pool and its candidates; references cut from it stay.
fn clear_pool(s: &mut AppState) {
    let Some(id) = s.shell.active_voice.clone() else { return };
    super::refclip::stop_preview(s);
    m(s).clear_req = shell::request(s, "voices.clear_media", json!({ "id": id }));
}

fn skipped_list(v: &Value) -> Vec<Skipped> {
    v.get("skipped")
        .and_then(Value::as_array)
        .map(|a| {
            a.iter()
                .map(|x| Skipped {
                    name: x.get("name").and_then(Value::as_str).unwrap_or("").to_owned(),
                    reason: x.get("reason").and_then(Value::as_str).unwrap_or("").to_owned(),
                })
                .collect()
        })
        .unwrap_or_default()
}

fn outcome(v: &Value) -> Outcome {
    let f = |k: &str| v.get(k).and_then(Value::as_f64).unwrap_or(0.0) as f32;
    let r = v.get("reference").filter(|r| r.is_object());
    Outcome {
        files: v.get("files").and_then(Value::as_u64).unwrap_or(0) as usize,
        duration_s: f("duration_s"),
        language: v.get("language").and_then(Value::as_str).map(str::to_owned),
        applied: v.get("applied").and_then(Value::as_bool).unwrap_or(false),
        ref_duration_s: r.and_then(|r| r.get("duration_s")).and_then(Value::as_f64).unwrap_or(0.0) as f32,
        ref_file: r.and_then(|r| r.get("file")).and_then(Value::as_u64).map(|n| n as u32),
        ref_title: r.and_then(|r| r.get("title")).and_then(Value::as_str).map(str::to_owned),
        preview_path: v.get("preview_path").and_then(Value::as_str).map(str::to_owned),
        message: v.get("message").and_then(Value::as_str).map(str::to_owned),
        skipped: skipped_list(v),
        truncated: v
            .get("truncated")
            .and_then(Value::as_array)
            .map(|a| a.iter().filter_map(|x| x.as_str().map(str::to_owned)).collect())
            .unwrap_or_default(),
        music_files: v.get("music_files").and_then(Value::as_u64).unwrap_or(0) as usize,
        music_reason: v.get("music_reason").and_then(Value::as_str).filter(|r| !r.is_empty()).map(str::to_owned),
        music_reason_code: v.get("music_reason_code").and_then(Value::as_str).map(str::to_owned),
    }
}

fn friendly(e: &EngineError) -> String {
    match e.code.as_str() {
        "busy" if e.reason_is("generation") => t("refmedia.busy"),
        "not_found" => t("refmedia.not_found"),
        _ => errors::say_or(e, &t("refmedia.combine_failed")),
    }
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    match msg {
        EngineMsg::Response { id, result } if m(s).req == Some(*id) => {
            let st = m(s);
            st.req = None;
            match result {
                Ok(v) => {
                    st.job = v.get("job").and_then(Value::as_str).map(str::to_owned);
                    st.phase = if st.job.is_some() { Phase::Running } else { Phase::Idle };
                }
                Err(e) => {
                    st.phase = Phase::Idle;
                    st.error = Some(friendly(e));
                }
            }
        }
        EngineMsg::Response { id, result } if m(s).clear_req == Some(*id) => {
            m(s).clear_req = None;
            match result {
                Ok(_) => {
                    dismiss(s);
                    s.voices.refclip.mark_stale();
                    shell::toast(s, Tone::Neutral, t("refmedia.cleared"));
                }
                Err(e) => shell::toast(s, Tone::Danger, errors::say_or(e, &t("refmedia.clear_failed"))),
            }
        }
        EngineMsg::Event(ev) if ev.job.is_some() && ev.job == m(s).job => match ev.event.as_str() {
            "voices.media.progress" => {
                let d = &ev.data;
                let st = m(s);
                st.pct = d.get("pct").and_then(Value::as_f64).unwrap_or(0.0) as f32;
                st.stage = d.get("stage").and_then(Value::as_str).unwrap_or("").to_owned();
                if let Some(k) = d.get("file").and_then(Value::as_u64) {
                    st.file = k as usize;
                    st.name = d.get("name").and_then(Value::as_str).unwrap_or("").to_owned();
                }
                if let Some(n) = d.get("files").and_then(Value::as_u64) {
                    st.files = n as usize;
                }
            }
            "voices.media.done" => {
                let o = outcome(&ev.data);
                let st = m(s);
                st.phase = Phase::Idle;
                st.job = None;
                st.cancelling = false;
                let (applied, lang_code) = (o.applied, o.language.clone());
                st.outcome = Some(o);
                s.voices.refclip.mark_stale();
                if lang_code.is_some() {
                    shell::refresh_voices(s);
                }
                if applied {
                    let text = match lang_code {
                        Some(c) => tf("refmedia.lang_set", &[("lang", &lang::name(&c))]),
                        None => t("refmedia.set"),
                    };
                    shell::toast(s, Tone::Success, text);
                }
            }
            "voices.media.error" | "job.error" => {
                let code = ev.data.get("code").and_then(Value::as_str).unwrap_or("internal").to_owned();
                let text = errors::say_event(&ev.data, &t("refmedia.combine_failed"));
                let skipped = skipped_list(&ev.data);
                let st = m(s);
                st.phase = Phase::Idle;
                st.job = None;
                st.cancelling = false;
                st.skipped = skipped;
                if code == "cancelled" {
                    shell::toast(s, Tone::Neutral, t("refmedia.cancelled"));
                } else {
                    m(s).error = Some(text);
                }
            }
            _ => {}
        },
        EngineMsg::Exited { .. } => {
            let st = m(s);
            st.req = None;
            st.clear_req = None;
            if st.busy() {
                st.phase = Phase::Idle;
                st.job = None;
                st.cancelling = false;
                st.error = Some(t("refclip.engine_stopped"));
            }
        }
        _ => {}
    }
}

pub fn settle(s: &mut AppState) -> bool {
    if !m(s).prefs_loaded && !s.shell.scripted() {
        let saved = saved_remove_music();
        let st = m(s);
        st.prefs_loaded = true;
        st.remove_music = saved;
    }
    let active = s.shell.active_voice.clone();
    let st = m(s);
    if !st.busy() && st.voice.is_some() && st.voice != active && (st.outcome.is_some() || st.error.is_some()) {
        st.outcome = None;
        st.error = None;
        st.skipped.clear();
        st.lang = None;
        st.voice = active;
        return true;
    }
    false
}

fn clock(secs: f32) -> String {
    let t = secs.max(0.0).round() as u32;
    format!("{}:{:02}", t / 60, t % 60)
}

fn stage_label(stage: &str) -> String {
    match stage {
        "decode" => t("refmedia.stage_decode"),
        "separate" => t("refmedia.stage_separate"),
        "combine" => t("refmedia.stage_combine"),
        "analyse" => t("refmedia.stage_analyse"),
        "apply" => t("refmedia.stage_apply"),
        _ => t("refmedia.stage_start"),
    }
}

fn skipped_lines(p: &Palette, list: &[Skipped]) -> El {
    let mut c = col().key("refmedia-skipped").w_full().gap(2.0);
    let n = list.len();
    c = c.child(text(tn("refmedia.skipped", n as u64, &[])).font(ty::CAPTION).color(p.warn));
    for x in list.iter().take(6) {
        c = c.child(text(format!("• {} · {}", x.name, x.reason)).font(ty::CAPTION).color(p.text_dim).truncate());
    }
    if n > 6 {
        c = c.child(text(tn("refmedia.and_more", (n - 6) as u64, &[])).font(ty::CAPTION).color(p.text_faint));
    }
    c
}

fn music_line(o: &Outcome) -> Option<String> {
    match (o.music_files, o.music_reason.as_deref()) {
        (0, None) => None,
        (0, Some(_)) if o.music_reason_code.as_deref() == Some("off") => None,
        (0, Some(why)) => Some(tf("refmedia.music_not_removed", &[("why", &why)])),
        (k, why) => {
            let n = o.files as u64;
            Some(match why {
                Some(w) if o.files <= 1 => tf("refmedia.music_removed_why", &[("why", &w)]),
                Some(w) if k >= o.files => tn("refmedia.music_removed_all_why", n, &[("why", &w)]),
                Some(w) => tn("refmedia.music_removed_some_why", n, &[("k", &k), ("why", &w)]),
                None if o.files <= 1 => t("refmedia.music_removed"),
                None if k >= o.files => tn("refmedia.music_removed_all", n, &[]),
                None => tn("refmedia.music_removed_some", n, &[("k", &k)]),
            })
        }
    }
}

fn summary_line(o: &Outcome) -> String {
    let mut parts = vec![tn("refmedia.combined", o.files as u64, &[]), clock(o.duration_s)];
    if o.applied {
        let secs = format!("{:.1}", o.ref_duration_s);
        let lang = o.language.as_deref().map(lang::name);
        parts.push(match (lang, o.ref_file, o.ref_title.as_deref()) {
            (None, Some(n), _) => tf("refmedia.ref_set_file", &[("secs", &secs), ("file", &n)]),
            (None, None, Some(name)) => tf("refmedia.ref_set_name", &[("secs", &secs), ("name", &name)]),
            (None, None, None) => tf("refmedia.ref_set", &[("secs", &secs)]),
            (Some(l), Some(n), _) => tf("refmedia.lang_ref_set_file", &[("lang", &l), ("secs", &secs), ("file", &n)]),
            (Some(l), None, Some(name)) => {
                tf("refmedia.lang_ref_set_name", &[("lang", &l), ("secs", &secs), ("name", &name)])
            }
            (Some(l), None, None) => tf("refmedia.lang_ref_set", &[("lang", &l), ("secs", &secs)]),
        });
    }
    parts.join(" · ")
}

fn drop_well(s: &AppState, p: &Palette, over: bool) -> El {
    let (title, sub) = if over {
        (t("refmedia.release"), t("refmedia.release_sub"))
    } else {
        (t("refmedia.drop"), tf("refmedia.drop_sub", &[("formats", &super::formats::import_hint(s))]))
    };
    let picking = s.voices.refclip.media.picking;
    row()
        .key("refmedia-drop")
        .w_full()
        .gap(12.0)
        .padding(12.0)
        .center_y()
        .radius(radius::CONTROL)
        .continuous_corners()
        .fill(if over { p.accent.alpha(0.13) } else { p.glass.alpha(p.glass.a * 0.6) })
        .border(if over { 2.0 } else { 1.0 }, if over { p.accent } else { p.rim_top.alpha(p.rim_top.a * 0.7) })
        .motion(motion::UI)
        .child(
            el().size(36.0, 36.0)
                .radius(18.0)
                .center()
                .fill(if over { p.accent.alpha(0.2) } else { p.well })
                .child(icon_el(&icons::FOLDER, 16.0, if over { p.accent } else { p.text_dim })),
        )
        .child(
            col()
                .grow(1.0)
                .min_w(0.0)
                .gap(2.0)
                .child(text(title).font(ty::LABEL).color(p.text).truncate())
                .child(text(sub).font(ty::CAPTION).color(p.text_faint).wrap()),
        )
        .child(
            Button::new(if picking { t("refmedia.choosing") } else { t("refmedia.add") })
                .small()
                .icon(&icons::PLUS)
                .key("refmedia-add")
                .disabled(picking)
                .on_press(pick_files)
                .build(*p),
        )
}

pub fn block(s: &AppState, p: &Palette, info: &VoiceInfo, has_pool: bool) -> El {
    let st = &s.voices.refclip.media;
    let mine = st.voice.as_deref() == Some(info.id.as_str());
    let busy = st.busy() && mine;
    let code = st.lang.clone().unwrap_or_else(|| info.lang().to_owned());
    let chip_label = if st.lang.is_none() {
        tf("refmedia.voice_lang", &[("lang", &lang::label(&code))])
    } else {
        lang::label(&code)
    };
    let head = row()
        .w_full()
        .gap(10.0)
        .center_y()
        .child(
            col()
                .gap(1.0)
                .min_w(0.0)
                .grow(1.0)
                .child(text(t("refmedia.intro")).font(ty::CAPTION).color(p.text_faint).wrap()),
        )
        .child(lang::chip(p, "refmedia-lang", &chip_label, lang::Target::MediaRef, !busy));
    let mut c = col().key("refmedia").w_full().gap(10.0).child(head);

    if busy {
        let line = if (st.stage == "decode" || st.stage == "separate") && st.file > 0 {
            tf("refmedia.file_of", &[("file", &st.file), ("files", &st.files), ("name", &st.name)])
        } else {
            tn("refmedia.files", st.files as u64, &[])
        };
        let label = if st.cancelling { t("refmedia.cancelling") } else { stage_label(&st.stage) };
        c = c.child(
            col()
                .key("refmedia-run")
                .w_full()
                .gap(8.0)
                .padding(12.0)
                .radius(radius::CONTROL)
                .fill(p.accent.alpha(0.06))
                .border(1.0, p.accent.alpha(0.25))
                .child(
                    row()
                        .w_full()
                        .gap(10.0)
                        .center_y()
                        .child(status_dot(*p, Tone::Accent, true))
                        .child(
                            col()
                                .grow(1.0)
                                .min_w(0.0)
                                .gap(1.0)
                                .child(text(label).font(ty::LABEL).color(p.text))
                                .child(text(line).font(ty::CAPTION).color(p.text_dim).truncate()),
                        )
                        .child(text(format!("{:.0}%", st.pct)).font(ty::NUM).color(p.text_dim))
                        .child(
                            Button::new(t("refmedia.cancel"))
                                .ghost()
                                .small()
                                .key("refmedia-cancel")
                                .disabled(st.cancelling || st.job.is_none())
                                .on_press(cancel)
                                .build(*p),
                        ),
                )
                .child(progress_bar(*p, Some(st.pct / 100.0))),
        );
        return c;
    }

    let over = s.formats.over && s.screen == Screen::Voices;
    c = c.child(drop_well(s, p, over));
    c = c.child(if super::setuprun::has(s, "music_removal") {
        col()
            .key("refmedia-music")
            .w_full()
            .gap(2.0)
            .child(kit::checkbox(p, remove_music(s), &t("refmedia.remove_music"), toggle_music))
            .child(text(t("refmedia.remove_music_note")).font(ty::CAPTION).color(p.text_faint).wrap().pl(32.0))
    } else {
        super::setuprun::install_line(s, *p, "music_removal", &t("refmedia.music_install_what"))
    });
    if let Some(o) = st.outcome.as_ref().filter(|_| mine) {
        let mut res = row().key("refmedia-done").w_full().gap(10.0).center_y();
        if let Some(path) = o.preview_path.clone().filter(|_| o.applied) {
            let on = super::refclip::previewing(s, &path);
            res = res.child(super::refclip::play_button(p, "refmedia-play".into(), path, on));
        }
        res = res
            .child(
                col()
                    .grow(1.0)
                    .min_w(0.0)
                    .gap(2.0)
                    .child(text(summary_line(o)).font(ty::LABEL).color(p.text).wrap())
                    .child(
                        text(if o.applied { t("refmedia.done_applied") } else { t("refmedia.done_pick") })
                            .font(ty::CAPTION)
                            .color(p.text_faint)
                            .wrap(),
                    ),
            )
            .child(
                el().key("refmedia-dismiss")
                    .role("button")
                    .label(t("refmedia.dismiss"))
                    .size(28.0, 28.0)
                    .radius(14.0)
                    .center()
                    .hover(p.glass_hover)
                    .focusable(true)
                    .on_press(dismiss)
                    .child(icon_el(&icons::CLOSE, 11.0, p.text_dim)),
            );
        let mut box_ = col()
            .w_full()
            .gap(8.0)
            .padding(12.0)
            .radius(radius::CONTROL)
            .fill(p.ok.alpha(if o.applied { 0.07 } else { 0.0 }))
            .border(1.0, if o.applied { p.ok.alpha(0.3) } else { p.well_rim })
            .child(res);
        if let Some(line) = music_line(o) {
            let tone = if o.music_files > 0 { p.text_dim } else { p.warn };
            box_ = box_.child(text(line).key("refmedia-music-done").font(ty::CAPTION).color(tone).wrap());
        }
        if let Some(msg) = &o.message {
            box_ = box_.child(kit::notice(p, Tone::Warning, msg));
        }
        if !o.truncated.is_empty() {
            box_ = box_.child(
                text(tf("refmedia.truncated", &[("files", &o.truncated.join(&t("common.list_separator")))]))
                    .font(ty::CAPTION)
                    .color(p.text_dim)
                    .wrap(),
            );
        }
        if !o.skipped.is_empty() {
            box_ = box_.child(skipped_lines(p, &o.skipped));
        }
        c = c.child(box_);
    }
    if let Some(e) = st.error.as_ref().filter(|_| mine) {
        c = c.child(kit::notice(p, Tone::Danger, e));
        if !st.skipped.is_empty() {
            c = c.child(skipped_lines(p, &st.skipped));
        }
    }
    if has_pool {
        c = c.child(
            row().w_full().justify_end().child(
                Button::new(t("refmedia.clear"))
                    .ghost()
                    .small()
                    .icon(&icons::TRASH)
                    .key("refmedia-clear")
                    .on_press(clear_pool)
                    .build(*p),
            ),
        );
    }
    c
}

fn scene_idle(s: &mut AppState) {
    super::refclip::scene_demo(s);
    s.voices.refclip.more = Some(super::refclip::More::Media);
    s.shell.gpu = true;
}

fn scene_drop(s: &mut AppState) {
    super::refclip::scene_demo(s);
    s.voices.refclip.more = Some(super::refclip::More::Media);
    s.formats.over = true;
}

fn scene_running(s: &mut AppState) {
    super::refclip::scene_demo(s);
    s.voices.refclip.more = Some(super::refclip::More::Media);
    s.voices.refclip.media = MediaState {
        voice: Some("my-voice".into()),
        phase: Phase::Running,
        job: Some("job-4".into()),
        files: 12,
        file: 5,
        name: "Interview with the author (full).mp4".into(),
        stage: "decode".into(),
        pct: 35.4,
        ..Default::default()
    };
}

fn scene_separating(s: &mut AppState) {
    super::refclip::scene_demo(s);
    s.voices.refclip.more = Some(super::refclip::More::Media);
    s.voices.refclip.media = MediaState {
        voice: Some("my-voice".into()),
        phase: Phase::Running,
        job: Some("job-4".into()),
        files: 6,
        file: 2,
        name: "Channel trailer with music.mp4".into(),
        stage: "separate".into(),
        pct: 21.8,
        remove_music: Some(true),
        ..Default::default()
    };
}

fn scene_music_off(s: &mut AppState) {
    super::refclip::scene_demo(s);
    s.voices.refclip.more = Some(super::refclip::More::Media);
    s.voices.refclip.media.remove_music = Some(false);
}

fn scene_done(s: &mut AppState) {
    super::refclip::scene_demo_media(s);
    s.voices.refclip.more = Some(super::refclip::More::Media);
    s.voices.refclip.media = MediaState {
        voice: Some("my-voice".into()),
        outcome: Some(Outcome {
            files: 12,
            duration_s: 452.0,
            applied: true,
            ref_duration_s: 11.4,
            ref_file: Some(3),
            ref_title: Some("podcast-ep-14.m4a".into()),
            preview_path: Some("/tmp/demo/reference.wav".into()),
            skipped: vec![
                Skipped { name: "trailer.webm".into(), reason: "no clear speech found".into() },
                Skipped {
                    name: "notes.mp3".into(),
                    reason: "Cannot read this audio file (Invalid data found when processing input)".into(),
                },
            ],
            ..Default::default()
        }),
        ..Default::default()
    };
    s.voices.refclip.open = false;
}

fn scene_choose(s: &mut AppState) {
    scene_done(s);
    s.voices.refclip.open = true;
    s.voices.refclip.more = None;
}

fn scene_done_lang(s: &mut AppState) {
    scene_done(s);
    if let Some(c) = s.voices.refclip.candidates.first().cloned() {
        let mut cur = c;
        cur.preview_path = "/tmp/demo/reference.wav".into();
        cur.recommended = false;
        cur.manual = true;
        s.voices.refclip.current = Some(cur);
    }
    if let Some(pool) = s.voices.refclip.pool.as_mut() {
        pool.language = Some("uk".into());
    }
    s.shell.voices[0].references = vec!["uk".into()];
    s.voices.refclip.media.lang = Some("uk".into());
    if let Some(o) = s.voices.refclip.media.outcome.as_mut() {
        o.language = Some("uk".into());
        o.skipped.clear();
        o.files = 4;
        o.duration_s = 1200.0;
        o.truncated = vec!["lecture-2h.mkv".into()];
        o.message = Some("The 20-minute limit was reached; 3 file(s) were not used.".into());
    }
    s.voices.refclip.open = false;
}

fn scene_done_music(s: &mut AppState) {
    scene_done(s);
    s.voices.refclip.media.remove_music = Some(true);
    if let Some(o) = s.voices.refclip.media.outcome.as_mut() {
        o.music_files = 9;
        o.skipped.clear();
    }
}

fn scene_done_nomodel(s: &mut AppState) {
    scene_done(s);
    s.voices.refclip.media.remove_music = Some(true);
    if let Some(o) = s.voices.refclip.media.outcome.as_mut() {
        o.music_reason = Some("Music removal is not installed; install it in Settings > Modules".into());
        o.music_reason_code = Some("not_installed".into());
        o.skipped.clear();
    }
}

fn scene_error(s: &mut AppState) {
    super::refclip::scene_demo(s);
    s.voices.refclip.more = Some(super::refclip::More::Media);
    let st = &mut s.voices.refclip.media;
    st.voice = Some("my-voice".into());
    st.error = Some("None of the files has usable speech.".into());
    st.skipped = vec![
        Skipped { name: "intro-music.mp3".into(), reason: "no clear speech found".into() },
        Skipped { name: "screen-capture.mp4".into(), reason: "This file has no audio track".into() },
    ];
}

pub fn scenes() -> &'static [super::Scene] {
    &[
        ("voices-media", scene_idle),
        ("voices-media-drop", scene_drop),
        ("voices-media-running", scene_running),
        ("voices-media-separating", scene_separating),
        ("voices-media-music-off", scene_music_off),
        ("voices-media-done", scene_done),
        ("voices-media-choose", scene_choose),
        ("voices-media-done-lang", scene_done_lang),
        ("voices-media-done-music", scene_done_music),
        ("voices-media-done-nomodel", scene_done_nomodel),
        ("voices-media-error", scene_error),
    ]
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[
    shell::Asked {
        what: "a clip from media",
        ask: |s| (s.voices.refclip.media.phase, s.voices.refclip.media.req) = (Phase::Starting, Some(7)),
        asks: |s| s.voices.refclip.media.busy() || s.voices.refclip.media.req.is_some(),
        waits: Some("modules.busy_clip"),
    },
    shell::Asked {
        what: "a running clip from media",
        ask: |s| (s.voices.refclip.media.phase, s.voices.refclip.media.job) = (Phase::Running, Some("job-1".into())),
        asks: |s| s.voices.refclip.media.busy() || s.voices.refclip.media.job.is_some(),
        waits: Some("modules.busy_clip"),
    },
    shell::Asked {
        what: "an empty pool",
        ask: |s| s.voices.refclip.media.clear_req = Some(7),
        asks: |s| s.voices.refclip.media.clear_req.is_some(),
        waits: Some("modules.busy_saving"),
    },
];
