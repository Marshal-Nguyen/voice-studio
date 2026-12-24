mod changelog;
mod shots;

use std::path::{Path, PathBuf};
use std::process::Command;

use anyhow::{Context, Result, bail, ensure};
use clap::{Parser, Subcommand};
use semver::Version;

#[derive(Parser)]
#[command(about = "Release tasks for Mimvox")]
struct Cli {
    #[command(subcommand)]
    task: Task,
}

#[derive(Subcommand)]
enum Task {
    /// Cut chore/release-X.Y.Z from origin/master: versions, changelogs, screenshots when the UI changed, pull request.
    Release {
        version: Version,
        /// Render the screenshots and demo.gif even when nothing under the UI folders changed.
        #[arg(long, conflicts_with = "no_shots")]
        shots: bool,
        /// Keep the screenshots and demo.gif as they are.
        #[arg(long)]
        no_shots: bool,
        /// Stop after the release commit: no push, no pull request.
        #[arg(long)]
        local: bool,
    },
    /// Render the screenshots and demo.gif with the release build in target/release.
    Shots,
}

fn main() -> Result<()> {
    let repo = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").canonicalize()?;
    match Cli::parse().task {
        Task::Release { version, shots, no_shots, local } => release(&repo, &version, shots, no_shots, local),
        Task::Shots => shots::render(&repo),
    }
}

fn run(repo: &Path, program: &str, args: &[&str]) -> Result<()> {
    let status =
        Command::new(program).args(args).current_dir(repo).status().with_context(|| format!("start {program}"))?;
    ensure!(status.success(), "{program} {} failed ({status})", args.join(" "));
    Ok(())
}

fn output(repo: &Path, program: &str, args: &[&str]) -> Result<String> {
    let out =
        Command::new(program).args(args).current_dir(repo).output().with_context(|| format!("start {program}"))?;
    ensure!(
        out.status.success(),
        "{program} {} failed: {}",
        args.join(" "),
        String::from_utf8_lossy(&out.stderr).trim()
    );
    Ok(String::from_utf8(out.stdout)?.trim().to_owned())
}

/// The `[package]` version of a manifest: its first `version = "..."` line.
fn package_version(manifest: &str) -> Option<&str> {
    manifest.lines().find_map(|l| l.strip_prefix("version = \"")?.split('"').next())
}

/// The first line that is exactly `version = "<from>"` (plus a trailing comment) gets `<to>`.
fn bump(text: &str, from: &str, to: &str) -> Option<String> {
    let old = format!("version = \"{from}\"");
    let at = text.lines().position(|l| l == old || l.starts_with(&format!("{old} #")))?;
    let mut lines: Vec<String> = text.lines().map(str::to_owned).collect();
    lines[at] = lines[at].replacen(&old, &format!("version = \"{to}\""), 1);
    let mut out = lines.join("\n");
    if text.ends_with('\n') {
        out.push('\n');
    }
    Some(out)
}

fn manifests(repo: &Path) -> Result<Vec<PathBuf>> {
    let mut found: Vec<PathBuf> = std::fs::read_dir(repo.join("crates"))?
        .map(|e| e.map(|e| e.path().join("Cargo.toml")))
        .collect::<Result<_, _>>()?;
    found.retain(|p| p.is_file());
    found.sort();
    Ok(found)
}

