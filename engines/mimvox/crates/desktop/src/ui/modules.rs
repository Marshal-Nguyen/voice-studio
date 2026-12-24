use super::components::{Button, Tone, badge, icons};
use super::licence::{self, Item};
use super::setuprun::{self, Component, SPEECH_MODELS};
use super::shell::{self, EngineStatus};
use super::theme::{Palette, radius, ty};
use crate::engine::EngineMsg;
use crate::i18n::{t, tf, tn};
use crate::state::AppState;
use rune::{El, col, row, text};
use serde_json::json;

#[derive(Default)]
pub struct ModulesState {
    toggle_req: Option<(u64, &'static str, bool)>,
    confirm_remove: Option<&'static str>,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Status {
    On,
    Off,
    Missing,
}

pub fn status(s: &AppState, id: &str) -> Status {
    if s.shell.components_off.iter().any(|c| c == id) {
        Status::Off
    } else if s.shell.components.as_ref().is_some_and(|c| c.iter().any(|x| x == id)) {
        Status::On
    } else {
        Status::Missing
    }
}

pub fn reset(s: &mut AppState) {
    s.modules.confirm_remove = None;
    setuprun::ask_sizes_again(s);
}

/// Changing a part or the mode restarts the engine, which would end what it is doing.
pub(super) fn busy_reason(s: &AppState) -> Option<String> {
    busy_job(s).or_else(|| (!matches!(s.shell.engine, EngineStatus::Ready { .. })).then(|| t("modules.busy_engine")))
}

pub(super) fn busy_job(s: &AppState) -> Option<String> {
    if setuprun::running(s) {
        Some(t("modules.busy_setup"))
    } else if s.book.running() {
        Some(t("modules.busy_book"))
    } else if s.speak.is_generating() || super::design::generating(s) || super::book::making_voice(s) {
        Some(t("modules.busy_speech"))
    } else if super::train::is_training(s) {
        Some(t("modules.busy_training"))
    } else if s.redub.busy() {
        Some(t("modules.busy_redub"))
    } else if super::book::finding_speakers(s) {
        Some(t("modules.busy_finding"))
    } else if s.formats.exporting() || s.handoff.saving() {
        Some(t("modules.busy_export"))
    } else if super::voiceimport::busy(s) {
        Some(t("modules.busy_import"))
    } else if s.voices.refclip.media.busy() {
        Some(t("modules.busy_clip"))
    } else if s.record.busy() {
        Some(t("modules.busy_record"))
    } else if super::book::opening(s) {
        Some(t("modules.busy_opening"))
    } else if s.modules.toggle_req.is_some() {
        Some(t("modules.busy_part"))
    } else if saving(s) {
        Some(t("modules.busy_saving"))
    } else if super::check::busy(s) {
        Some(t("modules.busy_check"))
    } else if s.api.hub.working() {
        Some(t("modules.busy_api"))
    } else {
        None
    }
}

fn saving(s: &AppState) -> bool {
    super::design::saving(s)
        || super::voices::saving(s)
        || super::refclip::saving(s)
        || super::train::saving(s)
        || super::book::saving(s)
        || super::trash::busy(s)
}

fn set_on(s: &mut AppState, id: &'static str, on: bool) {
    if busy_reason(s).is_some() {
        return;
    }
    if let Some(r) = shell::request(s, "components.set", json!({ "id": id, "on": on })) {
        s.modules.toggle_req = Some((r, id, on));
    }
}

fn remove(s: &mut AppState, id: &'static str) {
    s.modules.confirm_remove = None;
    if busy_reason(s).is_some() {
        return;
    }
    setuprun::remove(s, id);
}

pub fn on_engine(s: &mut AppState, msg: &EngineMsg) {
    if matches!(msg, EngineMsg::Exited { .. }) {
        s.modules.toggle_req = None;
    }
    let EngineMsg::Response { id, result } = msg else { return };
    let Some((_, name, on)) = s.modules.toggle_req.filter(|(r, _, _)| r == id) else { return };
    s.modules.toggle_req = None;
    let label = setuprun::component(name).map_or_else(|| name.to_owned(), Component::label);
    match result {
        Ok(_) => {
            shell::toast(
                s,
                Tone::Success,
                if on { tf("modules.now_on", &[("name", &label)]) } else { tf("modules.now_off", &[("name", &label)]) },
            );
            shell::restart_engine(s);
        }
        Err(e) => {
            shell::toast(s, Tone::Danger, super::errors::say_or(e, &tf("modules.change_failed", &[("name", &label)])))
        }
    }
}

pub fn summary(s: &AppState) -> String {
    if setuprun::running(s) {
        return t("modules.summary_setup");
    }
    if s.shell.components.is_none() {
        return t("modules.summary_wait");
    }
    let count = |want: Status| {
        setuprun::COMPONENTS.iter().filter(|c| c.id != "speech" && offered(s, c.id) && status(s, c.id) == want).count()
            as u64
    };
    let (on, off, missing) = (count(Status::On), count(Status::Off), count(Status::Missing));
    [
        (on > 0).then(|| tn("modules.count_on", on, &[])),
        (off > 0).then(|| tn("modules.count_off", off, &[])),
        (missing > 0).then(|| tn("modules.count_missing", missing, &[])),
    ]
    .into_iter()
    .flatten()
    .collect::<Vec<_>>()
    .join(&t("common.list_separator"))
}

pub fn section(s: &AppState, p: Palette) -> El {
    let mut body = col()
        .key("modules-list")
        .w_full()
        .gap(12.0)
        .px(6.0)
        .pb(6.0)
        .child(text(t("modules.intro")).font(ty::CAPTION).color(p.text_dim).wrap());
    if let Some(why) = busy_reason(s).filter(|_| !setuprun::running(s)) {
        body = body.child(super::voices::kit::notice(&p, Tone::Neutral, &why));
    }
    if setuprun::running(s) || matches!(s.setup.phase, setuprun::Phase::Error(_) | setuprun::Phase::Finished(false)) {
        body = body.child(setuprun::panel(s, p));
        if let setuprun::Phase::Error(said) = &s.setup.phase {
            body = body.child(super::voices::kit::notice(&p, Tone::Danger, &said.get()));
        }
        if s.setup.log_file.is_some()
            && matches!(s.setup.phase, setuprun::Phase::Error(_) | setuprun::Phase::Finished(false))
        {
            body = body.child(row().child(
                Button::new(t("setup.open_log")).small().key("modules-open-log").on_press(setuprun::open_log).build(p),
            ));
        }
    }
    for c in setuprun::COMPONENTS.iter().filter(|c| c.id != "speech" && offered(s, c.id)) {
        body = body.child(module_row(s, p, c));
    }
    body
}

/// Better noise removal runs on a graphics card only, so a computer without one is not offered it.
fn offered(s: &AppState, id: &str) -> bool {
    id != "better_noise_removal" || super::onboarding::backend(s) != Some("cpu")
}

fn module_row(s: &AppState, p: Palette, c: &'static Component) -> El {
    let id = c.id;
    let state = status(s, id);
    let blocked = busy_reason(s).is_some();
    let why = licence::personal_only(s, Item::Module(id));
    let same_use = |m: &str| why.is_some() || licence::personal_only(s, Item::Module(m)).is_none();
    let last_model = SPEECH_MODELS.contains(&id)
        && state == Status::On
        && SPEECH_MODELS.iter().filter(|m| same_use(m) && status(s, m) == Status::On).count() == 1;
    let (word, tone) = match state {
        Status::On => (t("modules.on"), Tone::Success),
        Status::Off => (t("modules.off"), Tone::Warning),
        Status::Missing => (t("modules.missing"), Tone::Neutral),
    };
    let dim = if why.is_some() { 0.42 } else { 1.0 };
    let status_badge = badge(p, &word, tone);
    let mut info = col()
        .grow(1.0)
        .min_w(0.0)
        .gap(2.0)
        .child(
            row()
                .gap(8.0)
                .center_y()
                .child(text(c.label()).font(ty::LABEL).color(p.text).opacity(dim))
                .child(status_badge)
                .children(
                    setuprun::measured(s, id).map(|gb| text(format!("{gb} GB")).font(ty::CAPTION).color(p.text_faint)),
                ),
        )
        .child(text(c.what()).font(ty::CAPTION).color(p.text_dim).opacity(dim).wrap())
        .children(last_model.then(|| text(t("modules.last_model")).font(ty::CAPTION).color(p.text_faint).wrap()));
    if let Some(why) = &why {
        info = info
            .key(format!("module-greyed-{id}"))
            .role("group")
            .label(c.label())
            .aria_disabled(true)
            .focusable(true)
            .help(why.clone())
            .child(text(why.clone()).font(ty::CAPTION).color(p.text_dim).wrap().a11y_hidden());
    }
    // Turn off / Remove and the delete confirmation swap at once: cross-fading, both sets overlapped and overflowed.
    let mut actions = row().key(format!("module-actions-{id}")).gap(8.0).center_y().instant_changes();
    if s.modules.confirm_remove == Some(id) {
        actions = actions
            .child(text(t("modules.delete_ask")).font(ty::CAPTION).color(p.text_dim))
            .child(
                Button::new(t("modules.keep"))
                    .key(format!("module-keep-{id}"))
                    .on_press(|s| s.modules.confirm_remove = None)
                    .build(p),
            )
            .child(
                Button::new(t("modules.remove"))
                    .danger()
                    .icon(&icons::TRASH)
                    .key(format!("module-remove-yes-{id}"))
                    .on_press(move |s| remove(s, id))
                    .build(p),
            );
    } else {
        match state {
            Status::Missing if why.is_some() => {}
            Status::Missing => {
                actions = actions.child(
                    Button::new(t("modules.install"))
                        .primary()
                        .icon(&super::formats::DOWNLOAD)
                        .key(format!("module-install-{id}"))
                        .disabled(blocked)
                        .on_press(move |s| setuprun::install(s, id))
                        .build(p),
                );
            }
            Status::On | Status::Off => {
                let on = state == Status::Off;
                actions = actions
                    .children(why.is_none().then(|| {
                        Button::new(if on { t("modules.turn_on") } else { t("modules.turn_off") })
                            .icon(&icons::POWER)
                            .key(format!("module-toggle-{id}"))
                            .disabled(blocked || last_model)
                            .on_press(move |s| set_on(s, id, on))
                            .build(p)
                    }))
                    .child(
                        Button::new(t("modules.remove"))
                            .icon(&icons::TRASH)
                            .key(format!("module-remove-{id}"))
                            .disabled(blocked || last_model)
                            .on_press(move |s| s.modules.confirm_remove = Some(id))
                            .build(p),
                    );
            }
        }
    }
    row()
        .key(format!("module-{id}"))
        .w_full()
        .gap(14.0)
        .center_y()
        .padding(12.0)
        .radius(radius::CONTROL)
        .fill(p.well)
        .border(1.0, p.well_rim)
        .child(info)
        .child(actions)
}

pub fn demo(s: &mut AppState) {
    s.shell.components = Some(vec![
        "speech".into(),
        "omnivoice".into(),
        "training".into(),
        "translation".into(),
        "music_removal".into(),
        "native_accent".into(),
    ]);
    s.shell.components_off = vec!["ukrainian".into()];
}

pub fn demo_confirm_remove(s: &mut AppState, id: &'static str) {
    s.modules.confirm_remove = Some(id);
}

#[cfg(test)]
pub(super) const ASKED: &[shell::Asked] = &[shell::Asked {
    what: "a part",
    ask: |s| s.modules.toggle_req = Some((7, "zonos", true)),
    asks: |s| s.modules.toggle_req.is_some(),
    waits: Some("modules.busy_part"),
}];

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ui::onboarding::DeviceInfo;

