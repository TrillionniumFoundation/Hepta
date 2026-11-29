"""Warm syntax caching must preserve fresh physical dependency observations."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_current_checker_sources as sources


class CurrentCheckerParseCacheTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='hia-checker-syntax-')
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        sources._static_import_names.cache_clear()
        self.addCleanup(sources._static_import_names.cache_clear)

    def write(self, name, raw=b'', mode=0o644):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(mode)
        return path

    def closure(self, name='hepta/cache_seed.py'):
        return sources.python_source_closure((name,), root=self.root)

    def test_warm_parse_reuse_keeps_every_physical_read(self):
        self.write('hepta/cache_seed.py', b'import hepta.cache_leaf\n')
        self.write('hepta/cache_leaf.py', b'VALUE = 41\n')
        parse, read = sources.ast.parse, sources.read_source_record
        with patch.object(sources.ast, 'parse', wraps=parse) as parsed, \
             patch.object(sources, 'read_source_record', wraps=read) as opened:
            first = self.closure()
            cold_parses, cold_reads = parsed.call_count, opened.call_count
            parsed.reset_mock()
            opened.reset_mock()
            second = self.closure()
            self.assertEqual(second, first)
            self.assertEqual(cold_parses, 2)
            self.assertEqual(parsed.call_count, 0)
            self.assertEqual(cold_reads, 2)
            self.assertEqual(opened.call_count, cold_reads)

    def test_changed_bytes_recompute_the_dependency_names(self):
        seed = self.write('hepta/cache_seed.py', b'import hepta.cache_old\n')
        self.write('hepta/cache_old.py', b'OLD = 1\n')
        self.write('hepta/cache_new.py', b'NEW = 2\n')
        self.assertIn('hepta/cache_old.py', self.closure())
        seed.write_bytes(b'import hepta.cache_new\n')
        observed = self.closure()
        self.assertIn('hepta/cache_new.py', observed)
        self.assertNotIn('hepta/cache_old.py', observed)

    def test_same_bytes_in_different_packages_resolve_fresh_relative_names(self):
        raw = b'from . import cache_leaf\n'
        self.write('hepta/cache_seed.py', raw)
        self.write('hepta/sub/cache_seed.py', raw)
        self.write('hepta/__init__.py')
        self.write('hepta/sub/__init__.py')
        self.write('hepta/cache_leaf.py', b'VALUE = 1\n')
        self.write('hepta/sub/cache_leaf.py', b'VALUE = 2\n')
        outer = self.closure()
        inner = self.closure('hepta/sub/cache_seed.py')
        self.assertIn('hepta/cache_leaf.py', outer)
        self.assertNotIn('hepta/sub/cache_leaf.py', outer)
        self.assertIn('hepta/sub/cache_leaf.py', inner)
        self.assertNotIn('hepta/cache_leaf.py', inner)

    def test_missing_module_added_after_warm_parse_is_observed(self):
        self.write('hepta/cache_seed.py', b'import hepta.cache_late\n')
        self.assertEqual(set(self.closure()), {'hepta/cache_seed.py'})
        self.write('hepta/cache_late.py', b'LATE = True\n')
        self.assertIn('hepta/cache_late.py', self.closure())

    def test_module_deleted_after_warm_parse_is_probed_again(self):
        self.write('hepta/cache_seed.py', b'import hepta.cache_leaf\n')
        leaf = self.write('hepta/cache_leaf.py', b'VALUE = 1\n')
        self.assertIn('hepta/cache_leaf.py', self.closure())
        leaf.unlink()
        self.assertEqual(set(self.closure()), {'hepta/cache_seed.py'})

    def test_module_replaced_by_package_uses_the_actual_new_path(self):
        self.write('hepta/cache_seed.py', b'import hepta.cache_leaf\n')
        leaf = self.write('hepta/cache_leaf.py', b'VALUE = 1\n')
        self.assertIn('hepta/cache_leaf.py', self.closure())
        leaf.unlink()
        self.write('hepta/cache_leaf/__init__.py', b'VALUE = 2\n')
        observed = self.closure()
        self.assertIn('hepta/cache_leaf/__init__.py', observed)
        self.assertNotIn('hepta/cache_leaf.py', observed)

    def test_warm_dependency_replaced_by_same_byte_symlink_is_refused(self):
        self.write('hepta/cache_seed.py', b'import hepta.cache_leaf\n')
        leaf = self.write('hepta/cache_leaf.py', b'VALUE = 1\n')
        outside = self.write('outside.py', leaf.read_bytes())
        self.closure()
        leaf.unlink()
        leaf.symlink_to(outside)
        with self.assertRaises(OSError):
            self.closure()

    def test_warm_dependency_mode_is_read_again(self):
        self.write('hepta/cache_seed.py', b'import hepta.cache_leaf\n')
        leaf = self.write('hepta/cache_leaf.py', b'VALUE = 1\n')
        first = self.closure()['hepta/cache_leaf.py']
        leaf.chmod(0o600)
        second = self.closure()['hepta/cache_leaf.py']
        self.assertEqual(first[0], second[0])
        self.assertEqual(first[1], 0o644)
        self.assertEqual(second[1], 0o600)

    def test_parsing_never_executes_dependency_bodies(self):
        self.write('hepta/cache_seed.py', b'import hepta.cache_unexecuted\n')
        marker = self.root / 'unexpected-execution'
        body = ('from pathlib import Path\nPath(' + repr(str(marker)) +
                ').write_text("executed")\nraise RuntimeError("must remain unexecuted")\n').encode()
        self.write('hepta/cache_unexecuted.py', body)
        before = set(sys.modules)
        self.assertIn('hepta/cache_unexecuted.py', self.closure())
        self.assertIn('hepta/cache_unexecuted.py', self.closure())
        self.assertFalse(marker.exists())
        self.assertEqual(set(sys.modules), before)

    def test_invalid_new_syntax_cannot_reuse_a_previous_valid_result(self):
        seed = self.write('hepta/cache_seed.py', b'VALUE = 1\n')
        self.closure()
        seed.write_bytes(b'def broken(:\n')
        with self.assertRaises(SyntaxError):
            self.closure()


if __name__ == '__main__':
    unittest.main()
