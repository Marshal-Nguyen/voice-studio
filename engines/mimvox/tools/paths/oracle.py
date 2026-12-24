r"""What this computer does with file names and paths, asked of the system itself.

    python oracle.py --out result.json

Needs Python 3.10 or newer and nothing else, and asks nothing. Its files are made in a new folder under the temporary
folder (``--dir`` names another place) and removed again. SIGINT, SIGTERM, SIGHUP and SIGBREAK are noted and obeyed at
the next question, with the folder removed; one that comes after the last question changes nothing. While Python is
still starting, a signal ends the script as it ends any other: nothing is made, no file is written, and the script dies
by that signal (SIGINT, while Python imports its own modules, can also print Python's KeyboardInterrupt lines and come
out as exit code 1). An end that cannot be caught leaves the folder, and the next run says so.

Exit code 0: every claim held. 1: one did not, or a folder that no running oracle holds is still there. 2: the run
failed or was stopped, and the file says why. 3: every claim held, and nothing is recorded for this system or this
Python (``--recorded``). 4: every claim held, but something could not be measured here, so the run is partial.
"""

from __future__ import annotations

import argparse
import contextlib
import errno
import json
import os
import platform
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterator

WINDOWS = os.name == "nt"
MAC = sys.platform == "darwin"
SEP = "\\" if WINDOWS else "/"
EVERYWHERE, ON_WINDOWS, ON_POSIX = "", "windows", "posix"
MARK_SIZE = 200
PREFIX, GATE = "mimvox-path-oracle-", "mimvox-path-oracle.gate"
REACHED = ("file", "dir")
VERBATIM, DEVICES, NT_FORM = "\\\\?\\", "\\\\.\\", "\\??\\"
# MAX_PATH is 260 units with the closing zero.
LIMIT = 259
# More than PATH_MAX on Linux (4096) and macOS (1024), and than MAX_PATH.
TIMES_PAST_LIMIT = 600
NOT_MEASURED = "not measured"
# ERROR_ACCESS_DENIED and ERROR_SHARING_VIOLATION.
DENIED = ("E5", "E32")
# What a record holds where the answer is that of a port or of the console: one computer has a COM1 and the next has
# not, and a process has a console or not. The result file has what this computer gave.
LOCAL = "of this computer"
# CreateDirectoryW keeps room for an 8.3 name: MAX_PATH less 12, with the closing zero.
FOLDER_LIMIT = 247
VIEW_SECONDS = 300
GATE_SECONDS = 10
# Every open of the pipe takes one, and a text is opened by the system, Python and Rust some twenty times.
PIPE_INSTANCES = 300
SECTIONS = ("names", "paths", "lengths", "shapes", "aliases")
HALF_PAIR, NOT_UTF8 = chr(0xD800), chr(0xDCFF)
LONE = re.compile(f"[{HALF_PAIR}-{chr(0xDFFF)}]")

NAMES: tuple[tuple[str, str, str], ...] = (
    ("plain", "voice.wav", EVERYWHERE),
    ("word", "Voice", EVERYWHERE),
    ("space-inside", "My Voice.wav", EVERYWHERE),
    ("space-first", " voice", EVERYWHERE),
    ("space-last", "Voice ", EVERYWHERE),
    ("dot-last", "Voice.", EVERYWHERE),
    ("dots-last", "Voice..", EVERYWHERE),
    ("dot-space-last", "Voice. ", EVERYWHERE),
    ("space-dot-last", "Voice .", EVERYWHERE),
    ("dot-first", ".voice", EVERYWHERE),
    ("only-space", " ", EVERYWHERE),
    ("only-dots", "...", EVERYWHERE),
    ("con", "CON", EVERYWHERE),
    ("prn", "PRN", EVERYWHERE),
    ("aux", "aux", EVERYWHERE),
    ("nul", "nul", EVERYWHERE),
    ("nul-dot", "nul.", EVERYWHERE),
    ("com1", "COM1", EVERYWHERE),
    ("com0", "COM0", EVERYWHERE),
    ("lpt1", "LPT1", EVERYWHERE),
    ("com-superscript", "COM\u00b9", EVERYWHERE),
    ("conin", "conin$", EVERYWHERE),
    ("conout", "CONOUT$", EVERYWHERE),
    ("aux-wav", "aux.wav", EVERYWHERE),
    ("nul-txt", "nul.txt", EVERYWHERE),
    ("com1-txt", "COM1.txt", EVERYWHERE),
    ("con-air", "Con.Air.1997.mkv", EVERYWHERE),
    ("aux-space", "aux .notes", EVERYWHERE),
    ("prn-two", "prn.tar.gz", EVERYWHERE),
    ("con-dot", "CON.", EVERYWHERE),
    ("con-wide", "\uff23\uff2f\uff2e", EVERYWHERE),
    ("less", "a<b", EVERYWHERE),
    ("greater", "a>b", EVERYWHERE),
    ("colon", "a:b", EVERYWHERE),
    ("quote", 'a"b', EVERYWHERE),
    ("bar", "a|b", EVERYWHERE),
    ("question", "a?b", EVERYWHERE),
    ("star", "a*b", EVERYWHERE),
    ("backslash", "a\\b", ON_POSIX),
    ("control", "a\x01b", EVERYWHERE),
    ("tab", "a\tb", EVERYWHERE),
    ("line", "a\nb", EVERYWHERE),
    ("delete", "a\x7fb", EVERYWHERE),
    ("next-line", "a\u0085b", EVERYWHERE),
    ("right-to-left", "a\u202eb", EVERYWHERE),
    ("isolate", "a\u2066b", EVERYWHERE),
    ("zero-width", "a\u200bb", EVERYWHERE),
    ("zero", "a\x00b", EVERYWHERE),
    ("semicolon", "a;b", EVERYWHERE),
    ("share", "smb-share:server=nas,share=voices", EVERYWHERE),
    ("percent", "%PATH%", EVERYWHERE),
    ("caret", "a^b&c", EVERYWHERE),
    ("dollar", "$HOME", EVERYWHERE),
    ("backtick", "`x`", EVERYWHERE),
    ("apostrophe", "it's", EVERYWHERE),
    ("tilde", "~", EVERYWHERE),
    ("tilde-user", "~user", EVERYWHERE),
    ("dash", "-rf", EVERYWHERE),
    ("hash", "#a", EVERYWHERE),
    ("brackets", "[x]{y}(z)", EVERYWHERE),
    ("bang", "a!b=c,d+e@f", EVERYWHERE),
    ("composed", "\u00e9.txt", EVERYWHERE),
    ("decomposed", "e\u0301.txt", EVERYWHERE),
    ("lower", "case.txt", EVERYWHERE),
    ("upper", "CASE.TXT", EVERYWHERE),
    ("cyrillic", "\u0410\u043d\u0434\u0440\u0456\u0439.wav", EVERYWHERE),
    ("cjk", "\u58f0\u97f3.wav", EVERYWHERE),
    ("emoji", "\U0001f399\ufe0f voice.wav", EVERYWHERE),
    ("half-pair", "a" + HALF_PAIR + "b", ON_WINDOWS),
    ("not-utf8", "a" + NOT_UTF8 + "b", ON_POSIX),
)

LENGTHS: tuple[tuple[str, str], ...] = (
    ("ascii-255", "a" * 255),
    ("ascii-256", "a" * 256),
    ("cyrillic-127", "\u044f" * 127),
    ("cyrillic-128", "\u044f" * 128),
    ("cyrillic-255", "\u044f" * 255),
    ("emoji-63", "\U0001f399" * 63),
    ("emoji-64", "\U0001f399" * 64),
    ("emoji-127", "\U0001f399" * 127),
)

# A name that is there, and another spelling of it that is asked for: (key, the name there, the name asked).
ALIASES: tuple[tuple[str, str, str], ...] = (
    ("case", "Long Name One.wav", "LONG NAME ONE.WAV"),
    ("case-accent", "\u00e9l\u00e8ve.wav", "\u00c9L\u00c8VE.WAV"),
    ("case-cyrillic", "\u0430\u043d\u0434\u0440\u0456\u0439.wav", "\u0410\u041d\u0414\u0420\u0406\u0419.WAV"),
    ("case-sharp-s", "stra\u00dfe.wav", "STRASSE.WAV"),
    ("case-capital-sharp-s", "stra\u00dfe.wav", "STRA\u1e9eE.WAV"),
    ("case-dotted-i", "\u0130zmir.wav", "izmir.wav"),
    ("case-dotted-i-mark", "\u0130zmir.wav", "i\u0307zmir.wav"),
    ("case-dotless-i", "t\u0131tle.wav", "TITLE.WAV"),
    ("case-kelvin", "k.wav", "\u212a.wav"),
    ("form", "\u00e9.wav", "e\u0301.wav"),
)
SHORT_FILE, SHORT_FOLDER = "Long Name One.wav", "Long Folder Name"

FOLDERS = ("sub", "elsewhere/deep", "\u00e9", "t/dot", "t/dot.", "t/space", "t/space ")
FILES = (
    "present",
    "file",
    "aux",
    "sub/inner",
    "sub/aux.wav",
    "elsewhere/sibling",
    "\u00e9/inner",
    "t/dot/inner",
    "t/dot./inner",
    "t/space/inner",
    "t/space /inner",
)
PATHS: tuple[tuple[str, str, str], ...] = (
    ("through-folder", "sub/../present", EVERYWHERE),
    ("through-file", "file/../present", EVERYWHERE),
    ("through-missing", "missing/../present", EVERYWHERE),
    ("through-link-up", "link/../sibling", EVERYWHERE),
    ("through-link-flat", "link/../present", EVERYWHERE),
    ("through-dangling", "dangling/../present", EVERYWHERE),
    ("through-loop", "loop/../present", EVERYWHERE),
    ("dangling", "dangling", EVERYWHERE),
    ("loop", "loop", EVERYWHERE),
    ("dot", "sub/./inner", EVERYWHERE),
    ("doubled", "sub//inner", EVERYWHERE),
    ("file-slash", "present/", EVERYWHERE),
    ("file-dot", "present/.", EVERYWHERE),
    ("folder-slash", "sub/", EVERYWHERE),
    ("folder-dot", "sub/.", EVERYWHERE),
    ("up-and-back", "sub/../sub/inner", EVERYWHERE),
    ("link", "link", EVERYWHERE),
    ("hard-link", "hard", EVERYWHERE),
    ("file-symlink", "filelink", EVERYWHERE),
    ("device-link", "nullink", EVERYWHERE),
    ("fifo", "fifo", ON_POSIX),
    ("stream", "present::$DATA", ON_WINDOWS),
    ("folder-symlink", "dirlink", ON_WINDOWS),
    ("through-folder-symlink", "dirlink/../sibling", ON_WINDOWS),
    ("other-case", "SUB/INNER", EVERYWHERE),
    ("other-form", "e\u0301/inner", EVERYWHERE),
    ("folder-dot-last", "sub./inner", ON_WINDOWS),
    ("folder-space-last", "sub /inner", ON_WINDOWS),
    ("file-dot-last", "sub/inner.", ON_WINDOWS),
    ("raw-dot-folder", "t/dot./inner", EVERYWHERE),
    ("raw-space-folder", "t/space /inner", EVERYWHERE),
    ("raw-dot-folder-itself", "t/dot.", EVERYWHERE),
    ("raw-space-folder-itself", "t/space ", EVERYWHERE),
)
# Written with `/` on Windows too, where the others are written with `\`.
OTHER_SEPARATOR = ("other-separator", "sub/inner")
# The link a path goes through; where it could not be made, the path is not measured.
NEEDS = {
    "file-symlink": "file-symlink",
    "folder-symlink": "folder-symlink",
    "through-folder-symlink": "folder-symlink",
    "dangling": "dangling",
    "through-dangling": "dangling",
    "loop": "loop",
    "through-loop": "loop",
    "device-link": "device-link",
    "fifo": "fifo",
}
# The name in the folder of each link that is made.
LINKS = {
    "link": "link",
    "hard": "hard",
    "file-symlink": "filelink",
    "dangling": "dangling",
    "loop": "loop",
    "device-link": "nullink",
    "folder-symlink": "dirlink",
    "fifo": "fifo",
    "pipe-link": "pipelink",
    "pipe-folder-link": "pipedir",
}

OPENING = ("realpath", "realpath-strict", "resolve")
PYTHON_PATHS = {
    "abspath": os.path.abspath,
    "realpath": os.path.realpath,
    "realpath-strict": lambda text: os.path.realpath(text, strict=True),
    "absolute": lambda text: str(Path(text).absolute()),
    "resolve": lambda text: str(Path(text).resolve()),
}

