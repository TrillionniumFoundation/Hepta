"""Private collection checks without invoking a compiler, installer or Worker."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

spec = spec_from_file_location('worker_collection', Path(__file__).with_name('worker_collection.py'))
driver = module_from_spec(spec)
spec.loader.exec_module(driver)


class CollectionTests(unittest.TestCase):
    def setUp(self):
        pending = TemporaryDirectory()
        self.addCleanup(pending.cleanup)
        self.root = Path(pending.name).resolve()
        self.area = self.root / 'depot'
        self.area.mkdir(mode=0o700)
        self.member = self.area / 'worker-bundle.json'
        self.files = {self.member.name: b'original'}
        driver.put(self.member, self.files[self.member.name])
        driver.check(self.area, self.files)

    def test_rejects_unsafe_names(self):
        for name in ('', '.', '..', '../entry', '/etc/entry', 'dir/entry', 'a' * 128, 'é', 'a\0b', 'a\\b'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                driver.leaf(name)

    def test_rejects_slot_with_wrong_contents(self):
        self.member.unlink()
        driver.put(self.member, b'modified')
        with self.assertRaisesRegex(ValueError, 'input pin'):
            driver.check(self.area, self.files)

    def test_rejects_unlisted_file(self):
        driver.put(self.area / 'extra', b'unknown')
        with self.assertRaisesRegex(ValueError, 'installed inventory'):
            driver.check(self.area, self.files)

    def test_rejects_unexpected_mode(self):
        self.member.chmod(0o600)
        with self.assertRaisesRegex(ValueError, 'installed file'):
            driver.check(self.area, self.files)

    def test_rejects_hard_link(self):
        (self.root / 'alias').hardlink_to(self.member)
        with self.assertRaisesRegex(ValueError, 'input location'):
            driver.check(self.area, self.files)

    def test_rejects_symlink(self):
        target = self.root / 'elsewhere'
        self.member.rename(target)
        self.member.symlink_to(target)
        with self.assertRaisesRegex(ValueError, 'input location'):
            driver.check(self.area, self.files)

    def test_rejects_correct_bytes_outside_origin(self):
        with self.assertRaisesRegex(ValueError, 'input location'):
            driver.captured(self.member, driver.digest(b'original'), self.root / 'other')

    def test_builder_identity_is_checked_before_execution(self):
        tools = self.root / 'tools'
        tools.mkdir()
        driver.put(tools / 'hia-directory-release-set', b'unreviewed')
        destination = self.root / 'output'
        destination.mkdir()
        with patch.object(driver.subprocess, 'run', side_effect=AssertionError('unexpected process')):
            with self.assertRaisesRegex(ValueError, 'input pin'):
                driver.transport(destination, self.files, tools)


if __name__ == '__main__':
    unittest.main()
