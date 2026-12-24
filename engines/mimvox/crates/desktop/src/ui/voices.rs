//! Voices screen: list, create, rename, delete and select the active voice.

use std::collections::HashMap;

use rune::{Cx, El, ScrollSpec, TextEdit, col, el, row, text, text_input};
use serde_json::{Value, json};

use crate::engine::EngineMsg;
use crate::i18n::{t, tf, tn};
use crate::state::{AppState, Screen};
use crate::ui::components::{self, Button, Tone};
use crate::ui::licence::{self, Item, Pick};
use crate::ui::shell::{self, VoiceInfo};
use crate::ui::theme::{self, Palette, radius, ty};

use self::kit::BtnKind;

#[derive(Debug)]
enum Tag {
    Create,
    Rename,
    Origin,
    Delete(String),
    Export(Box<crate::ui::handoff::Export>),
}

/// The file a voice is saved to, as the engine names it.
pub const FILE_EXT: &str = "mimvoice";

pub struct Renaming {
    pub id: String,
    pub edit: TextEdit,
}

pub struct VoicesState {
    pub error: Option<String>,
    pub new_name: TextEdit,
    pub renaming: Option<Renaming>,
    pub confirm_delete: Option<String>,
    pending: HashMap<u64, Tag>,
    last_screen: Option<Screen>,
    /// The voice saved in settings is re-selected once, when the first list arrives.
    restore: Option<String>,
    pub refclip: crate::ui::refclip::RefState,
}

impl Default for VoicesState {
    fn default() -> Self {
        VoicesState {
            error: None,
            new_name: TextEdit::new(""),
            renaming: None,
            confirm_delete: None,
            pending: HashMap::new(),
            last_screen: None,
            restore: crate::ui::onboarding::saved_active_voice(),
            refclip: Default::default(),
        }
    }
}

pub(super) fn saving(s: &AppState) -> bool {
    !s.voices.pending.is_empty()
}

/// Without an engine the user sees an error.
fn send(s: &mut AppState, tag: Tag, method: &str, params: Value) -> bool {
    match shell::request(s, method, params) {
        Some(id) => {
            s.voices.pending.insert(id, tag);
            true
        }
        None => {
            s.voices.error = Some(shell::engine_down(s, t("voices.engine_not_running")));
            false
        }
    }
}

pub fn active_voice(s: &AppState) -> Option<&str> {
    s.shell.active_voice.as_deref()
}

pub fn active_voice_info(s: &AppState) -> Option<&VoiceInfo> {
    shell::active_voice(s)
}

pub fn voice_name<'a>(s: &'a AppState, id: &str) -> Option<&'a str> {
    s.shell.voices.iter().find(|v| v.id == id).map(|v| v.name.as_str())
}

pub fn select(s: &mut AppState, id: &str) {
    let greyed = s.shell.voices.iter().any(|v| v.id == id && licence::personal_only(s, Item::Voice(v)).is_some());
    if s.shell.active_voice.as_deref() == Some(id) || greyed || licence::asks_origin(s, id, Pick::Active) {
        return;
    }
    s.shell.active_voice = Some(id.to_string());
    crate::ui::onboarding::save_active_voice(Some(id));
}

/// The user's word for a voice that does not tell where it comes from. False when the engine did not get it.
pub fn set_origin(s: &mut AppState, id: &str, designed: bool) -> bool {
    let designed_by = if designed { "unknown" } else { "none" };
    if !send(s, Tag::Origin, "voices.rename", json!({ "id": id, "designed_by": designed_by })) {
        shell::toast(s, Tone::Danger, shell::engine_down(s, t("voices.engine_not_running")));
        return false;
    }
    if let Some(v) = s.shell.voices.iter_mut().find(|v| v.id == id) {
        (v.origin_unknown, v.not_commercial) = (false, designed);
    }
    true
}

