use crate::apt;
use crate::engine::path::{self, FullPath, PathArgs, Refused};
use crate::i18n::{Lang, t, tf};
pub use cargo_packager_updater::semver::Version;
use cargo_packager_updater::{Config, Update, UpdaterBuilder, WindowsConfig, WindowsUpdateInstallMode, reqwest};
use std::collections::BTreeMap;
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;

/// GitHub serves the latest non-pre-release's asset at this address.
const ENDPOINT: &str = "https://github.com/tarpetos/mimvox/releases/latest/download/latest.json";
const RELEASES_API: &str = "https://api.github.com/repos/tarpetos/mimvox/releases?per_page=100";
const TRANSLATED_CHANGELOG: &str = "https://raw.githubusercontent.com/tarpetos/mimvox/master/docs/changelog/CHANGELOG_";
/// The first version whose notes are translated.
const TRANSLATED_FROM: &str = "0.10.0";
/// 0.2.0 is the first release with signed installers and a `latest.json`.
const OLDEST: &str = "0.2.0";
/// A release with this heading in its English notes hides every version before it.
const BREAKING: &str = "### Breaking changes";
/// Public half of the release workflow's signing key (`cargo packager signer generate`).
const PUBKEY: &str = "dW50cnVzdGVkIGNvbW1lbnQ6IG1pbmlzaWduIHB1YmxpYyBrZXk6IEQ5RTBDMENBNjhDNkQ0MTUKUldRVjFNWm95c0RnMlNRSXdyc0NFd3BFTlYrcGdmb1BjMG5aQy8vZXBza2hpVWcrREsxYzVOQjAK";

/// A sentence for the screen, or a technical text for the log only.
#[derive(Debug)]
pub enum Failure {
    Said(String),
    Log(String),
}

fn log(e: impl std::fmt::Display) -> Failure {
    Failure::Log(e.to_string())
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    Auto,
    /// A .deb whose package source is on: apt installs the newest version, never an older one.
    Apt,
    /// A .deb without it or a loose binary: only point at the download page.
    Manual,
    /// A build from a repo checkout.
    Never,
}

pub fn kind() -> Kind {
    if crate::engine::find_resources().is_some_and(|r| r.join("crates/desktop/Cargo.toml").is_file()) {
        return Kind::Never;
    }
    if cfg!(target_os = "linux") {
        return match std::env::var_os("APPIMAGE") {
            Some(_) => Kind::Auto,
            None if apt::available() => Kind::Apt,
            None => Kind::Manual,
        };
    }
    if cfg!(target_os = "macos") {
        return if app_bundle().is_some() { Kind::Auto } else { Kind::Manual };
    }
    Kind::Auto
}

fn app_bundle() -> Option<FullPath> {
    let exe = FullPath::full(std::env::current_exe().ok()?).ok()?.canonicalize().ok()?;
    std::iter::successors(Some(exe), FullPath::parent).find(|a| a.extension().is_some_and(|e| e == "app"))
}

pub fn release_page(version: &str) -> String {
    format!("https://github.com/tarpetos/mimvox/releases/tag/v{version}")
}

fn manifest(version: &str) -> String {
    format!("https://github.com/tarpetos/mimvox/releases/download/v{version}/latest.json")
}

fn config(relaunch: bool) -> Config {
    config_at(ENDPOINT, relaunch)
}

fn config_at(endpoint: &str, relaunch: bool) -> Config {
    // The updater passes nothing of its own with BasicUi; these are Inno Setup's options for a quiet install.
    let mut args: Vec<String> = ["/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"].map(String::from).to_vec();
    if relaunch {
        args.push("/RELAUNCH=1".into());
    }
    let windows = WindowsConfig { install_mode: Some(WindowsUpdateInstallMode::BasicUi), installer_args: Some(args) };
    let endpoint = endpoint.parse().unwrap_or_else(|_| ENDPOINT.parse().expect("valid endpoint"));
    Config { endpoints: vec![endpoint], pubkey: PUBKEY.into(), windows: Some(windows) }
}

#[derive(Clone, Debug)]
pub struct Found {
    pub version: String,
    pub notes: Option<String>,
    /// The notes as the release has them, before [`in_app_language`].
    english: Option<String>,
    /// `None` only in a headless scene ([`Found::preview`]).
    update: Option<Update>,
}

