use rune::{Cx, El, col, text};

use crate::i18n::t;
use crate::ui::theme::{Palette, ty};

/// The only window of a start whose environment names a path that cannot be used.
pub struct Refusal(String);

pub fn said() -> Refusal {
    Refusal(t("paths.bad_setting"))
}

pub fn view(s: &Refusal, _cx: &mut Cx<Refusal>) -> El {
    let p = Palette::new();
    col()
        .w_full()
        .grow(1.0)
        .gap(12.0)
        .padding(28.0)
        .fill(p.bg_top)
        .child(text("Mimvox").font(ty::LABEL).color(p.text_faint))
        .child(text(s.0.clone()).font(ty::BODY).color(p.text).wrap())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_refusal_is_a_plain_sentence() {
        let said = said().0;
        assert!(said.ends_with('.') && !said.contains("MIMVOX"), "{said}");
        assert!(!crate::ui::errors::technical(&said), "{said}");
    }
}
