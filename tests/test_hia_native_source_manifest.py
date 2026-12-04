"""Real descriptor custody controls for the independent source capture."""
from pathlib import Path
from contextlib import contextmanager, redirect_stdout
from hashlib import sha1, sha256
import io
import json
import os
import struct
import subprocess
import tempfile
import unittest
from unittest import mock

from tools.capture_hia_native_source_manifest import SourceTree
from tools.capture_hia_native_source_manifest import capture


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


class CommittedSourceAuthorityTests(unittest.TestCase):
    """Real Git/FD entry controls for the exact 1897 + two-path extension.

    The small input contents exercise capture, not compiler semantics or cold
    qualification. The retained authority path set comes from the committed
    repository document; no generated glob supplies the accepted domain.
    """
    ADDITIONS = (
        'docs/HIA_MCP_SEALED_CONFIG_BOOTSTRAP_V1.json',
        'examples/hia_bootstrap/mcp_service_sealed_config_bootstrap_v1.hepta',
    )

    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.paths = json.loads((root / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())['paths']
        cls.original = [name for name in cls.paths if name not in cls.ADDITIONS]

    @staticmethod
    def git(source, *args):
        return subprocess.check_output(
            ['/usr/bin/git', '--no-replace-objects', '-C', str(source),
             '-c', 'user.name=HIA source capture controls',
             '-c', 'user.email=hia-source-capture@localhost',
             '-c', 'commit.gpgSign=false', '-c', 'core.hooksPath=/dev/null', *args],
            stderr=subprocess.PIPE, timeout=30)

    @contextmanager
    def committed(self, paths=None, executable=None):
        paths = list(self.paths if paths is None else paths)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source = root / 'source'
            source.mkdir()
            for name in sorted(set(self.paths + paths)):
                path = source / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(('complete input: ' + name + '\n').encode('ascii'))
            authority = source / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
            authority.write_text(json.dumps(
                {'schema': 'hepta.hia.native-source-authority.v1', 'paths': paths}, indent=2) + '\n')
            if executable is not None:
                (source / executable).chmod(0o755)
            self.git(source, 'init', '-q')
            self.git(source, 'add', '--all')
            self.git(source, 'commit', '-qm', 'independent complete source capture control')
            head = self.git(source, 'rev-parse', 'HEAD').decode().strip()
            tree = self.git(source, 'rev-parse', 'HEAD^{tree}').decode().strip()
            yield source, head, tree, root / 'capture'

    def test_current_path_domain_retains_the_complete_original_authority(self):
        self.assertEqual(len(self.paths), 1899)
        self.assertEqual(self.paths, sorted(set(self.paths)))
        self.assertEqual(len(self.original), 1897)
        self.assertEqual(set(self.paths) - set(self.original), set(self.ADDITIONS))
        # Independently frozen from the complete D319 authority document, blob
        # 00d211523e5998e2f942d48e83772a731d2ce167; original fixture is unchanged.
        self.assertEqual(sha256(json.dumps(self.original, separators=(',', ':')).encode('ascii')).hexdigest(),
                         '271ec800f08dbfe008fd1d51fcd8334fee49d3efbb366e67668d45e3813c0869')

    def test_complete_committed_entry_captures_every_original_and_added_byte(self):
        with self.committed() as (source, head, tree, output), redirect_stdout(io.StringIO()):
            report = capture(source, head, tree, output)
            self.assertEqual(report['source_before'], report['source_after'])
            self.assertEqual(report['source_after'], {'head': head, 'tree': tree, 'tracked_status': ''})
            self.assertFalse(report['whole_cold_qualified'])
            self.assertFalse(report['production_authority_granted'])
            manifest = (output / 'source-manifest.hiasxm').read_bytes()
            self.assertEqual(manifest[:8], b'HIASXM01')
            self.assertEqual(struct.unpack_from('<3Q', manifest, 8), (1899, 1, 0))
            cursor = 32
            actual_paths = []
            for row in report['files']:
                name_size, size = struct.unpack_from('<2Q', manifest, cursor)
                digest = manifest[cursor + 16:cursor + 48]
                name = manifest[cursor + 48:cursor + 48 + name_size].decode('ascii')
                cursor += 48 + name_size
                raw = (source / name).read_bytes()
                self.assertEqual((name, size, digest), (row['path'], len(raw), sha256(raw).digest()))
                self.assertEqual(row['git_blob'], sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())
                self.assertEqual(row['git_mode'], '100644')
                actual_paths.append(name)
            self.assertEqual(cursor, len(manifest))
            self.assertEqual(actual_paths, self.paths)
            self.assertEqual(report['manifest'], {'bytes': len(manifest), 'sha256': sha256(manifest).hexdigest()})
            self.assertEqual(json.loads((output / 'report.json').read_bytes()), report)

    def test_retained_original_and_nonexact_extensions_are_refused_before_publication(self):
        legacy = self.original[0]
        foreign = 'examples/hia_bootstrap/unadmitted_complete_input.hepta'
        controls = {
            'retained-original-1897-without-the-two-new-inputs': self.original,
            'one-addition-missing': [name for name in self.paths if name != self.ADDITIONS[0]],
            'one-original-missing': [name for name in self.paths if name != legacy],
            'same-count-original-substitution': sorted([name for name in self.paths if name != legacy] + [foreign]),
            'same-count-addition-substitution': sorted([name for name in self.paths if name != self.ADDITIONS[1]] + [foreign]),
            'unadmitted-superset': sorted(self.paths + [foreign]),
            'duplicate-original': sorted(self.paths + [legacy]),
            'reordered-complete-set': list(reversed(self.paths)),
        }
        for label, paths in controls.items():
            with self.subTest(label=label), self.committed(paths) as (source, head, tree, output):
                with self.assertRaisesRegex(ValueError, 'original complete source path authority differs'):
                    capture(source, head, tree, output)
                self.assertFalse(output.exists())
                self.assertEqual(self.git(source, 'status', '--porcelain=v1'), b'')

    def test_each_added_input_must_keep_its_committed_regular_file_mode(self):
        for name in self.ADDITIONS:
            with self.subTest(name=name), self.committed(executable=name) as (source, head, tree, output):
                with self.assertRaisesRegex(ValueError, 'source authority addition Git mode differs'):
                    capture(source, head, tree, output)
                self.assertFalse(output.exists())

    def test_changed_added_bytes_and_authority_are_not_sourced_from_the_selected_commit(self):
        for name in (*self.ADDITIONS, 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'):
            with self.subTest(name=name), self.committed() as (source, head, tree, output):
                path = source / name
                path.write_bytes(path.read_bytes() + b'\nchanged after commit\n')
                with self.assertRaisesRegex(ValueError, 'clean selected Git identity'):
                    capture(source, head, tree, output)
                self.assertFalse(output.exists())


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


if __name__ == '__main__':
    unittest.main()
