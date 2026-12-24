use std::process::Stdio;
use std::time::Duration;

use mimvox_engine_client::EngineConfig;
use mimvox_engine_client::path::{FullPath, PathArgs};
use serde::Deserialize;

use crate::ApiError;

const REMUX_TIMEOUT: Duration = Duration::from_secs(120);

#[derive(Deserialize, Default)]
struct RuntimeToml {
    #[serde(default)]
    paths: RuntimePaths,
}

#[derive(Deserialize, Default)]
struct RuntimePaths {
    applio: Option<String>,
    omnivoice_model: Option<String>,
}

fn file_in(folder: &FullPath) -> Option<FullPath> {
    Some(folder.join(mimvox_engine_client::FFMPEG)).filter(|p| p.is_file())
}

/// Where the engine looks for ffmpeg (docs/protocol/06-results.md, "Audio formats"): `MIMVOX_FFMPEG` and nothing else when it is set,
/// else Applio's copy, the portable one in `<runtime>/ffmpeg`, then `PATH`.
pub fn find(data_dir: &FullPath) -> Option<FullPath> {
    if let Some(env) = mimvox_engine_client::env_path("MIMVOX_FFMPEG") {
        let folder = if env.is_dir() { Some(env) } else { env.parent() };
        return folder.and_then(|f| file_in(&f));
    }
    let runtime_toml = EngineConfig::discover_in(Some(data_dir.clone())).ok().map(|c| c.runtime_toml);
    if let Some((runtime_toml, base)) = runtime_toml.and_then(|r| Some((r.clone(), r.parent()?))) {
        let paths = runtime_toml
            .read_to_string()
            .ok()
            .and_then(|text| toml::from_str::<RuntimeToml>(&text).ok())
            .unwrap_or_default()
            .paths;
        let applio = paths.applio.and_then(|p| base.resolve(p).ok());
        let root = match &applio {
            Some(applio) => applio.parent(),
            None => paths.omnivoice_model.and_then(|m| base.resolve(m).ok()?.parent()?.parent()),
        };
        if let Some(found) = [applio, root.map(|r| r.join("ffmpeg"))].iter().flatten().find_map(file_in) {
            return Some(found);
        }
    }
    std::env::split_paths(&std::env::var_os("PATH").unwrap_or_default())
        .find_map(|d| FullPath::full(d).ok().and_then(|d| file_in(&d)))
}

/// The AAC track of an MP4 file as a raw ADTS stream, copied without re-encoding.
pub async fn mp4_to_adts(ffmpeg: &FullPath, input: &FullPath) -> Result<Vec<u8>, ApiError> {
    let mut cmd = ffmpeg.command().map_err(ApiError::internal)?;
    cmd.args(["-nostdin", "-v", "error", "-i"])
        .path_arg(input)
        .map_err(ApiError::internal)?
        .args(["-map", "0:a:0", "-c:a", "copy", "-f", "adts", "pipe:1"])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    #[cfg(windows)]
    std::os::windows::process::CommandExt::creation_flags(&mut cmd, 0x0800_0000); // CREATE_NO_WINDOW
    let mut cmd = tokio::process::Command::from(cmd);
    cmd.kill_on_drop(true);
    let out = tokio::time::timeout(REMUX_TIMEOUT, cmd.output())
        .await
        .map_err(|_| ApiError::internal("ffmpeg took too long to remux the AAC"))?
        .map_err(|e| ApiError::internal(format!("ffmpeg could not be started: {e}")))?;
    if !out.status.success() || out.stdout.is_empty() {
        let err = String::from_utf8_lossy(&out.stderr);
        return Err(ApiError::internal(format!("ffmpeg could not remux the AAC: {}", err.trim())));
    }
    Ok(out.stdout)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn m4a_becomes_adts() {
        let on_path = std::env::split_paths(&std::env::var_os("PATH").unwrap_or_default())
            .find_map(|d| FullPath::full(d).ok().and_then(|d| file_in(&d)));
        let Some(ffmpeg) = on_path else {
            eprintln!("skipped: no ffmpeg on PATH");
            return;
        };
        let dir = tempfile::tempdir().unwrap();
        let m4a = FullPath::full(dir.path().join("x.m4a")).unwrap();
        let made = std::process::Command::new(&ffmpeg)
            .args(["-nostdin", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:a", "aac"])
            .arg(&m4a)
            .status()
            .unwrap();
        if !made.success() {
            eprintln!("skipped: this ffmpeg cannot encode AAC");
            return;
        }
        let adts = mp4_to_adts(&ffmpeg, &m4a).await.unwrap();
        assert!(adts[0] == 0xFF && adts[1] & 0xF6 == 0xF0, "no ADTS sync word: {:02x?}", &adts[..2]);
        assert!(mp4_to_adts(&ffmpeg, &m4a.with_file_name("missing.m4a").unwrap()).await.is_err());
    }
}
