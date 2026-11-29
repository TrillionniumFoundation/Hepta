"""Run all three original seven-capsule methods from the admitted predecessor.

The existing carrier and v7 readers retain their exact authority. This entry
only materializes their complete view and records actual unittest consumption.
It grants no qualification of the current eight-capsule or native graph.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools import hia_bootstrap_carrier_predecessor as carrier

SELF = "tools/qualify_hia_behavior_imports.py"
TEST_SOURCE = "tests/test_hia_service_verification_imports.py"
TEST_PIN = {"bytes": 14618,
            "sha256": "c26aeab39cf23739e488f5e78b23ff0958052ea053528974b05f8eb4d95ddce7"}
MODULE = "tests.test_hia_service_verification_imports"
CLASS = "ServiceVerificationImportSourceTests"
METHODS = (
    "test_01_all_seven_capsules_match_frozen_ImportFrom_AST",
    "test_02_real_import_provider_success_preserves_order_and_value_identity",
    "test_03_every_import_and_from_attribute_fault_preserves_real_exception_protocol",
)
IDS = tuple(MODULE + "." + CLASS + "." + name for name in METHODS)
SUBTEST_COUNTS = dict(zip(IDS, (7, 14, 308)))
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def _pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _write(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def _same_entry(root, captures):
    raw = carrier._read(root, SELF, Path.read_bytes, captures)
    if (raw != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE
            or not stat.S_ISREG(_EXECUTED_PATH.lstat().st_mode)):
        raise ValueError("executed import gate differs from its physical source")


def _tests(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _tests(item)
        elif isinstance(item, unittest.TestCase):
            yield item
        else:
            raise ValueError("import gate discovered a non-TestCase")


class _Events(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started, self.finished, self.successes, self.subtests = [], [], [], []

    def startTest(self, test):
        self.started.append(test.id())
        super().startTest(test)

    def stopTest(self, test):
        self.finished.append(test.id())
        super().stopTest(test)

    def addSuccess(self, test):
        self.successes.append(test.id())
        super().addSuccess(test)

    def addSubTest(self, test, subtest, err):
        row = {"test_id": test.id(), "subtest_id": subtest.id(),
               "status": "success" if err is None else "failed"}
        if err is not None:
            row["traceback"] = self._exc_info_to_string(err, test)
        self.subtests.append(row)
        super().addSubTest(test, subtest, err)


def _complete(record):
    expected = list(IDS)
    return (all(record.get(key) == expected for key in
                ("planned", "started", "finished", "successes"))
            and record.get("tests_run") == len(IDS)
            and not any(record.get(key) for key in
                        ("errors", "failures", "skipped", "expected_failures",
                         "unexpected_successes", "discovery_error"))
            and isinstance(record.get("subtests"), list)
            and Counter(row.get("test_id") for row in record["subtests"]) == SUBTEST_COUNTS
            and all(row.get("status") == "success" for row in record["subtests"]))


def _run_suite(suite, *, stream=None):
    planned = [test.id() for test in _tests(suite)]
    if planned != list(IDS):
        raise ValueError("original import gate requires exactly its three complete method IDs")
    result = unittest.TextTestRunner(verbosity=2, stream=stream,
                                     resultclass=_Events).run(suite)
    record = {"schema": "hepta.hia.original-import-consumption.v1",
              "planned": planned, "started": result.started,
              "finished": result.finished, "successes": result.successes,
              "tests_run": result.testsRun, "subtests": result.subtests,
              "errors": [(test.id(), detail) for test, detail in result.errors],
              "failures": [(test.id(), detail) for test, detail in result.failures],
              "skipped": [(test.id(), reason) for test, reason in result.skipped],
              "expected_failures": [(test.id(), detail) for test, detail in result.expectedFailures],
              "unexpected_successes": [test.id() for test in result.unexpectedSuccesses]}
    record["complete_pass"] = _complete(record)
    return record


def _child(source, receipt):
    path = source / TEST_SOURCE
    captures = {}
    raw = carrier._read(source, TEST_SOURCE, Path.read_bytes, captures)
    if _pin(raw) != TEST_PIN:
        raise ValueError("original import module differs from its complete fixed source")
    module = types.ModuleType(MODULE)
    module.__file__, module.__package__ = str(path), "tests"
    sys.modules[MODULE] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    case = getattr(module, CLASS)
    discovered = unittest.defaultTestLoader.getTestCaseNames(case)
    if tuple(discovered) != METHODS:
        raise ValueError("original import method inventory changed")
    record = _run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(case))
    carrier._read(source, TEST_SOURCE, Path.read_bytes, captures)
    record["original_module"] = TEST_PIN
    _write(receipt, record)
    return 0 if record["complete_pass"] else 1


def _verify_view(source, view, modes):
    files = set()
    for path in source.rglob("*"):
        if path.is_symlink():
            raise ValueError("original import view acquired a symlink")
        if path.is_file():
            files.add(path.relative_to(source).as_posix())
    if files != set(view):
        raise ValueError("original import view inventory changed")
    captures = {}
    for name, raw in view.items():
        got = carrier._read(source, name, Path.read_bytes, captures)
        if got != raw or captures[name][1] != modes[name]:
            raise ValueError("original import view bytes or mode changed")


def qualify(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.exists() or output.is_relative_to(root):
        raise ValueError("import evidence requires a new directory outside its source root")
    entry = {}
    _same_entry(root, entry)
    view, admitted = carrier.prepare(root)
    if _pin(view[TEST_SOURCE]) != TEST_PIN:
        raise ValueError("carrier did not restore the complete original import module")
    _same_entry(root, entry)
    # Preserve the old preparation's actual current captures and private view.
    # No selector, business assertion, original timeout or source relation changes.
    output.mkdir(mode=0o700)
    source = output / "source"
    source.mkdir(mode=0o700)
    modes = {name: admitted["captures"][name][1] for name in view}
    record = {"schema": "hepta.hia.current-to-original-import-gate.v1",
              "planned": list(IDS), "scope": carrier.SCOPE,
              "current_graph_qualified": False, "whole_native_stack_qualified": False,
              "physical_before": carrier._pins(admitted["captures"]),
              "entry_before": carrier._pins(entry),
              "preparation": admitted["preparation"],
              "original_module": TEST_PIN}
    began = time.monotonic()
    try:
        for name, raw in view.items():
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
            path.chmod(modes[name])
        _verify_view(source, view, modes)
        env = {key: value for key, value in os.environ.items()
               if not key.startswith("HEPTA_HIA_")}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        command = [sys.executable, "-I", "-B", str(_EXECUTED_PATH),
                   "--child-source", str(source), "--child-receipt", str(output / "consumption.json")]
        record["argv"] = command
        with (output / "stdout").open("xb") as stdout, (output / "stderr").open("xb") as stderr:
            process = subprocess.run(command, cwd=source, env=env,
                                     stdout=stdout, stderr=stderr, timeout=None)
        record["returncode"] = process.returncode
        consumption = json.loads((output / "consumption.json").read_bytes())
        record["consumption"] = consumption
        record["status"] = "PASS" if process.returncode == 0 and _complete(consumption) else "FAIL"
    except BaseException as error:
        record["status"], record["error"] = "FAIL", repr(error)
        raise
    finally:
        try:
            carrier.verify_unchanged(admitted)
            _same_entry(root, entry)
            _verify_view(source, view, modes)
            record["physical_after"] = carrier._pins(admitted["captures"])
            record["entry_after"] = carrier._pins(entry)
            record["physical_and_projected_unchanged"] = True
        except BaseException as error:
            record["status"], record["terminal_error"] = "FAIL", repr(error)
            raise
        finally:
            record["elapsed_seconds"] = time.monotonic() - began
            record["raw_results"] = {name: _pin((output / name).read_bytes())
                                     for name in ("stdout", "stderr", "consumption.json")
                                     if (output / name).is_file()}
            _write(output / "result.json", record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child-source", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--child-receipt", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child_source is not None or args.child_receipt is not None:
        if args.child_source is None or args.child_receipt is None or args.source is not None or args.output is not None:
            parser.error("incomplete private child arguments")
        return _child(args.child_source, args.child_receipt)
    if args.source is None or args.output is None:
        parser.error("--source and --output are required")
    report = qualify(args.source, args.output)
    for name, stream in (("stdout", sys.stdout), ("stderr", sys.stderr)):
        stream.write((args.output / name).read_text(errors="replace"))
    print(json.dumps({"status": report["status"], "planned": report["planned"],
                      "result": str(args.output / "result.json")}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
