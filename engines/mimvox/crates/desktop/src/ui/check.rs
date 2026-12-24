use super::components::{Button, Tone, icon_el, icons, progress_bar};
use super::settings::Section;
use super::theme::{Palette, radius, ty};
use super::voices::kit;
use super::{errors, events, formats, licence, redub, shell};
use crate::engine::EngineMsg;
use crate::engine::path::FullPath;
use crate::engine::protocol::{self, EngineEvent, JobStarted, WatermarkDone};
use crate::i18n::{Said, t, tf};
use crate::state::AppState;
use rune::{El, col, row, text};
use std::path::PathBuf;

#[cfg(not(feature = "appstore"))]
const PAGE: &str = "https://hevlich.com/mimvox/licence/";
/// The newest release whose speech has no mark that names a licence.
const LAST_UNMARKED: &str = "0.12.3";
/// Below this the mark often cannot be read, see docs/mark-test.md.
const SHORT_S: f32 = 60.0;
const PARTS_ON_SCREEN: usize = 6;

#[derive(Default)]
pub struct CheckState {
    picking: bool,
    over: bool,
    run: Option<Run>,
    outcome: Option<Outcome>,
}

struct Run {
    name: String,
    req: u64,
    job: Option<String>,
    searching: bool,
    pct: f32,
    cancelled: bool,
}

enum Outcome {
    Answer(Answer),
    Failed { name: String, why: Said },
}

struct Answer {
    name: String,
    date: String,
    finding: Finding,
    short: bool,
}

#[derive(Debug, PartialEq)]
enum Finding {
    Marked(Vec<Group>),
    /// Without the number in the tag: anybody can write somebody else's there.
    TagOnly,
    Nothing,
}