# The fewest cases a claim checked on a recorded system: on Windows, on macOS, on Linux. A whole run that checks
# fewer breaks the claim. The record of a system holds its own counts, and those are compared to the case.
LEAST: dict[str, tuple[int, int, int]] = {
    "open-follows-full-path": (164, 0, 0),
    "the-path-limit": (38, 0, 0),
    "unchanged-text-is-no-device": (78, 0, 0),
    "unchanged-name-is-kept": (63, 0, 0),
    "changed-text-is-another-name": (10, 0, 0),
    "a-name-is-kept": (0, 65, 68),
    "another-spelling-is-that-file-or-none": (12, 10, 10),
    "the-system-names-what-is-open": (110, 105, 92),
    "python-sees-what-the-system-does": (200, 126, 126),
    "python-realpath-keeps-the-file": (196, 198, 172),
    "rust-sees-what-the-system-does": (200, 126, 126),
    "rust-canonicalize-keeps-the-file": (128, 105, 92),
    "one-file-one-identity": (108, 180, 160),
    "as-recorded": (1228, 402, 400),
}


class Stopped(BaseException):
    pass


class Refused(RuntimeError):
    """The run cannot be made here as it was asked for: the words say why, and no traceback is needed."""


STOP: list[str] = []


def stop(number: int, frame: Any) -> None:
    # Only noted. The run looks at it between two questions, so it never loses track of what it made.
    STOP.append(signal.Signals(number).name)


def go_on() -> None:
    if STOP:
        raise Stopped(STOP[0])


def on_a_signal(handler: Any) -> None:
    for name in ("SIGTERM", "SIGINT", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), handler)


def here(where: str) -> bool:
    return where == EVERYWHERE or (where == ON_WINDOWS) == WINDOWS


def code(error: BaseException) -> str:
    if isinstance(error, OSError):
        if WINDOWS and getattr(error, "winerror", None):
            return f"E{error.winerror}"
        if error.errno is not None:
            return errno.errorcode.get(error.errno, f"E{error.errno}")
    return f"X:{type(error).__name__}"


def refusal(kind: str) -> str:
    """The error, where every refusal made before the system was asked (a zero character) is the same one."""
    return "X" if kind.startswith("X") else kind


def width(text: str) -> int:
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def rooted(text: str) -> bool:
    """Whether ``text`` starts at the root: on Windows of a drive or of a share, which ``C:name`` does not."""
    return text[1:3] == ":\\" or text[:2] in ("\\\\", "//") if WINDOWS else text.startswith("/")


def on_a_drive(text: str) -> bool:
    return re.match(r"[A-Za-z]:\\", text) is not None


def of_this_computer(full: str | None) -> bool:
    r"""Whether ``full`` is ``\\.\name`` for a name other than `nul`: a port (`aux`, `COM1`) or the console."""
    if not full or not full.startswith(DEVICES) or SEP in full[4:]:
        return False
    return full[4:].rstrip(":").casefold() != "nul"


