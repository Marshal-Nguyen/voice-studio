mod full;

pub use full::{FullPath, PathArgs, program};

use std::ffi::{OsStr, OsString};
use std::fs;
use std::io;
use std::path::{Path, PathBuf};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refusal {
    NotFull,
    /// The system reads the text as another path: another name, or a device.
    Changed,
    Missing,
    /// Something is there that is not a file on a disk: a folder, a device or a pipe.
    NotFile,
    NotFolder,
    /// Longer than the system takes while long paths are turned off.
    TooLong,
    Denied,
    /// A name in it has the separator of a list of folders (`PATH`, `PYTHONPATH`), so it cannot be put on one.
    Listed,
}

#[derive(Debug)]
pub struct Refused {
    pub refusal: Refusal,
    /// What the system said, for the log.
    pub detail: String,
}

impl Refused {
    fn new(refusal: Refusal, detail: impl std::fmt::Display) -> Self {
        Self { refusal, detail: detail.to_string() }
    }
}

impl std::fmt::Display for Refused {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{:?}: {}", self.refusal, self.detail)
    }
}

impl std::error::Error for Refused {}

/// A full path the system takes as it is written.
pub fn full(path: &Path) -> Result<(), Refused> {
    if !path.is_absolute() {
        return Err(Refused::new(Refusal::NotFull, format!("{} is not a full path", path.display())));
    }
    sys::unchanged(path)
}

/// A folder for Mimvox's data; `Ok(false)` while it is not there yet.
pub fn folder(path: &Path) -> Result<bool, Refused> {
    full(path)?;
    match fs::metadata(path) {
        Ok(meta) if meta.is_dir() => Ok(true),
        Ok(_) => Err(Refused::new(Refusal::NotFolder, format!("{} is not a folder", path.display()))),
        Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(false),
        Err(e) if sys::not_ready(&e) => Err(Refused::new(Refusal::Missing, format!("{}: {e}", path.display()))),
        Err(e) if e.kind() == io::ErrorKind::NotADirectory => Err(Refused::new(Refusal::NotFolder, e)),
        Err(e) => Err(Refused::new(Refusal::Denied, e)),
    }
}

/// A file to read: the system opens it, and it is a file on a disk.
pub fn input_file(path: &Path) -> Result<(), Refused> {
    full(path)?;
    sys::fits(path)?;
    let file = sys::open_to_read(path).map_err(|e| not_opened(path, e))?;
    if sys::is_disk_file(&file) {
        Ok(())
    } else {
        Err(Refused::new(Refusal::NotFile, format!("{} is not a file", path.display())))
    }
}

/// A file to write: the system creates a file on a disk under exactly this name, or one is there already. A file this
/// creates is removed again.
pub fn save_file(path: &Path) -> Result<(), Refused> {
    full(path)?;
    sys::fits(path)?;
    let (file, created) = match sys::create_new(path) {
        Ok(file) => (file, true),
        Err(e) if e.kind() == io::ErrorKind::AlreadyExists => {
            (sys::open_present(path).map_err(|e| not_opened(path, e))?, false)
        }
        Err(e) => return Err(not_opened(path, e)),
    };
    let checked = if !sys::is_disk_file(&file) {
        Err(Refused::new(Refusal::NotFile, format!("{} is not a file", path.display())))
    } else if !sys::same_name(&file, path) {
        Err(Refused::new(Refusal::Changed, format!("the system names {} otherwise", path.display())))
    } else {
        Ok(())
    };
    sys::close(file, path, created);
    checked
}

/// The form of `path` another program reads as the same file: never `\\?\`, and no longer than such a program
/// opens.
pub fn plain(path: &Path) -> Result<PathBuf, Refused> {
    let plain = sys::plain(path)?;
    sys::fits(&plain)?;
    Ok(plain)
}

/// `path` can be one entry of a list of folders such as `PATH`: the list's form of it is the path itself.
pub fn listable(path: &Path) -> Result<(), Refused> {
    // Windows' join_paths quotes a name with `;`, and neither Python nor the system reads the quotes.
    match std::env::join_paths([path]) {
        Ok(joined) if joined == path.as_os_str() => Ok(()),
        _ => Err(Refused::new(Refusal::Listed, format!("{} cannot be put on a list of folders", path.display()))),
    }
}

