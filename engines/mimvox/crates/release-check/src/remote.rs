use anyhow::{Context, Result, bail};
use serde::Deserialize;
use std::collections::BTreeMap;
use std::fs::File;
use std::path::Path;
use std::process::{Child, Command, Stdio};

pub const TEST_DIR: &str = "mimvox-release-check";

#[derive(Deserialize, Clone, Copy, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum Os {
    Linux,
    Windows,
}

#[derive(Deserialize, Clone, Copy)]
#[serde(rename_all = "lowercase")]
pub enum Backend {
    Gpu,
    Cpu,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Machine {
    pub name: String,
    pub host: String,
    pub os: Os,
    pub backend: Backend,
    /// uv on the machine; `~` is the home folder.
    pub uv: String,
    /// Models not to run, with the reason the table shows.
    #[serde(default)]
    pub skip: BTreeMap<String, String>,
}

/// A machine reached over SSH, with its test folder `<home>/mimvox-release-check`.
pub struct Remote<'a> {
    pub machine: &'a Machine,
    home: String,
}

impl<'a> Remote<'a> {
    pub fn connect(machine: &'a Machine) -> Result<Self> {
        let mut remote = Self { machine, home: String::new() };
        let script = match machine.os {
            Os::Linux => "printf %s \"$HOME\"",
            Os::Windows => "echo %USERPROFILE%",
        };
        remote.home = remote.output(script).context("connecting over SSH")?.trim().to_owned();
        if remote.home.is_empty() {
            bail!("{} did not name its home folder", machine.host);
        }
        Ok(remote)
    }

    fn sep(&self) -> char {
        if self.machine.os == Os::Windows { '\\' } else { '/' }
    }

    /// `rel` (with `/`) inside the test folder.
    pub fn path(&self, rel: &str) -> String {
        let sep = self.sep();
        let mut path = format!("{}{sep}{TEST_DIR}", self.home);
        if !rel.is_empty() {
            path.push(sep);
            path.push_str(&rel.replace('/', &sep.to_string()));
        }
        path
    }

    pub fn uv(&self) -> String {
        match self.machine.uv.strip_prefix('~') {
            Some(rest) => format!("{}{rest}", self.home),
            None => self.machine.uv.clone(),
        }
    }

    pub fn quote(&self, text: &str) -> String {
        match self.machine.os {
            Os::Linux => format!("'{}'", text.replace('\'', r"'\''")),
            Os::Windows => format!("\"{text}\""),
        }
    }

    /// Commands that set `vars` for what follows them in the same script.
    pub fn env(&self, vars: &[(&str, String)]) -> String {
        vars.iter()
            .map(|(name, value)| match self.machine.os {
                Os::Linux => format!("export {name}={}; ", self.quote(value)),
                Os::Windows => format!("set \"{name}={value}\" && "),
            })
            .collect()
    }

    /// The variables that keep setup and the engine off the machine's real profile.
    pub fn isolation(&self) -> Vec<(&'static str, String)> {
        match self.machine.os {
            Os::Linux => vec![
                ("XDG_CONFIG_HOME", self.path("config")),
                ("XDG_CACHE_HOME", self.path("cache")),
                ("XDG_DATA_HOME", self.path("share")),
            ],
            Os::Windows => vec![("LOCALAPPDATA", self.path("localappdata"))],
        }
    }

    fn command(&self, script: &str) -> Command {
        let mut command = Command::new("ssh");
        command.args(["-T", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR", "-o", "ServerAliveInterval=30"]);
        command.arg(&self.machine.host);
        command.arg(match self.machine.os {
            Os::Linux => format!("sh -c {}", self.quote(script)),
            Os::Windows => script.to_owned(),
        });
        command
    }

    pub fn output(&self, script: &str) -> Result<String> {
        let out = self.command(script).stdin(Stdio::null()).output()?;
        if !out.status.success() {
            bail!("{} ({}): {}", script, out.status, String::from_utf8_lossy(&out.stderr).trim());
        }
        Ok(String::from_utf8_lossy(&out.stdout).into_owned())
    }

    /// Runs `script` with its output going to `log`; the exit code.
    pub fn run_logged(&self, script: &str, log: &Path) -> Result<i32> {
        let file = File::create(log)?;
        let status = self.command(script).stdin(Stdio::null()).stdout(file.try_clone()?).stderr(file).status()?;
        Ok(status.code().unwrap_or(-1))
    }

    pub fn spawn(&self, script: &str, stderr_log: &Path) -> Result<Child> {
        Ok(self
            .command(script)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(File::create(stderr_log)?)
            .spawn()?)
    }

    pub fn copy(&self, local: &Path, rel: &str) -> Result<()> {
        let status = Command::new("scp")
            .args(["-q", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR"])
            .arg(local)
            .arg(format!("{}:{TEST_DIR}/{rel}", self.machine.host))
            .status()?;
        if !status.success() {
            bail!("scp to {} failed ({status})", self.machine.host);
        }
        Ok(())
    }

    /// Ends every process started from the test folder, then deletes it.
    pub fn remove_test_dir(&self) -> Result<()> {
        let dir = self.path("");
        let script = match self.machine.os {
            Os::Linux => format!(
                "t={dir}; for p in /proc/[0-9]*; do case \"$(readlink \"$p/exe\" 2>/dev/null)\" in \"$t\"/*) \
                 kill -9 \"${{p#/proc/}}\";; esac; done; rm -rf \"$t\" && test ! -e \"$t\"",
                dir = self.quote(&dir)
            ),
            // `\\?\` lets rmdir delete paths longer than 260 characters (inside the virtual environments).
            Os::Windows => format!(
                "powershell -NoProfile -Command \"Get-Process | Where-Object {{ $_.Path -like '{dir}\\*' }} | \
                 Stop-Process -Force\" & if exist \"{dir}\" rmdir /s /q \"\\\\?\\{dir}\" & if exist \"{dir}\" exit 1"
            ),
        };
        self.output(&script).with_context(|| format!("deleting {dir}"))?;
        Ok(())
    }
}
