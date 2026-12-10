"""Complete workflow inverse and actual original generation control admission."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from tools import hia_background_bridge_generation_derivation as current
from tools import qualify_hia_background_bridge_generation_controls as history

ROOT = Path(__file__).resolve().parents[1]


class BackgroundBridgeGenerationControlsTests(unittest.TestCase):
    def test_complete_workflow_inverse_preserves_every_old_step_and_budget(self):
        raw = (ROOT / current.WORKFLOW).read_bytes()
        before = current.workflow_predecessor(raw)
        self.assertEqual(current.generation.current.pin(before), current.WORKFLOW_PIN)
        self.assertEqual(current.choose_workflow(before), raw)
        names = lambda body: [line for line in body.splitlines() if line.startswith(b'      - name:')]
        self.assertEqual(names(raw), names(before))
        for pattern in (rb'timeout-minutes: [0-9]+', rb'--kill-after=[0-9]+s [0-9]+s',
                        rb'--qualification-seconds [0-9]+', rb'trace=execve,execveat'):
            self.assertEqual(re.findall(pattern, raw), re.findall(pattern, before))
        self.assertEqual(raw.count(b'tools/qualify_hia_background_bridge_generation_controls.py --source '), 1)
        self.assertEqual(raw.count(b'from tools.hia_background_bridge_source_derivation import validate_preparation_selection'), 2)
        self.assertEqual(raw.count(b'tools/hia_background_bridge_native_prepare.py --background-bridge-profile background-full-u64-error-length-v1'), 1)
        self.assertEqual(before.count(b'tests.test_hia_generation_source_derivation tests.test_hia_generation_composite_successor'), 1)
        self.assertNotIn(b'tests.test_hia_generation_source_derivation tests.test_hia_generation_composite_successor', raw)
        for name in current.WORKFLOW_WATCHES:
            self.assertEqual(raw.count(("      - '" + name + "'\n").encode()), 1)

    def test_workflow_gate_budget_extra_step_and_partial_buffer_mutations_refuse(self):
        raw = (ROOT / current.WORKFLOW).read_bytes()
        markers = (b'timeout-minutes: 20', b'--kill-after=3s 240s',
                   b'tools/qualify_hia_background_bridge_generation_controls.py --source ',
                   b'background-full-u64-error-length-v1',
                   b'tests.test_hia_background_bridge_generation_derivation',
                   b'from tools.hia_background_bridge_source_derivation import validate_preparation_selection')
        for marker in markers:
            self.assertIn(marker, raw)
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                current.workflow_predecessor(raw.replace(marker, b'unregistered', 1))
        for changed in (raw + b'\n', raw[:-1], bytearray(raw),
                        raw.replace(b'      - name:', b'      - name: unreviewed\n      - name:', 1)):
            with self.assertRaises(ValueError):
                current.workflow_predecessor(changed)

    def test_all_original_39_ids_and_complete_source_pins_remain_exact(self):
        read = lambda name: (ROOT / name).read_bytes()
        ids = history.original_ids(read)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual([sum(name.startswith(module + '.') for name in ids)
                          for module, *_ in history.ORIGINALS], [12, 27])
        for module, *_ in history.ORIGINALS:
            changed = module.replace('.', '/') + '.py'
            with self.subTest(module=module), self.assertRaises(ValueError):
                history.original_ids(lambda name: read(name) + (b'\n' if name == changed else b''))

    def test_complete_fixture_inputs_preserve_physical_capture_and_source_only_scope(self):
        capture = current.qualifier.previous.PhysicalInputs(ROOT)
        replacements, names, ids, profile, bridge = history.selected_inputs(capture)
        self.assertEqual(len(replacements), 12)
        self.assertEqual(len(ids), 39)
        self.assertEqual(profile['control_counts'], [18, 11])
        self.assertTrue(set(current.generation.SUPPORT) <= set(names))
        self.assertTrue(set(current.generation.retained_fixture_inputs(capture)) <= set(names))
        self.assertTrue(set(current.FIXTURE_AUTHORS) <= set(names))
        self.assertNotIn(current.SELF, names)
        self.assertNotIn(history.SELF, names)
        for name, raw in replacements.items():
            physical = (ROOT / name).read_bytes()
            self.assertNotEqual(physical, raw)
            self.assertEqual(capture.rows[name][:2], current.generation.current.pin(physical))
        capture.verify()

    def test_actual_child_refuses_changed_source_and_missing_original_case_before_run(self):
        ids = history.original_ids(lambda name: (ROOT / name).read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            changed = history.ORIGINALS[0][0].replace('.', '/') + '.py'
            path = root / changed
            path.parent.mkdir(parents=True)
            path.write_bytes((ROOT / changed).read_bytes() + b'\n')
            output = root / 'changed-results.json'
            result = subprocess.run([sys.executable, '-I', '-B', '-c', history.CHILD,
                str(root), str(output), json.dumps(ids), json.dumps(history.ORIGINALS)],
                capture_output=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'complete original generation control source differs', result.stderr)
            self.assertFalse(output.exists())
            output = root / 'missing-results.json'
            result = subprocess.run([sys.executable, '-I', '-B', '-c', history.CHILD,
                str(ROOT), str(output), json.dumps(ids[:-1]), json.dumps(history.ORIGINALS)],
                capture_output=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'complete original 12+27 identities differ', result.stderr)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
