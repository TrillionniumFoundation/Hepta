"""Run current publication controls and exact, explicit predecessor scopes.

The original env and loader tests are copied byte-for-byte into isolated roots.
Their original assertions execute against complete endpoints derived through the
current frame and loader readers. The current eight controls independently read
the physical source tree. Historical passing tests are never current-product
qualification.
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

from tools import generate_hia_publication_env_admission as env
from tools import generate_hia_publication_loader_admission as loader
from tools import generate_hia_publication_frame_policy as frame


TESTS = {
    "current-frame": ("tests/test_hia_publication_frame_policy.py", 8,
        "4dbefc9ad9b44a2dc10289d9e38a57c989158a907fa4c57e8549b1c082d9d619"),
    "retained-loader": ("tests/test_hia_publication_loader_admission.py", 7,
        "d3f9c4e57267d279724a1832db46d4c85c17ec4bf11f3ed346af151f224cc9c6"),
    "retained-env": ("tests/test_hia_publication_env_admission.py", 7,
        "b0bc29c66388425a4180cc25cb250ab2e772f4626ab05f531bd39993842b702b"),
}
AUTHORS = (
    "tools/generate_hia_publication_env_admission.py",
    "tools/generate_hia_publication_loader_admission.py",
    "tools/generate_hia_publication_frame_policy.py",
)
FIXTURES = (env.FIXTURE, loader.FIXTURE, frame.FIXTURE)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def identity(path):
    s = path.lstat()
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def run_tests(root, scope, name, output):
    relative, count, expected = TESTS[name]
    raw = (root / relative).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("the original control file differs: " + relative)
    if (scope / relative).read_bytes() != raw:
        raise ValueError("scoped tests are not complete original bytes: " + name)
    environment = dict(os.environ, PYTHONPATH=os.pathsep.join((str(scope), str(root))))
    command = [sys.executable, "-m", "unittest", "discover",
               "-s", str(scope / "tests"), "-p", Path(relative).name, "-v"]
    result = subprocess.run(command, cwd=scope, env=environment,
                            capture_output=True, text=True)
    log = result.stdout + result.stderr
    (output / (name + ".log")).write_text(log)
    observed = re.findall(r"^Ran ([0-9]+) tests? in ", log, re.M)
    if result.returncode != 0 or observed != [str(count)] or not re.search(r"^OK$", log, re.M):
        raise AssertionError("explicit publication source controls failed: " + name)
    return {"scope": name, "tests": count, "passed": True,
            "test_source": {"path": relative, **pin(raw)},
            "log": pin(log.encode()), "physical_current_sources": scope == root}


def qualify(root, output):
    root = Path(root).resolve(strict=True)
    output = Path(output).absolute()
    if output.exists():
        raise ValueError("a fresh create-only scope directory is required")
    paths = (*frame.NATIVE_PATHS, *FIXTURES, *AUTHORS,
             *(item[0] for item in TESTS.values()),
             "tools/qualify_hia_publication_source_scopes.py")
    before = {p: ((root / p).read_bytes(), identity(root / p)) for p in paths}
    output.mkdir(parents=True, mode=0o700)
    report = {
        "schema": "hepta.hia.publication-source-scopes.v1",
        "passed": False,
        "current_controls_read_physical_endpoints": True,
        "historical_controls_are_current_product_qualification": False,
        "complete_publication_semantics_qualified": False,
        "whole_native_release_qualified": False,
        "scopes": [],
        "inputs": {p: {"content": pin(raw), "identity": list(stat)}
                   for p, (raw, stat) in before.items()},
    }
    try:
        current = frame.generated(root)
        physical = lambda path: before[path][0] if path in before else (root / path).read_bytes()
        loader_read = frame.retained_reader(physical, root)
        env_read = loader.retained_reader(loader_read, root)
        original_read = env.retained_reader(env_read, root)
        views = {
            "current-frame": current,
            "retained-loader": {p: loader_read(p) for p in frame.NATIVE_PATHS},
            "retained-env": {p: env_read(p) for p in frame.NATIVE_PATHS},
        }
        report["complete_source_chain"] = {
            name: {p: pin(raw) for p, raw in value.items()}
            for name, value in views.items()
        }
        report["original_predecessors"] = {
            p: pin(original_read(p)) for p in frame.NATIVE_PATHS
        }
        report["scopes"].append(run_tests(root, root, "current-frame", output))
        for name in ("retained-loader", "retained-env"):
            scope = output / name
            scope.mkdir()
            selected = dict(views[name])
            selected.update({p: before[p][0] for p in (*FIXTURES, *AUTHORS)})
            test_path = TESTS[name][0]
            selected[test_path] = before[test_path][0]
            for path, raw in selected.items():
                target = scope / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            snapshot = {p: ((scope / p).read_bytes(), identity(scope / p)) for p in selected}
            report["scopes"].append(run_tests(root, scope, name, output))
            if snapshot != {p: ((scope / p).read_bytes(), identity(scope / p)) for p in selected}:
                raise AssertionError("historical source scope changed during tests: " + name)
        if before != {p: ((root / p).read_bytes(), identity(root / p)) for p in paths}:
            raise AssertionError("physical publication inputs changed during source controls")
        report.update({
            "passed": True, "current_source_tests": 8, "retained_source_tests": 14,
            "total_source_tests": 22, "physical_inputs_unchanged": True,
            "all_original_test_bodies_and_assertions_unchanged": True,
            "complete_reader_chain_verified": True,
        })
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
    result = qualify(args.root, args.output)
    print(json.dumps({k: result[k] for k in
        ("passed", "current_source_tests", "retained_source_tests", "total_source_tests")}, sort_keys=True))


if __name__ == "__main__":
    main()
