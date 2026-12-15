"""Complete inverse and typed refusal controls for the current release graphs."""
from copy import deepcopy
from hashlib import sha1
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import hia_current_release_toolchain_binding as current
from tools import hia_current_public_proof_binding as proof
from tools import hia_current_llvm_component_identity as component
from tools import hia_current_shared_stage_binding as shared

ROOT = Path(__file__).resolve().parents[1]


class CurrentReleaseToolchainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = current.load_profile(ROOT)
        cls.proof_profile = proof.load_profile(ROOT)
        cls.shared_profile = shared.load_profile(ROOT)

    def test_fourteen_complete_current_graphs_recover_exact_original_git_blobs(self):
        changed = 0
        for stage in current.STAGES:
            with self.subTest(stage=stage):
                row = self.profile['graphs'][stage]
                raw = (ROOT / row['path']).read_bytes()
                raw = current.before_inventory(raw, stage, profile=self.profile)
                if stage == shared.sidecar.STAGE:
                    raw = shared.sidecar.predecessor(raw)
                if stage == 'generation_root':
                    raw = shared.root_transform(raw, inverse=True)
                if stage in shared.STAGES:
                    raw = shared.predecessor(raw, stage, profile=self.shared_profile)
                if stage == 'llvm_public':
                    raw = component.predecessor(raw)
                if stage in proof.STAGES:
                    raw = proof.predecessor(row['path'], raw, profile=self.proof_profile)
                self.assertEqual(current.pin(raw), row['current'])
                self.assertEqual(current.bind_graph(raw, stage, profile=self.profile), raw)
                previous = current.retained_graph(raw, stage, profile=self.profile)
                self.assertEqual(current.pin(previous), row['previous'])
                oid = sha1(b'blob ' + str(len(previous)).encode() + b'\0' + previous).hexdigest()
                self.assertEqual(oid, row['git_previous_blob'])
                self.assertEqual(current.bind_graph(previous, stage, profile=self.profile), raw)
                replay, edits = current.forward(previous, stage, profile=self.profile)
                self.assertEqual(replay, raw)
                self.assertEqual(edits, row['edits'])
                old_publications, old = current.toolchain.parse_graph(previous)
                publications, new = current.toolchain.parse_graph(raw)
                self.assertEqual((len(old), old_publications, len(previous)),
                                 (len(new), publications, len(raw)))
                self.assertTrue(all(before[:3] == after[:3] for before, after in zip(old, new, strict=True)))
                changes = [index for index, (before, after) in enumerate(zip(old, new, strict=True))
                           if before != after]
                self.assertEqual(changes, row['changed_identity_nodes'])
                self.assertTrue(all(old[index][0] == 12 for index in changes))
                changed += len(changes)
        self.assertEqual(changed, 61)

    def test_inventory_policy_recovers_only_the_recorded_construction_source(self):
        policy = (ROOT / current.POLICY).read_bytes()
        record = json.loads((ROOT / current.compiler.CONSTRUCTION).read_bytes())
        prior = current.construction_policy(policy)
        self.assertEqual(current.pin(prior), record['source_pins'][current.POLICY])
        for other in (prior, policy[:-1], policy + b'\n', bytearray(policy)):
            with self.assertRaises(ValueError):
                current.construction_policy(other)

    def test_current_component_identities_come_from_both_actual_native_constructions(self):
        raw = (ROOT / current.compiler.CONSTRUCTION).read_bytes()
        self.assertEqual(current.pin(raw), {key: self.profile['construction'][key] for key in ('bytes', 'sha256')})
        report = json.loads(raw)
        for name in ('current-first', 'current-second'):
            row = report['constructions'][name]
            self.assertEqual(current.construction_toolchain(row), self.profile['current_toolchain'])
            self.assertEqual(row['builder'], self.profile['current_builder'])
        row = report['constructions']['previous']
        self.assertEqual(current.construction_toolchain(row), self.profile['previous_toolchain'])
        self.assertEqual(row['builder'], self.profile['previous_builder'])
        self.assertEqual(self.profile['current_toolchain']['selfhost_source'], current.compiler.CURRENT_SOURCE)
        self.assertEqual(self.profile['current_toolchain']['selfhost_flat'], current.compiler.CURRENT_COMPILER)

    def test_unknown_graphs_truncations_and_fifteenth_stage_are_rejected(self):
        raw = (ROOT / current.graph_path('value')).read_bytes()
        raw = current.before_inventory(raw, 'value', profile=self.profile)
        changed = bytearray(raw)
        changed[-1] ^= 1
        for invalid in (bytes(changed), raw[:-1], raw + b'\0', bytearray(raw)):
            with self.assertRaises(ValueError):
                current.bind_graph(invalid, 'value', profile=self.profile)
        with self.assertRaises(ValueError):
            current.bind_graph(raw, 'ndu', profile=self.profile)
        with self.assertRaises(ValueError):
            current.graph_path('ndu')

    def test_original_typed_rewriter_refuses_identity_with_a_noncomparison_consumer(self):
        raw = (ROOT / current.graph_path('value')).read_bytes()
        raw = current.before_inventory(raw, 'value', profile=self.profile)
        previous = current.retained_graph(raw, 'value', profile=self.profile)
        publications, nodes = current.toolchain.parse_graph(previous)
        literal = next(edit['handle'] for edit in self.profile['graphs']['value']['edits']['toolchain']
                       if edit['role'] == 'selfhost_source' and edit['field'] == 'sha256')
        nodes.append((7, 0, (literal,), b'unreviewed-identity-publication'))
        changed = current.toolchain.encode_graph(publications + 1, nodes)
        with self.assertRaisesRegex(ValueError, 'non-comparison consumer'):
            current.forward(changed, 'value', profile=self.profile)

    def test_original_typed_rewriter_refuses_identity_compared_against_another_role(self):
        raw = (ROOT / current.graph_path('value')).read_bytes()
        raw = current.before_inventory(raw, 'value', profile=self.profile)
        previous = current.retained_graph(raw, 'value', profile=self.profile)
        publications, nodes = current.toolchain.parse_graph(previous)
        edits = self.profile['graphs']['value']['edits']['toolchain']
        literals = {row['role']: row['handle'] for row in edits if row.get('field') == 'sha256'}
        def digest_view(role):
            literal = literals[role]
            pair = next(args for op, handle, args, data in nodes if op == 8 and literal in args)
            view = pair[1 - pair.index(literal)]
            return next(index for index, (_, handle, _, _) in enumerate(nodes) if handle == view)
        source, image = digest_view('selfhost_source'), digest_view('selfhost_flat')
        op, handle, _, data = nodes[source]
        nodes[source] = op, handle, nodes[image][2], data
        changed = current.toolchain.encode_graph(publications, nodes)
        with self.assertRaisesRegex(ValueError, 'different source/product role'):
            current.forward(changed, 'value', profile=self.profile)

    def test_original_builder_rewriter_refuses_an_additional_literal_consumer(self):
        raw = (ROOT / current.graph_path('value')).read_bytes()
        raw = current.before_inventory(raw, 'value', profile=self.profile)
        previous = current.retained_graph(raw, 'value', profile=self.profile)
        intermediate, _ = current.toolchain.rewrite_predecessor(
            previous, self.profile['previous_toolchain'], self.profile['current_toolchain'])
        publications, nodes = current.toolchain.parse_graph(intermediate)
        literal = next(row['handle'] for row in self.profile['graphs']['value']['edits']['source_builder']
                       if row['field'] == 'sha256')
        nodes.append((7, 0, (literal,), b'unreviewed-builder-publication'))
        changed = current.toolchain.encode_graph(publications + 1, nodes)
        with self.assertRaisesRegex(ValueError, 'another consumer'):
            current.borrowed.rewrite_builder(changed, self.profile['previous_builder'],
                                             self.profile['current_builder'], profile=self.profile)

    def test_changed_actual_original_rewriter_or_guard_is_rejected(self):
        with patch.object(current.borrowed, 'forward', lambda *args, **kwargs: (b'', [])):
            with self.assertRaises(ValueError):
                current._readers()
        with patch.object(current.toolchain, 'PROFILE_SHA256', '0' * 64):
            with self.assertRaises(ValueError):
                current._readers()
        current._readers()

    def test_preparation_is_idempotent_and_claims_only_source_binding(self):
        before = {name: current.compiler._read(ROOT / name) for name in current.RETAINED}
        graphs = {stage: current.compiler._read(ROOT / current.graph_path(stage)) for stage in current.STAGES}
        first = shared.prepare(ROOT)
        second = shared.prepare(ROOT, write=True)
        self.assertEqual(first, second)
        self.assertEqual((first['source_graphs_bound'], first['builder_graphs_bound']), (14, 12))
        self.assertIs(first['all_complete_predecessors_recovered'], True)
        for key in ('native_release_execution_claimed', 'historical_qualification_transferred',
                    'whole_cold_qualified', 'whole_release_qualified',
                    'whole_native_delivery_qualified', 'whole_program_retirement'):
            self.assertIs(first[key], False)
        self.assertEqual(before, {name: current.compiler._read(ROOT / name) for name in current.RETAINED})
        self.assertEqual(graphs, {stage: current.compiler._read(ROOT / current.graph_path(stage))
                                 for stage in current.STAGES})


if __name__ == '__main__':
    unittest.main()
