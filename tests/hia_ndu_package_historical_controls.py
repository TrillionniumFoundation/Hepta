"""Four unchanged package assertions over their complete public source tree.

These assertions describe the borrowed-u64 package before later resource and
setup successors. Their original methods run in a separate interpreter over
all 9,524 files of public ddcf229. Current constructor/package controls remain
separate; this historical data domain grants no current native qualification.
The fixed Git objects must be prepared explicitly before running the suite.
"""
from __future__ import annotations

import ast
import atexit
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SELF = "tests/hia_ndu_package_historical_controls.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
COMMIT = "ddcf229f0851a7671e738956ff3fd97bec8485f1"
TREE = "608978fa660fb73320847f4d8e491b39a6c6ef0d"
FILE_COUNT = 9524
FILE_BYTES = 607836622
TARGETS = {
    "tests.test_hia_borrowed_u64_ndu.BorrowedU64NduPackageTests.test_current_resource_review_preserves_complete_original_inventory":
        (571, "3f63f86dea117d68326bbaf05c3ab8691ed6c17016ea07a821d7e4bac3a79b47"),
    "tests.test_hia_borrowed_u64_ndu.BorrowedU64NduPackageTests.test_current_wheel_inventory_adds_the_actual_compiler_resource_once":
        (1226, "1bc01dfc78732f0a484291c0d3f796941e58d3dc7ec79de8e011ae797cd11fc6"),
    "tests.test_hia_borrowed_u64_ndu.BorrowedU64NduPackageTests.test_source_distribution_keeps_all_old_names_and_declares_every_new_helper_once":
        (1804, "a0fee9d8ebd2ec349f9d00a069d1c229343239c8c5da3f3e4326255835e059e2"),
    "tests.test_hia_ndu_package_sources.NduPackageSourceTests.test_original_setup_subset_requires_the_explicit_complete_stage":
        (1467, "faa74130db35349279e70c8f7637c65e6884d8e45d9cfc9f81a48ce5aeb7c9d5"),
}
QUALIFICATION = {"current_source_qualification": False, "native_execution_qualified": False,
                 "cold_qualified": False, "whole_native_delivery_qualified": False}


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return len(raw), sha256(raw).hexdigest()


def method(raw, target):
    _, class_name, name = target.rsplit(".", 2)
    selected = [node for node in ast.parse(raw).body
                if isinstance(node, ast.ClassDef) and node.name == class_name]
    require(len(selected) == 1, "one original historical control class required")
    selected = [node for node in selected[0].body
                if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(selected) == 1, "one original historical control method required")
    node = selected[0]
    return b"".join(raw.splitlines(keepends=True)[node.lineno - 1:node.end_lineno])


def environment():
    value = {key: item for key, item in os.environ.items() if not key.startswith("GIT_")}
    return {**value, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0",
            "GIT_TERMINAL_PROMPT": "0", "PYTHONDONTWRITEBYTECODE": "1"}


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args],
                                   env=environment(), timeout=60)


def physical(path):
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, "rb") as source:
        before = os.fstat(source.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                "historical package data must be a single regular file")
        raw = source.read()
        after = os.fstat(source.fileno())
    signature = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
        value.st_gid, value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
    require(signature(before) == signature(after) == signature(path.lstat())
            and len(raw) == before.st_size, "historical package physical input changed")
    return raw, signature(before)


