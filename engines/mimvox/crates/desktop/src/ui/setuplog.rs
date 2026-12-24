//! `logs/setup.log`: everything a setup run prints, kept on disk as it arrives so a failure can be read afterwards.

use crate::engine::path::FullPath;
use std::ffi::OsString;
use std::fs::OpenOptions;
use std::io::Write;
use std::sync::{Arc, Mutex};

const KEEP_BYTES: u64 = 5 * 1024 * 1024;
const NAME: &str = "setup.log";

pub struct SetupLog {
    file: Option<std::fs::File>,
    path: Option<FullPath>,
}

/// Shared by the threads that read setup's two streams.
pub type Shared = Arc<Mutex<SetupLog>>;

fn now() -> String {
    chrono::Local::now().format("%Y-%m-%d %H:%M:%S %:z").to_string()
}

/// The first of the folders that can be made and written in; a full log is put aside as `setup.log.1`.
fn open_in(folders: &[FullPath]) -> Option<(std::fs::File, FullPath)> {
    folders.iter().find_map(|folder| {
        let logs = folder.join("logs");
        logs.create_dir_all().ok()?;
        let path = logs.join(NAME);
        if path.metadata().is_ok_and(|m| m.len() > KEEP_BYTES) {
            let _ = path.rename(&logs.join("setup.log.1"));
        }
        let file = path.open_with(OpenOptions::new().create(true).append(true)).ok()?;
        Some((file, path))
    })
}

impl SetupLog {
    /// Starts a run's entry in the data folder's log, or the app's config folder's when the data folder is no use.
    pub fn begin(data: Option<&FullPath>, args: &[OsString]) -> Shared {
        Self::begin_in(data, crate::engine::config_dir().as_ref(), args)
    }

    /// For a run that moves the data folder: its log stays out of the folder being moved.
    pub fn begin_config(args: &[OsString]) -> Shared {
        Self::begin_in(None, crate::engine::config_dir().as_ref(), args)
    }

    pub fn begin_in(data: Option<&FullPath>, config: Option<&FullPath>, args: &[OsString]) -> Shared {
        let folders: Vec<FullPath> = data.into_iter().chain(config).cloned().collect();
        let (file, path) = open_in(&folders).unzip();
        let mut log = Self { file, path };
        let args: Vec<String> = args.iter().map(|a| a.to_string_lossy().into_owned()).collect();
        log.put(&format!("[{}] setup started: {}", now(), args.join(" ")));
        Arc::new(Mutex::new(log))
    }

    pub fn path(&self) -> Option<FullPath> {
        self.path.clone()
    }

    pub fn line(&mut self, line: &str) {
        self.put(line);
    }

    pub fn end(&mut self, code: Option<i32>, signal: Option<i32>) {
        let how = match (code, signal) {
            (Some(c), _) => format!("exit code {c}"),
            (None, Some(sig)) => format!("signal {sig}"),
            (None, None) => "no exit code".to_owned(),
        };
        self.put(&format!("[{}] setup ended: {how}", now()));
    }

    /// A log that cannot be written never stops setup: it is given up for the rest of the run.
    fn put(&mut self, line: &str) {
        if let Some(file) = &mut self.file
            && file.write_all(format!("{line}\n").as_bytes()).is_err()
        {
            self.file = None;
        }
    }
}

pub fn signal(status: &std::process::ExitStatus) -> Option<i32> {
    #[cfg(unix)]
    {
        use std::os::unix::process::ExitStatusExt;
        status.signal()
    }
    #[cfg(not(unix))]
    {
        let _ = status;
        None
    }
}

pub fn line(log: &Shared, line: &str) {
    log.lock().unwrap_or_else(|e| e.into_inner()).line(line);
}

pub fn end(log: &Shared, code: Option<i32>, signal: Option<i32>) {
    log.lock().unwrap_or_else(|e| e.into_inner()).end(code, signal);
}

#[cfg(test)]
mod tests {
    use super::*;

    fn scratch(name: &str) -> FullPath {
        let dir = std::env::temp_dir().join(format!("mimvox-setuplog-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        FullPath::full(dir).unwrap()
    }

    fn args() -> Vec<OsString> {
        vec!["--gui".into(), "--add".into(), "noise".into()]
    }

    #[test]
    fn a_run_has_a_header_its_lines_as_they_come_and_a_footer() {
        let data = scratch("run");
        let log = SetupLog::begin_in(Some(&data), None, &args());
        let path = log.lock().unwrap().path().unwrap();
        assert_eq!(path.as_path(), data.join("logs").join("setup.log").as_path());
        line(&log, "error: uv failed");
        let so_far = path.read_to_string().unwrap();
        assert!(so_far.lines().next().unwrap().ends_with("setup started: --gui --add noise"));
        assert!(so_far.ends_with("error: uv failed\n"), "{so_far}");
        line(&log, "@@mimvox {\"event\":\"stopped\"}");
        end(&log, Some(2), None);
        let all = path.read_to_string().unwrap();
        let lines: Vec<_> = all.lines().collect();
        assert_eq!(lines[2], "@@mimvox {\"event\":\"stopped\"}");
        assert!(lines[3].ends_with("setup ended: exit code 2"));
        let signalled = SetupLog::begin_in(Some(&data), None, &args());
        end(&signalled, None, Some(15));
        assert!(path.read_to_string().unwrap().ends_with("setup ended: signal 15\n"));
        let _ = data.remove_dir_all();
    }

    #[test]
    fn a_data_folder_that_cannot_be_used_sends_the_log_to_the_config_folder() {
        let base = scratch("fallback");
        std::fs::write(base.join("not-a-folder").as_path(), b"").unwrap();
        let data = base.join("not-a-folder");
        let config = base.join("config");
        let log = SetupLog::begin_in(Some(&data), Some(&config), &args());
        let path = log.lock().unwrap().path().unwrap();
        assert_eq!(path.as_path(), config.join("logs").join("setup.log").as_path());
        line(&log, "kept");
        assert!(path.read_to_string().unwrap().ends_with("kept\n"));

        let nowhere = SetupLog::begin_in(Some(&data), Some(&data), &args());
        assert!(nowhere.lock().unwrap().path().is_none());
        line(&nowhere, "dropped");
        end(&nowhere, Some(1), None);
        let _ = base.remove_dir_all();
    }

    #[test]
    fn a_log_over_five_megabytes_is_put_aside_at_the_start_of_the_next_run() {
        let data = scratch("rotate");
        let logs = data.join("logs");
        logs.create_dir_all().unwrap();
        logs.join("setup.log.1").write(b"older").unwrap();
        logs.join("setup.log").write(vec![b'x'; (KEEP_BYTES + 1) as usize]).unwrap();
        let log = SetupLog::begin_in(Some(&data), None, &args());
        let path = log.lock().unwrap().path().unwrap();
        assert_eq!(logs.join("setup.log.1").metadata().unwrap().len(), KEEP_BYTES + 1);
        assert!(path.read_to_string().unwrap().starts_with('['));

        line(&log, "more");
        let _ = SetupLog::begin_in(Some(&data), None, &args());
        assert!(logs.join("setup.log.1").metadata().unwrap().len() == KEEP_BYTES + 1, "a small log stays");
        assert!(path.read_to_string().unwrap().contains("more"));
        let _ = data.remove_dir_all();
    }
}
