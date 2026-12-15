"""The private LZ query successor retains its complete cab8 predecessor."""
import ast
from hashlib import sha256
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_cold_qualification_driver as driver
from tools.hia_cold_codec_loops import specialize


def functions(source):
    return {node.name: node for node in ast.parse(source).body}


class ColdLzDictionaryTests(unittest.TestCase):
    def test_complete_cab8_author_and_hia_remain_reproducible(self):
        source = driver.policy_source(codec_lz_dictionary=False)
        self.assertEqual(sha256(source.encode()).hexdigest(),
                         '5c59be7453d24336ea3371ce649cb65b7dfb40c0764387d1ee87b0bded632742')
        raw = render_assembly(driver.document(source, 'cold_qualification_driver')).encode()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (375256, '71db6fd39caa755b6fa1e918e6dd2cd85a5ea533d3b7bfec497c913b143af5aa'))

    def test_only_pack_lz_changes_and_its_remaining_ast_is_exact(self):
        before = functions(driver.policy_source(codec_lz_dictionary=False))
        after = functions(driver.policy_source(codec_lz_dictionary=True, small_records=False))
        self.assertEqual(before.keys(), after.keys())
        self.assertEqual({name for name in before
                          if ast.dump(before[name]) != ast.dump(after[name])}, {'pack_lz'})
        old_loop = before['pack_lz'].body[4]
        new_loop = after['pack_lz'].body[4]
        self.assertEqual(ast.dump(old_loop.test), ast.dump(new_loop.test))
        # The original dictionary stores, match loop, tokens, checks and tails
        # are complete unchanged ASTs after the three query statements.
        self.assertEqual([ast.dump(node) for node in old_loop.body[4:]],
                         [ast.dump(node) for node in new_loop.body[5:]])
        self.assertEqual([ast.dump(node) for node in before['pack_lz'].body[5:]],
                         [ast.dump(node) for node in after['pack_lz'].body[5:]])

    def test_all_linear_hash_basis_bits_and_all_dictionary_slots(self):
        # Both maps are XOR-linear. Equality for every basis vector proves
        # equality for every u64, in addition to checking all low slot values.
        for value in [0, (1 << 64) - 1, *(1 << bit for bit in range(64)), *range(8192)]:
            original = (value ^ value >> 13 ^ value >> 26 ^ value >> 39 ^ value >> 52)
            fold = value ^ value >> 26
            current = fold ^ fold >> 13 ^ value >> 52
            self.assertEqual(original, current)
        for slot in range(8192):
            at = 3276800 + slot * 2
            self.assertLessEqual(at + 8, 4194304)
        self.assertGreater(3276800 + 8191 * 2 + 8, 3293184)

    def test_historical_profiles_do_not_implicitly_change(self):
        for profile in (dict(digest_memo=False), dict(codec_word_reductions=False)):
            self.assertEqual(driver.policy_source(**profile),
                             driver.policy_source(**profile, codec_lz_dictionary=False))

    def test_only_the_original_admitted_packing_domain_can_select_queries(self):
        for value in (0, 1, '', 'true', [], {}):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    driver.policy_source(codec_lz_dictionary=value)
                with self.assertRaises(ValueError):
                    specialize('', packing=True, lz_dictionary=value)
        with self.assertRaises(ValueError):
            specialize('', packing=False, lz_dictionary=True)
        with patch.object(driver, 'SOURCE', driver.SOURCE.replace(
                'length(w) != 4194304', 'length(w) != 3293184', 1)):
            with self.assertRaises(ValueError):
                driver.policy_source(digest_memo=False, codec_lz_dictionary=True)
        with patch.object(driver, 'CODEC', driver.CODEC.replace(
                '3276800 + slot * 2', '3276801 + slot * 2', 1)):
            with self.assertRaises(ValueError):
                driver.policy_source(codec_lz_dictionary=True)


if __name__ == '__main__':
    unittest.main()
