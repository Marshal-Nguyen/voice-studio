use super::pick::level_tone;
use super::widgets::*;
use super::{Level, Phase, RecordState, Take, TakeStatus, Verdict};
use crate::i18n::{t, tf, tn};
use crate::state::{AppState, Screen};
use crate::ui::theme;
use rune::{Color, El, ScrollSpec, col, el, row};

fn level_of(r: &RecordState) -> Level {
    if let Some(s) = &r.summary {
        return s.level;
    }
    let m = r.total_minutes();
    if m < 0.5 {
        Level::TooShort
    } else if m < 5.0 {
        Level::ZeroShot
    } else if m < 15.0 {
        Level::Trainable
    } else {
        Level::Great
    }
}

enum Next {
    Train,
    Speak,
    More,
}

fn next_step(r: &RecordState) -> Next {
    let level = level_of(r);
    let trains = r.plan.as_ref().is_some_and(|p| p.trains_rvc);
    match (trains, level) {
        (_, Level::TooShort) => Next::More,
        (false, _) => Next::Speak,
        (true, Level::ZeroShot) => Next::More,
        (true, _) => Next::Train,
    }
}

pub fn view(r: &RecordState, p: Pal) -> El {
    let Some(plan) = &r.plan else { return el() };
    let top = row()
        .w_full()
        .center_y()
        .gap(12.0)
        .child(button(p, "back", &t("record.all_presets"), BtnKind::Ghost, !r.recording(), |s: &mut AppState| {
            s.record.back_to_pick()
        }))
        .child(txt(plan.title.clone(), 17.0, 650.0, p.text))
        .child(chip(p, tf("record.goal", &[("duration", &fmt_min(plan.target_minutes))]), Tone::Neutral))
        .child(el().grow(1.0))
        .child(super::mic::chip(r, p))
        .child(txt(t("record.space_hint"), 12.5, 500.0, p.text_faint));

    let main = if r.phase == Phase::Summary { summary_card(r, p) } else { recorder_card(r, p) };
    let mid = row().w_full().grow(1.0).min_h(0.0).gap(16.0).child(main).child(sidebar(r, p));

    col().w_full().h_full().min_h(0.0).padding(20.0).gap(14.0).child(top).child(mid).child(footer(r, p))
}

fn recorder_card(r: &RecordState, p: Pal) -> El {
    let (Some(part), Some(plan)) = (r.part(), &r.plan) else { return el() };
    let take = r.takes.get(r.current).cloned().unwrap_or_default();
    let active = r.active.as_ref();
    let n = plan.parts.len();

    let header = row()
        .w_full()
        .center_y()
        .gap(10.0)
        .child(txt(tf("record.part_of", &[("part", &(r.current + 1)), ("total", &n)]), 14.0, 700.0, p.accent))
        .child(txt(part.title.clone(), 14.0, 500.0, p.text_dim))
        .child(el().grow(1.0))
        .child(chip(p, tf("record.about_duration", &[("duration", &fmt_dur(part.est_seconds))]), Tone::Neutral))
        .child(button(
            p,
            "import",
            &t("record.import_file"),
            BtnKind::Secondary,
            !r.recording() && !r.importing,
            |s: &mut AppState| crate::ui::record::import_file(s),
        ));

    let body = col()
        .w_full()
        .grow(1.0)
        .min_h(0.0)
        .scroll(ScrollSpec { stick_bottom: false })
        .scroll_edge_fade(18.0)
        .child(txt_lh(part.text.clone(), 23.0, 500.0, 35.0, p.text).wrap().w_full());

    let (level, clip, elapsed) =
        active.map_or((0.0, false, 0.0), |a| (a.level, a.clipped || a.peak >= 0.99, a.elapsed_s));
    let too_loud = clip || level_to_meter(level) > 0.92;
    let meter_row = row()
        .w_full()
        .center_y()
        .gap(14.0)
        .child(el().grow(1.0).child(meter(p, level, active.map_or(0.0, |a| a.peak))))
        .child(
            txt(
                if active.is_some() {
                    format!("{} / ~{}", fmt_dur(elapsed), fmt_dur(part.est_seconds))
                } else {
                    "0:00".to_string()
                },
                15.0,
                650.0,
                if active.is_some() { p.text } else { p.text_faint },
            )
            .w(110.0),
        );
    let warn_line: El = if too_loud && active.is_some() {
        txt(t("record.too_loud"), 13.5, 650.0, p.bad)
    } else if active.is_some() {
        txt(t("record.recording_hint"), 13.5, 500.0, p.text_dim)
    } else {
        el().h(18.0)
    };

    let rec = r.recording();
    let big = record_button(p, rec, r.voice_id.is_some());
    let can_nav = !rec;
    let controls = row()
        .w_full()
        .center_y()
        .gap(10.0)
        .child(button(
            p,
            "prev",
            &t("record.previous"),
            BtnKind::Secondary,
            can_nav && r.current > 0,
            |s: &mut AppState| {
                let c = s.record.current;
                s.record.goto(c.wrapping_sub(1));
            },
        ))
        .child(el().grow(1.0))
        .child(col().items_center().gap(6.0).child(big).child(txt(
            if rec {
                t("record.stop")
            } else if take.status == TakeStatus::Saved {
                t("record.record_again")
            } else {
                t("record.record")
            },
            13.0,
            600.0,
            p.text_dim,
        )))
        .child(el().grow(1.0))
        .child(if take.status == TakeStatus::Saved && can_nav { noise_switch(p, &take) } else { el() })
        .child(button(
            p,
            "play",
            &if r.playing { t("record.pause_take") } else { t("record.play_take") },
            BtnKind::Secondary,
            can_nav && take.path.is_some() && !take.cleaning,
            |s: &mut AppState| crate::ui::record::toggle_play(s),
        ))
        .child(button(
            p,
            "next",
            &t("record.next"),
            BtnKind::Secondary,
            can_nav && r.current + 1 < n,
            |s: &mut AppState| {
                let c = s.record.current;
                s.record.goto(c + 1);
            },
        ));

    let over = r.import_over && !rec_now(r);
    let card = panel(p)
        .key("recorder-card")
        .grow(1.0)
        .min_w(0.0)
        .min_h(0.0)
        .padding(24.0)
        .gap(10.0)
        .child(header)
        .child(body)
        .child(take_banner(r, p, &take))
        .child(warn_line)
        .child(meter_row)
        .child(controls);
    if over {
        card.child(
            col()
                .key("drop-hint")
                .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
                .center()
                .gap(8.0)
                .radius(theme::radius::PANEL)
                .inert()
                .fill(p.bg_top.alpha(0.9))
                .border(2.0, p.accent)
                .child(txt(tf("record.drop_for_part", &[("part", &(r.current + 1))]), 18.0, 650.0, p.text))
                .child(txt(t("record.drop_checked"), 13.5, 450.0, p.text_dim)),
        )
    } else {
        card
    }
}