impl Found {
    /// Shows like a real one but cannot be downloaded.
    pub fn preview(version: &str, notes: Option<&str>) -> Self {
        let notes = notes.map(str::to_owned);
        Found { version: version.to_owned(), english: notes.clone(), notes, update: None }
    }
}

fn current() -> Result<Version, String> {
    env!("CARGO_PKG_VERSION").parse().map_err(|e| format!("{e}"))
}

/// `Greater` when `version` is newer than the installed one; an unreadable version sorts as older.
pub fn compare(version: &str) -> std::cmp::Ordering {
    match (Version::parse(version), current()) {
        (Ok(v), Ok(c)) => v.cmp(&c),
        _ => std::cmp::Ordering::Less,
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Release {
    pub version: String,
    /// `2026-11-14`, empty when unknown.
    pub date: String,
    pub notes: String,
    english: String,
}

impl Release {
    pub fn new(version: impl Into<String>, date: impl Into<String>, notes: impl Into<String>) -> Self {
        let notes = notes.into();
        Release { version: version.into(), date: date.into(), english: notes.clone(), notes }
    }
}

/// Blocking: the notes again, in the app's language now.
pub fn in_language(mut list: Vec<Release>, found: Option<Found>) -> (Vec<Release>, Option<Found>) {
    for r in &mut list {
        r.notes = r.english.clone();
    }
    in_app_language(list.iter_mut().map(|r| (r.version.as_str(), &mut r.notes)));
    let found = found.map(|mut f| {
        let mut notes = f.english.clone().unwrap_or_default();
        in_app_language([(f.version.as_str(), &mut notes)]);
        f.notes = Some(notes).filter(|n| !n.is_empty());
        f
    });
    (list, found)
}

#[derive(serde::Deserialize)]
struct ApiRelease {
    tag_name: String,
    #[serde(default)]
    body: Option<String>,
    #[serde(default)]
    published_at: Option<String>,
    #[serde(default)]
    draft: bool,
    #[serde(default)]
    prerelease: bool,
}

fn client() -> reqwest::Result<reqwest::blocking::Client> {
    reqwest::blocking::Client::builder()
        .timeout(Duration::from_secs(30))
        .user_agent(concat!("mimvox/", env!("CARGO_PKG_VERSION")))
        .build()
}

/// The versions that can be installed from here, newest first, without drafts and pre-releases. Blocking.
pub fn releases() -> Result<Vec<Release>, Failure> {
    let client = client().map_err(log)?;
    let response = client.get(RELEASES_API).header("Accept", "application/vnd.github+json").send().map_err(log)?;
    let status = response.status();
    if status.as_u16() == 403 || status.as_u16() == 429 {
        return Err(Failure::Said(t("update.rate_limited")));
    }
    if !status.is_success() {
        return Err(Failure::Log(format!("GitHub answered HTTP {status}.")));
    }
    let list: Vec<ApiRelease> = response.json().map_err(log)?;
    let mut list = listed(list, &current().map_err(Failure::Log)?);
    in_app_language(list.iter_mut().map(|r| (r.version.as_str(), &mut r.notes)));
    Ok(list)
}

/// The `CHANGELOG_<XX>.md` suffix, as in `docs/readme`; `None` for English.
fn changelog_suffix(lang: Lang) -> Option<&'static str> {
    Some(match lang {
        Lang::En => return None,
        Lang::Uk => "UK",
        Lang::Ru => "RU",
        Lang::De => "DE",
        Lang::Fr => "FR",
        Lang::Es => "ES",
        Lang::It => "IT",
        Lang::Ja => "JA",
        Lang::ZhHans => "CN",
        Lang::PtBr => "PT",
        Lang::Ko => "KO",
        Lang::Hi => "HI",
        Lang::Tr => "TR",
        Lang::Pl => "PL",
        Lang::Id => "ID",
        Lang::Cs => "CS",
    })
}

/// Each language's changelog, fetched at most once per run; a failed fetch is kept as `None`.
struct Changelogs(Mutex<BTreeMap<&'static str, Option<Arc<str>>>>);

impl Changelogs {
    fn get(&self, suffix: &'static str, fetch: impl FnOnce(&str) -> Result<String, String>) -> Option<Arc<str>> {
        let mut known = self.0.lock().unwrap_or_else(|e| e.into_inner());
        let text = known.entry(suffix).or_insert_with(|| match fetch(suffix) {
            Ok(text) => Some(text.into()),
            Err(e) => {
                eprintln!("mimvox: release notes stay in English, CHANGELOG_{suffix}.md could not be read: {e}");
                None
            }
        });
        text.clone()
    }
}

static CHANGELOGS: Changelogs = Changelogs(Mutex::new(BTreeMap::new()));

fn download_changelog(suffix: &str) -> Result<String, String> {
    let client = client().map_err(|e| e.to_string())?;
    let response = client.get(format!("{TRANSLATED_CHANGELOG}{suffix}.md")).send().map_err(|e| e.to_string())?;
    let status = response.status();
    if !status.is_success() {
        return Err(format!("HTTP {status}"));
    }
    response.text().map_err(|e| e.to_string())
}

/// The body under `## <version>`, up to the next `## ` heading.
fn section(changelog: &str, version: &str) -> Option<String> {
    let mut lines = changelog.lines();
    lines.find(|l| l.strip_prefix("## ").is_some_and(|h| h.trim() == version))?;
    let body: Vec<&str> = lines.take_while(|l| !l.starts_with("## ")).collect();
    Some(body.join("\n").trim().to_owned()).filter(|b| !b.is_empty())
}

/// Puts each version's section of `changelog` in place of its notes; returns the versions from
/// [`TRANSLATED_FROM`] on that have none and so keep their English notes.
fn translate<'a>(changelog: &str, notes: impl IntoIterator<Item = (&'a str, &'a mut String)>) -> Vec<String> {
    let first = Version::parse(TRANSLATED_FROM).expect("valid TRANSLATED_FROM");
    let mut missing = Vec::new();
    for (version, text) in notes {
        match section(changelog, version) {
            Some(translated) => *text = translated,
            None if Version::parse(version).is_ok_and(|v| v >= first) => missing.push(version.to_owned()),
            None => {}
        }
    }
    missing
}

/// Blocking on the first call in a language.
fn in_app_language<'a>(notes: impl IntoIterator<Item = (&'a str, &'a mut String)>) {
    let Some(suffix) = changelog_suffix(crate::i18n::lang()) else { return };
    let Some(changelog) = CHANGELOGS.get(suffix, download_changelog) else { return };
    let missing = translate(&changelog, notes);
    if !missing.is_empty() {
        eprintln!(
            "mimvox: CHANGELOG_{suffix}.md has no section for {}; those notes stay in English",
            missing.join(", ")
        );
    }
}

