"""Whole predecessor recovery and refusal checks for the observed shared stages."""
from copy import deepcopy
from hashlib import sha1
from pathlib import Path
import unittest

from tools import hia_current_shared_stage_binding as current

ROOT = Path(__file__).resolve().parents[1]


class CurrentSharedStageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = current.load_profile(ROOT)
        cls.compiler_profile = current.previous.load_profile(ROOT)
        cls.proof_profile = current.proof.load_profile(ROOT)

    def test_all_fourteen_complete_graphs_recover_the_original_git_objects(self):
        for stage in current.previous.STAGES:
            with self.subTest(stage=stage):
                raw = current.read(current.previous.graph_path(stage))
                arguments = dict(profile=self.profile, compiler_profile=self.compiler_profile,
                                 proof_profile=self.proof_profile)
                self.assertEqual(current.bind_graph(raw, stage, **arguments), raw)
                original = current.git_predecessor(raw, stage, **arguments)
                row = self.compiler_profile['graphs'][stage]
                self.assertEqual(current.pin(original), row['previous'])
                self.assertEqual(sha1(b'blob ' + str(len(original)).encode() + b'\0' + original).hexdigest(),
                                 row['git_previous_blob'])
                self.assertEqual(current.bind_graph(original, stage, **arguments), raw)

    def test_shared_layers_preserve_every_operation_and_original_comparison(self):
        changed = 0
        for stage in current.STAGES:
            row = self.profile['graphs'][stage]
            raw = current.previous.before_inventory(current.read(row['path']), stage,
                                                    profile=self.compiler_profile)
            before = current.predecessor(raw, stage, profile=self.profile)
            self.assertEqual(current.pin(before), row['before'])
            self.assertEqual(sha1(b'blob ' + str(len(before)).encode() + b'\0' + before).hexdigest(),
                             row['git_before_blob'])
            a, b = (current.previous.toolchain.parse_graph(value) for value in (before, raw))
            self.assertEqual(a[0], b[0])
            self.assertEqual([x[:3] for x in a[1]], [x[:3] for x in b[1]])
            self.assertEqual([(i, x) for i, x in enumerate(a[1]) if x[0] in (7, 8)],
                             [(i, x) for i, x in enumerate(b[1]) if x[0] in (7, 8)])
            changes = [i for i, (old, new) in enumerate(zip(a[1], b[1], strict=True)) if old != new]
            self.assertEqual(changes, [edit['node'] for edit in row['edits']])
            self.assertEqual(sum(x[0] == 8 for x in b[1]), row['comparisons'])
            changed += len(changes)
        self.assertEqual(changed, 27)

    def test_inventory_changes_only_the_twelve_source_builder_digests(self):
        compiler = current.previous
        old = self.compiler_profile['current_builder']
        new = compiler.COLLECTION_BUILDER
        changed = []
        for stage in compiler.STAGES:
            raw = current.read(compiler.graph_path(stage))
            before = compiler.before_inventory(raw, stage, profile=self.compiler_profile)
            self.assertEqual(compiler.inventory_graph(before, stage, profile=self.compiler_profile), raw)
            if stage not in self.compiler_profile['builder_stages']:
                self.assertEqual(before, raw)
                continue
            changed.append(stage)
            left, right = [compiler.toolchain.parse_graph(g) for g in (before, raw)]
            self.assertEqual(left[0], right[0])
            edits = [(a, b) for a, b in zip(left[1], right[1], strict=True) if a != b]
            self.assertEqual(len(edits), 1)
            a, b = edits[0]
            self.assertEqual(a[:3], b[:3])
            self.assertEqual((a[0], a[3].hex(), b[3].hex()), (12, old['sha256'], new['sha256']))
            with self.assertRaises(ValueError):
                compiler.inventory_graph(raw, stage, profile=self.compiler_profile)
        self.assertEqual(changed, self.compiler_profile['builder_stages'])
        self.assertEqual(len(changed), 12)

    def test_extra_typed_literal_consumer_and_wrong_role_comparison_are_refused(self):
        stage = 'generation_prepare'
        row = self.profile['graphs'][stage]
        raw = current.read(row['path'])
        count, original = current.previous.toolchain.parse_graph(raw)
        literal, view = row['edits'][0]['handle'], row['edits'][0]['view']
        nodes = list(original)
        index = next(i for i, node in enumerate(nodes) if node[0] == 8
                     and i > row['edits'][2]['view_node'] and literal not in node[2] and view not in node[2])
        nodes[index] = (8, 0, (literal, row['edits'][2]['view']), b'')
        with self.assertRaisesRegex(ValueError, 'extra data consumer'):
            current.original_graph(current.previous.toolchain.encode_graph(count, nodes), stage)
        nodes = list(original)
        index = row['edits'][0]['consumers'][0]
        nodes[index] = (8, 0, (view, row['edits'][2]['handle']), b'')
        with self.assertRaises(ValueError):
            current.original_graph(current.previous.toolchain.encode_graph(count, nodes), stage)

    def test_unknown_partial_or_mutable_graphs_never_enter_the_current_domain(self):
        raw = current.read(self.profile['graphs']['llvm_public']['path'])
        changed = bytearray(raw)
        changed[-1] ^= 1
        for invalid in (raw[:-1], raw + b'\0', bytes(changed), bytearray(raw)):
            with self.subTest(kind=type(invalid).__name__, size=len(invalid)):
                with self.assertRaises(ValueError):
                    current.predecessor(invalid, 'llvm_public', profile=self.profile)
        with self.assertRaises(ValueError):
            current.original_graph(raw, 'generation_root')

    def test_complete_original_comparison_sequence_cannot_be_reduced_or_relabelled(self):
        report = current.checked_observation(self.profile)
        for stage in current.STAGES:
            nodes = current.previous.toolchain.parse_graph(current.read(self.profile['graphs'][stage]['path']))[1]
            rows = report['strict_replays'][stage][0]['comparisons']
            current._comparisons(rows, nodes, strict=True)
            missing, reordered, lied = deepcopy(rows), deepcopy(rows), deepcopy(rows)
            missing.pop()
            reordered[0], reordered[1] = reordered[1], reordered[0]
            lied[0]['matched'] = False
            for invalid in (missing, reordered, lied):
                with self.assertRaises(ValueError):
                    current._comparisons(invalid, nodes, strict=True)

    def test_preparation_is_idempotent_and_cannot_claim_whole_release_qualification(self):
        names = {*current.PATHS, *current.proof.PATHS, *self.profile['retained_inputs']}
        before = {name: current.compiler._read(ROOT / name) for name in names}
        first = current.prepare(ROOT)
        second = current.prepare(ROOT, write=True)
        self.assertEqual(first, second)
        self.assertEqual((first['source_graphs_bound'], first['shared_stages'],
                          first['shared_identity_literals']), (14, 2, 27))
        self.assertIs(first['all_complete_predecessors_recovered'], True)
        for key in current.FALSE_CLAIMS:
            self.assertIs(first[key], False)
        self.assertEqual(before, {name: current.compiler._read(ROOT / name) for name in names})


if __name__ == '__main__':
    unittest.main()
