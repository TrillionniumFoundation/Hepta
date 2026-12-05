"""Complete historical replay and current independent resource custody controls."""
import ast
import copy
from hashlib import sha256
from pathlib import Path
import stat
import unittest
from zipfile import ZipInfo

from tests import hia_installed_resource_history as history

ROOT = Path(__file__).resolve().parents[1]


class InstalledResourceHistoryTests(unittest.TestCase):
    def test_current_source_replays_complete_current_and_historical_predecessors(self):
        raw = (ROOT / history.PATH).read_bytes()
        value = history.current_records(ROOT)
        current = value['current_caller_relation']
        self.assertEqual(history.pin(raw), current['current'])
        prior = history.current_predecessor(history.PATH, raw, root=ROOT)
        self.assertEqual(history.pin(prior), current['original'])
        self.assertEqual(history.pin(prior), {
            'bytes': 74769,
            'sha256': '03ef282856ab2f587a120a4b7e38e55c78c5f74d29dcd3a37716cdf54f8b09da'})
        original = history.historical_source(raw, root=ROOT)
        fixed = history.records(ROOT)
        self.assertEqual(history.pin(original), fixed['relations'][-1]['current'])
        middle = history._reverse(original, fixed['relations'][-1])
        self.assertEqual(history.pin(middle), fixed['relations'][0]['current'])
        reference = history.reference_source(history.PATH, original, root=ROOT)
        self.assertEqual(reference, history.reference_source(history.PATH, middle, root=ROOT))
        self.assertEqual(history.pin(reference), fixed['reference_current'])
        after = (b"        build('wheel',['-m','pip','wheel', '--no-index','--no-deps','--no-build-isolation',\n"
                 b"                       '--config-settings','hia.reference-wheel=true','--wheel-dir',cls.folder/'wheels',archive])\n")
        before = (b"        build('wheel',['-m','pip','wheel', '--no-index','--no-deps','--no-build-isolation','--wheel-dir',cls.folder/'wheels',archive])\n")
        self.assertEqual(reference.count(after), 1)
        earliest = reference.replace(after, before, 1)
        self.assertEqual(len(earliest), 74950)
        self.assertEqual(sha256(earliest).hexdigest(),
                         '5e0db72475d8aa67bdc94d3e7866f0765d9e712711eaf3df0796416b80181d8f')

    def test_all_thirty_methods_remain_and_twenty_eight_are_unchanged(self):
        raw = (ROOT / history.PATH).read_bytes()
        original = history.historical_source(raw, root=ROOT)

        def methods(source):
            return {(cls.name, node.name): ast.dump(node, include_attributes=False)
                    for cls in ast.parse(source).body if isinstance(cls, ast.ClassDef)
                    for node in cls.body if isinstance(node, ast.FunctionDef)}

        prior = history.binding_predecessor(history.PATH, raw, root=ROOT)
        self.assertEqual(history.pin(prior), {
            'bytes': 100284,
            'sha256': 'dc2e2675f879617d927fcd62fa9ec7231213ae9fe9220f1d2df609a9c68d94a3'})
        old, new = methods(original), methods(prior)
        self.assertEqual(set(old), set(new))
        self.assertEqual(len(old), 30)
        self.assertEqual({name for name in old if old[name] != new[name]}, {
            ('AgentInstalledResourceTests', 'setUpClass'),
            ('AgentInstalledResourceTests', 'test_wheel_resources_are_exact_and_worker_identity_matches_source')})
        self.assertEqual(sum(old[name] == new[name] for name in old), 28)
        actual = methods(raw)
        self.assertEqual(set(actual), set(old))
        expected_changes = {
            ('AgentInstalledResourceSourceTests', 'test_complete_source_binding_map_matches_each_actual_runtime_bridge'),
            ('AgentInstalledResourceTests', 'setUpClass'),
            ('AgentInstalledResourceTests', 'test_wheel_resources_are_exact_and_worker_identity_matches_source')}
        self.assertEqual({name for name in old if old[name] != actual[name]}, expected_changes)
        self.assertEqual({name for name in new if new[name] != actual[name]}, expected_changes)
        self.assertEqual(sum(old[name] == actual[name] for name in old), 27)
        installed = ('AgentInstalledResourceTests', 'test_all_native_Source_bindings_are_actual_installed_package_bytes')
        self.assertEqual(actual[installed], new[installed])
        self.assertEqual(actual[installed], old[installed])

    def test_unreviewed_whole_sources_and_fixed_fixtures_are_not_admitted(self):
        raw = (ROOT / history.PATH).read_bytes()
        for changed in (raw + b'# unreviewed change\n', raw[:-1], b'X' + raw[1:]):
            self.assertEqual(history.current_predecessor(history.PATH, changed, root=ROOT), changed)
            self.assertEqual(history.reference_source(history.PATH, changed, root=ROOT), changed)
            self.assertEqual(history.binding_predecessor(history.PATH, changed, root=ROOT), changed)
        self.assertEqual(history.current_predecessor('another.py', raw, root=ROOT), raw)
        self.assertEqual(history.reference_source('another.py', raw, root=ROOT), raw)
        self.assertEqual(history.binding_predecessor('another.py', raw, root=ROOT), raw)
        with self.assertRaises(ValueError):
            history._parse((ROOT / history.FIXTURE).read_bytes() + b'\n')
        with self.assertRaises(ValueError):
            history._current((ROOT / history.CURRENT_FIXTURE).read_bytes() + b'\n')

    def test_boolean_or_unreviewed_splice_offsets_refuse(self):
        raw = (ROOT / history.PATH).read_bytes()
        relation = history.current_records(ROOT)['current_caller_relation']
        for offset in (True, False, -1, 1 << 30):
            changed = copy.deepcopy(relation)
            changed['splices'][0]['offset'] = offset
            with self.assertRaises(ValueError):
                history._reverse(raw, changed)
        binding = history.current_records(ROOT)['binding_caller_relation']
        for offset in (True, False, -1, 1 << 30):
            changed = copy.deepcopy(binding)
            changed['splices'][0]['offset'] = offset
            with self.assertRaises(ValueError):
                history._reverse(raw, changed)
        changed = copy.deepcopy(relation)
        changed['splices'][0]['before'] += '# hidden change\n'
        with self.assertRaises(ValueError):
            history._reverse(raw, changed)

    def test_terminal_fixture_and_physical_source_mutation_refuse(self):
        raw = (ROOT / history.PATH).read_bytes()
        for target in (history.CURRENT_FIXTURE, history.PATH):
            calls = {}

            def take(path):
                data = path.read_bytes()
                calls[path] = calls.get(path, 0) + 1
                return data + b' ' if path == ROOT / target and calls[path] > 1 else data

            with self.assertRaises(ValueError):
                history.current_predecessor(history.PATH, raw, root=ROOT, take=take)
        with self.assertRaises(ValueError):
            history.current_predecessor(history.PATH, raw, root=ROOT,
                take=lambda path: raw + b' ' if path == ROOT / history.PATH else path.read_bytes())

        helper = 'tests/hia_native_resource_bindings.py'
        for target in (history.CURRENT_FIXTURE, history.PATH, helper):
            calls = {}

            def take(path):
                data = path.read_bytes()
                calls[path] = calls.get(path, 0) + 1
                return data + b' ' if path == ROOT / target and calls[path] > 1 else data

            with self.assertRaises(ValueError):
                history.binding_predecessor(history.PATH, raw, root=ROOT, take=take)
        for target in (history.PATH, helper):
            with self.assertRaises(ValueError):
                history.binding_predecessor(history.PATH, raw, root=ROOT,
                    take=lambda path: path.read_bytes() + b' ' if path == ROOT / target
                                      else path.read_bytes())

    def test_current_producers_retain_original_domain_and_cover_complete_new_domain(self):
        original = history.records(ROOT)
        current = history.current_records(ROOT)['inventory']
        baseline = set(current['baseline']['names'])
        sources, images, actual = history.reviewed_inventory(ROOT, baseline)
        self.assertEqual(len(original['legacy_domain']['names']), 261)
        self.assertEqual(len(original['reviewed_additional']['names']), 29)
        self.assertTrue(set(original['legacy_domain']['names']) <= baseline)
        self.assertEqual(len(baseline), 407)
        self.assertEqual(len(sources), 104)
        self.assertEqual(len(set(sources)), 104)
        self.assertEqual(len(images), 5)
        self.assertEqual(len(actual), 494)
        self.assertEqual(actual, set(current['complete']['names']))
        self.assertEqual(len(actual - baseline), 87)
        self.assertEqual(len(current['ndu_fixed_sources']), 91)
        self.assertEqual(len(current['ndu_native_members']), 8)
        self.assertEqual(tuple(images[:3]), tuple(original['reviewed_additional']['assembly']))
        prior = history.current_records(ROOT)['word_inventory_successor']['previous_inventory']
        self.assertEqual(len(prior['baseline']['names']), 406)
        self.assertEqual(len(prior['complete']['names']), 493)
        word = 'examples/hia_bootstrap/service_bootstrap_word.hepta'
        self.assertEqual(baseline - set(prior['baseline']['names']), {word})
        self.assertEqual(actual - set(prior['complete']['names']), {word})
        self.assertTrue(set(prior['baseline']['names']) <= baseline)
        self.assertTrue(set(prior['complete']['names']) <= actual)
        self.assertTrue(set(original['legacy_domain']['names']) <= set(prior['baseline']['names']))
        for changed in (b' ', b'# producer changed\n'):
            with self.assertRaises(ValueError):
                history.reviewed_inventory(ROOT, baseline,
                    take=lambda path: path.read_bytes() + changed
                        if path == ROOT / 'hepta/hia_agent_contract.py' else path.read_bytes())

    def test_missing_or_unreviewed_baseline_still_refuses(self):
        baseline = set(history.current_records(ROOT)['inventory']['baseline']['names'])
        for changed in (baseline - {min(baseline)}, baseline | {'unreviewed-extra.bin'},
                        set(history.records(ROOT)['legacy_domain']['names'])):
            with self.assertRaises(ValueError):
                history.reviewed_inventory(ROOT, changed)

    def test_native_ndu_source_or_contract_mutation_refuses(self):
        inventory = history.current_records(ROOT)['inventory']
        baseline = set(inventory['baseline']['names'])
        for name in ('examples/hia_bootstrap/ndu_evaluator.hepta',
                     'docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json'):
            with self.subTest(path=name):
                def take(path):
                    data = path.read_bytes()
                    return data + b' ' if path == ROOT / name else data
                with self.assertRaises(ValueError):
                    history.reviewed_inventory(ROOT, baseline, take=take)

    def test_source_packaging_hook_cannot_add_an_unreviewed_member(self):
        baseline = set(history.current_records(ROOT)['inventory']['baseline']['names'])
        name = 'tools/hia_ndu_package.py'
        raw = (ROOT / name).read_bytes()
        tree = ast.parse(raw)
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                        and node.name == 'source_members')
        lines = raw.splitlines(keepends=True)
        last = function.body[-1]
        self.assertIsInstance(last, ast.Return)
        lines[last.lineno - 1:last.end_lineno] = [
            b"    result['hepta/_data/unreviewed-extra.bin'] = b'unreviewed'\n",
            b'    return result\n']
        changed = b''.join(lines)
        with self.assertRaises(ValueError):
            history.reviewed_inventory(ROOT, baseline,
                take=lambda path: changed if path == ROOT / name else path.read_bytes())

    def test_ndu_archive_type_special_bits_and_permissions_remain_exact(self):
        for mode in (0o400, 0o500):
            info = ZipInfo('hepta/_hia_ndu_evaluator.elf')
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | mode) << 16
            history._ndu_member_metadata(info, mode)
            for changed in (stat.S_IFLNK | mode, stat.S_IFREG | stat.S_ISUID | mode,
                            stat.S_IFREG | stat.S_ISGID | mode, stat.S_IFREG | mode | 0o002):
                info.external_attr = changed << 16
                with self.assertRaises(ValueError):
                    history._ndu_member_metadata(info, mode)
            info.external_attr = ((stat.S_IFREG | mode) << 16) | 1
            with self.assertRaises(ValueError):
                history._ndu_member_metadata(info, mode)
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.create_system = 0
            with self.assertRaises(ValueError):
                history._ndu_member_metadata(info, mode)

    def test_existing_component_entry_preserves_the_unchanged_shared_history(self):
        from tests import hia_component_authoring_history as component
        from tests import hia_installed_distribution_history as installed
        raw = (ROOT / history.PATH).read_bytes()
        baseline = history.current_predecessor(history.PATH, raw, root=ROOT)
        self.assertEqual(component.predecessor(history.PATH, raw, root=ROOT), baseline)
        self.assertEqual(installed.predecessor(history.PATH, raw, root=ROOT),
                         installed.predecessor(history.PATH, baseline, root=ROOT))
        self.assertEqual(history.pin((ROOT / 'tests/hia_installed_distribution_history.py').read_bytes()), {
            'bytes': 5991,
            'sha256': '383bb1438318495782d0112349fe1be7284b7034093949f394cf658aba787fdb'})

    def test_scoped_component_projection_restores_the_complete_old_reader(self):
        raw = (ROOT / history.COMPONENT_PATH).read_bytes()
        prior = history.component_authoring_predecessor(history.COMPONENT_PATH, raw, root=ROOT)
        self.assertEqual(history.pin(prior), {
            'bytes': 8216,
            'sha256': '123e60ae86247238f758979f0022aefbbe584835afad19a43e9410f9c7b371f3'})
        for changed in (raw + b'# unknown\n', raw[:-1], b'X' + raw[1:]):
            self.assertEqual(history.component_authoring_predecessor(
                history.COMPONENT_PATH, changed, root=ROOT), changed)
        with self.assertRaises(ValueError):
            history.component_authoring_predecessor(history.COMPONENT_PATH, raw, root=ROOT,
                take=lambda path: path.read_bytes() + b' ' if path == ROOT / history.COMPONENT_FIXTURE
                                  else path.read_bytes())
        with self.assertRaises(ValueError):
            history.component_authoring_predecessor(history.COMPONENT_PATH, raw, root=ROOT,
                take=lambda path: raw + b' ' if path == ROOT / history.COMPONENT_PATH
                                  else path.read_bytes())


