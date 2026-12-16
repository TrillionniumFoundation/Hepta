"""Source/catalog/plan controls; no component image or produced target is run."""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_core_native_profile as current
from tools import hia_current_base_ndu_profile as ndu
from tools import hia_native_release_dependencies as dependencies
from tools import hia_reference_word_current_cold_profile as reference

ROOT = Path(__file__).resolve().parents[1]


class CurrentCoreNativeProfileDataTests(unittest.TestCase):
    def test_complete_catalogs_retain_all_prior_rows_and_only_three_additions(self):
        authority = (ROOT / current.AUTHORITY).read_bytes()
        cold = (ROOT / current.COLD_FILES).read_bytes()
        old_authority = current.predecessor_catalog(authority)
        old_cold = current.predecessor_catalog(cold, cold=True)
        self.assertEqual(current.pin(old_authority), current.PARENT_AUTHORITY)
        self.assertEqual(current.pin(old_cold), current.PARENT_COLD_FILES)
        self.assertEqual(current.compose_catalog(old_authority), authority)
        self.assertEqual(current.compose_catalog(authority), authority)
        self.assertEqual(current.compose_catalog(old_cold, cold=True), cold)
        self.assertEqual(current.compose_catalog(cold, cold=True), cold)
        a, c = json.loads(authority)['paths'], json.loads(cold)['files']
        self.assertEqual((len(a), len(c)), (1917, 1916))
        self.assertEqual(set(a) - set(json.loads(old_authority)['paths']), set(current.EXTRA_SOURCES))
        self.assertEqual(set(c) - set(json.loads(old_cold)['files']), set(current.EXTRA_SOURCES))
        self.assertEqual(set(a) - set(c), {current.SUPPORT})
        self.assertNotIn(current.SUPPORT, c)

    def test_complete_catalog_relation_rejects_other_rows_omissions_and_reordering(self):
        value = json.loads((ROOT / current.AUTHORITY).read_bytes())
        missing = deepcopy(value)
        missing['paths'].remove(current.EXTRA_SOURCES[0])
        changed_prior = deepcopy(value)
        old = next(name for name in value['paths'] if name not in current.EXTRA_SOURCES)
        changed_prior['paths'].remove(old)
        changed_prior['paths'].append('docs/other-native-source.txt')
        changed_prior['paths'].sort()
        added = deepcopy(value)
        added['paths'] = sorted([*added['paths'], 'docs/other-native-source.txt'])
        reordered = deepcopy(value)
        reordered['paths'][0:2] = reversed(reordered['paths'][0:2])
        for candidate in (missing, changed_prior, added, reordered):
            with self.subTest(candidate=candidate['paths'][:2]):
                with self.assertRaises(ValueError):
                    current.predecessor_catalog(current.document(candidate))
        cold = json.loads((ROOT / current.COLD_FILES).read_bytes())
        cold['files'].append(current.SUPPORT)
        cold['files'].sort()
        with self.assertRaises(ValueError):
            current.predecessor_catalog(current.document(cold), cold=True)

    def test_existing_normal_catalog_writer_emits_the_exact_two_selected_documents(self):
        expected = current.catalog_outputs(ROOT)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'docs').mkdir()
            for path, cold in ((current.AUTHORITY, False), (current.COLD_FILES, True)):
                raw = current.predecessor_catalog(expected[path], cold=cold)
                (root / path).write_bytes(raw)
            dependencies.synchronize_authorities(root, current.EXTRA_SOURCES)
            first = {path: (root / path).read_bytes() for path in expected}
            self.assertEqual(first, expected)
            dependencies.synchronize_authorities(root, current.EXTRA_SOURCES)
            self.assertEqual({path: (root / path).read_bytes() for path in expected}, first)
            self.assertEqual(sorted(str(path.relative_to(root)) for path in root.rglob('*')
                                    if path.is_file()), sorted(expected))

    def test_complete_actual_sources_choose_the_retained_v1_v1_div_backends(self):
        captured = ndu.Capture(ROOT)
        rows = current.captured_sources(captured)
        build = current.original.Build(ROOT)
        stage = current.original.Stage(build, 3, 'complete-vms')
        actual = []
        for short, role, size, digest, expected in current.COMPONENTS:
            raw = (ROOT / current.original.BOOT / (role + '.hepta')).read_bytes()
            self.assertEqual((len(raw), sha256(raw).hexdigest()), (size, digest))
            self.assertEqual(rows[short]['normal_backend_profile'], expected)
            actual.append(stage.profile(role))
        self.assertEqual(actual, ['v1', 'v1', 'div'])
        captured.verify()

    def test_complete_original_graph_is_retained_with_three_raw_publications(self):
        options = {'source_phase_profile': current.original.SOURCE_FRAME_PROFILE,
                   'qualification_factory_profile': current.original.QUALIFICATION_FACTORY_PROFILE}
        previous = reference.graph(ROOT, **options)
        selected = current.graph(ROOT, **options)
        relation = current.graph_relation(previous, selected)
        self.assertEqual(relation['retained_nodes'], 4955)
        self.assertEqual((relation['qualification_roots'], relation['qualification_phases'],
                          relation['qualification_bindings']), (58, 60, 907))
        self.assertEqual(relation['additional_native_calls'], 9)
        self.assertEqual((len(previous.publications), len(selected.publications)), (74, 77))
        self.assertEqual([len(stage.bindings) for stage in previous.stages], [32, 40, 37, 13, 33, 33, 32])
        self.assertLessEqual(max(len(stage.bindings) for stage in selected.stages), 64)
        self.assertFalse(relation['qualification_inherited'])
        for item in current.PUBLICATIONS:
            self.assertEqual((item['mode'], item['flags'], item['max_bytes']), (0o400, 1, 1 << 20))
        # A changed prior binding must fail even when all plan node bytes match.
        broken = deepcopy(selected)
        binding = next(row for row in broken.stages[6].bindings if row['kind'] == 2)
        binding['index'] += 1
        with self.assertRaises(ValueError):
            current.graph_relation(previous, broken)
        evidence = os.environ.get('HIA_CURRENT_CORE_NATIVE_PROFILE_DATA')
        if evidence is not None:
            target = Path(evidence).resolve(strict=True)
            self.assertTrue(target.is_dir())
            (target / 'PLAN_RELATION.json').write_bytes(current.document(relation))
            for label, graph in (('retained', previous), ('selected', selected)):
                for stage in graph.stages:
                    (target / (label + '-' + str(stage.index) + '.hiacases')).write_bytes(stage.p.pack())

    def test_new_normal_entries_inverse_to_the_complete_unchanged_old_entries(self):
        for kind, old, new in (
                ('prepare', 'tools/hia_native_cold_prepare.py', current.PREPARE_PATH),
                ('worker', 'tools/generate_hia_native_worker_sources.py', current.WORKER_PATH)):
            old_raw = (ROOT / old).read_bytes()
            actual = (ROOT / new).read_bytes()
            self.assertEqual(actual, current.wrapper_source(kind, old_raw))
            self.assertEqual(current.pin(old_raw), current.PARENT_INPUTS[old])
            current.check_wrapper(ROOT / new, kind)
            if kind == 'prepare':
                old_main = next(n for n in ast.parse(old_raw).body
                                if isinstance(n, ast.FunctionDef) and n.name == 'main')
                new_main = next(n for n in ast.parse(actual).body
                                if isinstance(n, ast.FunctionDef) and n.name == 'main')
                for name in ('invoke', 'module', 'write_json', 'save'):
                    a = next(n for n in old_main.body if isinstance(n, ast.FunctionDef) and n.name == name)
                    b = next(n for n in new_main.body if isinstance(n, ast.FunctionDef) and n.name == name)
                    self.assertEqual(ast.get_source_segment(old_raw.decode(), a),
                                     ast.get_source_segment(actual.decode(), b))
        original = (ROOT / ndu.SELF).read_bytes()
        selected = current.selected_ndu_source(original)
        functions = lambda raw: {node.name: ast.get_source_segment(raw.decode(), node)
                                for node in ast.parse(raw).body
                                if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        old, new = functions(original), functions(selected)
        self.assertEqual(set(old), set(new))
        self.assertEqual({name for name in old if old[name] != new[name]},
                         {'_actual_authority', 'checked_observation'})
        self.assertEqual(new['checked_observation'].replace('expected_paths = 1917',
                                                            'expected_paths = 1914'),
                         old['checked_observation'])

    def test_actual_ndu_package_bytes_are_unchanged_after_the_complete_new_relation(self):
        actual = current.package_policy(profile=current.NDU_PROFILE, root=ROOT)
        self.assertEqual(actual, (ROOT / 'examples/hia_bootstrap/ndu_package_members.hepta').read_bytes())
        self.assertEqual(current.pin((ROOT / ndu.SELF).read_bytes()), current.PARENT_INPUTS[ndu.SELF])

    def test_original_ndu_profile_does_not_accept_the_new_authority(self):
        captured = ndu.Capture(ROOT)
        with self.assertRaises(ValueError):
            ndu._actual_authority(captured)
        captured.verify()
        with self.assertRaises(ValueError):
            reference.compose_authority((ROOT / current.AUTHORITY).read_bytes())


if __name__ == '__main__':
    unittest.main()
