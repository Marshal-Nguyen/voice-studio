//! Speak's and Redub's Results across restarts.

use super::components::Button;
use super::components::Tone;
use super::redub::Redub;
use super::shell;
use super::speak::Take;
use super::theme::Palette;
use super::trash::Kind;
use crate::engine::EngineMsg;
use crate::engine::path::FullPath;
use crate::engine::protocol::{self, OutputEntry, OutputsPage};
use crate::i18n::{t, tf};
use crate::state::AppState;
use rune::El;
use serde_json::Value;
use std::path::{Path, PathBuf};

pub const PAGE: u32 = 50;

#[derive(Default)]
struct Listing {
    /// The `outputs.list` request waiting for its answer, and whether it asks for older results.
    req: Option<(u64, bool)>,
    listed: bool,
    /// The engine has older results than the ones loaded.
    more: bool,
}

#[derive(Default)]
pub struct HistoryState {
    speak: Listing,
    redub: Listing,
    /// `outputs.play` requests waiting for their answer: (request id, list, result id).
    play: Vec<(u64, Kind, u64)>,
    /// Opening Speak or Redub asks its list again, so files deleted on disk leave it.
    seen_screen: Option<crate::state::Screen>,
}

impl HistoryState {
    fn listing(&mut self, kind: Kind) -> &mut Listing {
        match kind {
            Kind::Speak => &mut self.speak,
            Kind::Redub => &mut self.redub,
        }
    }

    fn get(&self, kind: Kind) -> &Listing {
        match kind {
            Kind::Speak => &self.speak,
            Kind::Redub => &self.redub,
        }
    }
}

fn kind_str(kind: Kind) -> &'static str {
    match kind {
        Kind::Speak => "speak",
        Kind::Redub => "redub",
    }
}

pub fn now_unix() -> f64 {
    std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0.0, |d| d.as_secs_f64())
}

pub fn has_older(s: &AppState, kind: Kind) -> bool {
    s.history.get(kind).more
}

fn request(s: &mut AppState, kind: Kind, before: Option<f64>) {
    let (m, p) = protocol::outputs_list(kind_str(kind), PAGE, before);
    let req = shell::request(s, m, p);
    let l = s.history.listing(kind);
    l.req = req.map(|r| (r, before.is_some()));
    l.listed = true;
}

/// Does nothing while a page of this list is on its way.
pub fn refresh(s: &mut AppState, kind: Kind) {
    if s.history.get(kind).req.is_none() && shell::engine_ready(s) {
        request(s, kind, None);
    }
}

pub fn loading(s: &AppState, kind: Kind) -> bool {
    s.history.get(kind).req.is_some()
}

pub fn refresh_button(s: &AppState, p: Palette, kind: Kind) -> El {
    let b = super::components::icon_button(
        p,
        &format!("{}-refresh", kind_str(kind)),
        &super::components::icons::REFRESH,
        &t("history.reload"),
        move |s| refresh(s, kind),
    );
    if loading(s, kind) { b.opacity(0.5) } else { b }
}

pub fn show_older(s: &mut AppState, kind: Kind) {
    if s.history.get(kind).req.is_some() {
        return;
    }
    let oldest = match kind {
        Kind::Speak => s.speak.takes.iter().map(|t| t.created).filter(|c| *c > 0.0).fold(f64::INFINITY, f64::min),
        Kind::Redub => s.redub.history.iter().map(|r| r.created).filter(|c| *c > 0.0).fold(f64::INFINITY, f64::min),
    };
    request(s, kind, oldest.is_finite().then_some(oldest));
}

pub fn older_button(s: &AppState, p: Palette, kind: Kind) -> El {
    let loading = s.history.get(kind).req.is_some_and(|(_, older)| older);
    Button::new(if loading { t("history.loading") } else { t("history.show_older") })
        .ghost()
        .small()
        .key(format!("{}-older", kind_str(kind)))
        .disabled(loading)
        .on_press(move |s| show_older(s, kind))
        .build(p)
}

pub fn settle(s: &mut AppState) -> bool {
    if s.shell.scripted() || !shell::engine_ready(s) {
        return false;
    }
    if s.history.seen_screen != Some(s.screen) {
        s.history.seen_screen = Some(s.screen);
        let kind = match s.screen {
            crate::state::Screen::Speak => Some(Kind::Speak),
            crate::state::Screen::Redub => Some(Kind::Redub),
            _ => None,
        };
        if let Some(k) = kind {
            let l = s.history.listing(k);
            if l.req.is_none() {
                l.listed = false;
            }
        }
    }
    for kind in [Kind::Speak, Kind::Redub] {
        if !s.history.get(kind).listed {
            request(s, kind, None);
        }
    }
    false
}

fn playable_now(play: &Path) -> bool {
    play.extension().is_some_and(|e| e.eq_ignore_ascii_case("wav")) && FullPath::full(play).is_ok_and(|p| p.is_file())
}