    #[test]
    fn a_computer_without_a_graphics_card_is_not_offered_the_voice_isolator() {
        let mut s = AppState::default();
        for (backend, offered_there) in [("cpu", false), ("rocm", true), ("cuda", true), ("mps", true)] {
            s.onboarding.device = Some(DeviceInfo { backend: Some(backend.into()), ..Default::default() });
            assert_eq!(offered(&s, "better_noise_removal"), offered_there, "{backend}");
            assert!(offered(&s, "music_removal"));
        }
    }

    #[test]
    fn a_module_switch_waits_like_a_mode_switch() {
        let mut s = AppState::default();
        s.shell.set_engine(EngineStatus::Ready { device: None, tts: None, rvc: None });
        s.shell.asked = Some(Vec::new());
        let asked = |s: &AppState| s.shell.asked.as_ref().unwrap().len();
        for work in shell::all_asked().filter(|work| work.waits.is_some()) {
            (work.ask)(&mut s);
            set_on(&mut s, "zonos", true);
            assert_eq!(asked(&s), 0, "{}", work.what);
            shell::restart_engine(&mut s);
            s.shell.set_engine(EngineStatus::Ready { device: None, tts: None, rvc: None });
        }
        set_on(&mut s, "zonos", true);
        set_on(&mut s, "dots", true);
        assert_eq!(asked(&s), 1, "one at a time");
        on_engine(&mut s, &EngineMsg::Response { id: 1, result: Ok(json!({})) });
        assert_eq!(s.shell.engine_starts.len(), shell::all_asked().filter(|work| work.waits.is_some()).count() + 1);
        assert_eq!(s.shell.toasts.len(), 1, "the part is on");
    }
}
