use std::ffi::OsStr;
use std::fs::{self, DirEntry, File, Metadata, OpenOptions};
use std::io;
use std::ops::Deref;
use std::path::{Component, Path, PathBuf};
use std::process::Command;

use super::{Refusal, Refused};

/// A path one of the system checks took, or such a folder joined with names: the only way to files, folders and
/// programs.
#[derive(Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct FullPath(PathBuf);

fn names_only(names: &Path) -> bool {
    names.components().all(|c| matches!(c, Component::Normal(_)))
}

impl FullPath {
    pub fn full(path: impl Into<PathBuf>) -> Result<Self, Refused> {
        let path = path.into();
        super::full(&path)?;
        Ok(Self(path))
    }

    /// A path given on a command line or by a tool's caller: a relative one is in the folder the program runs in.
    pub fn given(path: impl AsRef<Path>) -> Result<Self, Refused> {
        let checked = Self::as_written(path.as_ref())?;
        // Once checked, Windows' own folding of `.` and `..` names the same file.
        if cfg!(windows) {
            return Ok(std::path::absolute(&checked.0).map(Self).unwrap_or(checked));
        }
        Ok(checked)
    }

    fn as_written(path: &Path) -> Result<Self, Refused> {
        if path.is_absolute() {
            return Self::full(path);
        }
        let not_full = |e: io::Error| Refused::new(Refusal::NotFull, format!("{}: {e}", path.display()));
        if path.as_os_str().is_empty() {
            return Err(not_full(io::ErrorKind::InvalidInput.into()));
        }
        // Only where it starts is made full: `absolute` would make `Voice.` or `a\..\b` another name before the check.
        let (start, names): (Vec<Component>, Vec<Component>) =
            path.components().partition(|c| matches!(c, Component::Prefix(_) | Component::RootDir));
        let mut full = if start.is_empty() {
            std::env::current_dir()
        } else {
            std::path::absolute(start.iter().collect::<PathBuf>())
        }
        .map_err(not_full)?;
        names.iter().filter(|c| !matches!(c, Component::CurDir)).for_each(|name| full.push(name));
        Self::full(full)
    }

    /// A folder, or nothing yet.
    pub fn folder(path: impl Into<PathBuf>) -> Result<Self, Refused> {
        let path = path.into();
        super::folder(&path)?;
        Ok(Self(path))
    }

    pub fn input_file(path: impl Into<PathBuf>) -> Result<Self, Refused> {
        let path = path.into();
        super::input_file(&path)?;
        Ok(Self(path))
    }

    pub fn save_file(path: impl Into<PathBuf>) -> Result<Self, Refused> {
        let path = path.into();
        super::save_file(&path)?;
        Ok(Self(path))
    }

    /// Names written in Mimvox's own code, such as `"voices"` or `"logs/engine.log"`.
    pub fn join(&self, names: &'static str) -> Self {
        debug_assert!(names_only(Path::new(names)), "{names}");
        let mut path = self.0.clone();
        // One name at a time: a `\\?\` path takes `/` as part of a name.
        names.split('/').for_each(|name| path.push(name));
        Self(path)
    }

    /// One name from elsewhere (a person, the engine, the system); anything but one plain name is refused, as is a
    /// name the system would read as another.
    pub fn child(&self, name: impl AsRef<OsStr>) -> Result<Self, Refused> {
        let name = Path::new(name.as_ref());
        let mut parts = name.components();
        if !matches!((parts.next(), parts.next()), (Some(Component::Normal(_)), None)) {
            return Err(Refused::new(Refusal::Changed, format!("{} is not one name", name.display())));
        }
        Self::full(self.0.join(name))
    }

    /// A path written in a file in this folder: a full one as it is, a relative one name by name under this folder.
    pub fn resolve(&self, given: impl AsRef<Path>) -> Result<Self, Refused> {
        let given = given.as_ref();
        if given.is_absolute() {
            Self::full(given)
        } else {
            given.iter().try_fold(self.clone(), |dir, name| dir.child(name))
        }
    }

    pub fn with_file_name(&self, name: impl AsRef<OsStr>) -> Result<Self, Refused> {
        let parent = self.parent().ok_or_else(|| Refused::new(Refusal::NotFull, format!("{} has no folder", self)))?;
        parent.child(name)
    }

    /// An extension written in Mimvox's own code.
    pub fn with_extension(&self, ext: &'static str) -> Self {
        debug_assert!(Path::new(ext).components().count() <= 1 && names_only(Path::new(ext)), "{ext}");
        Self(self.0.with_extension(ext))
    }

