"""Observe one combined-source regression gate; no native qualification."""
from __future__ import annotations
import argparse
from hashlib import sha1, sha256
import gzip
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import sys
import time
import traceback
ap = argparse.ArgumentParser()
ap.add_argument("--source", type=Path, required=True)
ap.add_argument("--output", type=Path, required=True)
ap.add_argument("--expected-head", required=True)
args = ap.parse_args()
SOURCE, OUTPUT, HEAD = args.source.resolve(strict=True), args.output.resolve(), args.expected_head
TREE = "bfeedf2de30c7345171e83467110b28f870b6815"
SELECTORS = ("tests.test_hia_cold_qualification_helpers",
             "tests.test_hia_cold_source_phase_plans",
             "tests.test_hia_current_public_proof_release_sources",
             "tests.test_hia_selfhost.DisposableChildIoSourceTests")
def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
def git(*a):
    return subprocess.check_output(["/usr/bin/git", *a], cwd=SOURCE, timeout=60)
def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns]
def snapshot(label):
    assert git("rev-parse", "HEAD").decode().strip() == HEAD
    assert git("rev-parse", "HEAD^{tree}").decode().strip() == TREE
    rows, physical = {}, {}
    for record in git("ls-tree", "-r", "-z", "--long", "HEAD").split(b"\0"):
        if not record:
            continue
        header, name = record.split(b"\t", 1)
        mode, kind, expected, size = header.split()
        name, size = name.decode("utf-8"), int(size)
        path = SOURCE / name
        before = path.lstat()
        assert kind == b"blob" and mode in (b"100644", b"100755")
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size == size
        assert bool(before.st_mode & 0o111) == (mode == b"100755")
        one = sha1(b"blob " + str(size).encode() + b"\0"); two = sha256(); count = 0
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1048576), b""):
                count += len(block); one.update(block); two.update(block)
        assert count == size and one.hexdigest() == expected.decode()
        assert stamp(before) == stamp(path.lstat())
        rows[name] = {"git_mode": mode.decode(), "git_blob": one.hexdigest(),
                      "bytes": size, "sha256": two.hexdigest()}
        physical[name] = stamp(before)
    assert len(rows) == 11237 and sum(x["bytes"] for x in rows.values()) == 704186402
    raw, physical_raw = canonical(rows), canonical(physical)
    (OUTPUT / (label + "-source.json.gz")).write_bytes(gzip.compress(raw, mtime=0))
    (OUTPUT / (label + "-physical.json.gz")).write_bytes(gzip.compress(physical_raw, mtime=0))
    return rows, physical, {"files": len(rows), "bytes": sum(x["bytes"] for x in rows.values()),
                           "source": pin(raw), "physical": pin(physical_raw)}
assert re.fullmatch("[0-9a-f]{40}", HEAD)
OUTPUT.mkdir(mode=0o700, parents=True, exist_ok=False)
temporary = Path("/tmp/hia-combined-source-checks-" + HEAD[:12])
temporary.mkdir(mode=0o700, exist_ok=False)
report = {"schema": "hepta.audit.current-source-composition-source-checks.v1",
          "source_head": HEAD, "source_tree": TREE, "status": "HOLD",
          "source_gate_only": True, "native_executed": False,
          "whole_native_cold_qualified": False, "ordinary_release_qualified": False,
          "production_activated": False, "qualification_seconds": 120, "cleanup_seconds": 3,
          "selectors": SELECTORS, "expected_tests": 55, "source_published": False}
before = None
started = time.monotonic()
def save():
    (OUTPUT / "RESULT.json").write_bytes(canonical(report))
try:
    affinity = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {affinity[0]}); os.nice(10)
    report["environment"] = {"python": sys.version, "executable": str(Path(sys.executable).resolve()),
        "python_binary": pin(Path(sys.executable).resolve().read_bytes()),
        "platform": platform.platform(), "affinity_before": affinity,
        "affinity_actual": sorted(os.sched_getaffinity(0)), "nice": os.nice(0),
        "dependencies": {n: importlib.metadata.version(n) for n in ("jsonschema", "z3-solver", "setuptools")}}
    before = snapshot("BEFORE"); report["before"] = before[2]; save()
    sys.path.insert(0, str(SOURCE))
    from tools.hia_native_prepare_process import capture
    command = [sys.executable, "-I", "-B", "-c",
        "import runpy,sys;sys.path.insert(0," + repr(str(SOURCE)) + ");sys.argv=['tools/run_hia_unittest_gate.py']+"
        + repr(list(SELECTORS)) + ";runpy.run_module('tools.run_hia_unittest_gate',run_name='__main__')"]
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(temporary), "GIT_OPTIONAL_LOCKS": "0"}
    process, ownership = capture(command, cwd=SOURCE, env=env, output=OUTPUT,
                                 label="combined-source-tests", timeout=120)
    report.update(command=command, returncode=process.returncode, owner=ownership,
                  stdout=pin(process.stdout), stderr=pin(process.stderr))
    summaries = re.findall(rb"Ran (\d+) tests? in ([0-9.]+)s", process.stderr)
    report["unittest_summaries"] = [[int(a), float(b)] for a, b in summaries]
    assert process.returncode == 0 and ownership["preparation_completed"] is True
    assert len(summaries) == 1 and int(summaries[0][0]) == 55
    assert process.stderr.rstrip().endswith(b"OK")
    report["status"] = "PASS"
except BaseException:
    report["error"] = traceback.format_exc()
finally:
    try:
        after = snapshot("AFTER"); report["after"] = after[2]
        assert before is not None and before[:2] == after[:2]
        report["source_unchanged"] = True
    except BaseException:
        report["postflight_error"] = traceback.format_exc(); report["status"] = "FAIL"
    report["seconds"] = time.monotonic() - started; save()
    print(json.dumps({"status": report["status"], "seconds": report["seconds"],
                      "result": pin((OUTPUT / "RESULT.json").read_bytes())}, sort_keys=True))
if report["status"] != "PASS":
    raise SystemExit(1)
