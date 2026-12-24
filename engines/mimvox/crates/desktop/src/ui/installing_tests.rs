use super::language_tests::texts;
use crate::state::AppState;

/// Setup stops the engine and starts it again: there is no Retry then, and nothing has failed.
#[test]
fn no_screen_asks_to_start_the_engine_while_a_module_installs() {
    let _heavy = super::CPU_HEAVY.read().unwrap_or_else(|e| e.into_inner());
    let mut wrong = Vec::new();
    // "voices-error" shows an error from before the install.
    for &(scene, apply) in super::all_scenes().iter().filter(|(scene, _)| *scene != "voices-error") {
        let mut s = AppState::default();
        apply(&mut s);
        super::setuprun::demo_adding(&mut s);
        wrong.extend(
            texts(s)
                .into_iter()
                .filter(|t| {
                    ["Retry", "engine is not running", "engine stopped", "Starting the engine", "engine to start"]
                        .iter()
                        .any(|w| t.contains(w))
                })
                .map(|t| format!("{scene}: {t:?}")),
        );
    }
    assert!(wrong.is_empty(), "{} texts are wrong during an install:\n{}", wrong.len(), wrong.join("\n"));
}
