"""Real descriptor custody controls for the independent source capture."""
from pathlib import Path
import os
import tempfile
import unittest
from unittest import mock

from tools.capture_hia_native_source_manifest import SourceTree


class NativeSourceManifestTests(unittest.TestCase):
    def fixture(self, root, raw=b'complete source bytes\n'):
        source = root / 'source'
        (source / 'part').mkdir(parents=True)
        path = source / 'part/item'
        path.write_bytes(raw)
        return source, path

    def test_complete_actual_fd_read_and_path_bounds(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            raw = bytes(range(256)) * 8193
            source, path = self.fixture(root, raw)
            (source / 'empty').write_bytes(b'')
            with SourceTree(source) as reader:
                actual, info = reader.read('part/item')
                self.assertEqual(actual, raw)
                self.assertEqual((info.st_dev, info.st_ino), (path.stat().st_dev, path.stat().st_ino))
                self.assertEqual(reader.read('empty', 0)[0], b'')
                for name in ('../outside', '/part/item', 'part/../part/item', './part/item', 'part//item'):
                    with self.assertRaises(ValueError):
                        reader.read(name)
                with self.assertRaises(ValueError):
                    reader.read('part/item', len(raw) - 1)

    def test_path_swap_restored_before_returning_opened_fd_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, path = self.fixture(root)
            external = root / 'external'
            external.write_bytes(path.read_bytes())
            original_identity = path.stat().st_ino
            other_identity = external.stat().st_ino
            self.assertNotEqual(original_identity, other_identity)
            actual_open, observed = os.open, []
            def swap_open(name, flags, *args, **kwargs):
                if name == 'item' and not flags & os.O_DIRECTORY:
                    saved = path.with_name('saved')
                    path.rename(saved)
                    external.rename(path)
                    try:
                        descriptor = actual_open(name, flags, *args, **kwargs)
                        observed.append(os.fstat(descriptor).st_ino)
                    finally:
                        path.rename(external)
                        saved.rename(path)
                    return descriptor
                return actual_open(name, flags, *args, **kwargs)
            with SourceTree(source) as reader, mock.patch('os.open', side_effect=swap_open):
                with self.assertRaisesRegex(ValueError, 'opened source file differs from admitted entry'):
                    reader.read('part/item')
            self.assertEqual(observed, [other_identity])
            self.assertEqual(path.stat().st_ino, original_identity)
            self.assertEqual(path.read_bytes(), external.read_bytes())

    def test_symlink_parent_and_symlink_source_root_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, _ = self.fixture(root)
            external = root / 'outside'
            external.mkdir()
            (external / 'item').write_bytes(b'complete source bytes\n')
            (source / 'alias').symlink_to(external, target_is_directory=True)
            with SourceTree(source) as reader:
                with self.assertRaises((ValueError, OSError)):
                    reader.read('alias/item')
            actual_open, attempted = os.open, []
            def swap_parent(name, flags, *args, **kwargs):
                if name == 'part' and flags & os.O_DIRECTORY:
                    original, saved = source / 'part', source / 'saved-part'
                    original.rename(saved)
                    original.symlink_to(external, target_is_directory=True)
                    attempted.append(True)
                    try:
                        return actual_open(name, flags, *args, **kwargs)
                    finally:
                        original.unlink()
                        saved.rename(original)
                return actual_open(name, flags, *args, **kwargs)
            with SourceTree(source) as reader, mock.patch('os.open', side_effect=swap_parent):
                with self.assertRaises(OSError):
                    reader.read('part/item')
            self.assertEqual(attempted, [True])
            (root / 'source-link').symlink_to(source, target_is_directory=True)
            with self.assertRaises((ValueError, OSError)):
                SourceTree(root / 'source-link')

    def test_hard_linked_source_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, path = self.fixture(root)
            os.link(path, root / 'outside-link')
            with SourceTree(source) as reader:
                with self.assertRaisesRegex(ValueError, 'single-link regular file'):
                    reader.read('part/item')

    def test_in_place_mutation_and_byte_restoration_during_read_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            raw = b'full original source\n' * 120000
            source, path = self.fixture(root, raw)
            before = path.stat()
            actual_read, changed = os.read, []
            def mutate_read(descriptor, size):
                result = actual_read(descriptor, size)
                if not changed:
                    with path.open('r+b') as stream:
                        stream.write(b'X')
                        stream.flush()
                        stream.seek(0)
                        stream.write(raw[:1])
                    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 1000000))
                    changed.append(True)
                return result
            with SourceTree(source) as reader, mock.patch('os.read', side_effect=mutate_read):
                with self.assertRaisesRegex(ValueError, 'changed during complete read'):
                    reader.read('part/item')
            self.assertEqual(changed, [True])
            self.assertEqual(path.read_bytes(), raw)


