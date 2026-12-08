"""Current-source custody for explicit fixed-domain behavior execution."""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from tests import hia_bootstrap_fixed_controls as controls
from tools import hia_bootstrap_carrier_predecessor as carrier
from tools import hia_bootstrap_discovery_source_history as history
from tools import hia_bootstrap_discovery_control_view as entry
from tools import hia_bootstrap_source_history as fixed
from tools import qualify_hia_behavior_imports as gate

ROOT = Path(__file__).resolve().parents[1]


class BehaviorDiscoveryEntryTests(unittest.TestCase):
    def stage(self):
        rows = controls._physical_rows(ROOT)
        temporary = TemporaryDirectory(prefix='hia-discovery-entry-actual-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve() / 'source'
        for name, (raw, mode) in rows.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        controls._verify(ROOT, rows)
        return root, Path(temporary.name)

    def test_preparation_is_data_only_and_keeps_both_fixed_generations(self):
        code = (
            'import sys,importlib.abc,tempfile,json\n'
            'from pathlib import Path\n'
            'class Block(importlib.abc.MetaPathFinder):\n'
            ' def find_spec(self,name,path=None,target=None):\n'
            "  if name.split('.')[0] in ('hepta','tests'): raise RuntimeError('product import: '+name)\n"
            'sys.meta_path.insert(0,Block())\n'
            'sys.path.insert(0,' + repr(str(ROOT)) + ')\n'
            'from tools import hia_bootstrap_discovery_control_view as e\n'
            'from tools import hia_bootstrap_carrier_predecessor as c\n'
            'with e.predecessor_view(Path(' + repr(str(ROOT)) + ')) as (root,report):\n'
            ' assert c.identity((root/c.PREPARATION).read_bytes())==c.PREPARATION_CURRENT\n'
            ' assert len(report["source_successor"]["entries"])==3\n'
            ' assert not report["current_semantics_qualified"]\n'
            'assert report["actual_and_prepared_unchanged"]\n'
            "assert not any(n.split('.')[0] in ('hepta','tests') for n in sys.modules)\n"
            'print(json.dumps({"complete":True,"entries":3}))\n'
        )
        result = subprocess.run([sys.executable, '-I', '-B', '-c', code],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        self.assertEqual(json.loads(result.stdout), {'complete': True, 'entries': 3})
        self.assertEqual(sha256((ROOT / 'tests/fixtures/hia_bootstrap_discovery_successor_v1.json').read_bytes()).hexdigest(),
                         'fb389368d540e1ee59fdbd260cbcc8b16c08abca04f68b0c3737b8519c09bb1c')
        self.assertEqual(sha256((ROOT / fixed.HELPER).read_bytes()).hexdigest(), history.FIXED_READER_SHA256)

    def test_current_preparer_and_entry_inputs_cannot_change_during_reference_use(self):
        root, folder = self.stage()
        for name in (history.PREPARATION, entry.SELF, gate.SELF):
            path = root / name
            raw, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
            for action in ('bytes', 'mode', 'missing', 'symlink'):
                try:
                    with self.subTest(name=name, action=action), self.assertRaises((ValueError, FileNotFoundError)):
                        with entry.predecessor_view(root, extra_inputs=(gate.SELF,)):
                            if action == 'bytes':
                                path.write_bytes(raw + b'\n# late current input\n')
                            elif action == 'mode':
                                path.chmod(mode ^ 0o100)
                            else:
                                path.unlink()
                                if action == 'symlink':
                                    path.symlink_to(ROOT / name)
                finally:
                    if path.is_symlink():
                        path.unlink()
                    path.write_bytes(raw)
                    path.chmod(mode)
        with entry.predecessor_view(root, extra_inputs=(gate.SELF,)):
            pass

    def test_outer_original_view_rejects_scope_drift_and_final_callback_changes(self):
        root, folder = self.stage()
        with self.assertRaises(ValueError):
            with entry.original_view(root, folder / 'changed-scope') as (_, report, _):
                report['actual_discovery_preparation']['current_graph_qualified'] = True
        path = root / history.PREPARATION
        raw = path.read_bytes()
        changed = False
        def take(selected):
            nonlocal changed
            value = selected.read_bytes()
            if selected == root / entry.SELF and not changed:
                path.write_bytes(raw + b'\n# callback after an earlier current member\n')
                changed = True
            return value
        try:
            with self.assertRaises(ValueError):
                with entry.predecessor_view(root, take=take):
                    self.fail('a late physical mutation reached reference execution')
            self.assertTrue(changed)
        finally:
            path.write_bytes(raw)

    def test_real_current_import_entry_preserves_all_original_methods_and_faults(self):
        with TemporaryDirectory(prefix='hia-current-import-qualified-') as directory:
            output = Path(directory) / 'output'
            report = gate.qualify(ROOT, output)
            self.assertEqual(report['status'], 'PASS')
            self.assertEqual(report['consumption']['planned'], list(gate.IDS))
            self.assertEqual(report['consumption']['successes'], list(gate.IDS))
            self.assertEqual(len(report['consumption']['subtests']), 329)
            self.assertEqual(sum(row['test_id'] == gate.IDS[2]
                                 for row in report['consumption']['subtests']), 308)
            self.assertEqual(report['physical_before_scope'], 'FIXED_D_DATA_VIEW')
            actual = report['actual_discovery_preparation']
            self.assertTrue(actual['actual_and_prepared_unchanged'])
            self.assertEqual(actual['actual_current_before'], actual['actual_current_after'])
            self.assertEqual(actual['actual_current_before'][history.SOURCE]['sha256'],
                             history.CURRENT_SERVICE['sha256'])
            self.assertEqual(report['physical_before'][history.SOURCE]['sha256'],
                             fixed.CURRENT_SERVICE['sha256'])
            self.assertFalse(actual['current_semantics_qualified'])
            self.assertFalse(report['current_graph_qualified'])
            self.assertEqual(json.loads((output / 'result.json').read_bytes()), report)
            self.assertEqual(report['fixed_domain_result']['sha256'],
                             sha256((output / 'fixed/result.json').read_bytes()).hexdigest())

    def test_a_successful_original_child_cannot_hide_late_current_preparer_changes(self):
        root, folder = self.stage()
        path = root / history.PREPARATION
        raw = path.read_bytes()
        run, reached = gate.subprocess.run, []
        def mutate(*args, **kwargs):
            result = run(*args, **kwargs)
            self.assertEqual(result.returncode, 0)
            reached.append(result.returncode)
            path.write_bytes(raw + b'\n# after the real original child\n')
            return result
        output = folder / 'late-child'
        try:
            with mock.patch.object(gate.subprocess, 'run', mutate), self.assertRaises(ValueError):
                gate.qualify(root, output)
            self.assertEqual(reached, [0])
            self.assertEqual(json.loads((output / 'fixed/result.json').read_bytes())['status'], 'PASS')
            outer = json.loads((output / 'result.json').read_bytes())
            self.assertEqual(outer['status'], 'FAIL')
            self.assertIn('terminal_error', outer)
            self.assertNotIn('actual_and_prepared_unchanged', outer['actual_discovery_preparation'])
        finally:
            path.write_bytes(raw)


if __name__ == '__main__':
    unittest.main()
