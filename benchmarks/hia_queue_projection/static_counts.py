"""Static instruction and explicit frame-slot counts for the exact input ET_REL files."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def inventory(base, candidates):
    result = {}
    for directory, name, expected in (
        (base, "before", "3968eb0a362b63e1ff62216c37fec9a24668f151edab356c24c35d560a56c75d"),
        (base, "after", "8204256c9cdb66db5fdcd65ebf20d5c78adb9f6f5f1b4b0e0dfa35b97b9e04be"),
        (candidates, "select", "a1cf35392dc7a191eef947678bdc03a42284afedd553b4bed19f6a8728dfbaad"),
        (candidates, "mask", "39823b787aa9cd31f8b3428e2d2e8eafb47100cb718d26e7541070aa69fb8f54"),
    ):
        path = directory / (name + ".o")
        raw = path.read_bytes()
        if sha256(raw).hexdigest()!=expected:
            raise ValueError("object identity")
        dis = subprocess.check_output(["objdump","-dw","-Mintel","--no-show-raw-insn","--section=.text",path],
                                      env={**os.environ,"LC_ALL":"C"},text=True)
        lines = [s.split(":",1)[1].strip() for s in dis.splitlines() if re.match(r"^\s*[0-9a-f]+:\s",s)]
        if not lines or any("(bad)" in s for s in lines) or raw!=path.read_bytes():
            raise ValueError("disassembly")
        result[name] = dict(sha256=expected,bytes=len(raw),instructions=len(lines),
                            calls=sum(s.startswith("call ") for s in lines),
                            frame_mov=sum(bool(re.match(r"^mov\s.*\[(?:rbp|rsp)\b",s)) for s in lines))
    return result


if __name__=="__main__":
    print(json.dumps(inventory(*(Path(s) for s in sys.argv[1:])),sort_keys=True,indent=2))
