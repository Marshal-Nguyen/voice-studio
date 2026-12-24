use super::components::{Button, icons};
use super::theme::{Palette, motion, radius, ty};
use super::voices::kit;
use super::{licence, modules, playbar, setuprun, shell, update};
use crate::i18n::t;
use crate::state::{AppState, Screen};
use rune::{El, Transition, col, row, text};
use serde_json::{Value, json};
use std::hash::{BuildHasher, Hasher};

const SETTING: &str = "licence_offer";
const EARLIEST_S: u64 = 5 * 60;
const LATEST_S: u64 = 10 * 60;
const DAY_S: u64 = 24 * 60 * 60;
const BUSY_RETRY_S: f64 = 30.0;
/// Not wider than the panels at the right, so that it stays off Generate beside them.
const WIDTH: f32 = 320.0;

#[derive(Default)]
pub struct OfferState {
    /// On the app's clock; `None` once this session had its card, or is to have none.
    due: Option<f64>,
    open: bool,
    never_again: bool,
    /// Stands in for settings.json in headless runs and tests.
    kept: Option<Value>,
}

impl OfferState {
    pub fn new() -> Self {
        let scripted = shell::headless_run() || cfg!(test);
        OfferState { due: (!scripted).then(random_moment), ..Default::default() }
    }
}

fn random_moment() -> f64 {
    let random = std::collections::hash_map::RandomState::new().build_hasher().finish();
    (EARLIEST_S + random % (LATEST_S - EARLIEST_S + 1)) as f64
}

#[derive(Debug, PartialEq)]
enum Next {
    FirstLaunch,
    Never,
    In(u64),
    Now,
}

fn next(saved: Option<&Value>, unix: u64) -> Next {
    let Some(saved) = saved else { return Next::FirstLaunch };
    if saved["hidden"] == json!(true) {
        return Next::Never;
    }
    // A clock that was set back must not keep the card away for longer than a day.
    match saved["shown"].as_u64().map(|shown| unix.abs_diff(shown)) {
        Some(since) if since < DAY_S => Next::In(DAY_S - since),
        _ => Next::Now,
    }
}

fn saved(s: &AppState) -> Option<Value> {
    if s.shell.scripted() { s.offer.kept.clone() } else { super::onboarding::setting(SETTING) }
}

fn save(s: &mut AppState, value: Value) {
    if s.shell.scripted() {
        s.offer.kept = Some(value);
    } else {
        super::onboarding::save_setting(SETTING, value);
    }
}

fn unix_now() -> u64 {
    std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_secs())
}

fn wanted(s: &AppState) -> bool {
    licence::available(s) && licence::number(s).is_none()
}

fn free(s: &AppState) -> bool {
    s.screen != Screen::Onboarding
        && modules::busy_reason(s).is_none()
        && !working(s)
        && shell::overlays(s, Palette::new()).is_empty()
}

/// Work that puts an open card away. Short requests do not, or it would go at every change of a screen.
fn working(s: &AppState) -> bool {
    setuprun::running(s)
        || s.book.running()
        || s.speak.is_generating()
        || super::design::generating(s)
        || super::train::is_training(s)
        || s.redub.busy()
        || s.formats.exporting()
        || s.handoff.saving()
        || s.record.recording()
        || s.relocate.busy()
        || playbar::sounding(s)
        || update::downloading(s)
}

/// True when the card came or went.
pub fn settle(s: &mut AppState, tx: &mut rune::Tx) -> bool {
    let now = s.shell.now;
    let changed = put_away(s) || s.offer.due.is_some_and(|due| due <= now) && come(s, now, unix_now());
    if let Some(due) = s.offer.due {
        tx.wake_at(due);
    }
    if changed {
        tx.animated();
        tx.motion(motion::SOFT);
    }
    changed
}

fn put_away(s: &mut AppState) -> bool {
    let away = s.offer.open && working(s);
    s.offer.open &= !away;
    away
}

fn come(s: &mut AppState, now: f64, unix: u64) -> bool {
    s.offer.due = None;
    if !wanted(s) {
        return false;
    }
    match next(saved(s).as_ref(), unix) {
        Next::FirstLaunch => save(s, json!({})),
        Next::Never => {}
        Next::In(secs) => s.offer.due = Some(now + secs as f64),
        Next::Now if !free(s) => s.offer.due = Some(now + BUSY_RETRY_S),
        Next::Now => {
            save(s, json!({ "shown": unix }));
            s.offer.open = true;
            return true;
        }
    }
    false
}

fn close(s: &mut AppState) {
    s.offer.open = false;
}

fn never_again(s: &mut AppState, on: bool) {
    s.offer.never_again = on;
    save(s, json!({ "shown": unix_now(), "hidden": on }));
}