fn found(update: Update) -> Found {
    let english = update.body.clone().unwrap_or_default();
    let mut notes = english.clone();
    in_app_language([(update.version.as_str(), &mut notes)]);
    Found {
        version: update.version.clone(),
        notes: Some(notes).filter(|n| !n.is_empty()),
        english: Some(english).filter(|n| !n.is_empty()),
        update: Some(update),
    }
}

/// Drops what is older than the last breaking release up to `current`. `list` is sorted newest first.
pub fn hide_outdated(list: &mut Vec<Release>, current: &Version) {
    let breaks = |r: &Release| r.english.lines().any(|l| l.trim().eq_ignore_ascii_case(BREAKING));
    let reached = |r: &Release| Version::parse(&r.version).is_ok_and(|v| v <= *current);
    if let Some(i) = list.iter().position(|r| reached(r) && breaks(r)) {
        list.truncate(i + 1);
    }
}

fn listed(list: Vec<ApiRelease>, current: &Version) -> Vec<Release> {
    let oldest = Version::parse(OLDEST).expect("valid OLDEST");
    let mut out: Vec<(Version, Release)> = list
        .into_iter()
        .filter(|r| !r.draft && !r.prerelease)
        .filter_map(|r| {
            let v =
                Version::parse(r.tag_name.trim_start_matches('v')).ok().filter(|v| *v >= oldest && v.pre.is_empty())?;
            let date = r.published_at.as_deref().and_then(|d| d.get(..10)).unwrap_or_default().to_owned();
            Some((v.clone(), Release::new(v.to_string(), date, r.body.unwrap_or_default())))
        })
        .collect();
    out.sort_by(|a, b| b.0.cmp(&a.0));
    out.dedup_by(|a, b| a.0 == b.0);
    let mut out = out.into_iter().map(|(_, r)| r).collect();
    hide_outdated(&mut out, current);
    out
}

