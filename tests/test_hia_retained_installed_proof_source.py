"""Current installed proof and original complete caller remain separate domains."""
import ast
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_source_generation as history

ROOT = Path(__file__).resolve().parents[1]


class RetainedInstalledProofSourceTests(unittest.TestCase):
    def setUp(self):
        # The unchanged original inode control intentionally copies only its
        # three historical inputs.  Give that method an authenticated D data
        # fixture; complete current-source custody has separate controls below.
        if self._testMethodName == 'test_terminal_readback_rejects_equal_byte_inode_replacement':
            from unittest.mock import patch
            merged = history.merged_source_reader(ROOT)
            if merged is None:
                raise ValueError('retained inode control requires a reviewed current source')
            scope = self.enterContext(merged.retained_source_root(
                ROOT, names=(history.RESOURCE_CALLER,
                             history.INSTALLED_PROOF_SOURCE_FIXTURE, history.ENGINE)))
            self.enterContext(patch(__name__ + '.ROOT', scope[0]))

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
        previous, current = methods(old), methods(physical)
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
        names = (history.RESOURCE_CALLER, history.INSTALLED_PROOF_SOURCE_FIXTURE, history.ENGINE)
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
        names = (history.RESOURCE_CALLER, history.INSTALLED_PROOF_SOURCE_FIXTURE, history.ENGINE)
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


