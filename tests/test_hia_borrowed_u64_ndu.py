"""Current NDU identities, complete retained relations, and physical custody."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tests import hia_installed_resource_history as history
from tools import hia_borrowed_u64_ndu as successor
from tools import hia_ndu_binding_successor as strict_binding

ROOT = Path(__file__).resolve().parents[1]


class BorrowedU64NduPackageTests(unittest.TestCase):
    def test_current_inventory_retains_all_names_and_advances_exactly_four_identities(self):
        previous_sources, previous = history.ndu_compiler_predecessor_inputs(ROOT)
        # This assertion retains the exact borrowed-u64 inventory endpoint.
        # Current strict-response identities have separate successor controls.
        current = strict_binding.borrowed_records(ROOT)
        old, new = previous['inventory'], current['inventory']
        self.assertEqual(set(old), set(new))
        self.assertEqual({key for key in old if old[key] != new[key]},
                         {'ndu_contracts', 'ndu_fixed_sources'})
        self.assertEqual(set(old['ndu_fixed_sources']), set(new['ndu_fixed_sources']))
        self.assertEqual({name for name in old['ndu_fixed_sources']
                          if old['ndu_fixed_sources'][name] != new['ndu_fixed_sources'][name]},
                         set(previous_sources))
        self.assertEqual(len(previous_sources), 4)
        self.assertEqual(len(new['ndu_fixed_sources']), 91)
        self.assertEqual(old['ndu_native_members'], new['ndu_native_members'])
        self.assertEqual(len(new['ndu_native_members']), 8)
        self.assertEqual(old['baseline'], new['baseline'])
        self.assertEqual(old['complete'], new['complete'])
        self.assertEqual(previous['ndu_compiler_successor'], current['ndu_compiler_successor'])
        relation = current['ndu_borrowed_u64_successor']
        self.assertEqual(relation['changed_roles'], ['r19'])
        self.assertEqual(relation['changed_products'], ['engine'])
        self.assertIs(relation['native_execution_claimed'], False)
        self.assertIs(relation['whole_native_delivery_qualified'], False)

    def test_complete_original_contract_and_three_hia_sources_are_recovered(self):
        previous, retained = history.ndu_compiler_predecessor_inputs(ROOT)
        expected = {
            successor.RANK: successor.PREVIOUS_RANK['sha256'],
            'examples/hia_bootstrap/selfhost.hepta':
                '658c26bc76979999701c7f94d52bf65bf27d94bbb50c70c3a915c69b32b0d48e',
            'examples/hia_bootstrap/ndu_rank_native_owner_error.hepta':
                '04a4f0acc7cdb370ff3586cf92074c346eacc0793e85da6d3e476896d6d91486',
            'examples/hia_bootstrap/ndu_rank_native_owner_error_packer.hepta':
                '165aad0af93759b8a424ba948d1892883edaf61052b285c856f300b68e1ae571',
        }
        self.assertEqual({name: sha256(raw).hexdigest() for name, raw in previous.items()}, expected)
        self.assertEqual(retained['ndu_compiler_successor'], history.NDU_COMPILER_SUCCESSOR)
        old = json.loads(previous[successor.RANK])
        retained_inputs, _ = strict_binding.predecessors(lambda name: (ROOT / name).read_bytes())
        new = json.loads(retained_inputs[successor.RANK])
        self.assertEqual(len(old['source_files']), 89)
        self.assertEqual(set(old['source_files']), set(new['source_files']))
        self.assertEqual([a['role'] for a, b in zip(old['rank_roles'], new['rank_roles'], strict=True)
                          if a != b], ['r19'])
        self.assertEqual({name for name in old['products'] if old['products'][name] != new['products'][name]},
                         {'engine'})
        self.assertEqual(old['native_protocols'], new['native_protocols'])
        self.assertEqual(old['source_kit_transport'], new['source_kit_transport'])

    def test_actual_host_consumers_and_selected_native_policy_use_one_current_contract(self):
        from hepta import hia_ndu_rank_native as installed
        from tools import generate_hia_ndu_package_members as author
        from tools import hia_ndu_package as package
        from tools import hia_ndu_release_members as release
        self.assertEqual(package.CONTRACTS, author.contracts(author.CURRENT_PROFILE))
        self.assertEqual(author.contracts('borrowed-u64-v96')[1],
                         (successor.RANK, successor.CURRENT_RANK['sha256']))
        self.assertEqual(package.CONTRACTS[1], (successor.RANK, strict_binding.CURRENT_RANK['sha256']))
        self.assertEqual(installed.CONTRACT_SHA256, strict_binding.CURRENT_RANK['sha256'])
        self.assertEqual(release.RANK_CONTRACT_SHA256, strict_binding.CURRENT_RANK['sha256'])
        selected = author.inventory(ROOT)
        self.assertEqual(len(selected), 99)
        self.assertEqual(len({row['name'] for row in selected}), 99)
        self.assertEqual(sum(bool(row['destination']) for row in selected), 8)
        self.assertEqual(author.MEMBERS, package.MEMBERS)
        self.assertEqual(package.MEMBERS, release.MEMBERS)

    def test_every_current_source_and_authority_refuses_initial_and_terminal_changes(self):
        selected = successor.profile(lambda name: (ROOT / name).read_bytes())
        names = {successor.SELF, successor.PROFILE, successor.RANK,
                 selected['construction']['path'], selected['retained_compiler_reader']['path'],
                 *selected['host_sources'], *selected['source_relations']}
        for name in sorted(names):
            with self.subTest(path=name, when='initial'):
                def changed(path):
                    raw = path.read_bytes()
                    return raw + b' ' if path == ROOT / name else raw
                with self.assertRaises(ValueError):
                    history.current_records(ROOT, take=changed)
            with self.subTest(path=name, when='terminal'):
                completed = False
                original = history._ndu_selected
                def select(capture, value):
                    nonlocal completed
                    result = original(capture, value)
                    completed = True
                    return result
                def late(path):
                    raw = path.read_bytes()
                    return raw + b' ' if completed and path == ROOT / name else raw
                with patch.object(history, '_ndu_selected', select):
                    with self.assertRaises(ValueError):
                        history.current_records(ROOT, take=late)

    def test_mixed_old_contract_or_implementation_cannot_be_current(self):
        previous, _ = history.ndu_compiler_predecessor_inputs(ROOT)
        for name, raw in previous.items():
            with self.subTest(path=name), self.assertRaises(ValueError):
                history.current_records(ROOT, take=lambda path:
                    raw if path == ROOT / name else path.read_bytes())
        with self.assertRaises(ValueError):
            history.current_records(ROOT, take=lambda path:
                previous.get(str(path.relative_to(ROOT)), path.read_bytes()))

    def test_returned_metadata_cannot_rebind_the_next_inventory(self):
        first = history.current_records(ROOT)
        first['ndu_borrowed_u64_successor']['current_contract']['sha256'] = '0' * 64
        first['ndu_borrowed_u64_successor']['changed_sources'].clear()
        first['inventory']['ndu_fixed_sources'].clear()
        second = history.current_records(ROOT)
        self.assertEqual(second['ndu_borrowed_u64_successor']['current_contract'], successor.CURRENT_RANK)
        self.assertEqual(len(second['ndu_borrowed_u64_successor']['changed_sources']), 3)
        self.assertEqual(len(second['inventory']['ndu_fixed_sources']), 91)

    def test_source_splice_offsets_and_full_endpoints_are_strict(self):
        selected = successor.profile(lambda name: (ROOT / name).read_bytes())
        for name, relation in selected['source_relations'].items():
            raw = (ROOT / name).read_bytes()
            for offset in (True, False, -1, len(raw) + 1):
                changed = deepcopy(relation)
                changed['splices'][0]['offset'] = offset
                with self.subTest(path=name, offset=offset), self.assertRaises(ValueError):
                    successor.source_predecessor(raw, changed)
            for changed in (raw + b'\n', raw[:-1], bytearray(raw)):
                with self.subTest(path=name, shape=type(changed).__name__), self.assertRaises(ValueError):
                    successor.source_predecessor(changed, relation)

    def test_contract_business_fields_cannot_be_relabelled_as_the_successor(self):
        selected = successor.profile(lambda name: (ROOT / name).read_bytes())
        retained_inputs, _ = strict_binding.predecessors(lambda name: (ROOT / name).read_bytes())
        retained_rank = retained_inputs[successor.RANK]
        current = json.loads(retained_rank)
        for field in ('native_protocols', 'source_kit_transport', 'products', 'rank_roles'):
            changed = deepcopy(current)
            changed[field] = None
            with self.subTest(field=field), self.assertRaises(ValueError):
                successor.contract_predecessor(successor.canonical(changed), selected)
        changed = deepcopy(selected)
        changed['rank_contract']['edits'][0]['after'] = True
        with self.assertRaises(ValueError):
            successor.contract_predecessor(retained_rank, changed)

    def test_current_resource_review_preserves_complete_original_inventory(self):
        frozen = history._current((ROOT / history.CURRENT_FIXTURE).read_bytes())
        baseline = set(frozen['inventory']['baseline']['names'])
        sources, images, names = history.reviewed_inventory(ROOT, baseline)
        self.assertEqual((len(baseline), len(sources), len(images), len(names)), (407, 104, 5, 494))
        self.assertEqual(names, set(frozen['inventory']['complete']['names']))
        self.assertIn('examples/hia_bootstrap/service_bootstrap_word.hepta', baseline)

    def test_current_wheel_inventory_adds_the_actual_compiler_resource_once(self):
        from tests.hia_current_caller_input_profile import roles, resources
        frozen = history._current((ROOT / history.CURRENT_FIXTURE).read_bytes())['inventory']
        old_baseline, old_complete = set(frozen['baseline']['names']), set(frozen['complete']['names'])
        actual_roles = set(resources(roles((ROOT / 'hepta/hia_agent_contract.py').read_bytes())))
        added = {'examples/hia_bootstrap/selfhost_aarch64.hepta'}
        self.assertEqual(actual_roles - old_baseline, added)
        baseline = old_baseline | actual_roles
        sources, images, current = successor.current_package_inventory(ROOT, baseline)
        self.assertEqual((len(baseline), len(sources), len(images), len(current)), (408, 104, 5, 495))
        self.assertEqual(current, old_complete | added)
        self.assertEqual(current - old_complete, added)
        self.assertTrue(old_complete <= current)
        row = successor.profile(lambda name: (ROOT / name).read_bytes())['aarch64_resource_successor']
        self.assertIs(row['in_native_source_authority'], False)
        self.assertIs(row['native_architecture_qualification_claimed'], False)

    def test_current_wheel_inventory_rejects_missing_extra_or_changed_resources(self):
        frozen = history._current((ROOT / history.CURRENT_FIXTURE).read_bytes())['inventory']
        resource = 'examples/hia_bootstrap/selfhost_aarch64.hepta'
        baseline = set(frozen['baseline']['names']) | {resource}
        for selected in (baseline - {resource}, baseline | {'unknown-extra'}, baseline - {min(baseline)}):
            with self.subTest(baseline=selected ^ baseline), self.assertRaises(ValueError):
                successor.current_package_inventory(ROOT, selected)
        for name in (resource, 'hepta/hia_agent_contract.py', 'MANIFEST.in',
                     'tests/hia_retained_solver_contract_data.py'):
            for terminal in (False, True):
                calls = 0
                def take(path):
                    nonlocal calls
                    raw = path.read_bytes()
                    if path == ROOT / name:
                        calls += 1
                        if not terminal or calls > 1:
                            return raw + b' '
                    return raw
                with self.subTest(path=name, terminal=terminal), self.assertRaises(ValueError):
                    successor.current_package_inventory(ROOT, baseline, take=take)

    def test_source_distribution_keeps_all_old_names_and_declares_every_new_helper_once(self):
        from tests.hia_current_caller_input_profile import profile
        from tests.test_hia_agent_installed_resources import RESOURCES, SDIST_SUPPORT_FILES
        selected = successor.profile(lambda name: (ROOT / name).read_bytes())
        current = profile(current_package=True)
        physical_manifest = (ROOT / 'MANIFEST.in').read_bytes()
        from tools.hia_f7_package_successor import manifest_predecessor
        retained_manifest = manifest_predecessor(
            physical_manifest, lambda name: (ROOT / name).read_bytes())
        lines = retained_manifest.decode().splitlines()
        previous = successor.source_predecessor(retained_manifest,
            selected['consumer_source_relations']['MANIFEST.in']).decode().splitlines()
        added = selected['additional_sdist_support']
        self.assertEqual(len(added), 19)
        self.assertEqual(lines, previous + ['include ' + name for name in added])
        # The retained append-only comparison and physical current membership
        # have different endpoints. Neither is an execution qualification.
        lines = physical_manifest.decode().splitlines()
        declarations = [line.removeprefix('include ') for line in lines if line.startswith('include ')]
        self.assertEqual(set(declarations), set(RESOURCES) | set(SDIST_SUPPORT_FILES))
        self.assertEqual(len(declarations), len(set(declarations)))
        self.assertEqual(current['package_input_successor']['additional_sdist_support'], added)
        for name in added:
            self.assertEqual(SDIST_SUPPORT_FILES.count(name), 1)
            self.assertEqual(lines.count('include ' + name), 1)
            self.assertTrue((ROOT / name).is_file(), name)


def load_tests(loader, suite, pattern):
    """Retain all twelve original borrowed-u64 controls in their named domain."""
    from tests.hia_ndu_constructor_retained_controls import retained_suite
    from tests.hia_ndu_package_historical_controls import historical_package_suite
    return retained_suite(historical_package_suite(suite, globals()), globals())


if __name__ == '__main__':
    unittest.main()
