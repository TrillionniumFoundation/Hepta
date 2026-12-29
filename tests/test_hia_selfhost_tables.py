"""Workspace slot induction over actual compiler Core. No native invocation."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_safe_core_compiler as previous
from tools import qualify_hia_selfhost_tables as tables


class TableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = previous.ActualCompilerTests
        fixture.setUpClass()
        cls.checked = fixture.program
        cls.functions = cls.checked.as_dict()["functions"]
        cls.sig = tables.parser.signatures(cls.functions)
        cls.prior = {"entry_site": {"block": "b31", "pc": 17197, "target": "f1"},
                     "conditional_components": [["f1", "b32"], ["f11", "b1"], ["f3", "b21"]],
                     "table_requirements": [
                         {"function": "f59", "block": "b23", "pc": 389221, "target": "f37", "maximum": 4294967295},
                         {"function": "f94", "block": "b4", "pc": 511351, "target": "f37", "maximum": 3}]}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.q = tables.caller.Queries(Path(tmp.name) / "queries")
        self.words, _ = tables.scan.scanner_inputs()

    def test_zero_workspace_tables(self):
        shape = tables.verify(self.checked, self.prior, self.q)
        self.assertEqual(len(self.q.results), 492)
        self.assertTrue(all(v["result"] == v["replay"] for v in self.q.results.values()))
        self.assertEqual(shape["entry_workspace"], dict(bytes=1048576, fill=0))
        self.assertEqual((shape["arity_slots"], shape["parameter_slots"]), (128, 24576))
        self.assertEqual(self.q.results["invalid_slot_exists"]["result"], "sat")
        self.assertEqual(self.q.results["zero_tables"]["result"], "unsat")
        self.assertEqual(shape["resolved_in_profile"], self.prior["table_requirements"])

    def test_changed_linked_site(self):
        prior = deepcopy(self.prior)
        prior["table_requirements"][0]["pc"] += 1
        with self.assertRaisesRegex(ValueError, "changed table dependencies"):
            tables.verify(self.checked, prior, self.q)

    def mutated(self, number, key, old, new, suffix=""):
        fn = deepcopy(self.functions[number])
        block = next(b for b in fn["blocks"] if b["id"] == key)
        op, = [op for op in block["ops"] if op["op"] == "const" and op["attrs"]["value"] == old]
        op["attrs"]["value"] = new
        with self.assertRaisesRegex(ValueError, f"f{number}_{key}_table{suffix} returned sat"):
            tables.check_block(fn, block, self.words, self.sig, self.q)

    def test_parameter_type_is_not_an_identifier(self):
        self.mutated(59, "b23", 32, 40, "_lookup")

    def test_first_return_type_is_not_an_arity(self):
        self.mutated(94, "b4", 184, 192, "_lookup")

    def test_signature_lookup_needs_the_same_slot(self):
        self.mutated(103, "b0", 184, 192, "_lookup")

    def test_misplaced_block_sentinel(self):
        self.mutated(3, "b7", 288, 32)

    def test_current_function_must_stay_in_range(self):
        self.mutated(1, "b4", 64, 72)

    def test_unknown_parameter_identifier(self):
        fn = deepcopy(self.functions[2])
        block = next(b for b in fn["blocks"] if b["id"] == "b15")
        store = next(o for o in block["ops"] if o["attrs"].get("function") == "f36")
        store["args"][2] = block["params"][-2]["name"]
        with self.assertRaisesRegex(ValueError, "f2_b15_table returned sat"):
            tables.check_block(fn, block, self.words, self.sig, self.q)

    def test_unknown_arity(self):
        fn = deepcopy(self.functions[93])
        block = next(b for b in fn["blocks"] if b["id"] == "b18")
        store = next(o for o in block["ops"] if o["attrs"].get("function") == "f36")
        store["args"][2] = block["params"][-1]["name"]
        with self.assertRaisesRegex(ValueError, "f93_b18_table returned sat"):
            tables.check_block(fn, block, self.words, self.sig, self.q)

    def test_pass_fill_reaches_saved_function_table(self):
        doc = self.checked.as_dict()
        block = next(b for b in doc["functions"][0]["blocks"] if b["id"] == "b8")
        count, = [op for op in block["ops"] if op["op"] == "const" and op["attrs"]["value"] == 256]
        count["attrs"]["value"] = 8192
        with patch.object(type(self.checked), "as_dict", return_value=doc), \
             self.assertRaisesRegex(ValueError, "f0_b8_table returned sat"):
            tables.caller_frames(self.checked, self.q)
