"""Controls for the explicit, complete historical registration execution gate."""
from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
import unittest

from tests import test_hia_native_continuation_registration as gate


class RetainedRegistrationGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = (gate.ROOT / gate.ORIGINAL).read_bytes()
        cls.ids = gate.original_ids(cls.original)
        cls.git_record = gate.historical_index()

    def record(self):
        return {'schema': gate.SCHEMA + '.controls',
                'historical_source': {'head': gate.HISTORICAL_HEAD, 'tree': gate.HISTORICAL_TREE},
                'original_file': gate.ORIGINAL,
                'original_pin': {'bytes': gate.PIN[0], 'sha256': gate.PIN[1]},
                'original_expected_native_count': 1890, 'original_assertions_rewritten': False,
                'planned_ids': list(self.ids), 'executed_ids': list(self.ids),
                'completed_ids': list(self.ids), 'tests_run': 6,
                'errors': [], 'failures': [], 'skipped': [],
                'expected_failures': [], 'unexpected_successes': []}

    def test_complete_original_six_source_ids_and_1890_input_are_unchanged(self):
        entries = gate.checked_historical_index(self.git_record)
        raw = gate.git('cat-file', 'blob', entries[gate.ORIGINAL]['blob'])
        self.assertEqual(raw, self.original)
        self.assertEqual(len(self.ids), 6)
        self.assertIn(b'self.assertEqual(len(domain.native), 1890)', raw)
        for altered in (raw[:-1], raw + b'\n', raw.replace(b'1890', b'1935')):
            with self.assertRaises(ValueError):
                gate.original_ids(altered)

    def test_true_v2_creation_tree_is_complete_and_separate_from_stage46(self):
        entries = gate.checked_historical_index(self.git_record)
        self.assertEqual(len(entries), 11008)
        self.assertEqual({row['mode'] for row in entries.values()}, {'100644', '100755'})
        fixture = 'tests/fixtures/hia_current_encoder_caller_v2.json'
        value = json.loads(gate.git('cat-file', 'blob', entries[fixture]['blob']))
        self.assertEqual(value['source_profile'], 'scalar-leaf1890')
        self.assertEqual(value['schema'], 'hepta.hia.current-encoder-caller.v2')
        for name, field, count in ((gate.source.AUTHORITY, 'paths', 1890),
                                   (gate.source.COLD, 'files', 1889)):
            actual = json.loads(gate.git('cat-file', 'blob', entries[name]['blob']))
            self.assertEqual(len(actual[field]), count)
        self.assertNotIn(gate.SELF, entries)
        self.assertNotIn('tools/hia_current_encoder_caller_v3.py', entries)

    def test_complete_original_183_plan_and_current_registration_remain_separate(self):
        original_plan = json.loads((gate.ROOT / 'tests/fixtures/hia_current_encoder_caller_v1.json').read_bytes())
        self.assertEqual(len(original_plan['test_ids']), 183)
        self.assertTrue(set(self.ids).isdisjoint(original_plan['test_ids']))
        self.assertEqual(gate.CURRENT_REGISTRATION_CONTROLS, 'tests.test_hia_current_encoder_caller_v3')
        self.assertFalse(any(gate.QUALIFICATION.values()))

    def test_unknown_commit_missing_path_and_changed_git_mode_are_refused(self):
        for fault in ('head', 'tree', 'commit', 'missing', 'mode', 'blob'):
            altered = deepcopy(self.git_record)
            if fault in ('head', 'tree'):
                altered[fault] = '0' * 40
            elif fault == 'commit':
                altered['commit_base64'] = ''
            elif fault == 'missing':
                del altered['entries'][gate.ORIGINAL]
            else:
                altered['entries'][gate.ORIGINAL]['mode' if fault == 'mode' else 'blob'] = (
                    '100755' if fault == 'mode' else '0' * 40)
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                gate.checked_historical_index(altered)

    def test_mutated_or_replaced_historical_selection_is_refused(self):
        selected = gate.HistoricalSources()
        original = selected.entries
        selected.entries = deepcopy(original)
        with self.assertRaises(ValueError):
            selected.verify()
        selected.entries = original
        selected.record['entries'][gate.ORIGINAL]['mode'] = '100755'
        with self.assertRaises(ValueError):
            selected.verify()

    def test_incomplete_reordered_relabelled_and_successful_exit_lies_are_refused(self):
        baseline = self.record()
        self.assertTrue(gate.checked_result(baseline, self.ids, 0))
        for field in ('planned_ids', 'executed_ids', 'completed_ids'):
            for selected in (self.ids[:-1], self.ids[::-1], self.ids + self.ids[:1]):
                altered = deepcopy(baseline)
                altered[field] = selected
                with self.subTest(field=field, ids=selected), self.assertRaises(ValueError):
                    gate.checked_result(altered, self.ids, 0)
        for field, value in (('original_expected_native_count', 1935), ('tests_run', 5),
                             ('original_assertions_rewritten', True), ('original_file', gate.SELF)):
            altered = deepcopy(baseline)
            altered[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.checked_result(altered, self.ids, 0)
        with self.assertRaises(ValueError):
            gate.checked_result(baseline, self.ids, 1)

    def test_failure_skip_expected_failure_and_unexpected_success_never_pass(self):
        for field in ('errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes'):
            record = self.record()
            record[field] = [[self.ids[0], 'retained control failed']]
            with self.subTest(field=field):
                self.assertFalse(gate.checked_result(record, self.ids, 1))
                with self.assertRaises(ValueError):
                    gate.checked_result(record, self.ids, 0)

    def test_physical_complete_bytes_mode_and_membership_are_bound(self):
        raw = b'complete retained source\n'
        name = 'tests/retained.py'
        entries = {name: {'mode': '100644', 'kind': 'blob',
                          'blob': gate.source.lineage.git_hash('blob', raw)}}
        for fault in ('bytes', 'mode', 'extra-file', 'extra-directory', 'same-bytes-replacement'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                path = root / name
                path.parent.mkdir()
                path.write_bytes(raw)
                path.chmod(0o644)
                captured = gate.capture_materialized(root, entries)
                gate.verify_materialized(root, entries, captured)
                if fault == 'bytes':
                    path.write_bytes(raw + b'changed\n')
                elif fault == 'mode':
                    path.chmod(0o755)
                elif fault == 'extra-file':
                    (root / 'unreviewed.py').write_bytes(b'')
                elif fault == 'extra-directory':
                    (root / 'unreviewed').mkdir()
                else:
                    replacement = root / 'replacement'
                    replacement.write_bytes(raw)
                    replacement.chmod(0o644)
                    os.replace(replacement, path)
                with self.assertRaises(ValueError):
                    gate.verify_materialized(root, entries, captured)

    def test_initial_materialization_rejects_wrong_git_bytes_mode_or_redirect(self):
        raw = b'retained\n'
        name = 'retained.py'
        entries = {name: {'mode': '100644', 'kind': 'blob',
                          'blob': gate.source.lineage.git_hash('blob', raw)}}
        for fault in ('bytes', 'mode', 'redirect'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                path = root / name
                if fault == 'redirect':
                    path.symlink_to('/dev/null')
                else:
                    path.write_bytes(raw + (b'x' if fault == 'bytes' else b''))
                    path.chmod(0o755 if fault == 'mode' else 0o644)
                with self.assertRaises((ValueError, OSError)):
                    gate.capture_materialized(root, entries)


if __name__ == '__main__':
    unittest.main()
