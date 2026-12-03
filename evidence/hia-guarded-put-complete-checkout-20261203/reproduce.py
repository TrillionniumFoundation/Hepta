"""Run the original guarded-put controls from a complete pinned checkout.

Usage: python reproduce.py --source /path/to/exact-checkout --output /path/to/new-output
The output directory must be outside the source checkout. This helper does not
admit a release or repeat the registered 64-call component benchmark.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

SOURCE_COMMIT = "acec5a247b5e0cf67fe1a7cdc62b0ee357eacdbc"

def inventory(source, expected):
    def git(*args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(source), *args],
            timeout=30)
    if git("rev-parse", "HEAD").decode().strip() != expected:
        raise ValueError("source commit differs")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("tracked source changes")
    rows = []
    for row in git("ls-tree", "-rz", "HEAD").split(b"\0"):
        if not row:
            continue
        meta, encoded = row.split(b"\t", 1)
        mode, kind, blob = meta.split()
        if kind != b"blob" or mode not in (b"100644", b"100755"):
            raise ValueError("unsupported source entry")
        relative = encoded.decode()
        path = source / relative
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("source must be a regular single-link file")
        raw = path.read_bytes()
        after = path.lstat()
        attrs = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        if any(getattr(before, key) != getattr(after, key) for key in attrs):
            raise ValueError("source changed during read")
        actual_blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if actual_blob != blob.decode():
            raise ValueError("physical source differs from Git")
        expected_mode = 0o755 if mode == b"100755" else 0o644
        if stat.S_IMODE(before.st_mode) != expected_mode:
            raise ValueError("physical source mode differs")
        rows.append({"path": relative, "bytes": len(raw),
                     "sha256": sha256(raw).hexdigest(),
                     "git_blob": actual_blob, "mode": expected_mode})
    return {"commit": expected,
            "tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
            "files": rows}

def write(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    output = args.output.resolve()
    if output == source or output.is_relative_to(source):
        raise ValueError("output must be outside the source checkout")
    output.mkdir(parents=True, exist_ok=False)
    temporary = output / "tmp"
    temporary.mkdir()
    before = inventory(source, SOURCE_COMMIT)
    write(output / "SOURCE-BEFORE.json", before)
    spec = importlib.util.spec_from_file_location(
        "pinned_selfhost_process_owner", source / "tools/hia_selfhost_process_owner.py")
    owner = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = owner
    spec.loader.exec_module(owner)
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "LANG": "C", "LC_ALL": "C",
           "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(temporary)}
    if "LD_LIBRARY_PATH" in os.environ:
        env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
    start = time.monotonic_ns()
    result = owner.run_owned(
        [sys.executable, "-B", "-m", "unittest", "-v",
         "tests.test_hia_selfhost_word_io"],
        cwd=source, env=env,
        stdout_path=output / "STDOUT.log", stderr_path=output / "STDERR.log",
        receipt_path=output / "OWNER.json",
        qualification_seconds=120, cleanup_seconds=3)
    elapsed = time.monotonic_ns() - start
    after = inventory(source, SOURCE_COMMIT)
    write(output / "SOURCE-AFTER.json", after)
    stderr = (output / "STDERR.log").read_text()
    passed = (result["status"] == "OWNED_PROCESS_COMPLETED"
              and result["returncode"] == 0 and before == after
              and re.search(r"Ran 3 tests in [0-9.]+s", stderr) is not None
              and stderr.rstrip().endswith("OK"))
    summary = {"schema": "hia.selfhost.guarded-put.reproduction.v1",
               "passed": passed, "source_commit": SOURCE_COMMIT,
               "physical_source_files": len(before["files"]),
               "physical_source_bytes": sum(row["bytes"] for row in before["files"]),
               "source_before_after_equal": before == after,
               "observer_wall_ns": elapsed,
               "owner_status": result["status"],
               "cleanup_complete": result["cleanup"]["complete"],
               "registered_component_benchmark_repeated": False,
               "full_cold_qualification_claimed": False,
               "installation_qualification_claimed": False}
    write(output / "RESULT.json", summary)
    print(json.dumps(summary, sort_keys=True))
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
