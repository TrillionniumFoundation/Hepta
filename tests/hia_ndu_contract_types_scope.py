"""Run seven unchanged wire controls in their complete original source domain.

The whole optimizer and all receipt inputs come from public aeea22d7. Its
private module never replaces the production optimizer. No evaluator or Rust
builder is executed, and historical results grant no current native authority.
"""
from __future__ import annotations

import atexit
import base64
import builtins
from hashlib import sha1, sha256
import gzip
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from types import FunctionType, ModuleType
import unittest

ROOT = Path(__file__).resolve().parents[1]
SELF = "tests/hia_ndu_contract_types_scope.py"
CONTROL = "tests/test_hia_ndu_contract_types.py"
OPTIMIZER = "hepta/hia_ndu_optimizer.py"
FIXTURE = "tests/fixtures/hia_ndu_contract_types_aeea22d7.json.gz"
FIXTURE_PIN = (34096, "b0907b9e776057346e3bf77164af4401185c2915ab4fd3323cb96ccee15bac92")
EXPANDED_PIN = (100061, "6b0c6c9756d304cd2131abd02c3e3dde9b3ee55304002ee3fc6cb1a64107caa6")
COMMIT = "aeea22d7ff00f86d595f74753ee3ac3fb5154dc3"
BLOBS = {
    "rust/hia-ndu-bridge/Cargo.lock": "418c0ebeadff01feb9489bce6c274efc9fd2d66a",
    "rust/hia-ndu-bridge/Cargo.toml": "3275782c29d116a9116bd8f1d24ca74d1a7247f0",
    "rust/hia-ndu-bridge/src/main.rs": "72515496455136664e756b3527f0e44efedbaedc",
    "rust/hia-ndu-bridge/upstream.json": "f4100acabfe5dbd6231e30677611bcb368f44f6f",
    "tools/build_hia_ndu_bridge.py": "98c6a97259bcea8a3c122545f34e14b180353169",
    OPTIMIZER: "41f5b752e883188ba6174835f976ea8ad0a32462",
    CONTROL: "c152987c01e6c23cc7e76c2a20864eb845ba0464",
}
HOOK = b"""

from tests.hia_ndu_contract_types_scope import select_historical_controls as _select_historical_controls
_select_historical_controls(globals())
"""
EXECUTED_SOURCE = Path(__file__).read_bytes()
QUALIFICATION = {"native_execution_claimed": False, "current_source_qualification": False,
                 "whole_native_delivery_qualified": False}
CLASSES = ("NduResponseTypeTests", "NduBuildReceiptTypeTests")
IMPORTS = ("ROOT", "OptimizationRejected", "_bridge_identity", "_bytes",
           "_validate_native_rank_response")


def require(value, message):
    if not value:
        raise ValueError("historical NDU contract controls: " + message)


def pin(raw):
    return len(raw), sha256(raw).hexdigest()


def physical(path):
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, "rb") as source:
        before = os.fstat(source.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                "a single regular physical source is required")
        raw = source.read()
        after = os.fstat(source.fileno())
    signature = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
        value.st_gid, value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
    require(signature(before) == signature(after) == signature(path.lstat())
            and len(raw) == before.st_size, "physical source changed during capture")
    return raw, signature(before)


def records():
    packed = physical(ROOT / FIXTURE)[0]
    require(pin(packed) == FIXTURE_PIN, "complete source fixture differs")
    raw = gzip.decompress(packed)
    require(pin(raw) == EXPANDED_PIN, "complete expanded source fixture differs")
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.ndu-contract-types-historical-inputs.v1"
            and value["repository"] == "TrillionniumFoundation/Hepta"
            and value["commit"] == COMMIT and set(value["files"]) == set(BLOBS)
            and all(value[name] is False for name in QUALIFICATION),
            "complete historical source domain or scope differs")
    files = {}
    for name, row in value["files"].items():
        data = base64.b64decode(row["base64"], validate=True)
        require(pin(data) == (row["bytes"], row["sha256"])
                and row["git_blob"] == BLOBS[name]
                and sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == BLOBS[name],
                "complete original Git blob differs: " + name)
        files[name] = data
    return files


def namespace(module):
    return (tuple((name, id(value)) for name, value in vars(module).items()),
            tuple((name, function, function.__code__, function.__defaults__,
                   tuple((function.__kwdefaults__ or {}).items()))
                  for name, function in vars(module).items()
                  if type(function) is FunctionType and function.__globals__ is vars(module)))


