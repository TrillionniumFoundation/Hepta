"""Source reconstruction, independent HIA VM, and admission tests with no native exec."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native_selector as n
from generate_selector import generate
from hepta.hia_program_runtime import _Machine, _Owner, _View


class SelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = (HERE / "pair_selector.hepta").read_bytes()
        cls.program = n.cold.assemble_program(cls.src)
        cls.base = (n.cold.ROOT / n.cold.BASE).read_bytes()
        cls.wire = n.cold.assemble_program(cls.base).canonical_bytes

    def test_reconstruct_and_recheck_source(self):
        self.assertEqual(generate(), self.src)
        self.assertTrue(self.src.startswith(b"hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n"))
        self.assertEqual(n.digest(self.src), n.SELECTOR_SOURCE)
        self.assertEqual(self.program.sha256, n.SELECTOR_CORE)

    def test_committed_subjects(self):
        receipt = n.cold._decode((HERE / "native_selector.json").read_bytes())
        self.assertEqual(receipt["status"], "PASS")
        self.assertEqual(receipt["script_sha256"], n.digest(Path(n.__file__).read_bytes()))
        self.assertEqual(receipt["cold_helper_sha256"], n.digest(Path(n.cold.__file__).read_bytes()))
        self.assertEqual(receipt["selector_image_sha256"], n.SELECTOR_IMAGE)
        self.assertEqual(receipt["selector_source_sha256"], n.digest(self.src))
        self.assertEqual(receipt["frontend_image_sha256"], n.FRONT_IMAGE)
        self.assertEqual(receipt["frontend_calls"], 44)
        self.assertEqual(receipt["native_acceptances"], 109)
        self.assertEqual(receipt["native_refusals"], 110)
        self.assertEqual(len(receipt["refused_sha256"]), 102)
        self.assertEqual(len(receipt["refused_frontend_subjects"]), 8)
        for (i, expected, assembly), row in zip(n.cases(self.base), receipt["subjects"], strict=True):
            checked = n.cold.assemble_program(assembly)
            self.assertEqual(n.cold.request_for(checked)[2], expected)
            self.assertEqual(row["core"], checked.sha256)
            self.assertEqual(row["assembly"], n.digest(assembly))
            self.assertEqual(row["descriptor"], expected.hex())
            self.assertEqual(row["variant"], i)

    def probe(self, wire, result, output=b"", capacity=7, space=57, fill=0x5a):
        machine = _Machine(self.program, 2000000, 0, None, 32)
        src = _Owner(-1, bytearray(wire))
        dst = _Owner(-2, bytearray([0xa5]) * capacity)
        tmp = _Owner(-3, bytearray([fill]) * space)
        values = machine.invoke(machine.functions["f0"], [_View(src, False), _View(dst, True), _View(tmp, True)])
        self.assertEqual(values, [result])
        self.assertEqual(src.data, wire)
        self.assertEqual(dst.data, output.ljust(capacity, b"\xa5"))
        if result == 0xfffffffe:
            self.assertEqual(tmp.data, bytearray([fill]) * space)
        self.assertFalse(machine.owners or machine.chains)
        self.assertEqual(machine.loans_started, machine.loans_ended)

    def test_vm_output_and_scratch_limits(self):
        for capacity in (0, 1):
            self.probe(self.wire, 0xfffffffe, capacity=capacity)
        for scratch in (0, 56):
            self.probe(self.wire, 0xfffffffe, space=scratch)
        self.probe(self.wire, 2, b"\x02\0", capacity=2, fill=0)
        self.probe(self.wire, 2, b"\x02\0", fill=255)
        self.probe(self.wire.ljust(8193), 0xffffffff)

    def test_vm_valid_order_and_long_prefixes(self):
        for i, descriptor, assembly in n.cases(self.base):
            if i == 2 and descriptor in (b"\0\1", b"\5\0"):
                self.probe(n.cold.assemble_program(assembly).canonical_bytes, 2, descriptor)
        altered = self.wire.replace(b'"args":["lt","x","y"]', b'"args":["lt","y","x"]')
        self.probe(altered, 2, b"\x02\x01")

    def test_vm_no_partial_write_on_invalid_graph(self):
        for label, case in n.edited(self.wire):
            if label in {"alias-formals", "unknown-key", "compare-args",
                         "reserved-_init", "duplicate-key", "return-input", "escapes", "long-name",
                         "result-redefines-x", "NUL"}:
                with self.subTest(label):
                    self.probe(case, 0xffffffff)

    def test_equal_descriptor_does_not_authorize_another_core(self):
        with patch.object(n, "_execute", return_value=b"\x02\0"):
            checked, name, request = n.select_checked(None, None, self.wire, self.base)
            self.assertEqual((checked.canonical_bytes, name, request), (self.wire, "calculate", b"\x02\0"))
            other = self.base.replace(b"selectcost", b"renamed")
            with self.assertRaisesRegex(ValueError, "disagreement"):
                n.select_checked(None, None, self.wire, other)
        with patch.object(n, "_execute", return_value=b"\x03\0"):
            with self.assertRaisesRegex(ValueError, "disagreement"):
                n.select_checked(None, None, self.wire, self.base)

    def test_image_pins_before_native_execution(self):
        with patch.object(n.cold, "execute") as execute:
            with self.assertRaisesRegex(ValueError, "selector ELF"):
                n._execute(None, bytes(n.IMAGE_BYTES), self.wire)
            with self.assertRaisesRegex(ValueError, "assembly frontend"):
                n.frontend_json(None, None, bytes(303074), self.base)
            with self.assertRaisesRegex(ValueError, "B3"):
                n.build(None, bytes(628108), None, self.src)
            execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