pub fn settle(s: &mut AppState) -> bool {
    let mut changed = false;
    if s.voices.last_screen != Some(s.screen) {
        s.voices.last_screen = Some(s.screen);
        s.voices.refclip.mark_stale();
        if matches!(s.screen, Screen::Voices | Screen::Train) && shell::engine_ready(s) {
            shell::refresh_voices(s);
        }
    }
    if let Some(id) = s.voices.restore.clone()
        && !s.shell.voices.is_empty()
    {
        s.voices.restore = None;
        if s.shell.voices.iter().any(|v| v.id == id) {
            s.shell.active_voice = Some(id);
            changed = true;
        }
    }
    crate::ui::refclip::settle(s) | changed
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    crate::ui::refclip::on_engine(s, msg);
    match msg {
        EngineMsg::Event(ev) if ev.event == "train.done" => shell::refresh_voices(s),
        EngineMsg::Exited { .. } => s.voices.pending.clear(),
        EngineMsg::Response { id, result } => {
            let Some(tag) = s.voices.pending.remove(id) else { return };
            match (tag, result) {
                (Tag::Create, Ok(v)) => {
                    s.voices.error = None;
                    if let Some(info) = v.get("voice").and_then(VoiceInfo::from_json) {
                        let id = info.id.clone();
                        s.shell.voices.push(info);
                        select(s, &id);
                        s.record.back_to_pick();
                        s.record.for_new = false;
                        shell::set_screen(s, Screen::Record);
                    }
                    shell::refresh_voices(s);
                }
                (Tag::Rename | Tag::Origin, Ok(_)) => shell::refresh_voices(s),
                (Tag::Export(export), Ok(_)) => super::formats::saved(s, *export),
                (Tag::Export(export), Err(e)) => {
                    export.discard();
                    shell::toast(s, Tone::Danger, super::errors::say_or(e, &t("voices.save_file_failed")));
                }
                (Tag::Delete(id), Ok(_)) => {
                    let next = neighbour(&s.shell.voices, &id);
                    s.shell.voices.retain(|v| v.id != id);
                    s.shell.slide = true;
                    if s.shell.active_voice.as_deref() == Some(id.as_str()) {
                        s.shell.active_voice = next;
                        crate::ui::onboarding::save_active_voice(s.shell.active_voice.as_deref());
                    }
                    shell::refresh_voices(s);
                }
                (tag, Err(e)) => {
                    let fallback = match &tag {
                        Tag::Create => t("voices.create_failed"),
                        Tag::Rename | Tag::Origin => t("voices.rename_failed"),
                        Tag::Delete(_) => t("voices.delete_failed"),
                        Tag::Export(_) => unreachable!("answered above"),
                    };
                    let said = super::errors::say_or(e, &fallback);
                    if matches!(tag, Tag::Origin) {
                        shell::toast(s, Tone::Danger, said.clone());
                    }
                    s.voices.error = Some(said);
                    shell::refresh_voices(s);
                }
            }
        }
        _ => {}
    }
}

/// The voice whose card takes the place of `id`'s on screen.
fn neighbour(voices: &[VoiceInfo], id: &str) -> Option<String> {
    let (own, book) = shell::by_kind(voices);
    let shown: Vec<&VoiceInfo> = own.into_iter().chain(book).collect();
    let at = shown.iter().position(|v| v.id == id)?;
    shown.get(at + 1).or_else(|| shown.get(at.checked_sub(1)?)).map(|v| v.id.clone())
}

fn create(s: &mut AppState) {
    let name = s.voices.new_name.text.trim().to_string();
    if name.is_empty() {
        return;
    }
    send(s, Tag::Create, "voices.create", json!({ "name": name }));
    s.voices.new_name = TextEdit::new("");
}

fn commit_rename(s: &mut AppState) {
    if let Some(r) = s.voices.renaming.take() {
        let name = r.edit.text.trim().to_string();
        if !name.is_empty() {
            if let Some(v) = s.shell.voices.iter_mut().find(|v| v.id == r.id) {
                v.name = name.clone();
            }
            send(s, Tag::Rename, "voices.rename", json!({ "id": r.id, "name": name }));
        }
    }
}

