"""Diagnostic selection, honest scope and original-deadline refusal controls."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module
worker, owner = load("profile_worker"), load("profile_owner")

class DiagnosticControls(unittest.TestCase):
    def test_complete_count_must_match(self):
        with self.assertRaisesRegex(ValueError, "full-domain"):
            worker.selected([{"id": "a"}], (0,), 2)
    def test_duplicate_full_input_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate identities"):
            worker.selected([{"id": "a"}, {"id": "a"}], (0,), 2)
    def test_duplicate_selection_rejected(self):
        with self.assertRaisesRegex(ValueError, "full-domain"):
            worker.selected([{"id": "a"}], (0, 0), 1)
    def test_bool_and_out_of_bounds_selection_rejected(self):
        for indexes in ((True,), (-1,), (1,)):
            with self.subTest(indexes=indexes), self.assertRaises(ValueError):
                worker.selected([{"id": "a"}], indexes, 1)
    def test_selected_case_objects_are_not_rewritten(self):
        cases = [{"id": "a", "fault": {"type": "MemoryError"}}, {"id": "b"}]
        rows = worker.selected(cases, (1, 0), 2)
        self.assertIs(rows[0], cases[1]); self.assertIs(rows[1], cases[0])
    def test_timed_out_or_signalled_child_never_passes(self):
        exact = {"exit_code": 0, "timed_out": False, "interruption": None,
                 "owned_cleanup": {"reaped": True, "after": [], "signals": []}}
        owner.require_exit(exact)
        for change in ({"exit_code": -9}, {"timed_out": True},
                       {"owned_cleanup": {"reaped": True, "after": [], "signals": ["SIGTERM"]}},
                       {"owned_cleanup": {"reaped": False, "after": [], "signals": []}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                owner.require_exit({**exact, **change})
    def test_stream_mismatch_not_normalized(self):
        with tempfile.TemporaryDirectory() as temp:
            a, b = Path(temp)/"a", Path(temp)/"b"
            a.write_bytes(b'{"exception":"MemoryError"}\n')
            b.write_bytes(b'{"exception":"ValueError"}\n')
            with self.assertRaisesRegex(ValueError, "bytes differ"):
                owner.same_stream(a, b)
            b.write_bytes(a.read_bytes())
            self.assertEqual(owner.same_stream(a,b)["bytes"], len(a.read_bytes()))
    def test_symlink_output_not_followed(self):
        with tempfile.TemporaryDirectory() as temp:
            a, b = Path(temp)/"a", Path(temp)/"b"; a.write_bytes(b"original")
            b.symlink_to(a)
            with self.assertRaises(OSError): owner.read(b)
    def test_exact_full_inventory_pins_and_scope(self):
        self.assertEqual(worker.HEAD, owner.HEAD)
        self.assertEqual(worker.COMPLETE_BOOT_PIN["bytes"], 4764981)
        self.assertEqual(worker.SLOT_INPUT_PIN["bytes"], 1706521)
        self.assertEqual(worker.SLOT_INDEXES, (0,1,128,512,1024,2048,4096,5193,5194,6000,7000,7573))
        self.assertEqual(worker.BOOT_INDEXES, (0,1,200,231,232,1024,4096,8192,12000,13296,13297,15829))
        self.assertEqual((owner.BUDGET_SECONDS, owner.CHILD_SECONDS), (600,120))
    def test_profiling_preserves_return_and_explicitly_records_calls(self):
        value, elapsed, rows = worker.profile_call(lambda: sum(range(10)), True)
        self.assertEqual(value,45); self.assertGreater(elapsed,0)
        self.assertTrue(rows)
        self.assertTrue(all(set(("file","line","function","self_seconds","cumulative_seconds")) <= set(r) for r in rows))

if __name__ == "__main__":
    unittest.main()
