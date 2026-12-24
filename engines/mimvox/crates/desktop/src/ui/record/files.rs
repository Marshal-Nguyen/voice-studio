use super::widgets::*;
use super::{FilesStage, Level, RecordState};
use crate::i18n::{t, tf, tn};
use crate::state::AppState;
use crate::ui::components::{icon_el, icons};
use crate::ui::shell;
use crate::ui::theme::{radius, ty};
use crate::ui::voices::kit;
use rune::{Color, El, col, el, row, text};

pub fn card(r: &RecordState, p: Pal) -> El {
    let over = r.import_over;
    let busy = matches!(r.files.stage, FilesStage::Working { .. });
    let (title, sub) = if over {
        (t("record.files_drop_title"), t("record.files_drop_body"))
    } else {
        (t("record.files_title"), t("record.files_body"))
    };
    let well = el()
        .key("files-icon")
        .size(46.0, 46.0)
        .radius(14.0)
        .center()
        .fill(p.accent.alpha(if over { 0.28 } else { 0.14 }))
        .child(icon_el(&icons::FOLDER, 22.0, p.accent));
    let head = row()
        .w_full()
        .gap(16.0)
        .center_y()
        .child(well)
        .child(
            col()
                .grow(1.0)
                .min_w(0.0)
                .gap(4.0)
                .child(txt(title, 17.0, 650.0, p.text))
                .child(txt(sub, 13.0, 400.0, p.text_dim).wrap()),
        )
        .child(button(p, "files-choose", &t("record.choose_files"), BtnKind::Primary, !busy, super::choose_files));
    let mut c = glass(p)
        .key("use-files")
        .w_full()
        .px(22.0)
        .py(18.0)
        .gap(14.0)
        .border(1.5, if over { p.accent } else { p.accent.alpha(0.35) })
        .fill(if over { p.accent.alpha(0.10) } else { Color::TRANSPARENT })
        .child(head);
    match &r.files.stage {
        FilesStage::Idle | FilesStage::Asking { .. } => {}
        FilesStage::Working { voice, note } => {
            c = c.child(
                row().w_full().gap(10.0).center_y().child(chip(p, t("record.files_working"), Tone::Accent)).child(
                    txt(tf("record.files_working_note", &[("voice", voice), ("note", note)]), 13.5, 500.0, p.text)
                        .wrap()
                        .grow(1.0),
                ),
            );
        }
        FilesStage::Done { voice, minutes, level, notes } => {
            let can_train = *level >= Level::Trainable;
            let args: &[(&str, &dyn std::fmt::Display)] = &[("voice", voice), ("duration", &fmt_min(*minutes))];
            let what = if can_train {
                tf("record.files_ready_trainable", args)
            } else if *level == Level::TooShort {
                tf("record.files_ready_short", args)
            } else {
                tf("record.files_ready", args)
            };
            let mut done = col().w_full().gap(8.0).child(
                row()
                    .w_full()
                    .gap(10.0)
                    .center_y()
                    .child(chip(p, t("record.files_ready_chip"), Tone::Success))
                    .child(txt(what, 13.5, 500.0, p.text).wrap().grow(1.0)),
            );
            for n in notes {
                done = done.child(txt(n.get(), 12.5, 400.0, p.text_dim).wrap());
            }
            done = done.child(
                row()
                    .w_full()
                    .gap(10.0)
                    .center_y()
                    .flex_wrap()
                    .child(button(
                        p,
                        "files-speak",
                        &t("record.speak_with_it"),
                        BtnKind::Primary,
                        true,
                        |s: &mut AppState| {
                            s.record.files_cancel();
                            shell::set_screen(s, crate::state::Screen::Speak);
                        },
                    ))
                    .child(button(
                        p,
                        "files-train",
                        &t("record.train_closer"),
                        BtnKind::Secondary,
                        can_train,
                        |s: &mut AppState| {
                            s.record.files_cancel();
                            shell::set_screen(s, crate::state::Screen::Train);
                        },
                    ))
                    .child(button(p, "files-ok", &t("record.done"), BtnKind::Ghost, true, |s: &mut AppState| {
                        s.record.files_cancel()
                    })),
            );
            c = c.child(done);
        }
        FilesStage::Failed { message } => {
            c = c.child(
                row()
                    .w_full()
                    .gap(10.0)
                    .center_y()
                    .child(chip(p, t("record.files_not_added"), Tone::Danger))
                    .child(txt(message.clone(), 13.5, 500.0, p.text).wrap().grow(1.0))
                    .child(button(p, "files-dismiss", &t("record.ok"), BtnKind::Ghost, true, |s: &mut AppState| {
                        s.record.files_cancel()
                    })),
            );
        }
    }
    c
}