#[derive(Debug, PartialEq)]
struct Group {
    who: Who,
    parts: Vec<(f32, f32)>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum Who {
    Licence(u32),
    Personal,
    Unread,
}

struct Words {
    title: String,
    groups: Vec<GroupWords>,
    notes: Vec<String>,
}

struct GroupWords {
    name: Option<String>,
    parts: Option<String>,
    on_screen: Vec<String>,
    licence: Option<u32>,
}

pub fn busy(s: &AppState) -> bool {
    s.check.run.is_some()
}

fn number(label: &str) -> Option<u32> {
    let digits = label.strip_prefix("MVX-").filter(|d| d.len() == 7 && d.bytes().all(|b| b.is_ascii_digit()))?;
    digits.parse().ok().filter(|n| (1..=mimvox_licence::MAX_NUMBER).contains(n))
}

fn finding(done: &WatermarkDone) -> Finding {
    let mut groups: Vec<Group> = Vec::new();
    for mark in &done.marks {
        let who = match &mark.licence {
            None => Who::Personal,
            Some(label) => number(label).map_or(Who::Unread, Who::Licence),
        };
        let part = (mark.start, mark.end);
        match groups.iter_mut().find(|g| g.who == who) {
            Some(group) => group.parts.push(part),
            None => groups.push(Group { who, parts: vec![part] }),
        }
    }
    if !groups.is_empty() {
        Finding::Marked(groups)
    } else if done.readable {
        Finding::Marked(vec![Group { who: Who::Unread, parts: Vec::new() }])
    } else if done.found {
        Finding::TagOnly
    } else {
        Finding::Nothing
    }
}

fn is_short(seconds: f32) -> bool {
    seconds > 0.0 && seconds < SHORT_S
}

fn parts(parts: &[(f32, f32)]) -> Option<String> {
    let shown: Vec<_> = parts.iter().map(|(a, b)| format!("{}–{}", redub::fmt_time(*a), redub::fmt_time(*b))).collect();
    (!shown.is_empty()).then(|| tf("check.parts", &[("parts", &shown.join(&t("common.list_separator")))]))
}

fn words(a: &Answer, own: Option<u32>) -> Words {
    let mut notes = Vec::new();
    let mut shown = Vec::new();
    let title = match &a.finding {
        Finding::Marked(groups) => {
            let alone = groups.len() == 1;
            for group in groups {
                let (title, name, licence) = match group.who {
                    Who::Licence(n) => {
                        let label = mimvox_licence::label(n);
                        let args: [(&str, &dyn std::fmt::Display); 1] = [("number", &label)];
                        if own == Some(n) {
                            (tf("check.licence_own", &args), tf("check.row_own", &args), Some(n))
                        } else {
                            (tf("check.licence", &args), tf("check.row", &args), Some(n))
                        }
                    }
                    Who::Personal => (t("check.no_licence"), t("check.row_none"), None),
                    Who::Unread => (t("check.unreadable"), t("check.unreadable"), None),
                };
                let name = if alone { title } else { name };
                let all = parts(&group.parts);
                let on_screen = if group.parts.len() > PARTS_ON_SCREEN {
                    let count = tf("check.parts_all", &[("count", &group.parts.len())]);
                    parts(&group.parts[..PARTS_ON_SCREEN]).into_iter().chain([count]).collect()
                } else {
                    all.iter().cloned().collect()
                };
                shown.push(GroupWords { name: Some(name), parts: all, on_screen, licence });
            }
            if shown.iter().any(|g| g.licence == Some(mimvox_licence::APP_STORE_NUMBER)) {
                let label = mimvox_licence::label(mimvox_licence::APP_STORE_NUMBER);
                notes.push(tf("check.app_store", &[("number", &label)]));
            }
            if shown.iter().any(|g| g.licence.is_some()) {
                notes.push(t("check.evidence"));
            }
            if shown.iter().any(|g| g.parts.is_some()) {
                notes.push(t("check.limits"));
            }
            if alone {
                shown[0].name.take().unwrap_or_default()
            } else if groups.iter().filter(|g| g.who != Who::Unread).count() > 1 {
                t("check.several")
            } else {
                t("check.mixed")
            }
        }
        Finding::TagOnly => {
            notes.push(t("check.tag_why"));
            t("check.tag_only")
        }
        Finding::Nothing => {
            notes.push(tf("check.none_why", &[("version", &LAST_UNMARKED)]));
            t("check.none")
        }
    };
    if a.short && !matches!(a.finding, Finding::Marked(_)) {
        notes.push(t("check.short"));
    }
    Words { title, groups: shown, notes }
}

/// The App Store build links to no page of ours: the website also sells the licence.
#[cfg(not(feature = "appstore"))]
fn page(number: u32) -> Option<String> {
    Some(format!("{PAGE}{}", mimvox_licence::label(number)))
}

#[cfg(feature = "appstore")]
fn page(_: u32) -> Option<String> {
    None
}

/// For somebody else's eyes, so no licence is "yours" in it.
fn copied(a: &Answer) -> String {
    let words = words(a, None);
    let checked = tf("check.copy_date", &[("date", &a.date), ("version", &env!("CARGO_PKG_VERSION"))]);
    let mut lines = vec![tf("check.copy_file", &[("name", &a.name)]), checked, String::new(), words.title];
    lines.extend(words.notes);
    for group in words.groups {
        let page = group.licence.and_then(page).map(|url| format!("{} {}", t("check.valid"), url));
        lines.extend(group.name.into_iter().chain(group.parts).chain(page));
    }
    lines.join("\n")
}

fn choose(s: &mut AppState) {
    if s.check.picking || s.check.run.is_some() || s.shell.scripted() {
        return;
    }
    s.check.picking = true;
    let exts = formats::import_extensions(s);
    std::thread::spawn(move || {
        let dialog =
            rfd::FileDialog::new().set_title(t("check.title")).add_filter(t("dialog.filter_audio_video"), &exts);
        let choice = dialog.pick_file().map(opened);
        events::post(move |s| {
            s.check.picking = false;
            if let Some(file) = choice {
                take(s, file);
            }
        });
    });
}

struct Opened {
    name: String,
    file: Result<FullPath, Said>,
}

/// A line break or a change of direction in a name could pass for words of the answer.
fn plain(name: &str) -> String {
    let odd = |c: char| {
        let direction =
            matches!(c, '\u{61c}' | '\u{200e}' | '\u{200f}' | '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}');
        direction || c.is_control() || matches!(c, '\u{2028}' | '\u{2029}')
    };
    name.replace(odd, "\u{fffd}")
}

fn opened(file: PathBuf) -> Opened {
    let name = plain(&file.file_name().unwrap_or(file.as_os_str()).to_string_lossy());
    let file = FullPath::input_file(file).map_err(|refused| {
        eprintln!("mimvox: {refused}");
        Said::new(move || errors::cannot_open(&refused))
    });
    Opened { name, file }
}

fn given(s: &mut AppState, file: PathBuf) {
    if s.shell.scripted() {
        take(s, opened(file));
        return;
    }
    std::thread::spawn(move || {
        let file = opened(file);
        events::post(move |s| take(s, file));
    });
}

/// The App Store build reads a copy in its own folder; the name shown stays the picked file's.
fn take(s: &mut AppState, Opened { name, file }: Opened) {
    match file {
        Ok(file) if crate::flavour::APP_STORE => super::handoff::bring_in(s, vec![file.to_path_buf()], |s, files| {
            if let Some(file) = files.into_iter().next() {
                start(s, Opened { name, file: Ok(file) });
            }
        }),
        file => start(s, Opened { name, file }),
    }
}

fn start(s: &mut AppState, Opened { name, file }: Opened) {
    if s.check.run.is_some() {
        shell::toast(s, Tone::Warning, t("check.busy"));
        return;
    }
    let asked = file.and_then(|file| {
        let (method, params) = protocol::watermark_read(&file);
        let req = shell::request(s, method, params);
        req.ok_or_else(|| shell::engine_away(s).unwrap_or(Said::key("voices.engine_not_running")))
    });
    s.check.outcome = None;
    match asked {
        Ok(req) => {
            s.check.run = Some(Run { name, req, job: None, searching: false, pct: 0.0, cancelled: false });
        }
        Err(why) => s.check.outcome = Some(Outcome::Failed { name, why }),
    }
}

fn cancel(s: &mut AppState) {
    let Some(run) = s.check.run.as_mut().filter(|run| !run.cancelled) else { return };
    run.cancelled = true;
    if let Some(job) = run.job.clone() {
        stop(s, &job);
    }
}

fn stop(s: &mut AppState, job: &str) {
    let (method, params) = protocol::watermark_cancel(job);
    if shell::request(s, method, params).is_none() {
        fail(s, Said::key("check.engine_stopped"));
    }
}

fn fail(s: &mut AppState, why: Said) {
    if let Some(run) = s.check.run.take() {
        s.check.outcome = Some(Outcome::Failed { name: run.name, why });
    }
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    let Some(run) = &mut s.check.run else { return };
    match msg {
        EngineMsg::Exited { .. } => fail(s, Said::key("check.engine_stopped")),
        EngineMsg::Response { id, result } if run.job.is_none() && *id == run.req => {
            match result.clone().and_then(protocol::parse_result::<JobStarted>) {
                Ok(started) => {
                    run.job = Some(started.job.clone());
                    if run.cancelled {
                        stop(s, &started.job);
                    }
                }
                Err(e) => {
                    fail(s, errors::say_or(&e, &t("check.not_done")).into());
                    tell(s);
                }
            }
        }
        EngineMsg::Event(ev) if run.job.is_some() && ev.job == run.job => on_event(s, ev),
        _ => {}
    }
}

fn on_event(s: &mut AppState, ev: &protocol::Event) {
    let Some(run) = &mut s.check.run else { return };
    match ev.parse() {
        EngineEvent::WatermarkProgress { progress, .. } => {
            run.searching = progress.stage == "search";
            run.pct = progress.pct.clamp(0.0, 100.0);
            return;
        }
        EngineEvent::WatermarkDone { done, .. } => {
            let answer = Answer {
                name: std::mem::take(&mut run.name),
                date: chrono::Local::now().format("%Y-%m-%d %H:%M").to_string(),
                finding: finding(&done),
                short: is_short(done.seconds),
            };
            (s.check.run, s.check.outcome) = (None, Some(Outcome::Answer(answer)));
        }
        EngineEvent::WatermarkError { error, .. } | EngineEvent::JobError { error, .. } => {
            if run.cancelled && error.code == "cancelled" {
                s.check.run = None;
                return;
            }
            fail(s, errors::say_or(&error, &t("check.not_done")).into());
        }
        EngineEvent::Other(ev) if matches!(ev.event.as_str(), "watermark.done" | "watermark.error") => {
            fail(s, Said::key("errors.bad_response"));
        }
        _ => return,
    }
    tell(s);
}

/// Nobody has to look for the end of a check in closed Settings.
fn tell(s: &mut AppState) {
    if !(s.settings.open && s.settings.fold == Some(Section::Check)) {
        shell::toast(s, Tone::Neutral, t("check.ended"));
    }
}

pub fn closed(s: &mut AppState) {
    s.check.over = false;
}

fn percent(run: &Run) -> String {
    tf("check.summary_reading", &[("pct", &run.pct.round())])
}

pub fn summary(s: &AppState) -> String {
    match (&s.check.run, &s.check.outcome) {
        (Some(run), _) => percent(run),
        (None, Some(Outcome::Answer(_))) => t("check.summary_done"),
        (None, Some(Outcome::Failed { .. })) => t("check.summary_failed"),
        (None, None) => t("check.summary"),
    }
}

pub fn drops(s: &AppState, p: Palette, card: El) -> El {
    let card = if s.check.over { card.border(1.0, p.accent) } else { card };
    card.on_drop_hover(|s: &mut AppState, over, _| s.check.over = over).on_drop_files(|s: &mut AppState, files, _| {
        s.check.over = false;
        super::settings::unfold(s, Some(Section::Check));
        if let Some(file) = files.first() {
            if files.len() > 1 && !busy(s) {
                shell::toast(s, Tone::Neutral, t("check.single"));
            }
            given(s, file.clone());
        }
    })
}

pub fn section(s: &AppState, p: Palette) -> El {
    let body = col().key("check-section").w_full().gap(12.0).px(6.0).pb(6.0);
    match (&s.check.run, &s.check.outcome) {
        (Some(run), _) => body.child(reading(p, run)),
        (None, Some(Outcome::Answer(a))) => body.child(answer(p, a, licence::number(s))).child(picker(s, p)),
        (None, Some(Outcome::Failed { name, why })) => body
            .child(file_name(p, name))
            .child(kit::notice(&p, Tone::Warning, &why.get()).key("check-failed").role("status"))
            .child(picker(s, p)),
        (None, None) => body.child(caption(p, t("check.intro"))).child(picker(s, p)),
    }
}

fn caption(p: Palette, said: String) -> El {
    text(said).font(ty::CAPTION).color(p.text_dim).wrap()
}

fn file_name(p: Palette, name: &str) -> El {
    text(name.to_owned()).key("check-name").font(ty::LABEL).color(p.text_dim).truncate()
}

fn picker(s: &AppState, p: Palette) -> El {
    row()
        .key("check-drop")
        .w_full()
        .gap(12.0)
        .center_y()
        .padding(12.0)
        .radius(radius::CONTROL)
        .fill(if s.check.over { p.accent.alpha(0.12) } else { p.well })
        .border(1.0, if s.check.over { p.accent.alpha(0.55) } else { p.well_rim })
        .child(icon_el(&icons::FILE, 16.0, p.text_dim))
        .child(text(t("redub.drop_title")).font(ty::LABEL).color(p.text_dim).wrap().grow(1.0).min_w(0.0))
        .child(
            Button::new(t("redub.choose_file"))
                .small()
                .key("check-choose")
                .disabled(s.check.picking)
                .on_press(choose)
                .build(p),
        )
}

fn reading(p: Palette, run: &Run) -> El {
    let now = if run.searching { t("check.searching") } else { t("check.listening") };
    let label = if run.cancelled { t("formats.cancelling") } else { t("formats.cancel") };
    col()
        .key("check-reading")
        .w_full()
        .gap(10.0)
        .child(file_name(p, &run.name))
        .child(
            progress_bar(p, Some(run.pct / 100.0))
                .key("check-progress")
                .role("progressbar")
                .label(percent(run))
                .range_value(run.pct.round().into(), 0.0, 100.0),
        )
        .child(text(now).key("check-now").role("status").font(ty::LABEL).color(p.text).wrap())
        .child(
            row().w_full().gap(12.0).center_y().child(caption(p, t("check.long")).grow(1.0).min_w(0.0)).child(
                Button::new(label).small().key("check-cancel").disabled(run.cancelled).on_press(cancel).build(p),
            ),
        )
}

fn answer(p: Palette, a: &Answer, own: Option<u32>) -> El {
    let words = words(a, own);
    let valid = |n: u32| {
        let url = page(n)?;
        let button = Button::new(t("check.valid")).small().icon(&icons::OPEN).key(format!("check-valid-{n}"));
        Some(
            button
                .help(url.clone())
                .on_press_tx(move |_, tx| {
                    let _ = tx.open_url(&url);
                })
                .build(p),
        )
    };
    let mut body = col()
        .key("check-answer")
        .w_full()
        .gap(10.0)
        .child(file_name(p, &a.name))
        .child(text(words.title).key("check-title").role("status").font(ty::TITLE).color(p.text).wrap())
        .children(words.notes.into_iter().map(|note| caption(p, note)));
    for (i, group) in words.groups.into_iter().enumerate() {
        let said = col()
            .grow(1.0)
            .min_w(0.0)
            .gap(2.0)
            .children(group.name.map(|name| text(name).font(ty::LABEL).color(p.text).wrap()))
            .children(group.on_screen.into_iter().map(|line| text(line).font(ty::BODY).color(p.text_dim).wrap()));
        let line = row().key(format!("check-group-{i}")).w_full().gap(12.0).items_start();
        body = body.child(line.child(said).children(group.licence.and_then(valid)));
    }
    body.child(
        row().child(
            Button::new(t("check.copy"))
                .small()
                .key("check-copy")
                .on_press_tx(|s, tx| {
                    if let Some(Outcome::Answer(a)) = &s.check.outcome {
                        tx.copy(copied(a));
                        shell::toast(s, Tone::Success, t("check.copied"));
                    }
                })
                .build(p),
        ),
    )
}

fn demo(s: &mut AppState) {
    super::settings::scene_check(s);
    s.check = CheckState::default();
}

fn demo_run(s: &mut AppState, name: &str) {
    s.check.run = Some(Run {
        name: name.into(),
        req: 7,
        job: Some("job-7".into()),
        searching: false,
        pct: 0.0,
        cancelled: false,
    });
}

fn demo_answer(s: &mut AppState, name: &str, finding: Finding, short: bool) {
    demo(s);
    let date = "2026-12-16 14:20".into();
    s.check.outcome = Some(Outcome::Answer(Answer { name: name.into(), date, finding, short }));
}

fn scene_idle(s: &mut AppState) {
    demo(s);
}

fn scene_reading(s: &mut AppState) {
    demo(s);
    demo_run(s, "The Lighthouse, chapter 3.mp3");
    if let Some(run) = &mut s.check.run {
        run.pct = 34.0;
    }
}

fn scene_one(s: &mut AppState) {
    let parts = vec![(0.0, 754.0), (1010.0, 2475.0)];
    let group = Group { who: Who::Licence(427193), parts };
    demo_answer(s, "The Lighthouse, chapter 3.mp3", Finding::Marked(vec![group]), false);
}

fn scene_own(s: &mut AppState) {
    scene_one(s);
    licence::demo(s, true, true);
}

fn scene_several(s: &mut AppState) {
    let groups = vec![
        Group { who: Who::Licence(427193), parts: vec![(0.0, 754.0), (2110.0, 4210.0)] },
        Group { who: Who::Licence(531206), parts: vec![(760.0, 1395.0)] },
        Group { who: Who::Personal, parts: vec![(1400.0, 2104.0)] },
    ];
    demo_answer(s, "Best stories of the year.mp4", Finding::Marked(groups), false);
}

fn scene_mixed(s: &mut AppState) {
    let parts = (0..300).map(|i| (i as f32 * 60.0, i as f32 * 60.0 + 42.0)).collect();
    let unread = Group { who: Who::Unread, parts: vec![(18010.0, 18300.0)] };
    let groups = vec![Group { who: Who::Licence(427193), parts }, unread];
    demo_answer(s, "Radio play, all parts.mp3", Finding::Marked(groups), false);
}

fn scene_none(s: &mut AppState) {
    demo_answer(s, "Voice memo.m4a", Finding::Nothing, true);
}

fn scene_tag(s: &mut AppState) {
    demo_answer(s, "Intro, 20 seconds.wav", Finding::TagOnly, true);
}

fn scene_failed(s: &mut AppState) {
    demo(s);
    s.check.outcome = Some(Outcome::Failed { name: "Notes.pdf".into(), why: Said::key("paths.open_not_file") });
}

pub fn scenes() -> &'static [super::Scene] {
    &[
        ("licence-check-idle", scene_idle),
        ("licence-check-reading", scene_reading),
        ("licence-check-one", scene_one),
        ("licence-check-own", scene_own),
        ("licence-check-several", scene_several),
        ("licence-check-mixed", scene_mixed),
        ("licence-check-none", scene_none),
        ("licence-check-tag", scene_tag),
        ("licence-check-failed", scene_failed),
    ]
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[shell::Asked {
    what: "a check of a file",
    ask: |s| {
        demo_run(s, "a.wav");
        if let Some(run) = &mut s.check.run {
            run.job = None;
        }
    },
    asks: busy,
    waits: Some("modules.busy_check"),
}];

#[cfg(test)]
mod tests {
    use super::*;
    use crate::engine::protocol::{EngineError, Event};
    #[cfg(not(feature = "appstore"))]
    use crate::i18n::{self, Lang};
    use crate::ui::shell::EngineStatus;
    use crate::ui::{settings, speak};
    use rune::runtime::{Env, Runtime};
    use serde_json::{Value, json};
    use std::path::Path;

