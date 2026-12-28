"""Corrupt the evidence in memory without running HIA executables."""
from pathlib import Path
import json
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import APPROVAL, catalog, report, verify_audit, verify_trace


class Handoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trace = (HERE/'trace.txt').read_text().splitlines()
        _, cls.pins = catalog()

    def mutate(self, row, field, value):
        records = self.trace.copy()
        parts = records[row-1].split()
        self.assertNotEqual(parts[field], value)
        parts[field] = value
        records[row-1] = ' '.join(parts)
        with self.assertRaises(ValueError):
            verify_trace(('\n'.join(records)+'\n').encode(), self.pins)

    def test_intact(self):
        self.assertEqual(report()['compiler_steps'], [81, 118, 155])

    def test_no_source_execution(self):
        self.mutate(82, 1, 'jobs_src')

    def test_no_unissued(self):
        self.mutate(4, 1, 'program7')

    def test_external_codegen(self):
        for index in (83, 87, 90, 91, 92, 99, 100, 101, 104, 120, 124, 127, 128, 129, 141):
            with self.subTest(index=index):
                self.mutate(index, 1, 'dual_backend')

    def test_stale_predecessor(self):
        self.mutate(91, 1, 'program6')

    def test_stale_source(self):
        self.mutate(92, 6, self.pins['archive6_src'][0])

    def test_missing_guard(self):
        for row in (80, 117, 154):
            with self.subTest(row=row):
                self.mutate(row, 1, 'archive6')

    def test_whole_packet_is_not_assembly(self):
        self.mutate(116, 6, APPROVAL)

    def test_old_packet(self):
        self.mutate(155, 6, self.pins['packet6'][0])

    def test_cross_layout(self):
        self.mutate(115, 6, '878c4349e204d185208c8157ec715bbf9f4c4b86fbd5c56bcc8fc3c9f80865f0')

    def test_unverified_helper(self):
        self.mutate(103, 1, 'station6')

    def test_wrong_executable(self):
        self.mutate(90, 5, self.pins['station0'][0])

    def test_refusal_with_output(self):
        self.mutate(158, 4, '1')

    def test_fake_graph_variants(self):
        audit = json.loads((HERE/'audit.json').read_bytes())
        audit['variants'][3] = audit['variants'][1]
        with self.assertRaises(ValueError):
            verify_audit(audit, self.pins)

    def test_no_variant_launch(self):
        audit = json.loads((HERE/'audit.json').read_bytes())
        audit['variant_elf_run'] = True
        with self.assertRaises(ValueError):
            verify_audit(audit, self.pins)

    def test_authority_mismatch(self):
        audit = json.loads((HERE/'audit.json').read_bytes())
        audit['approver'] = audit['direct']['archive6']
        with self.assertRaises(ValueError):
            verify_audit(audit, self.pins)


if __name__ == '__main__':
    unittest.main()
