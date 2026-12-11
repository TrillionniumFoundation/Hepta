"""Current package closure and complete retained public/final source controls."""
from pathlib import Path
import ast
from copy import deepcopy
import json
import subprocess
import unittest

from tools import hia_native_final_component_package as current

ROOT = Path(__file__).resolve().parents[1]


class NativeFinalComponentPackageTests(unittest.TestCase):
    def test_current_support_tuple_covers_actual_manifest_and_rejects_partial_inputs(self):
        from tests import hia_current_caller_input_profile as caller
        selected = current.Selection(ROOT)
        try:
            initial = current._caller_initial_support(selected)
            declared = current.manifest_names(selected.take(current.MANIFEST))
            resources = caller.resources(caller.roles(selected.take(caller.CONTRACT)))
            retained = tuple(name for name in initial if name not in current.native.RETIRED)
            additions = tuple(name for name in declared if name not in set(resources) | set(retained))
            actual = current.current_sdist_support(initial, additions)
            self.assertEqual(actual, retained + additions)
            self.assertEqual(len(actual), len(set(actual)))
            self.assertFalse(set(actual) & set(resources))
            self.assertEqual(set(actual) | set(resources), set(declared))
            self.assertFalse(set(actual) & set(current.native.RETIRED))
            for old, added in ((initial[:-1], additions), (initial, additions[:-1]),
                               (initial, additions + additions[:1])):
                with self.subTest(initial=len(old), additional=len(added)), self.assertRaises(ValueError):
                    current.current_sdist_support(old, added)
        finally:
            selected.verify()

    def test_prior_authoring_renames_are_separate_from_native_retirement(self):
        selected = current.Selection(ROOT)
        try:
            base = json.loads(selected.base_read('tests/fixtures/hia_current_caller_input_profile_v1.json'))
            names = current.manifest_names(selected.retained_read('public', current.MANIFEST))
            support, rows = current._caller_authoring_renames(selected, base, names)
            self.assertEqual(len(rows), 3)
            self.assertFalse({row['before'] for row in rows} & set(current.native.RETIRED))
            self.assertEqual(support['original_sdist_support'], base['original_sdist_support'])
            initial = current._caller_initial_support(selected)
            self.assertEqual(initial, current._caller_initial_support(selected, label='public'))
            self.assertEqual(set(initial) - set(base['original_sdist_support']),
                             {'examples/hia_bootstrap/worker_candidate_typed.hepta'})
            self.assertEqual(set(base['original_sdist_support']) - set(initial), set())
            for row in rows:
                self.assertIn(row['before'], base['additional_sdist_support'])
                self.assertNotIn(row['before'], support['additional_sdist_support'])
                self.assertIn(row['after'], support['additional_sdist_support'])
            changed = deepcopy(base)
            changed['additional_sdist_support'].remove(rows[0]['before'])
            with self.assertRaisesRegex(ValueError, 'exact public package member'):
                current._caller_authoring_renames(selected, changed, names)
            with self.assertRaisesRegex(ValueError, 'entire declared physical source domain'):
                current._source_epoch(selected)
        finally:
            selected.verify()

    def test_current_caller_selection_preserves_original_methods_and_cli_pin(self):
        selected = current.Selection(ROOT)
        try:
            name = 'tests/test_hia_agent_installed_resources.py'
            before, after = selected.retained_read('public', name), selected.take(name)
            def methods(raw):
                text = raw.decode()
                return {node.name: ast.get_source_segment(text, node)
                        for node in ast.parse(text).body if isinstance(node, ast.ClassDef)}
            self.assertEqual(methods(before), methods(after))
            old = b'SDIST_SUPPORT_FILES += additional_sdist_support()'
            new = (b'from tools.hia_native_final_component_package import current_sdist_support\n'
                   b'SDIST_SUPPORT_FILES = current_sdist_support(SDIST_SUPPORT_FILES, additional_sdist_support())')
            self.assertEqual(before.count(old), 1)
            old_setup = b'AgentInstalledResourceSourceTests.setUp = retained_resource_role_setup(globals())'
            new_setup = (
                b'from tests.hia_native_final_resource_binding_scope import current_source_binding_setup\n'
                b'AgentInstalledResourceSourceTests.setUp = current_source_binding_setup(globals(), retained_resource_role_setup)')
            self.assertEqual(before.count(old_setup), 1)
            self.assertEqual(after, before.replace(old, new, 1).replace(old_setup, new_setup, 1))
            assembly = 'tools/hia_cli_assembly_source_history.py'
            declaration = lambda raw: next(line for line in raw.splitlines()
                                          if line.startswith(b'NATIVE_CAPTURE_PIN = '))
            self.assertEqual(declaration(selected.take(assembly)),
                             declaration(selected.retained_read('public', assembly)))
            helper = 'tests/hia_current_caller_input_profile.py'
            actual = selected.take(helper)
            self.assertEqual(current.original_public_caller_source(ROOT, actual, selected.take),
                             selected.retained_read('public', helper))
            with self.assertRaises(ValueError):
                current.original_public_caller_source(ROOT, actual + b'\n', selected.take)
        finally:
            selected.verify()

    def test_current_1878_and_unchanged_historical_1934_domains_are_both_checked(self):
        value = current.profile(ROOT)
        self.assertEqual(value['current']['native_source_count'], 1878)
        self.assertEqual(value['current']['cold_source_count'], 1877)
        self.assertEqual(value['current']['sidecar_complete_predecessors'], 5)
        self.assertEqual(value['current']['sidecar_support_count'], 20)
        self.assertEqual(value['current']['integrated_component_support_count'], 12)
        self.assertEqual(value['current']['additional_audit_support_count'], 6)
        self.assertEqual(value['current']['complete_historical_domains'], {
            'final': {'complete_relations': 17, 'absent_historical_sources': 0},
            'public': {'complete_relations': 130, 'absent_historical_sources': 58},
        })
        retained = value['retained_public_profile']
        self.assertEqual(retained['native_state']['authority_count'], 1934)
        self.assertEqual(retained['native_state']['cold_source_count'], 1933)
        self.assertEqual(value['retained_public_profile_pin'], current.public.PROFILE_PIN)
        self.assertEqual(value['qualification'], current.QUALIFICATION)
        self.assertTrue(all(flag is False for flag in value['qualification'].values()))
        self.assertGreater(value['observed_current_sources'], 1878)

    def test_all_named_complete_predecessors_match_original_git_objects(self):
        selected = current.Selection(ROOT)
        try:
            for label, row in selected.history['domains'].items():
                names = sorted(set(row['relations']) | set(row['absent']))
                for name in names:
                    with self.subTest(domain=label, path=name):
                        actual = selected.retained_read(label, name)
                        original = subprocess.check_output([
                            'git', '--no-replace-objects', '-C', str(ROOT), 'show',
                            row['git']['head'] + ':' + name])
                        self.assertEqual(actual, original)
                        if name in row['absent']:
                            self.assertFalse((ROOT / name).exists())
            caller = 'tests/hia_current_caller_input_profile.py'
            self.assertEqual(current.pin(selected.retained_read('final', caller)), {
                'bytes': 18509,
                'sha256': '79f735987294b5c1fb4a6d13779dbe7480dc76c198c58f70070e183143eb9d24'})
            self.assertNotEqual(selected.take(caller), selected.retained_read('final', caller))
        finally:
            selected.verify()

    def test_changed_physical_callbacks_and_unknown_history_requests_refuse(self):
        for name in (current.MANIFEST, current.INVENTORY, current.PROFILE, current.AUTHOR):
            def changed(path):
                raw = (ROOT / path).read_bytes()
                return raw + b'\n' if path == name else raw
            with self.subTest(path=name), self.assertRaises(ValueError):
                current.Selection(ROOT, changed)
        name = 'examples/hia_bootstrap/generation_sidecar_generator_capability_owner.hepta'
        def changed_source(path):
            raw = (ROOT / path).read_bytes()
            return raw + b'\n' if path == name else raw
        selected = current.Selection(ROOT, changed_source)
        with self.assertRaises(ValueError):
            selected.retained_read('public', name)
        with self.assertRaises(ValueError):
            selected.retained_read('unregistered', name)
        with self.assertRaises(ValueError):
            selected.retained_read('public', '../unregistered')
        selected.physical.verify()

    def test_original_public_profile_and_native_production_remain_distinct(self):
        with self.assertRaisesRegex(ValueError, 'complete audit manifest endpoint differs'):
            current.public.profile(lambda name: (ROOT / name).read_bytes())
        with self.assertRaisesRegex(ValueError, 'E_HIA_COMPONENT_NATIVE_PRODUCTION_HOLD'):
            current.require_current_native_production(ROOT)
        selected = current.Selection(ROOT)
        try:
            for name, row in selected.history['registration'].items():
                before = selected.base_read(name)
                actual = selected.take(name)
                self.assertEqual(current.splices.project(before, row, reverse=False), actual)
                self.assertEqual(current.splices.project(actual, row, reverse=True), before)
            self.assertEqual(current.compose_registration(selected.registration_before),
                             {name: selected.take(name) for name in current.REGISTRATION})
        finally:
            selected.verify()


if __name__ == '__main__':
    unittest.main()