pub fn card(s: &AppState, p: Palette) -> Option<El> {
    if !s.offer.open || !wanted(s) || working(s) || !shell::overlays(s, p).is_empty() {
        return None;
    }
    let never = s.offer.never_again;
    let never_box =
        kit::checkbox(&p, never, &t("licence.offer_never"), move |s| never_again(s, !never)).gap(8.0).items_center();
    let see = Button::new(t("licence.offer_see"))
        .primary()
        .icon(&icons::OPEN)
        .key("offer-see")
        .on_press_tx(|s, tx| {
            let _ = tx.open_url(licence::PAGE);
            close(s);
        })
        .build(p)
        .grow(1.0);
    let buttons = row()
        .w_full()
        .gap(8.0)
        .child(Button::new(t("settings.close")).key("offer-close").on_press(close).build(p))
        .child(see);
    let above_player = if s.playbar.now.is_some() { playbar::DOCK_H } else { 0.0 };
    Some(
        col()
            .key("licence-offer")
            .role("complementary")
            .label(t("licence.offer_title"))
            .pin(None, None, Some(16.0), Some(16.0 + above_player))
            .w(WIDTH)
            .px(18.0)
            .py(16.0)
            .gap(12.0)
            .radius(radius::PANEL)
            .continuous_corners()
            .fill(rune::oklcha(0.22, 0.03, 255.0, 1.0))
            .border_gradient(1.0, p.rim_top, p.rim_bottom)
            .shadow(8.0, 28.0, p.shadow)
            .transition(Transition::offset(0.0, 12.0).combined(Transition::opacity()))
            .child(text(t("licence.offer_title")).font(ty::TITLE).color(p.text).wrap())
            .child(text(t("licence.offer_text")).font(ty::BODY).color(p.text_dim).wrap())
            .child(never_box)
            .child(buttons),
    )
}

fn scene_offer(s: &mut AppState) {
    super::speak::scene_models(s);
    licence::demo_none(s);
    s.offer.open = true;
}

pub fn scenes() -> &'static [super::Scene] {
    &[("licence-offer", scene_offer)]
}

#[cfg(test)]
mod tests {
    use super::*;

    const UNIX: u64 = 1_800_000_000;

    fn state() -> AppState {
        let mut s = AppState::default();
        super::super::speak::scene_models(&mut s);
        licence::demo_none(&mut s);
        s.offer.kept = Some(json!({}));
        s
    }

    #[test]
    fn it_comes_between_five_and_ten_minutes_after_the_start() {
        for _ in 0..1000 {
            assert!((300.0..=600.0).contains(&random_moment()));
        }
        assert_eq!(AppState::default().offer.due, None, "a test or a snapshot never waits for it");
    }

    #[test]
    fn it_is_shown_once_and_not_again_within_a_day() {
        let mut s = state();
        assert!(card(&s, Palette::new()).is_none());
        assert!(come(&mut s, 400.0, UNIX));
        assert!(card(&s, Palette::new()).is_some());
        assert_eq!(s.offer.due, None, "once in a session");
        close(&mut s);
        assert!(card(&s, Palette::new()).is_none());

        assert!(!come(&mut s, 400.0, UNIX + 3600), "another start on the same day");
        assert_eq!(s.offer.due, Some(400.0 + (DAY_S - 3600) as f64));
        assert!(come(&mut s, 400.0, UNIX + DAY_S));
    }

    #[test]
    fn a_clock_set_back_does_not_keep_it_away() {
        let saved = json!({ "shown": UNIX + 30 * DAY_S });
        assert_eq!(next(Some(&saved), UNIX), Next::Now);
    }

    #[test]
    fn the_first_launch_has_none() {
        let mut s = state();
        s.offer.kept = None;
        assert!(!come(&mut s, 400.0, UNIX));
        assert_eq!(s.offer.due, None);
        assert!(come(&mut s, 400.0, UNIX + 60), "the next start has one");
    }

    #[test]
    fn dont_show_again_is_for_good() {
        let mut s = state();
        assert!(come(&mut s, 400.0, UNIX));
        never_again(&mut s, true);
        close(&mut s);
        assert!(!come(&mut s, 400.0, UNIX + 400 * DAY_S));
        assert_eq!(s.offer.due, None);
    }

    #[test]
    fn nobody_with_a_licence_sees_it_and_no_build_without_a_key() {
        let mut s = state();
        licence::demo(&mut s, false, false);
        assert!(!come(&mut s, 400.0, UNIX));
        s.offer.open = true;
        assert!(card(&s, Palette::new()).is_none(), "a licence loaded while the card is open");

        let mut s = state();
        licence::no_key(&mut s);
        assert!(!come(&mut s, 400.0, UNIX));
    }

    #[test]
    fn work_puts_it_away_and_a_dialog_only_covers_it() {
        let p = Palette::new();
        let mut s = state();
        assert!(come(&mut s, 400.0, UNIX));
        s.settings.open = true;
        assert!(card(&s, p).is_none());
        s.settings.open = false;
        assert!(card(&s, p).is_some());

        super::super::speak::scene_generating(&mut s);
        assert!(put_away(&mut s) && !s.offer.open);
    }

    #[test]
    fn it_waits_while_the_app_is_busy_or_a_dialog_is_open() {
        let busy: &[super::super::Scene] = &[
            ("recording", super::super::record::scene_recording),
            ("generating", super::super::speak::scene_generating),
            ("engine starting", super::super::speak::scene_engine_starting),
            ("moving the data", super::super::relocate::scene_running),
            ("downloading", super::super::update::scene_downloading),
            ("settings", super::super::settings::scene_modules),
            ("a menu", super::super::speak::scene_model_menu),
            ("start screen", |s| s.screen = Screen::Onboarding),
        ];
        for (what, begin) in busy {
            let mut s = state();
            begin(&mut s);
            licence::demo_none(&mut s);
            assert!(!come(&mut s, 400.0, UNIX), "{what}");
            assert_eq!(s.offer.due, Some(400.0 + BUSY_RETRY_S), "{what}");
            assert_eq!(s.offer.kept, Some(json!({})), "{what}: it does not count as shown");
        }
    }
}
