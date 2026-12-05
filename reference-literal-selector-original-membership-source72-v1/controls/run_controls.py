"""Run every original independence/dispatch/prepared control and ten literal-selector controls."""
import importlib.util
import json
from pathlib import Path
import sys
import time
import unittest

root, control, evidence = map(Path, sys.argv[1:])
sys.path.insert(0, str(root))
spec = importlib.util.spec_from_file_location("literal_selector_controls_v1", control)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
loader = unittest.TestLoader()
groups = [
    ("original_independence", loader.loadTestsFromName("tests.test_hia_slot_vm_oracle_independence")),
    ("original_dispatch", loader.loadTestsFromName("tests.test_hia_program_runtime_dispatch")),
    ("original_prepared", loader.loadTestsFromName("tests.test_hia_program_runtime_prepared")),
    ("added_reference", loader.loadTestsFromModule(module)),
]
def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item.id()
ids = {name: list(flatten(suite)) for name, suite in groups}
if loader.errors or {name: len(values) for name, values in ids.items()} != {
        "original_independence": 10, "original_dispatch": 26,
        "original_prepared": 3, "added_reference": 10}:
    raise AssertionError({"loader_errors": loader.errors, "test_ids": ids})
with (evidence / "test-ids.json").open("x") as stream:
    json.dump(ids, stream, indent=2, sort_keys=True)
    stream.write("\n")

import ast
import hashlib
import os
import stat
from types import CodeType, FunctionType
from tests import test_hia_program_runtime_dispatch as original_dispatch

FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")
RUNTIME_PATH = root / "hepta/hia_program_runtime.py"
MUTATION_ID = ("tests.test_hia_program_runtime_dispatch.RuntimeDispatchAdmissionTests."
               "test_whole_source_late_change_refuses_new_dispatch_and_is_restored")
MUTATION_NAME = "test_whole_source_late_change_refuses_new_dispatch_and_is_restored"
METHOD_FILE = root / "tests/test_hia_program_runtime_dispatch.py"
METHOD_PIN = {"bytes": 23890, "git_blob": "bbf23d17cd5744eeb140f3dc9993adc657a5cce3",
              "sha256": "be4fed7c5f6f7d956e5509184f7dce9a1143f1d3c04923f8ee39eae371f76367"}
RUNTIME_PIN = {'bytes': 79031, 'git_blob': '25afd68b267627062a114047daee0862e8d3310a', 'sha256': '9744ecdc7169a3a0fdcb53164124e5adb10b050d55bb1831686064149b39189c'}

def pin(raw):
    return {"bytes": len(raw), "git_blob": hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
        "sha256": hashlib.sha256(raw).hexdigest()}

