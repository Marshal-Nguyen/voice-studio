use super::theme::Palette;
use crate::state::AppState;
use rune::{El, Tx, row, text};

#[derive(Default)]
pub struct UpdateState;

pub fn language_changed(_: &mut AppState) {}

pub fn settle(_: &mut AppState, _: &mut Tx) -> bool {
    false
}

pub fn banner(_: &AppState, _: Palette) -> Option<El> {
    None
}

pub fn overlay(_: &AppState, _: &Palette) -> Option<El> {
    None
}

const VERSION_FONT: rune::TextStyle = rune::TextStyle::new(11.5, 600.0).lh(15.0);

pub fn version_width() -> f32 {
    24.0 + rune::text::measure(concat!("v", env!("CARGO_PKG_VERSION")), &[], VERSION_FONT, None).0.ceil()
}

pub fn version_button(_: &AppState, p: Palette) -> El {
    let version = text(concat!("v", env!("CARGO_PKG_VERSION"))).font(VERSION_FONT).color(p.text_dim);
    row().key("version").h(28.0).px(12.0).center().child(version)
}

pub fn scenes() -> &'static [super::Scene] {
    &[]
}
