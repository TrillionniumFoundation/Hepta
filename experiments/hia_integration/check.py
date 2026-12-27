"""Run the pinned HIA development checks from a reviewed source tree.

A replay of records is never counted as a fresh worker or device run.
"""
import argparse
import hashlib
import json
from pathlib import Path
import os
import re
import subprocess
import sys

DIR = Path(__file__).resolve().parent
ROOT = DIR.parents[1]
EX = ROOT / "experiments"
PINS = "654764d2b0ee6de42662278cd7e50cae7077131c46e9274d295fdb328251f094"


def require(ok, title):
    if not ok:
        raise ValueError(title)


def git(path, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(path), *args],
                                    timeout=45, text=True).strip()


def inputs():
    data = (DIR / "inputs.json").read_bytes()
    require(hashlib.sha256(data).hexdigest() == PINS, "unexpected inputs manifest")
    pin = json.loads(data)
    for name, value in pin["inputs"].items():
        path = EX / name
        require(path.resolve(strict=True) == path and path.is_relative_to(EX), name)
        content = path.read_bytes()
        header = ("blob %d\0" % len(content)).encode()
        require(hashlib.sha1(header + content).hexdigest() == value, "changed Git blob " + name)
    return pin


def clean(path, expected):
    require(git(path, "rev-parse", "HEAD") == expected and
            not git(path, "status", "--porcelain"), "need clean checkout at " + expected)


def tasks(h, rt):
    w = rt / "tools/wsp-quality/terminal_majority_v1/WORKLOAD.json"
    ctx = "hia_context_evidence/"
    yield "records", ctx + "paired-196/check.py", []
    yield "records", ctx + "paired-196/cargo/check.py", [rt]
    yield "records", ctx + "shared-196/check.py", []
    yield "records", ctx + "terminal-apple/recheck.py", [w]
    yield "records", "hia_receipt_step/check.py", []
    yield "records", "hia_recovered_digest/check.py", []
    yield "records", "hia_interval_timing/check.py", []
    yield "test", "hia_assembly_bundle/test_bundle.py", []
    yield "test", "hia_assembly_bundle/test_segments.py", []
    yield "test", "hia_plan_review/test_hia_plan_review.py", []
    yield "assemble", "hia_interval_source/replay.py", ["--hepta", h]
    yield "decode", "hia_interval_machine/model.py", []
    yield "assemble", "hia_interval_machine/build.py", ["--hepta", h]
    yield "assemble", "hia_terminal_windows/build.py", [h, "--workload", w]


def run(h, rt):
    pin = inputs()
    clean(h, pin["hepta"])
    clean(rt, pin["runtime"])
    # Two package tests import from the integrated tree. Both must use
    # unchanged compiler, tools, examples and tests relative to the base.
    for name in ("hepta", "tools", "tests", "examples"):
        require(git(ROOT, "rev-parse", "HEAD:" + name) == git(h, "rev-parse", "HEAD:" + name),
                "base subtree changed " + name)
        require(not git(ROOT, "status", "--porcelain", "--", name), "dirty " + name)
    results = []
    for kind, name, args in tasks(h, rt):
        p = EX / name
        require(name in pin["inputs"], "unpinned script")
        result = subprocess.run([sys.executable, "-I", "-B", "-S", p, *args], cwd=p.parent,
                                capture_output=True, timeout=300)
        if result.returncode:
            sys.stderr.buffer.write(result.stderr[-1800:])
            raise RuntimeError("failed " + name)
        row = dict(kind=kind, path=name)
        if kind == "test":
            count = re.search(rb"Ran (\d+) tests? in ", result.stderr)
            require(count and result.stderr.endswith(b"OK\n"), "unittest failures or skips " + name)
            row["tests"] = int(count.group(1))
        elif kind == "decode" or name == "hia_interval_machine/build.py":
            previous = "decoded.json" if kind == "decode" else "objects.json"
            require(json.loads(result.stdout) == json.loads((p.parent / previous).read_bytes()),
                    "machine report changed")
        if kind == "records" and name.endswith(("paired-196/check.py", "cargo/check.py",
                                               "timing/check.py", "digest/check.py")):
            row["observations"] = json.loads(result.stdout)
        results.append(row)
    clean(h, pin["hepta"])
    clean(rt, pin["runtime"])
    require(pin == inputs(), "inputs changed")
    return dict(hepta=pin["hepta"], runtime=pin["runtime"], inputs=len(pin["inputs"]),
                checks=results, native_targets_executed=False, fresh_worker_runs=0,
                fresh_benchmarks=0, fresh_devices=0)


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("use python3 -I -B -S check.py HEPTA RUNTIME")
    if any(k.startswith(("HEPTA_", "HIA_", "GIT_")) for k in os.environ):
        raise SystemExit("use a clean environment without HEPTA_, HIA_ or GIT_ overrides")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hepta", type=Path)
    parser.add_argument("runtime", type=Path)
    arg = parser.parse_args()
    print(json.dumps(run(arg.hepta.resolve(strict=True), arg.runtime.resolve(strict=True)),
                     indent=2, sort_keys=True))
