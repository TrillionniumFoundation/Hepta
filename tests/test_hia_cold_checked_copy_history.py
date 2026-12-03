"""Pinned historical frame views never replace the current physical driver."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_cold_document import bulk_word_document
from tools.generate_hia_cold_qualification_driver import policy_source
from tools.hia_cold_codec_loops import original_checked_driver_source
from tools.hia_cold_driver_frame import guarded_driver_frame


ROOT = Path(__file__).resolve().parents[1]


class ColdCheckedCopyHistoryTests(unittest.TestCase):
    def test_both_complete_historical_endpoints_and_frame_hash_remain_exact(self):
        for word, expected in (
                (False, '8c6089f65e036dd09c71054bf291e948ec0e76ff9f2efe197763e5ba92f63aed'),
                (True, '9f24a9b96115a6ce59d13a0c58878fd948b7972b501d58bc1004497f8649d593')):
            with self.subTest(word=word):
                previous = original_checked_driver_source(policy_source(word=word, digest_memo=False))
                self.assertEqual(sha256(previous.encode()).hexdigest(), expected)
                if word:
                    tree = ast.parse(previous)
                    call = next(node for node in tree.body if node.name == 'call')
                    call.body = call.body[1:]
                    original = ast.unparse(tree) + '\n'
                    self.assertEqual(sha256(original.encode()).hexdigest(),
                                     '5566029a44371bc4260d8fbe370eae41905e227bf150c47bfb48547c987efaf2')
                    self.assertEqual(guarded_driver_frame(original), previous)

    def test_only_the_two_declared_decoder_branches_are_inverted(self):
        for word in (False, True):
            current = policy_source(word=word, digest_memo=False)
            previous = original_checked_driver_source(current)
            now = {node.name: node for node in ast.parse(current).body}
            old = {node.name: node for node in ast.parse(previous).body}
            self.assertEqual(set(now), set(old))
            self.assertEqual([name for name in now if ast.dump(now[name]) != ast.dump(old[name])],
                             ['unpack_chunk'])

    def test_changed_guards_helpers_whitespace_and_copy_branches_are_refused(self):
        current = policy_source(digest_memo=False)
        mutations = (
            current + '\n', current.replace('\n', '\r\n'),
            current.replace('length(w) != 4194304', 'length(w) != 4194303', 1),
            current.replace('amount <= distance', 'amount < distance', 1),
            current.replace('amount < 8', 'amount <= 8', 1),
            current.replace('word_load(w, pos) & mask', 'word_load(w, pos) | mask', 1),
            current.replace('word_store(o, 8, a)', 'word_store(o, 8, b)', 1),
            current.replace('put(o, 8, a)', 'put(o, 8, b)', 1),
        )
        for changed in mutations:
            with self.subTest(digest=sha256(changed.encode()).hexdigest()):
                self.assertNotEqual(changed, current)
                with self.assertRaises(ValueError):
                    original_checked_driver_source(changed)

    def test_previous_and_memo_sources_cannot_be_relabelled_as_current_inputs(self):
        for word in (False, True):
            previous = original_checked_driver_source(policy_source(word=word, digest_memo=False))
            for source in (previous, policy_source(word=word)):
                with self.subTest(word=word, digest=sha256(source.encode()).hexdigest()):
                    with self.assertRaises(ValueError):
                        original_checked_driver_source(source)

    def test_historical_test_view_keeps_default_current_source_and_physical_bytes(self):
        from tests.test_hia_cold_driver_frame import policy_source as frame_view
        for word in (False, True):
            self.assertEqual(frame_view(word=word), policy_source(word=word))
            self.assertEqual(frame_view(word=word, digest_memo=False),
                             original_checked_driver_source(policy_source(word=word, digest_memo=False)))
        actual = render_assembly(bulk_word_document(frame_view(), 'cold_qualification_driver')).encode()
        self.assertEqual(actual, (ROOT / 'examples/hia_bootstrap/cold_qualification_driver.hepta').read_bytes())

    def test_native_frame_pair_retains_original_assembly_and_complete_current_driver(self):
        from tools.qualify_hia_cold_driver_frame import sources, ORIGINAL_ASSEMBLY_SHA256
        pair = sources()
        self.assertEqual(set(pair), {'old', 'new'})
        self.assertEqual(pair['new'], policy_source())
        original = render_assembly(bulk_word_document(pair['old'], 'cold_qualification_driver')).encode()
        self.assertEqual(sha256(original).hexdigest(), ORIGINAL_ASSEMBLY_SHA256)
        actual = render_assembly(bulk_word_document(pair['new'], 'cold_qualification_driver')).encode()
        self.assertEqual(actual, (ROOT / 'examples/hia_bootstrap/cold_qualification_driver.hepta').read_bytes())


if __name__ == '__main__':
    unittest.main()
