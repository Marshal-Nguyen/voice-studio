use std::path::Path;

use mimvox_engine_client::path::FullPath;
use mimvox_engine_client::{EngineConfig, find_resources};
use serde_json::Value;

use crate::licence::quoted;

const GUIDE: &str = "https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server";

/// What the Docker image installs. Only the image sets the variable, so it also tells the image from other places.
pub fn image_parts() -> Option<String> {
    std::env::var("MIMVOX_COMPONENTS").ok()
}

/// For the commands, which run no engine: by what setup wrote down. `None` too when that cannot be read.
pub fn missing_in_setup(data_dir: &FullPath) -> Option<String> {
    let runtime = EngineConfig::discover_in(Some(data_dir.clone())).ok()?.runtime_toml.read_to_string().ok()?;
    let runtime: toml::Table = runtime.parse().ok()?;
    let installed = runtime.get("setup")?.get("components")?.as_array()?;
    let allowed = mimvox_api::commercial_voice_models();
    let found = installed.iter().filter_map(toml::Value::as_str).any(|c| allowed.iter().any(|a| a == c));
    (!found).then(|| advice(&allowed, &[], data_dir))
}

pub fn missing_in_hello(hello: &Value, data_dir: &FullPath) -> Option<String> {
    if hello["commercial"] != true || !hello["speech_models"].as_array()?.is_empty() {
        return None;
    }
    let allowed = mimvox_api::commercial_voice_models();
    let off = hello["components_off"].as_array().into_iter().flatten().filter_map(Value::as_str);
    let off: Vec<&str> = off.filter(|c| allowed.iter().any(|a| a == c)).collect();
    Some(advice(&allowed, &off, data_dir))
}

fn advice(allowed: &[String], off: &[&str], data_dir: &FullPath) -> String {
    let first = allowed.first().map_or("", String::as_str);
    let way = if !off.is_empty() {
        format!(
            "Installed but turned off: {}. Turn one on with the API method components.set, then restart the server.",
            off.join(", ")
        )
    } else if let Some(parts) = image_parts() {
        format!(
            "To add one, list it in compose.yaml, for example MIMVOX_COMPONENTS: {parts},{first}, and run docker \
             compose up -d."
        )
    } else {
        let image = std::env::var_os("APPIMAGE").and(std::env::var_os("APPDIR"));
        let args = format!(
            "--data-dir {} --yes --skip-toolchain --add {first}",
            quoted(&data_dir.display().to_string(), cfg!(windows))
        );
        match find_resources().and_then(|r| setup(&r, image.as_deref().map(Path::new), cfg!(windows), &args)) {
            Some(run) => format!("To add one, stop the server and {run}"),
            None => format!("To add one, use the app, or see {GUIDE}"),
        }
    };
    format!(
        "warning: there is no voice model that Commercial mode can use, so it cannot speak text. It can use: {}. {way}",
        allowed.join(", ")
    )
}

/// `None` inside an AppImage, whose files are gone when the server stops.
fn setup(resources: &FullPath, image: Option<&Path>, windows: bool, args: &str) -> Option<String> {
    if image.is_some_and(|dir| resources.as_path().starts_with(dir)) {
        return None;
    }
    let bundled = resources.join(if windows { "bin/uv.exe" } else { "bin/uv" });
    let path = bundled.display().to_string();
    // PowerShell does not run a program whose path is in quotes.
    let (uv, note) = if bundled.is_file() && quoted(&path, windows) == path {
        (path, "")
    } else {
        ("uv".to_owned(), " (it needs uv from https://docs.astral.sh/uv/)")
    };
    let script = quoted(&resources.join("tools/setup/setup.py").display().to_string(), windows);
    // -B: no __pycache__ in the signed app.
    Some(format!("run, for example{note}: {uv} run --no-project --python 3.12 python -B {script} {args}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn setup_runs_with_the_uv_that_is_there() {
        let dir = tempfile::tempdir().unwrap();
        let at = |name: &str| {
            let root = dir.path().join(name);
            std::fs::create_dir_all(root.join("bin")).unwrap();
            FullPath::full(root).unwrap()
        };
        let (plain, spaced) = (at("app"), at("my app"));
        let windows = cfg!(windows);
        let own = |root: &FullPath| {
            let said = setup(root, None, windows, "--yes").unwrap();
            let (note, command) = said.split_once(": ").unwrap();
            assert!(note.contains("uv from https://docs.astral.sh/uv/"), "{said}");
            assert!(command.starts_with("uv run ") && command.ends_with(" --yes"), "{said}");
        };
        own(&plain);
        let uv = if windows { "bin/uv.exe" } else { "bin/uv" };
        for root in [&plain, &spaced] {
            std::fs::write(root.join(uv), "").unwrap();
        }
        let bundled = plain.join(uv).display().to_string();
        // The temporary folder of a Windows runner has a ~ in its path, which needs quotes.
        if quoted(&bundled, windows) == bundled {
            let said = setup(&plain, None, windows, "--yes").unwrap();
            assert!(said.starts_with(&format!("run, for example: {bundled} run ")), "{said}");
        } else {
            own(&plain);
        }
        own(&spaced);
    }

    #[test]
    fn an_appimage_has_no_setup_to_run_later() {
        let dir = tempfile::tempdir().unwrap();
        let root = FullPath::full(dir.path().join("usr/lib/mimvox")).unwrap();
        assert_eq!(setup(&root, Some(dir.path()), false, ""), None);
        assert!(setup(&root, Some(Path::new("/another")), false, "").is_some());
    }
}