fn save_to_file(s: &mut AppState, id: &str) {
    if s.shell.scripted() {
        return;
    }
    let name = format!("{}.{FILE_EXT}", voice_name(s, id).unwrap_or(id));
    let id = id.to_owned();
    std::thread::spawn(move || {
        let choice = rfd::FileDialog::new()
            .set_title(t("dialog.voice_file_save_title"))
            .set_file_name(name)
            .add_filter(t("dialog.filter_voice_file"), &[FILE_EXT])
            .save_file();
        crate::ui::events::post(move |s| {
            if let Some(dest) = choice {
                save_chosen(s, &id, dest);
            }
        });
    });
}

fn save_chosen(s: &mut AppState, id: &str, mut dest: std::path::PathBuf) {
    if dest.extension().is_none_or(|e| !e.eq_ignore_ascii_case(FILE_EXT)) {
        dest.as_mut_os_string().push(format!(".{FILE_EXT}"));
    }
    let export = crate::engine::path::FullPath::save_file(dest)
        .map_err(|refused| super::errors::logged(&super::errors::cannot_save(&refused), refused))
        .and_then(|dest| {
            crate::ui::handoff::export_to(&s.shell.data_dir, dest)
                .map_err(|e| super::errors::logged(&t("formats.not_saved"), e))
        });
    match export {
        Ok(export) => {
            let params = json!({ "id": id, "dest": export.engine_path });
            if shell::request(s, "voices.export", params)
                .map(|req| s.voices.pending.insert(req, Tag::Export(Box::new(export))))
                .is_none()
            {
                shell::toast(s, Tone::Danger, shell::engine_down(s, t("voices.engine_not_running")));
            }
        }
        Err(said) => shell::toast(s, Tone::Danger, said),
    }
}

fn start_rename(s: &mut AppState, id: &str) {
    if let Some(v) = s.shell.voices.iter().find(|v| v.id == id) {
        let mut edit = TextEdit::new(v.name.clone());
        edit.focused = true;
        s.voices.renaming = Some(Renaming { id: id.to_string(), edit });
        s.voices.confirm_delete = None;
    }
}

fn delete(s: &mut AppState, id: &str) {
    s.voices.confirm_delete = None;
    send(s, Tag::Delete(id.to_string()), "voices.delete", json!({ "id": id }));
}

pub fn view(s: &AppState, cx: &mut Cx<AppState>) -> El {
    let p = theme::palette(s, cx);
    let v = &s.voices;

    let import = Button::new(t("voices.import"))
        .small()
        .secondary()
        .key("voices-import")
        .on_press(crate::ui::voiceimport::open)
        .build(p);
    let title = row()
        .w_full()
        .gap(10.0)
        .center_y()
        .child(text(t("voices.new_title")).font(ty::TITLE).color(p.text).grow(1.0))
        .child(import);
    let create_card = kit::card(&p).gap(12.0).child(title).child(
        row()
            .w_full()
            .gap(10.0)
            .center_y()
            .child(kit::submit_field(
                &p,
                &v.new_name,
                &t("voices.name_placeholder"),
                |s: &mut AppState| &mut s.voices.new_name,
                create,
            ))
            .child(kit::button(&p, &t("voices.create"), BtnKind::Primary, !v.new_name.text.trim().is_empty(), create)),
    );

    let mut list = col().w_full().gap(14.0);
    if s.shell.voices.is_empty() {
        list = list.child(empty_state(s, &p));
    }
    let (own, book) = shell::by_kind(&s.shell.voices);
    for info in own {
        list = list.child(voice_card(s, &p, info));
    }
    if !book.is_empty() {
        list = list.child(kit::header(&p, &t("voice.book_voices"), &t("voices.book_sub")));
    }
    for info in book {
        list = list.child(voice_card(s, &p, info));
    }

    let refresh = super::components::icon_button(
        p,
        "voices-refresh",
        &super::components::icons::REFRESH,
        &t("voices.reload"),
        shell::refresh_voices,
    );
    let mut body = col().w_full().gap(18.0).child(
        row()
            .w_full()
            .gap(12.0)
            .child(el().grow(1.0).min_w(0.0).child(kit::header(&p, &t("voices.title"), &t("voices.subtitle"))))
            .child(if shell::voices_loading(s) { refresh.opacity(0.5) } else { refresh }),
    );
    if let Some(err) = &v.error {
        body = body.child(kit::notice(&p, Tone::Danger, err));
    }
    body = body.child(create_card).child(list);
    kit::page(body)
}

