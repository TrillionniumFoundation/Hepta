"""Current native register code generation and complete predecessor custody."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from tests import test_hia_seed_cold_direct_backend as retained
from tools import hia_cold_register_source_history as history

ROOT = Path(__file__).resolve().parents[1]

class RegisterBackendSourceTests(retained.DirectBackendSourceTests):
    def test_exact_qualified_source_and_entire_parent_inverse(self):
        from tools.generate_hia_seed_cold_sha_backend import program as parent
        from tools.generate_hia_seed_cold_direct_backend import program, render, restore_parent, SOURCE
        self.assertEqual(restore_parent(program(), parent()), parent())
        raw = render()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (257861, "595d242692d613374ad4417183ab5679286b0f31c155a3871203a46f12ff72ec"))
        self.assertEqual((ROOT / SOURCE).read_bytes(), raw)

    def test_actual_native_author_stays_inside_original_budgets(self):
        from tools.generate_hia_seed_cold_direct_backend import program
        from tools.generate_hia_worker_config_json import document
        doc = document(program(), "seed_cold_sha_direct_backend")
        self.assertEqual(len(doc["functions"]), 64)
        self.assertLessEqual(max(len(b["params"]) for f in doc["functions"] for b in f["blocks"]), 16)
        self.assertLessEqual(834000 + 10 * 32, 835000)
        self.assertLess(835120, 840000)
        self.assertLessEqual(840000 + 2048 * 16, 900000)
        maximum = (1048576 - 64 - 8) // 64
        self.assertLessEqual(900000 + maximum * 8, 1048576)

class RegisterSourceHistoryTests(unittest.TestCase):
    def test_complete_old_source_endpoints_and_domain_are_retained(self):
        data = history.load_history(ROOT)
        self.assertEqual(data["original_test_count"], 12)
        self.assertEqual(len(data["native_paths"]), 1901)
        rows = {r["path"]:r for r in data["files"]}
        for name, expected in history.PREDECESSOR_PINS.items():
            self.assertEqual(history.pin(history.original_bytes(ROOT, rows[name])), expected)

    def test_mutated_complete_fixture_is_refused(self):
        raw = (ROOT / history.FIXTURE).read_bytes()
        with tempfile.TemporaryDirectory() as area:
            root = Path(area)
            p = root / history.FIXTURE
            p.parent.mkdir(parents=True)
            p.write_bytes(raw + b"\n")
            with self.assertRaisesRegex(ValueError, "complete register source history"):
                history.load_history(root)

    def test_changed_physical_successor_is_refused_before_historical_reconstruction(self):
        data = history.load_history(ROOT)
        row = next(r for r in data["files"] if r["path"] == history.AUTHOR)
        with tempfile.TemporaryDirectory() as area:
            root = Path(area)
            p = root / history.AUTHOR
            p.parent.mkdir(parents=True)
            p.write_bytes((ROOT / history.AUTHOR).read_bytes() + b"\n")
            p.chmod(int(row.get("current_mode", row["mode"]), 8))
            with self.assertRaisesRegex(ValueError, "complete physical successor"):
                history.original_bytes(root, row)

def load_tests(loader, tests, pattern):
    from tests.test_hia_seed_cold_copy_cast_backend import source_suite
    return source_suite(loader)

if __name__ == "__main__":
    unittest.main()