    const OWN: u32 = 427193;

    struct Files(PathBuf);

    impl Files {
        fn new(test: &str) -> Files {
            let dir = std::env::temp_dir().join(format!("mimvox-check-{test}-{}", std::process::id()));
            let _ = std::fs::remove_dir_all(&dir);
            std::fs::create_dir_all(&dir).unwrap();
            for name in ["a.wav", "b.wav"] {
                std::fs::write(dir.join(name), b"sound").unwrap();
            }
            Files(dir)
        }

        fn path(&self, name: &str) -> PathBuf {
            self.0.join(name)
        }
    }

    impl Drop for Files {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }

    fn app() -> AppState {
        let mut s = AppState::default();
        speak::scene_idle(&mut s);
        s.shell.set_engine(EngineStatus::Ready { device: None, tts: None, rvc: None });
        s.shell.asked = Some(Vec::new());
        s.settings.open = true;
        s.settings.fold = Some(Section::Check);
        s
    }

    fn asked(s: &AppState, method: &str) -> Vec<Value> {
        let all = s.shell.asked.iter().flatten();
        all.filter(|(asked, _)| asked == method).map(|(_, params)| params.clone()).collect()
    }

    fn replies(s: &mut AppState, result: Result<Value, EngineError>) {
        let id = s.check.run.as_ref().expect("a check runs").req;
        shell::engine_says(s, &EngineMsg::Response { id, result });
    }