fn empty_state(s: &AppState, p: &Palette) -> El {
    let (title, sub) = if shell::engine_ready(s) {
        (t("voice.none"), t("voices.empty_sub"))
    } else if let Some(why) = shell::engine_away(s) {
        (why.to_string(), String::new())
    } else {
        (t("voices.starting"), t("voices.starting_sub"))
    };
    kit::card(p)
        .center()
        .gap(6.0)
        .py(28.0)
        .child(text(title).font(ty::TITLE).color(p.text))
        .child(text(sub).font(ty::BODY).color(p.text_dim))
}

fn voice_card(s: &AppState, p: &Palette, info: &VoiceInfo) -> El {
    let v = &s.voices;
    let active = s.shell.active_voice.as_deref() == Some(info.id.as_str());
    let id = info.id.clone();
    let renaming = v.renaming.as_ref().filter(|r| r.id == info.id);
    let confirming = v.confirm_delete.as_deref() == Some(info.id.as_str());
    let why = licence::personal_only(s, Item::Voice(info));
    let dim = if why.is_some() { licence::GREYED } else { 1.0 };

    let initial = info.name.chars().next().map(|c| c.to_uppercase().to_string()).unwrap_or_else(|| "?".into());
    let avatar = el()
        .size(48.0, 48.0)
        .radius(radius::CONTROL)
        .center()
        .fill(p.accent)
        .opacity(dim)
        .child(text(initial).font(ty::TITLE).color(p.on_accent));

    let title: El = match renaming {
        Some(r) => {
            let rid = id.clone();
            let _ = rid;
            row().w_full().child(kit::submit_field(
                p,
                &r.edit,
                &t("voices.voice_name"),
                |s: &mut AppState| &mut s.voices.renaming.as_mut().expect("renaming").edit,
                commit_rename,
            ))
        }
        None => text(info.name.clone()).font(ty::TITLE).color(p.text).opacity(dim).truncate(),
    };

    let mut meta = row().gap(8.0).center_y().flex_wrap();
    if let Some(why) = &why {
        meta = meta.child(licence::personal_note(*p, format!("voice-personal-{}", info.id), why.clone()));
    }
    meta = meta.child(kit::badge(
        p,
        &if info.trained { t("voice.trained") } else { t("voices.untrained") },
        if info.trained { Tone::Success } else { Tone::Warning },
    ));
    if let Some(pz) = &info.paused {
        let label = if pz.interrupted {
            tf("voices.interrupted", &[("epoch", &pz.epoch), ("total", &pz.total_epochs)])
        } else {
            tf("train.status_paused", &[("epoch", &pz.epoch), ("total", &pz.total_epochs)])
        };
        meta = meta.child(kit::badge(p, &label, Tone::Warning));
    }
    if active {
        meta = meta.child(kit::badge(p, &t("voices.active"), Tone::Accent));
    }
    let mins = if info.dataset_minutes > 0.0 {
        tf("voices.minutes_recorded", &[("min", &format!("{:.1}", info.dataset_minutes))])
    } else {
        t("voices.no_recordings")
    };
    meta = meta.child(text(mins).font(ty::CAPTION).color(p.text_dim));
    if info.trained && info.trained_epochs > 0 {
        let epochs = tn("voices.epochs", info.trained_epochs as u64, &[]);
        meta = meta.child(text(epochs).font(ty::CAPTION).color(p.text_dim));
    }

    let mut info_col = col().grow(1.0).min_w(0.0).gap(6.0).child(title).child(meta);
    if info.book.is_some() {
        // Which lines of its book this voice reads; Book fills its roles by it.
        const ROLES: [&str; 3] = ["narrator", "men", "women"];
        let at = ROLES.iter().position(|r| Some(*r) == info.book_role.as_deref()).unwrap_or(0);
        let rid = id.clone();
        let roles = [t("voices.role_narrator"), t("voices.role_men"), t("voices.role_women")];
        info_col = info_col.child(
            row().gap(8.0).center_y().child(text(t("voices.reads")).font(ty::CAPTION).color(p.text_dim)).child(
                crate::ui::components::segmented(
                    *p,
                    &format!("voice-role-{}", info.id),
                    &roles.each_ref().map(String::as_str),
                    at,
                    move |s, i| {
                        send(s, Tag::Rename, "voices.rename", json!({ "id": rid, "book_role": ROLES[i] }));
                    },
                ),
            ),
        );
    }

    let mut actions = row().key(format!("voice-actions-{}", info.id)).gap(8.0).center_y().instant_changes();
    if renaming.is_some() {
        actions = actions.child(kit::button(p, &t("voices.save"), BtnKind::Primary, true, commit_rename)).child(
            kit::button(p, &t("voices.cancel"), BtnKind::Glass, true, |s: &mut AppState| s.voices.renaming = None),
        );
    } else if confirming {
        let did = id.clone();
        actions = actions
            .child(text(t("voices.delete_ask")).font(ty::CAPTION).color(p.bad))
            .child(kit::button(p, &t("voices.delete"), BtnKind::Danger, true, move |s: &mut AppState| delete(s, &did)))
            .child(kit::button(p, &t("voices.keep"), BtnKind::Glass, true, |s: &mut AppState| {
                s.voices.confirm_delete = None
            }));
    } else {
        let (sel, ren, del, out) = (id.clone(), id.clone(), id.clone(), id.clone());
        if !active {
            let mut pick = Button::new(t("voices.use"))
                .small()
                .primary()
                .key(format!("voice-use-{id}"))
                .disabled(why.is_some())
                .on_press(move |s| select(s, &sel));
            if let Some(why) = &why {
                pick = pick.help(why.clone());
            }
            actions = actions.child(pick.build(*p));
        }
        actions = actions.child(kit::button(p, &t("voices.rename"), BtnKind::Ghost, true, move |s: &mut AppState| {
            start_rename(s, &ren)
        }));
        // A book's cast has no room for it beside the role switch (the fit test, Russian at 1040 px).
        if info.book.is_none() {
            let save = move |s: &mut AppState| save_to_file(s, &out);
            let key = format!("voice-save-{id}");
            actions = actions.child(components::icon_button(
                *p,
                &key,
                &components::icons::SAVE,
                &t("voices.save_file"),
                save,
            ));
        }
        actions = actions.child(kit::button(p, &t("voices.delete"), BtnKind::Ghost, true, move |s: &mut AppState| {
            s.voices.renaming = None;
            s.voices.confirm_delete = Some(del.clone())
        }));
    }

    let mut card = kit::card(p).key(format!("voice-{}", info.id)).gap(14.0);
    if active {
        card = card.border(1.5, p.accent);
    }
    let compact = renaming.is_none();
    let mut top = row().w_full().gap(14.0).center_y().child(avatar).child(info_col);
    if compact {
        top = top.child(actions);
        card = card.child(top);
    } else {
        card = card.child(top).child(row().w_full().gap(8.0).center_y().justify_end().flex_wrap().child(actions));
    }
    if active {
        card = card.child(crate::ui::refclip::section(s, p, info));
        let go = row()
            .w_full()
            .gap(8.0)
            .center_y()
            .child(text(t("voices.next")).font(ty::CAPTION).color(p.text_faint))
            .child(kit::button(p, &t("tab.record"), BtnKind::Glass, true, |s: &mut AppState| s.screen = Screen::Record))
            .child(kit::button(p, &t("tab.train"), BtnKind::Glass, true, |s: &mut AppState| s.screen = Screen::Train))
            .child(kit::button(p, &t("tab.speak"), BtnKind::Glass, true, |s: &mut AppState| s.screen = Screen::Speak));
        card = card.child(go);
    }
    card
}

