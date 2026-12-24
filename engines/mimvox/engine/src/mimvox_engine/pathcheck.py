"""Asks the operating system whether a path can be used before Mimvox uses it. Standard library only: setup.py loads
this file by its path."""

from __future__ import annotations

import contextlib
import errno
import functools
import os
import re
import shutil
import stat
from collections.abc import Callable, Iterable
from pathlib import Path, PureWindowsPath
from typing import Any

WINDOWS = os.name == "nt"
# macOS names the container of every process in the App Store sandbox.
SANDBOXED = bool(os.environ.get("APP_SANDBOX_CONTAINER_ID"))

MISSING = "path.missing"
NOT_A_FILE = "path.not_a_file"
NO_FOLDER = "path.no_folder"
NOT_A_FOLDER = "path.not_a_folder"
RENAMED = "path.renamed"
TOO_LONG = "path.too_long"
DENIED = "path.denied"
LISTED = "path.listed"

FILE, FOLDER, DEVICE = "file", "folder", "device"
DEVICES = "\\\\.\\"
# With long paths off, other programs fail on a path of this many units or more (tools/paths/recorded).
MAX_PATH = 260


class Refused(Exception):
    """``key`` is stable (and the locale key of its sentence, except :data:`MISSING`); the text is for the log."""

    def __init__(self, key: str, path: Path, why: object = "") -> None:
        super().__init__(f"{key}: {path}" + (f" ({why})" if why else ""))
        self.key = key
        self.path = path


def said(key: str, t: Callable[..., str]) -> str:
    """The sentence for ``key`` through the caller's ``t``; :data:`MISSING` has none, each caller says what is gone."""
    return {
        NOT_A_FILE: t("path.not_a_file"),
        NO_FOLDER: t("path.no_folder"),
        NOT_A_FOLDER: t("path.not_a_folder"),
        RENAMED: t("path.renamed"),
        TOO_LONG: t("path.too_long"),
        DENIED: t("path.denied_sandbox") if SANDBOXED else t("path.denied"),
        LISTED: t("path.listed", char=os.pathsep),
    }[key]


def existing_file(path: Path | str) -> Path:
    """A file that is there and that the system opens as a file on a disk: not a folder, a device or a pipe."""
    path = Path(path)
    kind = _system().kind(path, MISSING)
    if kind != FILE:
        raise Refused(NOT_A_FILE, path, kind)
    _system().readable(path)
    return path.absolute()


def existing_folder(path: Path | str) -> Path:
    path = Path(path)
    if _system().kind(path, MISSING) != FOLDER:
        raise Refused(NOT_A_FOLDER, path)
    return path.absolute()


def new_file(path: Path | str) -> Path:
    """A file to write: its folder is there, and the system creates it by exactly this name, or it is a file already."""
    path = Path(path)
    _system().new_file(path)
    return path.absolute()


def usable_folder(path: Path | str) -> Path:
    """A folder that is there, or that the system makes by exactly these names; what this made is removed again, and
    may be made again."""
    path = Path(path)
    system = _system()
    system.kept(path)
    missing: list[Path] = []
    there = path
    while True:
        try:
            kind = system.kind(there, MISSING)
            break
        except Refused as refused:
            if refused.key != MISSING or there.parent == there:
                raise
            missing.append(there)
            there = there.parent
    if kind != FOLDER:
        raise Refused(NOT_A_FOLDER, there, kind)
    made: list[Path] = []
    try:
        for folder in reversed(missing):
            try:
                folder.mkdir()
            except FileExistsError:
                continue
            except OSError as error:
                # Its parent is there: on Windows a path that is not found is then one past the limit.
                raise Refused(system.key(error, TOO_LONG if WINDOWS else NOT_A_FOLDER, folder), folder, error) from None
            made.append(folder)
        if system.kind(path, NOT_A_FOLDER) != FOLDER:
            raise Refused(NOT_A_FOLDER, path)
    finally:
        for folder in reversed(made):
            with contextlib.suppress(OSError):
                folder.rmdir()
    return path.absolute()


def program(name: str | Path) -> Path | None:
    """The program ``name`` as the system finds it on PATH, or at ``name`` when it has a folder; None without one."""
    found = shutil.which(name)
    if found is None:
        return None
    try:
        return existing_file(found)
    except Refused:
        return None


def plain(path: Path | str) -> str:
    r"""``path`` as another program reads it: never the ``\\?\`` form. Refused when the system would read that text as
    another file, or past the length other programs take."""
    return _system().plain(Path(path))