class FrontendPreseedIdentityTests(unittest.TestCase):
    def test_frontend_loads_the_complete_current_preseed_source(self):
        from tools import construct_hia_native_distribution_frontend as frontend
        root = Path(__file__).resolve().parents[1]
        capture = frontend.Capture()
        module = frontend.load_actual_preseed(root, capture)
        self.assertEqual(tuple(module.ROOT_NAMES), frontend.ROOT_NAMES)
        self.assertTrue(callable(module.Builder))
        path = root / 'tools/hia_native_cold_preseed.py'
        self.assertEqual({key: capture.rows[str(path)][key] for key in ('bytes', 'sha256')},
                         frontend.pin(path.read_bytes()))
        capture.verify()

    def test_changed_preseed_bytes_are_refused_before_python_execution(self):
        from tools import construct_hia_native_distribution_frontend as frontend
        original = (Path(__file__).resolve().parents[1] /
                    'tools/hia_native_cold_preseed.py').read_bytes()
        for raw in (b'X' + original[1:], original + b'\n# changed preseed input\n'):
            with self.subTest(bytes=len(raw)), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                (root / 'tools').mkdir()
                (root / 'tools/hia_native_cold_preseed.py').write_bytes(raw)
                with mock.patch.object(frontend, 'compile', create=True,
                                       side_effect=AssertionError('changed input executed')) as compile_source:
                    with self.assertRaisesRegex(ValueError, 'input pin differs'):
                        frontend.load_actual_preseed(root, frontend.Capture())
                    compile_source.assert_not_called()


class NativeSourceAuthorityDomainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        from tools.capture_hia_native_source_manifest import SEALED_CONFIG_SOURCE_PATHS
        root = Path(__file__).resolve().parents[1]
        # Preserve the complete original 1899-path suite in its exact predecessor domain.
        from tools.capture_hia_native_source_manifest import PRIVATE_COLD_SHA_SOURCE_PATHS, DIRECT_COLD_SHA_SOURCE_PATHS, WORKER_BOOTSTRAP_SOURCE_PATHS
        cls.current = [name for name in
            json.loads((root / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())['paths']
            if name not in PRIVATE_COLD_SHA_SOURCE_PATHS and name not in DIRECT_COLD_SHA_SOURCE_PATHS
            and name not in WORKER_BOOTSTRAP_SOURCE_PATHS]
        cls.additions = list(SEALED_CONFIG_SOURCE_PATHS)
        cls.original = [name for name in cls.current if name not in cls.additions]

    def test_complete_original_and_current_domains_are_admitted(self):
        from hashlib import sha256
        from tools.capture_hia_native_source_manifest import validate_source_paths
        self.assertEqual(self.additions, [
            'docs/HIA_MCP_SEALED_CONFIG_BOOTSTRAP_V1.json',
            'examples/hia_bootstrap/mcp_service_sealed_config_bootstrap_v1.hepta'])
        for paths, count, expected in (
            (self.original, 1897, '4154048cf53580c7d542672cbb0b1e1cf814595a37164816b4d34da6002b238d'),
            (self.current, 1899, 'aa4c9957184d47267641d500141d803c949ee65199a92989004c15734b24d325'),
        ):
            with self.subTest(count=count):
                self.assertEqual(len(paths), count)
                self.assertEqual(sha256(''.join(name + '\n' for name in paths).encode('ascii')).hexdigest(), expected)
                validate_source_paths(paths)

    def test_every_original_path_is_required_at_the_same_current_count(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths
        for number, name in enumerate(self.original):
            changed = sorted([path for path in self.current if path != name]
                             + ['unreviewed/replacement-' + str(number) + '.hepta'])
            with self.subTest(path=name):
                self.assertEqual(len(changed), 1899)
                with self.assertRaisesRegex(ValueError, 'original complete source path authority differs'):
                    validate_source_paths(changed)

    def test_predecessor_domain_rejects_same_count_replacements(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths
        for number in (0, len(self.original) // 2, len(self.original) - 1):
            changed = list(self.original)
            changed[number] = 'unreviewed/predecessor-replacement.hepta'
            with self.subTest(index=number), self.assertRaises(ValueError):
                validate_source_paths(sorted(changed))

    def test_successor_requires_both_exact_additional_paths(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths
        for added in self.additions:
            with self.subTest(missing=added), self.assertRaises(ValueError):
                validate_source_paths([name for name in self.current if name != added])
            changed = sorted(name + '.unreviewed' if name == added else name for name in self.current)
            with self.subTest(replaced=added), self.assertRaises(ValueError):
                validate_source_paths(changed)
        with self.assertRaises(ValueError):
            validate_source_paths(sorted(self.original + ['unreviewed/a.hepta', 'unreviewed/b.hepta']))

    def test_extra_missing_duplicate_unsorted_and_malformed_domains_are_rejected(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths
        duplicate = list(self.current)
        duplicate[-1] = duplicate[0]
        for paths in (
            self.current + ['unreviewed/extra.hepta'], self.original[1:],
            sorted(duplicate), list(reversed(self.current)), tuple(self.current),
            {'paths': self.current}, None, [], [1] * 1897,
            sorted(self.original[:-1] + ['../unreviewed.hepta']),
        ):
            with self.subTest(type=type(paths).__name__), self.assertRaises(ValueError):
                validate_source_paths(paths)

    def test_complete_actual_git_and_descriptor_capture_for_both_domains(self):
        import json
        import struct
        import subprocess
        from tools.capture_hia_native_source_manifest import capture
        for paths in (self.original, self.current):
            with self.subTest(count=len(paths)), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                source = root / 'source'
                source.mkdir()
                for name in paths:
                    target = source / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(('complete committed fixture: ' + name + '\n').encode('ascii'))
                    target.chmod(0o644)
                authority = source / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
                authority.write_text(json.dumps({
                    'schema': 'hepta.hia.native-source-authority.v1', 'paths': paths}, sort_keys=True) + '\n')
                def git(*args):
                    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects',
                        '-C', str(source), *args], stderr=subprocess.STDOUT)
                git('init', '-q')
                git('add', '--all')
                git('-c', 'user.name=Native source capture test',
                    '-c', 'user.email=native-source-capture@example.invalid',
                    '-c', 'commit.gpgsign=false', 'commit', '-qm', 'complete source-domain fixture')
                head = git('rev-parse', 'HEAD').decode().strip()
                tree = git('rev-parse', 'HEAD^{tree}').decode().strip()
                with mock.patch('builtins.print'):
                    report = capture(source, head, tree, root / 'capture')
                self.assertEqual([row['path'] for row in report['files']], paths)
                self.assertTrue(report['all_git_blob_and_descriptor_bytes_verified'])
                self.assertEqual(report['source_before'], report['source_after'])
                self.assertFalse(report['whole_cold_qualified'])
                raw = (root / 'capture/source-manifest.hiasxm').read_bytes()
                self.assertEqual(raw[:8], b'HIASXM01')
                self.assertEqual(struct.unpack_from('<Q', raw, 8)[0], len(paths))
                self.assertEqual(git('status', '--porcelain=v1'), b'')



class PrivateShaSourceAuthorityDomainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        from tools.capture_hia_native_source_manifest import PRIVATE_COLD_SHA_SOURCE_PATHS, DIRECT_COLD_SHA_SOURCE_PATHS, WORKER_BOOTSTRAP_SOURCE_PATHS
        root = Path(__file__).resolve().parents[1]
        # Keep all original 1900-path assertions in their exact predecessor domain.
        cls.current = [name for name in json.loads((root / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())['paths']
                       if name not in DIRECT_COLD_SHA_SOURCE_PATHS and name not in WORKER_BOOTSTRAP_SOURCE_PATHS]
        cls.additions = list(PRIVATE_COLD_SHA_SOURCE_PATHS)
        cls.predecessor = [n for n in cls.current if n not in cls.additions]

    def test_exact_full_current_and_complete_predecessor_domains(self):
        from hashlib import sha256
        from tools.capture_hia_native_source_manifest import validate_source_paths
        self.assertEqual(self.additions, ['examples/hia_bootstrap/seed_cold_sha_backend.hepta'])
        for paths, count, expected in (
            (self.predecessor, 1899, 'aa4c9957184d47267641d500141d803c949ee65199a92989004c15734b24d325'),
            (self.current, 1900, '65a7ed98a25ebb4e05682535227452d38715841341968a0058302e3fe97788b5'),
        ):
            self.assertEqual(len(paths), count)
            self.assertEqual(sha256(''.join(n + '\n' for n in paths).encode()).hexdigest(), expected)
            validate_source_paths(paths)

    def test_every_predecessor_path_is_still_required(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths
        for i, name in enumerate(self.predecessor):
            changed = sorted([n for n in self.current if n != name] + ['unreviewed/replacement-' + str(i) + '.hepta'])
            with self.subTest(path=name), self.assertRaises(ValueError):
                validate_source_paths(changed)

    def test_new_profile_cannot_replace_missing_sealed_inputs(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths, SEALED_CONFIG_SOURCE_PATHS
        for name in SEALED_CONFIG_SOURCE_PATHS:
            with self.subTest(path=name), self.assertRaises(ValueError):
                validate_source_paths([n for n in self.current if n != name])
        changed = sorted(n + '.unreviewed' if n in self.additions else n for n in self.current)
        with self.assertRaises(ValueError):
            validate_source_paths(changed)
        with self.assertRaises(ValueError):
            validate_source_paths(sorted(self.current + ['unreviewed/extra.hepta']))

    def test_full_current_actual_git_descriptor_capture(self):
        import json, struct, subprocess
        from tools.capture_hia_native_source_manifest import capture
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source = root / 'source'
            source.mkdir()
            for name in self.current:
                p = source / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(('complete committed current fixture: ' + name + '\n').encode())
                p.chmod(0o644)
            (source / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').write_text(json.dumps({
                'schema': 'hepta.hia.native-source-authority.v1', 'paths': self.current}) + '\n')
            def git(*args):
                return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(source), *args], stderr=subprocess.STDOUT)
            git('init', '-q')
            git('add', '--all')
            git('-c', 'user.name=Source capture test', '-c', 'user.email=source-test@example.invalid',
                '-c', 'commit.gpgsign=false', 'commit', '-qm', 'complete current domain')
            with mock.patch('builtins.print'):
                report = capture(source, git('rev-parse', 'HEAD').decode().strip(),
                                 git('rev-parse', 'HEAD^{tree}').decode().strip(), root / 'capture')
            self.assertEqual([x['path'] for x in report['files']], self.current)
            self.assertTrue(report['all_git_blob_and_descriptor_bytes_verified'])
            self.assertEqual(report['source_before'], report['source_after'])
            self.assertEqual(struct.unpack_from('<Q', (root / 'capture/source-manifest.hiasxm').read_bytes(), 8)[0], 1900)
            self.assertEqual(git('status', '--porcelain=v1'), b'')

    def test_complete_original_preseed_remains_admitted(self):
        from tools import construct_hia_native_distribution_frontend as frontend
        root = Path(__file__).resolve().parents[1]
        actual = (root / 'tools/hia_native_cold_preseed.py').read_bytes()
        original = frontend.cold_sha_predecessor(actual)
        for successor, predecessor in frontend.COLD_SHA_PRESEED_INVERSE:
            self.assertEqual(original.count(successor), 1)
            original = original.replace(successor, predecessor)
        self.assertEqual(frontend.pin(original), {'bytes': frontend.PRESEED_PIN[0], 'sha256': frontend.PRESEED_PIN[1]})
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary).resolve()
            (source / 'tools').mkdir()
            (source / 'tools/hia_native_cold_preseed.py').write_bytes(original)
            capture = frontend.Capture()
            module = frontend.load_actual_preseed(source, capture)
            self.assertEqual(tuple(module.ROOT_NAMES), frontend.ROOT_NAMES)
            capture.verify()

if __name__ == '__main__':
    unittest.main()