pub const LIST_SEPARATOR: &str = if cfg!(windows) { ";" } else { ":" };

/// `first`, then the entries of `existing` exactly as they are.
pub fn listed_first(first: &Path, existing: Option<&OsStr>) -> Result<OsString, Refused> {
    listable(first)?;
    let mut list = first.as_os_str().to_owned();
    if let Some(rest) = existing.filter(|rest| !rest.is_empty()) {
        list.push(LIST_SEPARATOR);
        list.push(rest);
    }
    Ok(list)
}

/// Both name the same file or folder, as the system tells by its identity.
pub fn same(a: &Path, b: &Path) -> bool {
    same_file::is_same_file(a, b).unwrap_or(false)
}

/// `path`, or where it would be made, is `folder` or inside it, with every link on the way followed; where the system
/// gives no final path (a RAM disk, a share without traverse rights), folder by folder as written.
pub fn within(path: &Path, folder: &Path) -> bool {
    let Some(there) = path.ancestors().find(|p| p.exists()) else { return false };
    let real = fs::canonicalize(there).unwrap_or_else(|_| there.to_path_buf());
    real.ancestors().any(|p| same(p, folder))
}

/// `path` with every link on the way followed, as setup notes a data folder; the names not made yet stay as written.
/// Windows: as written, since setup takes the path by `GetFullPathNameW`, which follows no link.
pub fn followed(path: &Path) -> PathBuf {
    if cfg!(windows) {
        return path.to_path_buf();
    }
    let Some(there) = path.ancestors().find(|p| p.exists()) else { return path.to_path_buf() };
    match (fs::canonicalize(there), path.strip_prefix(there)) {
        (Ok(real), Ok(rest)) if rest.as_os_str().is_empty() => real,
        (Ok(real), Ok(rest)) => real.join(rest),
        _ => path.to_path_buf(),
    }
}

/// The system lets this user make a file in `folder`, or, while it is not there yet, in the folder it would be made
/// in. The file this makes to ask is removed again.
pub fn writable(folder: &Path) -> Result<(), Refused> {
    full(folder)?;
    let Some(there) = folder.ancestors().find(|p| p.is_dir()) else {
        return Err(Refused::new(Refusal::Missing, format!("no folder of {} is there", folder.display())));
    };
    save_file(&there.join(format!(".mimvox-write-check-{}", std::process::id())))
}

/// The bytes this user can still write on the drive of `folder`.
pub fn free_space(folder: &Path) -> Option<u64> {
    sys::free_space(folder)
}

fn not_opened(path: &Path, e: io::Error) -> Refused {
    let refusal = if e.kind() == io::ErrorKind::NotFound {
        Refusal::Missing
    } else if sys::too_long(&e) {
        Refusal::TooLong
    } else if fs::metadata(path).is_ok_and(|meta| !meta.is_file()) {
        Refusal::NotFile
    } else {
        Refusal::Denied
    };
    Refused::new(refusal, format!("{}: {e}", path.display()))
}

#[cfg(windows)]
pub fn long_paths_enabled() -> bool {
    use windows_sys::Win32::System::Registry::{HKEY_LOCAL_MACHINE, RRF_RT_REG_DWORD, RegGetValueW};
    let wide = |s: &str| s.encode_utf16().chain([0]).collect::<Vec<u16>>();
    let (key, name) = (wide(r"SYSTEM\CurrentControlSet\Control\FileSystem"), wide("LongPathsEnabled"));
    let mut value = 0u32;
    let mut size = std::mem::size_of::<u32>() as u32;
    // SAFETY: both strings end in NUL, and `value` holds the DWORD whose size `size` gives.
    let status = unsafe {
        RegGetValueW(
            HKEY_LOCAL_MACHINE,
            key.as_ptr(),
            name.as_ptr(),
            RRF_RT_REG_DWORD,
            std::ptr::null_mut(),
            (&raw mut value).cast(),
            &mut size,
        )
    };
    status == 0 && value == 1
}

#[cfg(not(windows))]
pub fn long_paths_enabled() -> bool {
    true
}

