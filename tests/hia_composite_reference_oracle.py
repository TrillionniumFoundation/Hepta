"""Test-only fixed pre-origin reference; never a production fallback.

The complete 321d module is Git blob b06d009e403e77288a19eb929e6296bf68532db3.
It retains its own types, constructors, helpers and lowering bodies. It shares
the current primitive verifier, schema registry and native-selector interfaces,
whose exact reviewed bytes are pinned below. All five selectors are empty in
this finite default-elaboration comparison. Native execution, mapping authority,
the complete historical toolchain and whole-language equivalence are not claimed.
"""
from __future__ import annotations
import ast
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import importlib
import os
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

from hepta import hia_program_composite as current
from hepta.hia_program import HIAProgramRejected, verify_core

SOURCE_COMMIT = "321d16b3188477fe273adc17eea9a7dd8fee476d"
SOURCE_BLOB = "b06d009e403e77288a19eb929e6296bf68532db3"
SOURCE_SHA256 = "cc5ab4c8dc68214e8868aab30405820c3662572de63952dec5f1fd1aaf180951"
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tests/fixtures/hia_composite_reference_321d.py.txt"
# Reviewed at ec05/32529. Changing shared semantics requires explicit review;
# the historical reference must not silently follow changed dependencies.
SHARED_DEPENDENCIES = {
    "hepta/hia_composite_constructor_native.py": "30dfbd3d89466b102512e8d9ef547eddb5982dff3f8a1da6f0b2f56b26db889d",
    "hepta/hia_composite_functions_native.py": "5937cfc67acb33e74775bb5bb96ed4d735cc282a0dbd8afdcb178fdd83de8d1d",
    "hepta/hia_composite_outer_native.py": "acd0e3907035abf0df884746a06c0998a361182a54edc100de2f743b55f0fe37",
    "hepta/hia_composite_types_native.py": "18a7ad425674355559db78186a7bf4d993e0aff6a6e3fc45e4988ee4847905fb",
    "hepta/hia_program.py": "be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11",
    "hepta/hia_schema.py": "5fcd97ac08de8ab618f047a47388e15c543c0ec7ac109cb9666eedae670e067d",
    "hepta/hia_task_helpers_native.py": "9dc0223190e45f08f93eb01c914eed3e73d2c4d2fb2a79f4efde1b19b72f9da7"
}
CORPUS_CLASSES = (
    ("tests.test_hia_program_composite", "CompositeExecutionTests"),
    ("tests.test_hia_program_composite", "CompositeRejectionTests"),
    ("tests.test_hia_partial_record", "PartialRecordExecutionTests"),
    ("tests.test_hia_partial_record", "PartialRecordRejectionTests"),
    ("tests.test_hia_partial_record", "PartialRecordCompatibilityTests"),
    ("tests.test_hia_composite_returned_loans", "CompositeReturnedLoans"),
    ("tests.test_hia_composite_v6_resources", "UnifiedResourceTests"),
)


def validated_source(raw=None):
    raw = SOURCE.read_bytes() if raw is None else raw
    if type(raw) is not bytes or sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("historical composite reference bytes differ from 321d")
    for path, expected in SHARED_DEPENDENCIES.items():
        if sha256((ROOT / path).read_bytes()).hexdigest() != expected:
            raise ValueError("reviewed composite reference dependency changed: " + path)
    return raw


def reference_source(name):
    text = validated_source().decode("utf-8")
    lines = text.splitlines(keepends=True)
    owner = next(node for node in ast.parse(text).body
                 if isinstance(node, ast.ClassDef) and node.name == "_Elaborator")
    method = next(node for node in owner.body
                  if isinstance(node, ast.FunctionDef) and node.name == name)
    return "".join(lines[method.lineno - 1:method.end_lineno])


def reference_module():
    raw = validated_source()
    name = "hepta._test_composite_reference_321d"
    module = ModuleType(name)
    module.__file__, module.__package__ = str(SOURCE), "hepta"
    # Dataclass definition uses this temporary namespace; never register a
    # production package attribute or replace a production module.
    previous = sys.modules.get(name)
    sys.modules[name] = module
    try:
        exec(compile(raw, str(SOURCE), "exec"), module.__dict__)
    finally:
        if previous is None:
            del sys.modules[name]
        else:
            sys.modules[name] = previous
    return module


