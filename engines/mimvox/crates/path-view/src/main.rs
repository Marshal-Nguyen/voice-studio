//! Answers `tools/paths/oracle.py` with what Rust's standard library does with each path it asks about.
//!
//! `mimvox-path-view <asked> <answered>`: one line of answer for each line of question. A question is a letter and
//! the path in hexadecimal (UTF-16 units on Windows, bytes elsewhere): `P` a path, `S` a path that is not to be
//! read, `L` a folder to list. For a path the answer is five fields: what `std::path::absolute` makes of it, what
//! `fs::canonicalize` gives, what it is, what is written in it, and its identity. A field is `=` and its value,
//! `!` and an error number, or `-`.

use std::ffi::{OsStr, OsString};
use std::fs;
use std::io::{self, Read};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

const MARK_SIZE: u64 = 200;

#[cfg(windows)]
fn text(units: &[u8]) -> OsString {
    use std::os::windows::ffi::OsStringExt;
    let wide: Vec<u16> = units.as_chunks::<2>().0.iter().map(|pair| u16::from_le_bytes(*pair)).collect();
    OsString::from_wide(&wide)
}

#[cfg(windows)]
fn units(text: &OsStr) -> Vec<u8> {
    use std::os::windows::ffi::OsStrExt;
    text.encode_wide().flat_map(u16::to_le_bytes).collect()
}

#[cfg(windows)]
#[repr(C)]
#[derive(Default)]
struct Information {
    _attributes: u32,
    _times: [u32; 6],
    volume: u32,
    _size: [u32; 2],
    _links: u32,
    index: [u32; 2],
}

#[cfg(windows)]
#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetFileInformationByHandle(file: *mut std::ffi::c_void, information: *mut Information) -> i32;
}

/// The volume and the number of the file or folder the standard library opens under the path.
#[cfg(windows)]
fn identity(path: &Path) -> Option<String> {
    use std::os::windows::fs::OpenOptionsExt;
    use std::os::windows::io::AsRawHandle;
    // FILE_FLAG_BACKUP_SEMANTICS: without it a folder cannot be opened.
    let file = fs::OpenOptions::new().access_mode(0).custom_flags(0x0200_0000).open(path).ok()?;
    let mut found = Information::default();
    // SAFETY: the handle is open, and `Information` has the layout of BY_HANDLE_FILE_INFORMATION.
    let done = unsafe { GetFileInformationByHandle(file.as_raw_handle(), &raw mut found) };
    (done != 0).then(|| format!("{:x}:{:x}:{:x}", found.volume, found.index[0], found.index[1]))
}

#[cfg(unix)]
fn text(units: &[u8]) -> OsString {
    use std::os::unix::ffi::OsStringExt;
    OsString::from_vec(units.to_vec())
}

#[cfg(unix)]
fn units(text: &OsStr) -> Vec<u8> {
    use std::os::unix::ffi::OsStrExt;
    text.as_bytes().to_vec()
}

#[cfg(unix)]
fn identity(path: &Path) -> Option<String> {
    use std::os::unix::fs::MetadataExt;
    let found = fs::metadata(path).ok()?;
    Some(format!("{:x}:{:x}", found.dev(), found.ino()))
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|byte| format!("{byte:02x}")).collect()
}

fn unhex(written: &str) -> Option<Vec<u8>> {
    if !written.len().is_multiple_of(2) || !written.is_ascii() {
        return None;
    }
    (0..written.len()).step_by(2).map(|at| u8::from_str_radix(&written[at..at + 2], 16).ok()).collect()
}

fn number(error: &io::Error) -> i32 {
    error.raw_os_error().unwrap_or(0)
}

fn field(found: io::Result<Vec<u8>>) -> String {
    match found {
        Ok(found) => format!("={}", hex(&found)),
        Err(error) => format!("!{}", number(&error)),
    }
}

fn mark(path: &Path) -> io::Result<Vec<u8>> {
    let mut found = Vec::new();
    fs::File::open(path)?.take(MARK_SIZE).read_to_end(&mut found)?;
    Ok(found)
}

fn seen(path: &Path, read: bool) -> String {
    let absolute = field(std::path::absolute(path).map(|full| units(full.as_os_str())));
    let real = field(fs::canonicalize(path).map(|real| units(real.as_os_str())));
    let (kind, reached) = match fs::metadata(path) {
        Err(error) => (format!("E{}", number(&error)), false),
        Ok(found) if found.is_dir() => ("dir".to_owned(), true),
        Ok(found) if found.is_file() => ("file".to_owned(), true),
        Ok(_) => ("device".to_owned(), false),
    };
    let mark = if kind == "file" && read { field(mark(path)) } else { "-".to_owned() };
    let identity = if reached { identity(path) } else { None };
    let identity = identity.map_or_else(|| "-".to_owned(), |identity| format!("={identity}"));
    format!("{absolute} {real} {kind} {mark} {identity}")
}

fn listed(folder: &Path) -> String {
    let names: io::Result<Vec<String>> =
        fs::read_dir(folder).and_then(|entries| entries.map(|entry| Ok(hex(&units(&entry?.file_name())))).collect());
    match names {
        Ok(names) => format!("={}", names.join(",")),
        Err(error) => format!("!{}", number(&error)),
    }
}

fn answers(asked: &str) -> Result<String, String> {
    let mut answered = String::new();
    for line in asked.lines() {
        let (letter, written) = line.split_once(' ').ok_or_else(|| format!("not a question: {line}"))?;
        let path = PathBuf::from(text(&unhex(written).ok_or_else(|| format!("not a path: {line}"))?));
        answered += &match letter {
            "P" => seen(&path, true),
            "S" => seen(&path, false),
            "L" => listed(&path),
            _ => return Err(format!("not a question: {line}")),
        };
        answered.push('\n');
    }
    Ok(answered)
}

fn main() -> ExitCode {
    let mut args = std::env::args_os().skip(1);
    let (Some(asked), Some(answered)) = (args.next(), args.next()) else {
        eprintln!("usage: mimvox-path-view <asked> <answered>");
        return ExitCode::FAILURE;
    };
    let done = fs::read_to_string(&asked)
        .map_err(|error| error.to_string())
        .and_then(|asked| answers(&asked))
        .and_then(|found| fs::write(&answered, found).map_err(|error| error.to_string()));
    match done {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("{error}");
            ExitCode::FAILURE
        }
    }
}