    pub fn parent(&self) -> Option<Self> {
        self.0.parent().filter(|p| !p.as_os_str().is_empty()).map(|p| Self(p.to_path_buf()))
    }

    pub fn as_path(&self) -> &Path {
        &self.0
    }

    /// The form another program reads as the same file (see [`super::plain`]).
    pub fn plain(&self) -> Result<PathBuf, Refused> {
        super::plain(&self.0)
    }

    /// The program at this path.
    pub fn command(&self) -> Result<Command, Refused> {
        let mut cmd = Command::new(self.plain()?);
        drop_missing_certificates(&mut cmd, std::env::var_os("SSL_CERT_FILE").as_deref());
        Ok(cmd)
    }

    pub fn exists(&self) -> bool {
        self.0.exists()
    }

    pub fn is_file(&self) -> bool {
        self.0.is_file()
    }

    pub fn is_dir(&self) -> bool {
        self.0.is_dir()
    }

    pub fn metadata(&self) -> io::Result<Metadata> {
        fs::metadata(&self.0)
    }

    pub fn symlink_metadata(&self) -> io::Result<Metadata> {
        fs::symlink_metadata(&self.0)
    }

    /// What the system names it after following every link, in the plain form where that names the same file.
    pub fn canonicalize(&self) -> io::Result<Self> {
        dunce::canonicalize(&self.0).map(Self)
    }

    pub fn read_link(&self) -> io::Result<PathBuf> {
        fs::read_link(&self.0)
    }

    pub fn read(&self) -> io::Result<Vec<u8>> {
        fs::read(&self.0)
    }

    pub fn read_to_string(&self) -> io::Result<String> {
        fs::read_to_string(&self.0)
    }

    pub fn write(&self, contents: impl AsRef<[u8]>) -> io::Result<()> {
        fs::write(&self.0, contents)
    }

    pub fn create_dir_all(&self) -> io::Result<()> {
        fs::create_dir_all(&self.0)
    }

    pub fn create_dir_with(&self, builder: &fs::DirBuilder) -> io::Result<()> {
        builder.create(&self.0)
    }

    pub fn remove_file(&self) -> io::Result<()> {
        fs::remove_file(&self.0)
    }

    pub fn remove_dir(&self) -> io::Result<()> {
        fs::remove_dir(&self.0)
    }

    pub fn remove_dir_all(&self) -> io::Result<()> {
        fs::remove_dir_all(&self.0)
    }

    pub fn rename(&self, to: &FullPath) -> io::Result<()> {
        fs::rename(&self.0, &to.0)
    }

    pub fn copy(&self, to: &FullPath) -> io::Result<u64> {
        fs::copy(&self.0, &to.0)
    }

    /// Written beside this file, then put in its place: a write the system stops leaves the file as it was.
    pub fn write_whole(&self, contents: impl AsRef<[u8]>) -> io::Result<()> {
        let part = self.part()?;
        part.write(contents).and_then(|()| part.rename(self)).inspect_err(|_| {
            let _ = part.remove_file();
        })
    }

    /// [`Self::copy`] the way [`Self::write_whole`] writes.
    pub fn copy_whole(&self, to: &FullPath) -> io::Result<u64> {
        let part = to.part()?;
        self.copy(&part).and_then(|n| part.rename(to).map(|()| n)).inspect_err(|_| {
            let _ = part.remove_file();
        })
    }

    fn part(&self) -> io::Result<Self> {
        let mut name = self.file_name().unwrap_or_default().to_owned();
        name.push(".part");
        Ok(self.with_file_name(name)?)
    }

    /// The entries the system lists; one it cannot read is left out.
    pub fn read_dir(&self) -> io::Result<impl Iterator<Item = (FullPath, DirEntry)> + use<>> {
        let dir = self.0.clone();
        Ok(fs::read_dir(&self.0)?.flatten().map(move |entry| (Self(dir.join(entry.file_name())), entry)))
    }

    pub fn open(&self) -> io::Result<File> {
        File::open(&self.0)
    }

    pub fn create(&self) -> io::Result<File> {
        File::create(&self.0)
    }

    pub fn open_with(&self, options: &OpenOptions) -> io::Result<File> {
        options.open(&self.0)
    }

    #[cfg(unix)]
    pub fn symlink_to(&self, target: &Path) -> io::Result<()> {
        std::os::unix::fs::symlink(target, &self.0)
    }
}

impl Deref for FullPath {
    type Target = Path;

    fn deref(&self) -> &Path {
        &self.0
    }
}

