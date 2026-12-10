"""Current installed proof and original complete caller remain separate domains."""
import ast
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_source_generation as history
from tools import hia_ndu_response_binding_successor as package_successor

ROOT = Path(__file__).resolve().parents[1]
_CURRENT_PACKAGE_PROFILE = json.loads((ROOT / package_successor.PROFILE).read_bytes())
CURRENT_PACKAGE_INPUTS = tuple(sorted({
    package_successor.SELF, package_successor.PROFILE,
    package_successor.retained.SELF, package_successor.retained.PROFILE,
    'docs/HIA_NATIVE_BORROWED_U64_CONSTRUCTION_V1.json',
    'tools/hia_release_package_support.py', 'docs/HIA_RELEASE_PACKAGE_SUPPORT_V1.json',
    _CURRENT_PACKAGE_PROFILE['construction']['path'],
    _CURRENT_PACKAGE_PROFILE['graph_relation']['path'],
    *_CURRENT_PACKAGE_PROFILE['retained_fixtures'],
    *_CURRENT_PACKAGE_PROFILE['source_relations'],
    *_CURRENT_PACKAGE_PROFILE['dependency_graph_relations'],
}))


class RetainedInstalledProofSourceTests(unittest.TestCase):
    def test_complete_original_methods_and_current_proof_are_both_preserved(self):
        captured = history.PhysicalHistory(ROOT, Path.read_bytes)
        physical = captured.capture(ROOT / history.RESOURCE_CALLER)
        old, review = history.retained_installed_proof_source_predecessor(captured, physical)
        self.assertEqual(history.pin(old), history.UNIFIED393_CURRENT[history.RESOURCE_CALLER])
        self.assertEqual(captured.captures[history.RESOURCE_CALLER], physical)
        self.assertNotEqual(physical, old)
        def methods(raw):
            return {(group.name, node.name): ast.dump(node, include_attributes=False)
                    for group in ast.parse(raw).body if isinstance(group, ast.ClassDef)
                    for node in group.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        # Keep the original proof-method assertions on its complete declared
        # predecessor; current package behavior has its own physical controls.
        proof_source, package_review = package_successor.consumer_predecessor(
            history.RESOURCE_CALLER, physical,
            lambda name: captured.capture(ROOT / name))
        self.assertTrue(package_review['complete_inverse_and_forward_replay_verified'])
        previous, current = methods(old), methods(proof_source)
        self.assertEqual(len(previous), 30)
        self.assertEqual({key: current[key] for key in previous}, previous)
        self.assertEqual(set(current) - set(previous), {
            ('AgentInstalledResourceTests', 'test_installed_final_image_is_independently_proved_and_actually_loaded')})
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        for field in ('physical_capture_rewritten', 'current_test_module_rewritten',
                      'current_product_execution_qualified', 'whole_native_stack_qualified'):
            self.assertIs(review[field], False)
        history._terminal_physical(captured)

    def test_complete_unified_group_keeps_actual_bytes_and_fixed_old_endpoints(self):
        captured = history.PhysicalHistory(ROOT, Path.read_bytes)
        sources, review = history._unified393_sources(captured, history.UNIFIED393_CURRENT)
        self.assertEqual({name: history.pin(raw) for name, raw in sources.items()}, history.UNIFIED393_PRIOR)
        self.assertEqual(review['complete_relation_current_sources'], history.UNIFIED393_CURRENT)
        self.assertEqual(review['complete_current_sources'][history.RESOURCE_CALLER],
                         history.pin((ROOT / history.RESOURCE_CALLER).read_bytes()))
        self.assertIsNotNone(review['current_installed_proof_source_relation'])
        self.assertEqual(review['original_131_source_domain_count'], 131)
        self.assertIs(review['current_product_execution_qualified'], False)
        self.assertIs(review['whole_native_stack_qualified'], False)
        history._terminal_physical(captured)

    def test_unknown_current_source_relation_engine_and_argument_are_refused(self):
        names = (history.RESOURCE_CALLER, history.INSTALLED_PROOF_SOURCE_FIXTURE,
                 history.ENGINE, *CURRENT_PACKAGE_INPUTS)
        with tempfile.TemporaryDirectory(prefix='hia-installed-proof-history-') as temporary:
            root = Path(temporary)
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
            current = (root / history.RESOURCE_CALLER).read_bytes()
            captured = history.PhysicalHistory(root, Path.read_bytes)
            with self.assertRaises(ValueError):
                history.retained_installed_proof_source_predecessor(captured, current + b'\n')
            for name in names:
                path = root / name
                original = path.read_bytes()
                with self.subTest(path=name):
                    path.write_bytes(original + b'\n')
                    try:
                        with self.assertRaises(ValueError):
                            history.retained_installed_proof_source_predecessor(
                                history.PhysicalHistory(root, Path.read_bytes),
                                (root / history.RESOURCE_CALLER).read_bytes())
                    finally:
                        path.write_bytes(original)

    def test_terminal_readback_rejects_equal_byte_inode_replacement(self):
        names = (history.RESOURCE_CALLER, history.INSTALLED_PROOF_SOURCE_FIXTURE,
                 history.ENGINE, *CURRENT_PACKAGE_INPUTS)
        with tempfile.TemporaryDirectory(prefix='hia-installed-proof-history-') as temporary:
            root = Path(temporary)
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
            captured = history.PhysicalHistory(root, Path.read_bytes)
            path = root / history.RESOURCE_CALLER
            history.retained_installed_proof_source_predecessor(captured, path.read_bytes())
            replacement = root / 'equal-bytes'
            replacement.write_bytes(path.read_bytes())
            os.replace(replacement, path)
            with self.assertRaises(ValueError):
                history._terminal_physical(captured)

    def test_new_relation_and_control_are_in_complete_source_and_sdist_inventories(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        from tests.test_hia_agent_installed_resources import SDIST_SUPPORT_FILES
        declarations = (ROOT / 'MANIFEST.in').read_text().splitlines()
        for name in (history.INSTALLED_PROOF_SOURCE_FIXTURE, __file__.removeprefix(str(ROOT) + '/')):
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertEqual(SDIST_SUPPORT_FILES.count(name), 1)
            self.assertEqual(declarations.count('include ' + name), 1)


if __name__ == '__main__':
    unittest.main()