fn demo_voices() -> Vec<VoiceInfo> {
    vec![
        VoiceInfo {
            preset: None,
            id: "my-voice".into(),
            name: "My voice".into(),
            dataset_minutes: 6.4,
            parts: 5,
            trained: true,
            trained_epochs: 300,
            ..Default::default()
        },
        VoiceInfo {
            preset: None,
            id: "narrator".into(),
            name: "Narrator".into(),
            dataset_minutes: 2.1,
            parts: 2,
            trained: false,
            trained_epochs: 0,
            ..Default::default()
        },
        VoiceInfo {
            preset: None,
            id: "quick".into(),
            name: "Quick test".into(),
            dataset_minutes: 0.0,
            parts: 0,
            trained: false,
            trained_epochs: 0,
            ..Default::default()
        },
    ]
}

pub(crate) fn scene_list(s: &mut AppState) {
    s.screen = Screen::Voices;
    ready(s);
    s.shell.voices = demo_voices();
    s.shell.active_voice = Some("my-voice".into());
}
pub(super) fn scene_book_voices(s: &mut AppState) {
    scene_list(s);
    for role in ["narrator", "men", "women"] {
        s.shell.voices.push(VoiceInfo {
            id: format!("martin-eden-{role}"),
            name: format!("Martin Eden · {role}"),
            language: "en".into(),
            book: Some("Martin Eden".into()),
            book_role: Some(role.into()),
            ..Default::default()
        });
    }
}

