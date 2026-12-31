"""Current entry-author interfaces; native CLI custody has separate fixtures."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import generate_hia_release_build_entry as release
from tools import generate_hia_worker_install_entry as worker
from tools import hia_worker_installation_declarations as declarations


class CurrentEntryAuthorTests(unittest.TestCase):
    def test_complete_release_policy_is_retained(self):
        self.assertEqual(sha256(release.POLICY_SOURCE.encode()).hexdigest(),
                         '1e79677406a97c7c60465def02c913a2c975100bc11b77c0f4497df884bdba0f')

    def test_complete_packer_helpers_are_retained(self):
        self.assertEqual(sha256(release.MINI_SOURCE.encode()).hexdigest(),
                         'e0a7ceeba8c2e645ac6983b5d89fbb00a8229eee3d2cea7a86b8bf10b12f1cc4')

    def test_complete_worker_policy_is_retained(self):
        self.assertEqual(sha256(worker.WORKER_FUNCTIONS.encode()).hexdigest(),
                         '49bdc7c8dd0bf071ed4a3aaec321184df7af59726f63128741820e529c137b2f')
        self.assertEqual(sha256(worker.HELP).hexdigest(),
                         'b9706a17579537bd0c5394fb87527a3854e58045944bb1ab3d92283bbfd341a5')

    def test_current_protocol_is_closed(self):
        self.assertEqual(declarations.PROTOCOLS, ('03',))
        selected = declarations.protocol('03')
        self.assertEqual((selected.number, selected.options_magic, selected.install_stem),
                         ('03', b'HIAWOP03', 'worker_install'))
        self.assertEqual(worker.policy_source(), worker.policy_source('03'))

    def test_unknown_and_nonstring_protocols_are_refused(self):
        for value in (None, True, 3, b'03', '3', '04', '45', ''):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    worker.policy_source(value)
                with self.assertRaises(ValueError):
                    worker.render(value)

    def test_legacy_word_load_has_exact_current_operation(self):
        for typ in ('readbuf', 'mutbuf'):
            source = f'def read(s:{typ}, at:u64) -> u64:\n    return word_load(s, at)\n'
            with self.subTest(typ=typ):
                legacy = release.document(source, 'probe')
                current = release.document(source.replace('word_load', 'load_word'), 'probe')
                self.assertEqual(legacy, current)
                operations = [op for f in legacy['functions'] for b in f['blocks'] for op in b['ops']]
                self.assertEqual(sum(op['op'] == 'buffer.load.u64.le' for op in operations), 1)

    def test_legacy_intrinsic_does_not_accept_scalar_buffer(self):
        with self.assertRaises((ValueError, TypeError, AssertionError)):
            release.document('def read(s:u64, at:u64) -> u64:\n    return word_load(s, at)\n', 'bad')

    def test_unknown_intrinsic_is_not_rewritten(self):
        with self.assertRaises(KeyError) as caught:
            release.document('def read(s:readbuf, at:u64) -> u64:\n    return word_load_unknown(s, at)\n', 'bad')
        self.assertEqual(caught.exception.args, ('word_load_unknown',))

    def test_constant_folding_and_argument_order_are_unchanged(self):
        old = 'def read(s:readbuf, at:u64) -> u64:\n    return word_load(s, at + (128 + 8))\n'
        current = 'def read(s:readbuf, at:u64) -> u64:\n    return load_word(s, at + 136)\n'
        self.assertEqual(release.document(old, 'probe'), release.document(current, 'probe'))

    def test_worker_projection_rejects_missing_preimage(self):
        with patch.object(release, 'POLICY_SOURCE', release.POLICY_SOURCE.replace('def advance(', 'def changed(')):
            with self.assertRaises((ValueError, KeyError, AssertionError)):
                worker.policy_source()

    def test_current_owner_alias_has_no_historical_protocol_import(self):
        source = Path(worker.__file__).read_text()
        tree = ast.parse(source)
        imports = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertIn('tools.hia_worker_installation_declarations', imports)
        self.assertNotIn('tools.hia_worker_protocols', imports)
        self.assertIn("b'hia-worker-install-owner\\0'", source)
        self.assertNotIn('selected.owner_executable', source)


if __name__ == '__main__':
    unittest.main()