#[cfg(unix)]
mod sys {
    use super::Refused;
    use std::fs::{File, OpenOptions};
    use std::io;
    use std::os::unix::ffi::OsStrExt;
    use std::os::unix::fs::OpenOptionsExt;
    use std::path::{Path, PathBuf};

    pub fn unchanged(_path: &Path) -> Result<(), Refused> {
        Ok(())
    }

    pub fn plain(path: &Path) -> Result<PathBuf, Refused> {
        Ok(path.to_path_buf())
    }

    // fsblkcnt_t is 32 bits on macOS and 64 on Linux.
    #[allow(clippy::useless_conversion)]
    pub fn free_space(folder: &Path) -> Option<u64> {
        let name = std::ffi::CString::new(folder.as_os_str().as_bytes()).ok()?;
        let mut stat = std::mem::MaybeUninit::<libc::statvfs>::uninit();
        // SAFETY: `name` ends in NUL and `stat` has room for the struct statvfs fills.
        if unsafe { libc::statvfs(name.as_ptr(), stat.as_mut_ptr()) } != 0 {
            return None;
        }
        // SAFETY: statvfs succeeded, so it filled `stat`.
        let stat = unsafe { stat.assume_init() };
        u64::from(stat.f_bavail).checked_mul(u64::from(stat.f_frsize))
    }

    pub fn fits(_path: &Path) -> Result<(), Refused> {
        Ok(())
    }

    // O_NONBLOCK: opening a pipe with no writer would wait for one.
    pub fn open_to_read(path: &Path) -> io::Result<File> {
        OpenOptions::new().read(true).custom_flags(libc::O_NONBLOCK).open(path)
    }

    pub fn open_present(path: &Path) -> io::Result<File> {
        OpenOptions::new().write(true).custom_flags(libc::O_NONBLOCK).open(path)
    }

    pub fn create_new(path: &Path) -> io::Result<File> {
        OpenOptions::new().write(true).create_new(true).custom_flags(libc::O_NONBLOCK).open(path)
    }

    pub fn is_disk_file(file: &File) -> bool {
        file.metadata().is_ok_and(|meta| meta.is_file())
    }

    // Measured on Linux and macOS: a file is opened by the name it was created with.
    pub fn same_name(_file: &File, _path: &Path) -> bool {
        true
    }

    pub fn close(file: File, path: &Path, created: bool) {
        drop(file);
        if created {
            let _ = std::fs::remove_file(path);
        }
    }

    pub fn too_long(e: &io::Error) -> bool {
        e.raw_os_error() == Some(libc::ENAMETOOLONG)
    }

    pub fn not_ready(_e: &io::Error) -> bool {
        false
    }
}

#[cfg(windows)]
mod sys {
    use super::{Refusal, Refused};
    use std::ffi::OsString;
    use std::fs::{File, OpenOptions};
    use std::io;
    use std::os::windows::ffi::{OsStrExt, OsStringExt};
    use std::os::windows::fs::OpenOptionsExt;
    use std::os::windows::io::AsRawHandle;
    use std::path::Path;
    use std::path::PathBuf;
    use windows_sys::Win32::Foundation::{ERROR_FILENAME_EXCED_RANGE, ERROR_NOT_READY, GENERIC_WRITE};
    use windows_sys::Win32::Globalization::{CSTR_EQUAL, CompareStringOrdinal};
    use windows_sys::Win32::Storage::FileSystem::{
        DELETE, FILE_FLAG_BACKUP_SEMANTICS, FILE_FLAG_DELETE_ON_CLOSE, FILE_NAME_NORMALIZED, FILE_READ_ATTRIBUTES,
        FILE_SHARE_DELETE, FILE_SHARE_READ, FILE_SHARE_WRITE, FILE_TYPE_DISK, GetDiskFreeSpaceExW, GetFileType,
        GetFinalPathNameByHandleW, GetFullPathNameW, VOLUME_NAME_NONE,
    };

    const SHARE: u32 = FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE;
    const SEPARATOR: u16 = b'\\' as u16;
    const VERBATIM: [u16; 4] = [SEPARATOR, SEPARATOR, b'?' as u16, SEPARATOR];
    // Measured with LongPathsEnabled=0: a plain full path opens and creates a file up to 259 UTF-16 units.
    const LONGEST: usize = 259;

