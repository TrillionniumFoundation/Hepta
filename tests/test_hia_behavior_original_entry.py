"""Current physical entry to the complete frozen behavior methods."""
from __future__ import annotations
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest
import zlib

from tools import hia_behavior_source_history as behavior
from tools import hia_bootstrap_carrier_predecessor as carrier
from tools import qualify_hia_behavior_imports as gate
from tests import test_hia_bootstrap_carrier_predecessor as controls

ROOT = Path(__file__).resolve().parents[1]


class BehaviorOriginalEntryTests(unittest.TestCase):
    stage = controls.BootstrapCarrierPredecessorTests.stage

    def output(self):
        temporary = TemporaryDirectory(prefix='hia-behavior-original-entry-')
        self.addCleanup(temporary.cleanup)
        return Path(temporary.name).resolve()

    def test_complete_preparation_relation_preserves_fixed_v7_bytes_and_methods(self):
        raw = (ROOT / carrier.PREPARATION).read_bytes()
        prior = carrier.preparation_predecessor(raw)
        original = json.loads((ROOT / carrier.BEHAVIOR_FIXTURE).read_bytes())
        record = original['entries'][carrier.PREPARATION]['current']
        self.assertEqual(prior, zlib.decompress(base64.b64decode(record['zlib_base64'], validate=True)))
        self.assertEqual(carrier.identity(raw), carrier.PREPARATION_CURRENT)
        self.assertEqual(carrier.identity(prior), carrier.PREPARATION_PRIOR)
        self.assertIs(carrier.preparation_predecessor(prior), prior)
        self.assertEqual(prior.replace(carrier._PREPARATION_OLD, carrier._PREPARATION_NEW, 1), raw)
        self.assertEqual(raw.replace(carrier._PREPARATION_NEW, carrier._PREPARATION_OLD, 1), prior)
        for invalid in (raw + b'\n', prior + b'\n', raw[:-1], bytearray(raw),
                        raw.replace(b'case.assertEqual', b'case.assertFalse', 1)):
            with self.subTest(source=type(invalid).__name__, size=len(invalid)):
                with self.assertRaises(ValueError):
                    carrier.preparation_predecessor(invalid)
        self.assertEqual(carrier.identity((ROOT / carrier.BEHAVIOR_READER).read_bytes()), carrier.BEHAVIOR_READER_PIN)
        self.assertEqual(carrier.identity((ROOT / carrier.BEHAVIOR_FIXTURE).read_bytes()), carrier.BEHAVIOR_FIXTURE_PIN)

    def test_bare_original_classes_keep_all_six_ids_and_actual_current_entry(self):
        from tests import hia_behavior_original_preparation as preparation
        from tests import test_hia_service_verification_imports as imports
        from tests import test_hia_service_verification_native as verification
        self.assertIs(preparation._run.__globals__['original_view'], carrier.original_view)
        for case, expected in ((imports.ServiceVerificationImportSourceTests, gate.IDS),
                               (verification.ServiceVerificationSourceTests, gate.VERIFICATION_IDS)):
            names = unittest.defaultTestLoader.getTestCaseNames(case)
            self.assertEqual(tuple(case(name).id() for name in names), expected)
            for name, identifier in zip(names, expected):
                self.assertEqual(getattr(case, name).__defaults__, (identifier,))
        preparation._same_preparation()

    def test_actual_entry_holds_all_current_sources_and_complete_original_view(self):
        root = self.stage()
        with carrier.original_view(root, self.output() / 'source') as (source, report, admitted):
            self.assertEqual(report['scope'], carrier.SCOPE)
            self.assertFalse(report['current_graph_qualified'])
            self.assertFalse(report['whole_native_stack_qualified'])
            self.assertEqual(gate._pin((source / gate.TEST_SOURCE).read_bytes()), gate.TEST_PIN)
            self.assertEqual(gate._pin((source / gate.VERIFICATION_SOURCE).read_bytes()), gate.VERIFICATION_PIN)
            self.assertEqual(admitted['captures'][carrier.PREPARATION][0], (root / carrier.PREPARATION).read_bytes())
            proof = report['physical_predecessor_preparation']['preparation_source_history']
            self.assertEqual(proof['actual_source'], carrier.PREPARATION_CURRENT)
            self.assertEqual(proof['prepared_source'], carrier.PREPARATION_PRIOR)
            self.assertEqual(set(report['physical_current_before']), set(admitted['captures']))
            self.assertEqual(len(admitted['entries']), 12)
            report['original_method_id'] = gate.IDS[0]
        self.assertTrue(report['physical_and_projected_unchanged'])
        self.assertEqual(report['physical_current_before'], report['physical_current_after'])

    def test_unknown_partial_and_missing_physical_preparation_are_refused(self):
        root = self.stage()
        path = root / carrier.PREPARATION
        original = path.read_bytes()
        for action in ('unknown', 'truncated', 'missing'):
            try:
                if action == 'missing':
                    path.unlink()
                else:
                    path.write_bytes(original + b'\n' if action == 'unknown' else original[:-1])
                with self.subTest(action=action), self.assertRaises((ValueError, FileNotFoundError)):
                    with carrier.original_view(root, self.output() / 'source'):
                        self.fail('unreviewed complete source reached execution')
            finally:
                path.write_bytes(original)
                path.chmod(0o644)
        with self.assertRaises(ValueError):
            with carrier.original_view(root, root / 'inside-source'):
                self.fail('source root accepted an output')
        existing = self.output()
        with self.assertRaises(ValueError):
            with carrier.original_view(root, existing):
                self.fail('existing output accepted')

    def test_every_early_authority_and_successor_has_real_terminal_byte_and_mode_checks(self):
        root = self.stage()
        names = (carrier.PREPARATION, carrier.SOURCE, carrier.RUNTIME, carrier.SELF,
                 carrier.FIXTURE, carrier.BEHAVIOR_READER, carrier.BEHAVIOR_FIXTURE)
        for name in names:
            path = root / name
            raw, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
            for action in ('bytes', 'mode'):
                try:
                    with self.subTest(name=name, action=action), self.assertRaises(ValueError):
                        with carrier.original_view(root, self.output() / 'source'):
                            if action == 'bytes':
                                path.write_bytes(raw + b'\n')
                            else:
                                path.chmod(mode ^ 0o100)
                finally:
                    path.write_bytes(raw)
                    path.chmod(mode)

    def test_complete_projected_view_and_report_cannot_change_at_last_observation(self):
        root = self.stage()
        for action in ('bytes', 'mode', 'missing', 'extra', 'directory', 'symlink', 'hardlink', 'scope', 'capture'):
            with self.subTest(action=action), self.assertRaises((ValueError, FileNotFoundError)):
                with carrier.original_view(root, self.output() / 'source') as (source, report, history):
                    path = source / gate.TEST_SOURCE
                    if action == 'bytes':
                        path.write_bytes(path.read_bytes() + b'\n')
                    elif action == 'mode':
                        path.chmod(stat.S_IMODE(path.stat().st_mode) ^ 0o100)
                    elif action == 'missing':
                        path.unlink()
                    elif action == 'extra':
                        (source / 'extra.py').write_bytes(b'# unexpected\n')
                    elif action == 'directory':
                        (source / 'extra-directory').mkdir()
                    elif action == 'symlink':
                        other = source.parent / 'renamed.py'
                        path.rename(other)
                        path.symlink_to(other)
                    elif action == 'hardlink':
                        os.link(path, source.parent / 'linked.py')
                    elif action == 'scope':
                        report['current_graph_qualified'] = True
                    else:
                        history['captures'].pop(carrier.PREPARATION)

    def test_last_take_callback_cannot_change_an_already_read_physical_source(self):
        root = self.stage()
        path = root / carrier.PREPARATION
        raw = path.read_bytes()
        enabled, changed, last = [], [], []
        def take(selected):
            value = selected.read_bytes()
            if enabled and not changed and selected.relative_to(root).as_posix() == last[0]:
                changed.append(True)
                path.write_bytes(raw + b'\n# changed by final callback\n')
            return value
        try:
            with self.assertRaises(ValueError):
                with carrier.original_view(root, self.output() / 'source', take=take) as (_, _, history):
                    last.append(next(reversed(history['captures'])))
                    self.assertNotEqual(last[0], carrier.PREPARATION)
                    enabled.append(True)
            self.assertEqual(changed, [True])
        finally:
            path.write_bytes(raw)

    def test_complete_old_v7_group_retains_its_original_reader_without_carrier(self):
        root = self.stage()
        relation = json.loads((root / carrier.FIXTURE).read_bytes())
        path = root / carrier.SOURCE
        path.write_bytes(carrier._record(path.read_bytes(), relation['record']))
        for name, inverse in ((carrier.RUNTIME, carrier.runtime_predecessor),
                              (carrier.PREPARATION, carrier.preparation_predecessor)):
            path = root / name
            path.write_bytes(inverse(path.read_bytes()))
        (root / carrier.SELF).unlink()
        (root / carrier.FIXTURE).unlink()
        with behavior.original_view(root, self.output() / 'source') as (source, report, history):
            self.assertFalse(report['current_graph_qualified'])
            self.assertEqual(gate._pin((source / gate.TEST_SOURCE).read_bytes()), gate.TEST_PIN)
            self.assertNotIn(carrier.SELF, history['captures'])
            self.assertNotIn(carrier.FIXTURE, history['captures'])
            self.assertEqual(len(history['entries']), 12)
        self.assertTrue(report['physical_and_projected_unchanged'])


from tests.hia_behavior_discovery_control_entry import bind_fixed_controls
bind_fixed_controls(globals(), 'BehaviorOriginalEntryTests')

if __name__ == '__main__':
    unittest.main()