def observe_runtime():
    before = RUNTIME_PATH.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise AssertionError("the original runtime is not one private regular source")
    identity = {name: getattr(before, name) for name in FIELDS}
    fd = os.open(RUNTIME_PATH, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        if {name: getattr(os.fstat(stream.fileno()), name) for name in FIELDS} != identity:
            raise AssertionError("runtime changed before the complete observation")
        raw = stream.read()
        if {name: getattr(os.fstat(stream.fileno()), name) for name in FIELDS} != identity:
            raise AssertionError("runtime changed during the complete observation")
    if {name: getattr(RUNTIME_PATH.lstat(), name) for name in FIELDS} != identity:
        raise AssertionError("runtime changed after the complete observation")
    if pin(raw) != RUNTIME_PIN:
        raise AssertionError("a test boundary did not restore the whole original runtime")
    return {"pin": pin(raw), "identity": identity}

def code_signature(code):
    def value(item):
        if type(item) is CodeType:
            return ("code", code_signature(item))
        if type(item) is tuple:
            return ("tuple", tuple(value(v) for v in item))
        if type(item) is frozenset:
            return ("frozenset", frozenset(value(v) for v in item))
        return (type(item), item)
    return (code.co_code, tuple(value(v) for v in code.co_consts), code.co_names,
            code.co_varnames, code.co_freevars, code.co_cellvars, code.co_argcount,
            code.co_posonlyargcount, code.co_kwonlyargcount, code.co_nlocals,
            code.co_stacksize, code.co_flags, code.co_exceptiontable,
            code.co_filename, code.co_firstlineno, code.co_linetable)

method_raw = METHOD_FILE.read_bytes()
if pin(method_raw) != METHOD_PIN:
    raise AssertionError("the complete original source-mutation test file changed")
original_class = original_dispatch.RuntimeDispatchAdmissionTests
original_method = vars(original_class)[MUTATION_NAME]
original_code = original_method.__code__
compiled = compile(method_raw, str(METHOD_FILE), "exec", dont_inherit=True)
class_code = next(value for value in compiled.co_consts
                  if type(value) is CodeType and value.co_name == original_class.__name__)
expected_code = next(value for value in class_code.co_consts
                     if type(value) is CodeType and value.co_name == MUTATION_NAME)
if (type(original_method) is not FunctionType or original_method.__closure__ is not None
        or original_method.__globals__ is not original_dispatch.__dict__
        or original_method.__defaults__ is not None or original_method.__kwdefaults__ is not None
        or code_signature(original_code) != code_signature(expected_code)):
    raise AssertionError("actual mutation test is not the complete original method code")
method_tree = next(node for node in ast.parse(method_raw).body
                   if isinstance(node, ast.ClassDef) and node.name == original_class.__name__)
method_ast = next(node for node in method_tree.body
                  if isinstance(node, ast.FunctionDef) and node.name == MUTATION_NAME)
method_source = ast.get_source_segment(method_raw.decode(), method_ast)
window_binding = {"test_id": MUTATION_ID, "complete_test_source": METHOD_PIN,
                  "method_source": method_source,
                  "method_source_pin": pin(method_source.encode()),
                  "whole_original_method_code_equal": True,
                  "allowed_path": str(RUNTIME_PATH), "allowed_identity_fields": [
                      "st_mtime_ns", "st_ctime_ns"], "whole_runtime": RUNTIME_PIN}
observations = []
audit_writes = []
active_id = None
expected_runtime = observe_runtime()

def audit(event, arguments):
    if event != "open" or type(arguments[0]) not in (str, bytes):
        return
    value, mode, flags = arguments
    name = os.fsdecode(value)
    if os.path.abspath(name) == str(RUNTIME_PATH) and (
            type(flags) is int and (flags & os.O_ACCMODE) in (os.O_WRONLY, os.O_RDWR)):
        audit_writes.append({"test_id": active_id, "path": name, "mode": mode,
                             "flags": flags, "observed_ns": str(time.monotonic_ns())})

sys.addaudithook(audit)

class ObservedResult(unittest.TextTestResult):
    def startTest(self, test):
        global active_id
        before = observe_runtime()
        if before != expected_runtime:
            raise AssertionError("runtime changed between original test windows")
        permitted = test.id() == MUTATION_ID
        if permitted:
            bound = getattr(test, MUTATION_NAME)
            if (type(test) is not original_class
                    or vars(original_class)[MUTATION_NAME] is not original_method
                    or bound.__func__ is not original_method or bound.__self__ is not test
                    or original_method.__code__ is not original_code
                    or original_method.__defaults__ is not None
                    or original_method.__kwdefaults__ is not None
                    or METHOD_FILE.read_bytes() != method_raw):
                raise AssertionError("the exact original mutation method binding changed")
        self.source_window = {"test_id": test.id(), "before": before,
                              "permitted_original_mutation": permitted,
                              "audit_start": len(audit_writes)}
        active_id = test.id()
        super().startTest(test)

    def stopTest(self, test):
        global active_id, expected_runtime
        after = observe_runtime()
        row = self.source_window
        if row["test_id"] != test.id() or active_id != test.id():
            raise AssertionError("source-observation test identity changed")
        changed = [name for name in FIELDS
                   if row["before"]["identity"][name] != after["identity"][name]]
        writes = audit_writes[row["audit_start"]:]
        if row["permitted_original_mutation"]:
            if (any(name not in ("st_mtime_ns", "st_ctime_ns") for name in changed)
                    or row["before"]["pin"] != after["pin"]
                    or len(writes) != 2 or any(entry["test_id"] != MUTATION_ID for entry in writes)
                    or METHOD_FILE.read_bytes() != method_raw
                    or vars(original_class)[MUTATION_NAME] is not original_method
                    or original_method.__code__ is not original_code):
                raise AssertionError("original negative-control mutation exceeded its exact window")
            row["binding"] = window_binding
        elif changed or writes:
            raise AssertionError("another test changed the original runtime source")
        row.update(after=after, changed_identity_fields=changed, audit_writes=writes)
        observations.append(row)
        expected_runtime = after
        active_id = None
        super().stopTest(test)


start = time.monotonic()
result = unittest.TextTestRunner(verbosity=2, resultclass=ObservedResult).run(unittest.TestSuite(suite for _, suite in groups))
report = {"schema": "hepta.literal-selector.source-controls.v1", "test_ids": ids,
          "tests_run": result.testsRun, "successful": result.wasSuccessful(),
          "elapsed_seconds": time.monotonic() - start,
          "runtime_source_observer": {"records": observations, "mutation_binding": window_binding,
              "audit_writes": audit_writes, "between_test_boundaries_exact": True},
          "failures": [{"id": case.id(), "traceback": detail} for case, detail in result.failures],
          "errors": [{"id": case.id(), "traceback": detail} for case, detail in result.errors],
          "skipped": list(result.skipped), "expected_failures": list(result.expectedFailures),
          "unexpected_successes": [case.id() for case in result.unexpectedSuccesses],
          "predicate_diagnostics": module.DIAGNOSTICS,
          "original_source49_qualified": False, "native_execution": False,
          "whole_stack_qualified": False}
with (evidence / "test-result.json").open("x") as stream:
    json.dump(report, stream, indent=2, sort_keys=True)
    stream.write("\n")
if (len(observations) != 49 or [row["test_id"] for row in observations] != [
        value for name, suite in groups for value in ids[name]]
        or sum(row["permitted_original_mutation"] for row in observations) != 1
        or len(audit_writes) != 2 or active_id is not None):
    raise AssertionError("complete source-observation windows differ")
raise SystemExit(0 if result.wasSuccessful() and result.testsRun == 49
                 and not result.skipped and not result.expectedFailures else 1)
