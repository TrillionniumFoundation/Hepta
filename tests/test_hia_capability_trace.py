"""Actual accepted-source resource replay and proof receipt boundary tests."""
from __future__ import annotations

import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program
from hepta.hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from tools.hia_capability_trace import capture, render
from tools.qualify_hia_capability_trace import (
    CASES, SOURCE_FILES, THEOREMS, qualify, theorem_dependencies,
)

EXPECTED_COUNTS = {"shared_siblings": 11, "nested_reborrow": 21, "parallel_roots": 13}


class ActualBorrowTraceTests(unittest.TestCase):
    def test_actual_accepted_instructions_and_states_are_complete(self):
        for path in CASES:
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                checked = verify_program(raw)
                trace = capture(raw)
                block = checked.as_dict()["functions"][0]["blocks"][0]
                self.assertEqual(trace["canonical_core_text"].encode(), checked.canonical_bytes)
                self.assertEqual(trace["raw_core"]["sha256"], sha256(raw).hexdigest())
                self.assertEqual(trace["raw_core_text"].encode(), raw)
                self.assertEqual(len(trace["observations"]), EXPECTED_COUNTS[trace["function"]])
                self.assertEqual([row["instruction"] for row in trace["observations"]], block["ops"])
                self.assertEqual([row["operation_index"] for row in trace["observations"]],
                                 list(range(len(block["ops"]))))
                self.assertEqual(trace["states"], [trace["observations"][0]["before"]] +
                                 [row["after"] for row in trace["observations"]])
                self.assertEqual(trace["states"][0], [])
                self.assertEqual(trace["states"][-1], [])
                self.assertEqual(set(trace["names"].values()), set(range(len(trace["names"]))))
                self.assertTrue(trace["production_core_admission_completed"])
                self.assertTrue(trace["actual_block_checker_replayed"])
                self.assertFalse(trace["kernel_checked"])
                self.assertFalse(trace["receipt_authorizes_execution"])
                self.assertFalse(trace["python_checker_general_soundness_proved"])

    def test_positive_programs_execute_with_balanced_resources(self):
        # These finite interpreter checks are separate from the static Lean
        # correspondence claim; they do not prove runtime or native refinement.
        for path in CASES:
            with self.subTest(path=path.name):
                trace = capture(path.read_bytes())
                observed = execute_program(path.read_bytes(), trace["function"], [])
                self.assertEqual(observed["status"], "returned")
                self.assertEqual(observed["result"], 7)
                resources = observed["resources"]
                self.assertEqual(resources["live_bytes"], 0)
                self.assertEqual(resources["live_owners"], 0)
                self.assertEqual(resources["live_local_loans"], 0)
                self.assertEqual(resources["allocations"], resources["frees"])
                self.assertEqual(resources["loans_started"], resources["loans_ended"])

    def test_nested_reborrow_retains_ancestors_and_restored_accesses(self):
        path = next(path for path in CASES if path.name.startswith("nested_reborrow."))
        trace = capture(path.read_bytes())
        names = trace["names"]
        widest = max(trace["states"], key=len)
        by_name = {cap["name"]: cap for cap in widest}
        self.assertEqual(len(widest), 6)
        for child, parent in (("outer", "owner"), ("middle", "outer"), ("inner", "middle"),
                              ("left", "inner"), ("right", "inner")):
            self.assertEqual(by_name[names[child]]["parent"], names[parent])
        writes = [row for row in trace["observations"] if row["instruction"]["op"] == "buffer.store"]
        self.assertEqual([row["accesses"] for row in writes],
                         [[{"name": names[name], "write": True}] for name in
                          ("inner", "inner", "middle", "outer")])
        for row in writes:
            active = row["accesses"][0]["name"]
            self.assertFalse(any(cap["parent"] == active for cap in row["before"]))
        generated = render(trace)
        # This occurrence follows the fixed models, inside the generated bridge.
        bridge = generated.split("namespace HiaActualBorrowTrace", 1)[1]
        self.assertIn("ParentPath.trans", bridge)

    def test_shared_views_and_independent_mutable_roots_are_preserved(self):
        traces = {capture(path.read_bytes())["function"]: capture(path.read_bytes()) for path in CASES}
        shared = max(traces["shared_siblings"]["states"], key=len)
        self.assertEqual([cap["kind"] for cap in shared].count(2), 2)
        separate = max(traces["parallel_roots"]["states"], key=len)
        mutable = [cap for cap in separate if cap["kind"] == 3]
        self.assertEqual(len(mutable), 2)
        self.assertNotEqual(mutable[0]["root"], mutable[1]["root"])

    def test_scalar_operations_keep_the_resource_state_and_are_not_omitted(self):
        document = json.loads(CASES[0].read_bytes())
        ops = document["functions"][0]["blocks"][0]["ops"]
        for number, opcode in enumerate(("int.add.wrap", "int.sub.wrap")):
            ops.insert(3 + number, {"op": opcode, "args": ["value", "value"],
                                    "out": [{"name": "scalar_" + str(number), "type": "u8"}],
                                    "attrs": {}})
        trace = capture(json.dumps(document).encode())
        rows = [row for row in trace["observations"] if row["instruction"]["op"].startswith("int.")]
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["before"] == row["after"] for row in rows))
        self.assertEqual(len(trace["observations"]), EXPECTED_COUNTS["shared_siblings"] + 2)

    def test_valid_unsupported_operation_is_explicitly_refused(self):
        document = json.loads(CASES[0].read_bytes())
        document["functions"][0]["blocks"][0]["ops"].insert(
            3, {"op": "int.mul.wrap", "args": ["value", "value"],
                "out": [{"name": "product", "type": "u8"}], "attrs": {}})
        raw = json.dumps(document).encode()
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "opcode is outside"):
            capture(raw)

    def test_valid_multiple_functions_are_explicitly_refused(self):
        document = json.loads(CASES[0].read_bytes())
        additional = copy.deepcopy(document["functions"][0])
        additional["name"] = "second_valid_function"
        document["functions"].append(additional)
        raw = json.dumps(document).encode()
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "one function required"):
            capture(raw)

    def test_selected_native_checker_is_not_silently_replaced(self):
        with patch.dict(os.environ, {"HEPTA_HIA_SHA256_MANIFEST": "selection-is-explicit"}):
            with self.assertRaisesRegex(ValueError, "native selection"):
                capture(CASES[0].read_bytes())

    def test_render_requires_the_actual_retained_trace(self):
        trace = capture(CASES[0].read_bytes())
        changed = copy.deepcopy(trace)
        changed["states"][4][0]["name"] += 100
        with self.assertRaisesRegex(ValueError, "actual captured Core checker states"):
            render(changed)

    def test_same_core_formatting_has_distinct_source_identity_and_same_proof(self):
        raw = CASES[0].read_bytes()
        compact = json.dumps(json.loads(raw), separators=(",", ":")).encode()
        first, second = capture(raw), capture(compact)
        self.assertNotEqual(first["raw_core"], second["raw_core"])
        self.assertEqual(first["canonical_core"], second["canonical_core"])
        self.assertEqual(render(first), render(second))