def long(path: Path | str) -> str:
    r"""``path`` for Python's own file calls, on Windows in the ``\\?\`` form, which works past 260 units."""
    return _system().long(Path(path))


def full(path: Path | str) -> Path:
    """``path`` in full as the system completes it: on Windows by GetFullPathNameW, which keeps a mapped drive and
    follows no link; elsewhere with every link followed."""
    return _system().complete(Path(path))


def uri(path: Path | str) -> str:
    """The ``file:`` URI of ``path``, encoded from the form other programs read."""
    return Path(plain(Path(path).absolute())).as_uri()


def remove_tree(folder: Path | str, *, ignore_errors: bool = False, onexc: Callable[..., Any] | None = None) -> None:
    """Removes ``folder`` with all in it, on Windows also past 260 units."""
    try:
        target = long(folder)
    except OSError:
        if ignore_errors:
            return
        raise
    shutil.rmtree(target, ignore_errors=ignore_errors, onexc=onexc)


def env_list(folders: Iterable[Path | str], existing: str | None) -> str:
    """``folders`` first on a list such as PATH, then ``existing`` exactly as it was."""
    entries = []
    for folder in folders:
        text = plain(folder)
        if os.pathsep in text:
            raise Refused(LISTED, Path(folder))
        entries.append(text)
    return os.pathsep.join([*entries, *([existing] if existing else [])])


def listable(folder: Path) -> None:
    """A folder whose programs and libraries can be put on PATH and the lists like it."""
    if os.pathsep in str(folder):
        raise Refused(LISTED, folder)


def same(first: Path | str, second: Path | str) -> bool:
    """The one file or folder by the system's identity; by the full paths while one of them is not there."""
    try:
        return _identity(Path(first)) == _identity(Path(second))
    except OSError:
        return os.path.normcase(Path(first).absolute()) == os.path.normcase(Path(second).absolute())


def within(path: Path | str, folder: Path | str) -> bool:
    """``path`` is ``folder`` or lies in it, asked of the system folder by folder, with every link followed."""
    try:
        root = _identity(Path(folder))
    except OSError:
        return False
    there = Path(os.path.realpath(path))
    for step in (there, *there.parents):
        with contextlib.suppress(OSError):
            if _identity(step) == root:
                return True
    return False


def _identity(path: Path) -> tuple[object, ...]:
    found = path.stat()
    # Some shares give every file the number 0: there the final path is all the system says.
    if not found.st_ino:
        return ("path", os.path.normcase(os.path.realpath(path)))
    return (found.st_dev, found.st_ino)


class _Posix:
    @staticmethod
    def key(error: OSError, missing: str, _path: Path | None = None) -> str:
        if error.errno in (errno.ENOENT, errno.ENOTDIR):
            return missing
        if error.errno == errno.ENAMETOOLONG:
            return TOO_LONG
        # A file system that cannot hold the name, such as FAT or exFAT.
        if error.errno in (errno.EINVAL, errno.EILSEQ):
            return RENAMED
        return DENIED

    def kind(self, path: Path, missing: str) -> str:
        try:
            mode = path.stat().st_mode
        except OSError as error:
            raise Refused(self.key(error, missing), path, error) from None
        return FOLDER if stat.S_ISDIR(mode) else FILE if stat.S_ISREG(mode) else DEVICE

    def readable(self, path: Path) -> None:
        try:
            handle = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY)
        except OSError as error:
            raise Refused(self.key(error, MISSING), path, error) from None
        try:
            mode = os.fstat(handle).st_mode
        finally:
            os.close(handle)
        if not stat.S_ISREG(mode):
            raise Refused(NOT_A_FILE, path)

    def kept(self, path: Path) -> None:
        pass

    @staticmethod
    def plain(path: Path) -> str:
        return str(path)

    @staticmethod
    def long(path: Path) -> str:
        return str(path)

    @staticmethod
    def complete(path: Path) -> Path:
        return Path(os.path.realpath(path))

    def new_file(self, path: Path) -> None:
        if self.kind(path.parent, NO_FOLDER) != FOLDER:
            raise Refused(NO_FOLDER, path.parent)
        try:
            handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOCTTY, 0o600)
        except FileExistsError:
            kind = self.kind(path, NO_FOLDER)
            if kind != FILE:
                raise Refused(NOT_A_FILE, path, kind) from None
            return
        except OSError as error:
            raise Refused(self.key(error, NO_FOLDER), path, error) from None
        os.close(handle)
        path.unlink(missing_ok=True)


