//! Engine client: spawns the Python engine and speaks docs/protocol over stdin/stdout.

#![allow(dead_code)]

pub mod path;
pub mod protocol;

use std::collections::VecDeque;
use std::fs::{self, File};
use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};

use path::{FullPath, PathArgs};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::mpsc::{self, Receiver};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::Duration;

use anyhow::{Context, anyhow};
use serde::Deserialize;
use serde_json::Value;

const APP_DIR: &str = "mimvox";
pub const FFMPEG: &str = if cfg!(windows) { "ffmpeg.exe" } else { "ffmpeg" };
const STDERR_TAIL_LINES: usize = 200;

#[derive(Clone, Debug)]
pub struct EngineConfig {
    pub runtime_toml: FullPath,
    pub engine_src: FullPath,
    pub data_dir: FullPath,
}

/// A path the environment or the pointer file tells Mimvox to use that cannot be used: nothing stands in for it.
#[derive(Debug)]
pub struct BadPath {
    /// The variable or the pointer file that names the path.
    pub source: String,
    /// The pointer file named it, not the environment.
    pub remembered: bool,
    /// The pointer names a folder that is not there, as on a drive that is not connected.
    pub missing: bool,
    /// Why it cannot be used, for the log.
    pub problem: String,
}

impl std::fmt::Display for BadPath {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{} names a path that cannot be used ({})", self.source, self.problem)
    }
}

impl std::error::Error for BadPath {}

/// The App Store build finds these in its own bundle and container, never where a variable points.
const OWN_PATHS: [&str; 5] = ["MIMVOX_RESOURCES", "MIMVOX_ENGINE_SRC", "MIMVOX_RUNTIME", "MIMVOX_UV", "MIMVOX_FFMPEG"];

fn heeded(name: &str) -> bool {
    !(cfg!(feature = "appstore") && OWN_PATHS.contains(&name))
}

/// Set and not empty; [`check_env`] has held it to what it names.
pub fn env_path(name: &str) -> Option<FullPath> {
    if !heeded(name) {
        return None;
    }
    std::env::var_os(name).filter(|v| !v.is_empty()).and_then(|v| FullPath::full(v).ok())
}

#[derive(Clone, Copy)]
enum Named {
    /// A folder, or nothing yet.
    Folder,
    PresentFolder,
    File,
    /// A file, or nothing yet.
    LaterFile,
    /// A folder or a file beside which ffmpeg is.
    Ffmpeg,
}

const NAMED: [(&str, Named); 6] = [
    ("MIMVOX_DATA", Named::Folder),
    ("MIMVOX_RUNTIME", Named::LaterFile),
    ("MIMVOX_RESOURCES", Named::PresentFolder),
    ("MIMVOX_ENGINE_SRC", Named::PresentFolder),
    ("MIMVOX_FFMPEG", Named::Ffmpeg),
    ("MIMVOX_UV", Named::File),
];

fn usable(given: &Path, named: Named) -> Result<(), path::Refused> {
    match named {
        Named::Folder => path::folder(given).map(|_| ()),
        Named::PresentFolder if path::folder(given)? => Ok(()),
        Named::PresentFolder => {
            Err(path::Refused { refusal: path::Refusal::Missing, detail: format!("{} is not there", given.display()) })
        }
        Named::File => path::input_file(given),
        Named::LaterFile if FullPath::full(given)?.exists() => path::input_file(given),
        Named::LaterFile => Ok(()),
        Named::Ffmpeg => {
            let given = FullPath::full(given)?;
            let folder = if given.is_dir() { Some(given) } else { given.parent() };
            let ffmpeg = folder.map(|f| f.join(FFMPEG));
            path::input_file(ffmpeg.as_deref().unwrap_or(Path::new("")))
        }
    }
}

fn told(name: &str, given: &Path, named: Named) -> Result<(), BadPath> {
    usable(given, named).map_err(|refused| BadPath {
        source: name.to_owned(),
        remembered: false,
        missing: false,
        problem: refused.to_string(),
    })
}

fn check_vars(var: impl Fn(&str) -> Option<std::ffi::OsString>) -> Result<(), BadPath> {
    for (name, named) in NAMED.into_iter().filter(|(name, _)| heeded(name)) {
        if let Some(given) = var(name).filter(|v| !v.is_empty()) {
            told(name, Path::new(&given), named)?;
        }
    }
    Ok(())
}

/// The paths a program of Mimvox is started with, each what it has to be; a program checks them before it uses any.
pub fn check_env() -> Result<(), BadPath> {
    check_vars(|name| std::env::var_os(name))
}

/// The fixed per-user folder of the pointer file (it never moves, so the data dir can).
fn pointer_base() -> Option<PathBuf> {
    #[cfg(target_os = "windows")]
    return dirs::data_local_dir();
    #[cfg(target_os = "macos")]
    return dirs::data_dir();
    #[cfg(not(any(target_os = "windows", target_os = "macos")))]
    return dirs::config_dir();
}

/// The fixed per-user folder `location.toml` lives in; the app's logs go to its `logs` when the data folder is no use.
pub fn config_dir() -> Option<FullPath> {
    pointer_base().and_then(|b| FullPath::full(b).ok()).map(|b| b.join(APP_DIR))
}

fn platform_data_dir() -> Option<PathBuf> {
    #[cfg(target_os = "windows")]
    return dirs::data_local_dir();
    #[cfg(not(target_os = "windows"))]
    return dirs::data_dir();
}