fn noise_switch(p: Pal, take: &Take) -> El {
    if take.cleaning {
        return txt(t("record.noise_removing"), 13.0, 600.0, p.text_dim);
    }
    let (original, removed) = (t("record.noise_original"), t("record.noise_removed"));
    crate::ui::components::segmented(
        p,
        "noise",
        &[&original, &removed],
        usize::from(take.clean),
        |s: &mut AppState, i| crate::ui::record::use_clean(s, i == 1),
    )
}

fn rec_now(r: &RecordState) -> bool {
    r.recording()
}

fn record_button(p: Pal, recording: bool, ready: bool) -> El {
    let (inner_w, inner_r) = if recording { (30.0, 8.0) } else { (54.0, 27.0) };
    let mut b = row()
        .key("rec-toggle")
        .role("button")
        .label(if recording { t("record.stop_recording") } else { t("record.start_recording") })
        .size(84.0, 84.0)
        .center()
        .radius(42.0)
        .border(3.0, if recording { p.bad } else { p.text_faint })
        .child(el().size(inner_w, inner_w).radius(inner_r).fill(p.bad).motion(theme::motion::SNAP));
    if ready || recording {
        b = b
            .hover(p.glass_hover)
            .press(p.glass_press)
            .focusable(true)
            .on_press(|s: &mut AppState| crate::ui::record::toggle_recording(s));
    } else {
        b = b.opacity(0.45);
    }
    b
}

fn verdict_tone(v: Option<Verdict>) -> Tone {
    match v {
        Some(Verdict::Ok) => Tone::Success,
        Some(Verdict::Warn) => Tone::Warning,
        Some(Verdict::Bad) => Tone::Danger,
        None => Tone::Neutral,
    }
}

fn verdict_word(v: Option<Verdict>) -> String {
    match v {
        Some(Verdict::Ok) => t("record.verdict_ok"),
        Some(Verdict::Warn) => t("record.verdict_warn"),
        Some(Verdict::Bad) => t("record.verdict_bad"),
        None => String::new(),
    }
}

