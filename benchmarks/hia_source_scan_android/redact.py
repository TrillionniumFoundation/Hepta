"""Export successful records after replacing native process IDs by 1, 2 and 3."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run
from a64 import require

LOGS = ("jni-first.stdout", "direct.stdout", "jni-second.stdout")


def export(root, output):
    report = json.loads((root / "results.json").read_bytes())
    output.mkdir(mode=0o700, exist_ok=False)
    identities = []
    for i, filename in enumerate(LOGS):
        raw = (root / f"run-{i}.stdout").read_bytes()
        require(sha256(raw).hexdigest() == report["observations"]["runs"][i]["stdout_sha256"],
                "unmodified capture")
        _, pids = run.parse(raw, i != 1, report["chunks"], report["streams"], report["build"]["objects"])
        require(len(set(pids)) == 1, "one process per invocation")
        identities.append(pids[0])
        clean, count = re.subn(rb"(?m)^PROCESS [0-9]+$", f"PROCESS {i+1}".encode(), raw)
        require(count == len(pids), "all process rows")
        (output / filename).write_bytes(clean)
    require(len(set(identities)) == 3, "distinct invocations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observed", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    options = parser.parse_args()
    export(options.observed, options.out)