/// The data folder when neither `MIMVOX_DATA` nor the pointer file names one.
pub fn own_data_dir() -> Option<FullPath> {
    platform_data_dir().and_then(|d| FullPath::full(d).ok()).map(|d| d.join(APP_DIR))
}

#[derive(Deserialize)]
struct LocationToml {
    data_dir: String,
}

fn pointed(file: &Path, text: &str) -> Result<FullPath, BadPath> {
    let bad =
        |problem: String| BadPath { source: file.display().to_string(), remembered: true, missing: false, problem };
    let location: LocationToml = toml::from_str(text).map_err(|e| bad(e.to_string()))?;
    let dir = FullPath::folder(location.data_dir).map_err(|refused| BadPath {
        missing: refused.refusal == path::Refusal::Missing,
        ..bad(refused.to_string())
    })?;
    if dir.is_dir() { Ok(dir) } else { Err(BadPath { missing: true, ..bad(format!("{dir} is not there")) }) }
}

/// The App Store build's data folder is its container: there is no pointer to another.
fn pointer_file() -> Option<FullPath> {
    if cfg!(feature = "appstore") {
        return None;
    }
    pointer_base().and_then(|b| FullPath::full(b).ok()).map(|b| b.join(APP_DIR).join("location.toml"))
}

/// `MIMVOX_DATA`, else `data_dir` from the `location.toml` pointer written by setup, else the platform default. A
/// pointer that is there and names no folder that can be used is an error: the default is not the folder chosen.
pub fn default_data_dir() -> Result<Option<FullPath>, BadPath> {
    if let Some(dir) = std::env::var_os("MIMVOX_DATA").filter(|v| !v.is_empty()) {
        told("MIMVOX_DATA", Path::new(&dir), Named::Folder)?;
        return Ok(env_path("MIMVOX_DATA"));
    }
    if let Some(file) = pointer_file() {
        match file.read_to_string() {
            Ok(text) => return pointed(&file, &text).map(Some),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
            Err(e) => {
                return Err(BadPath {
                    source: file.display().to_string(),
                    remembered: true,
                    missing: false,
                    problem: e.to_string(),
                });
            }
        }
    }
    Ok(own_data_dir())
}

fn is_engine_src(dir: &FullPath) -> bool {
    dir.join("mimvox_engine/__init__.py").is_file()
}

fn is_resources_root(dir: &FullPath) -> bool {
    is_engine_src(&dir.join("engine/src"))
}

/// The folder that holds `engine/`, `presets/`, `tools/`; the layouts must match
/// `crates/desktop/Packager.toml`.
pub fn find_resources() -> Option<FullPath> {
    if let Some(p) = env_path("MIMVOX_RESOURCES") {
        return Some(p);
    }
    // dunce: Windows' own canonical form is a \\?\ path, which setup's file URIs and other tools cannot take.
    let exe_dir = std::env::current_exe()
        .ok()
        .and_then(|p| FullPath::full(p).ok())
        .map(|p| p.canonicalize().unwrap_or(p))
        .and_then(|p| p.parent());

    let ancestors = |dir: &FullPath| std::iter::successors(Some(dir.clone()), FullPath::parent).collect::<Vec<_>>();
    let mut candidates: Vec<FullPath> = Vec::new();
    if let Some(dir) = &exe_dir {
        candidates.push(dir.clone());
        if let Some(up) = dir.parent() {
            candidates.extend([up.join("Resources"), up.join("lib/mimvox")]);
        }
        candidates.push(dir.join("resources"));
        candidates.extend(ancestors(dir));
    }
    // A store build is never run from a checkout, and the folder it was built in must not be inside it.
    #[cfg(not(feature = "appstore"))]
    if let Ok(manifest) = FullPath::full(env!("CARGO_MANIFEST_DIR")) {
        candidates.extend(ancestors(&manifest));
    }
    candidates.into_iter().find(is_resources_root)
}

impl EngineConfig {
    pub fn discover() -> anyhow::Result<Self> {
        Self::discover_in(None)
    }

    /// [`EngineConfig::discover`] with `data_dir` in place of the usual data directory lookup when given.
    pub fn discover_in(data_dir: Option<FullPath>) -> anyhow::Result<Self> {
        let data_dir = match data_dir {
            Some(dir) => dir,
            None => {
                default_data_dir()?.ok_or_else(|| anyhow!("cannot determine the data directory; set MIMVOX_DATA"))?
            }
        };

        let runtime_toml = match env_path("MIMVOX_RUNTIME") {
            Some(p) => p,
            None => {
                let in_data = data_dir.join("runtime.toml");
                if in_data.is_file() {
                    in_data
                } else {
                    // Portable layouts: runtime.toml next to the executable.
                    let beside_exe = std::env::current_exe()
                        .ok()
                        .and_then(|p| FullPath::full(p).ok()?.parent())
                        .map(|d| d.join("runtime.toml"))
                        .filter(|p| p.is_file());
                    beside_exe.unwrap_or(in_data)
                }
            }
        };

        let engine_src = match env_path("MIMVOX_ENGINE_SRC") {
            Some(p) => p,
            None => find_resources().map(|r| r.join("engine/src")).ok_or_else(|| {
                anyhow!(
                    "engine sources not found (looked next to the executable, in bundle resources and in \
                     engine/src of a repo checkout); set MIMVOX_RESOURCES or MIMVOX_ENGINE_SRC"
                )
            })?,
        };

        Ok(Self { runtime_toml, engine_src, data_dir })
    }

    pub fn log_path(&self) -> FullPath {
        self.data_dir.join("logs/engine.log")
    }
}

#[derive(Debug, Deserialize)]
struct RuntimeToml {
    python: RuntimePython,
}

