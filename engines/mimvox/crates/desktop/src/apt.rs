//! Updates of the `.deb`: apt installs them from the source the package adds (`scripts/build/deb`), through a helper
//! that runs as root without a password and can only update Mimvox.

use crate::engine::path::{self, FullPath};
use std::io::{BufRead, BufReader};
use std::path::Path;
use std::process::{Command, Stdio};
use std::sync::OnceLock;

const APP: &str = "/usr/bin/mimvox";
const HELPER: &str = "/usr/lib/mimvox/bin/apt-update";
const SOURCE: &str = "/etc/apt/sources.list.d/mimvox.sources";

/// Installed by the package, with its source turned on and a system that can run the helper.
pub fn available() -> bool {
    static KNOWN: OnceLock<bool> = OnceLock::new();
    *KNOWN.get_or_init(|| {
        cfg!(target_os = "linux")
            && std::env::current_exe().is_ok_and(|exe| exe == Path::new(APP))
            && Path::new(HELPER).is_file()
            && ["/usr/bin/pkexec", "/bin/pkexec"].iter().any(|p| Path::new(p).is_file())
            && std::fs::read_to_string(SOURCE).is_ok_and(|text| enabled(&text))
    })
}

fn enabled(source: &str) -> bool {
    !source
        .lines()
        .filter_map(|l| l.split_once(':'))
        .any(|(name, value)| name.trim().eq_ignore_ascii_case("enabled") && value.trim().eq_ignore_ascii_case("no"))
}

fn helper(step: &str) -> Command {
    let mut command = path::program("pkexec");
    command.args(["--disable-internal-agent", HELPER, step]).stdin(Stdio::null());
    command
}

/// Blocking. `progress` gets the bytes received so far and the size.
pub fn download(progress: impl Fn(u64, Option<u64>)) -> Result<(), String> {
    let mut child = helper("download").stdout(Stdio::piped()).spawn().map_err(|e| e.to_string())?;
    let out = child.stdout.take().expect("piped stdout");
    let mut size = None;
    for line in BufReader::new(out).lines().map_while(Result::ok) {
        if let Some(bytes) = line.strip_prefix("size:") {
            size = bytes.trim().parse().ok();
        } else if let (Some(share), Some(size)) = (share(&line), size) {
            progress((share * size as f64) as u64, Some(size));
        }
    }
    ended(child.wait())
}

/// Blocking. Installs what [`download`] fetched.
pub fn install() -> Result<(), String> {
    ended(helper("install").stdout(Stdio::null()).status())
}

fn ended(status: std::io::Result<std::process::ExitStatus>) -> Result<(), String> {
    match status {
        Ok(status) if status.success() => Ok(()),
        Ok(status) => Err(format!("apt-update ended with {status}")),
        Err(e) => Err(e.to_string()),
    }
}

/// apt writes `dlstatus:<file>:<percent>:<what it does>`.
fn share(line: &str) -> Option<f64> {
    let percent: f64 = line.strip_prefix("dlstatus:")?.split(':').nth(1)?.trim().parse().ok()?;
    Some((percent / 100.0).clamp(0.0, 1.0))
}

pub fn app() -> Option<FullPath> {
    FullPath::full(APP).ok()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reads_the_progress_of_apt() {
        assert_eq!(share("dlstatus:1:45.5000:Retrieving file 1 of 1 (2s remaining)"), Some(0.455));
        assert_eq!(share("pmstatus:mimvox:20.0000:Unpacking mimvox (amd64)"), None);
        assert_eq!(share("dlstatus:1"), None);
    }

    #[test]
    fn a_source_the_user_turned_off_is_left_alone() {
        assert!(enabled("Types: deb\nURIs: https://example.org/\n"));
        assert!(enabled("# Add the line \"Enabled: no\" to turn them off.\nEnabled: yes\n"));
        assert!(!enabled("Types: deb\nenabled: No\n"));
    }
}