pub(super) fn scene_book_voices_menu(s: &mut AppState) {
    scene_book_voices(s);
    s.screen = Screen::Speak;
    s.shell.voice_menu_open = true;
}

fn scene_paused(s: &mut AppState) {
    scene_list(s);
    let paused = |epoch, interrupted| {
        Some(crate::engine::protocol::PausedTraining {
            epoch,
            total_epochs: 300,
            paused_at: Some("2026-11-11T17:42:10".into()),
            interrupted,
        })
    };
    s.shell.voices[1].paused = paused(118, false);
    s.shell.voices[2].paused = paused(45, true);
}
fn scene_empty(s: &mut AppState) {
    s.screen = Screen::Voices;
    ready(s);
    s.shell.active_voice = None;
}
fn scene_loading(s: &mut AppState) {
    s.screen = Screen::Voices;
    s.shell.set_engine(shell::EngineStatus::Starting { since: 0.0 });
}
fn ready(s: &mut AppState) {
    s.screen = Screen::Voices;
    s.shell.set_engine(shell::EngineStatus::Ready {
        device: None,
        tts: Some("ready".into()),
        rvc: Some("ready".into()),
    });
}
fn scene_rename(s: &mut AppState) {
    scene_list(s);
    start_rename(s, "narrator");
}
fn scene_delete(s: &mut AppState) {
    scene_list(s);
    s.voices.confirm_delete = Some("narrator".into());
}
fn scene_error(s: &mut AppState) {
    scene_list(s);
    s.voices.error = Some("The engine stopped unexpectedly. Restart the app.".into());
}

pub fn scenes() -> &'static [super::Scene] {
    &[
        ("voices-list", scene_list),
        ("voices-book", scene_book_voices),
        ("voices-book-menu", scene_book_voices_menu),
        ("voices-paused", scene_paused),
        ("voices-empty", scene_empty),
        ("voices-loading", scene_loading),
        ("voices-rename", scene_rename),
        ("voices-delete", scene_delete),
        ("voices-error", scene_error),
    ]
}

pub(crate) mod kit {
    use super::*;
    use rune::Shape;

    #[derive(Clone, Copy, PartialEq, Eq)]
    pub enum BtnKind {
        Primary,
        Glass,
        Ghost,
        Danger,
    }

    pub fn page(body: El) -> El {
        col()
            .w_full()
            .h_full()
            .min_h(0.0)
            .scroll(ScrollSpec { stick_bottom: false })
            .child(col().w_full().items_center().px(28.0).py(24.0).child(body.w_full().max_w(760.0)))
    }

