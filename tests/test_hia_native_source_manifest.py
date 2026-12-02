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


if __name__ == '__main__':
    unittest.main()
