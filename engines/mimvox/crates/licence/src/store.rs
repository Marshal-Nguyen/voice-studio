use crate::{Licence, Receipt, State, open};
use ed25519_dalek::VerifyingKey;
use std::fs;
use std::io::{self, Read, Write};
use std::path::{Path, PathBuf};
use std::time::Duration;

const MAX_FILE: u64 = 64 * 1024;
const COMMERCIAL: &str = "commercial";
const DEVICE_WAIT: Duration = Duration::from_secs(10);

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Mode {
    Personal,
    Commercial { number: u32 },
}

pub struct Store {
    dir: PathBuf,
    device: PathBuf,
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn random_hex(len: usize) -> io::Result<String> {
    let mut bytes = vec![0u8; len];
    getrandom::fill(&mut bytes).map_err(io::Error::other)?;
    Ok(hex(&bytes))
}

fn read_limited(path: &Path) -> io::Result<String> {
    let mut text = String::new();
    fs::File::open(path)?.take(MAX_FILE + 1).read_to_string(&mut text)?;
    if text.len() as u64 > MAX_FILE {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "file too large"));
    }
    Ok(text)
}

fn temporary(path: &Path) -> io::Result<PathBuf> {
    let mut name = path.file_name().unwrap_or_default().to_os_string();
    name.push(format!(".{}.tmp", random_hex(4)?));
    Ok(path.with_file_name(name))
}

fn write_temporary(path: &Path, text: &str) -> io::Result<PathBuf> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
    }
    let tmp = temporary(path)?;
    let mut private = fs::OpenOptions::new();
    private.write(true).create_new(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut private, 0o600);
    let written = private.open(&tmp).and_then(|mut f| f.write_all(text.as_bytes()).and_then(|()| f.sync_all()));
    match written {
        Ok(()) => Ok(tmp),
        Err(e) => {
            let _ = fs::remove_file(&tmp);
            Err(e)
        }
    }
}

fn write_atomic(path: &Path, text: &str) -> io::Result<()> {
    let tmp = write_temporary(path, text)?;
    fs::rename(&tmp, path).inspect_err(|_| {
        let _ = fs::remove_file(&tmp);
    })
}

/// For the messages of the commands: an error of the system does not say which file it is about.
fn names(path: &Path) -> impl FnOnce(io::Error) -> io::Error {
    move |e| io::Error::new(e.kind(), format!("{}: {e}", path.display()))
}

fn remove(path: &Path) -> io::Result<()> {
    match fs::remove_file(path) {
        Err(e) if e.kind() != io::ErrorKind::NotFound => Err(e),
        _ => Ok(()),
    }
}

/// Without locking support on the file system the work goes on unserialised.
fn wait_for(lock: fs::File) -> io::Result<fs::File> {
    match lock.lock() {
        Err(e) if e.kind() != io::ErrorKind::Unsupported => Err(e),
        _ => Ok(lock),
    }
}

fn is_device_id(text: &str) -> bool {
    text.len() == 32 && text.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
}

impl Store {
    pub fn new(data_dir: &Path, config_dir: &Path) -> Self {
        Store { dir: data_dir.join("licence"), device: config_dir.join("licence-device") }
    }

    pub fn device(&self) -> io::Result<String> {
        self.device_within(DEVICE_WAIT)
    }

    pub(crate) fn device_within(&self, limit: Duration) -> io::Result<String> {
        if let Some(id) = self.read_device()? {
            return Ok(id);
        }
        let _lock = self.lock(limit)?;
        if let Some(id) = self.read_device()? {
            return Ok(id);
        }
        let id = random_hex(16)?;
        write_atomic(&self.device, &id)?;
        Ok(id)
    }

    /// `None` when the file is missing or its content is bad; any other read error is returned so a valid id survives.
    fn read_device(&self) -> io::Result<Option<String>> {
        match read_limited(&self.device) {
            Ok(text) => Ok(Some(text.trim().to_owned()).filter(|id| is_device_id(id))),
            Err(e) if matches!(e.kind(), io::ErrorKind::NotFound | io::ErrorKind::InvalidData) => Ok(None),
            Err(e) => Err(e),
        }
    }

