//! The App Store build's downloads: model data only, at the exact commits of `appstore/weights.json`. It reports with
//! the same events setup prints, so the screens do not know the difference.

use crate::engine::path::FullPath;
use serde::Deserialize;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, HashMap, HashSet};
use std::fs::OpenOptions;
use std::io::{self, Read, Write};
use std::sync::LazyLock;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::{Duration, Instant};

const WAITS: [Duration; 3] = [Duration::from_secs(2), Duration::from_secs(8), Duration::from_secs(30)];
/// For connecting and for each read, not for the whole download.
const TIMEOUT: Duration = Duration::from_secs(30);
/// Left free beside the downloads: results, voices and the system need room too.
const SPARE_BYTES: u64 = 2_000_000_000;
const PROGRESS_EVERY: Duration = Duration::from_millis(250);
/// In the runtime folder: the SHA-256 of each file that was checked.
const CHECKED: &str = "weights-checked.json";

#[derive(Deserialize, Clone)]
pub struct File {
    component: String,
    url: String,
    size: u64,
    sha256: String,
    to: String,
}

#[derive(Deserialize, Clone)]
pub struct Manifest {
    files: Vec<File>,
    stamps: BTreeMap<String, Vec<String>>,
}

pub static MANIFEST: LazyLock<Manifest> = LazyLock::new(|| {
    serde_json::from_str(include_str!("../appstore/weights.json")).expect("appstore/weights.json is valid")
});

/// Set by Cancel and when the app closes.
pub static CANCEL: AtomicBool = AtomicBool::new(false);

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
enum Failed {
    Cancelled,
    Server,
    Disk,
    Busy,
    Incomplete,
}

impl Failed {
    /// The kinds of failure the screens have words for.
    fn kind(self) -> &'static str {
        match self {
            Failed::Cancelled => "other",
            Failed::Server => "server",
            Failed::Disk => "disk",
            Failed::Busy => "busy",
            Failed::Incomplete => "incomplete",
        }
    }

    fn from_disk(e: &io::Error) -> Self {
        if e.kind() == io::ErrorKind::StorageFull { Failed::Disk } else { Failed::Busy }
    }
}

type Checked = BTreeMap<String, String>;

fn checked(runtime: &FullPath) -> Checked {
    let text = runtime.join(CHECKED).read_to_string().unwrap_or_default();
    serde_json::from_str(&text).unwrap_or_default()
}

fn keep_checked(runtime: &FullPath, checked: &Checked) -> io::Result<()> {
    runtime.join(CHECKED).write_whole(serde_json::to_string_pretty(checked)?)
}

fn place(runtime: &FullPath, to: &str) -> io::Result<FullPath> {
    runtime.resolve(to).map_err(io::Error::other)
}

impl Manifest {
    fn of<'a>(&'a self, component: &'a str) -> impl Iterator<Item = &'a File> {
        self.files.iter().filter(move |f| f.component == component)
    }

    fn stamps(&self, component: &str) -> &[String] {
        self.stamps.get(component).map_or(&[], Vec::as_slice)
    }

    fn components(&self) -> Vec<&str> {
        let mut seen = HashSet::new();
        self.files.iter().map(|f| f.component.as_str()).filter(|c| seen.insert(*c)).collect()
    }

    fn here(runtime: &FullPath, checked: &Checked, file: &File) -> bool {
        checked.get(&file.to) == Some(&file.sha256)
            && place(runtime, &file.to).and_then(|p| p.metadata()).is_ok_and(|m| m.len() == file.size)
    }

    fn complete(&self, runtime: &FullPath, checked: &Checked, component: &str) -> bool {
        self.of(component).all(|f| Self::here(runtime, checked, f))
            && self.stamps(component).iter().all(|s| place(runtime, s).is_ok_and(|p| p.is_file()))
    }