fn take_banner(r: &RecordState, p: Pal, take: &Take) -> El {
    if let Some((msg, tone)) = &r.notice
        && (r.recording() || take.status == TakeStatus::Empty || *tone == Tone::Danger)
    {
        return txt(msg.get(), 14.0, 600.0, tone.color(p)).wrap();
    }
    let mut c = col().w_full().gap(6.0);
    match take.status {
        TakeStatus::Empty => {
            return if r.recording() { el().h(0.0) } else { txt(t("record.press_space"), 14.0, 500.0, p.text_dim) };
        }
        TakeStatus::Checking => {
            c = c.child(txt(
                match &take.imported {
                    Some(n) => tf("record.checking_file", &[("file", n)]),
                    None => t("record.checking_take"),
                },
                14.0,
                600.0,
                p.text_dim,
            ))
        }
        TakeStatus::Saving => c = c.child(txt(t("record.saving"), 14.0, 600.0, p.text_dim)),
        TakeStatus::Failed => {
            c = c.child(
                txt(take.error.clone().unwrap_or_else(|| t("record.something_wrong")), 14.0, 600.0, p.bad).wrap(),
            )
        }
        TakeStatus::Saved | TakeStatus::Rejected => {
            let tone = verdict_tone(take.verdict);
            let head = row()
                .w_full()
                .center_y()
                .gap(10.0)
                .child(chip(
                    p,
                    if take.status == TakeStatus::Saved { t("record.saved") } else { t("record.not_saved") },
                    tone,
                ))
                .child(txt(
                    format!("{}  {}", fmt_dur(take.duration_s), verdict_word(take.verdict)),
                    14.0,
                    650.0,
                    tone.color(p),
                ))
                .child(el().grow(1.0));
            let head = if take.status == TakeStatus::Saved
                && take.verdict == Some(Verdict::Warn)
                && r.next_open(r.current).is_some()
            {
                head.child(button(
                    p,
                    "continue",
                    &t("record.continue"),
                    BtnKind::Primary,
                    !r.recording(),
                    |s: &mut AppState| {
                        if let Some(n) = s.record.next_open(s.record.current) {
                            s.record.goto(n);
                        }
                    },
                ))
            } else if take.status == TakeStatus::Saved && take.verdict == Some(Verdict::Warn) {
                head.child(button(p, "finish", &t("record.finish"), BtnKind::Primary, true, |s: &mut AppState| {
                    s.record.phase = Phase::Summary
                }))
            } else if take.status == TakeStatus::Rejected {
                head.child(button(
                    p,
                    "retry",
                    &t("record.record_again"),
                    BtnKind::Danger,
                    !r.recording(),
                    |s: &mut AppState| crate::ui::record::rerecord(s),
                ))
            } else {
                head
            };
            c = c.child(head);
            if let Some(n) = &take.imported {
                c = c.child(txt(tf("record.imported_from", &[("file", n)]), 13.0, 500.0, p.text_faint));
            }
            for i in &take.issues {
                c = c.child(txt(format!("- {i}"), 13.5, 450.0, p.text_dim).wrap());
            }
            if let Some((msg, _)) = &r.notice {
                c = c.child(txt(msg.get(), 13.5, 600.0, p.ok));
            }
        }
    }
    c
}

fn sidebar(r: &RecordState, p: Pal) -> El {
    let Some(plan) = &r.plan else { return el() };
    let mut list = col().w_full().gap(6.0).scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0);
    for (i, part) in plan.parts.iter().enumerate() {
        let take = r.takes.get(i).cloned().unwrap_or_default();
        let sel = i == r.current && r.phase == Phase::Session;
        let (dot, sub): (Color, String) = match take.status {
            TakeStatus::Saved => (verdict_tone(take.verdict).color(p), fmt_dur(take.duration_s)),
            TakeStatus::Checking | TakeStatus::Saving => (p.text_faint, t("record.part_checking")),
            TakeStatus::Rejected => (p.bad, t("record.part_rerecord")),
            TakeStatus::Failed => (p.bad, t("record.part_error")),
            TakeStatus::Empty => (Color::TRANSPARENT, format!("~{}", fmt_dur(part.est_seconds))),
        };
        let recording_here = r.active.as_ref().is_some_and(|a| a.part == i);
        let row_el = row()
            .key(format!("part-{}", i + 1))
            .role("button")
            .label(tf("record.part", &[("part", &(i + 1))]))
            .w_full()
            .min_h(46.0)
            .px(12.0)
            .py(7.0)
            .gap(10.0)
            .center_y()
            .radius(theme::radius::CONTROL)
            .fill(if sel { p.glass_press } else { Color::TRANSPARENT })
            .border(1.0, if sel { p.accent } else { Color::TRANSPARENT })
            .hover(p.glass_hover)
            .focusable(true)
            .on_press(move |s: &mut AppState| s.record.goto(i))
            .child(if take.status == TakeStatus::Empty && !recording_here {
                el().size(12.0, 12.0).radius(6.0).border(1.5, p.text_faint)
            } else {
                el().size(12.0, 12.0).radius(6.0).fill(if recording_here { p.bad } else { dot })
            })
            .child(
                col()
                    .grow(1.0)
                    .min_w(0.0)
                    .child(txt(tf("record.part", &[("part", &(i + 1))]), 13.5, 650.0, p.text).a11y_hidden())
                    .child(txt(part.title.clone(), 11.5, 450.0, p.text_faint).wrap().a11y_hidden()),
            )
            .child(txt(sub, 12.5, 600.0, p.text_dim).a11y_hidden());
        list = list.child(row_el);
    }
    panel(p)
        .w(264.0)
        .min_h(0.0)
        .padding(14.0)
        .gap(10.0)
        .child(txt(t("record.parts_heading"), 13.0, 700.0, p.text_dim).pl(6.0))
        .child(list)
}