#[derive(Debug, Deserialize)]
struct RuntimePython {
    engine: String,
}

/// Reads `[python] engine` from runtime.toml (relative paths resolve against the file's directory).
fn read_engine_python(runtime_toml: &FullPath) -> anyhow::Result<FullPath> {
    let text = runtime_toml.read_to_string().with_context(|| {
        format!("cannot read {} (run the setup script first, or set MIMVOX_RUNTIME)", runtime_toml.display())
    })?;
    let parsed: RuntimeToml = toml::from_str(&text).with_context(|| {
        format!("invalid runtime.toml at {}: expected [python] engine = \"...\"", runtime_toml.display())
    })?;
    let given = Path::new(&parsed.python.engine);
    let python = match runtime_toml.parent() {
        Some(dir) => dir.resolve(given),
        None => FullPath::full(given),
    }
    .with_context(|| format!("invalid [python] engine in {}", runtime_toml.display()))?;
    if !python.is_file() {
        return Err(anyhow!(
            "engine interpreter from runtime.toml does not exist: {} (re-run the setup script)",
            python.display()
        ));
    }
    Ok(python)
}

#[derive(Debug)]
pub enum EngineMsg {
    Ready(Box<protocol::Hello>),
    Response { id: u64, result: Result<serde_json::Value, protocol::EngineError> },
    Event(protocol::Event),
    Exited { code: Option<i32>, stderr_tail: String },
}

/// Called on the client's reader thread for every message, in order. The `u64` is [`EngineClient::id`], so
/// messages from an engine that was replaced meanwhile can be told apart.
pub type EngineSink = Arc<dyn Fn(u64, EngineMsg) + Send + Sync>;

type StderrTail = Arc<Mutex<VecDeque<String>>>;

fn tail_string(tail: &StderrTail) -> String {
    let t = tail.lock().unwrap_or_else(|e| e.into_inner());
    t.iter().cloned().collect::<Vec<_>>().join("\n")
}

fn push_tail(tail: &StderrTail, line: String) {
    let mut t = tail.lock().unwrap_or_else(|e| e.into_inner());
    if t.len() >= STDERR_TAIL_LINES {
        t.pop_front();
    }
    t.push_back(line);
}

/// The installer and the uninstaller wait while it exists (scripts/build/inno.py, APP_MUTEX).
#[cfg(windows)]
pub const APP_MUTEX: &str = "Local\\Mimvox-running";

/// Holds [`APP_MUTEX`] until the process exits: the app and mimvox-server both keep installed files in use.
#[cfg(windows)]
pub fn hold_app_mutex() {
    use windows_sys::Win32::System::Threading::CreateMutexW;
    let name: Vec<u16> = APP_MUTEX.encode_utf16().chain(std::iter::once(0)).collect();
    // SAFETY: a NUL-terminated name; the handle is never closed, so the mutex lives as long as the process.
    let _ = unsafe { CreateMutexW(std::ptr::null(), 0, name.as_ptr()) };
}

/// Locked while an engine runs on a data dir, so the app and mimvox-server never run two engines on it.
pub const LOCK_FILE: &str = "engine.lock";

fn lock_data_dir(data_dir: &FullPath) -> anyhow::Result<Option<File>> {
    let Ok(file) = data_dir.join(LOCK_FILE).open_with(fs::OpenOptions::new().create(true).write(true).truncate(false))
    else {
        return Ok(None);
    };
    match file.try_lock() {
        Ok(()) => Ok(Some(file)),
        Err(fs::TryLockError::WouldBlock) => Err(anyhow!(
            "another Mimvox engine (the app or mimvox-server) is already running on {}",
            data_dir.display()
        )),
        // A filesystem without locks: run unguarded rather than not at all.
        Err(fs::TryLockError::Error(_)) => Ok(None),
    }
}

#[derive(Clone, Copy, Debug, Default)]
pub struct SpawnOptions {
    /// Unix: a process group of its own, so a terminal's Ctrl+C reaches only the client, which then shuts it down.
    pub own_process_group: bool,
    /// Commercial mode, with the number of its licence (1 to 1,048,575); None: Personal.
    pub commercial: Option<u32>,
}

const SHUTDOWN_GRACE: Duration = Duration::from_millis(2500);
/// How long the exit report waits for the last stderr lines after the process is gone.
const STDERR_FLUSH: Duration = Duration::from_millis(300);

pub struct EngineClient {
    id: u64,
    child: Arc<Mutex<Child>>,
    stdin: Mutex<Option<ChildStdin>>,
    sink: EngineSink,
    /// Signalled by the stdout reader once the process has exited (after stdout closed).
    exited: Mutex<Receiver<()>>,
    next_id: AtomicU64,
    stderr_tail: StderrTail,
    log_path: FullPath,
    shut_down: AtomicBool,
    _lock: Option<File>,
    #[cfg(windows)]
    _job: Option<std::os::windows::io::OwnedHandle>,
}

impl EngineClient {
    pub fn spawn(cfg: &EngineConfig, sink: EngineSink) -> anyhow::Result<Self> {
        Self::spawn_with(cfg, sink, SpawnOptions::default())
    }

