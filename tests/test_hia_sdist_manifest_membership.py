"""Packaging-only literal roster tests; no installed/native execution."""
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from tools.check_hia_sdist_manifest_membership import verify_sdist


class LiteralSdistManifestMembershipTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'source'
        self.root.mkdir()
        (self.root / 'MANIFEST.in').write_text('include docs/a.txt\ninclude docs/b.txt\n')
        (self.root / 'docs').mkdir()
        (self.root / 'docs/a.txt').write_bytes(b'a')
        (self.root / 'docs/b.txt').write_bytes(b'b')
        self.archive = Path(self.temp.name) / 'test.tar.gz'

    def build(self, members):
        with tarfile.open(self.archive, 'w:gz') as archive:
            for name, data in members:
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))

    def test_exact_with_implicit_archive_metadata(self):
        self.build([('pkg/docs/a.txt', b'a'), ('pkg/docs/b.txt', b'b'),
                    ('pkg/PKG-INFO', b'package')])
        result = verify_sdist(self.root, self.archive)
        self.assertTrue(result['ok'])
        self.assertEqual(result['exact_count'], 2)
        self.assertEqual(result['implicit_archive_member_count'], 1)
        self.assertFalse(result['whole_developer_execution_qualified'])

    def test_missing_archive_member(self):
        self.build([('pkg/docs/a.txt', b'a')])
        result = verify_sdist(self.root, self.archive)
        self.assertFalse(result['ok'])
        self.assertEqual(result['missing_archive'], ['docs/b.txt'])

    def test_mismatched_archive_member(self):
        self.build([('pkg/docs/a.txt', b'c'), ('pkg/docs/b.txt', b'b')])
        result = verify_sdist(self.root, self.archive)
        self.assertFalse(result['ok'])
        self.assertEqual(result['mismatched'], ['docs/a.txt'])

    def test_missing_source_member(self):
        (self.root / 'docs/b.txt').unlink()
        self.build([('pkg/docs/a.txt', b'a'), ('pkg/docs/b.txt', b'b')])
        result = verify_sdist(self.root, self.archive)
        self.assertFalse(result['ok'])
        self.assertEqual(result['missing_source'], ['docs/b.txt'])

    def test_duplicate_manifest_path_refuses(self):
        (self.root / 'MANIFEST.in').write_text('include docs/a.txt\ninclude docs/a.txt\n')
        self.build([('pkg/docs/a.txt', b'a')])
        with self.assertRaises(ValueError):
            verify_sdist(self.root, self.archive)

    def test_nonliteral_manifest_path_refuses(self):
        (self.root / 'MANIFEST.in').write_text('include docs/*.txt\n')
        self.build([('pkg/docs/a.txt', b'a')])
        with self.assertRaises(ValueError):
            verify_sdist(self.root, self.archive)

    def test_recursive_include_and_literal_overlap(self):
        (self.root / 'docs/sub').mkdir()
        (self.root / 'docs/sub/c.txt').write_bytes(b'c')
        (self.root / 'MANIFEST.in').write_text(
            'include docs/a.txt\ninclude docs/b.txt\nrecursive-include docs *.txt\n')
        self.build([('pkg/docs/a.txt', b'a'), ('pkg/docs/b.txt', b'b'),
                    ('pkg/docs/sub/c.txt', b'c')])
        result = verify_sdist(self.root, self.archive)
        self.assertTrue(result['ok'])
        self.assertEqual(result['literal_include_count'], 2)
        self.assertEqual(result['recursive_include_directive_count'], 1)
        self.assertEqual(result['additional_recursive_members'], 1)

    def test_unsupported_manifest_directive_refuses(self):
        (self.root / 'MANIFEST.in').write_text('include docs/a.txt\ngraft docs\n')
        self.build([('pkg/docs/a.txt', b'a')])
        with self.assertRaises(ValueError):
            verify_sdist(self.root, self.archive)

    def test_duplicate_archive_member_refuses(self):
        self.build([('pkg/docs/a.txt', b'a'), ('pkg/docs/a.txt', b'a')])
        with self.assertRaises(ValueError):
            verify_sdist(self.root, self.archive)

    def test_noncanonical_archive_member_refuses(self):
        self.build([('pkg/../docs/a.txt', b'a')])
        with self.assertRaises(ValueError):
            verify_sdist(self.root, self.archive)

    def test_nonregular_archive_member_refuses(self):
        with tarfile.open(self.archive, 'w:gz') as archive:
            entry = tarfile.TarInfo('pkg/docs/a.txt')
            entry.type = tarfile.SYMTYPE
            entry.linkname = 'b.txt'
            archive.addfile(entry)
        with self.assertRaises(ValueError):
            verify_sdist(self.root, self.archive)


if __name__ == '__main__':
    unittest.main()
