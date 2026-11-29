"""Physical exception-root release without changing original bodies or late events."""
from hashlib import sha256
from pathlib import Path
import gc
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import weakref

from tests import hia_service_bootstrap_observer as observer
from tests import hia_service_bootstrap_oracle as oracle
from tests import hia_service_bootstrap_support as support
from tests import hia_bootstrap_observer_recovery_history as history
from tools.qualify_hia_service_bootstrap_finite import _compare_terminal_late

ROOT = Path(__file__).resolve().parents[1]

PROBE = r"""
from pathlib import Path
import gc, hashlib, json, sys
sys.path.insert(0, sys.argv[1])
from tests import hia_service_bootstrap_observer as o, hia_service_bootstrap_oracle as oracle
lane = sys.argv[2]
backend = (None if lane == "original" else o.UnselectedBackend(compatibility=True)
           if lane == "unselected" else o.Backend("vm", None, compatibility=True))
cases = [c for c in oracle.cases()[0] if c["id"] in (
    "generator_protocol.throw-instance.outer0", "generator_protocol.throw-instance.outer1")]
rows = []
for repetition in range(4):
    noise = [{"allocation": [object(), object()]} for _ in range(repetition * 79)]
    for case in cases:
        boundary = o.CaseTerminal(case)
        late = []
        if backend is None:
            record, trace = oracle.observe(case, retain_world=boundary.retain)
        else:
            functions, namespace, captured = backend.select(case)
            record, trace = oracle.observe(case, functions=functions, namespace=namespace,
                captured_builtins=captured, retain_world=boundary.retain)
        raw, frozen = o.seal_record(record, late.append)
        terminal = boundary.finish()
        rows.append({"id": case["id"], "repetition": repetition,
                     "business_sha256": hashlib.sha256(raw).hexdigest(),
                     "late": late, "terminal": terminal})
        del boundary, record, trace, frozen
    del noise
print(json.dumps(rows, sort_keys=True))
"""


class ObserverExceptionRetentionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = {}
        for lane in ("original", "unselected", "vm"):
            child = subprocess.run([sys.executable, "-I", "-B", "-c", PROBE,
                                    str(ROOT), lane], cwd=ROOT, capture_output=True, timeout=30)
            if child.returncode or child.stderr:
                raise AssertionError("actual observer probe failed: " + child.stderr.decode())
            cls.results[lane] = json.loads(child.stdout)

    def test_actual_original_and_both_public_routes_keep_identical_complete_late_order(self):
        original = {row["id"]: row for row in self.results["original"][:2]}
        for lane, rows in self.results.items():
            self.assertEqual(len(rows), 8)
            for row in rows:
                with self.subTest(lane=lane, case=row["id"], repetition=row["repetition"]):
                    expected = original[row["id"]]
                    self.assertEqual(row["business_sha256"], expected["business_sha256"])
                    self.assertEqual(row["late"], expected["late"])
                    self.assertEqual(len(row["late"]), 4)
                    self.assertEqual(row["terminal"]["collection_calls"], 1)
                    self.assertEqual(row["terminal"]["gc_before"], row["terminal"]["gc_after"])

    def test_actual_reordered_or_missing_late_events_are_still_rejected(self):
        rows = self.results["original"][0]["late"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            expected = root / "expected.jsonl"
            expected.write_bytes(b"".join(oracle.canonical(row) + b"\n" for row in rows))
            for label, actual_rows, count in (("same", rows, 0),
                    ("reverse", list(reversed(rows)), 4), ("missing", rows[:-1], 1)):
                actual = root / (label + ".jsonl")
                actual.write_bytes(b"".join(oracle.canonical(row) + b"\n" for row in actual_rows))
                differences, unused_pin = _compare_terminal_late(actual, expected,
                    support.file_pin(actual), support.file_pin(expected), root / (label + ".diff"))
                self.assertEqual(differences, count)

    def test_external_exception_owner_is_not_cleared_or_certified_released(self):
        case = next(c for c in oracle.cases()[0]
                    if c["id"] == "generator_protocol.throw-instance.outer1")
        boundary = observer.CaseTerminal(case)
        record, trace = oracle.observe(case, retain_world=boundary.retain)
        raw, frozen = observer.seal_record(record, lambda event: None)
        errors = [world.generator_error for world in boundary._worlds]
        states = [(e.args, e.__traceback__, e.__context__, e.__cause__,
                   e.__suppress_context__, dict(e.__dict__)) for e in errors]
        references = list(boundary._refs)
        try:
            with self.assertRaisesRegex(ValueError, "survived the terminal boundary"):
                boundary.finish()
            self.assertTrue(any(reference() is not None for reference in references))
            for error, state in zip(errors, states):
                self.assertIs(error.args, state[0])
                self.assertIs(error.__traceback__, state[1])
                self.assertIs(error.__context__, state[2])
                self.assertIs(error.__cause__, state[3])
                self.assertEqual(error.__suppress_context__, state[4])
                self.assertEqual(error.__dict__, state[5])
        finally:
            del errors, states, record, trace, frozen
            gc.collect()

    def test_external_catalog_alias_keeps_its_contents_and_world_alive(self):
        case = next(c for c in oracle.cases()[0]
                    if c["id"] == "generator_protocol.throw-instance.outer1")
        boundary = observer.CaseTerminal(case)
        record, trace = oracle.observe(case, retain_world=boundary.retain)
        raw, frozen = observer.seal_record(record, lambda event: None)
        catalogs = [world.error_names for world in boundary._worlds]

        def snapshot():
            # Only scalar identities are captured; the catalogs are the actual
            # external owners of these exceptions and their World tracebacks.
            return [[(name, id(error), id(error.args), id(error.__traceback__),
                      id(error.__context__), id(error.__cause__),
                      error.__suppress_context__,
                      [(key, id(value)) for key, value in error.__dict__.items()])
                     for name, error in catalog] for catalog in catalogs]

        before = snapshot()
        references = list(boundary._refs)
        try:
            with self.assertRaisesRegex(ValueError, "survived the terminal boundary"):
                boundary.finish()
            self.assertEqual(snapshot(), before)
            self.assertTrue(any(reference() is not None for reference in references))
        finally:
            del catalogs, record, trace, frozen
            gc.collect()

    def test_external_unlinked_errors_keep_all_fields_and_one_collection(self):
        case = next(c for c in oracle.cases()[0] if c["method"] == "__init__")
        boundary = observer.CaseTerminal(case)
        world = oracle.World(case)
        error = RuntimeError("externally owned")
        cause, context = ValueError("cause"), LookupError("context")
        error.__cause__, error.__context__ = cause, context
        error.add_note("unchanged note")
        error.extra = ["retained"]
        state = (error.args, error.__traceback__, error.__context__, error.__cause__,
                 error.__suppress_context__, dict(error.__dict__))
        world.generator_error = error
        world.error_names.append(("external", error))
        boundary.retain(world)
        reference = weakref.ref(world)
        del world
        enabled, thresholds = gc.isenabled(), gc.get_threshold()
        with patch.object(gc, "collect", wraps=gc.collect) as collect:
            row = boundary.finish()
        collect.assert_called_once_with()
        self.assertIsNone(reference())
        self.assertEqual(row["collection_calls"], 1)
        self.assertEqual((gc.isenabled(), gc.get_threshold()), (enabled, thresholds))
        self.assertIs(error.args, state[0])
        self.assertIs(error.__traceback__, state[1])
        self.assertIs(error.__context__, state[2])
        self.assertIs(error.__cause__, state[3])
        self.assertEqual(error.__suppress_context__, state[4])
        self.assertEqual(error.__dict__, state[5])

    def test_new_source_relation_retains_complete_predecessor_and_refuses_other_bytes(self):
        raw = (ROOT / history.OBSERVER).read_bytes()
        self.assertEqual(history.pin(raw), history.RETENTION_PIN)
        prior = history._retention_predecessor(raw)
        self.assertEqual(history.pin(prior), history.CURRENT_PIN)
        self.assertEqual(history._retention_predecessor(prior), prior)
        with self.assertRaises(ValueError):
            history._retention_predecessor(raw + b"\n")
        offset = history.RETENTION_OFFSET
        changed = raw[:offset] + bytes([raw[offset] ^ 1]) + raw[offset + 1:]
        with self.assertRaises(ValueError):
            history._retention_predecessor(changed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