    fn wide(path: &Path) -> Vec<u16> {
        path.as_os_str().encode_wide().map(|c| if c == u16::from(b'/') { SEPARATOR } else { c }).collect()
    }

    fn full_path(text: &[u16]) -> io::Result<Vec<u16>> {
        let given: Vec<u16> = text.iter().copied().chain([0]).collect();
        let mut buf = vec![0u16; given.len() + 64];
        loop {
            // SAFETY: `given` ends in NUL and `buf` holds `buf.len()` units.
            let n =
                unsafe { GetFullPathNameW(given.as_ptr(), buf.len() as u32, buf.as_mut_ptr(), std::ptr::null_mut()) }
                    as usize;
            if n == 0 {
                return Err(io::Error::last_os_error());
            }
            if n < buf.len() {
                buf.truncate(n);
                return Ok(buf);
            }
            buf.resize(n, 0);
        }
    }

    /// `GetFullPathNameW` gives the text back as it is (with `/` read as `\`): no device, and every name kept.
    pub fn unchanged(path: &Path) -> Result<(), Refused> {
        // GetFullPathNameW keeps a colon, which then names a stream: `a:b` creates the file `a` (tools/paths/recorded).
        let colon = |name: &std::ffi::OsStr| name.encode_wide().any(|c| c == u16::from(b':'));
        if path.components().any(|c| matches!(c, std::path::Component::Normal(name) if colon(name))) {
            return Err(Refused::new(Refusal::Changed, format!("{} names a stream", path.display())));
        }
        if wide(path).starts_with(&VERBATIM) {
            return Ok(());
        }
        system_form(path).map(drop)
    }

    fn system_form(path: &Path) -> Result<Vec<u16>, Refused> {
        let given = wide(path);
        let full = full_path(&given).map_err(|e| Refused::new(Refusal::Changed, format!("{}: {e}", path.display())))?;
        if full == given {
            return Ok(full);
        }
        // Where `.` or `..` are taken out, only the last name can be compared, as long as it names no device.
        let (dot, dots) = ([u16::from(b'.')], [u16::from(b'.'), u16::from(b'.')]);
        let folded = given.split(|&c| c == SEPARATOR).any(|n| n == dot || n == dots);
        let last =
            |text: &[u16]| text.split(|&c| c == SEPARATOR).rfind(|n| !n.is_empty() && *n != dot).map(<[u16]>::to_vec);
        let device: Vec<u16> = r"\\.\".encode_utf16().collect();
        if folded && last(&given) == last(&full) && !full.starts_with(&device) {
            return Ok(full);
        }
        let read = OsString::from_wide(&full);
        Err(Refused::new(Refusal::Changed, format!("the system reads {} as {}", path.display(), read.display())))
    }

    /// Without `\\?\`, the system must read the path as the same one, or only the long form names it.
    pub fn plain(path: &Path) -> Result<PathBuf, Refused> {
        let given: Vec<u16> = path.as_os_str().encode_wide().collect();
        let unc: Vec<u16> = r"\\?\UNC\".encode_utf16().collect();
        let text: Vec<u16> = if given.starts_with(&unc) {
            [SEPARATOR, SEPARATOR].into_iter().chain(given[unc.len()..].iter().copied()).collect()
        } else if given.starts_with(&VERBATIM) {
            given[VERBATIM.len()..].to_vec()
        } else {
            given
        };
        Ok(PathBuf::from(OsString::from_wide(&system_form(Path::new(&OsString::from_wide(&text)))?)))
    }

    pub fn free_space(folder: &Path) -> Option<u64> {
        let name: Vec<u16> = folder.as_os_str().encode_wide().chain([0]).collect();
        let mut free = 0u64;
        // SAFETY: `name` ends in NUL, `free` is the u64 the call writes, and the other counts are not asked for.
        let done = unsafe { GetDiskFreeSpaceExW(name.as_ptr(), &mut free, std::ptr::null_mut(), std::ptr::null_mut()) };
        (done != 0).then_some(free)
    }