    fn lock_file(&self) -> io::Result<fs::File> {
        if let Some(parent) = self.device.parent() {
            fs::create_dir_all(parent)?;
        }
        fs::OpenOptions::new().create(true).write(true).truncate(false).open(self.device.with_extension("lock"))
    }

    /// One exchange with the server, or change of the files, at a time, whichever program does it. The device id must
    /// exist before an exchange: making one takes the same lock.
    pub fn lock(&self, limit: Duration) -> io::Result<fs::File> {
        let lock = self.lock_file().map_err(names(&self.device.with_extension("lock")))?;
        let (sender, receiver) = std::sync::mpsc::channel();
        std::thread::spawn(move || drop(sender.send(wait_for(lock))));
        receiver.recv_timeout(limit).map_err(|_| io::ErrorKind::TimedOut)?
    }

    pub fn licence(&self, keys: &[VerifyingKey]) -> Option<Licence> {
        open(&read_limited(&self.dir.join("licence")).ok()?, keys).ok()
    }

    #[cfg(feature = "client")]
    pub(crate) fn licence_text(&self, keys: &[VerifyingKey]) -> Option<(Licence, String)> {
        let text = read_limited(&self.dir.join("licence")).ok()?;
        Some((open(&text, keys).ok()?, text))
    }

    pub fn save_licence(&self, text: &str) -> io::Result<()> {
        write_atomic(&self.dir.join("licence"), text)
    }

    pub fn save_receipt(&self, text: &str) -> io::Result<()> {
        write_atomic(&self.dir.join("receipt"), text)
    }

    /// Puts another licence and its receipt in the place of the stored ones. After an error the old licence is back.
    pub fn replace(&self, licence: &str, receipt: &str) -> io::Result<()> {
        let path = self.dir.join("licence");
        let old = fs::read(&path).ok();
        let new_receipt = write_temporary(&self.dir.join("receipt"), receipt)?;
        let result = write_atomic(&path, licence).and_then(|()| fs::rename(&new_receipt, self.dir.join("receipt")));
        if result.is_err() {
            let _ = fs::remove_file(&new_receipt);
            let _ = match old {
                Some(old) => fs::write(&path, old),
                None => remove(&path),
            };
        }
        result
    }

    /// Whether Commercial mode was chosen. Personal mode is stored as no file.
    pub fn choice(&self) -> io::Result<bool> {
        match read_limited(&self.dir.join("mode")) {
            Ok(text) if text.trim() == COMMERCIAL => Ok(true),
            Ok(_) => Err(io::Error::new(io::ErrorKind::InvalidData, "its content is damaged")),
            Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(false),
            Err(e) => Err(e),
        }
    }

    pub fn wants_commercial(&self) -> bool {
        self.choice().unwrap_or(false)
    }

    pub fn set_commercial(&self, on: bool) -> io::Result<()> {
        let path = self.dir.join("mode");
        if on { write_atomic(&path, COMMERCIAL) } else { remove(&path) }.map_err(names(&path))
    }

    pub fn active(&self, keys: &[VerifyingKey]) -> bool {
        self.active_licence(keys).is_some()
    }

    pub fn mode(&self, keys: &[VerifyingKey]) -> Mode {
        match self.active_licence(keys) {
            Some(licence) if self.wants_commercial() => Mode::Commercial { number: licence.number },
            _ => Mode::Personal,
        }
    }

    pub fn forget(&self) -> io::Result<()> {
        let paths = ["licence", "receipt", "mode"].map(|name| self.dir.join(name));
        let results: Vec<_> = paths.iter().map(|path| remove(path).map_err(names(path))).collect();
        results.into_iter().collect()
    }

    /// What the last receipt for this licence and this computer said.
    pub fn receipt_state(&self, keys: &[VerifyingKey]) -> Option<State> {
        self.known(keys).map(|(_, state)| state)
    }

