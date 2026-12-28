"""Offline tests only. The mutated records are text and are never executed."""
import sys
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (HERE/'trace.txt').read_bytes()
        cls.pins = check.catalog()[1]

    def test_complete(self):
        steps, failures = check.verify_trace(self.raw, self.pins)
        self.assertEqual(steps, [71, 99, 127])
        self.assertEqual(sum(failures.values()), 82)

    def reject(self, old, new):
        changed = self.raw.replace(old, new, 1)
        self.assertNotEqual(self.raw, changed)
        with self.assertRaises(ValueError):
            check.verify_trace(changed, self.pins)

    def test_remove_final_authorization(self):
        self.reject(b'070 archive6 packet6 ', b'070 station0 packet6 ')

    def test_remove_legacy_authorization(self):
        self.reject(b'066 archive6 dual_packet ', b'066 archive5_direct dual_packet ')

    def test_stale_sixth_stage(self):
        self.reject(b'077 program6 finish6 ', b'077 dual_backend finish6 ')

    def test_substitute_packer_issuer(self):
        self.reject(b' program6 pack6_direct ', b' finish6 pack6_direct ')

    def test_substitute_archive(self):
        self.reject(b' program6 archive5_direct ', b' finish6 archive5_direct ')

    def test_data_not_executable(self):
        self.reject(b' finish6 pack5_direct ', b' pack5_ordinary pack5_direct ')

    def test_unapproved_data(self):
        self.reject(b' none 2 0 ', b' none 2 1 ')

    def test_drop_completion(self):
        with self.assertRaises(ValueError):
            check.verify_trace(self.raw.rsplit(b'\n', 2)[0]+b'\n', self.pins)


if __name__ == '__main__':
    unittest.main()
