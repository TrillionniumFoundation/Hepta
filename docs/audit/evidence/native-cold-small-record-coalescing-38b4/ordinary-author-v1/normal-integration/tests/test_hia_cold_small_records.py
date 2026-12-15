"""Ordinary-author selection and complete historical source preservation."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest

from tools import generate_hia_cold_qualification_driver as driver
from tools.hia_cold_small_record_coalescing import original_source


class ColdSmallRecordAuthorTests(unittest.TestCase):
    def test_default_author_selects_exact_reviewed_hia_and_complete_inverse(self):
        current = driver.policy_source()
        original = driver.policy_source(small_records=False)
        self.assertEqual(original_source(current), original)
        self.assertEqual(sha256(original.encode()).hexdigest(),
                         '4eb9f00861ee686976fbf2d675e1734d8e994a0e2f874b26789076c7cb78abda')
        old = {n.name: ast.get_source_segment(original, n) for n in ast.parse(original).body}
        new = {n.name: ast.get_source_segment(current, n) for n in ast.parse(current).body}
        self.assertEqual(old.keys(), new.keys())
        self.assertEqual([name for name in old if old[name] != new[name]], ['journal'])
        raw = driver.render_assembly(driver.document(current, 'cold_qualification_driver')).encode()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (375927, '7690ea7a89bb9fc1137b1dfe6ca00e201499df922c4c120849ce93aa82d45ff8'))
        self.assertEqual(raw, (driver.ROOT / 'examples/hia_bootstrap/cold_qualification_driver.hepta').read_bytes())
        original_hia = driver.render_assembly(driver.document(original, 'cold_qualification_driver')).encode()
        self.assertEqual((len(original_hia), sha256(original_hia).hexdigest()),
                         (375043, 'd15aa49f56370ca3504f09ee880807856564853f193cb5a87d1d557a90df42fe'))

    def test_earlier_author_profiles_are_retained_without_coalescing(self):
        for option in ('word', 'digest_memo', 'raw_index_bypass',
                       'codec_word_reductions', 'codec_lz_dictionary'):
            with self.subTest(disabled=option):
                profile = {option: False}
                self.assertEqual(driver.policy_source(**profile),
                                 driver.policy_source(**profile, small_records=False))
                with self.assertRaises(ValueError):
                    driver.policy_source(**profile, small_records=True)

    def test_new_option_is_boolean_and_explicit_true_matches_default(self):
        self.assertEqual(driver.policy_source(small_records=True), driver.policy_source())
        for value in (0, 1, '', 'true', [], {}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                driver.policy_source(small_records=value)


if __name__ == '__main__':
    unittest.main()
