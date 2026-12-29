"""Original parser progress properties and reductions that must fail."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_safe_core_compiler as previous
from tools import qualify_hia_selfhost_progress as progress


class ProgressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = previous.ActualCompilerTests
        fixture.setUpClass()
        cls.checked = fixture.program
        cls.functions = cls.checked.as_dict()["functions"]
        cls.sig = progress.parser.signatures(cls.functions)
        cls.parent = {"entry_site": {"block": "b31", "pc": 17197, "target": "f1"},
                      "ranked_components": 35, "open_components": [["f1", "b32"], ["f11", "b1"], ["f3", "b21"]],
                      "functions": {
                          "f59": {"blocks": {"b23": {"events": [cls.lookup(389221)]}}},
                          "f94": {"blocks": {"b4": {"events": [cls.lookup(511351)]}}}}}

    @staticmethod
    def lookup(pc):
        return {"pc": pc, "argument_words": 3, "target": "f37", "kind": "verified"}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.q = progress.caller.Queries(Path(tmp.name) / "queries")
        self.words, _ = progress.scan.scanner_inputs()

    def test_original_progress(self):
        row = progress.verify(self.checked, self.parent, self.q)
        self.assertEqual(len(self.q.results), 953)
        self.assertTrue(all(v["result"] == v["replay"] for v in self.q.results.values()))
        self.assertEqual(row["nonleaf_bodies"], 96)
        self.assertEqual(row["conditional_components"], self.parent["open_components"])
        self.assertEqual([r["maximum"] for r in row["table_requirements"]], [4294967295, 3])
        for name in ("f59_unbounded_parameter_exists", "f94_unbounded_result_exists", "f1_progress_exists"):
            self.assertEqual(self.q.results[name]["result"], "sat")
        self.assertEqual(self.q.results["f1_caller_contract"]["result"], "unsat")

    def test_wrong_load_site(self):
        parent = deepcopy(self.parent)
        parent["functions"]["f94"]["blocks"]["b4"]["events"][0]["pc"] += 1
        with self.assertRaisesRegex(ValueError, "changed table lookup"):
            progress.verify(self.checked, parent, self.q)

    def test_missing_precondition_check(self):
        with patch.dict(progress.parser.GRAPH, {"f6": {"f59"}}), \
             self.assertRaisesRegex(ValueError, "unreviewed frame precondition"):
            progress.verify(self.checked, self.parent, self.q)

    @staticmethod
    def replace_constant(fn, key, old, new):
        block = next(b for b in fn["blocks"] if b["id"] == key)
        step, = [o for o in block["ops"] if o["op"] == "const" and o["attrs"]["value"] == old]
        step["attrs"]["value"] = new

    def stalled(self, number, key):
        fn = deepcopy(self.functions[number])
        self.replace_constant(fn, key, 1, 0)
        with self.assertRaisesRegex(ValueError, f"f{number}_{key}_progress returned sat"):
            progress.progress_body(fn, self.words, self.sig, set(self.sig), self.q)

    def test_stalled_instruction_count(self):
        self.stalled(6, "b2")

    def test_stalled_block_count(self):
        self.stalled(3, "b20")

    def test_stalled_queue(self):
        self.stalled(11, "b4")

    def test_stalled_function_count(self):
        self.stalled(1, "b4")

    def test_workspace_in_place_of_output(self):
        fn = deepcopy(self.functions[3])
        block = next(b for b in fn["blocks"] if b["id"] == "b32")
        call, = [o for o in block["ops"] if o["attrs"].get("function") == "f26"]
        call["args"][0] = block["params"][2]["name"]
        with self.assertRaisesRegex(ValueError, "f3_b32_progress_loans returned sat"):
            progress.progress_body(fn, self.words, self.sig, set(self.sig), self.q)

    def test_shifted_result_vector(self):
        doc = self.checked.as_dict()
        self.replace_constant(doc["functions"][94], "b15", 400, 408)
        with patch.object(type(self.checked), "as_dict", return_value=doc), \
             self.assertRaisesRegex(ValueError, "f94_b15_results returned sat"):
            progress.result_slots(self.checked, self.words, self.sig, self.q)