    /// The components whose every file is there, as this version of the app needs it.
    pub fn installed(&self, runtime: &FullPath) -> Vec<String> {
        let checked = checked(runtime);
        let there = self.components().into_iter().filter(|c| self.complete(runtime, &checked, c));
        there.map(str::to_owned).collect()
    }

    /// GB of each component.
    pub fn sizes(&self) -> HashMap<String, f32> {
        let size = |c: &str| self.of(c).map(|f| f.size).sum::<u64>() as f32 / 1e9;
        self.components().into_iter().map(|c| (c.to_owned(), size(c))).collect()
    }
}

/// Keeps the Mac awake and the app out of App Nap while it lives. Used on the thread that made it.
struct Awake {
    info: objc2::rc::Retained<objc2_foundation::NSProcessInfo>,
    token: objc2::rc::Retained<objc2::runtime::ProtocolObject<dyn objc2::runtime::NSObjectProtocol>>,
}

impl Awake {
    fn new() -> Self {
        use objc2_foundation::{NSActivityOptions, NSProcessInfo, NSString};
        let info = NSProcessInfo::processInfo();
        let why = NSString::from_str("Downloading speech models");
        let token = info.beginActivityWithOptions_reason(NSActivityOptions::UserInitiated, &why);
        Awake { info, token }
    }
}

impl Drop for Awake {
    fn drop(&mut self) {
        // SAFETY: the token came from this object's beginActivity and is ended once.
        unsafe { self.info.endActivity(&self.token) };
    }
}

pub struct Run<'a> {
    pub manifest: &'a Manifest,
    pub runtime: &'a FullPath,
    pub cancel: &'a AtomicBool,
    pub event: &'a dyn Fn(Value),
    pub log: &'a dyn Fn(&str),
    pub waits: &'a [Duration],
}

impl<'a> Run<'a> {
    pub fn new(runtime: &'a FullPath, event: &'a dyn Fn(Value), log: &'a dyn Fn(&str)) -> Self {
        Run { manifest: &MANIFEST, runtime, cancel: &CANCEL, event, log, waits: &WAITS }
    }

    /// True when everything asked for is there. Cancelled: false, with no `done` event.
    pub fn add(&self, components: &[String]) -> bool {
        let _awake = Awake::new();
        let gb = |bytes: u64| bytes as f64 / 1e9;
        let mut known = checked(self.runtime);
        let wanted: Vec<&str> =
            self.manifest.components().into_iter().filter(|c| components.iter().any(|x| x == c)).collect();
        let bytes = |known: &Checked, c: &str| {
            let files = self.manifest.of(c).filter(|f| !Manifest::here(self.runtime, known, f));
            files.map(|f| f.size).sum::<u64>()
        };
        let steps: Vec<Value> = wanted
            .iter()
            .map(|c| json!({"id": format!("{STEP}{c}"), "label": c, "gb": gb(bytes(&known, c))}))
            .collect();
        (self.event)(json!({"event": "plan", "steps": steps}));

        let mut counted = HashSet::new();
        let missing: u64 = self
            .manifest
            .files
            .iter()
            .filter(|f| wanted.contains(&f.component.as_str()) && !Manifest::here(self.runtime, &known, f))
            .filter(|f| counted.insert(&f.to))
            .map(|f| f.size - self.partial(f).min(f.size))
            .sum();
        let free = crate::engine::path::free_space(self.runtime);
        if missing > 0 && free.is_some_and(|free| free < missing + SPARE_BYTES) {
            (self.log)(&format!("Not enough free space: {:.1} GB are needed.", gb(missing + SPARE_BYTES)));
            (self.event)(json!({"event": "stopped", "kind": "disk"}));
            return false;
        }

        let mut failures = Vec::new();
        for c in &wanted {
            let id = format!("{STEP}{c}");
            let total = bytes(&known, c);
            (self.event)(json!({"event": "step", "id": id, "state": "run"}));
            (self.event)(json!({"event": "size", "id": id, "gb": gb(total)}));
            match self.component(c, &id, total, &mut known) {
                Ok(()) => (self.event)(json!({"event": "step", "id": id, "state": "ok", "work": total > 0})),
                Err(Failed::Cancelled) => return false,
                Err(failed) => {
                    (self.event)(json!({"event": "step", "id": id, "state": "fail", "kind": failed.kind()}));
                    failures.push(json!({"id": c, "kind": failed.kind()}));
                }
            }
        }
        let ok = !failures.iter().any(|f| f["id"] == "speech") && failures.len() < wanted.len().max(1);
        (self.event)(json!({"event": "done", "ok": ok, "missing": failures}));
        ok
    }

