"""What oracle.py says about the folders of other runs, and what a signal does to it, tried on this computer.

    python beside.py --view <program>

Four runs at once in one folder must each end as a run alone does. The folder of an oracle that is still going must
not count as left behind, and must once that oracle is killed. A run that gets SIGTERM in the middle must stop, say
so, and leave nothing.
"""

from __future__ import annotations

import json
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import oracle

ORACLE = str(Path(__file__).with_name("oracle.py"))


def left(parent: str) -> int:
    return subprocess.run([sys.executable, ORACLE, "--leftovers", "--dir", parent], check=False).returncode


def ended(asked: list[str], out: Path, errors: int | None = None) -> int:
    return subprocess.run([*asked, str(out)], stdout=subprocess.DEVNULL, stderr=errors, check=False).returncode


def hold(parent: str) -> None:
    """Makes a folder the way a run does, says which, and keeps it until this process is killed."""
    system: oracle.Windows | oracle.Posix = oracle.Windows() if oracle.WINDOWS else oracle.Posix()
    print(oracle.born(system, parent)[0], flush=True)
    time.sleep(600)


def stopped(asked: list[str]) -> int:
    """A run that gets SIGTERM once its first files are made."""
    real = oracle.Run.make_names

    def make_names(self: oracle.Run) -> None:
        signal.raise_signal(signal.SIGTERM)
        real(self)

    oracle.Run.make_names = make_names
    return oracle.main(asked)


def main() -> int:
    more = sys.argv[1:]
    if more[:1] == ["--hold"]:
        hold(more[1])
        return 0
    if more[:1] == ["--stopped"]:
        return stopped(more[1:])
    alone = 0 if "--view" in more else 4
    with tempfile.TemporaryDirectory() as parent:
        asked = [sys.executable, ORACLE, "--dir", parent, *more, "--out"]
        runs = [
            subprocess.Popen([*asked, str(Path(parent, f"{at}.json"))], stdout=subprocess.DEVNULL) for at in range(4)
        ]
        at_once = [run.wait() for run in runs]
        print(f"four runs at once ended with {at_once}: {alone} is right", flush=True)
        going = subprocess.Popen([sys.executable, __file__, "--hold", parent], stdout=subprocess.PIPE, text=True)
        folder = going.stdout.readline().strip()
        beside = [left(parent), ended(asked, Path(parent, "beside.json"))]
        print(f"beside an oracle that is going, --leftovers and a run ended with {beside}: 0 and {alone} are right")
        going.kill()
        going.communicate()
        after = [left(parent), ended(asked, Path(parent, "after.json"))]
        print(f"after it was killed, --leftovers and a run ended with {after}: 1 and 1 are right", flush=True)
        Path(folder).rmdir()
        out = Path(parent, "stopped.json")
        stop = [ended([sys.executable, __file__, "--stopped", *asked[2:]], out, subprocess.DEVNULL), left(parent)]
        said = json.loads(out.read_text(encoding="utf-8"))["verdict"] if out.is_file() else "nothing"
        print(f"a run that got SIGTERM ended with {stop[0]} and said {said!r}; then --leftovers ended with {stop[1]}")
        print("2, 'the run was stopped by SIGTERM' and 0 are right", flush=True)
        whole = (at_once, beside, after, stop, said) == (
            [alone] * 4,
            [0, alone],
            [1, 1],
            [2, 0],
            "the run was stopped by SIGTERM",
        )
        return 0 if whole else 1


if __name__ == "__main__":
    sys.exit(main())