    pub fn spawn_with(cfg: &EngineConfig, sink: EngineSink, opts: SpawnOptions) -> anyhow::Result<Self> {
        static NEXT_CLIENT: AtomicU64 = AtomicU64::new(1);
        let client_id = NEXT_CLIENT.fetch_add(1, Ordering::Relaxed);
        let python = read_engine_python(&cfg.runtime_toml)?;
        let pycache = cfg.data_dir.join("cache/pycache").plain()?;
        if !is_engine_src(&cfg.engine_src) {
            return Err(anyhow!(
                "engine sources not found at {} (expected mimvox_engine/__init__.py inside)",
                cfg.engine_src.display()
            ));
        }
        cfg.data_dir.create_dir_all().with_context(|| format!("cannot create data dir {}", cfg.data_dir.display()))?;
        let lock = lock_data_dir(&cfg.data_dir)?;

        let mut cmd = engine_command(&python, &cfg.engine_src)?;
        if std::env::var_os("MIMVOX_PRESETS").is_none_or(|v| v.is_empty()) {
            let presets = cfg.engine_src.parent().and_then(|src| src.parent()).map(|r| r.join("presets"));
            if let Some(dir) = presets.filter(|d| d.is_dir()) {
                cmd.env("MIMVOX_PRESETS", dir.plain()?);
            }
        }
        cmd.args(["serve", "--runtime"])
            .path_arg(&cfg.runtime_toml)?
            .args(["--data-dir"])
            .path_arg(&cfg.data_dir)?
            // Bytecode caches in the data folder: an installed app's folder may be read-only, and its uninstaller should
            // find only the files it installed.
            .env("PYTHONPYCACHEPREFIX", pycache)
            .env("PYTHONUNBUFFERED", "1")
            .env("PYTHONIOENCODING", "utf-8")
            .env("PYTHONUTF8", "1")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped());
        if let Some(number) = opts.commercial {
            cmd.args(["--commercial", &number.to_string()]);
        }
        // The App Store build downloads weights itself and nothing else: the engine never reaches out, and what it
        // caches stays in the container.
        #[cfg(feature = "appstore")]
        {
            cmd.env("HF_HUB_OFFLINE", "1")
                .env("TRANSFORMERS_OFFLINE", "1")
                .env("HF_HOME", cfg.data_dir.join("cache/huggingface").plain()?)
                .env("TORCH_HOME", cfg.data_dir.join("cache/torch").plain()?)
                .env("XDG_CACHE_HOME", cfg.data_dir.join("cache").plain()?);
            if let Some(resources) = cfg.engine_src.parent().and_then(|src| src.parent()) {
                cmd.env("NLTK_DATA", resources.join("runtime/engine/nltk_data").plain()?);
            }
        }
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            const CREATE_NO_WINDOW: u32 = 0x0800_0000;
            cmd.creation_flags(CREATE_NO_WINDOW);
        }
        #[cfg(unix)]
        if opts.own_process_group {
            use std::os::unix::process::CommandExt;
            cmd.process_group(0);
        }
        // std locks with flock on Unix, which belongs to the open file: the engine's inherited copy keeps the data dir
        // locked until the engine itself exits, even when the client is killed first.
        #[cfg(unix)]
        if let Some(fd) = lock.as_ref().map(std::os::fd::AsRawFd::as_raw_fd) {
            use std::os::unix::process::CommandExt;
            // SAFETY: fcntl is async-signal-safe and only changes the flags of the child's copy of the descriptor.
            unsafe {
                cmd.pre_exec(move || {
                    let flags = libc::fcntl(fd, libc::F_GETFD);
                    if flags < 0 || libc::fcntl(fd, libc::F_SETFD, flags & !libc::FD_CLOEXEC) < 0 {
                        return Err(std::io::Error::last_os_error());
                    }
                    Ok(())
                });
            }
        }

        let mut child = cmd.spawn().with_context(|| format!("cannot start the engine with {}", python.display()))?;
        #[cfg(windows)]
        let job = kill_on_close_job(&child);
        let stdin = child.stdin.take().ok_or_else(|| anyhow!("engine stdin unavailable"))?;
        let stdout = child.stdout.take().ok_or_else(|| anyhow!("engine stdout unavailable"))?;
        let stderr = child.stderr.take().ok_or_else(|| anyhow!("engine stderr unavailable"))?;

        let child = Arc::new(Mutex::new(child));
        let stderr_tail: StderrTail = Arc::new(Mutex::new(VecDeque::new()));
        let log_path = cfg.log_path();
        let (stderr_done_tx, stderr_done_rx) = mpsc::channel::<()>();
        let (exited_tx, exited_rx) = mpsc::channel::<()>();

        {
            let tail = stderr_tail.clone();
            let log_path = log_path.clone();
            thread::Builder::new()
                .name("engine-stderr".into())
                .spawn(move || {
                    let mut log =
                        log_path.parent().and_then(|d| d.create_dir_all().ok()).and_then(|_| log_path.create().ok());
                    for line in BufReader::new(stderr).split(b'\n') {
                        let Ok(line) = line else { break };
                        let line = String::from_utf8_lossy(&line).trim_end_matches(['\r', '\n']).to_string();
                        if let Some(f) = log.as_mut() {
                            let _ = writeln!(f, "{line}");
                        }
                        push_tail(&tail, line);
                    }
                    let _ = stderr_done_tx.send(());
                })
                .context("cannot start the stderr reader")?;
        }

        {
            let sink = sink.clone();
            let child = child.clone();
            let tail = stderr_tail.clone();
            thread::Builder::new()
                .name("engine-stdout".into())
                .spawn(move || {
                    for line in BufReader::new(stdout).split(b'\n') {
                        let Ok(line) = line else { break };
                        let line = String::from_utf8_lossy(&line);
                        let line = line.trim();
                        if line.is_empty() {
                            continue;
                        }
                        match parse_line(line) {
                            Ok(Some(msg)) => sink(client_id, msg),
                            Ok(None) => {}
                            // Not protocol traffic (a library printed to stdout): keep it for diagnostics.
                            Err(()) => push_tail(&tail, format!("[stdout] {line}")),
                        }
                    }
                    // EOF: the process is ending. Wait for it (stdout closes at the very end of the interpreter's
                    // shutdown), then give stderr a moment to deliver its last lines.
                    let code = child.lock().unwrap_or_else(|e| e.into_inner()).wait().ok().and_then(|s| s.code());
                    let _ = exited_tx.send(());
                    let _ = stderr_done_rx.recv_timeout(STDERR_FLUSH);
                    sink(client_id, EngineMsg::Exited { code, stderr_tail: tail_string(&tail) });
                })
                .context("cannot start the stdout reader")?;
        }

        Ok(Self {
            id: client_id,
            child,
            stdin: Mutex::new(Some(stdin)),
            sink,
            exited: Mutex::new(exited_rx),
            next_id: AtomicU64::new(1),
            stderr_tail,
            log_path,
            shut_down: AtomicBool::new(false),
            _lock: lock,
            #[cfg(windows)]
            _job: job,
        })
    }

    /// Unique per spawned process (the first argument of every [`EngineSink`] call).
    pub fn id(&self) -> u64 {
        self.id
    }

    /// Returns the request id at once; the answer arrives as `EngineMsg::Response` (an `internal` error when stdin
    /// cannot be written).
    pub fn request(&self, method: &str, params: serde_json::Value) -> u64 {
        let id = self.reserve_id();
        self.request_with_id(id, method, params);
        id
    }

    /// An id for [`EngineClient::request_with_id`], so a caller can expect its answer before the request is sent.
    pub fn reserve_id(&self) -> u64 {
        self.next_id.fetch_add(1, Ordering::Relaxed)
    }

    pub fn request_with_id(&self, id: u64, method: &str, params: serde_json::Value) {
        self.request_as(id, None, method, params);
    }

    /// [`EngineClient::request_with_id`] for another client sharing this engine (`client` names it): the engine keeps
    /// the language of its sentences per client.
    pub fn request_as(&self, id: u64, client: Option<&str>, method: &str, params: serde_json::Value) {
        let mut req = serde_json::json!({ "id": id.to_string(), "method": method, "params": params });
        if let Some(client) = client {
            req["client"] = client.into();
        }
        let line = req.to_string();
        if let Err(e) = self.write_line(&line) {
            (self.sink)(
                self.id,
                EngineMsg::Response {
                    id,
                    result: Err(protocol::EngineError::new("internal", "The voice engine is not running.")
                        .with_detail(format!("engine is not running: {e}"))),
                },
            );
        }
    }

    pub fn send(&self, req: protocol::Request) -> u64 {
        self.request(req.0, req.1)
    }

    fn write_line(&self, line: &str) -> std::io::Result<()> {
        let mut guard = self.stdin.lock().unwrap_or_else(|e| e.into_inner());
        let stdin =
            guard.as_mut().ok_or_else(|| std::io::Error::new(std::io::ErrorKind::BrokenPipe, "stdin closed"))?;
        stdin.write_all(line.as_bytes())?;
        stdin.write_all(b"\n")?;
        stdin.flush()
    }

    pub fn stderr_tail(&self) -> String {
        tail_string(&self.stderr_tail)
    }

    /// Truncated at every start.
    pub fn log_path(&self) -> &FullPath {
        &self.log_path
    }

    /// Asks the engine to exit without waiting for it, for the UI thread. [`EngineClient::shutdown`] (or dropping the
    /// client) finishes it.
    pub fn request_shutdown(&self) {
        let (method, params) = protocol::shutdown();
        let line = serde_json::json!({ "id": "0", "method": method, "params": params }).to_string();
        let _ = self.write_line(&line);
        self.stdin.lock().unwrap_or_else(|e| e.into_inner()).take();
    }

    /// Blocks up to [`SHUTDOWN_GRACE`] for the engine to exit, then kills it.
    pub fn shutdown(&self) {
        if self.shut_down.swap(true, Ordering::SeqCst) {
            return;
        }
        // Closing stdin also makes the engine exit (a no-op after `request_shutdown`).
        self.request_shutdown();

        let exited = self.exited.lock().unwrap_or_else(|e| e.into_inner()).recv_timeout(SHUTDOWN_GRACE);
        if exited.is_ok() {
            return;
        }
        // Still running. The reader holds the child only once stdout has closed (the process is then already at
        // its very end), so never block on it here.
        match self.child.try_lock() {
            Ok(mut child) => {
                let _ = child.kill();
                let _ = child.wait();
            }
            // The engine holds the data dir lock until it is gone, so a client started next must not race its end.
            Err(_) => {
                let _ = self.exited.lock().unwrap_or_else(|e| e.into_inner()).recv_timeout(STDERR_FLUSH);
            }
        }
    }
}

