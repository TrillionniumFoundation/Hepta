"""Exact native input sets and fail-closed source fixture declarations."""
import ast
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch
from tools import hia_native_continuation_source as source

ROOT = Path(__file__).resolve().parents[1]


class NativeContinuationSourceTests(unittest.TestCase):
    def test_complete_original_stage38_inventory_is_eighteen(self):
        raw = (ROOT / source.ORIGINAL_TEST).read_bytes()
        self.assertEqual(len(source.original_ids(raw)), 18)
        tree = ast.parse(raw)
        owner = next(node for node in tree.body if isinstance(node, ast.ClassDef))
        method = next(node for node in owner.body if isinstance(node, ast.FunctionDef)
                      and node.name.startswith('test_'))
        owner.body.remove(method)
        with self.assertRaises(ValueError):
            source.original_ids(ast.unparse(tree).encode())

    def test_complete_catalogs_reject_duplicates_missing_and_redirected_members(self):
        cold = ['examples/hia_bootstrap/a.hepta', 'examples/hia_bootstrap/b.hepta']
        authority = {'schema': 'hepta.hia.native-source-authority.v1',
                     'paths': sorted([source.CONTRACT, *cold])}
        value = {'schema': 'hepta.hia.native-source-files.v1', 'mode': 'native_only', 'files': cold}
        self.assertEqual(source.complete_native(source.canonical(authority), source.canonical(value)),
                         (authority['paths'], cold))
        for change in ('duplicate', 'missing-contract', 'extra-cold', 'redirected'):
            a, b = deepcopy(authority), deepcopy(value)
            if change == 'duplicate':
                a['paths'].append(a['paths'][-1])
            elif change == 'missing-contract':
                a['paths'].remove(source.CONTRACT)
            elif change == 'extra-cold':
                b['files'].append('examples/hia_bootstrap/other.hepta')
            else:
                b['files'][0] = '../outside.hepta'
                a['paths'] = sorted([source.CONTRACT, *b['files']])
            with self.subTest(change=change), self.assertRaises(ValueError):
                source.complete_native(source.canonical(a), source.canonical(b))

    def test_pending_fixture_cannot_claim_a_selection(self):
        if source.PROFILE_PIN is None:
            self.assertEqual((ROOT / source.FIXTURE).read_bytes(), source.canonical(source.PENDING))
            with self.assertRaisesRegex(ValueError, 'has not been sealed'):
                source.SourceInputs()
        else:
            with patch.object(source, 'PROFILE_PIN', None):
                with self.assertRaisesRegex(ValueError, 'executing declaration'):
                    source.SourceInputs()

    def test_runtime_fixture_rebinding_is_refused(self):
        with patch.object(source, 'PROFILE_PIN', {'bytes': 0, 'sha256': '0' * 64}):
            with self.assertRaisesRegex(ValueError, 'executing declaration'):
                source.SourceInputs()

    def test_source_comparison_does_not_transfer_qualification(self):
        self.assertTrue(source.QUALIFICATION)
        self.assertTrue(all(value is False for value in source.QUALIFICATION.values()))
        self.assertEqual(source.BASE_HEAD, 'ad80d119f23ee2b2397df896daadff71a930fe84')

    def test_template_accepts_one_complete_binding_only(self):
        raw = (ROOT / source.SELF).read_bytes()
        self.assertEqual(source.template(raw).count(b'\nPROFILE_PIN = None\n'), 1)
        with self.assertRaises(ValueError):
            source.template(raw + b'\nPROFILE_PIN = None\n')


if __name__ == '__main__':
    unittest.main()