    fn active_licence(&self, keys: &[VerifyingKey]) -> Option<Licence> {
        self.known(keys).and_then(|(licence, state)| (state == State::Active).then_some(licence))
    }

    fn known(&self, keys: &[VerifyingKey]) -> Option<(Licence, State)> {
        let licence = self.licence(keys)?;
        let receipt: Receipt = open(&read_limited(&self.dir.join("receipt")).ok()?, keys).ok()?;
        let this_device = self.read_device().ok()??;
        (receipt.licence == licence.id && receipt.device == this_device).then_some((licence, receipt.state))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::seal;
    use ed25519_dalek::SigningKey;

    struct Fixture {
        _dir: tempfile::TempDir,
        data: PathBuf,
        config: PathBuf,
        key: SigningKey,
    }

    impl Fixture {
        fn new() -> Self {
            let dir = tempfile::tempdir().unwrap();
            let mut seed = [0u8; 32];
            getrandom::fill(&mut seed).unwrap();
            Fixture {
                data: dir.path().join("data"),
                config: dir.path().join("config"),
                key: SigningKey::from_bytes(&seed),
                _dir: dir,
            }
        }

        fn store(&self) -> Store {
            Store::new(&self.data, &self.config)
        }

        fn keys(&self) -> Vec<VerifyingKey> {
            vec![self.key.verifying_key()]
        }

        fn licence(&self) -> Licence {
            Licence { v: 1, id: "lic-1".into(), number: 427193, name: "Ada".into(), issued: "2026-12-16".into() }
        }

        fn receipt(&self, licence: &str, device: &str, state: State) -> String {
            let receipt = Receipt { v: 1, licence: licence.into(), device: device.into(), state, at: "now".into() };
            seal(&receipt, &self.key)
        }

        fn activate(&self, store: &Store) {
            store.save_licence(&seal(&self.licence(), &self.key)).unwrap();
            store.save_receipt(&self.receipt("lic-1", &store.device().unwrap(), State::Active)).unwrap();
            store.set_commercial(true).unwrap();
        }
    }

    #[test]
    fn only_a_missing_mode_file_is_the_choice_of_personal() {
        let f = Fixture::new();
        let s = f.store();
        assert!(!s.choice().unwrap());
        f.activate(&s);
        assert!(s.choice().unwrap());
        let path = f.data.join("licence/mode");
        for bad in [&b""[..], b"commer", b"personal", &[0xff, 0xfe], &vec![b'x'; 200_000]] {
            fs::write(&path, bad).unwrap();
            assert!(s.choice().is_err());
            assert!(!s.wants_commercial());
        }
        fs::remove_file(&path).unwrap();
        fs::create_dir(&path).unwrap();
        assert!(s.choice().is_err());
        fs::remove_dir(&path).unwrap();
        s.set_commercial(false).unwrap();
        assert!(!s.choice().unwrap());
    }

    #[test]
    fn a_held_lock_does_not_hold_up_the_device_id_for_good() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        fs::remove_file(f.config.join("licence-device")).unwrap();
        let _held = s.lock(std::time::Duration::from_secs(5)).unwrap();
        let (sender, receiver) = std::sync::mpsc::channel();
        let (store, keys) = (f.store(), f.keys());
        std::thread::spawn(move || {
            let state = store.receipt_state(&keys);
            sender.send((state, store.device_within(std::time::Duration::from_millis(300)).map_err(|e| e.kind())))
        });
        let (state, device) = receiver.recv_timeout(std::time::Duration::from_secs(5)).expect("waits for the lock");
        assert_eq!((state, device), (None, Err(io::ErrorKind::TimedOut)));
    }

    #[test]
    fn a_fresh_folder_is_personal() {
        let f = Fixture::new();
        let s = f.store();
        assert_eq!(s.mode(&f.keys()), Mode::Personal);
        assert!(!s.wants_commercial());
        assert!(!s.active(&f.keys()));
        assert!(s.licence(&f.keys()).is_none());
    }

