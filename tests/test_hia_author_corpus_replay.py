"""Keep frozen author inputs separate from the implementation under review."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from experiments.hia_author_tools import replay_compatibility as replay

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = json.loads((ROOT / 'experiments/hia_author_tools/compatibility.json').read_text())


class AuthorCorpusReplayTests(unittest.TestCase):
    def test_explicit_frozen_bytes_use_the_current_real_checker_and_author_tools(self):
        record = next(row for row in EVIDENCE['records']
                      if row[0] == 'examples/hia_bootstrap/bytesum.hepta')
        raw = (ROOT / record[0]).read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), record[1])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            current, frozen = root / 'current', root / 'frozen'
            for folder, content in ((current, raw + b'\n'), (frozen, raw)):
                path = folder / record[0]
                path.parent.mkdir(parents=True)
                path.write_bytes(content)
            with self.assertRaisesRegex(ValueError, 'source identity differs'):
                replay.check_record(record, current, EVIDENCE['default_scalar_refusal'], False, [])
            actual = replay.check_record(record, current, EVIDENCE['default_scalar_refusal'], False, [], frozen)
            self.assertEqual(actual['input_sha256'], record[1])
            self.assertEqual(actual['core_sha256'], record[4])
            self.assertEqual(actual['elf_sha256'], record[5])
            # A broken explicit corpus must not fall back to a usable source.
            (current / record[0]).write_bytes(raw)
            (frozen / record[0]).write_bytes(raw + b'\n')
            with self.assertRaisesRegex(ValueError, 'source identity differs'):
                replay.check_record(record, current, EVIDENCE['default_scalar_refusal'], False, [], frozen)

    def corpus_fixture(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.git(root, 'init', '--quiet')
        for name, value in (('user.name', 'Corpus regression fixture'),
                            ('user.email', 'fixture@example.invalid'),
                            ('commit.gpgsign', 'false'), ('core.hooksPath', '/dev/null')):
            self.git(root, 'config', name, value)
        raw = b'explicit test input bytes\n'
        (root / 'input.hepta').write_bytes(raw)
        self.git(root, 'add', 'input.hepta')
        self.git(root, 'commit', '--quiet', '-m', 'explicit frozen corpus fixture')
        head, tree = self.git(root, 'rev-parse', 'HEAD', 'HEAD^{tree}').decode().splitlines()
        evidence = {'upstream': {'commit': head, 'tree': tree},
                    'records': [['input.hepta', sha256(raw).hexdigest()]]}
        return root, evidence

    @staticmethod
    def git(root, *args):
        return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.PIPE, timeout=10)

    def test_same_tree_wrong_head_and_incomplete_inventory_are_rejected(self):
        root, evidence = self.corpus_fixture()
        self.assertEqual(replay.verify_corpus_source(root, evidence)['inputs'], 1)
        incomplete = dict(evidence, records=[])
        with self.assertRaisesRegex(ValueError, 'path inventory differs'):
            replay.verify_corpus_source(root, incomplete)
        self.git(root, 'commit', '--quiet', '--allow-empty', '-m', 'different source identity')
        with self.assertRaisesRegex(ValueError, 'checkout identity differs'):
            replay.verify_corpus_source(root, evidence)

    def test_hidden_dirty_input_cannot_reuse_the_git_identity(self):
        root, evidence = self.corpus_fixture()
        self.git(root, 'update-index', '--assume-unchanged', 'input.hepta')
        (root / 'input.hepta').write_bytes(b'different input bytes\n')
        self.assertEqual(self.git(root, 'status', '--porcelain'), b'')
        with self.assertRaisesRegex(ValueError, 'frozen source identity differs'):
            replay.verify_corpus_source(root, evidence)


if __name__ == '__main__':
    unittest.main()