class SupportSourceClosureTests(unittest.TestCase):
    def test_support_addition_keeps_every_prior_method_and_fixed_source_endpoint(self):
        from tools import hia_source_support_history as support
        from tests.test_hia_agent_installed_resources import SDIST_SUPPORT_FILES
        raw = (ROOT / support.CALLER).read_bytes()
        prior = support.predecessor(raw)
        self.assertEqual(history.pin(prior), {
            'bytes': 104564,
            'sha256': '4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df'})
        self.assertEqual(len(support.ADDITIONAL_SUPPORT), 7)
        self.assertEqual(len(set(support.ADDITIONAL_SUPPORT)), 7)
        self.assertTrue(set(support.ADDITIONAL_SUPPORT) <= set(SDIST_SUPPORT_FILES))
        methods = lambda source: [ast.dump(node, include_attributes=False)
                                  for node in ast.walk(ast.parse(source))
                                  if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        self.assertEqual(methods(raw), methods(prior))
        frozen = history._current((ROOT / history.CURRENT_FIXTURE).read_bytes())
        self.assertEqual(frozen['current_caller_relation']['current'], history.pin(prior))
        self.assertEqual(history.current_records(ROOT)['support_registration_successor']['retained_current'],
                         history.pin(prior))

    def test_returned_support_review_cannot_rewrite_its_source_authority(self):
        from tools import hia_source_support_history as support
        original = copy.deepcopy(support.RELATION)
        review = history.current_records(ROOT)['support_registration_successor']
        try:
            review['physical_current']['sha256'] = '0' * 64
            review['retained_current']['bytes'] = 0
            self.assertEqual(support.RELATION, original)
            again = history.current_records(ROOT)['support_registration_successor']
            self.assertEqual(again['physical_current'], original['current'])
            self.assertEqual(again['retained_current'], original['original'])
            raw = (ROOT / support.CALLER).read_bytes()
            self.assertEqual(history.pin(support.predecessor(raw)), original['original'])
        finally:
            support.RELATION.clear()
            support.RELATION.update(original)

    def test_unknown_registration_bytes_cannot_acquire_the_reviewed_predecessor(self):
        from tools import hia_source_support_history as support
        raw = (ROOT / support.CALLER).read_bytes()
        for changed in (raw[:-1], raw + b'\n', b'X' + raw[1:], support.predecessor(raw),
                        raw.decode(), bytearray(raw), None):
            with self.subTest(kind=type(changed).__name__), self.assertRaises(ValueError):
                support.predecessor(changed)
        helper = (ROOT / support.SELF).read_bytes()
        support.verify_executed_source(helper)
        for changed in (helper + b'\n', helper[:-1], bytearray(helper)):
            with self.assertRaises(ValueError):
                support.verify_executed_source(changed)

    def test_proof_addition_reaches_the_same_complete_original_component_authority(self):
        import json
        from tests import hia_component_authoring_history as component
        from tests import hia_native_transport_worker_successor as delivery
        from tests.hia_store_delivery_successor import reverse_exact
        from tools import hia_agent_proof_source_history as proof
        raw = (ROOT / proof.CALLER).read_bytes()
        prior = component.predecessor(proof.CALLER, raw, root=ROOT)
        self.assertEqual(history.pin(raw), proof.CURRENT)
        self.assertEqual(history.pin(prior), proof.PRIOR)
        frozen = (ROOT / delivery.COMPONENT_FIXTURE).read_bytes()
        self.assertEqual(sha256(frozen).hexdigest(), delivery.COMPONENT_FIXTURE_SHA256)
        original = '0a9a3feb8444d33ec97afb4259a847cd6b738fc3a77cf07980b4772096c112a6'
        record = json.loads(frozen)['files'][proof.CALLER][original]
        restored = reverse_exact(prior, record, {'bytes': 23396, 'sha256': original})
        self.assertEqual(history.pin(restored), {'bytes': 23396, 'sha256': original})
        self.assertEqual((ROOT / proof.CALLER).read_bytes(), raw)

    def test_each_current_helper_and_caller_is_reread_after_predecessor_selection(self):
        from tests import hia_component_authoring_history as component
        from tools import hia_agent_proof_source_history as proof
        from tools import hia_source_support_history as support
        for module in (proof, support):
            raw = (ROOT / module.CALLER).read_bytes()
            for name in (module.SELF, module.CALLER):
                calls = {}
                def take(path):
                    data = path.read_bytes()
                    calls[path] = calls.get(path, 0) + 1
                    return data + b'\n' if path == ROOT / name and calls[path] > 1 else data
                with self.subTest(path=name), self.assertRaises(ValueError):
                    component.predecessor(module.CALLER, raw, root=ROOT, take=take)


if __name__ == '__main__':
    unittest.main()