    pub fn header(p: &Palette, title: &str, sub: &str) -> El {
        col()
            .w_full()
            .gap(6.0)
            .child(text(title.to_string()).font(ty::DISPLAY).color(p.text))
            .child(text(sub.to_string()).font(ty::BODY).color(p.text_dim).wrap())
    }

    pub fn card(p: &Palette) -> El {
        components::glass_card(*p).w_full().padding(18.0)
    }

    pub fn panel(p: &Palette) -> El {
        components::glass_panel(*p).w_full().padding(24.0)
    }

    pub fn button(
        p: &Palette,
        label: &str,
        kind: BtnKind,
        enabled: bool,
        on_press: impl Fn(&mut AppState) + 'static,
    ) -> El {
        let b = Button::new(label).small().disabled(!enabled).on_press(on_press);
        match kind {
            BtnKind::Primary => b.primary(),
            BtnKind::Glass => b.secondary(),
            BtnKind::Ghost => b.ghost(),
            BtnKind::Danger => b.danger(),
        }
        .build(*p)
    }

    pub fn big_button(p: &Palette, label: &str, enabled: bool, on_press: impl Fn(&mut AppState) + 'static) -> El {
        Button::new(label).primary().large().key(format!("big-{label}")).disabled(!enabled).on_press(on_press).build(*p)
    }

    pub fn badge(p: &Palette, label: &str, tone: Tone) -> El {
        components::badge(*p, label, tone)
    }

    pub fn notice(p: &Palette, tone: Tone, msg: &str) -> El {
        let c = tone.color(*p);
        row()
            .w_full()
            .gap(10.0)
            .padding(12.0)
            .radius(radius::CONTROL)
            .fill(c.alpha(0.12))
            .border(1.0, c.alpha(0.35))
            .child(components::status_dot(*p, tone, false).mt(6.0))
            .child(text(msg.to_string()).font(ty::BODY).color(p.text).wrap().grow(1.0).min_w(0.0))
    }

    pub fn field(
        p: &Palette,
        edit: &TextEdit,
        placeholder: &str,
        access: impl for<'a> Fn(&'a mut AppState) -> &'a mut TextEdit + 'static,
    ) -> El {
        field_with(p, edit, placeholder, access, |input| input)
    }

    /// Return calls `on_submit`: it has to sit on the input itself, not on the well around it.
    pub fn submit_field(
        p: &Palette,
        edit: &TextEdit,
        placeholder: &str,
        access: impl for<'a> Fn(&'a mut AppState) -> &'a mut TextEdit + 'static,
        on_submit: impl Fn(&mut AppState) + 'static,
    ) -> El {
        field_with(p, edit, placeholder, access, move |input| input.on_submit(move |s: &mut AppState, _| on_submit(s)))
    }

    fn field_with(
        p: &Palette,
        edit: &TextEdit,
        placeholder: &str,
        access: impl for<'a> Fn(&'a mut AppState) -> &'a mut TextEdit + 'static,
        input: impl FnOnce(El) -> El,
    ) -> El {
        row()
            .key("field-well")
            .radius(radius::CONTROL)
            .fill(p.well)
            .border(1.0, if edit.focused { p.accent.alpha(0.8) } else { p.well_rim })
            .grow(1.0)
            .min_w(0.0)
            .h(42.0)
            .px(14.0)
            .center_y()
            .child(input(
                text_input(edit, ty::BODY)
                    .key("field")
                    .single_line()
                    .w_full()
                    .color(p.text)
                    .placeholder(placeholder.to_string(), p.text_faint)
                    .caret(p.accent, p.accent.alpha(0.35))
                    .on_edit(access),
            ))
    }

    pub fn progress(p: &Palette, frac: f32) -> El {
        components::progress_bar(*p, Some(frac))
    }

    pub fn checkbox(p: &Palette, checked: bool, label: &str, on_toggle: impl Fn(&mut AppState) + 'static) -> El {
        checkbox_if(p, checked, true, label, on_toggle)
    }

    /// A disabled one keeps its look, dimmed.
    pub fn checkbox_if(
        p: &Palette,
        checked: bool,
        enabled: bool,
        label: &str,
        on_toggle: impl Fn(&mut AppState) + 'static,
    ) -> El {
        let mark = if checked {
            el().size(20.0, 20.0).radius(radius::CONTROL * 0.4).fill(p.accent).child(
                rune::canvas(
                    Shape::new()
                        .stroke(vec![[5.0, 10.5], [8.5, 14.0], [15.0, 6.5]], 2.2, p.on_accent)
                        .view_box(20.0, 20.0),
                )
                .size(20.0, 20.0),
            )
        } else {
            el().size(20.0, 20.0).radius(radius::CONTROL * 0.4).fill(p.well).border(1.0, p.rim_top)
        };
        let b = row()
            .key("checkbox")
            .role("checkbox")
            .label(label.to_string())
            .checked(checked)
            .gap(12.0)
            .w_full()
            .items_start()
            .child(mark.mt(1.0))
            .child(text(label.to_string()).font(ty::BODY).color(p.text).wrap().grow(1.0).min_w(0.0));
        if enabled { b.focusable(true).on_press(on_toggle) } else { b.disabled(true).opacity(0.5) }
    }
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[shell::Asked {
    what: "a voice",
    ask: |s| drop(s.voices.pending.insert(7, Tag::Rename)),
    asks: |s| !s.voices.pending.is_empty(),
    waits: Some("modules.busy_saving"),
}];