    fn component(&self, component: &str, id: &str, total: u64, known: &mut Checked) -> Result<(), Failed> {
        let mut before = 0;
        for file in self.manifest.of(component) {
            if Manifest::here(self.runtime, known, file) {
                continue;
            }
            let report = |written: u64| {
                let written = before + written;
                let done = written as f64 / total.max(1) as f64;
                (self.event)(json!({"event": "progress", "id": id, "done": done, "gb": written as f64 / 1e9}));
            };
            self.file(file, &report)?;
            before += file.size;
            known.insert(file.to.clone(), file.sha256.clone());
            keep_checked(self.runtime, known).map_err(|e| Failed::from_disk(&e))?;
        }
        for stamp in self.manifest.stamps(component) {
            let written = place(self.runtime, stamp).and_then(|p| {
                p.parent().map_or(Ok(()), |folder| folder.create_dir_all())?;
                p.write_whole("app store\n")
            });
            written.map_err(|e| Failed::from_disk(&e))?;
        }
        Ok(())
    }

    fn part(&self, file: &File) -> io::Result<FullPath> {
        place(self.runtime, &format!("{}.part", file.to))
    }

    fn partial(&self, file: &File) -> u64 {
        self.part(file).and_then(|p| p.metadata()).map_or(0, |m| m.len())
    }

    fn file(&self, file: &File, report: &dyn Fn(u64)) -> Result<(), Failed> {
        let disk = |e: io::Error| {
            (self.log)(&format!("{}: {e}", file.to));
            Failed::from_disk(&e)
        };
        let target = place(self.runtime, &file.to).map_err(disk)?;
        if target.metadata().is_ok_and(|m| m.len() == file.size)
            && self.hash_of(&target).map_err(disk)?.is_some_and(|(_, hash)| hash == file.sha256)
        {
            return Ok(());
        }
        if let Some(folder) = target.parent() {
            folder.create_dir_all().map_err(disk)?;
        }
        let part = self.part(file).map_err(disk)?;
        (self.log)(&format!("Downloading {} ({:.1} MB) from {}", file.to, file.size as f64 / 1e6, file.url));
        let mut damaged = false;
        loop {
            self.fetch(file, &part, report)?;
            let Some((size, hash)) = self.hash_of(&part).map_err(disk)? else { return Err(Failed::Cancelled) };
            if size == file.size && hash == file.sha256 {
                return part.rename(&target).map_err(disk);
            }
            (self.log)(&format!("{}: the download is damaged ({size} bytes, SHA-256 {hash})", file.to));
            part.remove_file().map_err(disk)?;
            if std::mem::replace(&mut damaged, true) {
                return Err(Failed::Incomplete);
            }
        }
    }

    /// The size and SHA-256 of a file; `None` when cancelled.
    fn hash_of(&self, path: &FullPath) -> io::Result<Option<(u64, String)>> {
        let mut source = path.open()?;
        let (mut hash, mut size, mut chunk) = (Sha256::new(), 0, vec![0u8; 1 << 20]);
        loop {
            if self.cancel.load(Ordering::Relaxed) {
                return Ok(None);
            }
            match source.read(&mut chunk)? {
                0 => return Ok(Some((size, hash.finalize().iter().map(|b| format!("{b:02x}")).collect()))),
                n => {
                    hash.update(&chunk[..n]);
                    size += n as u64;
                }
            }
        }
    }

