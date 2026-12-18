"""Concrete production CFG and loop-back resource correspondence tests."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program
from tools.hia_capability_cfg_trace import capture, render, extending_swaps
from tools.qualify_hia_capability_cfg_trace import (
    CASES, SOURCE_FILES, THEOREMS, qualify, theorem_dependencies,
)
from tools.qualify_hia_capability_trace import SOURCE_FILES as STRAIGHT_SOURCES


def case_path(name):
    return next(path for path in CASES if path.name == name + ".core.json")


class ActualCfgBorrowTraceTests(unittest.TestCase):
    def test_every_actual_block_instruction_terminator_and_edge_is_retained(self):
        for path in CASES:
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                checked = verify_program(raw)
                source = checked.as_dict()["functions"][0]
                source_blocks = {block["id"]: block for block in source["blocks"]}
                trace = capture(raw)
                self.assertEqual(trace["canonical_core_text"].encode(), checked.canonical_bytes)
                self.assertEqual(set(source_blocks), {block["id"] for block in trace["blocks"]})
                for block in trace["blocks"]:
                    original = source_blocks[block["id"]]
                    self.assertEqual([row["instruction"] for row in block["observations"]], original["ops"])
                    self.assertEqual(block["term"], original["term"])
                    expected = ([{"target": original["term"]["target"], "args": original["term"]["args"]}]
                                if original["term"]["op"] == "jump" else
                                [original["term"]["then"], original["term"]["else"]]
                                if original["term"]["op"] == "branch" else [])
                    self.assertEqual([trace["edges"][index]["edge"] for index in block["edges"]], expected)
                self.assertEqual(len(trace["blocks"]), 4)
                self.assertEqual(len(trace["edges"]), 4)
                self.assertFalse(trace["kernel_checked"])
                self.assertFalse(trace["loop_execution_or_termination_proved"])
                self.assertFalse(trace["receipt_authorizes_execution"])

    def test_positive_loop_invocations_have_balanced_actual_resources(self):
        raw = case_path("loop_reborrow").read_bytes()
        for count in (0, 1, 3):
            with self.subTest(iterations=count):
                result = execute_program(raw, "loop_reborrow", [count])
                self.assertEqual(result["status"], "returned")
                self.assertEqual(result["result"], 7)
                resources = result["resources"]
                self.assertEqual(resources["loans_started"], 1 + 2 * count)
                self.assertEqual(resources["loans_started"], resources["loans_ended"])
                self.assertEqual(resources["allocations"], resources["frees"])
                self.assertEqual([resources[k] for k in ("live_owners", "live_local_loans", "live_bytes")], [0, 0, 0])

    def test_both_diamond_paths_execute_and_rejoin_the_same_resource_graph(self):
        raw = case_path("diamond_shared").read_bytes()
        for choice in (False, True):
            result = execute_program(raw, "diamond_shared", [choice])
            self.assertEqual(result["status"], "returned")
            self.assertEqual(result["result"], 0)
            self.assertEqual(result["resources"]["live_owners"], 0)
            self.assertEqual(result["resources"]["live_local_loans"], 0)
        trace = capture(raw)
        incoming = [edge for edge in trace["edges"] if edge["target_block"] == "join"]
        self.assertEqual(len(incoming), 2)
        self.assertEqual(incoming[0]["after"], incoming[1]["after"])
        self.assertEqual([cap["kind"] for cap in incoming[0]["after"]], [2, 2, 0])

    def test_loop_back_edge_matches_the_actual_recorded_header_state(self):
        trace = capture(case_path("loop_reborrow").read_bytes())
        header = next(block for block in trace["blocks"] if block["id"] == "header")
        back = [edge for edge in trace["edges"] if edge["revisits_processed_block"]]
        self.assertEqual(len(back), 1)
        self.assertEqual((back[0]["source_block"], back[0]["target_block"]), ("body", "header"))
        self.assertEqual(back[0]["after"], header["states"][0])
        self.assertEqual([cap["kind"] for cap in back[0]["before"]], [3, 0])
        body = next(block for block in trace["blocks"] if block["id"] == "body")
        widest = max(body["states"], key=len)
        self.assertEqual([cap["kind"] for cap in widest], [2, 2, 3, 0])

    def test_finite_edge_injection_extension_handles_paths_cycles_and_fixed_points(self):
        for mapping in ({}, {0: 0}, {0: 1, 1: 0}, {0: 1, 1: 2}, {0: 3, 1: 4, 5: 5},
                        {0: 1, 1: 2, 2: 0, 4: 5}):
            with self.subTest(mapping=mapping):
                swaps = extending_swaps(mapping)
                def apply(value):
                    for left, right in swaps:
                        value = right if value == left else left if value == right else value
                    return value
                self.assertEqual({key: apply(key) for key in mapping}, mapping)
                self.assertEqual(len({apply(value) for value in range(20)}), 20)
                self.assertTrue(all(apply(value) == value for value in range(20, 25)))

    def test_every_edge_renames_all_capability_fields_without_projection_loss(self):
        for path in CASES:
            trace = capture(path.read_bytes())
            for edge in trace["edges"]:
                remap = dict(edge["name_map"])
                self.assertEqual(set(remap), {cap["name"] for cap in edge["before"]})
                expected = [{**cap, "name": remap[cap["name"]], "root": remap[cap["root"]],
                             "parent": None if cap["parent"] is None else remap[cap["parent"]]}
                            for cap in edge["before"]]
                self.assertEqual(edge["after"], expected)

    def test_valid_edge_order_outside_the_model_profile_is_explicitly_refused(self):
        document = json.loads(case_path("diamond_shared").read_bytes())
        blocks = {block["id"]: block for block in document["functions"][0]["blocks"]}
        parameters = blocks["left"]["params"]
        parameters[0], parameters[1] = parameters[1], parameters[0]
        arguments = blocks["entry"]["term"]["then"]["args"]
        arguments[0], arguments[1] = arguments[1], arguments[0]
        raw = json.dumps(document).encode()
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "reorders"):
            capture(raw)

    def test_valid_unmodeled_operation_is_not_silently_removed(self):
        document = json.loads(case_path("loop_reborrow").read_bytes())
        document["functions"][0]["blocks"][0]["ops"].insert(
            1, {"op": "int.mul.wrap", "args": ["size", "size"],
                "out": [{"name": "unused_product", "type": "usize"}], "attrs": {}})
        raw = json.dumps(document).encode()
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "opcode is outside"):
            capture(raw)

    def test_render_reobserves_the_actual_transfer_states(self):
        trace = capture(case_path("loop_reborrow").read_bytes())
        changed = copy.deepcopy(trace)
        changed["edges"][0]["after"][0]["root"] += 100
        with self.assertRaisesRegex(ValueError, "actual accepted Core states"):
            render(changed)
        proof = render(trace)
        self.assertEqual(proof, render(trace))
        self.assertEqual(proof.count("#print axioms HiaActualCfgBorrowTrace."), 4)


class ActualCfgBorrowQualificationTests(unittest.TestCase):
    def test_complete_kernel_dependencies_are_required(self):
        log = "\n".join("'HiaActualCfgBorrowTrace." + name +
                        "' depends on axioms: [propext, Quot.sound]" for name in sorted(THEOREMS))
        self.assertEqual(set(theorem_dependencies(log)), THEOREMS)
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            theorem_dependencies(log.split("\n", 1)[1])
        with self.assertRaisesRegex(ValueError, "unexpected CFG theorem axioms"):
            theorem_dependencies(log.replace("propext", "sorryAx", 1))

    def test_existing_admission_and_new_cfg_sources_are_bound(self):
        self.assertTrue(set(STRAIGHT_SOURCES) <= set(SOURCE_FILES))
        self.assertIn("tools/hia_capability_cfg_trace.py", SOURCE_FILES)
        self.assertIn("tools/qualify_hia_capability_cfg_trace.py", SOURCE_FILES)

    def test_unavailable_kernel_retains_a_failure_receipt(self):
        with tempfile.TemporaryDirectory(prefix="hia-cfg-proof-test-") as directory:
            output = Path(directory) / "evidence"
            with self.assertRaises(FileNotFoundError):
                qualify(Path(directory) / "missing-lean", output, core_paths=CASES[:1])
            report = json.loads((output / "report.json").read_bytes())
            self.assertEqual(report["status"], "failed")
            self.assertFalse(report["ok"])
            self.assertTrue(all(value is False for value in report["claims"].values()))


if __name__ == "__main__":
    unittest.main()
