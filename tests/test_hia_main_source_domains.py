"""Admission controls for complete main source domains and their refusal boundary."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from tools import qualify_hia_main_source_domains as gate
from tests import test_hia_current_arm64_target_dispatch as current

ROOT = Path(__file__).resolve().parents[1]


class MainSourceDomainAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.sources = {name: (ROOT / name).read_bytes() for name in gate.TEST_FILES}
        self.source_ids, self.native_ids = gate.original_plan(self.sources)

    def test_complete_original_plans_keep_all_source_and_native_methods_distinct(self):
        self.assertEqual(len(self.source_ids), 29)
        self.assertEqual(len(self.native_ids), 9)
        self.assertFalse(set(self.source_ids).intersection(self.native_ids))
        self.assertEqual(sum(name.startswith('tests.test_hia_arm64_scalar.')
                             for name in self.source_ids), 15)
        self.assertEqual(sum('.MutableBorrowedSourceTests.' in name for name in self.source_ids), 7)
        self.assertEqual(sum('.BorrowedCfgSourceTests.' in name for name in self.source_ids), 7)
        self.assertEqual(len(gate.current_plan(self.source_ids)), 15)
        self.assertFalse(any(gate.QUALIFICATION.values()))

    def test_original_plan_rejects_missing_modules_or_changed_complete_file_bytes(self):
        for name, raw in self.sources.items():
            for changed in (raw[:-1], raw + b'\n', bytearray(raw)):
                with self.subTest(path=name, size=len(changed)):
                    selected = dict(self.sources)
                    selected[name] = changed
                    with self.assertRaises(ValueError):
                        gate.original_plan(selected)
        selected = dict(self.sources)
        del selected['tests/test_hia_arm64_scalar.py']
        with self.assertRaises(ValueError):
            gate.original_plan(selected)

    def test_current_counterpart_preserves_fourteen_objects_and_exact_whole_method_inverse(self):
        proof = current.verify_sources()
        self.assertEqual(proof['profile'], gate.CURRENT_PROFILE)
        self.assertEqual(len(proof['unchanged_original_method_ids']), 14)
        self.assertTrue(proof['complete_ast_forward_and_inverse_verified'])
        self.assertFalse(proof['original_assertions_rewritten'])
        self.assertFalse(proof['native_execution_qualified'])
        self.assertFalse(proof['whole_native_delivery_qualified'])
        original = self.sources[current.ORIGINAL]
        raw = (ROOT / current.SELF).read_bytes()
        for before, after in (
            (b'self.assertEqual(native_exit.exception.code, 2)',
             b'self.assertEqual(native_exit.exception.code, 0)'),
            (b'self.assertFalse(destination.exists())', b'self.assertTrue(destination.exists())'),
        ):
            self.assertIn(before, raw)
            with self.subTest(change=before), self.assertRaises(ValueError):
                current.checked_method_relation(original, raw.replace(before, after))

    def test_partial_relabelled_or_wrong_owner_child_receipts_cannot_gain_pass(self):
        valid = {'schema': gate.SCHEMA + '.controls', 'source_profile': gate.RETAINED_PROFILE,
                 'planned_ids': self.source_ids, 'executed_ids': self.source_ids,
                 'completed_ids': self.source_ids, 'tests_run': 29, 'method_relation': None,
                 'project_imports': {name[:-3].replace('/', '.'): {'path': name, **expected}
                                     for name, expected in gate.TEST_FILES.items()},
                 'python_version': sys.version, 'python_executable': sys.executable,
                 'errors': [], 'failures': [], 'skipped': [],
                 'expected_failures': [], 'unexpected_successes': []}
        self.assertTrue(gate.checked_result(valid, gate.RETAINED_PROFILE, self.source_ids, 0))
        for fault in ('omitted', 'duplicate', 'reordered', 'wrong-owner', 'transformed-original',
                      'skipped', 'failed-but-exit-zero', 'wrong-domain'):
            changed = deepcopy(valid)
            if fault == 'omitted':
                changed['executed_ids'].pop()
            elif fault == 'duplicate':
                changed['planned_ids'][-1] = changed['planned_ids'][0]
            elif fault == 'reordered':
                changed['completed_ids'].reverse()
            elif fault == 'wrong-owner':
                next(iter(changed['project_imports'].values()))['path'] = 'tests/other.py'
            elif fault == 'transformed-original':
                changed['method_relation'] = {'original_assertions_rewritten': True}
            elif fault == 'skipped':
                changed['skipped'] = [[self.source_ids[0], 'unavailable']]
            elif fault == 'failed-but-exit-zero':
                changed['errors'] = [[self.source_ids[0], 'failed']]
            else:
                changed['source_profile'] = gate.CURRENT_PROFILE
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                gate.checked_result(changed, gate.RETAINED_PROFILE, self.source_ids, 0)


if __name__ == '__main__':
    unittest.main()