fn release(repo: &Path, version: &Version, shots: bool, no_shots: bool, local: bool) -> Result<()> {
    ensure!(
        output(repo, "git", &["status", "--porcelain"])?.is_empty(),
        "the working tree has changes; commit or set them aside first"
    );
    run(repo, "git", &["fetch", "--quiet", "origin", "master", "--tags"])?;
    ensure!(
        output(repo, "git", &["rev-parse", "HEAD"])? == output(repo, "git", &["rev-parse", "origin/master"])?,
        "check out origin/master first (git switch --detach origin/master)"
    );

    let desktop = std::fs::read_to_string(repo.join("crates/desktop/Cargo.toml"))?;
    let current = package_version(&desktop).context("no version in crates/desktop/Cargo.toml")?.to_owned();
    ensure!(*version > Version::parse(&current)?, "{version} is not newer than {current}");
    let to = version.to_string();

    let files = changelog::files(repo)?;
    let texts: Vec<(String, String)> = files
        .iter()
        .map(|p| Ok((p.file_name().unwrap_or_default().to_string_lossy().into_owned(), std::fs::read_to_string(p)?)))
        .collect::<Result<_>>()?;
    changelog::check(&texts)?;
    let notes = changelog::notes(&texts[0].1);
    ensure!(!notes.is_empty(), "CHANGELOG.md has nothing under {}", changelog::UNRELEASED);

    let branch = format!("chore/release-{to}");
    run(repo, "git", &["switch", "--quiet", "-c", &branch])?;

    let mut bumped = 0;
    for manifest in manifests(repo)? {
        let text = std::fs::read_to_string(&manifest)?;
        if package_version(&text) == Some(current.as_str()) {
            std::fs::write(&manifest, bump(&text, &current, &to).context("version line")?)?;
            bumped += 1;
        }
    }
    let packager = repo.join("crates/desktop/Packager.toml");
    let text = std::fs::read_to_string(&packager)?;
    std::fs::write(&packager, bump(&text, &current, &to).context("no version line in Packager.toml")?)?;
    run(repo, "cargo", &["update", "--quiet", "--workspace", "--offline"])?;
    for (path, (_, text)) in files.iter().zip(&texts) {
        std::fs::write(path, changelog::rename(text, &to).with_context(|| path.display().to_string())?)?;
    }
    println!("{bumped} crates and Packager.toml at {to}; Unreleased is now {to} in {} changelogs", files.len());

    let ui_changed = {
        let mut args = vec!["diff", "--quiet"];
        let tag = format!("v{current}");
        args.extend([tag.as_str(), "HEAD", "--"]);
        args.extend(shots::UI);
        !Command::new("git").args(&args).current_dir(repo).status()?.success()
    };
    if shots || (ui_changed && !no_shots) {
        println!("rendering the screenshots and demo.gif");
        run(repo, "cargo", &["build", "--quiet", "--release", "--package", "mimvox"])?;
        shots::render(repo)?;
    } else {
        println!("screenshots kept: nothing under {} changed since v{current}", shots::UI.join(", "));
    }

    run(repo, "git", &["add", "--all"])?;
    run(repo, "git", &["commit", "--quiet", "-m", &format!("chore(release): {to}")])?;
    if local {
        println!("committed on {branch}; push it and open the pull request when ready");
        return Ok(());
    }
    run(repo, "git", &["push", "--quiet", "-u", "origin", &branch])?;
    let body = format!("Version {to}.\n\n{notes}");
    let url = output(
        repo,
        "gh",
        &[
            "pr",
            "create",
            "--base",
            "master",
            "--head",
            &branch,
            "--title",
            &format!("chore(release): {to}"),
            "--body",
            &body,
        ],
    )?;
    println!("{url}\nmerge it when every check is green, then tag the merge commit v{to} and push the tag");
    if url.is_empty() {
        bail!("gh printed no pull request");
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_package_version_changes() {
        let manifest =
            "[package]\nname = \"x\"\nversion = \"0.10.5\"\n\n[dependencies]\nfoo = { version = \"0.10.5\" }\n";
        assert_eq!(package_version(manifest), Some("0.10.5"));
        let out = bump(manifest, "0.10.5", "0.10.6").unwrap();
        assert_eq!(
            out,
            "[package]\nname = \"x\"\nversion = \"0.10.6\"\n\n[dependencies]\nfoo = { version = \"0.10.5\" }\n"
        );
    }

    #[test]
    fn the_packager_comment_stays() {
        let line = "version = \"0.10.5\" # keep equal to crates/desktop/Cargo.toml (the build scripts check it)\n";
        assert_eq!(
            bump(line, "0.10.5", "0.10.6").unwrap(),
            "version = \"0.10.6\" # keep equal to crates/desktop/Cargo.toml (the build scripts check it)\n"
        );
    }
}