def reference_environment():
    from hepta.hia_composite_constructor_native import SELECTOR as constructor
    from hepta.hia_composite_functions_native import SELECTOR as functions
    from hepta.hia_composite_types_native import SELECTOR as types
    from hepta.hia_task_helpers_native import SELECTOR as helpers
    from hepta.hia_composite_outer_native import SELECTOR as outer
    return {key: "" for key in (constructor, functions, types, helpers, outer)}


def observe(call, *args, **kwargs):
    try:
        value = call(*args, **kwargs)
    except HIAProgramRejected as error:
        return ("rejected", error.code, str(error), deepcopy(error.location))
    return ("accepted", value.canonical_bytes, value.structured_bytes)


def program_observations(document):
    original = reference_module()
    with patch.dict(os.environ, reference_environment()):
        actual = observe(verify_core, deepcopy(document))
        with patch.object(current, "elaborate_program", original.elaborate_program):
            historical = observe(verify_core, deepcopy(document))
    return actual, historical


def _case_observations(case_class, name, entry, modules):
    ledger, calls = [], []
    result = unittest.TestResult()

    def selected_entry(*args, **kwargs):
        calls.append(None)
        return entry(*args, **kwargs)

    def recorded(original):
        def call(*args, **kwargs):
            try:
                value = original(*args, **kwargs)
            except HIAProgramRejected as error:
                ledger.append(("rejected", error.code, str(error),
                               deepcopy(error.location)))
                raise
            ledger.append(("accepted", value.canonical_bytes, value.structured_bytes))
            return value
        return call

    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, reference_environment()))
        stack.enter_context(patch.object(current, "elaborate_program", selected_entry))
        for module in modules:
            stack.enter_context(patch.object(module, "verify_core",
                                             recorded(module.verify_core)))
        case_class(name).run(result)
    return result, ledger, len(calls)


def assert_reference_corpus(test):
    """Replay every original source case and compare each public-call result.

    Original CLI subprocess checks still run as CURRENT executable checks;
    only their in-process normalization participates in this comparison.
    Rust/native classes remain in their unchanged dedicated qualification gates.
    """
    original = reference_module()
    current_entry = current.elaborate_program
    modules = {name: importlib.import_module(name) for name, _ in CORPUS_CLASSES}
    report = {"cases": [], "public_calls": 0, "accepted": 0, "rejected": 0,
              "composite_entries": 0}
    for module_name, class_name in CORPUS_CLASSES:
        case_class = getattr(modules[module_name], class_name)
        for name in unittest.defaultTestLoader.getTestCaseNames(case_class):
            case_id = module_name + "." + class_name + "." + name
            with test.subTest(historical_reference_case=case_id):
                actual, left, current_calls = _case_observations(
                    case_class, name, current_entry, tuple(modules.values()))
                retained, right, historical_calls = _case_observations(
                    case_class, name, original.elaborate_program, tuple(modules.values()))
                for label, result in (("current", actual), ("historical", retained)):
                    test.assertEqual(result.testsRun, 1, (case_id, label))
                    test.assertEqual(result.errors, [], (case_id, label))
                    test.assertEqual(result.failures, [], (case_id, label))
                    test.assertEqual(result.skipped, [], (case_id, label))
                    test.assertEqual(result.expectedFailures, [], (case_id, label))
                    test.assertEqual(result.unexpectedSuccesses, [], (case_id, label))
                test.assertEqual(left, right, case_id)
                test.assertEqual(current_calls, historical_calls, case_id)
            report["cases"].append({"case": case_id, "public_calls": len(left),
                                    "composite_entries": current_calls})
            report["public_calls"] += len(left)
            report["accepted"] += sum(row[0] == "accepted" for row in left)
            report["rejected"] += sum(row[0] == "rejected" for row in left)
            report["composite_entries"] += current_calls
    test.assertGreaterEqual(len(report["cases"]), 83)
    test.assertGreater(report["accepted"], 0)
    test.assertGreater(report["rejected"], 0)
    test.assertGreater(report["composite_entries"], 0)
    return report
