"""Development checks for the HIA author; hardware evidence is separate."""
import collections
import hashlib
import struct
import unittest
from pathlib import Path

from authoring.aarch64_darwin_cold_admission.cases import cases, fixture
from authoring.aarch64_darwin_cold_admission.generate import canonical, generate, source_program

ROOT = Path(__file__).resolve().parents[1]

def author_model():
    # This development-only execution checks the authored algorithm. It is not
    # a native execution qualification; qualify.py runs the emitted HIA image.
    namespace = {"readbuf": bytes, "mutbuf": bytearray, "u64": int, "u32": int,
        "length": len, "byte": lambda b, at: b[at],
        "store": lambda b, at, value: b.__setitem__(at, value & 255),
        "word_load": lambda b, at: struct.unpack_from("<Q", b, at)[0],
        "word_store": lambda b, at, value: struct.pack_into("<Q", b, at, value & ((1 << 64) - 1))}
    source, _ = source_program()
    exec(compile(source, "<authored-hia-development-model>", "exec"), namespace)
    return namespace["admit"]

class DarwinColdAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admit = staticmethod(author_model())

    def check_case(self, row):
        raw = row["input"]
        output = bytearray(b"\xa5" * row["capacity"])
        work = bytearray(row["workspace"])
        result = self.admit(raw, output, work)
        self.assertEqual(result, row["result"], row["label"])
        expected = row["expected"] + b"\xa5" * (row["capacity"] - len(row["expected"]))
        self.assertEqual(bytes(output), expected, row["label"])
        if row["category"] in ("capacity", "extent") and result != 128:
            self.assertEqual(work, bytes(row["workspace"]), row["label"])

    def test_original_mac_bytes_and_rebound_data(self):
        rows = [r for r in cases(False) if r["result"] == 128]
        self.assertEqual(len([r for r in rows if r["category"] == "original"]), 1)
        self.assertEqual(len([r for r in rows if r["category"] == "rebound-data"]), 3)
        for row in rows:
            self.check_case(row)

    def test_independently_rebound_semantic_refusals(self):
        rows = [r for r in cases(False) if r["category"] == "semantic"]
        self.assertGreater(len(rows), 1500)
        for row in rows:
            raw = row["input"]
            self.assertEqual(raw[:32], hashlib.sha256(raw[256:]).digest(), row["label"])
            self.check_case(row)

    def test_every_original_input_byte_is_bound(self):
        rows = [r for r in cases() if r["category"] == "prior-byte-binding"]
        self.assertEqual(len(rows), 4224)
        for row in rows:
            self.check_case(row)

    def test_input_output_and_workspace_boundaries(self):
        for row in cases(False):
            if row["category"] in ("extent", "capacity"):
                self.check_case(row)

    def test_source_reproduces_without_native_claim(self):
        assembly, report = generate()
        self.assertEqual((ROOT / "examples/hia_bootstrap/darwin_cold_construction_admit.hepta").read_bytes(), assembly)
        self.assertEqual((ROOT / "authoring/aarch64_darwin_cold_admission/definition.json").read_bytes(), canonical(report))
        self.assertTrue(report["sha_relation"]["complete_original_ast_inverse_exact"])
        self.assertFalse(report["native_admission_qualified"])
        self.assertFalse(report["full_darwin_cold_qualified"])
        self.assertFalse(report["receipt_data_proves_os_execution"])
        self.assertTrue(report["caller_must_supply_trusted_prior_trace_digest"])

    def test_fixture_has_six_complete_stages_and_original_request(self):
        request, trace = fixture()
        self.assertEqual(len(request), 224)
        self.assertEqual(len(trace), 6 * (64 + 512) + 512)
        for stage in range(6):
            self.assertEqual(trace[stage*576:stage*576+8], b"HIDCEV01")
            self.assertEqual(trace[stage*576+64:stage*576+72], b"HIDCOR01")
        self.assertEqual(trace[-512:-504], b"HIDCBR01")
        self.assertEqual(trace[-96:-64], hashlib.sha256(request).digest())
        categories = collections.Counter(r["category"] for r in cases())
        self.assertEqual(categories["prior-byte-binding"], 4224)

if __name__ == "__main__":
    unittest.main(verbosity=2)
