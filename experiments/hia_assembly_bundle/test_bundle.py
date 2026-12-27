"""Unit boundaries must preserve canonical Core and existing admission failures."""
from pathlib import Path
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bundle as b

HEADER = b"hia-asm.v2 hepta.hia.program.v9 joined\nexports(answer)\n"
CHILD = b"""fn twice(x:u32) -> (u32) effects() entry(start)
block start(*)
  y:u32 = int.add.wrap(x,x)
  ret(y)
end
"""
PARENT = b"""fn answer(x:u32) -> (u32) effects() entry(start)
block start(*)
  z:u32 = call twice(x)
  ret(z)
end
"""
PARTS = [HEADER + PARENT, HEADER + CHILD]


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.p = b.asm.assemble_program(HEADER + PARENT + CHILD)
        self.pin = self.p.sha256
        self.raw = b.encode(self.p)

    def test_ordered_v2_and_v1(self):
        for parts in [PARTS, [HEADER + PARENT + CHILD]]:
            joined, spans = b.units(parts)
            self.assertEqual(joined.canonical_bytes, self.p.canonical_bytes)
            self.assertEqual(b.encode(joined), self.raw)
        self.assertEqual(b.decode(self.raw, self.pin).canonical_bytes, self.p.canonical_bytes)
        self.assertEqual(json.loads(self.raw)["units"][0]["source"], b.asm.render_assembly(self.p))

    def test_split_rechecks_public_interface_and_derived_calls(self):
        # Lower a budget only in this test to make both functions straddle it.
        with patch.object(b.asm, "MAX_LINES", 10):
            with self.assertRaises(b.asm.HIAAssemblyRejected):
                b.asm.assemble_program(HEADER + PARENT + CHILD)
            split = b.encode(self.p)
            doc = json.loads(split)
            self.assertEqual(len(doc["units"]), 2)
            row = doc["units"][0]["imports"][0]
            self.assertEqual((row["owner"], row["call_sites"], row["signature"]["name"]), (1, 1, "twice"))
            self.assertEqual(row["signature"]["returns"], ["u32"])
            self.assertEqual(b.decode(split, self.pin).canonical_bytes, self.p.canonical_bytes)
            row["signature"]["effects"].append("read")
            with self.assertRaisesRegex(b.Refused, "E_ENVELOPE"):
                b.decode(b.wire(doc), self.pin)
        with self.assertRaisesRegex(b.Refused, "E_PARTITION"):
            b.decode(split, self.pin)

    def test_whole_core_rejects_missing_and_mistyped_calls(self):
        for other in [[], [PARTS[1].replace(b"u32", b"u64")]]:
            with self.subTest(other=other), self.assertRaises(b.asm.HIAProgramRejected):
                b.units(PARTS[:1] + other)

    def test_whole_core_handles_recursion_exactly_like_inline_source(self):
        child = CHILD.replace(b"int.add.wrap(x,x)", b"call answer(x)")
        expected = b.asm.assemble_program(HEADER + PARENT + child)
        checked, _ = b.units([PARTS[0], HEADER + child])
        self.assertEqual(checked.canonical_bytes, expected.canonical_bytes)

    def test_fragment_identity_and_order(self):
        for bad, reason in [([], "E_UNIT_COUNT"), (PARTS * 2, "E_DEFINITION"),
                            ([PARTS[0], PARTS[1].replace(b"joined", b"z")], "E_INTERFACE"),
                            ([PARTS[0], PARTS[1].replace(b"exports(answer)", b"exports(twice)")], "E_INTERFACE")]:
            with self.subTest(reason=reason), self.assertRaisesRegex(b.Refused, reason):
                b.units(bad)
        reordered, _ = b.units(PARTS[::-1])
        self.assertNotEqual(reordered.sha256, self.pin)
        with self.assertRaisesRegex(b.Refused, "E_EXPECTED_CORE"):
            b.decode(b.encode(reordered), self.pin)

    def test_aggregate_limits(self):
        for key in ("MAX_FUNCTIONS", "MAX_OPERATIONS", "MAX_BLOCKS", "MAX_SOURCE_BYTES"):
            with self.subTest(key=key), patch.object(b.asm, key, 1), self.assertRaises(b.Refused):
                b.units(PARTS)
        with patch.object(b.asm, "MAX_LINES", 6), self.assertRaisesRegex(b.Refused, "E_FUNCTION_LINES"):
            b.encode(self.p)

    def test_exact_wire_and_independent_pin(self):
        doc = json.loads(self.raw)
        unit = doc["units"][0]
        for key, value in [("extra", 0), ("functions", 2.0), ("sha256", "1"*64),
                           ("source", unit["source"]+"\n"),
                           ("source", unit["source"].replace("int.add.wrap", "int.sub.wrap"))]:
            with self.subTest(key=key), self.assertRaises(b.Refused):
                b.decode(b.wire(dict(doc, units=[dict(unit, **{key: value})])), self.pin)
        for changed in [self.raw+b" ", b'{"units":[],'+self.raw[1:]]:
            with self.assertRaises(b.Refused):
                b.decode(changed, self.pin)
        with self.assertRaisesRegex(b.Refused, "E_EXPECTED_CORE"):
            b.decode(self.raw, "0"*64)

    def test_cli_explicit_missing_call_error_has_no_partial_output(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.hepta"
            path.write_bytes(PARTS[0])
            p = subprocess.run([sys.executable, "-I", "-S", "-B", b.__file__, "author", path],
                               capture_output=True, timeout=30)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(p.stdout, b"")
            self.assertEqual(json.loads(p.stderr)["code"], "E_HIA_CALL")


if __name__ == "__main__":
    unittest.main()