fn footer(r: &RecordState, p: Pal) -> El {
    let Some(plan) = &r.plan else { return el() };
    let total = r.total_minutes();
    let frac = if plan.target_minutes > 0.0 { total / plan.target_minutes } else { 0.0 };
    let level = level_of(r);
    let (cta, msg): (El, String) = match next_step(r) {
        Next::Train => (
            button(p, "cta", &t("record.ready_to_train"), BtnKind::Primary, !r.recording(), |s: &mut AppState| {
                s.screen = Screen::Train
            }),
            r.summary
                .as_ref()
                .map(|s| s.message.clone())
                .filter(|m| !m.is_empty())
                .unwrap_or_else(|| t("record.enough_to_train")),
        ),
        Next::Speak => (
            button(p, "cta", &t("record.ready_to_speak"), BtnKind::Primary, !r.recording(), |s: &mut AppState| {
                s.screen = Screen::Speak
            }),
            t("record.voice_ready_speak"),
        ),
        Next::More => {
            let need = (plan.target_minutes - total).max(0.0);
            (
                button(p, "cta", &t("record.keep_recording"), BtnKind::Secondary, false, |_| {}),
                if total <= 0.0 {
                    t("record.first_part")
                } else {
                    tf("record.more_to_go", &[("duration", &fmt_min(need))])
                },
            )
        }
    };
    panel(p).w_full().px(20.0).py(14.0).child(
        row()
            .w_full()
            .center_y()
            .gap(18.0)
            .child(
                col()
                    .w(240.0)
                    .gap(6.0)
                    .child(
                        row()
                            .w_full()
                            .justify_between()
                            .child(txt(
                                format!("{} / {}", fmt_min(total), fmt_min(plan.target_minutes)),
                                14.0,
                                700.0,
                                p.text,
                            ))
                            .child(txt(
                                tn("record.parts_done", plan.parts.len() as u64, &[("done", &r.saved_count())]),
                                12.5,
                                500.0,
                                p.text_faint,
                            )),
                    )
                    .child(progress(p, frac, if frac >= 1.0 { p.ok } else { p.accent }, 8.0)),
            )
            .child(chip(p, level.label(), level_tone(level)))
            .child(txt(msg, 13.5, 450.0, p.text_dim).grow(1.0).min_w(0.0).wrap())
            .child(cta),
    )
}

fn summary_card(r: &RecordState, p: Pal) -> El {
    let level = level_of(r);
    let tone = level_tone(level);
    let (title, body) = match next_step(r) {
        Next::Train => (t("record.summary_train_title"), t("record.summary_train_body")),
        Next::Speak => (t("record.summary_speak_title"), t("record.summary_speak_body")),
        Next::More => (t("record.summary_more_title"), t("record.summary_more_body")),
    };
    let msg = r.summary.as_ref().map(|s| s.message.clone()).filter(|m| !m.is_empty()).unwrap_or_default();
    let mut c = panel(p)
        .grow(1.0)
        .min_w(0.0)
        .min_h(0.0)
        .padding(32.0)
        .gap(14.0)
        .center()
        .child(chip(p, level.label(), tone))
        .child(txt(title, 30.0, 700.0, p.text))
        .child(txt(body, 16.0, 450.0, p.text_dim).wrap().max_w(520.0))
        .child(txt(
            tn("record.recorded_in_parts", r.saved_count() as u64, &[("duration", &fmt_min(r.total_minutes()))]),
            15.0,
            650.0,
            p.text,
        ));
    if !msg.is_empty() {
        c = c.child(txt(msg, 13.5, 450.0, p.text_faint).wrap().max_w(520.0));
    }
    let mut actions = row().gap(12.0).child(button(
        p,
        "review",
        &t("record.review_parts"),
        BtnKind::Secondary,
        true,
        |s: &mut AppState| s.record.phase = Phase::Session,
    ));
    match next_step(r) {
        Next::Train => {
            actions = actions.child(button(
                p,
                "go-train",
                &t("record.ready_to_train"),
                BtnKind::Primary,
                true,
                |s: &mut AppState| s.screen = Screen::Train,
            ))
        }
        Next::Speak => {
            actions = actions.child(button(
                p,
                "go-speak",
                &t("record.ready_to_speak"),
                BtnKind::Primary,
                true,
                |s: &mut AppState| s.screen = Screen::Speak,
            ))
        }
        Next::More => {}
    }
    c.child(actions)
}
