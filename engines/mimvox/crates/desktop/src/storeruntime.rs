//! The App Store build's runtime: programs in the read-only app, weights and everything written in the container.
//! There is no setup run; at every start [`connect`] points runtime.toml and the Applio folder at the app, wherever
//! it is now.

use std::io;

use crate::engine::path::FullPath;

/// Folders of the Applio checkout it writes into: real folders in the container. Below `rvc/models` every folder is
/// real too, since Applio downloads into them; elsewhere the bundled entries are links.
const APPLIO_WRITES: &[&str] = &["logs", "rvc/models"];
const APPLIO_DOWNLOADS: &str = "rvc/models";

/// Writes the Applio folder and runtime.toml for this start, the latter only once the speech engine's own models are
/// there: without it the app shows its first screen. Called before the engine starts, every time.
pub fn connect(resources: &FullPath, data: &FullPath) -> io::Result<()> {
    connect_with(resources, data, &crate::weights::MANIFEST.installed(&data.join("runtime")))
}

fn connect_with(resources: &FullPath, data: &FullPath, installed: &[String]) -> io::Result<()> {
    let bundled = resources.join("runtime");
    let own = data.join("runtime");
    own.create_dir_all()?;
    mirror(&bundled.join("applio-src"), &own.join("applio"), "")?;
    let toml = data.join("runtime.toml");
    if installed.iter().any(|c| c == "speech") {
        return toml.write_whole(runtime_toml(resources, &bundled, &own, installed)?);
    }
    match toml.remove_file() {
        Err(e) if e.kind() != io::ErrorKind::NotFound => Err(e),
        _ => Ok(()),
    }
}

fn text(path: &FullPath) -> io::Result<String> {
    Ok(path.plain().map_err(io::Error::other)?.to_string_lossy().into_owned())
}

fn runtime_toml(resources: &FullPath, bundled: &FullPath, own: &FullPath, installed: &[String]) -> io::Result<String> {
    let mut python = toml::Table::new();
    for (dir, entry) in bundled.read_dir()? {
        let Some(exe) = dir.join("bin").read_dir().ok().into_iter().flatten().map(|(p, _)| p).find(|p| {
            p.file_name().and_then(|n| n.to_str()).is_some_and(|n| n.starts_with("python3.") && !n.ends_with("-config"))
        }) else {
            continue;
        };
        let name = entry.file_name().to_string_lossy().into_owned();
        python.insert(if name == "applio" { "rvc".to_owned() } else { name }, text(&exe)?.into());
    }
    let mut paths = toml::Table::new();
    paths.insert("root".into(), text(own)?.into());
    paths.insert("applio".into(), text(&own.join("applio"))?.into());
    paths.insert("llama".into(), text(&bundled.join("llama/llama-server"))?.into());
    paths.insert("ffmpeg".into(), text(&bundled.join("ffmpeg"))?.into());
    if bundled.join("zonos-code").is_dir() {
        paths.insert("zonos_code".into(), text(&bundled.join("zonos-code"))?.into());
    }
    let version = resources
        .join("tools/setup/runtime_version.txt")
        .read_to_string()
        .ok()
        .and_then(|t| t.lines().map(str::trim).find(|l| !l.is_empty() && !l.starts_with('#'))?.parse::<i64>().ok())
        .unwrap_or(1);
    let mut setup = toml::Table::new();
    setup.insert("runtime_version".into(), version.into());
    setup.insert(
        "components".into(),
        installed.iter().map(|c| toml::Value::from(c.as_str())).collect::<Vec<_>>().into(),
    );
    let mut device = toml::Table::new();
    device.insert("backend".into(), "mps".into());
    device.insert("vendor".into(), "apple".into());
    let mut doc = toml::Table::new();
    doc.insert("python".into(), python.into());
    doc.insert("paths".into(), paths.into());
    doc.insert("device".into(), device.into());
    doc.insert("setup".into(), setup.into());
    let body = toml::to_string(&doc).map_err(io::Error::other)?;
    Ok(format!("# Written by Mimvox at every start: the App Store build runs from the app itself.\n{body}"))
}

fn is_link(path: &FullPath) -> bool {
    path.symlink_metadata().is_ok_and(|m| m.file_type().is_symlink())
}