    fn says(s: &mut AppState, event: &str, job: &str, data: Value) {
        shell::engine_says(s, &EngineMsg::Event(Event { event: event.into(), job: Some(job.into()), data }));
    }

    fn reading(files: &Files) -> AppState {
        let mut s = app();
        given(&mut s, files.path("a.wav"));
        replies(&mut s, Ok(json!({ "job": "job-7" })));
        assert!(busy(&s));
        s
    }

    fn done(marks: Value, tag: Value, seconds: f32) -> Value {
        let heard = !marks.as_array().unwrap().is_empty();
        json!({ "found": heard || !tag.is_null(), "readable": heard, "licence": null, "tag": tag, "marks": marks, "seconds": seconds })
    }

    fn answer(data: Value) -> Answer {
        let done: WatermarkDone = protocol::parse_result(data).unwrap();
        let short = is_short(done.seconds);
        Answer { name: "a.wav".into(), date: "2026-12-16 14:20".into(), finding: finding(&done), short }
    }

    fn said(words: &Words) -> String {
        let groups = words.groups.iter().flat_map(|g| g.name.iter().chain(&g.parts));
        [&words.title].into_iter().chain(groups).chain(&words.notes).map(|line| format!("{line}\n")).collect()
    }

    fn answered(s: &AppState) -> String {
        match s.check.outcome.as_ref().expect("an outcome") {
            Outcome::Answer(a) => words(a, None).title,
            Outcome::Failed { why, .. } => why.get(),
        }
    }

    fn mark(licence: Value, start: f32, end: f32) -> Value {
        json!({ "licence": licence, "start": start, "end": end })
    }

    #[test]
    fn one_licence_is_named_with_its_parts() {
        let marks = json!([mark(json!("MVX-0427193"), 0.0, 61.4), mark(json!("MVX-0427193"), 3600.0, 3725.0)]);
        let a = answer(done(marks, json!("MVX-0531206"), 4000.0));
        let shown = words(&a, None);
        assert_eq!(shown.title, "The mark in this file names licence MVX-0427193.");
        assert_eq!(shown.groups.len(), 1);
        assert_eq!((shown.groups[0].name.as_deref(), shown.groups[0].licence), (None, Some(427193)));
        assert_eq!(shown.groups[0].parts.as_deref(), Some("Heard here: 0:00–1:01, 1:00:00–1:02:05"));
        assert!(shown.notes.iter().any(|note| note.contains("unread or somebody else's")), "{:?}", shown.notes);
        assert!(!said(&shown).contains("0531206"), "a tag adds nothing to a mark");
        assert_eq!(words(&a, Some(OWN)).title, "The mark in this file names your licence, MVX-0427193.");
        assert_eq!(words(&a, Some(OWN + 1)).title, shown.title);
    }

    const EVIDENCE: &str = "This is evidence, not proof: somebody else can have added the number.";