    /// The whole file in `part`, going on where an earlier try stopped.
    fn fetch(&self, file: &File, part: &FullPath, report: &dyn Fn(u64)) -> Result<(), Failed> {
        let mut tries = 0;
        loop {
            let before = self.partial(file);
            match self.fetch_once(file, part, report) {
                Err(Failed::Server) => {}
                settled => return settled,
            }
            if self.partial(file) > before {
                tries = 0;
            }
            let Some(wait) = self.waits.get(tries) else { return Err(Failed::Server) };
            tries += 1;
            let until = Instant::now() + *wait;
            while Instant::now() < until {
                if self.cancel.load(Ordering::Relaxed) {
                    return Err(Failed::Cancelled);
                }
                std::thread::sleep(Duration::from_millis(100).min(*wait));
            }
        }
    }

    fn fetch_once(&self, file: &File, part: &FullPath, report: &dyn Fn(u64)) -> Result<(), Failed> {
        let server = |e: &dyn std::fmt::Display| {
            (self.log)(&format!("{}: {e}", file.to));
            Failed::Server
        };
        let disk = |e: io::Error| {
            (self.log)(&format!("{}: {e}", file.to));
            Failed::from_disk(&e)
        };
        let mut have = self.partial(file);
        if have > file.size {
            part.remove_file().map_err(disk)?;
            have = 0;
        }
        if have == file.size && have > 0 {
            return Ok(());
        }
        let client = reqwest::blocking::Client::builder()
            .user_agent("Mimvox")
            .connect_timeout(TIMEOUT)
            .timeout(TIMEOUT)
            .build()
            .map_err(|e| server(&e))?;
        let mut request = client.get(&file.url);
        if have > 0 {
            request = request.header("Range", format!("bytes={have}-"));
        }
        let mut answer = request.send().and_then(|a| a.error_for_status()).map_err(|e| server(&e.without_url()))?;
        // A server may ignore the range and send the whole file.
        let goes_on = have > 0 && answer.status() == reqwest::StatusCode::PARTIAL_CONTENT;
        if !goes_on {
            have = 0;
        }
        let mut options = OpenOptions::new();
        options.create(true).write(true).append(goes_on).truncate(!goes_on);
        let mut out = part.open_with(&options).map_err(disk)?;
        let (mut chunk, mut reported) = (vec![0u8; 1 << 18], Instant::now());
        report(have);
        loop {
            if self.cancel.load(Ordering::Relaxed) {
                return Err(Failed::Cancelled);
            }
            let n = answer.read(&mut chunk).map_err(|e| server(&e))?;
            if n == 0 {
                break;
            }
            out.write_all(&chunk[..n]).map_err(disk)?;
            have += n as u64;
            if have > file.size {
                break;
            }
            if reported.elapsed() >= PROGRESS_EVERY {
                report(have);
                reported = Instant::now();
            }
        }
        out.sync_all().map_err(disk)?;
        report(have.min(file.size));
        if have < file.size { Err(server(&"the connection ended early")) } else { Ok(()) }
    }

