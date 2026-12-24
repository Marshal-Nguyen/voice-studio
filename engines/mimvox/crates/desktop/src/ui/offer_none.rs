use super::theme::Palette;
use crate::state::AppState;
use rune::El;

#[derive(Default)]
pub struct OfferState;

impl OfferState {
    pub fn new() -> Self {
        OfferState
    }
}

pub fn settle(_: &mut AppState, _: &mut rune::Tx) -> bool {
    false
}

pub fn card(_: &AppState, _: Palette) -> Option<El> {
    None
}

pub fn scenes() -> &'static [super::Scene] {
    &[]
}
