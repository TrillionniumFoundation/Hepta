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
        physical = (ROOT / history.OBSERVER).read_bytes()
        physical = history._integration_predecessor(physical)
        raw = (history._block_vm_predecessor(physical)
               if history.pin(physical) == history.BLOCK_VM_PIN else physical)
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


class IndependentBlockObserverSourceTests(unittest.TestCase):
    def test_current_vm_source_and_complete_retention_predecessor_are_both_bound(self):
        current = (ROOT / history.OBSERVER).read_bytes()
        current = history._integration_predecessor(current)
        self.assertEqual(history.pin(current), history.BLOCK_VM_PIN)
        predecessor = history._block_vm_predecessor(current)
        self.assertEqual(history.pin(predecessor), history.RETENTION_PIN)
        before = bytes.fromhex(history.BLOCK_VM_BEFORE_HEX)
        after = bytes.fromhex(history.BLOCK_VM_AFTER_HEX)
        offset = history.BLOCK_VM_OFFSET
        self.assertEqual(predecessor[offset:offset + len(before)], before)
        self.assertEqual(predecessor[:offset] + after + predecessor[offset + len(before):],
                         current)
        self.assertEqual(history._block_vm_predecessor(predecessor), predecessor)
        self.assertEqual(history.pin(history._retention_predecessor(current)),
                         history.CURRENT_PIN)
        self.assertEqual(history.pin(history._restore(
            current, (ROOT / history.FIXTURE).read_bytes())), history.prior.CURRENT_PIN)

    def test_changed_vm_body_or_surrounding_current_source_is_refused(self):
        current = (ROOT / history.OBSERVER).read_bytes()
        current = history._integration_predecessor(current)
        for offset in (0, history.BLOCK_VM_OFFSET, len(current) - 1):
            changed = current[:offset] + bytes([current[offset] ^ 1]) + current[offset + 1:]
            with self.subTest(offset=offset):
                with self.assertRaises(ValueError):
                    history._block_vm_predecessor(changed)
                with self.assertRaises(ValueError):
                    history._retention_predecessor(changed)
        with self.assertRaises(ValueError):
            history._block_vm_predecessor(current + b"\n")

    def test_actual_bootstrap_vm_entry_keeps_buffers_and_rejects_native_consultation(self):
        import ctypes
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine
        from hepta.hia_program_runtime_prepared import prepare_runtime_program
        from unittest.mock import patch
        program = assemble_program(b"""hia-asm.v1 hepta.hia.program.v8 bootstrap_block_control
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:u8 = const() {"value":42}
  _ = buffer.store(v1,v3,v4)
  v5:u32 = const() {"value":2}
  v6:u32 = int.add.wrap(v5,v5)
  ret(v6)
end
""")
        seen = []
        original = _Machine.operation

        def operation(machine, instruction, environment, depth):
            seen.append(instruction['op'])
            return original(machine, instruction, environment, depth)

        with patch('hepta.hia_default_native.default_integer_image',
                   side_effect=AssertionError('bootstrap VM consulted package code')) as package, \
             patch('hepta.hia_program_runtime_dispatch.prepare_runtime_dispatch',
                   side_effect=AssertionError('bootstrap VM used opcode handlers')) as dispatch, \
             patch('hepta.hia_program_runtime_dispatch.fresh_machine',
                   side_effect=AssertionError('bootstrap VM used dispatch machine')) as fresh, \
             patch('hepta.hia_service_bootstrap_native.NativeServiceBootstrap.__init__',
                   side_effect=AssertionError('bootstrap VM mapped an image')) as mapping:
            entry = observer.VMEntry(prepare_runtime_program(program))
            request = ctypes.create_string_buffer(b'abcd', 4)
            output = ctypes.create_string_buffer(4)
            state = ctypes.create_string_buffer(b'wxyz', 4)
            with patch.object(_Machine, 'operation', new=operation):
                code = entry(request, 4, output, 4, state, 4)
            self.assertEqual(code, 4)
            self.assertEqual(request.raw, b'abcd')
            self.assertEqual(output.raw, b'*\0\0\0')
            self.assertEqual(state.raw, b'wxyz')
            self.assertEqual(entry.calls, 1)
            self.assertEqual(seen, ['const', 'const', 'buffer.store', 'const', 'int.add.wrap'])
            package.assert_not_called()
            dispatch.assert_not_called()
            fresh.assert_not_called()
            mapping.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
