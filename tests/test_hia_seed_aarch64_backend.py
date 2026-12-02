"""Finite direct AArch64 seed scope and actual native preflight controls."""
import ast
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_seed_backend import program as parent_program
from tools.generate_hia_seed_aarch64_backend import program
from tools.generate_hia_worker_config_json import document
from tools.hia_native_seed_test_support import NativeSeeds
from tools.qualify_hia_seed_aarch64_backend import native_call, refusal_cases, SIZE
from tools.qualify_hia_seed_cold_backend import Wire

ROOT = Path(__file__).resolve().parents[1]


class DirectAArch64SeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix="hia-aarch64-seed-")
        cls.seeds = NativeSeeds(ROOT, ROOT / "native/bootstrap/linux-x86_64/bin",
                               Path(cls.directory.name) / "construction")
        cls.flat = cls.seeds.compile((ROOT / "examples/hia_bootstrap/seed_aarch64_backend.hepta").read_bytes())

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_source_and_unchanged_complete_admission(self):
        self.assertEqual(render_assembly(document(program(), "seed_aarch64_backend")).encode(),
                         (ROOT / "examples/hia_bootstrap/seed_aarch64_backend.hepta").read_bytes())
        before = {node.name: node for node in ast.parse(parent_program()).body}
        after = {node.name: node for node in ast.parse(program()).body}
        entry = after.pop("seed_aarch64_backend")
        entry.name = "seed_backend"
        after[entry.name] = entry
        changed = {"enc", "patch", "resolve", "prologue"}
        for name in after.keys() & before.keys() - changed:
            self.assertEqual(ast.dump(before[name]), ast.dump(after[name]), name)

    def test_signed_unknown_and_malformed_refuse_before_output(self):
        for name, wire in refusal_cases():
            with self.subTest(name=name):
                result = native_call(self.flat, wire, b"\xa5" * SIZE, b"\x6d" * SIZE)
                self.assertIn(result[0], (0xFFFFFFFF, 0xFFFFFFFD))
                self.assertEqual(result[2], b"\xa5" * SIZE)

    def test_original_buffer_budgets_remain_exact(self):
        wire = Wire(4)
        wire.label("entry", function=True)
        wire.constant(3, 42)
        wire.returned(3)
        source = wire.pack()
        for source, out, work in ((source, b"\xa5" * (SIZE - 1), b"\x6d" * SIZE),
                                  (source, b"\xa5" * (SIZE + 1), b"\x6d" * SIZE),
                                  (source, b"\xa5" * SIZE, b"\x6d" * (SIZE - 1)),
                                  (b"\0" * (SIZE + 1), b"\xa5" * SIZE, b"\x6d" * SIZE)):
            with self.subTest(s=len(source), o=len(out), w=len(work)):
                result = native_call(self.flat, source, out, work)
                self.assertEqual(result[0], 0xFFFFFFFD)
                self.assertEqual(result[2], out)

    def test_output_capacity_is_dry_run_before_any_publication(self):
        wire = Wire(6)
        wire.label("entry", function=True)
        for slot in (3, 4, 5):
            wire.constant(slot, 0)
        descriptor = wire.words([7, 4, 4, 0])
        inputs, outputs = wire.words([1, 3, 4, 5]), wire.words([])
        for _ in range(8500):
            wire.op(38, descriptor, inputs, 4, outputs, 0)
        wire.returned(3)
        source = wire.pack()
        self.assertLess(len(source), SIZE)
        result = native_call(self.flat, source, b"\xa5" * SIZE, b"\x6d" * SIZE)
        self.assertEqual(result[0], 0xFFFFFFFE)
        self.assertEqual(result[2], b"\xa5" * SIZE)


if __name__ == "__main__":
    unittest.main()
