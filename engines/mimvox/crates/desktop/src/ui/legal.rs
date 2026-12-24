//! The rows Apple asks for in the app itself: privacy, terms, notices and a way to get help.

use super::components::{Button, Tone, icons};
use super::theme::{Palette, radius, ty};
use super::{shell, speak};
use crate::i18n::t;
use crate::state::AppState;
use rune::{El, col, row, text};

pub(super) const PRIVACY: &str = "https://hevlich.com/mimvox/privacy";
pub(super) const SUPPORT: &str = "https://hevlich.com/mimvox/app-store-support";
const TERMS: &str = "Licence.txt";
const NOTICES: &str = "Notices.txt";

fn page(p: Palette, key: &'static str, title: String, url: &'static str) -> El {
    let open = Button::new(title).small().icon(&icons::OPEN).key(key);
    open.on_press_tx(move |_, tx| {
        let _ = tx.open_url(url);
    })
    .build(p)
}

fn file(p: Palette, key: &'static str, title: String, name: &'static str) -> El {
    let open = Button::new(title).small().icon(&icons::FILE).key(key);
    open.on_press(move |s: &mut AppState| {
        let opened = crate::engine::find_resources()
            .ok_or_else(|| t("speak.open_failed"))
            .and_then(|folder| speak::open_file(&folder.join(name)));
        if let Err(why) = opened {
            shell::toast(s, Tone::Danger, why);
        }
    })
    .build(p)
}

pub(super) fn card(p: Palette) -> El {
    col()
        .key("settings-legal")
        .w_full()
        .gap(10.0)
        .padding(12.0)
        .radius(radius::CONTROL)
        .fill(p.well)
        .border(1.0, p.well_rim)
        .child(text(t("legal.title")).font(ty::LABEL).color(p.text))
        .child(
            row()
                .w_full()
                .gap(8.0)
                .flex_wrap()
                .child(page(p, "legal-privacy", t("legal.privacy"), PRIVACY))
                .child(file(p, "legal-terms", t("legal.terms"), TERMS))
                .child(file(p, "legal-notices", t("legal.notices"), NOTICES))
                .child(page(p, "legal-support", t("legal.support"), SUPPORT)),
        )
}