    /// The engine opens the path as it is written, so with long paths off it has the plain limit.
    pub fn fits(path: &Path) -> Result<(), Refused> {
        let given = wide(path);
        if given.len() <= LONGEST || given.starts_with(&VERBATIM) || super::long_paths_enabled() {
            return Ok(());
        }
        Err(Refused::new(
            Refusal::TooLong,
            format!("{} has {} units and long paths are off", path.display(), given.len()),
        ))
    }

    pub fn open_to_read(path: &Path) -> io::Result<File> {
        OpenOptions::new().read(true).share_mode(SHARE).custom_flags(FILE_FLAG_BACKUP_SEMANTICS).open(path)
    }

    pub fn open_present(path: &Path) -> io::Result<File> {
        OpenOptions::new()
            .access_mode(FILE_READ_ATTRIBUTES)
            .share_mode(SHARE)
            .custom_flags(FILE_FLAG_BACKUP_SEMANTICS)
            .open(path)
    }

    pub fn create_new(path: &Path) -> io::Result<File> {
        OpenOptions::new()
            .write(true)
            .create_new(true)
            .access_mode(GENERIC_WRITE | DELETE)
            .share_mode(SHARE)
            .custom_flags(FILE_FLAG_DELETE_ON_CLOSE)
            .open(path)
    }

    pub fn is_disk_file(file: &File) -> bool {
        // SAFETY: the handle is open for as long as `file` lives.
        let kind = unsafe { GetFileType(file.as_raw_handle()) };
        kind == FILE_TYPE_DISK && file.metadata().is_ok_and(|meta| meta.is_file())
    }

    /// The name the system gives the open file is the one asked for, in any case.
    pub fn same_name(file: &File, path: &Path) -> bool {
        let Some(asked) = path.file_name() else { return false };
        named_as(final_name(file).as_deref(), &asked.encode_wide().collect::<Vec<u16>>())
    }

    /// Where the system cannot name the file, `GetFullPathNameW` has already kept the name.
    pub fn named_as(named: Option<&[u16]>, asked: &[u16]) -> bool {
        named.is_none_or(|named| {
            let last = named.rsplit(|c| *c == SEPARATOR).next().unwrap_or(named);
            // SAFETY: both slices are read only within the lengths given.
            let same = unsafe {
                CompareStringOrdinal(last.as_ptr(), last.len() as i32, asked.as_ptr(), asked.len() as i32, 1)
            };
            same == CSTR_EQUAL
        })
    }

    // Without the volume: a drive letter needs the mount manager, which a RAM disk or some shares do not answer.
    pub fn final_name(file: &File) -> Option<Vec<u16>> {
        let mut buf = vec![0u16; 512];
        loop {
            // SAFETY: the handle is open for as long as `file` lives, and `buf` holds `buf.len()` units.
            let n = unsafe {
                GetFinalPathNameByHandleW(
                    file.as_raw_handle(),
                    buf.as_mut_ptr(),
                    buf.len() as u32,
                    FILE_NAME_NORMALIZED | VOLUME_NAME_NONE,
                )
            } as usize;
            if n == 0 {
                return None;
            }
            if n < buf.len() {
                buf.truncate(n);
                return Some(buf);
            }
            buf.resize(n, 0);
        }
    }

    /// A file this created goes with its handle (`FILE_FLAG_DELETE_ON_CLOSE`).
    pub fn close(file: File, _path: &Path, _created: bool) {
        drop(file);
    }

    pub fn too_long(e: &io::Error) -> bool {
        e.raw_os_error() == Some(ERROR_FILENAME_EXCED_RANGE as i32)
    }

