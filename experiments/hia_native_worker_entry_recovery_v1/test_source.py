"""Source controls for the actual bound-entry construction boundary."""
from hashlib import sha256
import ast
import struct
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from experiments.hia_native_worker_entry_recovery_v1 import qualify_entry as selected


class EntrySourceTests(unittest.TestCase):
    def test_actual_entry_author_and_manifest_preliminary_reads_refuse_fifo(self):
        script = r'''
import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from experiments.hia_native_worker_entry_recovery_v1 import qualify_entry as q
q.HERE=Path(sys.argv[2]);q.AUTHOR_FILES=("qualify_entry.py",)
os.mkfifo(q.HERE/"qualify_entry.py");os.mkfifo(q.HERE/"SOURCE_PINS.json")
for call in (q.capture_author,q.load_inputs):
    try:call()
    except q.admission.SourceRefused:pass
    else:raise AssertionError("nonregular preliminary source accepted")
print("REFUSED")
'''
        with tempfile.TemporaryDirectory(prefix="hia-entry-preliminary-") as directory:
            result = subprocess.run([sys.executable, "-I", "-B", "-c", script,
                                     str(Path(selected.__file__).resolve().parents[2]), directory],
                                    capture_output=True, text=True, timeout=2)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "REFUSED\n")
        self.assertEqual(result.stderr, "")

    def test_complete_original_inputs_and_exact_dependency_pin(self):
        manifest, _, captured, dependencies = selected.load_inputs()
        self.assertEqual(len(captured), 16)
        self.assertEqual(len(dependencies), 8)
        self.assertEqual(manifest["dependency_source"], selected.DEPENDENCY)
        self.assertFalse(manifest["whole_worker_release_qualified"])
        self.assertFalse(manifest["subject_publication_authorized"])
        for stem in selected.PROGRAMS:
            self.assertIn("examples/hia_bootstrap/" + stem + ".hepta", captured)

    def test_four_original_capabilities_are_ordered_and_explicit(self):
        self.assertEqual(selected.CAPABILITIES, (
            "hia-worker-install-owner", "hia-subprocess",
            "hia-source-build", "hia-source-capture"))
        self.assertEqual(selected.ENTRY_LAYOUT, {
            "prefix_bytes": 976, "pins": 824, "metadata": 952,
            "holes": {"policy_hole": 428, "sha_hole": 797}})
        self.assertEqual(len(selected.PROGRAMS), 7)

    def test_source_capture_request_carries_independent_pins_and_exact_order(self):
        rows = [("one.hepta", "first.hepta", b"abc"),
                ("two.hepta", "second.hepta", b"xyz")]
        wire = selected.capture_frame(7, rows)
        self.assertEqual(wire[:32], struct.pack("<8sQ8sQ", b"HIACAP01", 7, b"HIANAM01", 2))
        at = 32
        for path, alias, raw in rows:
            self.assertEqual(struct.unpack_from("<3Q", wire, at), (len(path), len(alias), len(raw)))
            self.assertEqual(wire[at + 24:at + 56], sha256(raw).digest())
            self.assertEqual(wire[at + 56:at + 56 + len(path) + len(alias)],
                             (path + alias).encode())
            at += 56 + len(path) + len(alias)
        self.assertEqual(at, len(wire))
        native_lengths = selected.capture_frame(7, rows, native_lengths=True)
        self.assertEqual(native_lengths[:8], b"HIACAP02")
        self.assertEqual(struct.unpack_from("<Q", native_lengths, 48)[0], 0)

    def test_packet_transport_preserves_every_source_byte(self):
        rows = [("first.hepta", "x.hepta", b"\x00\xff\n"),
                ("second.hepta", "y.hepta", bytes(range(256)))]
        expected = (struct.pack("<8sQ", b"HIANAM01", 2)
                    + struct.pack("<2Q", 7, 3) + b"x.hepta" + b"\x00\xff\n"
                    + struct.pack("<2Q", 7, 256) + b"y.hepta" + bytes(range(256)))
        self.assertEqual(selected.named_packet(rows), expected)
        self.assertEqual(selected.named_packet(rows[:1], b"HIARAW01"), b"\x00\xff\n")
        with self.assertRaises(selected.admission.SourceRefused):
            selected.named_packet(rows, b"HIARAW01")

    def test_binding_preserves_complete_prefix_suffix_and_extent(self):
        unbound = bytes((n % 251 for n in range(1400)))
        pins = bytes(range(128))
        at = selected.ENTRY_LAYOUT["pins"]
        bound = unbound[:at] + pins + unbound[at + 128:]
        selected.verify_bound(unbound, bound, pins)
        for changed in (bound + b"x", bound[:-1], bytes((bound[0] ^ 1,)) + bound[1:],
                        bound[:at + 128] + bytes((bound[at + 128] ^ 1,)) + bound[at + 129:]):
            with self.assertRaises(selected.admission.SourceRefused):
                selected.verify_bound(unbound, changed, pins)
        with self.assertRaises(selected.admission.SourceRefused):
            selected.verify_bound(unbound, bound, bytes(127))

    def test_capture_transport_preserves_existing_group_limit(self):
        row = ("x.hepta", "x.hepta", b"x")
        selected.capture_frame(0, [row] * 128)
        for rows in ([], [row] * 129):
            with self.assertRaises(selected.admission.SourceRefused):
                selected.capture_frame(0, rows)
        with self.assertRaises(selected.admission.SourceRefused):
            selected.capture_frame(-1, [row])

    def test_original_subprocess_inventory_is_retained_without_fixture_owner(self):
        _, _, captured, _ = selected.load_inputs()
        tree = ast.parse(captured["tests/test_hia_subprocess.py"])
        klass = next(n for n in tree.body if isinstance(n, ast.ClassDef)
                     and n.name == "NativeSubprocessTests")
        tests = [n.name for n in klass.body if isinstance(n, ast.FunctionDef)
                 and n.name.startswith("test_")]
        self.assertEqual(len(tests), 17)
        self.assertIn("test_deadline_stops_and_reaps_the_original_child", tests)
        self.assertIn("test_parent_death_cancels_and_reaps_with_a_durable_receipt", tests)
        self.assertIn("test_native_process_trace_contains_no_interpreter_or_shell", tests)
        self.assertNotIn("FIXTURE_OWNER", (selected.HERE / "qualify_entry.py").read_text())

    def test_qualification_records_current_business_provider_limit(self):
        source = (selected.HERE / "qualify_entry.py").read_text()
        self.assertIn('"native_business_provider_implemented": False', source)
        self.assertIn('"fixture_owner_used_for_bound_entry": False', source)
        self.assertIn('"source_boundary":', source)
        tree = ast.parse(source)
        strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
                   and isinstance(n.value, str)]
        self.assertIn("non-cold-component-control.json", strings)
        self.assertIn("must-not-publish-worker", strings)


if __name__ == "__main__":
    unittest.main()