/// Blocking. The installed version itself is refused.
pub fn fetch(version: &str) -> Result<Found, Failure> {
    let current = current().map_err(Failure::Log)?;
    let builder = UpdaterBuilder::new(current, config_at(&manifest(version), false))
        // reqwest counts this against the whole download body: 215 MB needs ~30 min on a 1 Mbit/s link
        .timeout(Duration::from_secs(30 * 60))
        .version_comparator(|current, release| release.version != current);
    let update = builder.build().map_err(log)?.check().map_err(log)?;
    let update = update.ok_or_else(|| Failure::Said(tf("update.same_version", &[("version", &version)])))?;
    Ok(found(update))
}

/// Blocking. `Ok(None)`: this is the newest.
pub fn check() -> Result<Option<Found>, Failure> {
    let builder = UpdaterBuilder::new(current().map_err(Failure::Log)?, config(false)).timeout(Duration::from_secs(30));
    let update = builder.build().map_err(log)?.check().map_err(log)?;
    Ok(update.map(found))
}

enum Ready {
    Installer(Box<Update>, Vec<u8>),
    /// The package waits in apt's own folder.
    Apt,
}

static READY: Mutex<Option<Ready>> = Mutex::new(None);
static RELAUNCH: AtomicBool = AtomicBool::new(false);

/// Blocking. `progress` gets the bytes received so far and the size when known.
pub fn download(found: &Found, progress: impl Fn(u64, Option<u64>)) -> Result<(), Failure> {
    let update = found.update.as_ref().ok_or_else(|| Failure::Said(t("update.preview")))?;
    if kind() == Kind::Apt {
        apt::download(progress).map_err(|e| {
            eprintln!("mimvox: apt could not download the update: {e}");
            Failure::Said(t("update.apt_failed"))
        })?;
        *READY.lock().unwrap_or_else(|e| e.into_inner()) = Some(Ready::Apt);
        return Ok(());
    }
    let got = std::sync::atomic::AtomicU64::new(0);
    let bytes = update
        .download_extended(|n, total| progress(got.fetch_add(n as u64, Ordering::Relaxed) + n as u64, total), || {})
        .map_err(log)?;
    *READY.lock().unwrap_or_else(|e| e.into_inner()) = Some(Ready::Installer(Box::new(update.clone()), bytes));
    Ok(())
}

pub fn discard_pending() {
    READY.lock().unwrap_or_else(|e| e.into_inner()).take();
}

pub fn relaunch_after_install() {
    RELAUNCH.store(true, Ordering::Relaxed);
}

/// On Windows the installer takes over and this process ends here.
pub fn install_pending() {
    let Some(ready) = READY.lock().unwrap_or_else(|e| e.into_inner()).take() else { return };
    let relaunch = RELAUNCH.load(Ordering::Relaxed);
    let (mut update, bytes) = match ready {
        Ready::Installer(update, bytes) => (update, bytes),
        Ready::Apt => {
            if let Err(e) = apt::install() {
                eprintln!("mimvox: the update could not be installed: {e}");
            }
            if let Some(Err(e)) = apt::app().filter(|_| relaunch).map(|app| start_again(&app, false)) {
                eprintln!("mimvox: the updated app could not be started: {e}");
            }
            return;
        }
    };
    update.config = config(relaunch);
    let new_version = update.version.clone();
    if let Err(e) = update.install(bytes) {
        eprintln!("mimvox: the update could not be installed: {e}");
        return;
    }
    let appimage = std::env::var_os("APPIMAGE")
        .and_then(|path| FullPath::full(path).ok())
        .map(|path| rename_appimage(path, &new_version));
    #[cfg(target_os = "linux")]
    if let Some(image) = &appimage {
        crate::desktop::follow(image);
    }
    if relaunch {
        let started = if cfg!(target_os = "macos") {
            app_bundle().map(|app| start_again(&app, true))
        } else {
            appimage.map(|image| start_again(&image, false))
        };
        if let Some(Err(e)) = started {
            eprintln!("mimvox: the updated app could not be started: {e}");
        }
    }
}