    #[test]
    fn a_number_is_shown_and_copied_as_evidence() {
        let (one, other) = (json!("MVX-0427193"), json!("MVX-0531206"));
        for (named, numbers) in [
            (true, vec![one.clone()]),
            (true, vec![one.clone(), other]),
            (true, vec![json!(null), one]),
            (false, vec![json!(null)]),
            (false, vec![json!("MVX2-0427193")]),
            (false, vec![]),
        ] {
            let marks =
                numbers.iter().enumerate().map(|(i, n)| mark(n.clone(), i as f32 * 60.0, i as f32 * 60.0 + 60.0));
            let a = answer(done(json!(marks.collect::<Vec<_>>()), json!(null), 260.0));
            for own in [None, Some(OWN)] {
                assert_eq!(said(&words(&a, own)).contains(EVIDENCE), named, "{numbers:?}");
            }
            assert_eq!(copied(&a).contains(EVIDENCE), named, "{numbers:?}");
        }
    }

    #[test]
    fn several_licences_are_each_named_with_their_parts() {
        let marks = json!([
            mark(json!("MVX-0427193"), 0.0, 60.0),
            mark(json!("MVX-0531206"), 60.0, 120.0),
            mark(json!("MVX-0427193"), 130.0, 190.0),
            mark(json!(null), 200.0, 260.0),
        ]);
        let shown = words(&answer(done(marks, json!(null), 260.0)), Some(OWN));
        assert_eq!(shown.title, t("check.several"));
        let rows: Vec<_> =
            shown.groups.iter().map(|g| (g.name.clone().unwrap(), g.parts.clone().unwrap(), g.licence)).collect();
        let row = |name: &str, parts: &str, licence| (name.to_owned(), format!("Heard here: {parts}"), licence);
        assert_eq!(
            rows,
            [
                row("Your licence, MVX-0427193", "0:00–1:00, 2:10–3:10", Some(427193)),
                row("Licence MVX-0531206", "1:00–2:00", Some(531206)),
                row("Without a commercial licence", "3:20–4:20", None),
            ]
        );
    }

    #[test]
    fn a_mark_without_a_licence_says_so() {
        let shown = words(&answer(done(json!([mark(json!(null), 0.0, 90.0)]), json!("MVX-0427193"), 90.0)), None);
        assert_eq!(shown.title, "The mark in this file names no commercial licence.");
        assert!(shown.groups[0].licence.is_none() && !said(&shown).contains("MVX"));
    }

    #[test]
    fn a_number_this_version_cannot_read_is_not_shown() {
        for odd in [
            "MVX-0000000",
            "MVX-42",
            "MVX-04271930",
            "MVX2-0427193",
            "",
            "MVX-+427193",
            "mvx-0427193",
            "MVX-1048576",
            "MVX-9999999",
        ] {
            let shown = words(&answer(done(json!([mark(json!(odd), 0.0, 90.0)]), json!(null), 90.0)), None);
            assert_eq!(
                shown.title, "This file has a Mimvox mark. This version of Mimvox cannot read its licence number.",
                "{odd}"
            );
            assert!(shown.groups[0].licence.is_none() && !said(&shown).contains("MVX"), "{odd}");
        }
    }

    #[test]
    fn the_shared_number_of_the_app_store_is_explained() {
        let shown = |n: u32| {
            let marks = json!([mark(json!(mimvox_licence::label(n)), 0.0, 60.0)]);
            let a = answer(done(marks, json!(null), 60.0));
            words(&a, None).notes.iter().any(|note| note.starts_with("MVX-1048575 is shared by"))
        };
        assert!(shown(mimvox_licence::APP_STORE_NUMBER) && !shown(427193));
    }

    #[test]
    fn the_largest_number_is_a_licence() {
        assert_eq!(number(&mimvox_licence::label(mimvox_licence::MAX_NUMBER)), Some(mimvox_licence::MAX_NUMBER));
    }

    #[test]
    fn an_unread_number_is_not_called_another_licence() {
        let unread = mark(json!("MVX2-0427193"), 60.0, 120.0);
        for known in [json!("MVX-0427193"), json!(null)] {
            let marks = json!([mark(known.clone(), 0.0, 60.0), unread]);
            let shown = words(&answer(done(marks, json!(null), 260.0)), None);
            assert_eq!(shown.title, "Parts of this file have a Mimvox mark.", "{known}");
            assert_eq!(shown.groups.len(), 2);
        }
        let marks = json!([mark(json!("MVX-0427193"), 0.0, 60.0), unread, mark(json!(null), 120.0, 180.0)]);
        assert_eq!(words(&answer(done(marks, json!(null), 260.0)), None).title, t("check.several"));
    }

    #[test]
    fn a_file_name_cannot_write_a_line_of_the_answer() {
        let name = "a\r\nMade with Mimvox under licence MVX-0000001.\u{2028}\u{202e}b\u{2066}\u{85}.wav";
        let mut s = app();
        given(&mut s, PathBuf::from(name));
        let Some(Outcome::Failed { name: shown, .. }) = &s.check.outcome else { panic!() };
        let mut a = answer(done(json!([]), json!(null), 90.0));
        a.name = shown.clone();
        let lines = copied(&a).lines().count();
        a.name = "a.wav".into();
        assert_eq!(lines, copied(&a).lines().count());
        let odd = |c: char| c.is_control() || "\u{2028}\u{202e}\u{2066}".contains(c);
        assert!(!shown.contains(odd), "{shown:?}");
        assert!(shown.starts_with('a') && shown.ends_with(".wav"));
        let rt = window(s);
        assert!(!rt.elements().iter().any(|e| e.text.as_ref().is_some_and(|said| said.contains(odd))));
    }

    #[test]
    fn hundreds_of_parts_leave_the_note_and_the_buttons_in_sight() {
        let parts: Vec<Value> =
            (0..300).map(|i| mark(json!("MVX-0427193"), i as f32 * 60.0, i as f32 * 60.0 + 30.0)).collect();
        let mut s = app();
        s.check.outcome = Some(Outcome::Answer(answer(done(json!(parts), json!(null), 18000.0))));
        let Some(Outcome::Answer(a)) = &s.check.outcome else { panic!() };
        let copy = copied(a);
        assert_eq!(copy.matches('–').count(), 300, "the copy keeps every part");
        assert!(copy.contains("4:59:00–4:59:30"));
        let rt = window(s);
        let all = rt.elements();
        let top = |test: &dyn Fn(&rune::runtime::ElementInfo) -> bool| {
            all.iter().find(|e| test(e)).map(|e| e.rect[1]).expect("drawn")
        };
        let key = |key: &'static str| top(&|e| e.key.as_deref() == Some(key));
        assert!(top(&|e| e.text.as_deref() == Some(EVIDENCE)) < key("check-group-0"));
        let note = top(&|e| e.text.as_deref() == Some(&t("check.limits")));
        assert!(note < key("check-group-0"), "the note is above the parts");
        if !crate::flavour::APP_STORE {
            assert!((key("check-valid-427193") - key("check-group-0")).abs() < 2.0);
        }
        assert!(key("check-copy") < 620.0, "{}", key("check-copy"));
        assert!(shows(&rt, "Parts in all: 300. The copied answer has every one."));
    }