def strict(value: Any) -> Any:
    """``value`` with every half of a pair, and every byte that is not UTF-8, spelled out: strict JSON can hold it."""
    if isinstance(value, str):
        return LONE.sub(lambda found: f"<{ord(found.group()):04X}>", value)
    if isinstance(value, dict):
        return {strict(key): strict(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [strict(item) for item in value]
    return value


def padded(total: int) -> str:
    r"""A text of ``total`` units for the file `present` of the folder it is asked from: `.\` over and over.

    Where that leaves one unit, the last separator is doubled. Two totals next to each other show that it is all one.
    """
    return ".\\" * ((total - 7) // 2) + "\\" * ((total - 7) % 2) + "present"


def shapes(
    inside: str, long: str, pipe: str, mapped: str = "", volume: str = "", edge: str = ""
) -> list[tuple[str, str, str]]:
    """Texts that are not a full path of the usual form, asked from ``inside``: (key, text, what it needs).

    ``long`` is the name of a file whose path is past the limit and ``edge`` of one whose path is at it, ``pipe`` the
    name of a pipe that is there, ``mapped`` a drive letter that stands for the share of this drive, ``volume`` the
    name of the volume without a letter. A key that ends in a number is a text of so many units, as the-path-limit
    counts them.
    """
    found = [
        ("relative", f"sub{SEP}inner", ""),
        ("relative-dot", f".{SEP}present", ""),
        ("relative-up", f"..{SEP}p{SEP}present", ""),
        ("relative-aux", "aux", ""),
        ("relative-dot-aux", f".{SEP}aux", ""),
        ("relative-folder-aux", f"sub{SEP}aux.wav", ""),
        ("relative-past-limit", f"sub{SEP}..{SEP}" * TIMES_PAST_LIMIT + "present", ""),
    ]
    if not WINDOWS:
        return [*found, ("above-root", "/../.." + inside + "/present", ""), ("device-null", "/dev/null", "")]
    drive, rest = inside[:2], inside[2:]
    share = "\\\\localhost\\" + drive[0] + "$" + rest
    room = LIMIT - width(inside) - 1
    at_the_limit = []
    for total in (LIMIT, LIMIT + 1):
        at_the_limit += [
            (f"rooted-dots-{total}", rest + "\\" + padded(total - width(rest) - 3), ""),
            (f"drive-relative-dots-{total}", drive + padded(total - width(inside) - 1), ""),
            (f"device-form-dots-{total}", DEVICES + inside + "\\" + padded(total - width(inside) - 5), ""),
            (f"share-dots-{total}", share + "\\" + padded(total - width(share) - 1), "share"),
        ]
    return [
        *found,
        ("relative-nul", "nul", ""),
        ("relative-con", "con", ""),
        ("relative-conin", "conin$", ""),
        ("relative-long", "..\\l\\" + long, ""),
        ("last-dot-260", inside[:-1] + "l\\" + edge + ".", ""),
        ("last-space-260", inside[:-1] + "l\\" + edge + " ", ""),
        ("full-forward", inside.replace("\\", "/") + "/present", ""),
        ("folder-nul-colon", inside + "\\nul:", ""),
        ("folder-aux-stream", inside + "\\aux:x", ""),
        ("folder-com1-colon", inside + "\\COM1:", ""),
        *[(f"relative-joined-{LIMIT + more}", padded(room + more), "") for more in (-1, 0, 1, 2)],
        *[(f"full-dots-{LIMIT + more}", inside + "\\" + padded(room + more), "") for more in (0, 1, 2)],
        *at_the_limit,
        ("above-root", drive + "\\..\\.." + rest + "\\present", ""),
        ("drive-relative", drive + "sub\\inner", ""),
        ("drive-relative-aux", drive + "aux", ""),
        ("rooted", rest + "\\present", ""),
        ("rooted-aux", rest + "\\aux", ""),
        ("verbatim", VERBATIM + inside + "\\present", ""),
        ("verbatim-dots", VERBATIM + inside + "\\sub\\..\\present", ""),
        ("verbatim-dot-last", VERBATIM + inside + "\\sub\\inner.", ""),
        ("verbatim-space-last", VERBATIM + inside + "\\t\\space ", ""),
        ("verbatim-slash", VERBATIM + inside + "/present", ""),
        ("verbatim-aux", VERBATIM + inside + "\\aux", ""),
        ("verbatim-nul", VERBATIM + "nul", ""),
        ("verbatim-forward", "//?/" + inside.replace("\\", "/") + "/present", ""),
        ("verbatim-share", VERBATIM + "UNC" + share[1:] + "\\present", "share"),
        ("verbatim-volume", volume + rest + "\\present", "volume"),
        ("nt-form", NT_FORM + inside + "\\present", ""),
        ("nt-form-dots", NT_FORM + inside + "\\sub\\..\\present", ""),
        ("nt-form-aux", NT_FORM + inside + "\\aux", ""),
        ("device-form", DEVICES + inside + "\\present", ""),
        ("device-form-dots", DEVICES + inside + "\\sub\\..\\present", ""),
        ("device-form-aux", DEVICES + inside + "\\aux", ""),
        ("device-nul", DEVICES + "nul", ""),
        ("device-colon", "NUL:", ""),
        ("console-colon", "con:", ""),
        ("device-pipe", DEVICES + "pipe\\" + pipe, "pipe"),
        ("share", share + "\\present", "share"),
        ("share-dots", share + "\\sub\\..\\present", "share"),
        ("share-dot-last", share + "\\sub.\\inner", "share"),
        ("share-aux", share + "\\aux", "share"),
        ("share-slashes", share.replace("\\", "/") + "/present", "share"),
        ("share-pipe", "\\\\localhost\\pipe\\" + pipe, "share and pipe"),
        ("pipe-link", inside + "\\pipelink", "pipe-link"),
        ("pipe-folder-link", inside + "\\pipedir\\" + pipe, "pipe-folder-link"),
        ("mapped", mapped + rest + "\\present", "mapped"),
        ("mapped-dots", mapped + rest + "\\sub\\..\\present", "mapped"),
        ("mapped-aux", mapped + rest + "\\aux", "mapped"),
    ]


class Windows:
    READ, WRITE, DELETE, SHARE_ALL = 0x80000000, 0x40000000, 0x00010000, 7
    CREATE_NEW, OPEN_EXISTING, OPEN_ALWAYS = 1, 3, 4
    NORMAL, FOLDER, REPARSE = 0x80, 0x10, 0x400
    # FILE_FLAG_BACKUP_SEMANTICS: without it a folder cannot be opened.
    ANY_KIND = 0x02000000
    ON_DISK = 1
    DRIVE_REMOTE = 4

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
        k.GetFinalPathNameByHandleW.restype = w.DWORD
        k.GetFinalPathNameByHandleW.argtypes = (w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD)
        k.CloseHandle.argtypes = (w.HANDLE,)
        k.ReadFile.argtypes = (w.HANDLE, w.LPVOID, w.DWORD, w.LPDWORD, w.LPVOID)
        k.WriteFile.argtypes = (w.HANDLE, w.LPCVOID, w.DWORD, w.LPDWORD, w.LPVOID)
        k.GetFullPathNameW.restype = w.DWORD
        k.GetFullPathNameW.argtypes = (w.LPCWSTR, w.DWORD, w.LPWSTR, w.LPVOID)
        k.GetShortPathNameW.restype = w.DWORD
        k.GetShortPathNameW.argtypes = (w.LPCWSTR, w.LPWSTR, w.DWORD)
        k.FindFirstFileW.restype = w.HANDLE
        k.FindFirstFileW.argtypes = (w.LPCWSTR, ctypes.POINTER(w.WIN32_FIND_DATAW))
        k.FindNextFileW.argtypes = (w.HANDLE, ctypes.POINTER(w.WIN32_FIND_DATAW))
        k.FindClose.argtypes = (w.HANDLE,)
        k.CreateDirectoryW.argtypes = (w.LPCWSTR, w.LPVOID)
        k.DeleteFileW.argtypes = (w.LPCWSTR,)
        k.RemoveDirectoryW.argtypes = (w.LPCWSTR,)
        k.GetVolumePathNameW.argtypes = (w.LPCWSTR, w.LPWSTR, w.DWORD)
        k.GetVolumeInformationW.argtypes = (
            w.LPCWSTR,
            w.LPWSTR,
            w.DWORD,
            w.LPVOID,
            w.LPVOID,
            w.LPVOID,
            w.LPWSTR,
            w.DWORD,
        )
        k.GetFileAttributesW.restype = w.DWORD
        k.GetFileAttributesW.argtypes = (w.LPCWSTR,)
        k.GetDriveTypeW.restype = w.UINT
        k.GetDriveTypeW.argtypes = (w.LPCWSTR,)
        k.GetVolumeNameForVolumeMountPointW.argtypes = (w.LPCWSTR, w.LPWSTR, w.DWORD)
        self.mpr = ctypes.WinDLL("mpr", use_last_error=True)
        self.mpr.WNetGetConnectionW.restype = w.DWORD
        self.mpr.WNetGetConnectionW.argtypes = (w.LPCWSTR, w.LPWSTR, w.LPDWORD)
        k.CreateNamedPipeW.restype = w.HANDLE
        k.CreateNamedPipeW.argtypes = (w.LPCWSTR, w.DWORD, w.DWORD, w.DWORD, w.DWORD, w.DWORD, w.DWORD, w.LPVOID)
        self.no_handle = ctypes.c_void_p(-1).value
        self.pipes: list[int] = []

    def failure(self) -> OSError:
        return self.ctypes.WinError(self.ctypes.get_last_error())

    @staticmethod
    def whole(text: str) -> str:
        # A zero character ends the text for Windows, which would then be asked about another path.
        if "\0" in text:
            raise ValueError("a zero character")
        return text

    @staticmethod
    def exact(path: str) -> str:
        r"""A full ``path`` in the form Windows takes as it is written (``\\?\``): nothing dropped or read into it."""
        if path.startswith(VERBATIM):
            return path
        if path.startswith(DEVICES):
            return VERBATIM + path[4:]
        return VERBATIM + "UNC\\" + path[2:] if path.startswith("\\\\") else VERBATIM + path

    def _open(self, path: str, access: int, how: int, flags: int = 0) -> int:
        handle = self.k.CreateFileW(self.whole(path), access, self.SHARE_ALL, None, how, flags, None)
        if handle == self.no_handle or handle is None:
            raise self.failure()
        return handle

    def _write(self, path: str, mark: str, how: int) -> None:
        handle = self._open(path, self.WRITE, how, self.NORMAL)
        try:
            data, written = mark.encode("ascii"), self.types.DWORD()
            if not self.k.WriteFile(handle, data, len(data), self.ctypes.byref(written), None):
                raise self.failure()
        finally:
            self.k.CloseHandle(handle)

    def _read(self, path: str) -> str:
        handle = self._open(path, self.READ, self.OPEN_EXISTING)
        try:
            data, got = self.ctypes.create_string_buffer(MARK_SIZE), self.types.DWORD()
            if not self.k.ReadFile(handle, data, MARK_SIZE, self.ctypes.byref(got), None):
                raise self.failure()
            return data.raw[: got.value].decode("ascii", "replace")
        finally:
            self.k.CloseHandle(handle)

    def _named(self, handle: int) -> str | None:
        r"""``GetFinalPathNameByHandleW``: the path Windows itself gives for what is open, in the ``\\?\`` form."""
        size = 1024
        while True:
            found = self.ctypes.create_unicode_buffer(size)
            length = self.k.GetFinalPathNameByHandleW(handle, found, size, 0)
            if not length:
                return None
            if length < size:
                return found[:length]
            size = length + 1

    def full(self, text: str) -> str:
        """``GetFullPathNameW``: the path Windows makes of ``text`` before it opens anything."""
        size = 512
        while True:
            found = self.ctypes.create_unicode_buffer(size)
            length = self.k.GetFullPathNameW(self.whole(text), size, found, None)
            if not length:
                raise self.failure()
            if length < size:
                return found[:length]
            size = length + 1

    def short_name(self, path: str) -> str:
        """The 8.3 name the volume keeps beside the last name of ``path``; that name itself where it keeps none."""
        found = self.ctypes.create_unicode_buffer(1024)
        if not self.k.GetShortPathNameW(self.exact(path), found, 1024):
            raise self.failure()
        return found.value.rpartition(SEP)[2]

    def long_paths(self) -> bool | None:
        """Whether this process may open a plain path longer than MAX_PATH: the setting and the program's manifest."""
        try:
            asked = self.ctypes.WinDLL("ntdll").RtlAreLongPathsEnabled
            asked.restype = self.ctypes.c_ubyte
            return bool(asked())
        except (OSError, AttributeError):
            return None

    def raw_folder(self, path: str) -> None:
        if not self.k.CreateDirectoryW(self.exact(path), None):
            raise self.failure()

    def make_folder(self, text: str) -> str:
        """An ordinary program making the folder ``text``."""
        return "ok" if self.k.CreateDirectoryW(self.whole(text), None) else code(self.failure())

    def raw_create(self, folder: str, name: str, mark: str) -> None:
        self._write(self.exact(folder + SEP + name), mark, self.CREATE_NEW)

    def raw_read(self, folder: str, name: str) -> str:
        return self._read(self.exact(folder + SEP + name))

    def _entries(self, folder: str) -> list[tuple[str, int]]:
        found = self.types.WIN32_FIND_DATAW()
        handle = self.k.FindFirstFileW(self.exact(folder) + "\\*", self.ctypes.byref(found))
        if handle == self.no_handle or handle is None:
            raise self.failure()
        entries = []
        try:
            while True:
                if found.cFileName not in (".", ".."):
                    entries.append((found.cFileName, found.dwFileAttributes))
                if not self.k.FindNextFileW(handle, self.ctypes.byref(found)):
                    return entries
        finally:
            self.k.FindClose(handle)

    def raw_listing(self, folder: str) -> list[str]:
        return [name for name, _ in self._entries(folder)]

    def entry(self, path: str) -> str | None:
        """What the folder of ``path`` lists under its last name: a file, a folder, or nothing."""
        folder, _, last = path.rpartition(SEP)
        try:
            kinds = dict(self._entries(folder))
        except Exception:
            return None
        if last not in kinds:
            return None
        return "dir" if kinds[last] & self.FOLDER else "file"

    def pipe(self, name: str) -> None:
        """A named pipe that nobody writes to or reads, with an instance for every open of it."""
        for _ in range(PIPE_INSTANCES):
            # PIPE_ACCESS_DUPLEX, a byte pipe, and PIPE_UNLIMITED_INSTANCES.
            handle = self.k.CreateNamedPipeW(DEVICES + "pipe\\" + name, 3, 0, 255, 0, 0, 0, None)
            if handle == self.no_handle or handle is None:
                raise self.failure()
            self.pipes.append(handle)

    def close_pipes(self) -> None:
        while self.pipes:
            self.k.CloseHandle(self.pipes.pop())

    def gate(self, parent: str) -> int | None:
        """One run at a time makes or removes its folder in ``parent``, or looks which folders are there.

        The file is gone with its handle (FILE_FLAG_DELETE_ON_CLOSE), also when the process is ended. Error 5 is a
        file that another handle is still letting go of. After GATE_SECONDS the run goes on without the gate.
        """
        path, ends = self.exact(os.path.join(parent, GATE)), time.monotonic() + GATE_SECONDS
        while True:
            handle = self.k.CreateFileW(path, self.WRITE | self.DELETE, 0, None, self.OPEN_ALWAYS, 0x04000000, None)
            if handle != self.no_handle and handle is not None:
                return handle
            if self.ctypes.get_last_error() not in (5, 32) or time.monotonic() > ends:
                return None
            time.sleep(0.01)

    def hold(self, folder: str) -> int:
        """Marks ``folder`` as the one of a running oracle: nobody can open it to remove it (no FILE_SHARE_DELETE)."""
        handle = self.k.CreateFileW(self.exact(folder), self.READ, 3, None, self.OPEN_EXISTING, self.ANY_KIND, None)
        if handle == self.no_handle or handle is None:
            raise self.failure()
        return handle

    def running(self, folder: str) -> bool:
        """Whether a running oracle holds ``folder``, or another program has it open without FILE_SHARE_DELETE."""
        handle = self.k.CreateFileW(
            self.exact(folder), self.DELETE, self.SHARE_ALL, None, self.OPEN_EXISTING, self.ANY_KIND, None
        )
        if handle == self.no_handle or handle is None:
            return self.ctypes.get_last_error() == 32
        self.k.CloseHandle(handle)
        return False

    def free(self, handle: int) -> None:
        self.k.CloseHandle(handle)

    def remote(self, drive: str) -> bool:
        """Whether Windows says that ``drive`` (``Z:``) is a share of another computer, or of this one, mapped."""
        return self.k.GetDriveTypeW(drive[:2] + SEP) == self.DRIVE_REMOTE

    def linked(self, path: str) -> bool:
        """Whether a name in the full ``path`` is a link (a reparse point): the path then leads where the link does."""
        parts = path.split(SEP)
        for upto in range(2, len(parts) + 1):
            found = self.k.GetFileAttributesW(self.exact(SEP.join(parts[:upto])))
            # INVALID_FILE_ATTRIBUTES: nothing is there under this name.
            if found != 0xFFFFFFFF and found & self.REPARSE:
                return True
        return False

    def mapped(self, drive: str) -> str | None:
        r"""A drive letter that stands for the share of ``drive`` on this computer (``net use Z: \\localhost\C$``)."""
        wanted = f"\\\\localhost\\{drive[0]}$".lower()
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            if not self.remote(letter + ":"):
                continue
            found, size = self.ctypes.create_unicode_buffer(1024), self.types.DWORD(1024)
            done = self.mpr.WNetGetConnectionW(letter + ":", found, self.ctypes.byref(size))
            if done == 0 and found.value.lower() == wanted:
                return letter + ":"
        return None

    def volume(self, drive: str) -> str:
        r"""The name of the volume of ``drive`` that has no letter in it: ``\\?\Volume{...}``."""
        found = self.ctypes.create_unicode_buffer(64)
        if not self.k.GetVolumeNameForVolumeMountPointW(drive[:2] + SEP, found, 64):
            raise self.failure()
        return found.value.rstrip(SEP)

    def home(self, folder: str) -> str:
        """``folder`` as the system names it, which must be on a disk of this computer: a share does other things."""
        named = self.look(folder).get("named") or ""
        bare = named[4:]
        if named.startswith(VERBATIM + "UNC\\") or not on_a_drive(bare + SEP) or self.remote(bare):
            raise Refused(f"{folder} is not on a disk of this computer ({named!r}): give another --dir")
        return bare

    def look(self, text: str) -> dict[str, Any]:
        """What an ordinary program reaches under ``text``. A device is never read: it is only asked what it is."""
        try:
            handle = self._open(text, 0, self.OPEN_EXISTING, self.ANY_KIND)
        except Exception as error:
            return {"kind": code(error)}
        try:
            facts = (self.types.DWORD * 13)()
            on_disk = self.k.GetFileType(handle) == self.ON_DISK
            if not on_disk or not self.k.GetFileInformationByHandle(handle, facts):
                return {"kind": "device"}
            # The serial number of the volume and the two halves of the file's number on it.
            seen = {"named": self._named(handle), "identity": f"{facts[7]:x}:{facts[11]:x}:{facts[12]:x}"}
            if facts[0] & self.FOLDER:
                return {"kind": "dir", **seen}
        finally:
            self.k.CloseHandle(handle)
        try:
            return {"kind": "file", "mark": self._read(text), **seen}
        except Exception as error:
            return {"kind": "file", "read": code(error), **seen}

    def make(self, text: str, mark: str) -> str:
        """An ordinary program creating ``text``. Nothing is written until the system says it is a file on a disk."""
        try:
            handle = self._open(text, 0, self.CREATE_NEW, self.NORMAL)
        except Exception as error:
            return code(error)
        on_disk = self.k.GetFileType(handle) == self.ON_DISK
        self.k.CloseHandle(handle)
        if not on_disk:
            return "device"
        try:
            self._write(text, mark, self.OPEN_EXISTING)
        except Exception as error:
            return "unwritten:" + code(error)
        return "file"

    def link(self, link: str, folder: str) -> None:
        import _winapi

        _winapi.CreateJunction(folder, link)

    def wipe(self, folder: str) -> None:
        for name, kind in self._entries(folder):
            path = folder + SEP + name
            if kind & self.FOLDER and not kind & self.REPARSE:
                self.wipe(path)
            elif kind & self.FOLDER:
                self.k.RemoveDirectoryW(self.exact(path))
            else:
                self.k.DeleteFileW(self.exact(path))
        self.k.RemoveDirectoryW(self.exact(folder))

    def facts(self, folder: str) -> dict[str, Any]:
        import winreg

        version = sys.getwindowsversion()
        facts: dict[str, Any] = {"base": f"windows-{version.build}", "build": version.build}
        for place, names in (
            (
                r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
                ("ProductName", "DisplayVersion", "EditionID", "InstallationType", "UBR"),
            ),
            (r"SYSTEM\CurrentControlSet\Control\FileSystem", ("LongPathsEnabled",)),
        ):
            with contextlib.suppress(OSError), winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, place) as key:
                for name in names:
                    with contextlib.suppress(OSError):
                        facts[name] = winreg.QueryValueEx(key, name)[0]
        asked = self.long_paths()
        facts["long_paths"] = facts.get("LongPathsEnabled") == 1 if asked is None else asked
        volume, kind = self.ctypes.create_unicode_buffer(512), self.ctypes.create_unicode_buffer(64)
        if self.k.GetVolumePathNameW(folder, volume, 512) and self.k.GetVolumeInformationW(
            volume.value, None, 0, None, None, None, kind, 64
        ):
            facts["file_system"] = kind.value
        return facts


class Posix:
    def raw_folder(self, path: str) -> None:
        os.mkdir(os.fsencode(path))

    def raw_create(self, folder: str, name: str, mark: str) -> None:
        file = os.open(os.fsencode(folder + SEP + name), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(file, mark.encode("ascii"))
        finally:
            os.close(file)

    def raw_read(self, folder: str, name: str) -> str:
        return self.look(folder + SEP + name).get("mark", "")

    def raw_listing(self, folder: str) -> list[str]:
        return [os.fsdecode(name) for name in os.listdir(os.fsencode(folder))]

    @staticmethod
    def _lock(folder: str, seconds: float) -> int | None:
        """An open ``folder`` that only this process has locked; None when another still has it after ``seconds``."""
        import fcntl

        held, ends = os.open(os.fsencode(folder), os.O_RDONLY), time.monotonic() + seconds
        while True:
            try:
                fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                if time.monotonic() > ends:
                    os.close(held)
                    return None
                time.sleep(0.01)
            except OSError:
                os.close(held)
                raise
            else:
                return held

    def gate(self, parent: str) -> int | None:
        """One run at a time makes or removes its folder in ``parent``, or looks which folders are there."""
        try:
            return self._lock(parent, GATE_SECONDS)
        except OSError:
            return None

    def hold(self, folder: str) -> int:
        """Marks ``folder`` as the one of a running oracle; the lock ends with the process."""
        held = self._lock(folder, 0)
        if held is None:
            raise BlockingIOError(errno.EWOULDBLOCK, "another process holds the new folder")
        return held

    def running(self, folder: str) -> bool:
        """Whether a running oracle holds ``folder``. One this user may not open is another user's to tell."""
        try:
            held = self._lock(folder, 0)
        except PermissionError:
            return True
        except OSError:
            return False
        if held is not None:
            os.close(held)
        return held is None

    def free(self, handle: int) -> None:
        os.close(handle)

    def home(self, folder: str) -> str:
        """``folder`` as the system names it."""
        return os.path.realpath(folder)

    @staticmethod
    def _named(file: int) -> str | None:
        """The path the system itself gives for what is open: ``F_GETPATH`` on macOS, ``/proc/self/fd`` on Linux."""
        try:
            if MAC:
                import fcntl

                return os.fsdecode(fcntl.fcntl(file, fcntl.F_GETPATH, bytes(1024)).rstrip(b"\0"))
            return os.fsdecode(os.readlink(f"/proc/self/fd/{file}".encode()))
        except OSError:
            return None

    def look(self, text: str) -> dict[str, Any]:
        """What a program reaches under ``text``. Only a file is read."""
        try:
            # O_NONBLOCK: a pipe or a device is never waited for.
            file = os.open(os.fsencode(text), os.O_RDONLY | os.O_NONBLOCK)
        except Exception as error:
            return {"kind": code(error)}
        try:
            found = os.fstat(file)
            seen = {"named": self._named(file), "identity": f"{found.st_dev:x}:{found.st_ino:x}"}
            if stat.S_ISDIR(found.st_mode):
                return {"kind": "dir", **seen}
            if not stat.S_ISREG(found.st_mode):
                return {"kind": "device"}
            try:
                return {"kind": "file", "mark": os.read(file, MARK_SIZE).decode("ascii", "replace"), **seen}
            except Exception as error:
                return {"kind": "file", "read": code(error), **seen}
        finally:
            os.close(file)

    def make(self, text: str, mark: str) -> str:
        """A program creating ``text``, and nothing when something is there under that name."""
        try:
            folder, _, name = text.rpartition(SEP)
            self.raw_create(folder, name, mark)
        except Exception as error:
            return code(error)
        return "file"

    def link(self, link: str, folder: str) -> None:
        os.symlink(os.fsencode(folder), os.fsencode(link))

    def wipe(self, folder: str) -> None:
        with os.scandir(os.fsencode(folder)) as entries:
            for entry in list(entries):
                if entry.is_dir(follow_symlinks=False):
                    self.wipe(os.fsdecode(entry.path))
                else:
                    os.unlink(entry.path)
        os.rmdir(os.fsencode(folder))

    def facts(self, folder: str) -> dict[str, Any]:
        # The kernel's own number (25 on macOS 26): a Python built for an older macOS is told another macOS version.
        facts: dict[str, Any] = {"base": f"darwin-{os.uname().release.partition('.')[0]}" if MAC else "linux"}
        with contextlib.suppress(OSError, subprocess.SubprocessError, IndexError):
            asked = ["mount"] if MAC else ["df", "-P", "-T", folder]
            lines = subprocess.run(asked, capture_output=True, text=True, timeout=30, check=False).stdout.splitlines()
            if not MAC:
                facts["file_system"] = lines[1].split()[1]
                return facts
            device = os.stat(folder).st_dev
            for line in lines:
                place, _, kind = line.partition(" on ")[2].rpartition(" (")
                with contextlib.suppress(OSError):
                    if place and os.stat(place).st_dev == device:
                        facts["file_system"] = kind.split(",")[0].rstrip(")")
        return facts


def python_view(text: str, read: bool) -> dict[str, Any]:
    """What ``os.stat`` and ``open`` give. Read only when the system said ``text`` is a file on a disk."""
    try:
        found = os.stat(text)
    except Exception as error:
        return {"kind": code(error)}
    kind = "dir" if stat.S_ISDIR(found.st_mode) else "file" if stat.S_ISREG(found.st_mode) else "device"
    if kind == "device":
        return {"kind": kind}
    number = found.st_ino
    # On Windows Python's volume number is another one than the system's above; the file's number is the same.
    identity = f"{number >> 32:x}:{number & 0xFFFFFFFF:x}" if WINDOWS else f"{found.st_dev:x}:{number:x}"
    seen: dict[str, Any] = {"kind": kind, "identity": identity, "place": f"{found.st_dev}:{number}"}
    if kind == "file" and read:
        try:
            with open(text, "rb") as file:
                seen["mark"] = file.read(MARK_SIZE).decode("ascii", "replace")
        except Exception as error:
            seen["read"] = code(error)
    return seen


def agrees(
    system: dict[str, Any],
    view: dict[str, Any],
    device: bool,
    python: bool = False,
    entry: str | None = None,
    pipe: bool = False,
) -> bool:
    """Whether ``view`` gives what the system gives, as far as a claim holds it to: see the claims' own words.

    The same file with the same words in it, or the same folder. Where the system reaches nothing, the same error.
    Under a device path, and where the system reaches a device, only no file and no folder: the layers give other
    errors there (the record has each). With ``entry``, what the folder lists under the name, a view may say that
    instead where the system denies the open: os.stat and fs::metadata read the listing then, and have no number
    and no words for what they found. With ``pipe``, the system must reach a device and the view must say a device,
    or, not for Python, a file that it does not read: fs::metadata calls a pipe one.
    """
    kind = system["kind"]
    if pipe:
        unread = not python and view["kind"] == "file" and "mark" not in view and "read" not in view
        return kind == "device" and (view["kind"] == "device" or unread)
    if kind not in REACHED:
        if device or kind == "device":
            return view["kind"] not in REACHED
        if kind in DENIED and entry is not None and view["kind"] == entry:
            return view.get("identity") in (None, "0:0") and "mark" not in view and "read" not in view
        return refusal(view["kind"]) == refusal(kind)
    identity = system["identity"].partition(":")[2] if python and WINDOWS else system["identity"]
    return (
        view["kind"] == kind
        and view.get("identity") == identity
        and view.get("mark") == system.get("mark")
        and view.get("read") == system.get("read")
    )


def same(system: dict[str, Any], view: dict[str, Any], python: bool = False) -> bool:
    """Whether ``view`` gives to the letter what the system gives: that file, that folder, a device, or that error."""
    if system["kind"] in REACHED:
        return agrees(system, view, False, python)
    return refusal(view["kind"]) == refusal(system["kind"])


def tried(call: Any, *args: Any, **more: Any) -> str:
    try:
        call(*args, **more)
    except Exception as error:
        return code(error)
    return "ok"


def units(text: str) -> str:
    return (text.encode("utf-16-le", "surrogatepass") if WINDOWS else os.fsencode(text)).hex()


def text_of(written: str) -> str:
    data = bytes.fromhex(written)
    return data.decode("utf-16-le", "surrogatepass") if WINDOWS else os.fsdecode(data)


def rust_code(number: str) -> str:
    """The error as the system and Python name it; without a number, Rust refused before it asked the system."""
    if number == "0":
        return "X:refused"
    return f"E{number}" if WINDOWS else errno.errorcode.get(int(number), f"E{number}")


def rust_views(program: str, root: str, asked: list[tuple[str, bool]], folders: list[str]) -> list[Any]:
    """What the program of ``crates/path-view`` answers: Rust's standard library asked about the same paths."""
    questions, answers = Path(root, "asked.txt"), Path(root, "answered.txt")
    lines = [f"{'P' if read else 'S'} {units(text)}\n" for text, read in asked]
    lines += [f"L {units(folder)}\n" for folder in folders]
    questions.write_text("".join(lines), encoding="ascii", newline="\n")
    done = subprocess.Popen([program, questions, answers], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    ends = time.monotonic() + VIEW_SECONDS
    try:
        while True:
            go_on()
            try:
                said = done.communicate(timeout=0.05)[1]
                break
            except subprocess.TimeoutExpired:
                if time.monotonic() > ends:
                    raise RuntimeError(f"{program} did not end in {VIEW_SECONDS} seconds") from None
    finally:
        if done.poll() is None:
            done.kill()
            done.communicate()
    if done.returncode != 0:
        # A signal to the whole group (Ctrl+C) ends the program first; this process notes its own a moment later.
        time.sleep(0.2)
        go_on()
        raise RuntimeError(f"{program} ended with {done.returncode}: {said.strip()}")
    lines = answers.read_text(encoding="ascii").splitlines()
    questions.unlink()
    answers.unlink()
    if len(lines) != len(asked) + len(folders):
        raise RuntimeError(f"{program} gave {len(lines)} answers to {len(asked) + len(folders)} questions")
    views: list[Any] = []
    for line in lines[: len(asked)]:
        absolute, real, kind, mark, identity = line.split(" ")
        seen: dict[str, Any] = {"kind": rust_code(kind[1:]) if kind.startswith("E") else kind}
        for name, field in (("absolute", absolute), ("real", real)):
            if field.startswith("="):
                seen[name] = text_of(field[1:])
            else:
                seen[name + "_error"] = rust_code(field[1:])
        if mark.startswith("="):
            seen["mark"] = bytes.fromhex(mark[1:]).decode("ascii", "replace")
        elif mark.startswith("!"):
            seen["read"] = rust_code(mark[1:])
        if identity.startswith("="):
            seen["identity"] = identity[1:]
        views.append(seen)
    for line in lines[len(asked) :]:
        listed = sorted(text_of(name) for name in line[1:].split(",") if name)
        views.append(listed if line.startswith("=") else rust_code(line[1:]))
    return views


class Run:
    def __init__(self, root: str, view: str | None, system: Any, given: str | None = None) -> None:
        self.system = system
        self.root, self.view, self.given = root, view, given or root
        self.inside = root + SEP + "p"
        self.swaps = [(root, "{dir}")]
        self.long_paths = True
        self.long, self.edge = "", ""
        self.cases: dict[str, dict[str, dict[str, Any]]] = {section: {} for section in SECTIONS}
        self.listings: dict[str, dict[str, Any]] = {}
        self.links: dict[str, str] = {}
        self.creates: dict[str, str] = {}
        self.notes: dict[str, Any] = {}
        self.claims: list[dict[str, Any]] = []

    def short(self, text: str | None) -> str | None:
        if isinstance(text, str):
            for old, new in self.swaps:
                text = old.sub(new, text) if isinstance(old, re.Pattern) else text.replace(old, new)
        return text

    @staticmethod
    def bare(named: str | None) -> str | None:
        r"""The path the system names something by, without the ``\\?\`` Windows puts before a drive letter."""
        if WINDOWS and named and named.startswith(VERBATIM) and not named.startswith(VERBATIM + "UNC\\"):
            return named[4:]
        return named

    def one_name(self, named: str | None) -> str | None:
        """``named``, but the first name for the file with two: for a hard link ``F_GETPATH`` gives either."""
        first, second = self.inside + SEP + "present", self.inside + SEP + "hard"
        return first if MAC and named == second else named

    def aliases_of_the_folder(self) -> None:
        r"""What stands for this folder in a record. The run works in the folder as the system names it.

        The folder it was given can be another spelling of that (``C:\Users\RUNNER~1``, ``/var`` on macOS), and no
        text of the run has it.
        """
        named = self.bare(self.system.look(self.root).get("named")) or self.root
        self.notes["folder"] = {"given": self.given, "named": named, "alias": named != self.given}
        roots = [named, self.root] if named != self.root else [self.root]
        self.swaps = [(root, "{dir}") for root in roots]
        if WINDOWS:
            drive, name = self.root[:2], self.root.rpartition(SEP)[2]
            # Before the others: in a folder at the root of a drive the name of the pipe is {rooted} and {below} too.
            self.swaps = [(f"{word}\\{name}", f"{word}\\{{name}}") for word in ("pipe", "pipedir")] + self.swaps
            self.swaps.append((re.compile(r"localhost[\\/]" + drive[0] + r"\$", re.IGNORECASE), "{share}"))
            self.swaps += [(root[2:], "{rooted}") for root in roots]
            self.swaps += [(root[2:].replace("\\", "/"), "{rooted/}") for root in roots]
            self.swaps += [(root[3:], "{below}") for root in roots]
            self.swaps.append((drive, "{drive}"))
        self.swaps.append((self.root.rpartition(SEP)[2], "{name}"))
        self.swaps.append(
            (f"sub{SEP}..{SEP}" * TIMES_PAST_LIMIT, "{sub" + SEP + ".. " + str(TIMES_PAST_LIMIT) + " times}")
        )

    @staticmethod
    def where(look: dict[str, Any]) -> str:
        """One word for what was reached: equal for two paths exactly when they reach the same, or the same error."""
        return look["identity"] if look["kind"] in REACHED else look["kind"]

    def tell(self, seen: dict[str, Any], own: str | None = None) -> str:
        """What was reached, to the letter: a file by its words, a folder by its name, a device, or the error."""
        kind = seen["kind"]
        if kind == "file":
            mark = seen.get("mark")
            if mark is None:
                return "file unread" + (" " + seen["read"] if "read" in seen else "")
            return "this" if mark == own else "file " + mark
        if kind == "dir":
            named = self.short(seen.get("named"))
            return "dir " + named if named else "dir"
        return kind

    def local(self, text: str | None) -> bool:
        """Whether Windows makes a port or the console of ``text``: what it gives then is of this computer."""
        if not WINDOWS or text is None:
            return False
        try:
            return of_this_computer(self.system.full(text))
        except Exception:
            return False

    def outcome(self, record: dict[str, Any], seen: dict[str, Any]) -> str:
        """``tell`` for a record: where its text is a port or the console and reaches no file, only that."""
        if of_this_computer(record.get("full")) and seen["kind"] not in REACHED:
            return LOCAL
        return self.tell(seen, record.get("own"))

    def alike(self, record: dict[str, Any], view: dict[str, Any], python: bool = False) -> bool:
        """Whether ``view`` gives to the letter what the system gives; of a port or the console, only no file."""
        system = record["look"]
        if of_this_computer(record.get("full")) and system["kind"] not in REACHED:
            return view["kind"] not in REACHED
        return same(system, view, python)

    def place(self, look: dict[str, Any], local: bool) -> str:
        """``where``, with one word for all that a port or the console answers: two such answers never differ."""
        return LOCAL if local and look["kind"] not in REACHED else self.where(look)

    def went(self, record: dict[str, Any], said: dict[str, Any]) -> bool:
        """Whether a function that opens what it is asked about went to a port or the console with this text.

        It did where it gives such a path. Where it raised, it went to the path it makes of the text itself, which
        is not always the system's full path: what realpath, resolve and abspath give for the text tells.
        """
        if "gives" in said:
            return self.local(said["gives"])
        made = [record["paths"].get(name, {}).get("gives") for name in ("realpath", "resolve", "abspath")]
        return of_this_computer(record.get("full")) or any(self.local(path) for path in made)

    def said(self, record: dict[str, Any], result: str) -> dict[str, Any]:
        """A path a function made of the text of ``record``, and whether it reaches what the text reaches.

        The folder as it was given and as the system names it count as one: which of them a function gives differs
        from one computer to the next.
        """
        if result == record["text"]:
            return {"gives": result, "reaches": record["where"], "says": "same"}
        word = self.short(result)
        if word == self.short(record["text"]):
            word = "same"
        elif word == self.short(record.get("full")):
            word = "full"
        look = self.system.look(result)
        here = self.place(look, self.local(result))
        there = self.place(record["look"], of_this_computer(record.get("full")))
        told = LOCAL if here == LOCAL else self.tell(look)
        return {"gives": result, "reaches": self.where(look), "says": word if here == there else f"{word} -> {told}"}

    def seen(self, text: str) -> dict[str, Any]:
        """Every way ``text`` is asked about: the system, what the system makes of the text, and Python."""
        go_on()
        system = self.system
        look = system.look(text)
        record: dict[str, Any] = {"text": text, "look": look, "device": False}
        if WINDOWS:
            try:
                record["full"] = system.full(text)
            except Exception as error:
                record["full"] = None
                record["full_error"] = code(error)
            if record["full"] is not None:
                record["device"] = record["full"].startswith(DEVICES)
                record["remote"] = on_a_drive(record["full"]) and system.remote(record["full"])
                record["linked"] = on_a_drive(record["full"]) and system.linked(record["full"])
                record["exact"] = system.look(system.exact(record["full"]))
                if look["kind"] in DENIED or record["exact"]["kind"] in DENIED:
                    record["entry"] = system.entry(record["full"])
        record["where"] = self.where(look)
        record["python"] = python_view(text, look["kind"] == "file")
        record["paths"] = {}
        for name, call in PYTHON_PATHS.items():
            try:
                record["paths"][name] = self.said(record, call(text))
            except Exception as error:
                record["paths"][name] = {"says": code(error)}
        return record

    def joined(self, text: str) -> int:
        """How long ``text`` is with what Windows puts before it, and before `.` and `..` are taken out of it."""
        if on_a_drive(text) or text[:2] in ("\\\\", "//"):
            return width(text)
        if text[1:2] == ":":
            return width(self.inside) + width(text) - 1
        return width(text) + (2 if text[:1] in ("\\", "/") else width(self.inside) + 1)

    def fits(self, record: dict[str, Any]) -> bool:
        """Whether a plain open may reach ``record``: see the claim the-path-limit."""
        return self.long_paths or max(self.joined(record["text"]), width(record.get("full") or "")) <= LIMIT

    def records(self) -> list[tuple[str, dict[str, Any]]]:
        return [
            (f"{section}:{key}", record)
            for section in SECTIONS
            for key, record in self.cases[section].items()
            if "skipped" not in record
        ]

    def listing(self, folder: str) -> list[str]:
        go_on()
        raw = sorted(self.system.raw_listing(folder))
        try:
            python: Any = sorted(os.listdir(folder))
        except Exception as error:
            python = code(error)
        self.listings[folder] = {"raw": raw, "python": python}
        return raw

    def make_paths(self) -> None:
        system, folder, links = self.system, self.inside, self.links
        for name in FOLDERS:
            parts = name.split("/")
            for upto in range(1, len(parts) + 1):
                with contextlib.suppress(FileExistsError):
                    system.raw_folder(folder + SEP + SEP.join(parts[:upto]))
        for name in FILES:
            parent, _, last = name.rpartition("/")
            system.raw_create(
                folder + SEP + parent.replace("/", SEP) if parent else folder, last, "p/" + ascii(name)[1:-1]
            )
        deep, present = folder + SEP + "elsewhere" + SEP + "deep", folder + SEP + "present"
        links["link"] = tried(system.link, folder + SEP + "link", deep)
        links["hard"] = tried(os.link, present, folder + SEP + "hard")
        links["file-symlink"] = tried(os.symlink, present, folder + SEP + "filelink")
        links["dangling"] = tried(os.symlink, folder + SEP + "missing", folder + SEP + "dangling")
        links["loop"] = tried(os.symlink, folder + SEP + "loop", folder + SEP + "loop")
        links["device-link"] = tried(os.symlink, DEVICES + "nul" if WINDOWS else "/dev/null", folder + SEP + "nullink")
        if WINDOWS:
            links["folder-symlink"] = tried(os.symlink, deep, folder + SEP + "dirlink", target_is_directory=True)
            # To the pipe of make_shapes, through the share: a link on this disk that leads off it.
            pipes = "\\\\localhost\\pipe"
            links["pipe-link"] = tried(os.symlink, pipes + SEP + self.root.rpartition(SEP)[2], folder + "\\pipelink")
            links["pipe-folder-link"] = tried(os.symlink, pipes, folder + "\\pipedir", target_is_directory=True)
        else:
            links["fifo"] = tried(os.mkfifo, folder + SEP + "fifo")
        cases = [(key, written.replace("/", SEP)) for key, written, where in PATHS if here(where)]
        if WINDOWS:
            cases.append(OTHER_SEPARATOR)
        for key, written in cases:
            made = links.get(NEEDS.get(key, ""), "ok")
            if made == "ok":
                self.cases["paths"][key] = {"written": written, **self.seen(folder + SEP + written)}
            else:
                self.cases["paths"][key] = {"written": written, "skipped": f"{NOT_MEASURED}: no link ({made})"}
        self.listing(folder)

    def make_names(self) -> None:
        system, folder = self.system, self.root + SEP + "n"
        system.raw_folder(folder)
        names = self.cases["names"]
        cases = [(key, name) for key, name, where in NAMES if here(where)]
        for key, name in cases:
            names[key] = {"name": name, "own": key, "raw": tried(system.raw_create, folder, name, key)}
        held = {}
        for entry in self.listing(folder):
            with contextlib.suppress(Exception):
                held[system.raw_read(folder, entry)] = entry
        for key, name in cases:
            record = names[key]
            record["listed"] = "exact" if held.get(key) == name else "as:" + held[key] if key in held else "absent"
            record.update(self.seen(folder + SEP + name))
        if not WINDOWS:
            return
        made = self.root + SEP + "c"
        system.raw_folder(made)
        for at, (key, name) in enumerate(cases):
            alone = made + SEP + str(at)
            system.raw_folder(alone)
            record = names[key]
            try:
                record["bare"] = system.full(name)
            except Exception as error:
                record["bare"] = code(error)
            record["made"] = system.make(alone + SEP + name, key)
            record["made_listed"] = system.raw_listing(alone)

    def make_lengths(self) -> None:
        system, folder = self.system, self.root + SEP + "l"
        system.raw_folder(folder)
        cases = [(key, name, folder, folder) for key, name in LENGTHS]
        lengths = self.cases["lengths"]
        if WINDOWS:
            if width(folder) > 120:
                raise Refused(f"{folder} is too long to measure the limit of a path: give a shorter --dir")
            totals = (LIMIT + 2, LIMIT + 1, LIMIT)
            cases += [(f"path-{total}", "p" * (total - width(folder) - 1), folder, folder) for total in totals]
            self.long, self.edge = cases[-3][1], cases[-1][1]
            for total in (FOLDER_LIMIT, FOLDER_LIMIT + 1, FOLDER_LIMIT + 2):
                self.creates[f"folder-{total}"] = system.make_folder(folder + SEP + "d" * (total - width(folder) - 1))
            for total in (LIMIT, LIMIT + 1):
                self.creates[f"file-{total}"] = system.make(folder + SEP + "f" * (total - width(folder) - 1), "made")
            # A folder asked by its short name: the text is shorter than the path the system names the file by.
            there = folder + SEP + SHORT_FOLDER
            system.raw_folder(there)
            asked = folder + SEP + system.short_name(there)
            for total in totals[1:]:
                names = {"named": "n" * (total - width(there) - 1), "given": "g" * (total - width(asked) - 1)}
                for which, name in names.items():
                    if asked == there:
                        lengths[f"alias-{which}-{total}"] = {"skipped": f"{NOT_MEASURED}: no short names here"}
                    else:
                        cases.append((f"alias-{which}-{total}", name, there, asked))
            # How long these names are differs with the folder, so a record holds their keys in their place.
            self.swaps += [(name, "{" + key + "}") for key, name, _, _ in cases[len(LENGTHS) :]]
        for key, name, there, _ in cases:
            lengths[key] = {"own": "l/" + key, "units": width(name), "bytes": len(name.encode())}
            lengths[key]["raw"] = tried(system.raw_create, there, name, "l/" + key)
        listed = {there: self.listing(there) for there in {there for _, _, there, _ in cases}}
        for key, name, there, asked in cases:
            lengths[key]["listed"] = "exact" if name in listed[there] else "absent"
            lengths[key]["path"] = width(asked + SEP + name)
            lengths[key].update(self.seen(asked + SEP + name))

    def make_shapes(self) -> None:
        found = {"": "ok", "share": "ok", "pipe": "ok", "mapped": "ok", "volume": "ok"}
        found.update({"share and pipe": "ok", "pipe-link": "ok", "pipe-folder-link": "ok"})
        pipe, mapped, volume = self.root.rpartition(SEP)[2], "", ""
        if WINDOWS:
            drive = self.root[:2]
            share = "\\\\localhost\\" + drive[0] + "$"
            kind = self.system.look(share + self.inside[2:])["kind"]
            found["share"] = "ok" if kind == "dir" else f"the share of the drive gives {kind}"
            made = tried(self.system.pipe, pipe)
            found["pipe"] = "ok" if made == "ok" else f"no pipe ({made})"
            found["share and pipe"] = found["pipe"] if found["pipe"] != "ok" else found["share"]
            for link in ("pipe-link", "pipe-folder-link"):
                made = self.links[link]
                found[link] = found["share and pipe"] if made == "ok" else f"no link ({made})"
            mapped = self.system.mapped(drive) or ""
            if not mapped:
                found["mapped"] = f"no drive letter stands for {share} (net use Z: {share})"
            try:
                volume = self.system.volume(drive)
            except OSError as error:
                found["volume"] = f"no name of the volume ({code(error)})"
            if mapped:
                self.swaps.insert(0, (mapped + self.root[2:], "{mapped}{rooted}"))
            if volume:
                self.swaps.insert(0, (volume, "{volume}"))
        asked = shapes(self.inside, self.long, pipe, mapped, volume, self.edge)
        # How long these runs of dots are differs with the folder, so a record holds a word in their place.
        runs = {dots.group() for _, text, _ in asked if (dots := re.search(r"(\.\\){9,}\\?(?=present$)", text))}
        self.swaps += [(run, "{dots}") for run in sorted(runs, key=len, reverse=True)]
        for key, text, needs in asked:
            if found[needs] == "ok":
                self.cases["shapes"][key] = {**self.seen(text), "pipe": "pipe" in needs}
            else:
                self.cases["shapes"][key] = {"skipped": f"{NOT_MEASURED}: {found[needs]}"}

    def make_aliases(self) -> None:
        system, folder = self.system, self.root + SEP + "a"
        system.raw_folder(folder)
        aliases = self.cases["aliases"]
        for at, (key, stored, asked) in enumerate(ALIASES):
            alone = folder + SEP + str(at)
            system.raw_folder(alone)
            system.raw_create(alone, stored, "a/" + key)
            aliases[key] = {"folder": alone, "stored": stored, "asked": asked, "own": "a/" + key}
            aliases[key].update(self.seen(alone + SEP + asked))
        if not WINDOWS:
            return
        alone = folder + SEP + "short"
        system.raw_folder(alone)
        system.raw_create(alone, SHORT_FILE, "a/short")
        short = system.short_name(alone + SEP + SHORT_FILE)
        if short == SHORT_FILE:
            aliases["short"] = {"skipped": f"{NOT_MEASURED}: this volume makes no short names"}
        else:
            aliases["short"] = {"folder": alone, "stored": SHORT_FILE, "asked": short, "own": "a/short"}
            aliases["short"].update(self.seen(alone + SEP + short))
        alone = folder + SEP + "short-folder"
        system.raw_folder(alone)
        system.raw_folder(alone + SEP + SHORT_FOLDER)
        system.raw_create(alone + SEP + SHORT_FOLDER, "inner", "a/short-folder")
        short = system.short_name(alone + SEP + SHORT_FOLDER)
        if short == SHORT_FOLDER:
            aliases["short-folder"] = {"skipped": f"{NOT_MEASURED}: this volume makes no short names"}
        else:
            record = {"folder": alone + SEP + SHORT_FOLDER, "stored": "inner", "asked": short + SEP + "inner"}
            aliases["short-folder"] = {**record, "own": "a/short-folder", **self.seen(alone + SEP + record["asked"])}

    def create_by_alias(self) -> None:
        """Last, because it changes what is there: a program creating a file under the other spelling."""
        for record in self.cases["aliases"].values():
            if "skipped" not in record:
                record["create"] = self.system.make(record["text"], "new")
                record["after"] = sorted(self.system.raw_listing(record["folder"]))

    def reference(self, record: dict[str, Any]) -> dict[str, Any]:
        r"""What Rust is to reach: on Windows what the ``\\?\`` form of the full path names, whatever its length.

        Rust's standard library puts a long path into that form itself, so it does not stop at MAX_PATH.
        """
        if "exact" in record and not record["text"].startswith((VERBATIM, NT_FORM)):
            return record["exact"]
        return record["look"]

    def ask_rust(self) -> None:
        if not self.view:
            self.notes["rust"] = f"{NOT_MEASURED}: no program was given (--view)"
            return
        records = [record for _, record in self.records()]
        asked = [(record["text"], self.reference(record)["kind"] == "file") for record in records]
        views = rust_views(self.view, self.root, asked, list(self.listings))
        for record, view in zip(records, views):
            record["rust"] = view
            for name in ("absolute", "real"):
                if name in view:
                    view[name + "_said"] = self.said(record, view[name])
        for listed, view in zip(self.listings.values(), views[len(records) :]):
            listed["rust"] = view
        self.notes["rust"] = "asked"

    def claim(self, name: str, says: str, broken: list[str], checked: int) -> None:
        least = LEAST[name][0 if WINDOWS else 1 if MAC else 2]
        held = {"claim": name, "says": says, "holds": not broken, "checked": checked, "least": least, "broken": broken}
        self.claims.append(held)

    def settle(self, partial: bool) -> bool:
        """Whether every claim held. One that checked fewer cases than it must is broken, unless the run is partial."""
        for claim in self.claims:
            if not partial and claim["checked"] < claim["least"]:
                claim["broken"].append(f"only {claim['checked']} checked, and at least {claim['least']} must be")
            claim["holds"] = not claim["broken"]
        return all(claim["holds"] for claim in self.claims)

    def check_windows(self) -> None:
        records = self.records()
        broken, checked = [], 0
        for key, record in records:
            if record["full"] is None or record["text"].startswith((VERBATIM, NT_FORM)) or not self.fits(record):
                continue
            checked += 1
            if not same(record["exact"], record["look"]):
                broken.append(f"{key}: the text gives {record['look']}, its full path as written {record['exact']}")
        self.claim(
            "open-follows-full-path",
            "A program that opens a text not yet in the \\\\?\\ or the \\??\\ form, which is within the limit of a "
            "path as the-path-limit counts it and whose full path is too, reaches what the \\\\?\\ form of "
            "GetFullPathNameW(text) names: the same file or folder, the same error, or a device both ways, also "
            "under a device path.",
            broken,
            checked,
        )
        broken, checked = [], 0
        for key, record in self.cases["lengths"].items():
            if "skipped" in record or record["raw"] != "ok" or record["listed"] != "exact":
                continue
            checked += 1
            if record["exact"].get("mark") != record["own"]:
                broken.append(f"{key}: the \\\\?\\ form gives {record['exact']}")
            if self.fits(record) != (record["look"].get("mark") == record["own"]) or record["look"]["kind"] == "device":
                broken.append(f"{key}: {record['path']} units, and the plain path gives {record['look']}")
        for key, record in self.cases["shapes"].items():
            if "skipped" in record or not re.search(r"^relative-(long|past-limit)$|-2\d\d$", key):
                continue
            checked += 1
            own = {"relative-long": "l/path-261", "last-dot-260": "l/path-259", "last-space-260": "l/path-259"}
            own = own.get(key, "p/present")
            if record["exact"].get("mark") != own:
                broken.append(f"{key}: the \\\\?\\ form of the full path gives {record['exact']}")
            if self.fits(record) != (record["look"].get("mark") == own):
                broken.append(f"{key}: {self.joined(record['text'])} units, and the text gives {record['look']}")
        for key, made in self.creates.items():
            checked += 1
            kind, _, total = key.partition("-")
            fitting = self.long_paths or int(total) <= (FOLDER_LIMIT if kind == "folder" else LIMIT)
            if (made == ("ok" if kind == "folder" else "file")) != fitting:
                broken.append(f"{key}: creating it by a plain text of {total} units gives {made}")
        self.claim(
            "the-path-limit",
            f"A file that is there is opened through the \\\\?\\ form also where its path is past the limit (the "
            f"longest here is a name of 255 units in the folder of the run). By a plain text it is opened when long "
            f"paths are on for the process, or when the text is at most {LIMIT} units long together with what "
            "Windows puts before it (the current folder for a relative text and for C:name, the drive for a text "
            "that starts with one \\\\, nothing for a full path, for a share and for \\\\.\\), counted before `.` "
            "and `..` are taken out of it and before a last dot or space is dropped. It is not opened otherwise, "
            "even where its full path is short. The path the system names the file by does not count: a text that "
            "fits through the short name of a folder opens a file whose own path is past the limit. By a plain "
            f"full path a file is created up to {LIMIT} units and a folder up to {FOLDER_LIMIT}, and with long "
            "paths on both beyond that.",
            broken,
            checked,
        )
        broken, checked = [], 0
        for key, record in records:
            if record["full"] != record["text"] or not on_a_drive(record["text"]) or record.get("remote"):
                continue
            if record.get("linked"):
                continue
            checked += 1
            found = (record["look"]["kind"], record["exact"]["kind"], record.get("made"))
            if "device" in found:
                broken.append(f"{key}: GetFullPathNameW leaves the text as it is, and it is a device: {found}")
        self.claim(
            "unchanged-text-is-no-device",
            "A full path on a disk of this computer (a drive letter that GetDriveTypeW does not call remote), in "
            "which no name is a link (a reparse point, for GetFileAttributesW), that GetFullPathNameW leaves as it "
            "is never opens or creates a device. A link leads where it says, also off the disk: a symlink to "
            "\\\\localhost\\pipe\\<name>, and a name under a folder symlink to \\\\localhost\\pipe, open that pipe "
            "(pipe-link and pipe-folder-link in the shapes). (A text that starts with \\\\ can be a device too, "
            "also one that is left as it is: see the shapes for \\\\.\\, \\\\?\\ and the pipe of a server. A drive "
            "letter that stands for a share is a share: see the shapes for a mapped drive.)",
            broken,
            checked,
        )
        broken, checked = [], 0
        for key, record in self.cases["names"].items():
            name = record["name"]
            if record["full"] != record["text"] or ":" in name or not on_a_drive(record["text"]):
                continue
            if record.get("remote"):
                continue
            if record["listed"] == "exact" and self.fits(record):
                checked += 1
                if record["look"].get("mark") != key:
                    broken.append(f"{key}: the file is there under this name, and opening it gives {record['look']}")
            if record["made"] == "file":
                checked += 1
                if record["made_listed"] != [name]:
                    broken.append(f"{key}: created under this name, the folder holds {record['made_listed']!r}")
        self.claim(
            "unchanged-name-is-kept",
            "A name without a colon, in a folder on a disk of this computer (the run refuses a folder that the "
            "system names as a share, or whose drive letter GetDriveTypeW calls remote), that GetFullPathNameW "
            "leaves as it is: when the folder lists exactly that name and the path is within the limit, opening it "
            "opens that file; created in an empty folder, it is listed as exactly that name. (Another spelling of "
            "a name that is there is left as it is too, and opens that other file: see the aliases. Through a "
            "share it is not so, with a drive letter for it or without: see share-aux and mapped-aux in the "
            "shapes.)",
            broken,
            checked,
        )
        broken, checked = [], 0
        for key, record in self.cases["names"].items():
            if record["full"] == record["text"] or record["listed"] != "exact":
                continue
            checked += 1
            if record["look"].get("mark") == key:
                broken.append(f"{key}: GetFullPathNameW changes the text, and the file of this name is still reached")
        self.claim(
            "changed-text-is-another-name",
            "A file whose name GetFullPathNameW changes is not reached by that name: refusing the name loses nothing.",
            broken,
            checked,
        )

    def check_posix(self) -> None:
        broken, checked = [], 0
        for key, record in self.cases["names"].items():
            if record["raw"] != "ok":
                continue
            checked += 1
            if record["look"].get("mark") != key:
                broken.append(f"{key}: created, and opening it gives {record['look']}")
            if not MAC and record["listed"] != "exact":
                broken.append(f"{key}: created, and the folder lists it as {record['listed']}")
        self.claim(
            "a-name-is-kept",
            "A file the system creates is opened by the name it was created with; on Linux the folder lists that "
            "name byte for byte.",
            broken,
            checked,
        )

    def check_aliases(self) -> None:
        broken, checked = [], 0
        exists = "E80" if WINDOWS else "EEXIST"
        for key, record in self.cases["aliases"].items():
            if "skipped" in record:
                continue
            checked += 1
            look, stored, asked = record["look"], record["stored"], record["asked"].rpartition(SEP)[2]
            after, named = record["after"], self.short(self.bare(look.get("named")))
            there = self.short(record["folder"] + SEP + stored)
            if look["kind"] == "file":
                if (look.get("mark"), named, record["create"], after) != (record["own"], there, exists, [stored]):
                    broken.append(f"{key}: opens {look}, creating gives {record['create']}, then there is {after!r}")
            elif (look["kind"] in REACHED, record["create"], after) != (False, "file", sorted([stored, asked])):
                broken.append(f"{key}: opens {look}, creating gives {record['create']}, then there is {after!r}")
        self.claim(
            "another-spelling-is-that-file-or-none",
            "Another spelling of a name that is there (another case, another form, a short name of the file or of "
            "its folder) either opens that file, and then the system names the file by the whole path as it is "
            "there, refuses to create the other spelling and keeps one name in the folder; or it opens nothing, and "
            "creating it makes a second file.",
            broken,
            checked,
        )

    def check_named(self) -> None:
        broken, checked = [], 0
        listed: dict[str, Any] = {}
        for key, record in self.records():
            look = record["look"]
            named = look.get("named")
            if named is None:
                continue
            checked += 1
            parts = named.split("/")
            folder, _, last = named.rpartition(SEP)
            if folder not in listed:
                try:
                    listed[folder] = self.system.raw_listing(folder)
                except Exception as error:
                    listed[folder] = code(error)
            if not WINDOWS and (not named.startswith("/") or "" in parts[1:] or "." in parts or ".." in parts):
                broken.append(f"{key}: the system names what is open {self.short(named)!r}")
            elif not agrees(look, self.system.look(named), False):
                broken.append(f"{key}: {self.short(named)!r} does not open what {record['text']!r} opens")
            elif (last.partition(":")[0] if WINDOWS else last) not in listed[folder]:
                broken.append(f"{key}: the last name of {self.short(named)!r} is not one its folder lists")
        self.claim(
            "the-system-names-what-is-open",
            "The path the system gives for an open file or folder opens that same file or folder, and its last name "
            "is one its folder lists"
            + (" (before the colon, for a stream)" if WINDOWS else "")
            + ("." if WINDOWS else "; it is a full path without `.`, `..` or an empty name."),
            broken,
            checked,
        )

    def check_python(self) -> None:
        broken, checked = [], 0
        for key, record in self.records():
            checked += 1
            allowed = {"entry": record.get("entry"), "pipe": record.get("pipe", False)}
            if not agrees(record["look"], record["python"], record["device"], python=True, **allowed):
                broken.append(f"{key}: the system gives {record['look']}, Python {record['python']}")
        for folder, listed in self.listings.items():
            checked += 1
            if listed["python"] != listed["raw"]:
                broken.append(f"{self.short(folder)}: the system lists {listed['raw']!r}, Python {listed['python']!r}")
        self.claim(
            "python-sees-what-the-system-does",
            "os.stat gives what the system gives for the same text: the file or the folder, by its number, or the "
            "error. Where the system reaches a file, open reads the words the system reads there; open is asked "
            "nowhere else. os.listdir gives the names the system lists. Where the system reaches a device, os.stat "
            "is held only to give no file and no folder. "
            + (
                "The same under a device path, which is a text GetFullPathNameW turns into \\\\.\\...: the errors "
                "differ there, and the record has what each gives, to the letter, but for a port or the console "
                "(\\\\.\\aux, \\\\.\\COM1, \\\\.\\con, \\\\.\\conin$): what those answer is of this computer, and "
                "the record says only that. The pipe this script makes, by its name and through a link, is a "
                "device for both. Where the system denies the open (E5, E32), os.stat may say what the folder lists "
                "under that name, without a number for it: the record has each such path. The system is asked "
                "through kernel32 in this same process."
                if WINDOWS
                else "Here both are the same system calls, asked twice: this says they are steady, and no more."
            ),
            broken,
            checked,
        )
        broken, checked = [], 0
        for key, record in self.records():
            if record["look"]["kind"] not in REACHED or not rooted(record["text"]):
                continue
            for name in ("realpath", "resolve"):
                checked += 1
                if record["paths"][name].get("reaches") != record["look"]["identity"]:
                    broken.append(f"{key}: {name} gives {record['paths'][name]}, and the text {record['look']}")
        self.claim(
            "python-realpath-keeps-the-file",
            "Where the system reaches a file or a folder under a text that is a full path (on Windows: one that "
            "starts with a drive letter and a separator, or with two separators; not \\rooted or C:name), "
            "os.path.realpath and Path.resolve give a path under which the system reaches that "
            "same file or folder. (What they give for another text, what abspath and Path.absolute give, and what "
            "all of them give for a text that reaches nothing, is in the record of each Python.)",
            broken,
            checked,
        )

    def check_rust(self) -> None:
        if not self.view:
            return
        broken, checked = [], 0
        for key, record in self.records():
            checked += 1
            rust, full = record["rust"], record.get("full")
            allowed = {"entry": record.get("entry"), "pipe": record.get("pipe", False)}
            if not agrees(self.reference(record), rust, record["device"], **allowed):
                broken.append(f"{key}: the system gives {self.reference(record)}, Rust {rust}")
            if full is not None and not record["text"].startswith(VERBATIM) and rust.get("absolute") != full:
                broken.append(f"{key}: the system makes {full!r} of the text, std::path::absolute {rust}")
        for folder, listed in self.listings.items():
            checked += 1
            if listed["rust"] != listed["raw"]:
                broken.append(f"{self.short(folder)}: the system lists {listed['raw']!r}, Rust {listed['rust']!r}")
        self.claim(
            "rust-sees-what-the-system-does",
            "fs::metadata gives what the system gives for the same text: the file or the folder, by its number, or "
            "the error. Where the system reaches a file, File::open reads the words the system reads there; it is "
            "asked nowhere else. fs::read_dir gives the names the system lists. Where the system reaches a device, "
            "fs::metadata is held only to give no file and no folder."
            + (
                " The system is here the \\\\?\\ form of the full path, also beyond the limit of a plain path. Under "
                "a device path, which is a text GetFullPathNameW turns into \\\\.\\..., the errors differ, and the "
                "record has what each gives, to the letter, but for a port or the console (\\\\.\\aux, \\\\.\\COM1, "
                "\\\\.\\con, \\\\.\\conin$): what those answer is of this computer, and the record says only that. "
                "The pipe this script makes, by its name and through a link, is a device for the system "
                "and a file that is not read for fs::metadata. Where the system denies the open (E5, E32), "
                "fs::metadata may say what the folder lists under that name, without a number for it: the record "
                "has each such path. std::path::absolute gives what GetFullPathNameW gives for a text not yet in "
                "the \\\\?\\ form."
                if WINDOWS
                else ""
            ),
            broken,
            checked,
        )
        broken, checked = [], 0
        for key, record in self.records():
            rust, reference = record["rust"], self.reference(record)
            if reference["kind"] in REACHED:
                checked += 1
                if rust.get("real_said", {}).get("reaches") != reference["identity"]:
                    broken.append(f"{key}: fs::canonicalize gives {rust}, and the system {reference}")
        self.claim(
            "rust-canonicalize-keeps-the-file",
            "Where the system reaches a file or a folder, fs::canonicalize gives a path under which the system "
            "reaches that same file or folder. (Where the system gives an error it mostly gives one too, but not "
            "always: the record has each path it gives then.)",
            broken,
            checked,
        )

    def check_identity(self) -> None:
        marks: dict[str, set[str]] = {}
        files: dict[str, set[str]] = {}
        places: dict[str, set[str]] = {}
        numbers: dict[str, set[str]] = {}
        for _, record in self.records():
            look, place = record["look"], record["python"].get("place")
            if look["kind"] not in REACHED:
                continue
            if look.get("mark") is not None:
                marks.setdefault(look["mark"], set()).add(look["identity"])
                files.setdefault(look["identity"], set()).add(look["mark"])
            if place is not None:
                places.setdefault(look["identity"], set()).add(place)
                numbers.setdefault(place, set()).add(look["identity"])
        broken = [
            f"the file {mark!r} has the numbers {sorted(found)}" for mark, found in marks.items() if len(found) > 1
        ]
        broken += [f"one number is the files {sorted(found)!r}" for found in files.values() if len(found) > 1]
        broken += [
            f"one number of the system is {sorted(found)} for os.stat" for found in places.values() if len(found) > 1
        ]
        broken += [
            f"one number of os.stat is {sorted(found)} for the system" for found in numbers.values() if len(found) > 1
        ]
        self.claim(
            "one-file-one-identity",
            "On the disk of this run, two paths reach the same file exactly when the system gives them the same "
            "volume and file number, and two paths have the same number for the system exactly when they have the "
            "same st_dev and st_ino.",
            broken,
            len(files) + len(places),
        )

    def summary(self) -> dict[str, Any]:
        """What this system did, without what differs from one computer to the next.

        That is the folder, the drive and the numbers of files.
        """

        def full(record: dict[str, Any]) -> str:
            if record["full"] is None:
                return "none"
            return "same" if record["full"] == record["text"] else self.short(record["full"]) or ""

        def line(record: dict[str, Any], *more: str) -> dict[str, Any]:
            look = record["look"]
            found = {"open": self.outcome(record, look)}
            if "named" in more:
                found["named"] = self.short(self.one_name(look.get("named"))) or "none"
            if WINDOWS:
                found["full"] = full(record)
                exact = record.get("exact")
                found["exact"] = "none" if exact is None else self.outcome(record, exact)
            return found

        names: dict[str, Any] = {}
        for key, record in self.cases["names"].items():
            names[key] = {"raw": record["raw"], "listed": record["listed"], **line(record)}
            if WINDOWS:
                bare = "same" if record["bare"] == self.inside + SEP + record["name"] else self.short(record["bare"])
                left = record["made_listed"]
                if record["made"] == "file":
                    made = "exact" if left == [record["name"]] else "as:" + "|".join(left)
                else:
                    made = LOCAL if of_this_computer(record.get("full")) else record["made"]
                    made += " leaving " + "|".join(left) if left else ""
                names[key].update(bare=bare, create=made)
        found: dict[str, Any] = {"names": names}
        for section in ("paths", "shapes", "aliases", "lengths"):
            found[section] = {}
            for key, record in self.cases[section].items():
                if "skipped" in record:
                    found[section][key] = record["skipped"]
                elif section == "lengths":
                    found[section][key] = {"raw": record["raw"], "listed": record["listed"], **line(record)}
                    if WINDOWS:
                        del found[section][key]["full"]
                elif section == "aliases":
                    after = "|".join(record["after"])
                    more = {"asked": record["asked"], "create": record["create"], "after": after}
                    found[section][key] = {**more, **line(record, "named")}
                else:
                    found[section][key] = line(record, "named")
                    if section == "shapes":
                        found[section][key]["text"] = self.short(record["text"])
        if WINDOWS:
            found["creates"] = dict(self.creates)
        optional = {*NEEDS.values(), "pipe-link", "pipe-folder-link"}
        found["links"] = {
            key: made if made == "ok" or key not in optional else f"{NOT_MEASURED}: {made}"
            for key, made in self.links.items()
        }
        there = self.listings[self.inside]["raw"]
        found["listed"] = {
            key: ("yes" if LINKS[key] in there else "no") if made == "ok" else f"{NOT_MEASURED}: {made}"
            for key, made in self.links.items()
        }
        found["rust"] = self.rust_facts()
        partial = not_measured(found)
        found["checked"] = (
            f"{NOT_MEASURED}: fewer were, because the run is partial"
            if partial
            else {claim["claim"]: claim["checked"] for claim in self.claims}
        )
        return found

    def rust_facts(self) -> Any:
        """Where Rust's standard library gives something else than the plain text and the plain open."""
        if not self.view:
            return self.notes["rust"]
        absolute, real, opened = {}, {}, {}
        for key, record in self.records():
            rust, look = record["rust"], record["look"]
            said = rust.get("absolute_said", {}).get("says", rust.get("absolute_error"))
            if said != "same":
                absolute[key] = said
            said = rust.get("real_said", {}).get("says", rust.get("real_error"))
            if rust.get("real") is not None and self.one_name(rust["real"]) == self.one_name(look.get("named")):
                said = "named"
            kind = look["kind"]
            if of_this_computer(record.get("full")):
                said = LOCAL if "real" not in rust or self.local(rust["real"]) else said
                kind = LOCAL if kind not in REACHED else kind
            if said not in ("named", kind):
                real[key] = said
            if not self.alike(record, rust):
                opened[key] = self.outcome(record, rust)
        return {"absolute": absolute, "real": real, "open": opened}

    def python_facts(self) -> dict[str, Any]:
        """Where os.stat gives something else than the open, and a path function something else than its text."""
        facts: dict[str, Any] = {"os.stat": {}, **{name: {} for name in PYTHON_PATHS}}
        for key, record in self.records():
            if not self.alike(record, record["python"], python=True):
                facts["os.stat"][key] = self.outcome(record, record["python"])
            for name, said in record["paths"].items():
                says = said["says"]
                # These three open what they are asked about, and a port or the console answers as it does here.
                if name in OPENING and self.went(record, said):
                    says = LOCAL
                if says != "same":
                    facts[name][key] = says
        return facts

    def go(self) -> dict[str, Any]:
        self.aliases_of_the_folder()
        self.system.raw_folder(self.inside)
        os.chdir(self.inside)
        self.make_paths()
        self.make_names()
        self.make_lengths()
        try:
            self.make_shapes()
            self.make_aliases()
            self.ask_rust()
        finally:
            if WINDOWS:
                self.system.close_pipes()
        self.create_by_alias()
        go_on()
        if WINDOWS:
            self.check_windows()
        else:
            self.check_posix()
        self.check_aliases()
        self.check_named()
        self.check_python()
        self.check_rust()
        self.check_identity()
        return {
            **self.cases,
            "listings": {self.short(folder): listed for folder, listed in self.listings.items()},
            "links": self.links,
            "notes": self.notes,
            "summary": self.summary(),
            "python_facts": self.python_facts(),
        }


def unmeasured(summary: dict[str, Any]) -> set[str]:
    """The cases a summary could not measure, as the facts of Rust and Python name them."""
    return {
        f"{section}:{key}"
        for section in SECTIONS
        for key, line in summary[section].items()
        if isinstance(line, str) and line.startswith(NOT_MEASURED)
    }


def not_measured(summary: dict[str, Any]) -> list[str]:
    """What this run could not measure. With one such line the run is partial."""
    lines = [
        f"{section}.{key}: {line}"
        for section in (*SECTIONS, "links")
        for key, line in summary[section].items()
        if isinstance(line, str) and line.startswith(NOT_MEASURED)
    ]
    if isinstance(summary["rust"], str):
        lines.append("rust: " + summary["rust"])
    return lines


def differences(known: Any, found: Any, where: str, compared: list[int], without: set[str]) -> list[str]:
    """Where ``found`` is not what is ``known``, leaving out only what this run could not measure.

    What a record says was not measured is a difference like any other: a record is of a whole run.
    """
    if isinstance(found, str) and found.startswith(NOT_MEASURED):
        return []
    if isinstance(known, dict) and isinstance(found, dict):
        lines = []
        for key in sorted({*known, *found} - without):
            lines += differences(known.get(key), found.get(key), f"{where}{key}.", compared, without)
        return lines
    compared[0] += 1
    return [] if known == found else [f"{where.rstrip('.')}: recorded {known!r}, now {found!r}"]


def as_recorded(run: Run, folder: str, result: dict[str, Any]) -> str:
    """Compares with what is recorded, and says what is recorded: this system and this Python, or less."""
    system, version = result["system"]["key"], result["python"]["version"]
    try:
        known = json.loads(Path(folder, system + ".json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return f"nothing is recorded for {system}"
    compared = [0]
    without = unmeasured(result["summary"])
    broken = differences(known["summary"], result["summary"], "", compared, without)
    of_the_system = compared[0]
    facts = known.get("python", {}).get(version)
    if facts is not None:
        broken += differences(facts, result["python_facts"], f"python {version}.", compared, without)
    says = f"This system does what is recorded for {system}" + ("." if facts is None else f" and Python {version}.")
    run.claim("as-recorded", says, broken, of_the_system)
    return (
        "this system and this Python" if facts is not None else f"nothing is recorded for Python {version} on {system}"
    )


def write_record(folder: str, result: dict[str, Any]) -> None:
    """Writes what this system did in a whole run; what other Pythons did on it stays in the file."""
    system, version = result["system"]["key"], result["python"]["version"]
    Path(folder).mkdir(parents=True, exist_ok=True)
    file = Path(folder, system + ".json")
    pythons = json.loads(file.read_text(encoding="utf-8"))["python"] if file.is_file() else {}
    pythons[version] = result["python_facts"]
    known = {"system": system, "summary": result["summary"], "python": pythons}
    file.write_text(json.dumps(known, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def plain(text: str) -> str:
    return "".join(letter if " " <= letter <= "~" else ascii(letter)[1:-1] for letter in text)


def table(result: dict[str, Any]) -> list[str]:
    """What this system did as lines of plain ASCII, for a log."""
    summary, folder = result["summary"], result["notes"]["folder"]
    lines = ["system: " + ", ".join(f"{key} {value}" for key, value in result["system"].items())]
    lines.append("python: " + result["python"]["version"] + " (" + result["python"]["full"].split()[0] + ")")
    if folder["alias"]:
        lines.append(f"the folder was given by an alias: {folder['given']}, which the system names {folder['named']}")
    heads = {
        "names": "names (raw: created as written; open, full, create: a program asking by the full path; bare: by "
        "the name alone)",
        "paths": "paths",
        "lengths": "the longest names and paths (open: by the plain path; exact: by the \\\\?\\ form)",
        "shapes": "other shapes of a text, asked from {dir}" + SEP + "p",
        "aliases": "another spelling of a name that is there (create: a program creating the other spelling)",
    }
    for section in SECTIONS:
        lines += ["", heads[section]]
        for key, line in summary[section].items():
            name = result[section][key].get("name", result[section][key].get("written"))
            shown = key if name is None else f"{key} {name!a}"
            rest = line if isinstance(line, str) else "  ".join(f"{column} {value}" for column, value in line.items())
            lines.append(f"  {shown:<34} {rest}")
    lines += ["", "links: " + ", ".join(f"{key} {note}" for key, note in summary["links"].items())]
    if summary.get("creates"):
        made = ", ".join(f"{key} {note}" for key, note in summary["creates"].items())
        lines += ["", "created by a plain full path of so many units: " + made]
    views = [("rust (where it differs from the text and the plain open)", summary["rust"])]
    views.append(
        (f"python {result['python']['version']} (where a path function changes the text)", result["python_facts"])
    )
    for head, facts in views:
        lines += ["", head + (": " + facts if isinstance(facts, str) else "")]
        if not isinstance(facts, str):
            lines += [f"  {name:<16} {key:<34} {said}" for name, found in facts.items() for key, said in found.items()]
    return [plain(line) for line in [*lines, ""]]


def leftovers(parent: str, system: Any) -> list[str]:
    """The folders in ``parent`` that an oracle made and that no running oracle holds. Ask it inside the gate."""
    found = sorted(str(path) for path in Path(parent).glob(PREFIX + "*") if path.is_dir() and not path.is_symlink())
    return [path for path in found if not system.running(path) and os.path.lexists(path)]


@contextlib.contextmanager
def gated(system: Any, parent: str) -> Iterator[str]:
    gate = system.gate(parent)
    try:
        yield "taken" if gate is not None else f"not taken in {GATE_SECONDS} seconds"
    finally:
        if gate is not None:
            system.free(gate)


def born(system: Any, parent: str) -> tuple[str, Any, list[str], dict[str, str]]:
    """A new folder in ``parent`` with this process's hold on it, and the folders there that no running oracle holds.

    Last comes what became of the two locks: without them another run may take this folder for one left behind.
    """
    with gated(system, parent) as gate:
        earlier = leftovers(parent, system)
        root, held, locks = tempfile.mkdtemp(prefix=PREFIX, dir=parent), None, {"gate": gate}
        try:
            held = system.hold(root)
            locks["hold"] = "held"
        except OSError as error:
            locks["hold"] = f"not held: {code(error)}"
    return root, held, earlier, locks


def key_of(facts: dict[str, Any], run: Run) -> str:
    """The name of the record: the system, the file system, whether case tells names apart, and long paths."""
    kind = re.sub("[^a-z0-9]+", "-", str(facts.get("file_system", "unknown")).lower()).strip("-")
    case = run.cases["aliases"].get("case", {}).get("look", {}).get("kind")
    parts = [facts["base"], kind, "caseless" if case == "file" else "cased"]
    if WINDOWS:
        parts.append("longpaths-on" if run.long_paths else "longpaths-off")
    return "-".join(parts)


def run(args: argparse.Namespace, result: dict[str, Any]) -> None:
    system: Any = Windows() if WINDOWS else Posix()
    parent = os.path.abspath(args.dir) if args.dir else tempfile.gettempdir()
    root, held, before = None, None, os.getcwd()
    try:
        encoding = sys.getfilesystemencoding()
        if not WINDOWS and encoding.lower().replace("-", "") != "utf8":
            raise Refused(f"this Python takes file names as {encoding}, not as UTF-8: run it with -X utf8")
        if WINDOWS and not on_a_drive(parent.rstrip(SEP) + SEP):
            raise Refused(f"{parent} is not under a drive letter: give another --dir")
        root, held, result["left_by_earlier_runs"], result["locks"] = born(system, parent)
        given, root = root, system.home(root)
        programs = (args.view, f"{args.view}.exe") if args.view else ()
        view = next((path for path in programs if Path(path).is_file()), None)
        if args.view and not view:
            raise Refused(f"--view {args.view} is not a program")
        made = Run(root, view, system, given)
        result["folder"] = root
        result["system"] = system.facts(root)
        made.long_paths = result["system"].get("long_paths", True)
        result.update(made.go())
        result["system"]["key"] = key_of(result["system"], made)
        result["summary"], result["python_facts"] = strict(result["summary"]), strict(result["python_facts"])
        result["not_measured"] = not_measured(result["summary"])
        result["partial"] = bool(result["not_measured"])
        if args.recorded:
            result["recorded"] = as_recorded(made, args.recorded, result)
        every = made.settle(result["partial"])
        result["claims"] = made.claims
        sound = all(claim["holds"] for claim in made.claims if claim["claim"] != "as-recorded")
        result["record_written"] = bool(args.record) and sound and not result["partial"]
        if result["record_written"]:
            write_record(args.record, result)
        result["verdict"] = (
            "a claim is broken"
            if not every
            else f"the run is partial: every claim held; not measured: {len(result['not_measured'])}"
            if result["partial"]
            else "every claim held"
        )
    except BaseException as error:
        result["verdict"] = f"the run was stopped by {error}" if isinstance(error, Stopped) else "the run failed"
        result["error"] = (
            f"refused: {error}\n"
            if isinstance(error, Refused)
            else "".join(traceback.format_exception(type(error), error, error.__traceback__))
        )
    finally:
        left = []
        with contextlib.suppress(OSError):
            os.chdir(before)
        if root is not None:
            try:
                with gated(system, parent) as gate:
                    result.setdefault("locks", {})["gate at the end"] = gate
                    if held is not None:
                        system.free(held)
                    system.wipe(root)
            except BaseException as error:
                left.append(f"{code(error)}: {error}")
            if os.path.lexists(root):
                left.append(root)
        result["left_behind"] = left


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default="mimvox-path-oracle.json", help="the one file the results are written to")
    parser.add_argument("--dir", help="make the files in a new folder here, not under the temporary folder")
    parser.add_argument("--view", help="the built program of crates/path-view, to ask Rust's standard library too")
    parser.add_argument("--recorded", help="a folder of what each system did before: this one must do the same")
    parser.add_argument("--record", help="write what this system did into this folder, for --recorded")
    parser.add_argument("--leftovers", action="store_true", help="only say which folders earlier runs left behind")
    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
        for name in ("out", "dir", "view", "recorded", "record"):
            if getattr(args, name):
                setattr(args, name, os.path.abspath(getattr(args, name)))
        if args.leftovers:
            system: Any = Windows() if WINDOWS else Posix()
            parent = args.dir or tempfile.gettempdir()
            with gated(system, parent):
                left = leftovers(parent, system)
            print("left by earlier runs: " + (plain(", ".join(left)) or "nothing"))
            return 1 if left else 0
        STOP.clear()
        on_a_signal(stop)
        version = f"{sys.version_info.major}.{sys.version_info.minor}"
        result: dict[str, Any] = {"oracle": 3, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        result["python"] = {"version": version, "full": sys.version, "names": sys.getfilesystemencoding()}
        result["platform"] = platform.platform()
        run(args, result)
        Path(args.out).write_text(json.dumps(strict(result), indent=1) + "\n", encoding="utf-8", newline="\n")
        if "summary" in result:
            print("\n".join(table(result)))
        for claim in result.get("claims", []):
            print(("held    " if claim["holds"] else "BROKEN  ") + f"{claim['claim']} ({claim['checked']} checked)")
            for line in claim["broken"]:
                print("          " + plain(line))
        for line in result.get("not_measured", []):
            print("not compared: " + plain(line))
        for lock, state in result.get("locks", {}).items():
            if state not in ("taken", "held"):
                print(
                    f"the lock {lock!r} was {state}: a run beside this one may take this run's folder for left behind"
                )
        if args.record and not result.get("record_written"):
            print(f"nothing is written to {args.record}: a record is of a whole run whose claims about the system held")
        left = [*result["left_behind"], *result.get("left_by_earlier_runs", [])]
        unasked = "not compared: the run did not get that far" if args.recorded else "not asked (--recorded)"
        recorded = result.get("recorded", unasked)
        print(f"{result['verdict']}; recorded: {recorded}; left behind: {plain(str(left or 'nothing'))}")
        print(f"written to {args.out}")
        if "error" in result:
            print(result["error"], file=sys.stderr)
            return 2
        if result["verdict"] == "a claim is broken" or left:
            return 1
        if result["partial"]:
            return 4
        return 3 if recorded.startswith("nothing") else 0
    except BaseException:
        traceback.print_exc()
        return 2
    finally:
        # The run has ended and said how: a signal that comes this late must not turn its exit code into "killed".
        on_a_signal(signal.SIG_IGN)


if __name__ == "__main__":
    sys.exit(main())
