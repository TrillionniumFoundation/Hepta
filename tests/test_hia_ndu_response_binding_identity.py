"""Exact current r12 identities, retained data, and physical source custody."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tests import hia_installed_resource_history as history
from tools import hia_ndu_response_binding_successor as successor

ROOT = Path(__file__).resolve().parents[1]


class NduResponseBindingIdentityTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_bytes()

    def test_inventory_keeps_all_names_and_advances_only_response_identities(self):
        prior_sources, prior = history.ndu_compiler_predecessor_inputs(ROOT)
        profile = successor.profile(self.read)
        retained = successor.retained.profile(self.read)
        previous = successor.retained.inventory_successor(prior, retained)
        current = history.current_records(ROOT)
        one, two = previous['inventory'], current['inventory']
        self.assertEqual(set(one), set(two))
        self.assertEqual({key for key in one if one[key] != two[key]},
                         {'ndu_contracts', 'ndu_fixed_sources'})
        self.assertEqual(set(one['ndu_fixed_sources']), set(two['ndu_fixed_sources']))
        self.assertEqual({name for name in one['ndu_fixed_sources']
                          if one['ndu_fixed_sources'][name] != two['ndu_fixed_sources'][name]},
                         {successor.RANK, successor.BINDING})
        self.assertEqual(len(two['ndu_fixed_sources']), 91)
        self.assertEqual(one['ndu_native_members'], two['ndu_native_members'])
        self.assertEqual(len(two['ndu_native_members']), 8)
        for name, digest in two['ndu_fixed_sources'].items():
            self.assertEqual(sha256(self.read(name)).hexdigest(), digest)
        self.assertEqual(current['ndu_borrowed_u64_successor'], previous['ndu_borrowed_u64_successor'])
        self.assertEqual(profile['source_relations'][successor.BINDING]['after'],
                         successor.pin(self.read(successor.BINDING)))
        for key in successor.FALSE_CLAIMS:
            self.assertIs(current['ndu_response_binding_successor'][key], False)

    def test_complete_rank_contract_preserves_twenty_roles_and_other_products(self):
        selected = successor.profile(self.read)
        original = successor.retained.source_predecessor(
            self.read(successor.RANK), selected['source_relations'][successor.RANK])
        self.assertEqual(successor.pin(original), successor.PREVIOUS_RANK)
        self.assertEqual(original, self.read('tests/fixtures/hia_ndu_response_binding_original_v1/rank-build.json'))
        old, new = json.loads(original), json.loads(self.read(successor.RANK))
        self.assertEqual(len(old['rank_roles']), 21)
        self.assertEqual([a['role'] for a, b in zip(old['rank_roles'], new['rank_roles'], strict=True)
                          if a != b], ['r12'])
        self.assertEqual({name for name in old['products'] if old['products'][name] != new['products'][name]},
                         {'engine'})
        self.assertEqual({name for name in old['source_files']
                          if old['source_files'][name] != new['source_files'][name]}, {successor.BINDING})
        self.assertEqual(old['native_protocols'], new['native_protocols'])
        self.assertEqual(old['source_kit_transport'], new['source_kit_transport'])
        from hepta import hia_ndu_rank_native as installed
        from tools import generate_hia_ndu_package_members as author
        from tools import hia_ndu_package as package
        from tools import hia_ndu_release_members as release
        self.assertEqual(installed.CONTRACT_SHA256, successor.CURRENT_RANK['sha256'])
        self.assertEqual(package.CONTRACTS, author.contracts(author.CURRENT_PROFILE))
        self.assertEqual(release.RANK_CONTRACT_SHA256, successor.CURRENT_RANK['sha256'])
        self.assertEqual(len(author.inventory(ROOT)), 99)

    def test_every_captured_current_source_and_authority_rejects_early_and_late_change(self):
        selected = successor.profile(self.read)
        names = {successor.SELF, successor.PROFILE, successor.retained.SELF,
                 selected['construction']['path'], *selected['retained_fixtures'],
                 selected['graph_relation']['path'], *selected['dependency_graph_relations'],
                 *(set(selected['source_relations']) - successor.PACKAGE_COMPARISON_NAMES)}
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
                with patch.object(history, '_ndu_selected', select), self.assertRaises(ValueError):
                    history.current_records(ROOT, take=late)

    def test_old_current_mix_and_returned_metadata_cannot_rebind_later_inventory(self):
        selected = successor.profile(self.read)
        for name in (successor.RANK, successor.BINDING):
            old = successor.retained.source_predecessor(self.read(name), selected['source_relations'][name])
            with self.subTest(path=name), self.assertRaises(ValueError):
                history.current_records(ROOT, take=lambda path: old if path == ROOT / name else path.read_bytes())
        first = history.current_records(ROOT)
        first['ndu_response_binding_successor']['current_contract']['sha256'] = '0' * 64
        first['inventory']['ndu_fixed_sources'].clear()
        second = history.current_records(ROOT)
        self.assertEqual(second['ndu_response_binding_successor']['current_contract'], successor.CURRENT_RANK)
        self.assertEqual(len(second['inventory']['ndu_fixed_sources']), 91)

    def test_current_dag_keeps_complete_original_graph_and_six_typed_edits(self):
        from tools.generate_hia_ndu_evaluator_recipe import current_recipe
        selected = successor.profile(self.read)
        current = current_recipe()
        raw = current.binary()
        self.assertEqual(raw, self.read(selected['graph_relation']['path']))
        self.assertEqual((len(current.nodes), len(current.published)), (1211, 8))
        self.assertEqual(len(selected['graph_relation']['edits']), 6)
        old = successor.graph_predecessor(current)
        self.assertEqual(sha256(old.binary()).hexdigest(),
                         '4721557b573025991db6cbc7b730a1412d1fc2e8c9c6231e6530e9cbff722998')
        self.assertEqual(current.binary(), raw)
        damaged = deepcopy(current)
        op, handle, args, payload = damaged.nodes[0]
        damaged.nodes[0] = (op, handle, args, payload + b' ')
        with self.assertRaises(ValueError):
            successor.graph_predecessor(damaged)

    def test_source_offsets_and_graph_indices_require_exact_full_endpoints(self):
        selected = successor.profile(self.read)
        for name, row in selected['source_relations'].items():
            raw = self.read(name)
            self.assertTrue(row['splices'], name)
            for offset in (True, False, -1, len(raw) + 1):
                changed = deepcopy(row)
                changed['splices'][0]['offset'] = offset
                with self.subTest(path=name, offset=offset), self.assertRaises(ValueError):
                    successor.retained.source_predecessor(raw, changed)
            for bad in (raw + b'\n', raw[:-1], bytearray(raw)):
                with self.subTest(path=name, shape=type(bad).__name__), self.assertRaises(ValueError):
                    successor.retained.source_predecessor(bad, row)
        row = selected['graph_relation']
        for index in (True, False, -1, 1211):
            changed = deepcopy(row)
            changed['edits'][0]['node'] = index
            with self.subTest(node=index), self.assertRaises(ValueError):
                successor._graph_bytes_predecessor(self.read(row['path']), changed)

    def test_current_package_counts_and_new_source_declarations_are_exact(self):
        from tests.hia_current_caller_input_profile import profile
        from tests.test_hia_agent_installed_resources import RESOURCES, SDIST_SUPPORT_FILES
        selected = successor.profile(self.read)
        current = profile(current_package=True)
        inventory = history._current(self.read(history.CURRENT_FIXTURE))['inventory']
        baseline = set(inventory['baseline']['names']) | {'examples/hia_bootstrap/selfhost_aarch64.hepta'}
        sources, images, names = successor.current_package_inventory(ROOT, baseline)
        self.assertEqual((len(baseline), len(sources), len(images), len(names)), (408, 104, 5, 495))
        declarations = [line.removeprefix('include ') for line in self.read('MANIFEST.in').decode().splitlines()
                        if line.startswith('include ')]
        self.assertEqual(set(declarations), set(RESOURCES) | set(SDIST_SUPPORT_FILES))
        for name in selected['additional_sdist_support']:
            self.assertEqual(declarations.count(name), 1)
            self.assertEqual(SDIST_SUPPORT_FILES.count(name), 1)
            self.assertEqual(current['additional_sdist_support'].count(name), 1)
        self.assertIs(current['ndu_response_binding_package_successor']['native_execution_claimed'], False)

    def test_current_caller_and_stdio_comparisons_leave_physical_custody_unchanged(self):
        from tools import hia_current_source_generation as physical
        captured = physical.PhysicalHistory(ROOT, Path.read_bytes)
        actual = captured.capture(ROOT / physical.RESOURCE_CALLER)
        old, review = physical.retained_installed_proof_source_predecessor(captured, actual)
        self.assertEqual(physical.pin(old), physical.UNIFIED393_CURRENT[physical.RESOURCE_CALLER])
        self.assertEqual(captured.captures[physical.RESOURCE_CALLER], actual)
        self.assertIs(review['physical_capture_rewritten'], False)
        stdio = captured.capture(ROOT / physical.STDIO_SOURCE)
        previous, stdio_review = physical.retained_stdio_source_predecessor(captured, stdio)
        self.assertEqual(physical.pin(previous), physical.UNIFIED393_CURRENT[physical.STDIO_SOURCE])
        self.assertEqual(captured.captures[physical.STDIO_SOURCE], stdio)
        self.assertIs(stdio_review['current_package_source_relation']['current_product_execution_qualified'], False)
        physical._terminal_physical(captured)
        name = 'tools/generate_hia_ndu_rank_binding.py'
        with self.assertRaises((KeyError, ValueError)):
            successor.consumer_predecessor(name, self.read(name), self.read)


if __name__ == '__main__':
    unittest.main()
