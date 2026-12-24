"""An engine that only says which mode it runs in. ``<data>/says`` makes it say another one, or end at once;
``<data>/hello`` has more for its hello."""

import json
import os
import sys
from pathlib import Path


def send(message: dict) -> None:
    sys.stdout.write(json.dumps(message) + "\n")
    sys.stdout.flush()


def main() -> int:
    args = sys.argv[1:]
    data = Path(args[args.index("--data-dir") + 1])
    number = args[args.index("--commercial") + 1] if "--commercial" in args else None
    says = data / "says"
    runs_as = f"MVX-{int(number):07}" if number else "personal"
    if says.is_file():
        runs_as = says.read_text().strip()
    if runs_as == "refuses":
        sys.stderr.write("unrecognized arguments: --commercial\n")
        return 2
    with (data / "started").open("a") as starts:
        starts.write(f"{os.getpid()} {number}\n")
    if runs_as == "silent":
        sys.stdin.read()
        return 0
    if runs_as == "late":
        sys.stdin.readline()
        runs_as = f"MVX-{int(number):07}"
    commercial = runs_as != "personal"
    hello = {"version": "fake", "commercial": commercial, "licence": runs_as if commercial else None}
    if (data / "hello").is_file():
        hello |= json.loads((data / "hello").read_text())
    send({"event": "ready", "job": None, "data": hello})
    for line in sys.stdin:
        request = json.loads(line)
        with (data / "asked").open("a") as asked:
            asked.write(request["method"] + "\n")
        send({"id": request["id"], "result": hello if request["method"] == "hello" else {}})
        if request["method"] == "shutdown":
            return 0
    return 0


sys.exit(main())