/// Rune's single-instance check in the new process waits for this pid to exit; without it the new process could
/// hand its launch to this exiting one and quit.
const RELAUNCH_AFTER: &str = "RUNE_RELAUNCH_AFTER";

fn relaunch_command(target: &FullPath, bundle: bool) -> Result<Command, Refused> {
    let after = std::process::id().to_string();
    if bundle {
        let mut open = path::program("open");
        open.args(["-n"]).path_arg(target)?.args(["--env".to_owned(), format!("{RELAUNCH_AFTER}={after}")]);
        Ok(open)
    } else {
        let mut app = target.command()?;
        app.env(RELAUNCH_AFTER, after);
        Ok(app)
    }
}

fn start_again(target: &FullPath, bundle: bool) -> std::io::Result<std::process::Child> {
    relaunch_command(target, bundle)?.spawn()
}

/// A name carrying the old version (as downloaded) changes to the new one; any other name stays.
fn rename_appimage(path: FullPath, new_version: &str) -> FullPath {
    let old = format!("_{}_", env!("CARGO_PKG_VERSION"));
    let Some(name) = path.file_name().and_then(|n| n.to_str()).filter(|n| n.contains(&old)) else { return path };
    let Ok(renamed) = path.with_file_name(name.replacen(&old, &format!("_{new_version}_"), 1)) else { return path };
    if renamed.exists() {
        return path; // never overwrite another file
    }
    match path.rename(&renamed) {
        Ok(()) => renamed,
        Err(e) => {
            eprintln!("mimvox: the updated AppImage keeps its old name ({e})");
            path
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn api(tag: &str, prerelease: bool) -> ApiRelease {
        ApiRelease {
            tag_name: tag.into(),
            body: Some(format!("notes {tag}")),
            published_at: Some("2026-11-14T16:45:45Z".into()),
            draft: false,
            prerelease,
        }
    }

    #[test]
    fn lists_releases_from_the_oldest_installable_one_newest_first() {
        let list = vec![
            api("v0.2.0", false),
            api("v0.1.5", true),
            api("v0.1.4", false),
            api("v0.3.0", false),
            api("v0.4.0", true),
            api("v0.10.0", false),
        ];
        let got = listed(list, &Version::new(0, 10, 0));
        let versions: Vec<_> = got.iter().map(|r| r.version.as_str()).collect();
        assert_eq!(versions, ["0.10.0", "0.3.0", "0.2.0"]);
        assert_eq!(got[1].date, "2026-11-14");
        assert_eq!(got[1].notes, "notes v0.3.0");
    }

    #[test]
    fn a_breaking_release_hides_every_version_before_it_once_it_is_installed() {
        let breaking = |tag| ApiRelease {
            body: Some("* One.\r\n\r\n### Breaking changes\r\n\r\n* Two.".into()),
            ..api(tag, false)
        };
        let seen = |current: &str| -> Vec<String> {
            let list = vec![
                api("v0.11.0", false),
                breaking("v0.12.0"),
                api("v0.13.0", false),
                breaking("v0.14.0"),
                api("v0.15.0", false),
            ];
            listed(list, &Version::parse(current).unwrap()).into_iter().map(|r| r.version).collect()
        };
        assert_eq!(seen("0.11.0"), ["0.15.0", "0.14.0", "0.13.0", "0.12.0", "0.11.0"]);
        assert_eq!(seen("0.13.0"), ["0.15.0", "0.14.0", "0.13.0", "0.12.0"]);
        assert_eq!(seen("0.14.0"), ["0.15.0", "0.14.0"]);
        assert_eq!(seen("0.15.0"), ["0.15.0", "0.14.0"]);
    }

    #[test]
    fn the_changelog_spells_the_breaking_heading_as_the_app_reads_it() {
        let headings = include_str!("../../../CHANGELOG.md").lines().filter(|l| l.starts_with('#'));
        for heading in headings.filter(|l| l.to_lowercase().contains("breaking")) {
            assert_eq!(heading, BREAKING);
        }
    }

    const CHANGELOG: &str = "# Changelog\n\n## 0.10.01\n\n* Hundertundeins.\n\n## 0.10.0\n\n* Hundert.\n\n### Details\n\n* Mehr.\n\n## 0.9.4\n\n* Neun.\n";

    #[test]
    fn a_relaunched_app_waits_for_this_one_to_exit() {
        let pid = std::process::id().to_string();
        let target = FullPath::full(std::env::temp_dir().join("Mimvox_0.10.3_x86_64.AppImage")).unwrap();
        let image = relaunch_command(&target, false).unwrap();
        assert_eq!(image.get_program(), target.as_os_str());
        let envs: Vec<_> = image.get_envs().collect();
        assert_eq!(envs, [(std::ffi::OsStr::new(RELAUNCH_AFTER), Some(std::ffi::OsStr::new(&pid)))]);
        let app = FullPath::full(std::env::temp_dir().join("Mimvox.app")).unwrap();
        let bundle = relaunch_command(&app, true).unwrap();
        assert_eq!(bundle.get_program(), "open");
        let args: Vec<_> = bundle.get_args().collect();
        let after = format!("RUNE_RELAUNCH_AFTER={pid}");
        assert_eq!(args, [std::ffi::OsStr::new("-n"), app.as_os_str(), "--env".as_ref(), after.as_ref()]);
    }

    #[test]
    fn a_section_runs_from_its_heading_to_the_next_one() {
        assert_eq!(section(CHANGELOG, "0.10.0").as_deref(), Some("* Hundert.\n\n### Details\n\n* Mehr."));
        assert_eq!(section(CHANGELOG, "0.10.01").as_deref(), Some("* Hundertundeins."));
        assert_eq!(section(CHANGELOG, "0.9.4").as_deref(), Some("* Neun."));
        assert_eq!(section(CHANGELOG, "0.10.1"), None);
        assert_eq!(section(CHANGELOG, "0.10"), None);
        assert_eq!(section("## 0.10.0\r\n\r\n* Windows.\r\n", "0.10.0").as_deref(), Some("* Windows."));
        assert_eq!(section("## 0.10.0\n\n## 0.9.4\n", "0.10.0"), None);
    }

    #[test]
    fn notes_without_a_section_stay_in_english() {
        let mut notes = ["english 0.10.2", "english 0.10.0", "english 0.9.4", "english 0.8.0"].map(String::from);
        let versions = ["0.10.2", "0.10.0", "0.9.4", "0.8.0"];
        let missing = translate(CHANGELOG, versions.into_iter().zip(notes.iter_mut()));
        assert_eq!(notes[0], "english 0.10.2");
        assert!(notes[1].starts_with("* Hundert."));
        assert_eq!(notes[2], "* Neun.");
        assert_eq!(notes[3], "english 0.8.0");
        assert_eq!(missing, ["0.10.2"]);
    }

    #[test]
    fn a_changelog_is_fetched_once_even_when_it_fails() {
        let cache = Changelogs(Mutex::new(BTreeMap::new()));
        let calls = std::cell::Cell::new(0);
        let failing = |_: &str| {
            calls.set(calls.get() + 1);
            Err("offline".to_owned())
        };
        assert!(cache.get("DE", failing).is_none());
        assert!(cache.get("DE", failing).is_none());
        let fetched = |s: &str| {
            calls.set(calls.get() + 1);
            Ok(format!("## 0.10.0\n\n* {s}"))
        };
        assert_eq!(cache.get("UK", fetched).as_deref(), Some("## 0.10.0\n\n* UK"));
        assert_eq!(cache.get("UK", fetched).as_deref(), Some("## 0.10.0\n\n* UK"));
        assert_eq!(calls.get(), 2);
    }

    #[test]
    fn every_other_language_has_a_readme_suffix() {
        let readme = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../docs/readme");
        for lang in Lang::ALL {
            match changelog_suffix(lang) {
                Some(suffix) => assert!(readme.join(format!("README_{suffix}.md")).is_file(), "{lang:?}"),
                None => assert_eq!(lang, Lang::En),
            }
        }
    }
}
