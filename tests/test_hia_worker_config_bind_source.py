"""Current configuration author controls; installed Worker semantics are separate."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools import generate_hia_worker_config_bind as author
from tools import generate_hia_worker_config_json as canonical_json
from tools import generate_hia_release_build_entry as current_renderer


class WorkerConfigSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outputs, cls.records = author.render()

    def test_complete_three_outputs(self):
        self.assertEqual(tuple(self.outputs), ('worker_config_bind', 'worker_config_json', 'worker_config_bind_packer'))
        self.assertTrue(all(type(raw) is bytes and raw for raw in self.outputs.values()))
        self.assertEqual([r['module'] for r in self.records], list(self.outputs))

    def test_json_has_one_current_source_author(self):
        self.assertIs(author.json_source, canonical_json.source_program)
        self.assertIs(author.config_document, canonical_json.document)

    def test_json_complete_bytes_equal_independent_current_generation(self):
        raw = render_assembly(canonical_json.document(canonical_json.source_program(), 'worker_config_json')).encode()
        self.assertEqual(self.outputs['worker_config_json'], raw)

    def test_existing_current_json_semantics_are_preserved(self):
        existing = canonical_json.ROOT / 'examples/hia_bootstrap/worker_config_json.hepta'
        self.assertEqual(self.outputs['worker_config_json'], existing.read_bytes())

    def test_policy_and_packer_use_current_streaming_renderer(self):
        self.assertIs(author.document, current_renderer.document)

    def test_every_complete_output_parses(self):
        for name, raw in self.outputs.items():
            with self.subTest(module=name):
                checked = assemble_program(raw)
                self.assertEqual(len(checked.sha256), 64)

    def fixture(self, root):
        folder = root / 'examples/hia_bootstrap'
        folder.mkdir(parents=True)
        for name, raw in self.outputs.items():
            (folder / (name + '.hepta')).write_bytes(raw)
        return folder

    def test_writer_publishes_all_three_actual_outputs(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); folder = root / 'examples/hia_bootstrap'; folder.mkdir(parents=True)
            with patch.object(author, 'ROOT', root), patch.object(author, 'render', return_value=(self.outputs, self.records)), redirect_stdout(StringIO()):
                author.main([])
            self.assertEqual({p.stem:p.read_bytes() for p in folder.iterdir()}, self.outputs)

    def test_readonly_check_keeps_complete_bytes_and_file_identity(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); folder = self.fixture(root)
            before = {p.name:(p.read_bytes(),p.stat().st_ino,p.stat().st_mtime_ns,p.stat().st_ctime_ns) for p in folder.iterdir()}
            with patch.object(author, 'ROOT', root), patch.object(author, 'render', return_value=(self.outputs, self.records)), redirect_stdout(StringIO()):
                author.main(['--check'])
            after = {p.name:(p.read_bytes(),p.stat().st_ino,p.stat().st_mtime_ns,p.stat().st_ctime_ns) for p in folder.iterdir()}
            self.assertEqual(after, before)

    def test_each_corrupt_output_is_rejected_without_repair(self):
        for module in self.outputs:
            with self.subTest(module=module), tempfile.TemporaryDirectory() as name:
                root=Path(name);folder=self.fixture(root);target=folder/(module+'.hepta')
                target.write_bytes(target.read_bytes()+b'\n')
                before={p.name:p.read_bytes() for p in folder.iterdir()}
                with patch.object(author,'ROOT',root),patch.object(author,'render',return_value=(self.outputs,self.records)),redirect_stdout(StringIO()):
                    with self.assertRaises(SystemExit):author.main(['--check'])
                self.assertEqual({p.name:p.read_bytes() for p in folder.iterdir()},before)

    def test_each_missing_output_is_rejected(self):
        for module in self.outputs:
            with self.subTest(module=module), tempfile.TemporaryDirectory() as name:
                root=Path(name);folder=self.fixture(root);target=folder/(module+'.hepta');target.unlink()
                with patch.object(author,'ROOT',root),patch.object(author,'render',return_value=(self.outputs,self.records)),redirect_stdout(StringIO()):
                    with self.assertRaises(FileNotFoundError):author.main(['--check'])
                self.assertFalse(target.exists())

    def test_unknown_cli_does_not_render_or_write(self):
        with patch.object(author,'render') as render, redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as caught:author.main(['--unreviewed'])
        self.assertEqual(caught.exception.code,2);render.assert_not_called()

    def test_writer_then_check_uses_the_same_complete_outputs(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);(root/'examples/hia_bootstrap').mkdir(parents=True)
            with patch.object(author,'ROOT',root),patch.object(author,'render',return_value=(self.outputs,self.records)),redirect_stdout(StringIO()):
                author.main([]);author.main(['--check'])
            for module,raw in self.outputs.items():self.assertEqual((root/'examples/hia_bootstrap'/(module+'.hepta')).read_bytes(),raw)


if __name__ == '__main__':unittest.main()