    #[test]
    fn commercial_needs_an_active_receipt() {
        let f = Fixture::new();
        let s = f.store();
        s.save_licence(&seal(&f.licence(), &f.key)).unwrap();
        s.set_commercial(true).unwrap();
        assert_eq!(s.licence(&f.keys()), Some(f.licence()));
        assert_eq!(s.mode(&f.keys()), Mode::Personal);
        s.save_receipt(&f.receipt("lic-1", &s.device().unwrap(), State::Active)).unwrap();
        assert_eq!(s.mode(&f.keys()), Mode::Commercial { number: 427193 });
        s.set_commercial(false).unwrap();
        assert_eq!(s.mode(&f.keys()), Mode::Personal);
        assert!(s.active(&f.keys()));
    }

    #[test]
    fn a_receipt_for_another_device_is_personal() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        assert_eq!(s.mode(&f.keys()), Mode::Commercial { number: 427193 });
        let copy = Store::new(&f.data, &f.config.with_file_name("other-config"));
        assert_ne!(copy.device().unwrap(), s.device().unwrap());
        assert_eq!(copy.mode(&f.keys()), Mode::Personal);
        assert!(copy.licence(&f.keys()).is_some());
    }

    #[test]
    fn a_receipt_for_another_licence_is_personal() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        s.save_receipt(&f.receipt("lic-2", &s.device().unwrap(), State::Active)).unwrap();
        assert_eq!(s.mode(&f.keys()), Mode::Personal);
    }

    #[test]
    fn a_failed_replacement_keeps_the_old_licence() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        let dir = f.data.join("licence");
        let before = fs::read(dir.join("licence")).unwrap();
        fs::remove_file(dir.join("receipt")).unwrap();
        fs::create_dir_all(dir.join("receipt/in-the-way")).unwrap();
        assert!(s.replace("new licence", "new receipt").is_err());
        assert_eq!(fs::read(dir.join("licence")).unwrap(), before);
        assert_eq!(fs::read_dir(&dir).unwrap().count(), 3, "no temporary file is left");
    }

    #[test]
    fn a_moved_receipt_is_personal() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        for state in [State::Moved, State::Revoked] {
            s.save_receipt(&f.receipt("lic-1", &s.device().unwrap(), state)).unwrap();
            assert_eq!(s.mode(&f.keys()), Mode::Personal);
        }
    }

    #[test]
    fn a_broken_file_is_personal_not_an_error() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        for name in ["licence", "receipt"] {
            let path = f.data.join("licence").join(name);
            let good = fs::read(&path).unwrap();
            for bad in [&b"<html>"[..], b"", &[0xff, 0xfe, 0x00], &vec![b'x'; 200_000]] {
                fs::write(&path, bad).unwrap();
                assert_eq!(s.mode(&f.keys()), Mode::Personal);
            }
            fs::write(&path, good).unwrap();
            assert_eq!(s.mode(&f.keys()), Mode::Commercial { number: 427193 });
        }
    }

    #[test]
    fn an_unknown_key_is_personal() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        assert_eq!(s.mode(&[]), Mode::Personal);
    }

    #[test]
    fn the_device_id_is_32_hex_and_stays() {
        let f = Fixture::new();
        let id = f.store().device().unwrap();
        assert!(is_device_id(&id));
        assert_eq!(f.store().device().unwrap(), id);
    }

    #[test]
    fn an_unusable_device_file_is_replaced() {
        let f = Fixture::new();
        fs::create_dir_all(&f.config).unwrap();
        for bad in [&b""[..], b"short", b"ABCDEF0123456789ABCDEF0123456789", &[0xff; 40]] {
            fs::write(f.config.join("licence-device"), bad).unwrap();
            let id = f.store().device().unwrap();
            assert!(is_device_id(&id));
            assert_eq!(f.store().device().unwrap(), id);
        }
    }

    #[test]
    fn two_processes_end_up_with_one_device_id() {
        for _ in 0..20 {
            let f = Fixture::new();
            let ids: Vec<String> = std::thread::scope(|s| {
                let handles: Vec<_> = (0..8).map(|_| s.spawn(|| f.store().device().unwrap())).collect();
                handles.into_iter().map(|h| h.join().unwrap()).collect()
            });
            assert!(ids.iter().all(|i| *i == ids[0]), "{ids:?}");
            assert_eq!(f.store().device().unwrap(), ids[0]);
        }
    }

    #[test]
    fn forget_removes_the_files_but_not_the_device() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        let device = s.device().unwrap();
        s.forget().unwrap();
        assert_eq!(s.mode(&f.keys()), Mode::Personal);
        assert!(s.licence(&f.keys()).is_none());
        assert!(!s.wants_commercial());
        assert_eq!(s.device().unwrap(), device);
        s.forget().unwrap();
    }

    #[test]
    fn saving_leaves_no_temporary_files() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        let mut names: Vec<_> = fs::read_dir(f.data.join("licence")).unwrap().map(|e| e.unwrap().file_name()).collect();
        names.sort();
        assert_eq!(names, ["licence", "mode", "receipt"]);
        let mut names: Vec<_> = fs::read_dir(&f.config).unwrap().map(|e| e.unwrap().file_name()).collect();
        names.sort();
        assert_eq!(names, ["licence-device", "licence-device.lock"]);
    }

    #[cfg(unix)]
    #[test]
    fn only_the_user_reads_the_files() {
        use std::os::unix::fs::PermissionsExt;
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        s.replace(&seal(&f.licence(), &f.key), "receipt").unwrap();
        let dir = f.data.join("licence");
        for path in [dir.join("licence"), dir.join("receipt"), dir.join("mode"), f.config.join("licence-device")] {
            assert_eq!(fs::metadata(&path).unwrap().permissions().mode() & 0o777, 0o600, "{path:?}");
        }
    }

    fn race(f: &Fixture) -> Vec<String> {
        let barrier = std::sync::Barrier::new(8);
        std::thread::scope(|s| {
            let handles: Vec<_> = (0..8)
                .map(|_| {
                    s.spawn(|| {
                        barrier.wait();
                        f.store().device().unwrap()
                    })
                })
                .collect();
            handles.into_iter().map(|h| h.join().unwrap()).collect()
        })
    }

    #[test]
    fn a_race_over_a_corrupt_device_file_ends_with_one_id() {
        for _ in 0..50 {
            let f = Fixture::new();
            fs::create_dir_all(&f.config).unwrap();
            fs::write(f.config.join("licence-device"), b"corrupt").unwrap();
            let ids = race(&f);
            assert!(ids.iter().all(|i| *i == ids[0]), "{ids:?}");
            assert_eq!(f.store().device().unwrap(), ids[0]);
        }
    }

    #[test]
    fn a_race_without_a_device_file_ends_with_one_id() {
        for _ in 0..50 {
            let f = Fixture::new();
            let ids = race(&f);
            assert!(ids.iter().all(|i| *i == ids[0]), "{ids:?}");
            assert_eq!(f.store().device().unwrap(), ids[0]);
        }
    }

    #[cfg(unix)]
    #[test]
    fn an_unreadable_device_file_keeps_its_id() {
        use std::os::unix::fs::PermissionsExt;
        let f = Fixture::new();
        let id = f.store().device().unwrap();
        let path = f.config.join("licence-device");
        fs::set_permissions(&path, fs::Permissions::from_mode(0o000)).unwrap();
        if fs::File::open(&path).is_ok() {
            return;
        }
        assert!(f.store().device().is_err());
        fs::set_permissions(&path, fs::Permissions::from_mode(0o644)).unwrap();
        assert_eq!(fs::read_to_string(&path).unwrap().trim(), id);
        assert_eq!(f.store().device().unwrap(), id);
    }

    #[test]
    fn forget_tries_every_file_then_reports_the_first_error() {
        let f = Fixture::new();
        let s = f.store();
        f.activate(&s);
        let dir = f.data.join("licence");
        fs::remove_file(dir.join("licence")).unwrap();
        fs::create_dir(dir.join("licence")).unwrap();
        assert!(s.forget().is_err());
        assert!(!dir.join("receipt").exists());
        assert!(!dir.join("mode").exists());
    }
}