impl AsRef<Path> for FullPath {
    fn as_ref(&self) -> &Path {
        &self.0
    }
}

impl AsRef<OsStr> for FullPath {
    fn as_ref(&self) -> &OsStr {
        self.0.as_os_str()
    }
}

impl std::fmt::Display for FullPath {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        self.0.display().fmt(f)
    }
}

impl serde::Serialize for FullPath {
    fn serialize<S: serde::Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        self.0.serialize(serializer)
    }
}

impl From<Refused> for io::Error {
    fn from(refused: Refused) -> Self {
        let kind = match refused.refusal {
            Refusal::Missing => io::ErrorKind::NotFound,
            Refusal::Denied => io::ErrorKind::PermissionDenied,
            Refusal::TooLong => io::ErrorKind::InvalidFilename,
            Refusal::NotFolder => io::ErrorKind::NotADirectory,
            _ => io::ErrorKind::InvalidInput,
        };
        io::Error::new(kind, refused)
    }
}

/// cargo-packager-updater points both variables at Debian's paths for the whole process, also on systems without that
/// file, where every download in a child then fails; without them the child finds the certificates by itself.
fn drop_missing_certificates(cmd: &mut Command, file: Option<&OsStr>) {
    if file.is_some_and(|f| !Path::new(f).is_file()) {
        cmd.env_remove("SSL_CERT_FILE").env_remove("SSL_CERT_DIR");
    }
}

/// A program the system finds by its name.
pub fn program(name: &'static str) -> Command {
    Command::new(name)
}

/// What a program is handed as a path and the folder it runs in: always the form it reads as the same file.
pub trait PathArgs {
    fn path_arg(&mut self, path: &FullPath) -> Result<&mut Self, Refused>;
    fn run_in(&mut self, folder: &FullPath) -> Result<&mut Self, Refused>;
}

impl PathArgs for Command {
    fn path_arg(&mut self, path: &FullPath) -> Result<&mut Self, Refused> {
        Ok(self.arg(path.plain()?))
    }

