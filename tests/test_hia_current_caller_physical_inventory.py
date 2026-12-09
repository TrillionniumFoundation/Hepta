"""Complete physical caller observation, separate from contract construction."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_selfhost_contract as contract
from tools import read_hia_store_file_capture_callers as reader

ROOT = Path(__file__).resolve().parents[1]


class CurrentCallerPhysicalInventoryTests(unittest.TestCase):
    @contextmanager
    def source_fixture(self):
        with tempfile.TemporaryDirectory(prefix='hia-caller-physical-inventory-') as temporary:
            root = Path(temporary)
            for name, raw in {
                'source.txt': b'physical source\n',
                contract.CONTRACT_PATH: b'generated contract v1\n',
                'rust/hia-core-shadow/Cargo.toml': b'[package]\nname="fixture"\n',
                'rust/hia-core-shadow/Cargo.lock': b'version=4\n',
            }.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            with patch.object(contract, 'SOURCE_FILES', ('source.txt',)):
                yield root

    def test_generated_contract_is_observed_but_not_its_own_construction_source(self):
        with self.source_fixture() as root:
            observed = contract.file_digests(root)
            self.assertIn(contract.CONTRACT_PATH, observed)
            self.assertEqual(observed[contract.CONTRACT_PATH],
                             sha256((root / contract.CONTRACT_PATH).read_bytes()).hexdigest())
            constructed = contract.source_file_digests(root)
            self.assertNotIn(contract.CONTRACT_PATH, constructed)
            self.assertEqual({name: value for name, value in observed.items()
                              if name != contract.CONTRACT_PATH}, constructed)

    def test_physical_observation_tracks_and_requires_generated_contract_bytes(self):
        with self.source_fixture() as root:
            before = contract.file_digests(root)
            target = root / contract.CONTRACT_PATH
            target.write_bytes(b'generated contract v2\n')
            after = contract.file_digests(root)
            self.assertNotEqual(before, after)
            self.assertEqual({name for name in before if before[name] != after[name]},
                             {contract.CONTRACT_PATH})
            target.unlink()
            with self.assertRaises(FileNotFoundError):
                contract.file_digests(root)
            self.assertNotIn(contract.CONTRACT_PATH, contract.source_file_digests(root))

    def test_complete_hosted_constructor_keeps_generated_contract_out_of_identity(self):
        self.assertNotIn(contract.CONTRACT_PATH,
                         contract.support_contract(ROOT)['source_identity']['files'])

    @contextmanager
    def reader_fixture(self):
        with tempfile.TemporaryDirectory(prefix='hia-caller-independent-inventory-') as temporary:
            base = Path(temporary)
            root = base / 'source'
            declared = (reader.READER, reader.QUALIFIER, reader.SOURCE)
            files = {name: b'fixture source\n' for name in (
                *declared, reader.FIXTURE, reader.CONTRACT, 'tools/qualify_hia_emission_callers.py',
                'tests/caller.py', 'reviewed/late-input.txt',
                'rust/hia-core-shadow/Cargo.toml', 'rust/hia-core-shadow/Cargo.lock')}
            files['tools/hia_selfhost_contract.py'] = (
                'SOURCE_FILES = ' + repr(declared) + '\n').encode()
            files['reports/unrelated.json'] = b'{"not_a_source":true}\n'
            for name, raw in files.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            outside = base / 'outside-report.json'
            outside.write_bytes(b'{"external":true}\n')
            original = {'callers': {'tests.caller': {'path': 'tests/caller.py'}}}
            captures = reader.Captures()
            captures.take(root / 'reports/unrelated.json')
            captures.take(outside)
            with patch.object(reader, 'builder_inputs', return_value=()):
                yield root, outside, original, captures

    def test_independent_reader_includes_reviewed_inputs_without_unrelated_reports(self):
        with self.reader_fixture() as (root, outside, original, captures):
            def admitted(repository, own, *, terminal_evidence=None):
                self.assertEqual(repository, root)
                own.take(root / 'reviewed/late-input.txt')
                return original, [], {}, []
            with patch.object(reader, 'original_callers', side_effect=admitted):
                observed = reader.hosted_source_map(root, captures, original)
            self.assertIn('reviewed/late-input.txt', observed)
            self.assertEqual(observed['reviewed/late-input.txt'],
                             sha256((root / 'reviewed/late-input.txt').read_bytes()).hexdigest())
            self.assertNotIn('reports/unrelated.json', observed)
            self.assertNotIn(str(outside), observed)
            captures.unchanged()

    def test_independent_reader_refuses_changed_reviewed_bytes_before_return(self):
        with self.reader_fixture() as (root, _, original, captures):
            def changed(repository, own, *, terminal_evidence=None):
                target = root / 'reviewed/late-input.txt'
                own.take(target)
                target.write_bytes(b'changed after admission\n')
                return original, [], {}, []
            with patch.object(reader, 'original_callers', side_effect=changed):
                with self.assertRaises(ValueError):
                    reader.hosted_source_map(root, captures, original)

    def test_independent_reader_refuses_different_inventory_and_external_source(self):
        for fault in ('different-inventory', 'external-source'):
            with self.subTest(fault=fault), self.reader_fixture() as (root, outside, original, captures):
                def unbound(repository, own, *, terminal_evidence=None):
                    own.take(outside if fault == 'external-source'
                             else root / 'reviewed/late-input.txt')
                    return ({'callers': {}} if fault == 'different-inventory' else original), [], {}, []
                with patch.object(reader, 'original_callers', side_effect=unbound):
                    with self.assertRaises(ValueError):
                        reader.hosted_source_map(root, captures, original)



class CurrentCallerInventoryHistoryTests(unittest.TestCase):
    SOURCE_RELATIONS = 'tests/fixtures/hia_current_caller_inventory_program_sources_v1.json'
    SOURCE_RELATIONS_PIN = {'bytes': 46339, 'sha256': 'c9215e6720045778af629a5b4c2f67bd116cf3b21ef24bf9c2c7c6aaf8b1c82e'}

    def history(self):
        from tools import hia_additive_caller_gate_history as history
        return history

    def relation(self):
        import json
        history = self.history()
        return json.loads((ROOT / history.FIXTURE).read_bytes())

    def stage(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-current-caller-history-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        history = self.history()
        for name in (history.SELF, history.FIXTURE, *history.SOURCES):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
            path.chmod(0o644)
        return root

    def test_complete_v1_authority_and_all_thirteen_intermediate_sources_are_preserved(self):
        history = self.history()
        relation = self.relation()
        previous, raw = history.previous_relation(relation)
        self.assertEqual(raw, (ROOT / history.LEGACY_FIXTURE).read_bytes())
        self.assertEqual(history.pin(raw), history.LEGACY_FIXTURE_PIN)
        physical = {name: (ROOT / name).read_bytes() for name in history.SOURCES}
        intermediate = history.inventory_predecessors(physical, relation, previous)
        self.assertEqual(len(intermediate), 13)
        self.assertEqual({name for name in intermediate if intermediate[name] != physical[name]},
                         {history.INVENTORY_SOURCE})
        self.assertEqual(history.pin(intermediate[history.INVENTORY_SOURCE]), history.INVENTORY_PRIOR)
        prior, state = history.prepare(ROOT, history.SOURCES)
        for name in history.SOURCES:
            self.assertEqual(prior[name], history._splice(
                intermediate[name], previous['files'][name]['splices'], reverse=True))
            self.assertEqual(history._splice(prior[name], relation['files'][name]['splices']),
                             physical[name])
            self.assertEqual(state['prior_take'](ROOT / name), prior[name])
        self.assertEqual(state['review']['complete_physical_sources'],
                         {name: history.pin(raw) for name, raw in physical.items()})
        self.assertEqual(state['review']['complete_intermediate_sources'],
                         {name: history.pin(raw) for name, raw in intermediate.items()})
        history.verify_unchanged(state)

    def test_complete_reader_and_two_direct_consumers_replay_the_public_predecessors(self):
        import ast
        import json
        history = self.history()
        raw = (ROOT / self.SOURCE_RELATIONS).read_bytes()
        self.assertEqual(history.pin(raw), self.SOURCE_RELATIONS_PIN)
        relation = json.loads(raw)
        self.assertEqual(relation['source_parent'], '4cc0a706c1d9663d5bff4163c91cce227fb58920')
        self.assertEqual(set(relation['files']), {
            history.SELF, 'tools/hia_current_source_generation.py',
            'tests/hia_retained_solver_contract_data.py',
            '.github/workflows/hia-current-caller-sources.yml',
            'tools/hia_delivery_source9_history.py'})
        for name, row in relation['files'].items():
            with self.subTest(path=name):
                current = (ROOT / name).read_bytes()
                self.assertEqual(history.pin(current), row['current'])
                self.assertEqual(history.blob(current), row['current_git_blob'])
                previous = history._splice(current, row['splices'], reverse=True)
                self.assertEqual(history.pin(previous), row['original'])
                self.assertEqual(history.blob(previous), row['original_git_blob'])
                self.assertEqual(history._splice(previous, row['splices']), current)
                if name.endswith('.py'):
                    ast.parse(previous)
                    ast.parse(current)
                if name == history.SELF:
                    def selected(source):
                        module = ast.parse(source)
                        return {node.name: ast.dump(node, include_attributes=False)
                                for node in module.body
                                if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
                    old_nodes, new_nodes = selected(previous), selected(current)
                    self.assertEqual(set(new_nodes) - set(old_nodes),
                                     {'previous_relation', 'inventory_predecessors'})
                    for key in set(old_nodes) - {'prepare'}:
                        self.assertEqual(new_nodes[key], old_nodes[key])
        for name, expected in relation['unchanged_original_controls'].items():
            with self.subTest(original=name):
                self.assertEqual(history.pin((ROOT / name).read_bytes()), expected)

    def test_both_current_consumers_bind_the_exact_same_reader_and_authority(self):
        from tools import hia_current_source_generation as generation
        from tests import hia_retained_solver_contract_data as retained
        history = self.history()
        own = (ROOT / history.SELF).read_bytes()
        authority = (ROOT / history.FIXTURE).read_bytes()
        self.assertEqual(generation.ADDITIVE_GATE_HISTORY_PIN, history.pin(own))
        self.assertEqual(retained.GATE_RELATION, history.SELF)
        self.assertEqual(retained.GATE_FIXTURE, history.FIXTURE)
        self.assertEqual(retained.GATE_RELATION_PIN,
                         (len(own), sha256(own).hexdigest()))
        self.assertEqual(retained.GATE_FIXTURE_PIN,
                         (len(authority), sha256(authority).hexdigest()))

    def test_old_inventory_reader_alone_is_never_admitted_as_the_current_group(self):
        history = self.history()
        root = self.stage()
        relation = self.relation()
        previous, _ = history.previous_relation(relation)
        physical = {name: (root / name).read_bytes() for name in history.SOURCES}
        old = history.inventory_predecessors(physical, relation, previous)
        target = root / history.INVENTORY_SOURCE
        target.write_bytes(old[history.INVENTORY_SOURCE])
        with self.assertRaisesRegex(ValueError, 'mixed or unreviewed'):
            history.prepare(root, history.SOURCES[:1])

    def test_lineage_and_complete_legacy_authority_reject_independent_metadata_edits(self):
        from copy import deepcopy
        history = self.history()
        relation = self.relation()
        changes = (
            ('prior_commit', '0' * 40),
            ('current_commit', '0' * 40),
            ('source', history.SOURCES[0]),
            ('prior', {'bytes': 60075, 'sha256': '0' * 64}),
            ('current', {'bytes': 60611, 'sha256': '0' * 64}),
            ('prior_git_blob', '0' * 40),
            ('previous_authority', {}),
            ('splices', []),
        )
        for key, value in changes:
            altered = deepcopy(relation)
            altered['physical_inventory_successor'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                history.previous_relation(altered)
        for field in ('bytes', 'sha256'):
            altered = deepcopy(relation)
            row = altered['physical_inventory_successor']['previous_row']['original']
            row[field] = 1 if field == 'bytes' else '0' * 64
            with self.subTest(field=field), self.assertRaises(ValueError):
                history.previous_relation(altered)
        altered = deepcopy(relation)
        altered['files'][history.SOURCES[0]]['current']['bytes'] += 1
        with self.assertRaisesRegex(ValueError, 'complete v1 authority'):
            history.previous_relation(altered)

    def test_single_reader_splice_rejects_wrong_offset_payload_and_duplicate(self):
        from copy import deepcopy
        history = self.history()
        original = self.relation()
        physical = {name: (ROOT / name).read_bytes() for name in history.SOURCES}
        for change in ('offset', 'payload', 'duplicate'):
            relation = deepcopy(original)
            rows = relation['physical_inventory_successor']['splices']
            if change == 'offset':
                rows[0]['new_offset'] += 1
            elif change == 'payload':
                rows[0]['new_hex'] += '00'
            else:
                rows.append(deepcopy(rows[0]))
            with self.subTest(change=change), self.assertRaises(ValueError):
                previous, _ = history.previous_relation(relation)
                history.inventory_predecessors(physical, relation, previous)

    def test_current_reader_and_v2_authority_remain_bound_through_terminal_mode_checks(self):
        from tools import hia_current_source_generation as generation
        history = self.history()
        for name in (history.INVENTORY_SOURCE, history.FIXTURE, history.SELF):
            for change in ('bytes', 'mode'):
                root = self.stage()
                physical = generation.PhysicalHistory(root, Path.read_bytes)
                _, state = generation.additive_caller_gate_predecessors(
                    physical, history.SOURCES[:1])
                target = root / name
                if change == 'bytes':
                    target.write_bytes(target.read_bytes() + b'\n')
                else:
                    target.chmod(0o600)
                with self.subTest(path=name, change=change), self.assertRaises(ValueError):
                    generation.verify_additive_caller_gate_sources(physical, state)

    def test_detached_intermediate_review_and_current_reader_source_cannot_be_rewritten(self):
        history = self.history()
        root = self.stage()
        _, state = history.prepare(root, history.SOURCES[:1])
        state['review']['complete_intermediate_sources'][history.INVENTORY_SOURCE]['bytes'] += 1
        with self.assertRaises(ValueError):
            history.verify_unchanged(state)
        for replacement in (None, b'', b'unknown\n'):
            root = self.stage()
            target = root / history.INVENTORY_SOURCE
            if replacement is None:
                target.unlink()
            else:
                target.write_bytes(replacement)
            with self.subTest(replacement=replacement), self.assertRaises((ValueError, OSError)):
                history.prepare(root, history.SOURCES[:1])

    def test_loaded_source_predecessor_replays_the_complete_original_delivery_input(self):
        import json
        from tools import hia_delivery_source9_history as delivery
        history = self.history()
        raw = (ROOT / delivery._LOADED_SOURCE).read_bytes()
        previous, review = delivery.loaded_source_predecessor(raw)
        self.assertEqual(delivery.pin(previous), delivery._LOADED_PRIOR)
        self.assertEqual(delivery.pin(raw), delivery._LOADED_CURRENT)
        self.assertEqual(previous.replace(delivery._LOADED_OLD_BLOCK,
                         delivery._LOADED_NEW_BLOCK, 1), raw)
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        source = json.loads((ROOT / self.SOURCE_RELATIONS).read_bytes())['loaded_source_successor']
        self.assertEqual(history._splice(raw, source['splices'], reverse=True), previous)
        self.assertEqual(history._splice(previous, source['splices']), raw)
        self.assertEqual(history.blob(previous), source['original_git_blob'])
        self.assertEqual(len(source['splices']), 1)
        retained, retained_review = delivery.loaded_source_predecessor(previous)
        self.assertEqual(retained, previous)
        self.assertEqual(retained_review['scope'], 'EXACT_RETAINED_LOADED_SOURCE_DATA')

    def test_loaded_source_rejects_unknown_complete_bytes_before_original_delivery_reader(self):
        from tools import hia_delivery_source9_history as delivery
        raw = (ROOT / delivery._LOADED_SOURCE).read_bytes()
        previous, _ = delivery.loaded_source_predecessor(raw)
        for candidate in (raw + b'\n', raw[:-1], previous + b'\n',
                          raw.replace(b'return resolve_path(path, strict=strict)',
                                      b'return Path(path).resolve(strict=strict)', 1)):
            with self.subTest(bytes=len(candidate)), self.assertRaises(ValueError):
                delivery.loaded_source_predecessor(candidate)

if __name__ == '__main__':
    unittest.main()
