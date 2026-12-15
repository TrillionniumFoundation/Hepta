"""Fixed-source get inlining; these controls grant no native qualification."""
import ast
import copy
from hashlib import sha256
import unittest
from unittest.mock import patch

from tools import generate_hia_cold_master_archive as archive
from tools.hia_cold_archive_get import CALL_SITES, SOURCE_BYTES, SOURCE_SHA256


class ArchiveGetSourceTests(unittest.TestCase):
    def test_original_profile_and_default_selection_are_explicit(self):
        before = archive.source(inline_get=False)
        self.assertEqual(len(before.encode()), SOURCE_BYTES)
        self.assertEqual(sha256(before.encode()).hexdigest(), SOURCE_SHA256)
        self.assertEqual(archive.source(), archive.source(inline_get=True))
        self.assertEqual(len(archive.source().encode()), SOURCE_BYTES + 6 * CALL_SITES)

    def test_only_303_callee_names_change_and_wrapper_is_retained(self):
        before = ast.parse(archive.source(inline_get=False))
        after = ast.parse(archive.source())
        expected = copy.deepcopy(before)
        calls = [n for n in ast.walk(expected) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name) and n.func.id == 'get']
        self.assertEqual(len(calls), CALL_SITES)
        for call in calls:
            call.func.id = 'word_load'
        self.assertEqual(ast.dump(expected), ast.dump(after))
        old_get = next(n for n in before.body if n.name == 'get')
        new_get = next(n for n in after.body if n.name == 'get')
        self.assertEqual(ast.dump(old_get), ast.dump(new_get))

    def test_non_boolean_options_do_not_silently_choose_a_profile(self):
        for value in (None, 0, 1, '', 'false', [], {}):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, 'explicit Boolean'):
                    archive.source(inline_get=value)

    def test_complete_source_and_reapplication_refuse(self):
        before = archive.source(inline_get=False)
        for changed in (before + '\n', before.replace('return word_load(w, at)',
                                                     'return word_load(w, at + 1)'),
                        archive.source()):
            with self.assertRaisesRegex(ValueError, 'complete admitted archive source changed'):
                archive.inline_archive_get(changed)

    def test_missing_predecessor_refuses_and_restores_exact_live_stage(self):
        stage = archive.specialize_archive_lz_branches
        with patch.object(archive, 'specialize_archive_lz_branches', lambda text: text):
            with self.assertRaisesRegex(ValueError, 'complete admitted archive source changed'):
                archive.source()
        self.assertIs(archive.specialize_archive_lz_branches, stage)


if __name__ == '__main__':
    unittest.main()
