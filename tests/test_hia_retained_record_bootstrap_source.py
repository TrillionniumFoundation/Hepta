"""Reject partial or relabelled evidence for the unchanged six record controls."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import qualify_hia_retained_record_bootstrap_source as gate


class RetainedRecordBootstrapSourceTests(unittest.TestCase):
    def originals(self):
        return ((gate.ROOT / gate.ORIGINAL).read_bytes(),
                (gate.ROOT / gate.ORIGINAL_TEST).read_bytes())

    def test_complete_old_reader_and_all_six_methods_remain_exact(self):
        reader, tests = self.originals()
        self.assertEqual(gate.pin(reader), gate.ORIGINAL_PIN)
        self.assertEqual(gate.pin(tests), gate.ORIGINAL_TEST_PIN)
        identities = gate.original_ids(reader, tests)
        self.assertEqual(len(identities), 6)
        self.assertEqual(len(set(identities)), 6)
        self.assertTrue(all(name.startswith('tests.test_hia_verified_record_bootstrap_source.'
                                           'VerifiedRecordBootstrapSourceTests.')
                            for name in identities))
        for original, other, first in ((reader, tests, True), (tests, reader, False)):
            for changed in (original[:-1], original + b'\n', bytearray(original)):
                with self.subTest(first=first, replacement_type=type(changed).__name__,
                                  length=len(changed)):
                    args = (changed, other) if first else (other, changed)
                    with self.assertRaises(ValueError):
                        gate.original_ids(*args)
        self.assertTrue(all(value is False for value in gate.QUALIFICATION.values()))

    def test_current_or_unknown_profile_cannot_select_the_historical_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'uncreated-output'
            for profile in (None, '', gate.CURRENT_PROFILE, 'retained-main-dafd-source29.v1'):
                with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, 'explicit retained'):
                    gate.run(profile, output)
                self.assertFalse(output.exists())
        for record in ({}, {'head': gate.HISTORICAL_HEAD, 'tree': '0' * 40,
                            'commit_base64': '', 'entries': {}}):
            with self.assertRaisesRegex(ValueError, 'exact complete 36e Git domain'):
                gate.checked_historical_index(record)

    def test_complete_materializer_program_and_qualification_declarations_are_bound(self):
        held = gate.physical.custody.Capture(gate.ROOT)
        gate.checked_readers(held)
        with patch.object(gate.physical, 'CHILD', gate.physical.CHILD + '\npass\n'):
            with self.assertRaisesRegex(ValueError, 'isolated source child program differs'):
                gate.checked_readers(held)
        changed = {**gate.QUALIFICATION, 'whole_cold_qualified': True}
        with patch.object(gate, 'QUALIFICATION', changed):
            with self.assertRaisesRegex(ValueError, 'literal declaration differs: QUALIFICATION'):
                gate.checked_readers(held)
        gate.checked_readers(held)
        held.verify()

    def test_partial_relabelled_or_transformed_old_receipts_cannot_pass(self):
        identities = gate.original_ids(*self.originals())
        record = {'schema': gate.SCHEMA + '.controls', 'source_profile': gate.SOURCE_PROFILE,
                  'planned_ids': identities, 'executed_ids': identities, 'completed_ids': identities,
                  'tests_run': 6, 'method_relation': None,
                  'project_imports': {
                      gate.ORIGINAL[:-3].replace('/', '.'): {'path': gate.ORIGINAL, **gate.ORIGINAL_PIN},
                      gate.ORIGINAL_TEST[:-3].replace('/', '.'):
                          {'path': gate.ORIGINAL_TEST, **gate.ORIGINAL_TEST_PIN}},
                  'python_version': sys.version, 'python_executable': sys.executable,
                  'errors': [], 'failures': [], 'skipped': [], 'expected_failures': [],
                  'unexpected_successes': []}
        self.assertTrue(gate.checked_result(record, identities, 0))
        cases = []
        changed = deepcopy(record)
        changed['completed_ids'] = identities[:-1]
        cases.append(changed)
        changed = deepcopy(record)
        changed['planned_ids'] = identities[:-1] + [identities[0]]
        cases.append(changed)
        changed = deepcopy(record)
        changed['project_imports'][gate.ORIGINAL[:-3].replace('/', '.')]['path'] = 'another/bootstrap.py'
        cases.append(changed)
        changed = deepcopy(record)
        changed['method_relation'] = {'transformed': True}
        cases.append(changed)
        for field in ('skipped', 'errors'):
            changed = deepcopy(record)
            changed[field] = [[identities[0], 'not a complete clean execution']]
            cases.append(changed)
        changed = deepcopy(record)
        changed['source_profile'] = gate.CURRENT_PROFILE
        cases.append(changed)
        changed = deepcopy(record)
        changed['whole_cold_qualified'] = True
        cases.append(changed)
        for number, changed in enumerate(cases):
            with self.subTest(case=number), self.assertRaises(ValueError):
                gate.checked_result(changed, identities, 0)


if __name__ == '__main__':
    unittest.main()