/// `to` as `from`, with a link for each bundled entry; real folders where Applio writes. Links are replaced, so an app
/// that moved is followed; a real file or folder is never touched.
fn mirror(from: &FullPath, to: &FullPath, at: &str) -> io::Result<()> {
    if is_link(to) {
        to.remove_file()?;
    }
    to.create_dir_all()?;
    for (path, entry) in to.read_dir()? {
        if is_link(&path) && from.child(entry.file_name()).map_err(io::Error::other)?.symlink_metadata().is_err() {
            path.remove_file()?;
        }
    }
    for (source, entry) in from.read_dir()? {
        let name = entry.file_name();
        let here = if at.is_empty() {
            name.to_string_lossy().into_owned()
        } else {
            format!("{at}/{}", name.to_string_lossy())
        };
        let target = to.child(&name).map_err(io::Error::other)?;
        let writes = APPLIO_WRITES.iter().any(|w| *w == here || w.starts_with(&format!("{here}/")));
        if source.is_dir() && (writes || here.starts_with(&format!("{APPLIO_DOWNLOADS}/"))) {
            mirror(&source, &target, &here)?;
            continue;
        }
        if is_link(&target) {
            target.remove_file()?;
        } else if target.symlink_metadata().is_ok() {
            continue;
        }
        target.symlink_to(&source)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn bundle(root: &FullPath) -> FullPath {
        let res = root.join("Mimvox.app/Contents/Resources");
        for dir in ["runtime/engine/bin", "runtime/applio/bin", "runtime/llama", "runtime/ffmpeg", "tools/setup"] {
            res.resolve(dir).unwrap().create_dir_all().unwrap();
        }
        res.join("runtime/engine/bin/python3.14").write("").unwrap();
        res.join("runtime/applio/bin/python3.12").write("").unwrap();
        res.join("tools/setup/runtime_version.txt").write("# the version\n10\n").unwrap();
        let applio = res.join("runtime/applio-src");
        for dir in ["rvc/train", "rvc/models/pretraineds/hifi-gan", "logs/mute"] {
            applio.resolve(dir).unwrap().create_dir_all().unwrap();
        }
        applio.join("core.py").write("").unwrap();
        applio.join("rvc/train/train.py").write("").unwrap();
        applio.join("rvc/models/pretraineds/.gitkeep").write("").unwrap();
        res
    }

    fn every_link(dir: &FullPath, out: &mut Vec<std::path::PathBuf>) {
        for (path, _) in dir.read_dir().unwrap() {
            if is_link(&path) {
                out.push(path.read_link().unwrap());
            } else if path.is_dir() {
                every_link(&path, out);
            }
        }
    }

    /// A fresh folder of its own for each test; gone when the test ends.
    struct Temp(FullPath);

    impl Drop for Temp {
        fn drop(&mut self) {
            let _ = self.0.remove_dir_all();
        }
    }

    fn temp(name: &str) -> (Temp, FullPath) {
        let base = std::env::temp_dir().canonicalize().unwrap();
        let dir = FullPath::full(base).unwrap().child(format!("mimvox-store-{name}-{}", std::process::id())).unwrap();
        let _ = dir.remove_dir_all();
        dir.create_dir_all().unwrap();
        (Temp(dir.clone()), dir)
    }

    #[test]
    fn the_app_may_move() {
        let (_keep, root) = temp("move");
        let data = root.join("data");
        let first = bundle(&root.join("a"));
        connect_with(&first, &data, &["speech".to_owned()]).unwrap();
        let second = bundle(&root.join("b"));
        root.join("a").remove_dir_all().unwrap();
        connect_with(&second, &data, &["speech".to_owned()]).unwrap();

        let toml = data.join("runtime.toml").read_to_string().unwrap();
        let old = text(&root.join("a")).unwrap();
        assert!(!toml.contains(&old), "{toml}");
        assert!(toml.contains(&text(&second.join("runtime/engine/bin/python3.14")).unwrap()), "{toml}");
        let mut links = Vec::new();
        every_link(&data.join("runtime/applio"), &mut links);
        assert!(!links.is_empty());
        assert!(links.iter().all(|l| l.starts_with(second.as_path())), "{links:?}");
        assert!(data.join("runtime/applio/core.py").is_file());
        assert!(data.join("runtime/applio/rvc/train/train.py").is_file());
    }

    #[test]
    fn a_second_start_keeps_training_logs() {
        let (_keep, root) = temp("logs");
        let data = root.join("data");
        let res = bundle(&root.join("app"));
        connect_with(&res, &data, &[]).unwrap();
        let applio = data.join("runtime/applio");
        let log = applio.join("logs/voice_1/G_100.pth");
        log.parent().unwrap().create_dir_all().unwrap();
        log.write("weights").unwrap();
        let pretrained = applio.join("rvc/models/pretraineds/hifi-gan/f0G40k.pth");
        pretrained.write("weights").unwrap();
        connect_with(&res, &data, &[]).unwrap();
        assert_eq!(log.read_to_string().unwrap(), "weights");
        assert_eq!(pretrained.read_to_string().unwrap(), "weights");
        assert!(applio.join("logs/mute").is_dir());
        assert!(!is_link(&applio.join("logs")) && !is_link(&applio.join("rvc/models/pretraineds/hifi-gan")));
    }

    #[test]
    fn the_engine_starts_only_once_the_speech_models_are_there() {
        let (_keep, root) = temp("named");
        let data = root.join("data");
        let res = bundle(&root.join("app"));
        let names = |ids: &[&str]| ids.iter().map(|id| (*id).to_owned()).collect::<Vec<_>>();
        connect_with(&res, &data, &names(&["ukrainian"])).unwrap();
        assert!(!data.join("runtime.toml").exists());
        connect_with(&res, &data, &names(&["speech", "ukrainian"])).unwrap();
        let toml: toml::Table = data.join("runtime.toml").read_to_string().unwrap().parse().unwrap();
        assert_eq!(toml["setup"]["components"], names(&["speech", "ukrainian"]).into());
        assert_eq!(toml["setup"]["runtime_version"].as_integer(), Some(10));
        assert!(toml["python"].get("rvc").is_some() && toml["python"].get("applio").is_none());
        connect_with(&res, &data, &[]).unwrap();
        assert!(!data.join("runtime.toml").exists());
    }
}
