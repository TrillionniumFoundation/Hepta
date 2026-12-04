"""Keep native codec branch reduction separate from its frozen complete author."""
import ast
from hashlib import sha256
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_cold_qualification_driver as driver
from tools.hia_cold_codec_loops import specialize


def functions(source):
    return {node.name: node for node in ast.parse(source).body}


class ColdCodecWordReductionTests(unittest.TestCase):
    def test_explicit_parent_retains_all_current_source_bytes(self):
        source = driver.policy_source(codec_word_reductions=False)
        raw = render_assembly(driver.document(source, 'cold_qualification_driver')).encode()
        self.assertEqual(sha256(raw).hexdigest(),
                         '7983aa43b9aa1d773530de67d0456eea167a79defa00155fa6d611a254c0c684')

    def test_only_two_private_scans_change(self):
        before = functions(driver.policy_source(codec_word_reductions=False))
        after = functions(driver.policy_source(codec_word_reductions=True, codec_lz_dictionary=False))
        self.assertEqual(set(before), set(after))
        changed = {name for name in before if ast.dump(before[name]) != ast.dump(after[name])}
        self.assertEqual(changed, {'pack_chunk_rle', 'chunk_equal'})
        # Admission and the original tails remain independently executable.
        self.assertEqual(ast.dump(before['pack_chunk_rle'].body[0]),
                         ast.dump(after['pack_chunk_rle'].body[0]))
        self.assertEqual([ast.dump(node) for node in before['chunk_equal'].body[2:]],
                         [ast.dump(node) for node in after['chunk_equal'].body[2:]])

    def test_retained_historical_views_do_not_inherit_new_layer(self):
        self.assertEqual(driver.policy_source(digest_memo=False),
                         driver.policy_source(digest_memo=False, codec_word_reductions=False))

    def test_decoder_and_implicit_truthy_selectors_cannot_opt_in(self):
        for value in (0, 1, '', 'true', [], {}):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    driver.policy_source(codec_word_reductions=value)
                with self.assertRaises(ValueError):
                    specialize('', packing=True, word_reductions=value)
        with self.assertRaises(ValueError):
            specialize('', packing=False, word_reductions=True)


if __name__ == '__main__':
    unittest.main()