class CurrentInstalledProofSourceCustodyTests(unittest.TestCase):
    @staticmethod
    def input_names():
        from tools import hia_merge_source_history as merged
        return (history.RESOURCE_CALLER, history.INSTALLED_PROOF_SOURCE_FIXTURE,
                history.ENGINE, history.SELF, merged.SELF, merged.FIXTURE)

    def setUp(self):
        from tools import hia_merge_source_history as merged
        self.merged = merged
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(
            prefix='hia-current-installed-proof-source-')))
        for name in self.input_names():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
            path.chmod((ROOT / name).stat().st_mode & 0o777)
        # Every negative case first proves that its complete current group
        # actually passes.  Missing inputs cannot make a negative vacuous.
        self.admit()

    def admit(self, *, take=Path.read_bytes):
        captured = history.PhysicalHistory(self.root, take)
        physical = (self.root / history.RESOURCE_CALLER).read_bytes()
        old, review = history.retained_installed_proof_source_predecessor(captured, physical)
        self.assertEqual(history.pin(old), history.UNIFIED393_CURRENT[history.RESOURCE_CALLER])
        self.assertEqual(captured.captures[history.RESOURCE_CALLER], physical)
        history._terminal_physical(captured)
        return captured, old, review

    def test_current_complete_chain_keeps_both_whole_file_endpoints_separate(self):
        captured, old, review = self.admit()
        actual = (self.root / history.RESOURCE_CALLER).read_bytes()
        fixed = json.loads((self.root / history.INSTALLED_PROOF_SOURCE_FIXTURE).read_bytes())
        document = self.merged.relation((self.root / self.merged.FIXTURE).read_bytes())
        prior = self.merged.predecessor(actual, document['entries'][history.RESOURCE_CALLER])
        self.assertNotEqual(actual, prior)
        self.assertNotEqual(prior, old)
        self.assertEqual(review['complete_physical_current'], history.pin(actual))
        self.assertEqual(review['complete_proof_relation_current'], history.pin(prior))
        self.assertEqual(review['current_git_blob'], self.merged._identity(actual)['git_blob'])
        self.assertEqual(review['proof_relation_current_git_blob'], fixed['current_git_blob'])
        self.assertTrue(review['current_to_proof_relation_replay_verified'])
        nested = review['current_source_data_relation']
        self.assertEqual(set(nested['caller_expected_sources']), {
            history.RESOURCE_CALLER, history.INSTALLED_PROOF_SOURCE_FIXTURE, history.ENGINE})
        self.assertEqual(set(nested['complete_file_relations']), {history.RESOURCE_CALLER})
        for name in self.input_names():
            self.assertEqual(captured.captures[name], (self.root / name).read_bytes())
        for field in ('physical_capture_rewritten', 'current_test_module_rewritten',
                      'current_product_execution_qualified', 'whole_native_stack_qualified'):
            self.assertIs(review[field], False)
        # A direct, complete D data fixture keeps the original return shape.
        (self.root / history.RESOURCE_CALLER).write_bytes(prior)
        d_history, d_old, d_review = self.admit()
        self.assertEqual(d_old, old)
        self.assertNotIn('current_source_data_relation', d_review)
        self.assertNotIn('complete_proof_relation_current', d_review)
        self.assertEqual(d_review['current_git_blob'], fixed['current_git_blob'])

    def test_complete_current_group_refuses_missing_or_changed_reader_inputs(self):
        for name in (history.SELF, self.merged.SELF, self.merged.FIXTURE):
            path = self.root / name
            raw, mode = path.read_bytes(), path.stat().st_mode & 0o777
            for action in ('missing', 'changed'):
                with self.subTest(path=name, action=action):
                    if action == 'missing':
                        path.unlink()
                    else:
                        path.write_bytes(raw + b'\n')
                    try:
                        with self.assertRaises(ValueError):
                            self.admit()
                    finally:
                        path.write_bytes(raw)
                        path.chmod(mode)
                    self.admit()

    def test_complete_current_terminal_refuses_equal_inode_bytes_and_mode_changes(self):
        for name in self.input_names():
            path = self.root / name
            for action in ('equal_byte_inode', 'mode'):
                with self.subTest(path=name, action=action):
                    captured, _, _ = self.admit()
                    raw, mode = path.read_bytes(), path.stat().st_mode & 0o777
                    try:
                        if action == 'equal_byte_inode':
                            replacement = self.root / 'replacement'
                            replacement.write_bytes(raw)
                            replacement.chmod(mode)
                            os.replace(replacement, path)
                        else:
                            path.chmod(mode ^ 0o100)
                        with self.assertRaises(ValueError):
                            history._terminal_physical(captured)
                    finally:
                        path.chmod(mode)
                    self.admit()

    def test_final_nested_callback_rejects_old_authority_and_outer_metadata_relabelling(self):
        for target in (history.INSTALLED_PROOF_SOURCE_FIXTURE, history.ENGINE):
            path = self.root / target
            original = path.read_bytes()
            holder, counts = {}, {}
            def take(selected):
                name = selected.relative_to(self.root).as_posix()
                counts[name] = counts.get(name, 0) + 1
                if name == self.merged.SELF and counts[name] == 3:
                    changed = original + b'\n'
                    path.write_bytes(changed)
                    captured = holder['history']
                    info = path.stat()
                    captured.captures[target] = changed
                    captured._initial[target] = (changed, info.st_mode & 0o777)
                    captured._identities[target] = (info.st_dev, info.st_ino)
                    holder['fired'] = True
                return selected.read_bytes()
            with self.subTest(path=target):
                self.admit()
                captured = history.PhysicalHistory(self.root, take)
                holder['history'] = captured
                try:
                    with self.assertRaises(ValueError):
                        history.retained_installed_proof_source_predecessor(
                            captured, (self.root / history.RESOURCE_CALLER).read_bytes())
                    self.assertTrue(holder.get('fired'))
                finally:
                    path.write_bytes(original)
                self.admit()

    def test_final_nested_callback_rejects_outer_capture_owner_replacement(self):
        for action in ('capture_owners', 'root', 'take', 'prior_owners', 'prior_contents'):
            holder, counts = {}, {}
            def take(selected):
                name = selected.relative_to(self.root).as_posix()
                counts[name] = counts.get(name, 0) + 1
                if name == self.merged.SELF and counts[name] == 3:
                    captured = holder['history']
                    if action == 'capture_owners':
                        captured.captures = dict(captured.captures)
                        captured._initial = dict(captured._initial)
                        captured._identities = dict(captured._identities)
                    elif action == 'root':
                        captured.root = Path(str(captured.root))
                    elif action == 'take':
                        captured.take = Path.read_bytes
                    elif action == 'prior_owners':
                        captured.prior_sources = dict(captured.prior_sources)
                        captured._prior = dict(captured._prior)
                    else:
                        captured.prior_sources['unreviewed-prior'] = b'unreviewed'
                        captured._prior['unreviewed-prior'] = b'unreviewed'
                    holder['fired'] = True
                return selected.read_bytes()
            with self.subTest(action=action):
                self.admit()
                captured = history.PhysicalHistory(self.root, take)
                holder['history'] = captured
                with self.assertRaises(ValueError):
                    history.retained_installed_proof_source_predecessor(
                        captured, (self.root / history.RESOURCE_CALLER).read_bytes())
                self.assertTrue(holder.get('fired'))
                self.admit()


if __name__ == '__main__':
    unittest.main()