    #[test]
    fn a_mark_whose_parts_are_missing_is_still_a_mark() {
        let data = json!({ "found": true, "readable": true, "tag": null, "marks": [], "seconds": 90 });
        let shown = words(&answer(data), None);
        assert_eq!(shown.title, t("check.unreadable"));
    }

    #[test]
    fn a_tag_alone_is_never_a_proof() {
        for tag in ["MVX-0427193", "MVX-0427193, MVX-0531206"] {
            let shown = words(&answer(done(json!([]), json!(tag), 90.0)), Some(OWN));
            assert_eq!(shown.title, t("check.tag_only"));
            assert!(shown.groups.is_empty(), "no number is linked");
            assert!(shown.notes.contains(&t("check.tag_why")));
            let all = said(&shown);
            assert!(!all.contains("your") && !all.contains("under licence"), "{all}");
            let mut s = app();
            s.check.outcome = Some(Outcome::Answer(answer(done(json!([]), json!(tag), 90.0))));
            let Some(Outcome::Answer(a)) = &s.check.outcome else { panic!() };
            let copy = copied(a);
            assert!(!copy.contains("MVX"), "anybody can write a number into a tag: {copy}");
            let rt = window(s);
            assert!(shows(&rt, &t("check.tag_only")));
            assert!(!rt.elements().iter().any(|e| e.text.as_ref().is_some_and(|said| said.contains("MVX"))));
        }
    }

    #[test]
    fn an_unknown_tag_makes_no_false_statement() {
        for tag in
            [json!("several"), json!("MVX-0427193 and more"), json!("MVX-0427193, more"), json!(["x"]), json!(null)]
        {
            let data = json!({ "found": true, "readable": false, "tag": tag, "marks": [], "seconds": 90 });
            let shown = words(&answer(data), None);
            assert_eq!(shown.title, t("check.tag_only"), "{tag}");
            let all = said(&shown);
            assert!(!all.contains("MVX") && !all.contains(&t("check.no_licence")), "{tag}: {all}");
        }
    }

    #[test]
    fn nothing_found_does_not_say_that_mimvox_was_not_used() {
        let long = words(&answer(done(json!([]), json!(null), 60.0)), None);
        assert_eq!(long.title, "No Mimvox mark found.");
        assert_eq!(long.notes, [tf("check.none_why", &[("version", &LAST_UNMARKED)])]);
        let short = words(&answer(done(json!([]), json!(null), 59.0)), None);
        assert_eq!(short.notes, [long.notes[0].clone(), t("check.short")]);
        assert!(!is_short(0.0), "a length the engine does not know");
    }

    #[test]
    fn the_last_version_without_the_mark_is_a_release() {
        let changelog =
            std::fs::read_to_string(Path::new(env!("CARGO_MANIFEST_DIR")).join("../../CHANGELOG.md")).unwrap();
        assert!(changelog.lines().any(|line| line == format!("## {LAST_UNMARKED}")));
    }

    #[test]
    #[cfg(not(feature = "appstore"))]
    fn the_copied_answer_says_what_the_screen_says() {
        let _heavy = super::super::CPU_HEAVY.read().unwrap_or_else(|e| e.into_inner());
        for lang in Lang::ALL {
            i18n::set_for_thread(lang);
            for (name, scene) in scenes() {
                let mut s = AppState::default();
                scene(&mut s);
                let Some(Outcome::Answer(a)) = &s.check.outcome else { continue };
                let text = copied(a);
                let version = env!("CARGO_PKG_VERSION");
                for part in [&a.name, &a.date, version, &words(a, None).title] {
                    assert!(text.contains(part), "{} {name}: no {part} in {text}", lang.code());
                }
                let own = licence::number(&s).is_some();
                let rt = window(s);
                let shown: Vec<String> = rt.elements().into_iter().filter_map(|e| e.text).collect();
                let body = text.lines().skip_while(|line| !line.is_empty()).filter(|line| !line.is_empty());
                for line in body.filter(|line| !line.contains(PAGE) && line.matches('–').count() <= PARTS_ON_SCREEN) {
                    let same = shown.iter().any(|shown| shown == line);
                    assert!(same || own && line.contains("MVX-0427193"), "{} {name}: {line}", lang.code());
                }
            }
        }
    }

    #[test]
    fn your_licence_is_a_number_for_whoever_reads_the_copy() {
        let mut s = AppState::default();
        scene_own(&mut s);
        let rt = window(s);
        assert!(shows(&rt, &tf("check.licence_own", &[("number", &"MVX-0427193")])));
        let Some(Outcome::Answer(a)) = &rt.state.check.outcome else { panic!() };
        assert!(copied(a).contains("The mark in this file names licence MVX-0427193."));
    }

    #[test]
    #[cfg(feature = "appstore")]
    fn the_store_build_links_to_no_page_of_ours() {
        assert_eq!(page(427193), None);
    }

    #[test]
    #[cfg(not(feature = "appstore"))]
    fn only_a_number_from_the_sound_has_a_page() {
        assert_eq!(page(427193).as_deref(), Some("https://hevlich.com/mimvox/licence/MVX-0427193"));
        for (scene, links) in [
            (scene_one as fn(&mut AppState), 1),
            (scene_several, 2),
            (scene_none, 0),
            (scene_tag, 0),
            (scene_failed, 0),
        ] {
            let mut s = AppState::default();
            scene(&mut s);
            let rt = window(s);
            let found = rt.elements().iter().filter(|e| is(e.key.as_deref(), "check-valid-")).count();
            assert_eq!(found, links);
        }
    }

    #[cfg(not(feature = "appstore"))]
    fn is(key: Option<&str>, start: &str) -> bool {
        key.is_some_and(|key| key.starts_with(start))
    }

    fn window(s: AppState) -> Runtime<AppState> {
        let text = rune::text::TextSystem::new(&[crate::NOTO_REGULAR, crate::NOTO_BOLD], ("Noto Sans", "Noto Sans"));
        let mut rt = Runtime::with_text(s, super::super::view, (1040.0, 900.0), Env::new(true, 1.0), text);
        settle(&mut rt);
        rt
    }