    /// Deletes a component's files, except those another installed component uses.
    pub fn remove(&self, component: &str) -> bool {
        let id = format!("{STEP}{component}");
        (self.event)(json!({"event": "plan", "steps": [{"id": id, "label": component, "gb": 0.0}]}));
        (self.event)(json!({"event": "step", "id": id, "state": "run"}));
        let mut known = checked(self.runtime);
        let others = self.manifest.installed(self.runtime);
        let used = |to: &str| {
            let mut others = others.iter().filter(|o| *o != component);
            others.any(|o| self.manifest.of(o).any(|f| f.to == to))
        };
        let files: Vec<&File> = self.manifest.of(component).filter(|f| !used(&f.to)).collect();
        // The stamps first: what is half removed must not look installed.
        let stamps = self.manifest.stamps(component).iter().map(|s| place(self.runtime, s));
        let parts = files.iter().map(|f| self.part(f));
        let targets = files.iter().map(|f| place(self.runtime, &f.to));
        let gone = stamps.chain(targets).chain(parts).try_for_each(|path| match path?.remove_file() {
            Err(e) if e.kind() != io::ErrorKind::NotFound => Err(e),
            _ => Ok(()),
        });
        known.retain(|to, _| !files.iter().any(|f| f.to == *to));
        let done = gone.and_then(|()| keep_checked(self.runtime, &known));
        if let Err(e) = &done {
            (self.log)(&format!("{component}: {e}"));
        }
        let state = if done.is_ok() { "ok" } else { "fail" };
        (self.event)(json!({"event": "step", "id": id, "state": state, "kind": "busy"}));
        (self.event)(json!({"event": "done", "ok": done.is_ok(), "missing": []}));
        done.is_ok()
    }
}

