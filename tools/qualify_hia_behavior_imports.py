"""Run fixed original import or verification Source methods from current custody.

The existing carrier and v7 readers retain their exact authority. Each explicit
three-method domain executes its complete source and records actual consumption.
The default remains all seven import capsules and their 329 fault observations.
No historical domain qualifies the current eight-capsule or native graph.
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
VERIFICATION_SOURCE = "tests/test_hia_service_verification_native.py"
VERIFICATION_PIN = {"bytes": 18622,
                    "sha256": "8b665a4d65ddfc11ff52a50882e6f54d08428d1be3b91e2bebee716da3a0a8e8"}
VERIFICATION_MODULE = "tests.test_hia_service_verification_native"
VERIFICATION_CLASS = "ServiceVerificationSourceTests"
VERIFICATION_METHODS = (
    "test_01_original_full_methods_public_binding_and_complete_generated_profile",
    "test_02_all_fixed_base_originals_twice_then_public_independent_VM",
    "test_03_full_original_unselected_public_domain_lazy_and_empty_selector",
)
VERIFICATION_IDS = tuple(VERIFICATION_MODULE + "." + VERIFICATION_CLASS + "." + name
                         for name in VERIFICATION_METHODS)
VERIFICATION_REQUIRED = (
    "hepta", "hepta.hia_agent_service", "hepta.hia_service_verification_native",
    "hepta.hia_agent_assembly", "tests", VERIFICATION_MODULE,
    "tests.hia_service_verification_controls", "tests.hia_service_verification_oracle",
    "tools.generate_hia_service_verification", "tools.qualify_hia_service_verification_finite",
    "tools.read_hia_service_verification_finite",
)
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def _domain(name):
    if name == "imports":
        return TEST_SOURCE, TEST_PIN, MODULE, CLASS, METHODS, IDS, SUBTEST_COUNTS
    if name == "verification-source":
        return (VERIFICATION_SOURCE, VERIFICATION_PIN, VERIFICATION_MODULE,
                VERIFICATION_CLASS, VERIFICATION_METHODS, VERIFICATION_IDS, {})
    raise ValueError("unlisted original behavior test domain")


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


def _complete(record, *, domain="imports"):
    _, _, _, _, _, ids, counts = _domain(domain)
    expected = list(ids)
    return (record.get("domain") == domain
            and all(record.get(key) == expected for key in
                ("planned", "started", "finished", "successes"))
            and type(record.get("tests_run")) is int and record["tests_run"] == len(ids)
            and not any(record.get(key) for key in
                        ("errors", "failures", "skipped", "expected_failures",
                         "unexpected_successes", "discovery_error"))
            and isinstance(record.get("subtests"), list)
            and Counter(row.get("test_id") for row in record["subtests"]) == counts
            and all(row.get("status") == "success" for row in record["subtests"]))


def _run_suite(suite, *, stream=None, domain="imports"):
    _, _, _, _, _, ids, _ = _domain(domain)
    planned = [test.id() for test in _tests(suite)]
    if planned != list(ids):
        raise ValueError("original import gate requires exactly its three complete method IDs")
    result = unittest.TextTestRunner(verbosity=2, stream=stream,
                                     resultclass=_Events).run(suite)
    record = {"schema": ("hepta.hia.original-import-consumption.v1" if domain == "imports"
                         else "hepta.hia.original-verification-source-consumption.v1"),
              "domain": domain,
              "planned": planned, "started": result.started,
              "finished": result.finished, "successes": result.successes,
              "tests_run": result.testsRun, "subtests": result.subtests,
              "errors": [(test.id(), detail) for test, detail in result.errors],
              "failures": [(test.id(), detail) for test, detail in result.failures],
              "skipped": [(test.id(), reason) for test, reason in result.skipped],
              "expected_failures": [(test.id(), detail) for test, detail in result.expectedFailures],
              "unexpected_successes": [test.id() for test in result.unexpectedSuccesses]}
    record["complete_pass"] = _complete(record, domain=domain)
    return record


def _business_modules(source):
    rows = {}
    for name, module in tuple(sys.modules.items()):
        if (name.split(".", 1)[0] not in ("hepta", "tests", "tools")
                or name == carrier.__name__):
            continue
        declared = getattr(module, "__file__", None)
        if declared is None:
            continue
        path = Path(declared).resolve(strict=True)
        if not path.is_relative_to(source):
            raise ValueError("original verification imported outside its admitted view: " + name)
        rows[name] = {"path": str(path), "source": _pin(path.read_bytes())}
    return rows


def _source_consumption(record, source, view):
    rows = record.get("business_modules")
    if (type(rows) is not dict or not set(VERIFICATION_REQUIRED) <= set(rows)
            or record.get("all_business_modules_from_admitted_view") is not True):
        return False
    source = Path(source).resolve()
    for name, row in rows.items():
        if (type(name) is not str or name.split(".", 1)[0] not in ("hepta", "tests", "tools")
                or name == carrier.__name__ or type(row) is not dict
                or set(row) != {"path", "source"} or type(row["path"]) is not str):
            return False
        path = Path(row["path"])
        if not path.is_absolute() or not path.is_relative_to(source):
            return False
        relative = path.relative_to(source).as_posix()
        candidates = (name.replace(".", "/") + ".py", name.replace(".", "/") + "/__init__.py")
        if relative not in candidates or relative not in view or row["source"] != _pin(view[relative]):
            return False
    return True


def _child(source, receipt, *, domain="imports"):
    name, pin, module_name, class_name, methods, _, _ = _domain(domain)
    source = Path(source).resolve(strict=True)
    if domain == "verification-source":
        # Both imports and subprocess ROOT values must refer to the full admitted
        # predecessor. The current carrier is only the external custody reader.
        sys.path[:] = [str(source)] + [item for item in sys.path
                                      if Path(item).resolve() != ROOT]
    path = source / name
    captures = {}
    raw = carrier._read(source, name, Path.read_bytes, captures)
    if _pin(raw) != pin:
        raise ValueError("original behavior module differs from its complete fixed source")
    module = types.ModuleType(module_name)
    module.__file__, module.__package__ = str(path), "tests"
    sys.modules[module_name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    case = getattr(module, class_name)
    discovered = unittest.defaultTestLoader.getTestCaseNames(case)
    if tuple(discovered) != methods:
        raise ValueError("original behavior method inventory changed")
    record = _run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(case), domain=domain)
    carrier._read(source, name, Path.read_bytes, captures)
    record["original_module"] = pin
    if domain == "verification-source":
        record["business_modules"] = _business_modules(source)
        record["all_business_modules_from_admitted_view"] = True
        required = set(VERIFICATION_REQUIRED) <= set(record["business_modules"])
        record["complete_pass"] = record["complete_pass"] and required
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


def _qualify_fixed(root, output, *, domain="imports"):
    test_source, test_pin, _, _, _, ids, _ = _domain(domain)
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.exists() or output.is_relative_to(root):
        raise ValueError("import evidence requires a new directory outside its source root")
    entry = {}
    _same_entry(root, entry)
    view, admitted = carrier.prepare(root)
    if _pin(view[test_source]) != test_pin:
        raise ValueError("carrier did not restore the complete original import module")
    _same_entry(root, entry)
    # Preserve the old preparation's actual current captures and private view.
    # No selector, business assertion, original timeout or source relation changes.
    output.mkdir(mode=0o700)
    source = output / "source"
    source.mkdir(mode=0o700)
    modes = {name: admitted["captures"][name][1] for name in view}
    record = {"schema": ("hepta.hia.current-to-original-import-gate.v1" if domain == "imports"
                         else "hepta.hia.current-to-original-verification-source-gate.v1"),
              "domain": domain, "planned": list(ids), "scope": carrier.SCOPE,
              "current_graph_qualified": False, "whole_native_stack_qualified": False,
              "physical_before": carrier._pins(admitted["captures"]),
              "entry_before": carrier._pins(entry),
              "preparation": admitted["preparation"],
              "original_module": test_pin}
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
        if domain == "verification-source":
            env["HEPTA_HIA_SERVICE_VERIFICATION_SOURCE_EVIDENCE"] = str(output / "observations")
        command = [sys.executable, "-I", "-B", str(_EXECUTED_PATH), "--domain", domain,
                   "--child-source", str(source), "--child-receipt", str(output / "consumption.json")]
        record["argv"] = command
        with (output / "stdout").open("xb") as stdout, (output / "stderr").open("xb") as stderr:
            process = subprocess.run(command, cwd=source, env=env,
                                     stdout=stdout, stderr=stderr, timeout=None)
        record["returncode"] = process.returncode
        consumption = json.loads((output / "consumption.json").read_bytes())
        record["consumption"] = consumption
        complete = _complete(consumption, domain=domain)
        if domain == "verification-source":
            complete = complete and _source_consumption(consumption, source, view)
        record["status"] = "PASS" if process.returncode == 0 and complete else "FAIL"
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


def _current_result(output, record, relation, *, error=None):
    """Publish current custody only after the fixed run and terminal checks."""
    value = dict(record or {})
    value['schema'] = 'hepta.hia.discovery-to-original-behavior-gate.v2'
    value['physical_before_scope'] = 'FIXED_D_DATA_VIEW'
    value['actual_discovery_preparation'] = relation
    value['current_graph_qualified'] = False
    value['whole_native_stack_qualified'] = False
    if error is not None:
        value['status'], value['terminal_error'] = 'FAIL', repr(error)
    captures = {}
    child = output / 'fixed'
    if (child / 'result.json').is_file():
        raw = carrier._read(child, 'result.json', Path.read_bytes, captures)
        value['fixed_domain_result'] = {'relative': 'fixed/result.json', **_pin(raw)}
    for name in ('stdout', 'stderr', 'consumption.json'):
        if not (child / name).is_file():
            continue
        raw = carrier._read(child, name, Path.read_bytes, captures)
        expected = value.get('raw_results', {}).get(name)
        if expected is not None and _pin(raw) != expected:
            value['status'] = 'FAIL'
            value['terminal_error'] = 'fixed raw result changed before current-source publication'
        with (output / name).open('xb') as stream:
            stream.write(raw)
    _write(output / 'result.json', value)
    return value


def qualify(root, output, *, domain="imports"):
    _domain(domain)
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.exists() or output.is_relative_to(root):
        raise ValueError('import evidence requires a new directory outside its source root')
    entry = {}
    _same_entry(root, entry)
    from tools import hia_bootstrap_source_history as fixed
    physical = carrier._read(root, fixed.SOURCE, Path.read_bytes, entry)
    if fixed.identity(physical) == fixed.CURRENT_SERVICE:
        return _qualify_fixed(root, output, domain=domain)
    # Imports stay out of the original business-module child. Preparation
    # authenticates current data and does not execute predecessor product code.
    from tools.hia_bootstrap_discovery_control_view import predecessor_view
    record = relation = None
    try:
        with predecessor_view(root, extra_inputs=(SELF,)) as (stage, relation):
            output.mkdir(mode=0o700)
            record = _qualify_fixed(stage, output / 'fixed', domain=domain)
    except BaseException as error:
        if output.is_dir():
            if record is None and (output / 'fixed/result.json').is_file():
                record = json.loads((output / 'fixed/result.json').read_bytes())
            _current_result(output, record, relation, error=error)
        raise
    return _current_result(output, record, relation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domain", choices=("imports", "verification-source"), default="imports")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child-source", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--child-receipt", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child_source is not None or args.child_receipt is not None:
        if args.child_source is None or args.child_receipt is None or args.source is not None or args.output is not None:
            parser.error("incomplete private child arguments")
        return _child(args.child_source, args.child_receipt, domain=args.domain)
    if args.source is None or args.output is None:
        parser.error("--source and --output are required")
    report = qualify(args.source, args.output, domain=args.domain)
    for name, stream in (("stdout", sys.stdout), ("stderr", sys.stderr)):
        stream.write((args.output / name).read_text(errors="replace"))
    print(json.dumps({"status": report["status"], "planned": report["planned"],
                      "result": str(args.output / "result.json")}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
