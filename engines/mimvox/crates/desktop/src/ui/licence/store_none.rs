//! Only the App Store build sells the licence inside the app.

use super::{AppState, El, Link, Palette, State};

#[derive(Default)]
pub(super) struct Purchase;

pub(super) struct Kept;

impl Purchase {
    pub(super) fn new(_: bool) -> Self {
        Purchase
    }

    pub(super) fn in_another_folder(self) -> Self {
        self
    }
}

pub(super) fn kept(_: &Link) -> Option<Kept> {
    None
}

pub(super) fn read(_: &mut AppState, _: Option<Kept>) {}

pub(super) fn watch(_: &mut AppState) {}

pub(super) fn delays(_: &mut AppState, _: Option<State>) -> bool {
    false
}

pub(super) fn awaited(_: &AppState) -> bool {
    false
}

pub(super) fn held(_: &AppState) -> Option<u32> {
    None
}

pub(super) fn in_use(_: &AppState) -> Option<u32> {
    None
}

pub(super) fn stands_alone(_: &mut AppState) {}

pub(super) fn unhoped(_: &mut AppState) {}

pub(super) fn own_number(_: &AppState) -> Option<u32> {
    None
}

pub(super) fn ask(_: &mut AppState) -> bool {
    false
}

pub(super) fn has_next(_: &AppState) -> bool {
    false
}

pub(super) fn arrive(_: &mut AppState) {}

pub(super) fn ends(_: &mut AppState) -> bool {
    false
}

pub(super) fn offered(_: &mut AppState) {}

pub(super) fn closed(_: &mut AppState) {}

pub(super) fn shopping(_: &AppState) -> bool {
    false
}

pub(super) fn buy_button(_: &AppState, _: Palette) -> Option<El> {
    None
}

pub(super) fn other_ways(_: &AppState, _: Palette) -> Option<El> {
    None
}

pub(super) fn section_buttons(_: &AppState, _: Palette) -> Vec<El> {
    Vec::new()
}

pub(super) fn summary(_: &AppState) -> Option<String> {
    None
}

pub(super) fn section(_: &AppState, _: Palette) -> Option<El> {
    None
}

pub(super) fn no_product(_: &AppState) -> Option<String> {
    None
}