class ActualBorrowQualificationTests(unittest.TestCase):
    @staticmethod
    def complete_log():
        return "\n".join("'HiaActualBorrowTrace." + name +
                         "' does not depend on any axioms" for name in sorted(THEOREMS))

    def test_complete_kernel_dependencies_are_required(self):
        dependencies = theorem_dependencies(self.complete_log())
        self.assertEqual(set(dependencies), THEOREMS)
        self.assertTrue(all(not axioms for axioms in dependencies.values()))
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            theorem_dependencies(self.complete_log().split("\n", 1)[1])
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            theorem_dependencies(self.complete_log() + "\n" + self.complete_log().split("\n")[0])
        changed = self.complete_log().replace("does not depend on any axioms",
                                              "depends on axioms: [sorryAx]", 1)
        with self.assertRaisesRegex(ValueError, "unexpected theorem axioms"):
            theorem_dependencies(changed)

    def test_qualification_sources_include_admission_and_proof_bridge(self):
        self.assertTrue({"hepta/" + name for name in CORE_ADMISSION_SOURCE_FILES} <= set(SOURCE_FILES))
        for name in ("tools/hia_capability_trace.py", "tools/qualify_hia_capability_trace.py",
                     "formal/HiaCapabilityBorrow.lean", "formal/toolchain-lock.json",
                     "formal/proof-dependencies.txt"):
            self.assertIn(name, SOURCE_FILES)

    def test_missing_kernel_retains_failure_without_proof_claims(self):
        with tempfile.TemporaryDirectory(prefix="hia-borrow-qualification-test-") as directory:
            output = Path(directory) / "evidence"
            with self.assertRaises(FileNotFoundError):
                qualify(Path(directory) / "missing-lean", output, core_paths=CASES[:1])
            report = json.loads((output / "report.json").read_bytes())
            self.assertEqual(report["status"], "failed")
            self.assertFalse(report["ok"])
            self.assertTrue(all(value is False for value in report["claims"].values()))
            self.assertEqual(report["cases"], [])


if __name__ == "__main__":
    unittest.main()