class _Windows:
    READ, DELETE, SHARE_ALL = 0x80000000, 0x00010000, 7
    CREATE_NEW, OPEN_EXISTING = 1, 3
    NORMAL, FOLDER_BIT = 0x80, 0x10
    # FILE_FLAG_BACKUP_SEMANTICS opens a folder too; FILE_FLAG_DELETE_ON_CLOSE removes the test file with its handle.
    ANY_KIND, GONE_ON_CLOSE = 0x02000000, 0x04000000
    ON_DISK = 1
    NOT_FOUND, PATH_NOT_FOUND, FILE_EXISTS, BAD_NAME, ALREADY_EXISTS, TOO_LONG_NAME = 2, 3, 80, 123, 183, 206

    def __init__(self) -> None:
        import ctypes
        from ctypes import wintypes as w

        self.ctypes, self.types = ctypes, w
        k = self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.restype = w.HANDLE
        k.CreateFileW.argtypes = (w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE)
        k.GetFileType.restype = w.DWORD
        k.GetFileType.argtypes = (w.HANDLE,)
        k.GetFileInformationByHandle.argtypes = (w.HANDLE, w.LPVOID)
        k.CloseHandle.argtypes = (w.HANDLE,)
        k.GetFullPathNameW.restype = w.DWORD
        k.GetFullPathNameW.argtypes = (w.LPCWSTR, w.DWORD, w.LPWSTR, w.LPVOID)
        k.FindFirstFileW.restype = w.HANDLE
        k.FindFirstFileW.argtypes = (w.LPCWSTR, ctypes.POINTER(w.WIN32_FIND_DATAW))
        k.FindClose.argtypes = (w.HANDLE,)
        self.no_handle = ctypes.c_void_p(-1).value

    def _failure(self) -> OSError:
        return self.ctypes.WinError(self.ctypes.get_last_error())

    def _open(self, text: str, access: int, how: int, flags: int) -> Any:
        if "\0" in text:
            raise OSError(errno.EINVAL, "a zero character", text, self.BAD_NAME)
        handle = self.k.CreateFileW(text, access, self.SHARE_ALL, None, how, flags, None)
        if handle == self.no_handle or handle is None:
            raise self._failure()
        return handle

    def _kind_of(self, handle: Any) -> str:
        facts = (self.types.DWORD * 13)()
        if self.k.GetFileType(handle) != self.ON_DISK or not self.k.GetFileInformationByHandle(handle, facts):
            return DEVICE
        return FOLDER if facts[0] & self.FOLDER_BIT else FILE

    def full(self, text: str) -> str:
        size = 512
        while True:
            found = self.ctypes.create_unicode_buffer(size)
            length = self.k.GetFullPathNameW(text, size, found, None)
            if not length:
                raise self._failure()
            if length < size:
                return found[:length]
            size = length + 1

    @staticmethod
    def exact(full: str) -> str:
        r"""``full`` in the ``\\?\`` form, which the system takes as written and without the length limit."""
        if full.startswith("\\\\?\\"):
            return full
        if full.startswith(DEVICES):
            return "\\\\?\\" + full[4:]
        return "\\\\?\\UNC\\" + full[2:] if full.startswith("\\\\") else "\\\\?\\" + full

    def _opens(self, text: str) -> bool:
        try:
            self.k.CloseHandle(self._open(text, 0, self.OPEN_EXISTING, self.ANY_KIND))
        except OSError:
            return False
        return True

    def _there_in_full(self, path: Path) -> bool:
        try:
            full = self.full(str(path))
        except OSError:
            return False
        return self._opens(self.exact(full))

    def key(self, error: OSError, missing: str, path: Path | None = None) -> str:
        code = getattr(error, "winerror", None)
        if code == self.TOO_LONG_NAME:
            return TOO_LONG
        # A name over 255 units is "not found" on Windows 11 and "invalid" on Server 2025; no file system holds one.
        if code in (self.NOT_FOUND, self.PATH_NOT_FOUND, self.BAD_NAME) and path is not None and _overlong(path):
            return TOO_LONG
        if code in (self.NOT_FOUND, self.PATH_NOT_FOUND):
            # With long paths off a path of 260 units or more is not found by its plain text.
            return TOO_LONG if path is not None and self._there_in_full(path) else missing
        if code == self.BAD_NAME:
            return RENAMED
        if isinstance(error, FileNotFoundError):
            return missing
        return DENIED

    def kind(self, path: Path, missing: str) -> str:
        try:
            handle = self._open(str(path), 0, self.OPEN_EXISTING, self.ANY_KIND)
        except OSError as error:
            raise Refused(self.key(error, missing, path), path, error) from None
        try:
            return self._kind_of(handle)
        finally:
            self.k.CloseHandle(handle)

    def readable(self, path: Path) -> None:
        try:
            self.k.CloseHandle(self._open(str(path), self.READ, self.OPEN_EXISTING, 0))
        except OSError as error:
            raise Refused(self.key(error, MISSING, path), path, error) from None

    def kept(self, path: Path) -> None:
        """GetFullPathNameW leaves every name as it is: no last dot or space dropped, no device of that name."""
        text = str(path)
        try:
            full = self.full(text)
        except OSError as error:
            raise Refused(RENAMED, path, error) from None
        given, made = _names(text), _names(full)
        # Where `..` is taken out, only the last name can be compared; the first is the drive or the server.
        kept = given[-1:] == made[-1:] if ".." in given else len(given) == len(made) and given[1:] == made[1:]
        if not kept or (full.startswith(DEVICES) and not text.startswith(DEVICES)):
            raise Refused(RENAMED, path, full)
        # GetFullPathNameW keeps a colon, which then names a stream: `a:b` creates the file `a` (tools/paths/recorded).
        if any(":" in name for name in PureWindowsPath(text).parts[1:]):
            raise Refused(RENAMED, path, "a stream")

    def long_paths(self) -> bool:
        ntdll = self.ctypes.WinDLL("ntdll")
        ntdll.RtlAreLongPathsEnabled.restype = self.ctypes.c_ubyte
        return bool(ntdll.RtlAreLongPathsEnabled())

    def plain(self, path: Path) -> str:
        text = str(path)
        if text.startswith("\\\\?\\UNC\\"):
            text = "\\\\" + text[8:]
        elif text.startswith("\\\\?\\"):
            text = text[4:]
            if not re.match(r"[A-Za-z]:\\", text):
                raise Refused(RENAMED, path, "a volume path has no plain form")
        self.kept(Path(text).absolute())
        if len(self.full(text)) >= MAX_PATH and not self.long_paths():
            raise Refused(TOO_LONG, path, "long paths are off")
        return text

    def long(self, path: Path) -> str:
        return self.exact(self.full(str(path)))

    def complete(self, path: Path) -> Path:
        return Path(self.full(_unprefixed(str(path))))

    def _listed(self, full: str) -> str | None:
        found = self.types.WIN32_FIND_DATAW()
        handle = self.k.FindFirstFileW(self.exact(full), self.ctypes.byref(found))
        if handle == self.no_handle or handle is None:
            return None
        self.k.FindClose(handle)
        return found.cFileName

    def new_file(self, path: Path) -> None:
        self.kept(path)
        full = self.full(str(path))
        folder = Path(str(PureWindowsPath(full).parent))
        if self.kind(folder, NO_FOLDER) != FOLDER:
            raise Refused(NO_FOLDER, folder)
        try:
            handle = self._open(str(path), self.DELETE, self.CREATE_NEW, self.NORMAL | self.GONE_ON_CLOSE)
        except OSError as error:
            exists = getattr(error, "winerror", None) in (self.FILE_EXISTS, self.ALREADY_EXISTS)
            # CREATE_NEW over a folder answers "access denied", not "exists".
            if not exists and not self._opens(str(path)):
                # The folder is there, so a path that is not found is one past the limit.
                raise Refused(self.key(error, TOO_LONG, path), path, error) from None
            kind = self.kind(path, NO_FOLDER)
            if kind != FILE:
                raise Refused(NOT_A_FILE if kind == FOLDER else RENAMED, path, kind) from None
            return
        try:
            kind = self._kind_of(handle)
            listed = self._listed(full) if kind == FILE else None
        finally:
            self.k.CloseHandle(handle)
        if listed != PureWindowsPath(full).name:
            raise Refused(RENAMED, path, listed or kind)


def _overlong(path: Path) -> bool:
    return any(len(name.encode("utf-16-le")) > 510 for name in PureWindowsPath(str(path)).parts[1:])


def _unprefixed(text: str) -> str:
    r"""``text`` without the ``\\?\`` that only Windows' own calls read."""
    if text.startswith("\\\\?\\UNC\\"):
        return "\\\\" + text[8:]
    return text.removeprefix("\\\\?\\")


def _names(text: str) -> list[str]:
    return [name for name in re.split(r"[\\/]", text) if name not in ("", ".")]


@functools.cache
def _system() -> Any:
    return _Windows() if WINDOWS else _Posix()
