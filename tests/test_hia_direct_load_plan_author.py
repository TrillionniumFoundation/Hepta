"""Current primary source and complete direct policy/packer regeneration."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import generate_hia_direct_load_plan as author
from tools.build_hia_agent_batch_commit import adapter_layout
from tools.hia_native_adapter_binding import read_adapter_binding


class DirectLoadPlanAuthorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.generated = author.outputs()
        cls.primary = (author.ROOT / author.ADAPTER_PATH).read_bytes()
        with TemporaryDirectory(prefix='hia-direct-author-template-') as folder:
            cls.adapter, holes, _ = adapter_layout(
                Path(folder), author.ADAPTER_PATH, cls.primary, author.CALL_SYMBOLS)
        cls.hole = holes['plan']

    def materialize(self, root):
        for name, raw in self.generated.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)

    def execute(self, root, arguments):
        output = io.StringIO()
        with patch.object(author, 'ROOT', root), patch.object(author, 'outputs', return_value=self.generated), redirect_stdout(output):
            result = author.main(arguments)
        return result, json.loads(output.getvalue())

    def test_current_policy_and_packer_equal_complete_author(self):
        self.assertEqual(tuple(self.generated), (author.SOURCE_PATH, author.PACKER_PATH))
        for name, raw in self.generated.items():
            with self.subTest(name=name):
                self.assertTrue(raw)
                self.assertEqual(raw, (author.ROOT / name).read_bytes())

    def test_current_primary_template_and_call_are_bound(self):
        binding = read_adapter_binding(self.generated[author.PACKER_PATH], self.primary, calls=1)
        self.assertEqual(binding, (sha256(self.adapter).digest(), len(self.adapter), (self.hole,)))
        self.assertEqual(self.adapter[self.hole - 1:self.hole + 4], b'\xe8' + bytes(4))

    def test_changed_primary_bytes_are_not_the_same_binding(self):
        with self.assertRaisesRegex(ValueError, 'admitted source'):
            read_adapter_binding(self.generated[author.PACKER_PATH], self.primary + b'\n', calls=1)

    def test_closed_template_rejects_invalid_or_resolved_call_sites(self):
        for hole in (True, -1, 0, len(self.adapter), self.hole + 1):
            with self.subTest(hole=hole), self.assertRaises(ValueError):
                author._packer_source(self.adapter, hole)
        for offset in (self.hole - 1, self.hole):
            changed = bytearray(self.adapter)
            changed[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                author._packer_source(bytes(changed), self.hole)

    def test_check_keeps_complete_existing_files_and_inodes(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.materialize(root)
            before = {name: ((root / name).read_bytes(), (root / name).stat()) for name in self.generated}
            result, record = self.execute(root, ['--check'])
            self.assertEqual(result, 0)
            self.assertIs(record['checked'], True)
            for name, (raw, stat) in before.items():
                self.assertEqual((root / name).read_bytes(), raw)
                self.assertEqual(((root / name).stat().st_ino, (root / name).stat().st_mtime_ns),
                                 (stat.st_ino, stat.st_mtime_ns))

    def test_check_rejects_each_stale_retained_output_without_repair(self):
        for name in self.generated:
            with self.subTest(name=name), TemporaryDirectory() as folder:
                root = Path(folder)
                self.materialize(root)
                path = root / name
                path.write_bytes(path.read_bytes() + b'\n')
                before = {key: (root / key).read_bytes() for key in self.generated}
                with self.assertRaisesRegex(ValueError, 'tracked direct author output is stale'):
                    self.execute(root, ['--check'])
                self.assertEqual({key: (root / key).read_bytes() for key in self.generated}, before)

    def test_check_does_not_create_a_missing_tracked_output(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.materialize(root)
            missing = root / author.PACKER_PATH
            missing.unlink()
            with self.assertRaises(FileNotFoundError):
                self.execute(root, ['--check'])
            self.assertFalse(missing.exists())
            self.assertEqual((root / author.SOURCE_PATH).read_bytes(), self.generated[author.SOURCE_PATH])

    def test_default_writer_publishes_only_the_complete_generated_pair(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'examples/hia_bootstrap').mkdir(parents=True)
            result, record = self.execute(root, [])
            self.assertEqual(result, 0)
            self.assertIs(record['checked'], False)
            self.assertEqual(record['schema'], 'hepta.hia.direct-load-plan-author.v1')
            self.assertEqual(record['outputs'], {name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
                                                 for name, raw in self.generated.items()})
            self.assertEqual({p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()},
                             self.generated)

    def test_no_template_or_bound_override_is_accepted_by_cli(self):
        for arguments in (['--template', 'foreign'], ['--wire-bytes', '1'], ['--check=0']):
            with self.subTest(arguments=arguments), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                author.main(arguments)
            self.assertEqual(error.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