    /// A drive with no medium in it, such as an empty card reader.
    pub fn not_ready(e: &io::Error) -> bool {
        e.raw_os_error() == Some(ERROR_NOT_READY as i32)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs::File;
    use std::path::PathBuf;

    fn scratch(name: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("mimvox-path-{name}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn refusal<T: std::fmt::Debug>(r: Result<T, Refused>) -> Refusal {
        r.unwrap_err().refusal
    }

    #[test]
    fn a_file_to_read_is_a_file_the_system_opens() {
        let dir = scratch("read");
        let wav = dir.join("voice.wav");
        File::create(&wav).unwrap();
        assert!(input_file(&wav).is_ok());
        assert_eq!(refusal(input_file(&dir.join("gone.wav"))), Refusal::Missing);
        assert_eq!(refusal(input_file(&dir)), Refusal::NotFile);
        assert_eq!(refusal(input_file(Path::new("voice.wav"))), Refusal::NotFull);
        #[cfg(unix)]
        {
            assert_eq!(refusal(input_file(Path::new("/dev/null"))), Refusal::NotFile);
            let fifo = dir.join("pipe.wav");
            let c = std::ffi::CString::new(fifo.to_str().unwrap()).unwrap();
            // SAFETY: a NUL-terminated path.
            assert_eq!(unsafe { libc::mkfifo(c.as_ptr(), 0o600) }, 0);
            assert_eq!(refusal(input_file(&fifo)), Refusal::NotFile);
            std::os::unix::fs::symlink(dir.join("nowhere"), dir.join("dangling.wav")).unwrap();
            assert_eq!(refusal(input_file(&dir.join("dangling.wav"))), Refusal::Missing);
        }
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_file_to_save_can_be_created_and_nothing_is_left() {
        let dir = scratch("save");
        let new = dir.join("export.mp3");
        assert!(save_file(&new).is_ok());
        assert!(!new.exists());
        let there = dir.join("there.wav");
        fs::write(&there, b"RIFF").unwrap();
        assert!(save_file(&there).is_ok());
        assert_eq!(fs::read(&there).unwrap(), b"RIFF");
        assert_eq!(refusal(save_file(&dir.join("no folder").join("a.wav"))), Refusal::Missing);
        assert_eq!(refusal(save_file(&dir)), Refusal::NotFile);
        #[cfg(unix)]
        {
            assert_eq!(refusal(save_file(Path::new("/dev/null"))), Refusal::NotFile);
            let long = dir.join(format!("{}.wav", "a".repeat(300)));
            assert_eq!(refusal(save_file(&long)), Refusal::TooLong);
        }
        assert_eq!(fs::read_dir(&dir).unwrap().count(), 1);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_data_folder_is_a_full_path_to_a_folder_or_to_nothing_yet() {
        let dir = scratch("folder");
        assert!(folder(&dir).unwrap());
        assert!(!folder(&dir.join("new")).unwrap());
        fs::write(dir.join("file"), b"").unwrap();
        assert_eq!(refusal(folder(&dir.join("file"))), Refusal::NotFolder);
        #[cfg(unix)]
        assert_eq!(refusal(folder(&dir.join("file").join("inner"))), Refusal::NotFolder);
        assert_eq!(refusal(folder(Path::new("Mimvox data"))), Refusal::NotFull);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_folder_goes_first_on_a_list_and_the_rest_stays_as_it_was() {
        let sep = LIST_SEPARATOR;
        let rest = OsString::from(format!("/one{sep}{sep}\"/two{sep}x\"{sep}"));
        let list = listed_first(Path::new("/app/src"), Some(&rest)).unwrap();
        assert_eq!(list, OsString::from(format!("/app/src{sep}{}", rest.display())));
        assert_eq!(listed_first(Path::new("/app/src"), None).unwrap(), OsString::from("/app/src"));
        let refused = listed_first(Path::new(&format!("/app{sep}folder/src")), Some(&rest)).unwrap_err();
        assert_eq!(refused.refusal, Refusal::Listed);
        assert!(listable(Path::new("/Voices, old/mimvox")).is_ok());
    }

    #[test]
    fn the_same_folder_is_told_by_the_system_not_by_its_name() {
        let dir = scratch("same");
        let data = dir.join("data");
        fs::create_dir_all(data.join("voices")).unwrap();
        assert!(same(&data, &dir.join("data").join("voices").join("..")));
        assert!(!same(&data, &dir));
        assert!(within(&data.join("voices").join("new").join("mimvox"), &data));
        assert!(within(&data, &data));
        assert!(!within(&dir.join("other").join("mimvox"), &data));
        assert!(!within(&data.join("..").join("other"), &data));
        #[cfg(unix)]
        {
            std::os::unix::fs::symlink(&data, dir.join("link")).unwrap();
            assert!(same(&data, &dir.join("link")));
            assert!(within(&dir.join("link").join("mimvox"), &data));
        }
        assert!(free_space(&dir).is_some_and(|free| free > 0));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_folder_is_writable_when_the_system_makes_a_file_in_it_and_nothing_is_left() {
        let dir = scratch("writable");
        assert!(writable(&dir).is_ok());
        assert!(writable(&dir.join("new").join("mimvox")).is_ok());
        assert_eq!(fs::read_dir(&dir).unwrap().count(), 0);
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let shut = dir.join("read-only");
            fs::create_dir(&shut).unwrap();
            fs::set_permissions(&shut, fs::Permissions::from_mode(0o555)).unwrap();
            // root writes anywhere
            if save_file(&shut.join("probe")).is_err() {
                assert_eq!(refusal(writable(&shut)), Refusal::Denied);
                assert_eq!(refusal(writable(&shut.join("mimvox"))), Refusal::Denied);
            }
            fs::set_permissions(&shut, fs::Permissions::from_mode(0o755)).unwrap();
        }
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(unix)]
    #[test]
    fn a_data_folder_through_a_link_is_named_as_setup_notes_it() {
        let dir = scratch("followed");
        let real = dir.join("real place");
        fs::create_dir(&real).unwrap();
        std::os::unix::fs::symlink(&real, dir.join("link")).unwrap();
        let real = fs::canonicalize(&real).unwrap();
        assert_eq!(followed(&dir.join("link")), real);
        assert_eq!(followed(&dir.join("link").join("new").join("mimvox")), real.join("new").join("mimvox"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(unix)]
    #[test]
    fn a_path_is_handed_on_as_it_is() {
        let given = Path::new("/home/a/Voice. /x:y");
        assert_eq!(plain(given).unwrap(), given);
    }

    #[cfg(windows)]
    #[test]
    fn a_long_form_is_handed_on_plain_or_refused() {
        let dir = scratch("plain");
        let plain_dir = plain(&dir).unwrap();
        let long = PathBuf::from(format!(r"\\?\{}", plain_dir.display()));
        assert_eq!(plain(&long.join("a.wav")).unwrap(), plain_dir.join("a.wav"));
        assert_eq!(plain(&long.join("Voice.")).unwrap_err().refusal, Refusal::Changed);
        assert_eq!(plain(Path::new(r"\\?\UNC\server\share\a.wav")).unwrap(), Path::new(r"\\server\share\a.wav"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(windows)]
    #[test]
    fn a_saved_name_is_refused_only_when_the_system_names_the_file_otherwise() {
        let wide = |s: &str| s.encode_utf16().collect::<Vec<u16>>();
        let dir = scratch("final");
        let file = File::create(dir.join("Take 1.wav")).unwrap();
        let named = sys::final_name(&file).expect("NTFS names an open file");
        assert!(named.starts_with(&wide(r"\")) && !named.contains(&u16::from(b':')), "{named:?}");
        assert!(sys::named_as(Some(&named), &wide("take 1.WAV")));
        assert!(!sys::named_as(Some(&wide(r"\Voices\TAKE1~1.WAV")), &wide("take 1.wav")));
        // A RAM disk or a share without traverse rights gives no final name.
        assert!(sys::named_as(None, &wide("take 1.wav")));
        drop(file);
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(windows)]
    #[test]
    fn a_name_the_system_changes_is_refused() {
        let dir = scratch("names");
        for name in ["Voice.", "Voice ", "a:b", "a\\..\\Voice.", "a\\..\\nul"] {
            // Joined as text: a path reads `a:b` alone as one on the drive A:.
            let path = PathBuf::from(format!("{}\\{name}", dir.display()));
            assert_eq!(refusal(save_file(&path)), Refusal::Changed, "{name}");
        }
        assert!(save_file(&PathBuf::from(format!("{}\\a\\..\\b.wav", dir.display()))).is_ok());
        assert!(full(Path::new(&dir.display().to_string().replace('\\', "/"))).is_ok());
        let _ = fs::remove_dir_all(&dir);
    }
}