#[cfg(test)]
mod tests {
    use super::*;
    use crate::engine::path::FullPath;
    use crate::ui::shell::EngineStatus;

    fn folder(name: &str) -> FullPath {
        let dir = FullPath::full(std::env::temp_dir()).unwrap().child(format!("mimvox-voices-{name}")).unwrap();
        let _ = dir.remove_dir_all();
        dir.create_dir_all().unwrap();
        dir
    }

    #[test]
    fn a_voice_is_saved_to_the_file_the_user_named() {
        let (data, out) = (folder("save-data"), folder("save-out"));
        let mut s = AppState::default();
        s.shell.set_engine(EngineStatus::Ready { device: None, tts: None, rvc: None });
        s.shell.asked = Some(Vec::new());
        s.shell.data_dir = data.clone();
        s.shell.voices.push(VoiceInfo { id: "anna".into(), name: "Anna".into(), ..Default::default() });
        save_chosen(&mut s, "anna", out.child("Anna").unwrap().to_path_buf());
        let (method, params) = s.shell.asked.as_ref().unwrap().last().cloned().unwrap();
        assert_eq!((method.as_str(), params["id"].as_str()), ("voices.export", Some("anna")));
        let written = FullPath::full(params["dest"].as_str().unwrap()).unwrap();
        let wanted = out.child("Anna.mimvoice").unwrap();
        if crate::flavour::APP_STORE {
            assert!(written.as_path().starts_with(data.join(crate::ui::handoff::EXPORTS).as_path()));
        } else {
            assert_eq!(written, wanted);
        }
        written.write("PK voice").unwrap();
        let id = s.shell.asked.as_ref().unwrap().len() as u64;
        shell::engine_says(&mut s, &EngineMsg::Response { id, result: Ok(json!({ "path": written })) });
        assert_eq!(wanted.read_to_string().unwrap(), "PK voice");
        assert_eq!(s.shell.toasts.last().map(|t| t.tone), Some(Tone::Success));
        if crate::flavour::APP_STORE {
            assert!(!written.exists());
        }
    }

    #[test]
    fn the_next_card_on_screen_takes_over() {
        let v = |id: &str, book: Option<&str>| VoiceInfo {
            id: id.into(),
            book: book.map(Into::into),
            ..Default::default()
        };
        let voices = [v("a", None), v("x", Some("Book")), v("b", None)];
        for (gone, next) in [("a", Some("b")), ("b", Some("x")), ("x", Some("b")), ("?", None)] {
            assert_eq!(neighbour(&voices, gone).as_deref(), next, "{gone}");
        }
        assert_eq!(neighbour(&voices[..1], "a"), None);
    }
}