    fn settle(rt: &mut Runtime<AppState>) {
        rt.frame(0.0);
        for _ in 0..40 {
            if !rt.frame(0.1) {
                break;
            }
        }
    }

    fn shows(rt: &Runtime<AppState>, said: &str) -> bool {
        rt.elements().iter().any(|e| e.text.as_deref() == Some(said))
    }

    fn middle(rt: &Runtime<AppState>, key: &str) -> Option<(f32, f32)> {
        let all = rt.elements();
        let rect = all.iter().find(|e| e.key.as_deref() == Some(key))?.rect;
        Some((rect[0] + rect[2] / 2.0, rect[1] + rect[3] / 2.0))
    }

    #[test]
    fn the_section_is_there_in_both_modes_and_without_a_licence_or_a_key() {
        let cases: [super::super::Scene; 4] = [
            ("without a key", licence::without_key),
            ("without a licence", |s| {
                licence::demo(s, true, false);
                licence::without_licence(s);
            }),
            ("personal", |s| licence::demo(s, true, false)),
            ("commercial", |s| licence::demo(s, true, true)),
        ];
        for (case, set) in cases {
            let files = Files::new("modes");
            let mut s = app();
            set(&mut s);
            let mut rt = window(s);
            assert!(middle(&rt, "check-choose").is_some(), "{case}");
            given(&mut rt.state, files.path("a.wav"));
            assert_eq!(asked(&rt.state, "watermark.read").len(), 1, "{case}");
        }
    }

    #[test]
    fn a_file_dropped_on_the_row_is_read() {
        let files = Files::new("drop");
        for fold in [Some(Section::Check), None] {
            let mut s = app();
            s.settings.fold = fold;
            let mut rt = window(s);
            let at = middle(&rt, Section::Check.key());
            rt.drop_files(vec![files.path("a.wav")], at);
            settle(&mut rt);
            let read = asked(&rt.state, "watermark.read");
            assert_eq!(read.len(), 1, "{fold:?}");
            assert!(read[0]["path"].as_str().unwrap().ends_with("a.wav"));
            assert_eq!(rt.state.settings.fold, Some(Section::Check), "the row opens");
            assert_eq!(rt.state.screen, crate::state::Screen::Speak, "the window's own drop stays out of it");
            assert!(rt.state.settings.last_dirty || fold.is_some(), "saved for the next start");
            rt.click("settings-close");
            settle(&mut rt);
            settings::open(&mut rt.state);
            assert_eq!(rt.state.settings.fold, Some(Section::Check), "Settings opens on it again");
        }
    }

    #[test]
    fn of_several_dropped_files_the_first_is_read_and_the_rest_are_spoken_of() {
        let files = Files::new("many");
        let mut rt = window(app());
        let at = middle(&rt, Section::Check.key());
        rt.drop_files(vec![files.path("a.wav"), files.path("b.wav")], at);
        settle(&mut rt);
        let toast = "One file is checked at a time. Drop the others afterwards.";
        assert_eq!(asked(&rt.state, "watermark.read").len(), 1);
        assert_eq!(rt.state.check.run.as_ref().unwrap().name, "a.wav");
        let said = |rt: &Runtime<AppState>, text: &str| rt.state.shell.toasts.iter().filter(|s| s.text == text).count();
        assert_eq!((said(&rt, toast), said(&rt, &t("check.busy"))), (1, 0));
    }

    #[test]
    fn a_second_file_waits_for_the_first() {
        let files = Files::new("second");
        let mut s = app();
        given(&mut s, files.path("a.wav"));
        given(&mut s, files.path("b.wav"));
        replies(&mut s, Ok(json!({ "job": "job-7" })));
        let mut rt = window(s);
        let at = middle(&rt, Section::Check.key());
        rt.drop_files(vec![files.path("b.wav")], at);
        settle(&mut rt);
        let s = &mut rt.state;
        assert_eq!(asked(s, "watermark.read").len(), 1);
        assert!(s.shell.toasts.iter().any(|shown| shown.text == t("check.busy")));
        assert_eq!(s.check.run.as_ref().unwrap().name, "a.wav");
        says(s, "watermark.done", "job-7", done(json!([]), json!(null), 90.0));
        given(s, files.path("b.wav"));
        assert_eq!(asked(s, "watermark.read").len(), 2, "free again");
        assert!(s.check.outcome.is_none(), "the old answer is not beside the new file");
    }

    #[test]
    fn progress_is_shown_and_never_taken_from_another_job() {
        let files = Files::new("progress");
        let mut s = reading(&files);
        says(&mut s, "watermark.progress", "job-7", json!({ "stage": "read", "pct": 34 }));
        assert_eq!(summary(&s), "Checking… 34 %");
        says(&mut s, "watermark.progress", "job-8", json!({ "stage": "search", "pct": 70 }));
        says(&mut s, "watermark.done", "job-8", done(json!([]), json!(null), 90.0));
        assert_eq!(summary(&s), "Checking… 34 %");
        let mut rt = window(s);
        assert!(shows(&rt, &t("check.listening")) && middle(&rt, "check-cancel").is_some());
        let bar = rt.elements().into_iter().find(|e| e.role == "progressbar").expect("a bar a screen reader finds");
        assert_eq!(bar.label.as_deref(), Some("Checking… 34 %"));
        says(&mut rt.state, "watermark.progress", "job-7", json!({ "stage": "search", "pct": 70 }));
        let rt = window(std::mem::take(&mut rt.state));
        assert!(shows(&rt, &t("check.searching")));
    }

    #[test]
    fn cancelling_goes_back_to_the_start() {
        let files = Files::new("cancel");
        for early in [true, false] {
            let mut s = if early { app() } else { reading(&files) };
            if early {
                given(&mut s, files.path("a.wav"));
                cancel(&mut s);
                assert!(asked(&s, "watermark.cancel").is_empty(), "nobody else's check is stopped");
                replies(&mut s, Ok(json!({ "job": "job-7" })));
            } else {
                cancel(&mut s);
                cancel(&mut s);
            }
            assert_eq!(asked(&s, "watermark.cancel"), [json!({ "job": "job-7" })]);
            assert!(busy(&s), "until the engine says that it ended");
            says(&mut s, "watermark.error", "job-7", json!({ "code": "cancelled", "message": "Cancelled." }));
            assert!(!busy(&s) && s.check.outcome.is_none() && s.shell.toasts.is_empty());
        }
    }

