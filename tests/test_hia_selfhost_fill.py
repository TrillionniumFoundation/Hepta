"""Progress under the B3 fill and strict static receipt checks."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_safe_core_compiler as previous
from tools import qualify_hia_selfhost_fill as fill


class FillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = previous.ActualCompilerTests
        fixture.setUpClass()
        cls.checked = fixture.program
        cls.image = fixture.final
        cls.source = (fill.ROOT / fill.fragments.SOURCE).read_bytes()

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.q = fill.caller.Queries(self.base / "queries")

    def test_initial_slots_and_signature_paths(self):
        shape = fill.verify(self.checked, self.q)
        self.assertEqual(len(self.q.results), 231)
        self.assertEqual((shape["workspace_fill"], shape["initial_word"]), (90, 0x5a5a5a5a5a5a5a5a))
        self.assertEqual(len(shape["signature_paths"]), 8)
        self.assertTrue(all(q["replay"] == q["result"] for q in self.q.results.values()))
        self.assertEqual(self.q.results["initial_parameter_exists"]["result"], "sat")
        self.assertEqual(self.q.results["initial_parameter_stops"]["result"], "unsat")
        self.assertEqual(self.q.results["f103_b20_fill"]["result"], "unsat")
        self.assertEqual(self.q.results["f94_b4_fill"]["result"], "unsat")

    def change(self, number, key, operation, replacement, error, value=None):
        doc = self.checked.as_dict()
        block = next(b for b in doc["functions"][number]["blocks"] if b["id"] == key)
        op, = [o for o in block["ops"] if o["op"] == operation and
               (value is None or o["attrs"].get("value") == value)]
        if operation == "const":
            op["attrs"]["value"] = replacement
        else:
            op["op"] = replacement
        with patch.object(type(self.checked), "as_dict", return_value=doc), \
             self.assertRaisesRegex(ValueError, error):
            fill.verify(self.checked, self.q)

    def test_parameter_store_cannot_continue(self):
        self.change(59, "b23", "const", (64 - fill.INITIAL) % 2**64,
                    "initial_parameter_stops returned sat", 928528)

    def test_signature_only_writes_in_first_pass(self):
        self.change(103, "b20", "compare.eq", "compare.ne", "f103_b20_fill returned sat")

    def test_invalid_arity_cannot_exit_early(self):
        self.change(103, "b4", "compare.lt", "compare.gt", "f103_b4_fill returned sat")

    def test_arity_store_cannot_shift(self):
        self.change(93, "b18", "const", 192, "f93_b18_fill returned sat", 184)

    def test_arity_load_cannot_shift(self):
        self.change(94, "b4", "const", 192, "f94_b4_fill returned sat", 184)

    def test_no_duplicate_capture_fields(self):
        with self.assertRaisesRegex(ValueError, "duplicate bootstrap field"):
            fill.decode(b'{"workspace_fill":0,"workspace_fill":90}')

    def test_no_boolean_numeric_alias(self):
        self.assertNotEqual(fill.canonical({"abi_status": 0}), fill.canonical({"abi_status": False}))

    def test_no_other_seed(self):
        (self.base / "B0.so").write_bytes(self.image[:-1])
        with self.assertRaisesRegex(ValueError, "different observed B0"):
            fill.capture(self.base, self.source, self.image)

    def test_no_linked_input(self):
        (self.base / "another.so").write_bytes(self.image)
        (self.base / "B0.so").symlink_to("another.so")
        with self.assertRaisesRegex(ValueError, "missing original B0"):
            fill.capture(self.base, self.source, self.image)
