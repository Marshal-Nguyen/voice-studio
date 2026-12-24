use rune::runtime::{Env, Runtime};
use rune::text::TextSystem;

use crate::i18n::{self, Lang};
use crate::state::AppState;

pub(super) fn texts(state: AppState) -> Vec<String> {
    let text = TextSystem::new(&[crate::NOTO_REGULAR, crate::NOTO_BOLD], ("Noto Sans", "Noto Sans"));
    let mut rt = Runtime::with_text(state, super::view, (1320.0, 820.0), Env::new(true, 1.0), text);
    rt.frame(0.0);
    for _ in 0..40 {
        if !rt.frame(0.1) {
            break;
        }
    }
    let mut out: Vec<String> = rt.text_fits().into_iter().map(|f| f.text).collect();
    out.sort();
    out
}

/// A text from the Ukrainian screen that is still there after a switch to English, while the English screen made
/// from the start has no such text.
#[test]
fn switching_the_language_leaves_no_text_in_the_old_one() {
    let _heavy = super::CPU_HEAVY.read().unwrap_or_else(|e| e.into_inner());
    let render = |lang: Lang, apply: fn(&mut AppState)| {
        i18n::set_for_thread(lang);
        let mut s = AppState::default();
        apply(&mut s);
        s
    };
    let mut stale = Vec::new();
    for &(scene, apply) in super::all_scenes() {
        let old = texts(render(Lang::Uk, apply));
        let mut switched = render(Lang::Uk, apply);
        i18n::set_for_thread(Lang::En);
        super::shell::language_changed(&mut switched);
        let want = texts(render(Lang::En, apply));
        i18n::set_for_thread(Lang::En);
        stale.extend(
            texts(switched)
                .into_iter()
                .filter(|t| old.contains(t) && !want.contains(t))
                .map(|t| format!("{scene}: {t:?}")),
        );
    }
    assert!(stale.is_empty(), "{} texts stay in the old language:\n{}", stale.len(), stale.join("\n"));
}