/// Windows file locks end with the process that took them, not with the engine: a job that kills the engine when the
/// client's handle closes (the client exiting, even killed) keeps "one engine per data dir".
#[cfg(windows)]
fn kill_on_close_job(child: &Child) -> Option<std::os::windows::io::OwnedHandle> {
    use std::os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle};
    use windows_sys::Win32::System::JobObjects::{
        AssignProcessToJobObject, CreateJobObjectW, JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION, JobObjectExtendedLimitInformation, SetInformationJobObject,
    };
    // SAFETY: plain Win32 calls on a job handle this function owns (closed by OwnedHandle) and on the child's handle,
    // which outlives the call.
    unsafe {
        let raw = CreateJobObjectW(std::ptr::null(), std::ptr::null());
        if raw.is_null() {
            return None;
        }
        let job = OwnedHandle::from_raw_handle(raw);
        let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        let set = SetInformationJobObject(
            raw,
            JobObjectExtendedLimitInformation,
            (&raw const info).cast(),
            size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
        );
        (set != 0 && AssignProcessToJobObject(raw, child.as_raw_handle()) != 0).then_some(job)
    }
}

impl Drop for EngineClient {
    fn drop(&mut self) {
        self.shutdown();
    }
}

/// Parses one stdout line. `Err(())` = not protocol traffic; `Ok(None)` = protocol line nobody waits for.
fn parse_line(line: &str) -> Result<Option<EngineMsg>, ()> {
    let v: Value = serde_json::from_str(line).map_err(|_| ())?;
    let obj = v.as_object().ok_or(())?;

    if let Some(name) = obj.get("event").and_then(Value::as_str) {
        let data = obj.get("data").cloned().unwrap_or(Value::Null);
        if name == "ready" {
            let mut hello: protocol::Hello = serde_json::from_value(data.clone()).unwrap_or_default();
            hello.raw = data;
            return Ok(Some(EngineMsg::Ready(Box::new(hello))));
        }
        return Ok(Some(EngineMsg::Event(protocol::Event {
            event: name.to_string(),
            job: obj.get("job").and_then(Value::as_str).map(str::to_string),
            data,
        })));
    }

    let id = match obj.get("id").ok_or(())? {
        Value::String(s) => s.parse::<u64>().map_err(|_| ())?,
        Value::Number(n) => n.as_u64().ok_or(())?,
        _ => return Err(()),
    };
    if id == 0 {
        // Answer to the internal shutdown request.
        return Ok(None);
    }
    let result = if let Some(err) = obj.get("error").filter(|e| !e.is_null()) {
        Err(serde_json::from_value(err.clone()).unwrap_or_else(|_| {
            protocol::EngineError::new("internal", "The voice engine gave an answer Mimvox cannot read.")
                .with_detail(format!("malformed error from engine: {err}"))
        }))
    } else {
        Ok(obj.get("result").cloned().unwrap_or(Value::Null))
    };
    Ok(Some(EngineMsg::Response { id, result }))
}

