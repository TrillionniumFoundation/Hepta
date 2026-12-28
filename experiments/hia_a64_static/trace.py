"""Measure executable launches in a private Linux replay process tree."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()


def launches(log, roles):
    events = []
    for line in log.splitlines():
        if "execveat(" in line:
            raise ValueError("unsupported execveat")
        if "execve(" not in line:
            continue
        m = re.match(r'^(?:\d+\s+)?execve\("([^"\\]+)",', line)
        if not m or not Path(m[1]).is_absolute():
            raise ValueError("unclassified execve")
        path = Path(m[1]).resolve(strict=True)
        if path not in roles:
            raise ValueError("unexpected host binary")
        events.append(roles[path])
    if events[:1] != ["python"] or events.count("python") != 1 or set(events) != set(roles.values()):
        raise ValueError("incomplete trace")
    return events


def main(args):
    inputs = {k:v.resolve() for k, v in vars(args).items()}
    out = inputs["output"]
    if out.exists():
        raise ValueError("new private output required")
    adb = Path(json.loads(inputs["manifest"].read_bytes())["adb"]["resolved_binary"]).resolve(strict=True)
    roles = {Path(sys.executable).resolve(strict=True):"python",
             Path(shutil.which("git")).resolve(strict=True):"git", adb:"adb"}
    tracer = Path(shutil.which("strace")).resolve(strict=True)
    pins = {role:digest(binary.read_bytes()) for binary, role in roles.items()}
    command = [sys.executable, "-IB", HERE/"qualify_static.py"]
    for k, v in inputs.items():
        command.extend(["--"+k, v])
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        log = Path(tmp)/"private.trace"
        subprocess.run([tracer, "-f", "-qq", "-s", "256", "-e", "trace=execve,execveat",
                        "-o", log, *command], check=True, env={**os.environ, "PATH":"/usr/bin:/bin"})
        events = launches(log.read_text(), roles)
    result = (out/"results.json").read_bytes()
    receipt = json.loads(result)
    requests = receipt["host_process_requests"]
    if (requests["adb"] != events.count("adb") or
            sum(v for k, v in requests.items() if k.startswith("git-")) != events.count("git") or
            any(pins[k] != receipt[k+"_sha256"] for k in ("git", "adb")) or
            any(pins[role] != digest(binary.read_bytes()) for binary, role in roles.items())):
        raise ValueError("process audit disagreement")
    doc = dict(schema="hepta.hia.a64-static-trace.v1", results_sha256=digest(result),
               verifier_sha256=digest(Path(__file__).read_bytes()), strace_sha256=digest(tracer.read_bytes()),
               binaries=pins, counts=dict(Counter(events)), order_sha256=digest(canonical(events)))
    raw = canonical(doc)
    with (out/"trace.json").open("xb") as dest:
        dest.write(raw)
    print("hosts", doc["counts"], digest(raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "manifest", "seed", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    main(parser.parse_args())
