"""Run current nominal command controls and the exact retained header scope.

The original header test file and assertions are copied byte-for-byte into an
isolated root derived through the strict current reader. Historical source
controls are labeled separately from current physical-source controls.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import traceback

from tools import generate_hia_nominal_request_admission as previous
from tools import generate_hia_nominal_command_dispatch as current

TESTS = {
    "current-command": ("tests/test_hia_nominal_command_dispatch.py", 8,
        "d72b29507ded7710d694f91c8762eb8d9ff040713823273e742db80e777c53e5"),
    "retained-request": ("tests/test_hia_nominal_request_admission.py", 8,
        "f88ad70626dd85c8070f48a23f3a58e44cefefd435c803a07e580eb4e66f5aff"),
}
AUTHORS = ("tools/generate_hia_nominal_request_admission.py",
           "tools/generate_hia_nominal_command_dispatch.py")
FIXTURES = (previous.FIXTURE, current.FIXTURE)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def identity(path):
    s = path.lstat()
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def run_tests(root, scope, name, output):
    relative, count, digest = TESTS[name]
    raw = (root / relative).read_bytes()
    if sha256(raw).hexdigest() != digest or (scope / relative).read_bytes() != raw:
        raise ValueError("complete original source-control file differs: " + name)
    environment = dict(os.environ, PYTHONPATH=os.pathsep.join((str(scope), str(root))))
    result = subprocess.run([sys.executable, "-m", "unittest", "discover",
        "-s", str(scope / "tests"), "-p", Path(relative).name, "-v"],
        cwd=scope, env=environment, capture_output=True, text=True)
    log = result.stdout + result.stderr
    (output / (name + ".log")).write_text(log)
    if (result.returncode != 0 or re.findall(r"^Ran ([0-9]+) tests? in ", log, re.M) != [str(count)]
            or not re.search(r"^OK$", log, re.M)):
        raise AssertionError("explicit nominal source scope failed: " + name)
    return {"scope": name, "tests": count, "passed": True,
        "test_source": {"path": relative, **pin(raw)}, "log": pin(log.encode()),
        "physical_current_sources": scope == root}


def qualify(root, output):
    root = Path(root).resolve(strict=True)
    output = Path(output).absolute()
    if output.exists():
        raise ValueError("a fresh create-only evidence directory is required")
    paths = (*current.NATIVE_PATHS, *FIXTURES, *AUTHORS,
             *(row[0] for row in TESTS.values()), "tools/qualify_hia_nominal_source_scopes.py")
    before = {p: ((root / p).read_bytes(), identity(root / p)) for p in paths}
    output.mkdir(parents=True, mode=0o700)
    report = {
        "schema": "hepta.hia.nominal-source-scopes.v1", "passed": False, "scopes": [],
        "inputs": {p: {"content": pin(raw), "identity": list(stat)} for p, (raw, stat) in before.items()},
        "current_controls_read_physical_endpoints": True,
        "historical_controls_are_current_product_qualification": False,
        "complete_nominal_semantics_qualified": False, "whole_native_release_qualified": False,
    }
    try:
        selected = current.generated(root)
        physical = lambda path: before[path][0] if path in before else (root / path).read_bytes()
        retained = current.retained_reader(physical, root)
        original = previous.retained_reader(retained, root)
        views = {"current-command": selected,
                 "retained-request": {p: retained(p) for p in current.NATIVE_PATHS}}
        report["complete_source_chain"] = {
            name: {p: pin(raw) for p, raw in view.items()} for name, view in views.items()}
        report["original_predecessors"] = {p: pin(original(p)) for p in current.NATIVE_PATHS}
        report["scopes"].append(run_tests(root, root, "current-command", output))
        name = "retained-request"
        scope = output / name
        scope.mkdir()
        files = {**views[name], **{p: before[p][0] for p in (*AUTHORS, *FIXTURES, TESTS[name][0])}}
        for path, raw in files.items():
            target = scope / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        snapshot = {p: ((scope / p).read_bytes(), identity(scope / p)) for p in files}
        report["scopes"].append(run_tests(root, scope, name, output))
        if snapshot != {p: ((scope / p).read_bytes(), identity(scope / p)) for p in files}:
            raise AssertionError("complete retained nominal source scope changed")
        if before != {p: ((root / p).read_bytes(), identity(root / p)) for p in paths}:
            raise AssertionError("physical nominal source inputs changed")
        report.update({"passed": True, "current_source_tests": 8, "retained_source_tests": 8,
                       "total_source_tests": 16, "physical_inputs_unchanged": True,
                       "all_original_test_bodies_and_assertions_unchanged": True,
                       "complete_reader_chain_verified": True})
    except BaseException as exc:
        report["error"] = repr(exc)
        report["traceback"] = traceback.format_exc()
        raise
    finally:
        (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.root, args.output)
    print(json.dumps({key: report[key] for key in
        ("passed", "current_source_tests", "retained_source_tests", "total_source_tests")}, sort_keys=True))


if __name__ == "__main__":
    main()