    #[test]
    fn a_check_that_somebody_else_cancelled_says_so() {
        let mut s = reading(&Files::new("cancelled"));
        let data = json!({ "code": "cancelled", "message": "The check of the file was cancelled." });
        says(&mut s, "watermark.error", "job-7", data);
        assert_eq!(answered(&s), "The check of the file was cancelled.");
    }

    #[test]
    fn the_answer_waits_in_settings() {
        let files = Files::new("waits");
        let mut rt = window(reading(&files));
        rt.click("settings-close");
        settle(&mut rt);
        assert!(!rt.state.settings.open && busy(&rt.state), "it goes on");
        says(&mut rt.state, "watermark.progress", "job-7", json!({ "stage": "read", "pct": 40 }));
        says(&mut rt.state, "watermark.done", "job-7", done(json!([mark(json!(null), 0.0, 90.0)]), json!(null), 90.0));
        assert!(rt.state.shell.toasts.iter().any(|shown| shown.text == t("check.ended")));
        rt.state.settings.last = Some(Section::Check);
        settings::open(&mut rt.state);
        let rt = window(std::mem::take(&mut rt.state));
        assert!(shows(&rt, &t("check.no_licence")));

        let mut s = reading(&files);
        says(&mut s, "watermark.done", "job-7", done(json!([]), json!(null), 90.0));
        assert!(s.shell.toasts.is_empty(), "nothing to say to whoever sees the answer");
    }

    #[test]
    fn an_engine_that_goes_away_ends_the_check() {
        let files = Files::new("engine");
        let ends: [fn(&mut AppState); 3] = [shell::restart_engine, shell::stop_engine, |s| {
            shell::engine_says(s, &EngineMsg::Exited { code: Some(1), stderr_tail: String::new() })
        }];
        for end in ends {
            let mut s = reading(&files);
            end(&mut s);
            assert!(!busy(&s));
            assert_eq!(answered(&s), t("check.engine_stopped"));
            says(&mut s, "watermark.done", "job-7", done(json!([]), json!(null), 90.0));
            assert_eq!(answered(&s), t("check.engine_stopped"), "an answer of the old engine");
            given(&mut s, files.path("a.wav"));
            assert!(busy(&s));
        }
    }

    #[test]
    fn what_goes_wrong_is_said_in_words() {
        let files = Files::new("wrong");
        for sentence in ["This file has no audio track.", "This file cannot be read as audio or video."] {
            let mut s = app();
            given(&mut s, files.path("a.wav"));
            replies(&mut s, Err(EngineError::new("bad_request", sentence)));
            assert_eq!((answered(&s).as_str(), busy(&s)), (sentence, false));
            let mut s = reading(&files);
            says(&mut s, "watermark.error", "job-7", json!({ "code": "bad_request", "message": sentence }));
            assert_eq!((answered(&s).as_str(), busy(&s)), (sentence, false));
        }
        let mut s = reading(&files);
        says(&mut s, "watermark.error", "job-7", json!({ "code": "internal", "message": "ValueError: x" }));
        assert_eq!(answered(&s), t("check.not_done"));
        let mut s = reading(&files);
        says(&mut s, "watermark.done", "job-7", json!({ "found": true }));
        assert_eq!((answered(&s), busy(&s)), (t("errors.bad_response"), false));
        let mut s = app();
        given(&mut s, files.path("a.wav"));
        replies(&mut s, Ok(json!({})));
        assert!(t("errors.bad_response").starts_with(&answered(&s)) && !busy(&s), "{}", answered(&s));

        for (name, why) in [("gone.wav", "paths.open_failed"), ("", "paths.open_not_file")] {
            let mut s = app();
            given(&mut s, files.path(name));
            assert_eq!(answered(&s), t(why), "{name}");
            assert!(asked(&s, "watermark.read").is_empty());
        }

        let mut s = app();
        s.shell.asked = None;
        given(&mut s, files.path("a.wav"));
        assert_eq!((answered(&s), busy(&s)), (t("voices.engine_not_running"), false));
    }

    #[test]
    #[ignore = "needs the engine's Python environment: MIMVOX_TEST_PYTHON"]
    fn the_real_engine_reads_a_marked_file() {
        use crate::engine::{EngineClient, EngineConfig};
        use std::sync::{Arc, mpsc};
        let python = std::env::var("MIMVOX_TEST_PYTHON").expect("MIMVOX_TEST_PYTHON").replace('\\', "/");
        let files = Files::new("real");
        let src = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../engine/src");
        let make = r#"
import sys
from pathlib import Path
sys.path[:0] = [sys.argv[1], str(Path(sys.argv[1]).parent / "tests")]
import soundfile as sf
from mimvox_engine import audio_util, loudmark
from test_loudmark import voice
rate = loudmark.SR
for name, number in (("marked.wav", 427193), ("plain.wav", None)):
    x = voice(40)
    sf.write(Path(sys.argv[2]) / name, x if number is None else loudmark.add(x, rate, number), rate)
audio_util.write_wav(Path(sys.argv[2]) / "tagged.wav", voice(20).T, rate, ai_generated=True)
"#;
        let status = std::process::Command::new(&python).args(["-c", make]).arg(&src).arg(&files.0).status().unwrap();
        assert!(status.success());
        std::fs::write(files.path("runtime.toml"), format!("[python]\nengine = \"{python}\"\n")).unwrap();
        std::fs::create_dir_all(files.path("data")).unwrap();
        let full = |path: PathBuf| FullPath::full(path).unwrap();
        let cfg = EngineConfig {
            runtime_toml: full(files.path("runtime.toml")),
            engine_src: full(src),
            data_dir: full(files.path("data")),
        };
        let (tx, rx) = mpsc::channel();
        let client = EngineClient::spawn(&cfg, Arc::new(move |_, msg| drop(tx.send(msg)))).unwrap();
        let mut s = app();
        s.shell.asked = None;
        s.engine = Some(Arc::new(client));
        for (name, title) in [
            ("marked.wav", "The mark in this file names licence MVX-0427193.".to_owned()),
            ("plain.wav", t("check.none")),
            ("tagged.wav", t("check.tag_only")),
            ("a.wav", "This file cannot be read as audio or video.".to_owned()),
        ] {
            given(&mut s, files.path(name));
            let mut seen = 0.0_f32;
            while busy(&s) {
                let msg = rx.recv_timeout(std::time::Duration::from_secs(120)).expect("the engine answers");
                shell::engine_says(&mut s, &msg);
                seen = s.check.run.as_ref().map_or(seen, |run| run.pct.max(seen));
            }
            assert_eq!(answered(&s), title, "{name}");
            assert!(name != "marked.wav" || seen > 0.0, "no progress");
        }
        s.engine.take().unwrap().shutdown();
    }
}
