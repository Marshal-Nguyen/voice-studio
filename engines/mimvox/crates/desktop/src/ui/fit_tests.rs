use rune::runtime::{Env, Runtime};
use rune::text::TextSystem;

use crate::i18n::{self, Lang};
use crate::state::AppState;

/// The smallest window (`AppSpec::min_size`) and one a little taller.
const SIZES: [(f32, f32); 2] = [(1040.0, 620.0), (1040.0, 700.0)];
const SLACK: f32 = 0.5;

fn outside(inner: [f32; 4], outer: [f32; 4]) -> f32 {
    [outer[0] - inner[0], outer[1] - inner[1], inner[2] - outer[2], inner[3] - outer[3]].into_iter().fold(0.0, f32::max)
}

fn misfits(scene: &str, apply: fn(&mut AppState), size: (f32, f32)) -> Vec<String> {
    let mut state = AppState::default();
    apply(&mut state);
    let text = TextSystem::new(&[crate::NOTO_REGULAR, crate::NOTO_BOLD], ("Noto Sans", "Noto Sans"));
    let mut rt = Runtime::with_text(state, super::view, size, Env::new(true, 1.0), text);
    rt.frame(0.0);
    for _ in 0..40 {
        if !rt.frame(0.1) {
            break;
        }
    }
    let mut out = Vec::new();
    for f in rt.text_fits().into_iter().filter(|f| !f.editable) {
        let w = f.inner[2] - f.inner[0];
        let h = f.inner[3] - f.inner[1];
        let mut why = Vec::new();
        // Only user-given names and texts may be cut, and their texts' keys say so.
        let name = f.path.rsplit('/').next().is_some_and(|k| k.contains("-name"));
        if f.elided {
            if !name {
                why.push("cut with an ellipsis".to_owned());
            }
        } else if f.ink[0] > w + SLACK {
            why.push(format!("{:.0} too wide", f.ink[0] - w));
        }
        if f.ink[1] > h + SLACK {
            why.push(format!("{:.0} too tall", f.ink[1] - h));
        }
        if f.scroll_view.is_none_or(|v| outside(f.target, v) <= SLACK) {
            let by = outside(f.target, f.clip);
            if by > SLACK {
                why.push(format!("{by:.0} clipped"));
            }
        }
        if let Some(r) = f.room {
            let by = outside(f.target, r);
            if by > SLACK {
                why.push(format!("{by:.0} outside its parents"));
            }
        }
        if let Some(b) = f.boxed {
            let by = outside(f.target, b);
            if by > SLACK {
                why.push(format!("{by:.0} outside its panel"));
            }
        }
        if !why.is_empty() {
            out.push(format!("{scene} {}x{} {:?} {}: {}", size.0, size.1, f.text, f.path, why.join(", ")));
        }
    }
    out
}

#[test]
fn every_text_fits_its_box_in_every_language() {
    let _heavy = super::CPU_HEAVY.read().unwrap_or_else(|e| e.into_inner());
    let mut all = Vec::new();
    for lang in Lang::ALL {
        i18n::set_for_thread(lang);
        rune::text::set_language(Some(lang.code()));
        for &(scene, apply) in super::all_scenes() {
            for size in SIZES {
                all.extend(misfits(scene, apply, size).into_iter().map(|m| format!("{}: {m}", lang.code())));
            }
        }
    }
    assert!(all.is_empty(), "{} texts do not fit:\n{}", all.len(), all.join("\n"));
}