class CompletePublicData:
    """Materialize every fixed Git blob; no sparse or invented current view."""
    def __init__(self):
        require(git("rev-parse", COMMIT + "^{tree}").decode().strip() == TREE,
                "complete historical package tree differs")
        rows = git("ls-tree", "-rlz", COMMIT)
        self.expected, self.identities, self.current = {}, {}, {}
        for entry in rows.split(b"\0"):
            if not entry:
                continue
            fields, name = entry.split(b"\t", 1)
            mode, kind, oid, size = fields.split()
            name = name.decode("utf-8")
            require(kind == b"blob" and mode in (b"100644", b"100755")
                    and name and not name.startswith("/")
                    and all(part not in ("", ".", "..") for part in name.split("/")),
                    "historical package tree contains a nonregular source")
            self.expected[name] = int(mode[-3:], 8), oid.decode(), int(size)
        require(len(self.expected) == FILE_COUNT
                and sum(row[2] for row in self.expected.values()) == FILE_BYTES,
                "complete historical package inventory differs")
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-ndu-package-public-ddcf229-")
        self.root = Path(self.temporary.name).resolve(strict=True)
        require(not self.root.is_relative_to(ROOT), "historical data must be separate from current source")
        process = subprocess.Popen(["git", "--no-replace-objects", "-c", "tar.umask=0022", "-C", str(ROOT),
                                    "archive", "--format=tar", COMMIT],
                                   env=environment(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        seen = set()
        try:
            with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
                for item in archive:
                    if item.isdir():
                        continue
                    require(item.isfile() and item.name in self.expected and item.name not in seen,
                            "historical package archive has an undeclared member")
                    mode, oid, size = self.expected[item.name]
                    raw = archive.extractfile(item).read()
                    require(len(raw) == size and item.mode == mode
                            and sha1(b"blob " + str(size).encode() + b"\0" + raw).hexdigest() == oid,
                            "complete historical package blob differs: " + item.name)
                    target = self.root / item.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("xb") as stream:
                        stream.write(raw)
                    target.chmod(mode)
                    seen.add(item.name)
            stderr = process.stderr.read()
            require(process.wait(timeout=60) == 0 and not stderr and seen == set(self.expected),
                    "complete historical Git archive failed: " + stderr.decode(errors="replace"))
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=3)
            process.stdout.close()
            process.stderr.close()
        for target, expected in TARGETS.items():
            name = target.rsplit(".", 2)[0].replace(".", "/") + ".py"
            current = physical(ROOT / name)
            previous = physical(self.root / name)[0]
            require(pin(method(current[0], target)) == pin(method(previous, target)) == expected
                    and method(current[0], target) == method(previous, target),
                    "original package method differs between current and public historical source")
            self.current[name] = current
        self.current[SELF] = physical(ROOT / SELF)
        require(self.current[SELF][0] == EXECUTED_SOURCE, "executing package domain selector differs")
        self.verify()

    def verify(self):
        require(git("rev-parse", COMMIT + "^{tree}").decode().strip() == TREE,
                "public historical source identity changed")
        observed = {path.relative_to(self.root).as_posix() for path in self.root.rglob("*") if path.is_file()}
        require(observed == set(self.expected), "complete historical package membership changed")
        for name, (mode, oid, size) in self.expected.items():
            raw, identity = physical(self.root / name)
            require(stat.S_IMODE(identity[2]) == mode and len(raw) == size
                    and sha1(b"blob " + str(size).encode() + b"\0" + raw).hexdigest() == oid
                    and self.identities.setdefault(name, identity) == identity,
                    "complete historical package data changed: " + name)
        for name, expected in self.current.items():
            require(physical(ROOT / name) == expected, "actual current package control changed: " + name)


_DATA = None


def complete_data():
    global _DATA
    if _DATA is None:
        _DATA = CompletePublicData()
        atexit.register(_DATA.temporary.cleanup)
    return _DATA


CHILD = r'''
import json,sys,unittest
from pathlib import Path
root=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(root))
loader=unittest.TestLoader()
suite=loader.loadTestsFromName(sys.argv[2])
assert not loader.errors and suite.countTestCases()==1
result=unittest.TextTestRunner(verbosity=2).run(suite)
passed=result.testsRun==1 and result.wasSuccessful() and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses)
print(json.dumps({'input_domain':'COMPLETE_PUBLIC_DDCF229_PACKAGE_DATA',
 'original_selector':sys.argv[2],'tests_run':result.testsRun,'passed':passed,
 'current_source_qualification':False,'native_execution_qualified':False,
 'cold_qualified':False,'whole_native_delivery_qualified':False}),flush=True)
raise SystemExit(0 if passed else 1)
'''


class HistoricalPackageCase(unittest.TestCase):
    def __init__(self, target):
        super().__init__("runTest")
        require(target in TARGETS, "undeclared historical package control")
        self.target, self.observation = target, None

    def id(self):
        return self.target

    def __str__(self):
        return self.target + " [complete public ddcf229 historical package data]"

    def runTest(self):
        captured = complete_data()
        captured.verify()
        try:
            result = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD,
                                     str(captured.root), self.target], cwd=captured.root,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    env=environment(), timeout=180)
        finally:
            captured.verify()
        require(result.returncode == 0, "complete historical package assertion failed:\n"
                + result.stderr.decode(errors="replace") + result.stdout.decode(errors="replace"))
        value = json.loads(result.stdout)
        require(value == {"input_domain": "COMPLETE_PUBLIC_DDCF229_PACKAGE_DATA",
                "original_selector": self.target, "tests_run": 1, "passed": True, **QUALIFICATION},
                "historical package original terminal differs")
        self.observation = {**value, "historical_commit": COMMIT, "historical_tree": TREE,
            "complete_tracked_file_count": FILE_COUNT, "complete_tracked_file_bytes": FILE_BYTES,
            "original_control_log": result.stderr.decode(), "terminal_reread_identical": True}


def historical_package_suite(suite, namespace):
    """Retain original IDs, ordering and denominator; select only four methods."""
    module = namespace["__name__"]
    declared = {target for target in TARGETS if target.startswith(module + ".")}
    require(declared and len(declared) in (1, 3), "undeclared original package module")
    before, after, replaced = [], [], []

    def visit(group):
        for index, item in enumerate(group):
            if isinstance(item, unittest.TestSuite):
                visit(item)
            else:
                before.append(item.id())
                if item.id() in declared:
                    group._tests[index] = HistoricalPackageCase(item.id())
                    replaced.append(item.id())
                after.append(group._tests[index].id())

    count = suite.countTestCases()
    visit(suite)
    require(before == after and set(replaced) == declared and len(replaced) == len(declared)
            and suite.countTestCases() == count == len(before),
            "historical package selection changed original controls, IDs, ordering or count")
    return suite