    fn run_in(&mut self, folder: &FullPath) -> Result<&mut Self, Refused> {
        Ok(self.current_dir(folder.plain()?))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_child_is_not_told_of_certificates_that_are_missing() {
        let dir = scratch("certificates");
        let bundle = dir.join("bundle.pem");
        bundle.write(b"").unwrap();
        let dropped = |file: Option<&OsStr>| {
            let mut cmd = Command::new("child");
            drop_missing_certificates(&mut cmd, file);
            cmd.get_envs().filter(|(_, value)| value.is_none()).count()
        };
        assert_eq!(dropped(None), 0);
        assert_eq!(dropped(Some(bundle.as_path().as_os_str())), 0);
        assert_eq!(dropped(Some(dir.join("gone.pem").as_path().as_os_str())), 2);
        let _ = dir.remove_dir_all();
    }

    #[test]
    fn a_name_from_elsewhere_stays_in_its_folder() {
        let dir = FullPath::full(std::env::temp_dir()).unwrap();
        assert_eq!(dir.child("take 1.wav").unwrap().as_path(), std::env::temp_dir().join("take 1.wav"));
        let outside = std::env::temp_dir().join("x").display().to_string();
        for name in ["..", ".", "", "a/b", "../b", outside.as_str()] {
            assert!(dir.child(name).is_err(), "{name}");
        }
        assert!(dir.join("voices").with_file_name("..").is_err());
        assert_eq!(dir.join("a.json").with_extension("json.tmp").as_path(), std::env::temp_dir().join("a.json.tmp"));
    }

    #[test]
    fn a_given_path_is_checked_as_it_is_written() {
        let here = std::env::current_dir().unwrap();
        assert_eq!(FullPath::given("take.wav").unwrap().as_path(), here.join("take.wav"));
        assert_eq!(FullPath::given(Path::new(".").join("take.wav")).unwrap().as_path(), here.join("take.wav"));
        assert_eq!(FullPath::given(".").unwrap().as_path(), here);
        assert!(FullPath::given("").is_err());
        #[cfg(windows)]
        {
            let dir = std::env::temp_dir();
            assert_eq!(FullPath::given(dir.join("take.wav")).unwrap().as_path(), dir.join("take.wav"));
            assert_eq!(FullPath::given(dir.join(r"a\..\b")).unwrap().as_path(), dir.join("b"));
            for name in ["Voice.", "Voice ", "nul", r"a\..\Voice."] {
                assert!(FullPath::given(dir.join(name)).is_err(), "{name}");
                assert!(FullPath::given(name).is_err(), "{name}");
                assert!(FullPath::given(format!(r".\{name}")).is_err(), "{name}");
            }
        }
    }

    fn scratch(name: &str) -> FullPath {
        let dir = FullPath::full(std::env::temp_dir())
            .and_then(|tmp| tmp.child(format!("mimvox-whole-{name}-{}", std::process::id())))
            .unwrap();
        let _ = dir.remove_dir_all();
        dir.create_dir_all().unwrap();
        dir
    }

    fn names(dir: &FullPath) -> Vec<String> {
        let mut names: Vec<String> =
            dir.read_dir().unwrap().map(|(_, e)| e.file_name().to_string_lossy().into_owned()).collect();
        names.sort();
        names
    }

    #[test]
    fn a_whole_write_puts_the_new_file_in_place_or_leaves_the_old_one() {
        let dir = scratch("write");
        let (take, export) = (dir.join("take.wav"), dir.join("export.wav"));
        export.write_whole(b"new").unwrap();
        take.write(b"take").unwrap();
        assert_eq!(take.copy_whole(&export).unwrap(), 4);
        assert_eq!(export.read().unwrap(), b"take");
        assert!(dir.join("gone.wav").copy_whole(&export).is_err());
        assert!(dir.join("no folder/a.wav").write_whole(b"x").is_err());
        assert_eq!(export.read().unwrap(), b"take");
        assert_eq!(names(&dir), ["export.wav", "take.wav"]);
        let _ = dir.remove_dir_all();
    }

    // A file size limit stops a write half way the way a full disk does, without filling one.
    #[cfg(target_os = "linux")]
    #[test]
    fn a_full_disk_leaves_the_file_as_it_was() {
        let Some(given) = std::env::var_os("MIMVOX_FULL_DISK") else {
            let dir = scratch("full");
            dir.join("take.wav").write(vec![7u8; 64 * 1024]).unwrap();
            dir.join("export.wav").write(b"old").unwrap();
            let mut child = Command::new(std::env::current_exe().unwrap());
            child.args(["path::full::tests::a_full_disk_leaves_the_file_as_it_was", "--exact"]);
            child.env("MIMVOX_FULL_DISK", &dir);
            // SAFETY: only async-signal-safe calls run between fork and exec.
            unsafe {
                std::os::unix::process::CommandExt::pre_exec(&mut child, || {
                    libc::signal(libc::SIGXFSZ, libc::SIG_IGN);
                    let limit = libc::rlimit { rlim_cur: 4096, rlim_max: 4096 };
                    if libc::setrlimit(libc::RLIMIT_FSIZE, &limit) == 0 {
                        Ok(())
                    } else {
                        Err(io::Error::last_os_error())
                    }
                });
            }
            let out = child.output().unwrap();
            let said = String::from_utf8_lossy(&out.stdout);
            assert!(
                out.status.success() && said.contains("1 passed"),
                "{said}{}",
                String::from_utf8_lossy(&out.stderr)
            );
            let _ = dir.remove_dir_all();
            return;
        };
        let dir = FullPath::full(given).unwrap();
        let (take, export) = (dir.join("take.wav"), dir.join("export.wav"));
        let e = take.copy_whole(&export).unwrap_err();
        assert_eq!(e.raw_os_error(), Some(libc::EFBIG), "{e}");
        assert!(export.write_whole(take.read().unwrap()).is_err());
        assert!(take.copy_whole(&dir.join("new.wav")).is_err());
        assert_eq!(export.read().unwrap(), b"old");
        assert_eq!(names(&dir), ["export.wav", "take.wav"]);
    }

    #[cfg(windows)]
    #[test]
    fn a_file_another_program_holds_stays_as_it_was() {
        use std::os::windows::fs::OpenOptionsExt;
        let dir = scratch("held");
        let (take, export) = (dir.join("take.wav"), dir.join("export.wav"));
        take.write(b"take").unwrap();
        export.write(b"old").unwrap();
        let held = export.open_with(OpenOptions::new().read(true).share_mode(0)).unwrap();
        assert!(take.copy_whole(&export).is_err());
        assert!(export.write_whole(b"new").is_err());
        assert!(export.remove_file().is_err());
        drop(held);
        assert_eq!(export.read().unwrap(), b"old");
        assert_eq!(names(&dir), ["export.wav", "take.wav"]);
        assert_eq!(take.copy_whole(&export).unwrap(), 4);
        let _ = dir.remove_dir_all();
    }
}