/// Before the component's id in a step's id; setup's own steps are named in another way.
pub const STEP: &str = "weights:";

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;
    use std::io::{BufRead, BufReader};
    use std::net::TcpListener;
    use std::sync::{Arc, Mutex};

    /// What the test server does with a request for its one path.
    #[derive(Clone, Copy, PartialEq)]
    enum Does {
        Serve,
        IgnoreRange,
        /// Announces everything and hangs up after this many bytes.
        Cut(usize),
        Damage,
        Refuse,
    }

    struct Server {
        url: String,
        /// The `Range` of each request.
        asked: Arc<Mutex<Vec<Option<usize>>>>,
    }

    /// Answers its requests with `script` in turn, then keeps to the last.
    fn server(body: &'static [u8], script: &'static [Does]) -> Server {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let url = format!("http://{}/file", listener.local_addr().unwrap());
        let asked = Arc::new(Mutex::new(Vec::new()));
        let log = asked.clone();
        std::thread::spawn(move || {
            for stream in listener.incoming() {
                let mut stream = stream.unwrap();
                let mut range = None;
                for line in BufReader::new(stream.try_clone().unwrap()).lines().map_while(Result::ok) {
                    if line.is_empty() {
                        break;
                    }
                    if let Some(from) = line.to_ascii_lowercase().strip_prefix("range: bytes=") {
                        range = from.trim_end_matches('-').parse::<usize>().ok();
                    }
                }
                let turn = {
                    let mut asked = log.lock().unwrap();
                    asked.push(range);
                    asked.len() - 1
                };
                let does = script[turn.min(script.len() - 1)];
                let from = if does == Does::IgnoreRange { 0 } else { range.unwrap_or(0) };
                let status = match does {
                    Does::Refuse => "500 No",
                    _ if from > 0 => "206 Partial Content",
                    _ => "200 OK",
                };
                let mut sent = body[from..].to_vec();
                if does == Does::Damage {
                    sent[0] ^= 1;
                }
                let head = format!("HTTP/1.1 {status}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", sent.len());
                let _ = stream.write_all(head.as_bytes());
                let end = if let Does::Cut(n) = does { n.min(sent.len()) } else { sent.len() };
                let _ = stream.write_all(&sent[..end]);
            }
        });
        Server { url, asked }
    }

    const BODY: &[u8] = &[7; 100_000];

    struct Bench {
        dir: std::path::PathBuf,
        runtime: FullPath,
        manifest: Manifest,
        cancel: AtomicBool,
        events: RefCell<Vec<Value>>,
    }

    impl Bench {
        fn new(name: &str, files: Vec<File>) -> Self {
            let dir = std::env::temp_dir().join(format!("mimvox-weights-{name}-{}", std::process::id()));
            let _ = std::fs::remove_dir_all(&dir);
            std::fs::create_dir_all(&dir).unwrap();
            let stamps = [("a", "a/.stamp"), ("b", "b/.stamp")];
            let stamps = stamps.map(|(c, s)| (c.to_owned(), vec![s.to_owned()])).into();
            Bench {
                runtime: FullPath::full(&dir).unwrap(),
                dir,
                manifest: Manifest { files, stamps },
                cancel: AtomicBool::new(false),
                events: RefCell::default(),
            }
        }

        fn run<T>(&self, job: impl FnOnce(&Run) -> T) -> T {
            let event = |v: Value| self.events.borrow_mut().push(v);
            let run = Run {
                manifest: &self.manifest,
                runtime: &self.runtime,
                cancel: &self.cancel,
                event: &event,
                log: &|_| {},
                waits: &[Duration::from_millis(1); 2],
            };
            job(&run)
        }

        fn add(&self, components: &[&str]) -> bool {
            self.run(|r| r.add(&components.iter().map(|c| (*c).to_owned()).collect::<Vec<_>>()))
        }

        fn has(&self, file: &str) -> bool {
            self.dir.join(file).exists()
        }
    }

    impl Drop for Bench {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.dir);
        }
    }

    fn file(component: &str, url: &str, to: &str) -> File {
        let sha256 = Sha256::digest(BODY).iter().map(|b| format!("{b:02x}")).collect();
        File { component: component.into(), url: url.into(), size: BODY.len() as u64, sha256, to: to.into() }
    }

    #[test]
    fn a_broken_connection_is_gone_on_with() {
        let s = server(BODY, &[Does::Cut(40_000), Does::Serve]);
        let b = Bench::new("range", vec![file("a", &s.url, "a/m.bin")]);
        assert!(b.add(&["a"]));
        assert_eq!(*s.asked.lock().unwrap(), [None, Some(40_000)]);
        assert_eq!(std::fs::read(b.dir.join("a/m.bin")).unwrap(), BODY);
        assert_eq!(b.manifest.installed(&b.runtime), ["a"]);
        assert!(!b.has("a/m.bin.part"));
    }

    #[test]
    fn a_server_that_ignores_the_range_starts_it_over() {
        let s = server(BODY, &[Does::Cut(40_000), Does::IgnoreRange]);
        let b = Bench::new("whole", vec![file("a", &s.url, "a/m.bin")]);
        assert!(b.add(&["a"]));
        assert_eq!(std::fs::read(b.dir.join("a/m.bin")).unwrap(), BODY);
    }

    #[test]
    fn a_damaged_file_is_fetched_once_more_and_never_kept() {
        let s = server(BODY, &[Does::Damage, Does::Serve]);
        let b = Bench::new("damaged-once", vec![file("a", &s.url, "a/m.bin")]);
        assert!(b.add(&["a"]));

        let s = server(BODY, &[Does::Damage]);
        let b = Bench::new("damaged", vec![file("a", &s.url, "a/m.bin")]);
        assert!(!b.add(&["a"]));
        assert_eq!(s.asked.lock().unwrap().len(), 2);
        assert!(!b.has("a/m.bin") && !b.has("a/m.bin.part") && !b.has("a/.stamp"));
        let last = b.events.borrow().last().unwrap().clone();
        assert_eq!(last, json!({"event": "done", "ok": false, "missing": [{"id": "a", "kind": "incomplete"}]}));
    }

    #[test]
    fn one_module_that_fails_does_not_stop_the_others() {
        let (bad, good) = (server(BODY, &[Does::Refuse]), server(BODY, &[Does::Serve]));
        let b = Bench::new("other", vec![file("a", &bad.url, "a/m.bin"), file("b", &good.url, "b/m.bin")]);
        assert!(b.add(&["a", "b"]));
        assert_eq!(bad.asked.lock().unwrap().len(), 3, "the first try and one after each wait");
        assert_eq!(b.manifest.installed(&b.runtime), ["b"]);
        assert_eq!(b.events.borrow().last().unwrap()["missing"], json!([{"id": "a", "kind": "server"}]));
    }

    #[test]
    fn too_little_space_is_said_before_the_first_byte() {
        let s = server(BODY, &[Does::Serve]);
        let huge = File { size: u64::MAX / 4, ..file("a", &s.url, "a/m.bin") };
        let b = Bench::new("space", vec![huge]);
        assert!(!b.add(&["a"]));
        assert_eq!(b.events.borrow().last().unwrap(), &json!({"event": "stopped", "kind": "disk"}));
        assert!(s.asked.lock().unwrap().is_empty());
    }

    #[test]
    fn cancel_keeps_what_came_and_names_nothing_finished() {
        let s = server(BODY, &[Does::Cut(40_000), Does::Serve]);
        let b = Bench::new("cancel", vec![file("a", &s.url, "a/m.bin")]);
        let event = |v: Value| {
            if v["event"] == "progress" && v["gb"].as_f64() > Some(0.0) {
                b.cancel.store(true, Ordering::Relaxed);
            }
        };
        let run = Run {
            manifest: &b.manifest,
            runtime: &b.runtime,
            cancel: &b.cancel,
            event: &event,
            log: &|_| {},
            waits: &[Duration::from_millis(1)],
        };
        // The first answer is cut before a report; the second one reports what is there and is cancelled.
        assert!(!run.add(&["a".to_owned()]));
        assert!(b.has("a/m.bin.part") && !b.has("a/m.bin") && !b.has("a/.stamp"));
        b.cancel.store(false, Ordering::Relaxed);
        assert!(b.add(&["a"]), "another start goes on");
    }

    #[test]
    fn a_file_of_two_modules_is_fetched_once_and_stays_until_both_are_gone() {
        let s = server(BODY, &[Does::Serve]);
        let shared = |c| file(c, &s.url, "shared/m.bin");
        let b = Bench::new("shared", vec![shared("a"), shared("b")]);
        assert!(b.add(&["a"]) && b.add(&["b"]));
        assert_eq!(s.asked.lock().unwrap().len(), 1);
        assert!(b.run(|r| r.remove("a")));
        assert!(b.has("shared/m.bin"));
        assert_eq!(b.manifest.installed(&b.runtime), ["b"]);
        assert!(b.run(|r| r.remove("b")));
        assert!(!b.has("shared/m.bin"));
    }

    #[test]
    fn another_version_of_a_file_is_not_taken_for_the_one_this_app_needs() {
        let s = server(BODY, &[Does::Serve]);
        let mut b = Bench::new("version", vec![file("a", &s.url, "a/m.bin")]);
        assert!(b.add(&["a"]));
        b.manifest.files[0].sha256 = "0".repeat(64);
        assert!(b.manifest.installed(&b.runtime).is_empty());
    }

    #[test]
    fn the_list_holds_data_only_at_fixed_places() {
        let m = &*MANIFEST;
        for c in crate::ui::setuprun::COMPONENTS {
            assert!(m.of(c.id).next().is_some(), "{}", c.id);
        }
        for f in &m.files {
            let name = f.to.rsplit('/').next().unwrap();
            let code = [".py", ".pyc", ".so", ".dylib", ".sh", ".whl", ".zip", ".js"];
            assert!(!code.iter().any(|end| name.ends_with(end)), "{} is a program", f.to);
            assert!(f.url.starts_with("https://") && f.sha256.len() == 64 && f.size > 0, "{}", f.to);
            assert!(!f.to.split('/').any(|part| part.is_empty() || part == ".."), "{}", f.to);
            let fixed = f.url.split('/').any(|part| part.len() >= 40 && part.bytes().all(|b| b.is_ascii_hexdigit()));
            assert!(fixed || name == "lid.176.ftz", "{} may change", f.url);
        }
    }
}
