use crate::i18n::{self, Lang};
use crate::state::AppState;

const OTHER_SHOPS: [&str; 4] =
    ["hevlich.com/mimvox/commercial", "waitlist", "Stripe", "github.com/tarpetos/mimvox/releases"];

fn rendered(state: AppState) -> rune::runtime::Runtime<AppState> {
    let text = rune::text::TextSystem::new(&[crate::NOTO_REGULAR, crate::NOTO_BOLD], ("Noto Sans", "Noto Sans"));
    let mut rt = rune::runtime::Runtime::with_text(
        state,
        super::view,
        (1320.0, 820.0),
        rune::runtime::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    for _ in 0..40 {
        if !rt.frame(0.1) {
            break;
        }
    }
    rt
}

fn keys(rt: &rune::runtime::Runtime<AppState>) -> Vec<String> {
    rt.elements().iter().filter(|e| !e.exiting).filter_map(|e| e.key.clone()).collect()
}

#[test]
fn the_store_build_names_no_other_shop() {
    let _heavy = super::CPU_HEAVY.read().unwrap_or_else(|e| e.into_inner());
    let mut found = Vec::new();
    for lang in Lang::ALL {
        i18n::set_for_thread(lang);
        for &(scene, apply) in super::all_scenes() {
            let mut s = AppState::default();
            apply(&mut s);
            for said in super::language_tests::texts(s) {
                if OTHER_SHOPS.iter().any(|shop| said.contains(shop)) {
                    found.push(format!("{lang:?} {scene}: {said:?}"));
                }
            }
        }
    }
    i18n::set_for_thread(Lang::En);
    assert!(found.is_empty(), "{}", found.join("\n"));
}

#[test]
fn the_store_build_has_no_scene_of_what_it_leaves_out() {
    let left_out = ["updates_", "move_"];
    let names: Vec<_> = super::all_scenes().iter().map(|(name, _)| *name).collect();
    let there: Vec<_> = names.iter().filter(|n| left_out.iter().any(|l| n.starts_with(l))).collect();
    assert!(there.is_empty(), "{there:?}");
}

#[test]
fn the_store_build_never_updates_itself() {
    let mut s = AppState::default();
    super::speak::scene_idle(&mut s);
    let rt = rendered(s);
    let keys = keys(&rt);
    assert!(keys.iter().any(|k| k == "version"), "the version is still shown");
    assert!(!keys.iter().any(|k| k.starts_with("version-button") || k.starts_with("update")), "{keys:?}");
}

#[test]
fn only_a_buyer_with_a_number_reads_that_speech_carries_it() {
    i18n::set_for_thread(Lang::En);
    let said = |name: &str| {
        let (_, scene) = super::all_scenes().iter().find(|(n, _)| *n == name).expect("the scene");
        let mut s = AppState::default();
        scene(&mut s);
        super::language_tests::texts(s).iter().any(|t| t.contains("carries your licence number"))
    };
    assert!(said("store-licence-bought-number"));
    assert!(!said("store-licence-bought"));
}

#[test]
fn there_is_no_choice_of_a_folder() {
    let mut found = Vec::new();
    for &(scene, apply) in super::all_scenes() {
        if !(scene.starts_with("onboarding") || scene.starts_with("settings")) {
            continue;
        }
        let mut s = AppState::default();
        apply(&mut s);
        if scene.starts_with("settings") {
            super::settings::unfold(&mut s, Some(super::settings::Section::Data));
        }
        let rt = rendered(s);
        found.extend(
            keys(&rt)
                .into_iter()
                .filter(|k| k == "data-move" || k.starts_with("relocate") || k == "location-pick")
                .map(|k| format!("{scene}: {k}")),
        );
    }
    assert!(found.is_empty(), "{found:?}");
}

#[test]
fn nothing_loads_a_licence_file_and_only_the_dialog_sells() {
    let mut found = Vec::new();
    for &(scene, apply) in super::all_scenes() {
        let mut s = AppState::default();
        apply(&mut s);
        let rt = rendered(s);
        found.extend(
            keys(&rt)
                .into_iter()
                .filter(|k| {
                    let sells =
                        k.ends_with("-buy") && !scene.contains("licence-dialog-buy") && !scene.starts_with("store-");
                    k.ends_with("-load") || k == "offer-see" || k == "gpu-fallback-report" || sells
                })
                .map(|k| format!("{scene}: {k}")),
        );
    }
    assert!(found.is_empty(), "{found:?}");
}

#[test]
fn settings_lead_to_the_privacy_policy_the_terms_the_notices_and_help() {
    let mut s = AppState::default();
    super::settings::unfold(&mut s, None);
    s.settings.open = true;
    let found = keys(&rendered(s));
    for key in ["legal-privacy", "legal-terms", "legal-notices", "legal-support"] {
        assert!(found.iter().any(|k| k == key), "{key}");
    }
}
