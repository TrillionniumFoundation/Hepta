"""Step and progress checks on original parser bytes. No compiler execution."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_safe_core_compiler as previous
from tools import qualify_hia_selfhost_parser as parser


class ParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = previous.ActualCompilerTests
        fixture.setUpClass()
        cls.checked, cls.obj, cls.image = fixture.program, fixture.obj, fixture.final
        cls.functions = cls.checked.as_dict()["functions"]
        cls.sig = parser.signatures(cls.functions)
        cls.parent = {"open_sites": [{"block": "b31", "pc": 17197, "target": "f1"}]}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.q = parser.caller.Queries(Path(tmp.name) / "queries")
        self.words, _ = parser.scan.scanner_inputs()

    def subject(self, name):
        return deepcopy(self.functions[int(name[1:])]), parser.read_body(name, self.obj, self.image)

    def prove(self, fn, inputs):
        return parser.prove_body(fn, inputs, self.words, self.sig, self.q)

    def test_original_parser_and_nested_stack(self):
        row = parser.verify(self.checked, self.obj, self.image, self.parent, self.q)
        self.assertEqual(len(self.q.results), 2481)
        self.assertTrue(all(v["result"] == v["replay"] for v in self.q.results.values()))
        self.assertEqual((len(row["functions"]), row["blocks"], row["source_operations"],
                          row["internal_instructions"], row["internal_calls"], row["memset_calls"]),
                         (71, 1017, 4909, 67027, 1157, 3))
        self.assertEqual(row["stack"]["maximum_charged_bytes"], 62736)
        self.assertEqual(row["ranked_components"], 35)
        self.assertEqual(row["open_components"], [["f1", "b32"], ["f11", "b1"], ["f3", "b21"]])
        self.assertEqual(row["functions"]["f119"]["ranks"][0]["direction"], "line_cursor")
        self.assertEqual(self.q.results["f119_b23_cursor"]["result"], "unsat")
        self.assertEqual(row["functions"]["f1"]["blocks"]["b7"]["trap_guards"], 6)

    def test_parser_site_requires_correct_address(self):
        earlier = deepcopy(self.parent)
        earlier["open_sites"][0]["pc"] += 1
        with self.assertRaisesRegex(ValueError, "unmatched parser call"):
            parser.verify(self.checked, self.obj, self.image, earlier, self.q)

    def test_wrong_fill_length_rejected(self):
        fn, inputs = self.subject("f1")
        code = inputs[0]
        pc, = [pc for pc, i in code.items() if i.op == "imm" and i.args == (0, 49152)]
        code[pc] = replace(code[pc], args=(0, 49151))
        with self.assertRaisesRegex(ValueError, "f1_b7_step returned sat"):
            self.prove(fn, inputs)

    def test_both_models_stall_on_same_chunk(self):
        fn, inputs = self.subject("f14")
        block = next(b for b in fn["blocks"] if b["id"] == "b4")
        cap, = [op for op in block["ops"] if op["op"] == "const" and op["attrs"]["value"] == 4096]
        cap["attrs"]["value"] = 0
        code, _, starts, _ = inputs
        j = fn["blocks"].index(block)
        pc, = [pc for pc, i in code.items()
               if starts[j] <= pc < starts[j + 1] and i.op == "imm" and i.args == (0, 4096)]
        code[pc] = replace(code[pc], args=(0, 0))
        with self.assertRaisesRegex(ValueError, "f14_b4_step returned sat"):
            self.prove(fn, inputs)

    def test_zero_flag_cannot_advance_bit_set(self):
        fn, inputs = self.subject("f90")
        block = next(b for b in fn["blocks"] if b["id"] == "b2")
        op, = [op for op in block["ops"] if op["op"] == "const" and op["attrs"]["value"] == 1]
        op["attrs"]["value"] = 0
        with self.assertRaisesRegex(ValueError, "f90_b2_step returned sat"):
            self.prove(fn, inputs)

    def test_next_line_requires_strict_progress(self):
        doc = self.checked.as_dict()
        block = next(b for b in doc["functions"][119]["blocks"] if b["id"] == "b23")
        step, = [o for o in block["ops"] if o["op"] == "const" and o["attrs"]["value"] == 1]
        step["attrs"]["value"] = 0
        with patch.object(type(self.checked), "as_dict", return_value=doc), \
             self.assertRaisesRegex(ValueError, "f119_b23_cursor returned sat"):
            parser.cursor_rank(self.checked, self.words, self.sig, self.q)

    def test_original_pass_stack_is_too_small_for_the_parser(self):
        with patch.object(parser, "RESERVED", 49152), \
             self.assertRaisesRegex(ValueError, "pass_stack_reservation returned sat"):
            parser.passes.nested_stack(self.sig, self.q, parser=parser)

    def test_missing_line_loop_and_unexpected_recursion_rejected(self):
        graph = parser.passes.control(self.functions[119]["blocks"])
        with patch.dict(parser.RANKS, {"f119": [(1, None, 23)]}), \
             self.assertRaisesRegex(ValueError, "unranked component b17"):
            parser.ranks("f119", graph)
        with patch.dict(parser.GRAPH, {"f1": {"f1"}}), self.assertRaisesRegex(ValueError, "recursion"):
            parser.passes.nested_stack(self.sig, self.q, parser=parser)