fn choice(p: Pal, key: &str, on: bool, title: String, sub: String, pick: fn(&mut AppState)) -> El {
    let ring = el()
        .size(18.0, 18.0)
        .radius(9.0)
        .center()
        .border(1.5, if on { p.accent } else { p.text_faint })
        .children(on.then(|| el().size(9.0, 9.0).radius(4.5).fill(p.accent)));
    row()
        .key(key.to_owned())
        .role("radio")
        .label(title.clone())
        .checked(on)
        .w_full()
        .gap(12.0)
        .px(14.0)
        .py(11.0)
        .radius(radius::CONTROL)
        .fill(if on { p.accent.alpha(0.10) } else { Color::TRANSPARENT })
        .border(1.0, if on { p.accent.alpha(0.45) } else { p.well_rim })
        .hover(p.glass_hover)
        .focusable(true)
        .on_press(pick)
        .child(ring)
        .child(
            col()
                .grow(1.0)
                .min_w(0.0)
                .gap(2.0)
                .child(txt(title, 14.5, 600.0, p.text).a11y_hidden())
                .child(txt(sub, 12.5, 400.0, p.text_dim).wrap().a11y_hidden()),
        )
}

pub fn overlay(s: &AppState, p: &Pal) -> Option<El> {
    let FilesStage::Asking { paths } = &s.record.files.stage else { return None };
    let p = *p;
    let active = shell::active_voice(s);
    let into = s.record.files.into_current && active.is_some();
    let names: Vec<String> =
        paths.iter().take(3).filter_map(|f| f.file_name().map(|n| n.to_string_lossy().into_owned())).collect();
    let mut listed = names.join(&t("common.list_separator"));
    if paths.len() > names.len() {
        listed = tn("record.files_and_more", (paths.len() - names.len()) as u64, &[("files", &listed)]);
    }
    let mut card = col()
        .key("files-dialog")
        .w(540.0)
        .padding(24.0)
        .gap(14.0)
        .radius(radius::PANEL)
        .fill(rune::oklcha(0.2, 0.03, 255.0, 1.0))
        .border_gradient(1.0, p.rim_top, p.rim_bottom)
        .shadow(18.0, 50.0, p.shadow)
        .child(text(t("record.files_whose")).font(ty::TITLE).color(p.text))
        .child(txt(listed, 12.5, 400.0, p.text_dim).wrap())
        .child(choice(
            p,
            "files-new",
            !into,
            t("record.a_new_voice"),
            t("record.files_new_voice_body"),
            |s: &mut AppState| s.record.files.into_current = false,
        ));
    if !into {
        card = card.child(row().w_full().gap(10.0).center_y().pl(44.0).child(kit::submit_field(
            &p,
            &s.record.files.name,
            &t("record.files_name_placeholder"),
            |s: &mut AppState| &mut s.record.files.name,
            super::confirm_files,
        )));
    }
    if let Some(v) = active {
        card = card.child(choice(
            p,
            "files-current",
            into,
            tf("record.files_more_of", &[("voice", &v.name)]),
            t("record.files_more_of_body"),
            |s: &mut AppState| s.record.files.into_current = true,
        ));
    }
    let go = if into { t("record.files_add_to_voice") } else { t("record.files_create_voice") };
    card = card.child(
        row()
            .w_full()
            .justify_end()
            .gap(10.0)
            .child(button(p, "files-cancel", &t("record.cancel"), BtnKind::Ghost, true, |s: &mut AppState| {
                s.record.files_cancel()
            }))
            .child(button(p, "files-go", &go, BtnKind::Primary, true, super::confirm_files)),
    );
    Some(
        el().key("files-layer")
            .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
            .center()
            .fill(Color::BLACK.alpha(0.55))
            .on_press(|_s: &mut AppState| {})
            .child(card),
    )
}
