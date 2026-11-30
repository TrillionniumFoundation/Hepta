"""Only literal contract parsing may be reused between physical observations."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_current_checker_sources as sources


class CurrentCheckerRoleCacheTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='hia-checker-roles-')
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.path = self.root / sources.CONTRACT
        self.path.parent.mkdir()
        self.raw = b''.join((name + " = ('examples/hia_bootstrap/role.hepta',)\n").encode()
                            for name in sources.BUILD_ROLES)
        self.path.write_bytes(self.raw)
        sources._literal_build_roles.cache_clear()
        self.addCleanup(sources._literal_build_roles.cache_clear)

    def test_warm_literal_parse_still_opens_the_whole_authority_twice(self):
        parse, read = sources.ast.parse, sources.read_source_record
        with patch.object(sources.ast, 'parse', wraps=parse) as parsed, \
             patch.object(sources, 'read_source_record', wraps=read) as opened:
            first = sources.build_source_roles(self.root)
            self.assertEqual(parsed.call_count, 1)
            self.assertEqual([call.args[0] for call in opened.call_args_list], [self.path] * 2)
            parsed.reset_mock();opened.reset_mock()
            self.assertEqual(sources.build_source_roles(self.root), first)
            self.assertEqual(parsed.call_count, 0)
            self.assertEqual([call.args[0] for call in opened.call_args_list], [self.path] * 2)

    def test_new_complete_bytes_cannot_reuse_prior_roles(self):
        first = sources.build_source_roles(self.root)
        self.path.write_bytes(self.raw.replace(b'role.hepta', b'other.hepta'))
        second = sources.build_source_roles(self.root)
        self.assertNotEqual(first, second)
        self.assertEqual(set(second.values()), {('examples/hia_bootstrap/other.hepta',)})

    def test_returned_mapping_mutation_cannot_change_a_later_result(self):
        first = sources.build_source_roles(self.root)
        expected = dict(first)
        first.clear()
        self.assertEqual(sources.build_source_roles(self.root), expected)
        literal = sources._literal_build_roles(self.raw, tuple(sources.BUILD_ROLES))
        self.assertIs(type(literal), tuple)
        self.assertTrue(all(type(pair) is tuple and type(pair[1]) is tuple for pair in literal))

    def test_invalid_literal_shapes_duplicates_and_paths_remain_rejected(self):
        sources.build_source_roles(self.root)
        first = sources.BUILD_ROLES[0].encode()
        bad = (
            self.raw + first + b" = ('examples/hia_bootstrap/role.hepta',)\n",
            self.raw.replace(b"('examples/hia_bootstrap/role.hepta',)", b"['examples/hia_bootstrap/role.hepta']", 1),
            self.raw.replace(b'role.hepta', b'../role.hepta', 1),
            self.raw.replace(b'role.hepta', b'role.exe', 1),
            self.raw.replace(first, b'UNKNOWN_ROLE', 1),
            self.raw + b'def broken(:\n',
        )
        for raw in bad:
            with self.subTest(raw=raw):
                self.path.write_bytes(raw)
                with self.assertRaises((ValueError, SyntaxError)):
                    sources.build_source_roles(self.root)

    def test_warm_authority_changed_after_first_read_is_rejected(self):
        sources.build_source_roles(self.root)
        read = sources.read_source_record
        calls = []
        def changing(path):
            result = read(path)
            calls.append(path)
            if len(calls) == 1:
                self.path.write_bytes(self.raw + b'# late change\n')
            return result
        with patch.object(sources, 'read_source_record', changing):
            with self.assertRaisesRegex(ValueError, 'authority changed'):
                sources.build_source_roles(self.root)
        self.assertEqual(calls, [self.path] * 2)

    def test_warm_authority_symlink_and_changed_role_inventory_are_not_cached(self):
        sources.build_source_roles(self.root)
        original = self.path.with_suffix('.held')
        self.path.rename(original)
        self.path.symlink_to(original)
        with self.assertRaises(OSError):
            sources.build_source_roles(self.root)
        self.path.unlink();original.rename(self.path)
        with patch.object(sources, 'BUILD_ROLES', sources.BUILD_ROLES + ('UNKNOWN_ROLE',)):
            with self.assertRaisesRegex(ValueError, 'inventory differs'):
                sources.build_source_roles(self.root)


if __name__ == '__main__':
    unittest.main()