/// `python -m mimvox_engine` with the engine's sources first on the import path.
fn engine_command(python: &FullPath, engine_src: &FullPath) -> Result<Command, path::Refused> {
    let mut cmd = python.command()?;
    cmd.args(["-m", "mimvox_engine"]);
    match path::listed_first(&engine_src.plain()?, std::env::var_os("PYTHONPATH").as_deref()) {
        Ok(list) => cmd.env("PYTHONPATH", list),
        // `-m` puts the working folder first on the import path.
        Err(_) => cmd.run_in(engine_src)?,
    };
    Ok(cmd)
}

#[cfg(all(test, feature = "appstore"))]
mod store_tests {
    use super::*;

    #[test]
    fn the_store_build_takes_no_path_from_outside() {
        for name in ["MIMVOX_RESOURCES", "MIMVOX_ENGINE_SRC", "MIMVOX_RUNTIME", "MIMVOX_UV", "MIMVOX_FFMPEG"] {
            assert!(!heeded(name), "{name}");
        }
        assert!(heeded("MIMVOX_DATA"));
        assert!(check_vars(|name| (name != "MIMVOX_DATA").then(|| "/nowhere/at/all".into())).is_ok());
        assert!(pointer_file().is_none());
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_engine_starts_from_a_folder_with_the_path_separator() {
        let python = FullPath::full(python()).unwrap();
        let sep = if cfg!(windows) { ';' } else { ':' };
        for name in [format!("app{sep}folder"), "app folder".to_owned()] {
            let src = std::env::temp_dir().join(format!("mimvox-start-{}", std::process::id())).join(name).join("src");
            fs::create_dir_all(src.join("mimvox_engine")).unwrap();
            fs::write(src.join("mimvox_engine").join("__init__.py"), "").unwrap();
            fs::write(src.join("mimvox_engine").join("__main__.py"), "print('started')").unwrap();
            let out = engine_command(&python, &FullPath::full(&src).unwrap()).unwrap().output().unwrap();
            assert_eq!(
                String::from_utf8_lossy(&out.stdout).trim(),
                "started",
                "{}",
                String::from_utf8_lossy(&out.stderr)
            );
        }
        let _ = fs::remove_dir_all(std::env::temp_dir().join(format!("mimvox-start-{}", std::process::id())));
    }

    #[test]
    fn a_pointer_names_a_folder_that_is_there_or_is_refused() {
        let base = std::env::temp_dir().join(format!("mimvox-pointer-{}", std::process::id()));
        let data = base.join("voice data");
        fs::create_dir_all(&data).unwrap();
        fs::write(base.join("file"), b"").unwrap();
        let file = base.join("location.toml");
        let line = |dir: &Path| format!("data_dir = {}\n", toml::Value::String(dir.display().to_string()));
        assert_eq!(pointed(&file, &line(&data)).unwrap().as_path(), data);
        assert!(pointed(&file, &line(&base.join("gone"))).unwrap_err().missing);
        for text in [
            line(&base.join("file")),
            line(Path::new("relative")),
            "data_dir = 7".to_owned(),
            "other = 1".to_owned(),
            "data_dir = ".to_owned(),
        ] {
            let bad = pointed(&file, &text).unwrap_err();
            assert!(bad.remembered && !bad.missing, "{text}");
        }
        let _ = fs::remove_dir_all(&base);
    }

    #[test]
    #[cfg(not(feature = "appstore"))]
    fn a_path_the_program_is_started_with_is_what_it_has_to_be() {
        let base = std::env::temp_dir().join(format!("mimvox-told-{}", std::process::id()));
        let tools = base.join("tools");
        fs::create_dir_all(&tools).unwrap();
        let ffmpeg = tools.join(format!("ffmpeg{}", std::env::consts::EXE_SUFFIX));
        fs::write(&ffmpeg, b"").unwrap();
        let given = |vars: Vec<(&'static str, PathBuf)>| {
            check_vars(move |name| vars.iter().find(|(n, _)| *n == name).map(|(_, p)| p.clone().into_os_string()))
        };
        assert!(given(vec![]).is_ok());
        assert!(given(vec![("MIMVOX_DATA", base.join("new")), ("MIMVOX_FFMPEG", tools.clone())]).is_ok());
        assert!(given(vec![("MIMVOX_FFMPEG", ffmpeg.clone()), ("MIMVOX_UV", ffmpeg.clone())]).is_ok());
        for (name, path) in [
            ("MIMVOX_DATA", PathBuf::from("data")),
            ("MIMVOX_DATA", ffmpeg.clone()),
            ("MIMVOX_RESOURCES", base.join("gone")),
            ("MIMVOX_ENGINE_SRC", ffmpeg.clone()),
            ("MIMVOX_FFMPEG", base.clone()),
            ("MIMVOX_UV", tools.clone()),
            ("MIMVOX_UV", base.join("uv")),
            ("MIMVOX_RUNTIME", tools.clone()),
        ] {
            let bad = given(vec![(name, path.clone())]).unwrap_err();
            assert_eq!((bad.source.as_str(), bad.remembered), (name, false), "{}", path.display());
        }
        let _ = fs::remove_dir_all(&base);
    }

    #[test]
    fn the_resources_folder_is_a_plain_path() {
        if std::env::var_os("MIMVOX_RESOURCES").is_some() {
            return;
        }
        let res = find_resources().expect("the checkout's resources");
        assert!(!res.to_string_lossy().starts_with(r"\\?\"), "{}", res.display());
    }

    #[test]
    fn one_lock_per_data_dir() {
        let dir = FullPath::full(std::env::temp_dir().join(format!("mimvox-lock-{}", std::process::id()))).unwrap();
        fs::create_dir_all(&dir).unwrap();
        let first = lock_data_dir(&dir).unwrap();
        assert!(first.is_some());
        let second = lock_data_dir(&dir).unwrap_err().to_string();
        assert!(second.contains("already running"), "{second}");
        drop(first);
        // A child that a parallel test forks keeps a copy of the descriptor, and so the lock, until it execs.
        wait_for("the lock to be free", || lock_data_dir(&dir).is_ok_and(|l| l.is_some()));
        fs::remove_dir_all(&dir).unwrap();
    }

    const HOLDER_ENV: &str = "MIMVOX_TEST_LOCK_HOLDER";
    const HOLDER_TEST: &str = "tests::the_engine_keeps_its_data_dir_after_its_client_is_killed";
    /// Outlives its stdin until `release` appears in the data dir.
    const LINGERING_ENGINE: &str = r#"import os, pathlib, sys, time
data = pathlib.Path(sys.argv[sys.argv.index("--data-dir") + 1])
(data / "started").write_text(str(os.getpid()))
sys.stdin.read()
while not (data / "release").exists():
    time.sleep(0.05)
"#;

    fn python() -> PathBuf {
        let path = std::env::var_os("PATH").unwrap_or_default();
        std::env::split_paths(&path)
            .flat_map(|d| ["python3", "python", "python.exe"].map(|n| d.join(n)))
            // The first one that starts: on Windows PATH can list a Store alias that does not.
            .filter(|p| p.is_file())
            .find(|p| Command::new(p).arg("--version").output().is_ok_and(|o| o.status.success()))
            .expect("python3 on PATH")
    }

    fn lingering_engine(base: &Path) -> EngineConfig {
        fake_engine(base, LINGERING_ENGINE)
    }

    fn fake_engine(base: &Path, main: &str) -> EngineConfig {
        let src = base.join("src");
        fs::create_dir_all(src.join("mimvox_engine")).unwrap();
        fs::write(src.join("mimvox_engine").join("__init__.py"), "").unwrap();
        fs::write(src.join("mimvox_engine").join("__main__.py"), main).unwrap();
        let python = python().display().to_string().replace('\\', "/");
        fs::write(base.join("runtime.toml"), format!("[python]\nengine = \"{python}\"\n")).unwrap();
        let full = |p: PathBuf| FullPath::full(p).unwrap();
        EngineConfig {
            runtime_toml: full(base.join("runtime.toml")),
            engine_src: full(src),
            data_dir: full(base.join("data")),
        }
    }

    fn wait_for(what: &str, mut done: impl FnMut() -> bool) {
        let deadline = std::time::Instant::now() + Duration::from_secs(20);
        while !done() {
            assert!(std::time::Instant::now() < deadline, "timed out waiting for {what}");
            thread::sleep(Duration::from_millis(50));
        }
    }

    #[test]
    fn the_licence_number_is_an_argument_of_serve() {
        const TELLS_ITS_ARGUMENTS: &str = r#"import json, pathlib, sys
data = pathlib.Path(sys.argv[sys.argv.index("--data-dir") + 1])
(data / "args.part").write_text(json.dumps(sys.argv[1:]))
(data / "args.part").replace(data / "args")
"#;
        let given = |name: &str, commercial: Option<u32>| -> Vec<String> {
            let base = std::env::temp_dir().join(format!("mimvox-args-{name}-{}", std::process::id()));
            let cfg = fake_engine(&base, TELLS_ITS_ARGUMENTS);
            let opts = SpawnOptions { commercial, ..SpawnOptions::default() };
            let client = EngineClient::spawn_with(&cfg, Arc::new(|_, _| {}), opts).unwrap();
            let args = cfg.data_dir.join("args");
            wait_for("the engine's arguments", || args.is_file());
            let args = serde_json::from_slice(&fs::read(&args).unwrap()).unwrap();
            drop(client);
            let _ = fs::remove_dir_all(&base);
            args
        };
        let commercial = given("commercial", Some(427_193));
        assert_eq!(commercial[0], "serve");
        assert_eq!(commercial[commercial.len() - 2..], ["--commercial", "427193"]);
        assert!(!given("personal", None).iter().any(|a| a.starts_with("--commercial")));
    }

    #[test]
    fn the_engine_keeps_its_data_dir_after_its_client_is_killed() {
        if let Some(base) = std::env::var_os(HOLDER_ENV) {
            let cfg = lingering_engine(Path::new(&base));
            let opts = SpawnOptions { own_process_group: true, ..SpawnOptions::default() };
            let _client = EngineClient::spawn_with(&cfg, Arc::new(|_, _| {}), opts).unwrap();
            loop {
                thread::sleep(Duration::from_secs(60));
            }
        }
        let base = std::env::temp_dir().join(format!("mimvox-lock-engine-{}", std::process::id()));
        let cfg = lingering_engine(&base);
        let mut holder = Command::new(std::env::current_exe().unwrap())
            .args(["--exact", HOLDER_TEST, "--nocapture"])
            .env(HOLDER_ENV, &base)
            .stdout(Stdio::null())
            .spawn()
            .unwrap();
        let started = cfg.data_dir.join("started");
        wait_for("the engine to start", || fs::read_to_string(&started).is_ok_and(|pid| !pid.is_empty()));
        #[cfg(windows)]
        let engine = {
            use std::os::windows::io::{FromRawHandle, OwnedHandle};
            use windows_sys::Win32::System::Threading::{OpenProcess, PROCESS_SYNCHRONIZE};
            let pid: u32 = fs::read_to_string(&started).unwrap().trim().parse().unwrap();
            // SAFETY: a handle this test owns from here on.
            unsafe { OwnedHandle::from_raw_handle(OpenProcess(PROCESS_SYNCHRONIZE, 0, pid)) }
        };
        holder.kill().unwrap();
        holder.wait().unwrap();

        #[cfg(unix)]
        {
            let held = lock_data_dir(&cfg.data_dir).err().map(|e| e.to_string()).unwrap_or_default();
            fs::write(cfg.data_dir.join("release"), "").unwrap();
            assert!(held.contains("already running"), "the lock ended with the client while its engine runs");
        }
        #[cfg(windows)]
        {
            use std::os::windows::io::AsRawHandle;
            use windows_sys::Win32::Foundation::WAIT_OBJECT_0;
            use windows_sys::Win32::System::Threading::WaitForSingleObject;
            // SAFETY: a live process handle.
            let ended = unsafe { WaitForSingleObject(engine.as_raw_handle(), 20_000) };
            fs::write(cfg.data_dir.join("release"), "").unwrap();
            assert_eq!(ended, WAIT_OBJECT_0, "the engine outlived its killed client");
        }
        wait_for("the lock to be free", || lock_data_dir(&cfg.data_dir).is_ok_and(|l| l.is_some()));
        let _ = fs::remove_dir_all(&base);
    }

    // The pointer file is found through XDG_CONFIG_HOME, which only a process of its own can be given.
    #[cfg(target_os = "linux")]
    #[test]
    fn a_data_folder_gone_since_the_last_start_is_said_and_not_made_again() {
        if std::env::var_os("MIMVOX_TEST_GONE_DATA").is_some() {
            let bad = EngineConfig::discover().unwrap_err();
            assert!(bad.downcast_ref::<BadPath>().is_some_and(|bad| bad.remembered && bad.missing), "{bad:#}");
            assert!(default_data_dir().is_err());
            return;
        }
        let base = std::env::temp_dir().join(format!("mimvox-gone-data-{}", std::process::id()));
        let (drive, config) = (base.join("drive"), base.join("config"));
        fs::create_dir_all(drive.join("mimvox")).unwrap();
        fs::create_dir_all(config.join(APP_DIR)).unwrap();
        let line = format!("data_dir = {}\n", toml::Value::String(drive.join("mimvox").display().to_string()));
        fs::write(config.join(APP_DIR).join("location.toml"), line).unwrap();
        fs::remove_dir_all(&drive).unwrap();
        let out = Command::new(std::env::current_exe().unwrap())
            .args(["--exact", "tests::a_data_folder_gone_since_the_last_start_is_said_and_not_made_again"])
            .env("MIMVOX_TEST_GONE_DATA", "1")
            .env("XDG_CONFIG_HOME", &config)
            .env_remove("MIMVOX_DATA")
            .output()
            .unwrap();
        let said = String::from_utf8_lossy(&out.stdout);
        assert!(out.status.success() && said.contains("1 passed"), "{said}{}", String::from_utf8_lossy(&out.stderr));
        assert!(!drive.exists());
        let _ = fs::remove_dir_all(&base);
    }
}