/// When the result has no WAV to play (playback WAVs are emptied at every engine start), asks the engine for one
/// and returns true; the answer plays it. False when it can play at once.
pub fn fetch_play(s: &mut AppState, kind: Kind, id: u64, file: &Path, play: &Path) -> bool {
    if playable_now(play) {
        return false;
    }
    let Some(file) = FullPath::full(file).ok().filter(|f| f.is_file() || s.shell.scripted()) else {
        drop_result(s, kind, id);
        shell::toast(s, Tone::Warning, t("history.file_deleted"));
        return true;
    };
    if s.history.play.iter().any(|(_, k, i)| *k == kind && *i == id) {
        return true;
    }
    let (m, p) = protocol::outputs_play(&file);
    match shell::request(s, m, p) {
        Some(req) => s.history.play.push((req, kind, id)),
        None => shell::toast(s, Tone::Danger, shell::engine_down(s, t("history.play_no_engine"))),
    }
    true
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    match msg {
        EngineMsg::Ready(_) => {
            for kind in [Kind::Speak, Kind::Redub] {
                let l = s.history.listing(kind);
                l.listed = false;
                l.req = None;
            }
            s.history.play.clear();
        }
        EngineMsg::Exited { .. } => {
            s.history.speak.req = None;
            s.history.redub.req = None;
            s.history.play.clear();
        }
        EngineMsg::Response { id, result } => {
            for kind in [Kind::Speak, Kind::Redub] {
                if let Some((_, older)) = s.history.get(kind).req.filter(|(r, _)| r == id) {
                    s.history.listing(kind).req = None;
                    match result.clone().and_then(protocol::parse_result::<OutputsPage>) {
                        Ok(page) => apply(s, kind, page, older),
                        Err(e) if older => {
                            let why = super::errors::say_or(&e, &t("history.try_again"));
                            shell::toast(s, Tone::Danger, tf("history.older_failed", &[("why", &why)]))
                        }
                        Err(_) => {}
                    }
                    return;
                }
            }
            if let Some(i) = s.history.play.iter().position(|(r, ..)| r == id) {
                let (_, kind, item) = s.history.play.remove(i);
                match result {
                    Ok(v) => {
                        let Some(path) =
                            v.get("path_play").and_then(Value::as_str).filter(|p| !p.is_empty()).map(PathBuf::from)
                        else {
                            return;
                        };
                        if !playable_now(&path) {
                            shell::toast(s, Tone::Danger, t("history.play_failed_retry"));
                            return;
                        }
                        set_play(s, kind, item, path);
                        match kind {
                            Kind::Speak => super::speak::toggle_take(s, item),
                            Kind::Redub => super::redub::play_result(s, item),
                        }
                    }
                    Err(e) if e.code == "not_found" => {
                        drop_result(s, kind, item);
                        shell::toast(s, Tone::Warning, t("history.file_deleted"));
                    }
                    Err(e) => {
                        let why = super::errors::say_or(e, &t("history.try_again"));
                        shell::toast(s, Tone::Danger, tf("history.play_failed", &[("why", &why)]));
                    }
                }
            }
        }
        EngineMsg::Event(_) => {}
    }
}

pub fn drop_result(s: &mut AppState, kind: Kind, id: u64) {
    match kind {
        Kind::Speak => s.speak.takes.retain(|t| t.id != id),
        Kind::Redub => s.redub.history.retain(|r| r.id != id),
    }
}

fn set_play(s: &mut AppState, kind: Kind, id: u64, path: PathBuf) {
    match kind {
        Kind::Speak => {
            if let Some(t) = s.speak.takes.iter_mut().find(|t| t.id == id) {
                t.play = path;
            }
        }
        Kind::Redub => {
            if let Some(r) = s.redub.history.iter_mut().find(|r| r.id == id) {
                r.play = path;
            }
        }
    }
}

fn same_file(a: &Path, b: &Path) -> bool {
    a == b || (a.file_name().is_some() && a.file_name() == b.file_name())
}

/// A result already shown keeps its card; the list is sorted newest first. A fresh list (not `older`) also drops
/// results whose file is gone.
pub fn apply(s: &mut AppState, kind: Kind, page: OutputsPage, older: bool) {
    s.history.listing(kind).more = page.more;
    match kind {
        Kind::Speak => {
            let mut list = std::mem::take(&mut s.speak.takes);
            if !older {
                list.retain(|t| FullPath::full(&t.path).is_ok_and(|p| p.is_file()) || s.shell.scripted());
            }
            for e in page.results {
                if !list.iter().any(|t| same_file(&t.path, &e.path)) {
                    let id = s.speak.new_take_id();
                    list.push(Take::from_entry(id, e));
                }
            }
            list.sort_by(|a, b| b.created.total_cmp(&a.created));
            s.speak.takes = list;
        }
        Kind::Redub => {
            let mut list = std::mem::take(&mut s.redub.history);
            if !older {
                list.retain(|r| FullPath::full(&r.path).is_ok_and(|p| p.is_file()) || s.shell.scripted());
            }
            for e in page.results {
                if !list.iter().any(|r| same_file(&r.path, &e.path)) {
                    let id = s.redub.new_id();
                    list.push(Redub::from_entry(id, e));
                }
            }
            list.sort_by(|a, b| b.created.total_cmp(&a.created));
            s.redub.history = list;
        }
    }
}

pub fn scene_page(s: &mut AppState, kind: Kind, entries: Vec<OutputEntry>, more: bool) {
    apply(s, kind, OutputsPage { results: entries, more }, false);
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[
    shell::Asked {
        what: "the results",
        ask: |s| s.history.speak.req = Some((7, false)),
        asks: |s| s.history.speak.req.is_some(),
        waits: None,
    },
    shell::Asked {
        what: "a result to play",
        ask: |s| s.history.play.push((7, Kind::Speak, 1)),
        asks: |s| !s.history.play.is_empty(),
        waits: None,
    },
];