class HistoricalInputs:
    def __init__(self):
        from hepta import hia_ndu_optimizer as production
        self.files = records()
        self.actual = {name: physical(ROOT / name) for name in (SELF, CONTROL, FIXTURE, OPTIMIZER)}
        require(self.actual[SELF][0] == EXECUTED_SOURCE, "executing historical selector differs")
        current = self.actual[CONTROL][0]
        require(current.count(HOOK) == 1 and current.replace(HOOK, b"", 1) == self.files[CONTROL],
                "the original complete control module or its sole scope selection changed")
        self.production = production
        self.production_namespace = namespace(production)
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-ndu-contract-aeea22d7-")
        self.root = Path(self.temporary.name).resolve(strict=True)
        self.captured = {}
        for name, raw in self.files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            self.captured[name] = physical(path)
        self.module_name = "hepta._ndu_contract_aeea22d7_" + str(id(self))
        self.optimizer = ModuleType(self.module_name)
        self.optimizer.__file__ = str(self.root / OPTIMIZER)
        self.optimizer.__package__ = "hepta"
        require(self.module_name not in sys.modules, "private historical module name already exists")
        sys.modules[self.module_name] = self.optimizer
        try:
            exec(compile(self.files[OPTIMIZER], self.optimizer.__file__, "exec", dont_inherit=True),
                 vars(self.optimizer))
            require(self.optimizer.ROOT == self.root, "historical receipt inputs selected another root")
            self.optimizer_namespace = namespace(self.optimizer)
            self.verify()
        except BaseException:
            self.close()
            raise
        atexit.register(self.close)

    def verify(self):
        require(sys.modules.get(self.production.__name__) is self.production
                and namespace(self.production) == self.production_namespace,
                "the current production optimizer was changed")
        require(sys.modules.get(self.module_name) is self.optimizer
                and namespace(self.optimizer) == self.optimizer_namespace,
                "the complete historical optimizer namespace changed")
        require({path.relative_to(self.root).as_posix()
                 for path in self.root.rglob("*") if path.is_file()} == set(self.files),
                "the complete historical receipt input domain changed")
        for name, captured in self.captured.items():
            require(physical(self.root / name) == captured and captured[0] == self.files[name],
                    "complete historical physical input changed: " + name)
        for name, captured in self.actual.items():
            require(physical(ROOT / name) == captured, "actual current source changed: " + name)

    def close(self):
        if sys.modules.get(self.module_name) is self.optimizer:
            del sys.modules[self.module_name]
        self.temporary.cleanup()

    def controls(self, module_name):
        original_import = builtins.__import__

        def scoped_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "hepta.hia_ndu_optimizer" and level == 0:
                require(tuple(fromlist) == IMPORTS, "historical controls requested another import domain")
                return self.optimizer
            return original_import(name, globals, locals, fromlist, level)

        selected = ModuleType("tests.test_hia_ndu_contract_types")
        selected.__file__ = str(self.root / CONTROL)
        selected.__dict__["__builtins__"] = dict(vars(builtins), __import__=scoped_import)
        exec(compile(self.files[CONTROL], selected.__file__, "exec", dont_inherit=True), vars(selected))
        owner = self

        class Guard:
            def run(self, result=None):
                owner.verify()
                try:
                    return super().run(result)
                finally:
                    owner.verify()

        classes = {}
        for name in CLASSES:
            previous = vars(selected)[name]
            classes[name] = type(name, (Guard, previous), {
                "__module__": module_name, "_historical_inputs": self,
            })
        loader = unittest.TestLoader()
        require(sum(loader.loadTestsFromTestCase(case).countTestCases() for case in classes.values()) == 7,
                "the original seven-control denominator changed")
        self.verify()
        return classes


def select_historical_controls(current):
    require(all(name in current for name in CLASSES), "the complete original control classes are missing")
    owner = HistoricalInputs()
    before = sorted(test.id() for name in CLASSES
                    for test in unittest.TestLoader().loadTestsFromTestCase(current[name]))
    selected = owner.controls(current["__name__"])
    after = sorted(test.id() for case in selected.values()
                   for test in unittest.TestLoader().loadTestsFromTestCase(case))
    require(before == after and len(before) == 7, "original control IDs or methods changed")
    current.update(selected)
    current["HISTORICAL_SOURCE_SELECTION"] = dict(
        QUALIFICATION, commit=COMMIT, complete_source_files=len(owner.files),
        scope="complete original optimizer and receipt inputs; seven unchanged wire controls")
