"""Current borrowed HIA owners and complete retained prototype boundaries."""
from __future__ import annotations
import copy
from hashlib import sha256
import importlib
import json
from pathlib import Path
import struct
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_borrowed_history as archive
from tools import hia_borrowed_history as history
from tools import hia_borrowed_pipeline_cases as cases
from tools import generate_hia_borrowed_workspace as workspace
from tools import generate_hia_borrowed_pipeline as pipeline
from tools import generate_hia_borrowed_release as release
from tools.qualify_hia_borrowed_native import Custody, completed

ROOT = Path(__file__).resolve().parents[1]


class BorrowedPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retained = history.read_history(ROOT)
        cls.archive_bytes = (ROOT / archive.FIXTURE).read_bytes()

    def test_complete_original_git_sources_are_retained_as_unqualified_data(self):
        self.assertEqual(set(self.retained), set(archive.SOURCES))
        self.assertEqual(len(self.retained), 25)
        value = json.loads(self.archive_bytes)
        self.assertEqual(value['commit'], archive.COMMIT)
        self.assertTrue(all(value[name] is False for name in (
            'historical_tests_executed', 'native_qualification_transferred',
            'whole_native_delivery_qualified')))
        self.assertEqual(value['absent_generated_assets'], list(archive.BORROWED_ASSETS))
        self.assertEqual(sha256(self.retained['examples/hia_bootstrap/selfhost.hepta']).hexdigest(),
                         history.COMPILER_SHA256)

    def test_archive_is_offline_and_rejects_changed_full_source_git_objects_and_scope(self):
        def refused(change):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                path = root / archive.FIXTURE
                path.parent.mkdir(parents=True)
                value = json.loads(self.archive_bytes)
                change(value)
                path.write_text(json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n')
                with self.assertRaises((ValueError, KeyError)):
                    history.read_history(root)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / archive.FIXTURE
            path.parent.mkdir(parents=True)
            path.write_bytes(self.archive_bytes)
            self.assertEqual(history.read_history(root), self.retained)
        refused(lambda v: v.update(native_qualification_transferred=True))
        refused(lambda v: v.update(root_tree='0' * 40))
        refused(lambda v: v.update(absent_generated_assets=[]))
        def source(v):
            name = archive.SOURCES[0]
            v['sources'][name].update(archive.packed(self.retained[name] + b'\n'))
        refused(source)
        def commit(v):
            row = v['git_objects'][archive.COMMIT]
            row.update(archive.packed(history.unpack(row) + b'\n'))
        refused(commit)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / archive.FIXTURE
            path.parent.mkdir(parents=True)
            path.write_bytes(self.archive_bytes[:-2] + b',"native_qualification_transferred":false}\n')
            with self.assertRaises(ValueError):
                history.read_history(root)

    def test_every_generated_hia_owner_matches_its_actual_author_and_original_caps(self):
        documents = []
        for stem in ('borrowed_module_frontend', 'borrowed_module_object', 'borrowed_module_linker',
                     'scalar_helper_module_frontend', 'scalar_helper_module_object'):
            owner = importlib.import_module('tools.generate_hia_' + stem)
            documents.append((owner.SOURCE_PATH, owner.document()))
        documents.extend((ROOT / path, workspace.document(role)) for role, path in workspace.SOURCES.items())
        documents.append((ROOT / pipeline.PACKER, pipeline.document()))
        self.assertEqual(len(documents), 8)
        for path, document in documents:
            with self.subTest(path=path.name):
                self.assertEqual(path.read_bytes(), render_assembly(document).encode())
                functions = document['functions']
                blocks = [block for fn in functions for block in fn['blocks']]
                self.assertLessEqual(len(functions), 128)
                self.assertLessEqual(len(blocks), 1536)
                self.assertLessEqual(sum(len(block['ops']) for block in blocks), 8192)
                for fn in functions:
                    self.assertLessEqual(len(fn['blocks']), 256)
                    values = {item['name'] for block in fn['blocks'] for item in (
                        *block['params'], *(v for op in block['ops'] for v in op['out']))}
                    self.assertLessEqual(len(values), 2048)
                self.assertTrue(all(len(block['params']) <= 16 for block in blocks))

    def test_real_f15_and_f37_complete_bodies_keep_both_original_modules(self):
        functions = history.original_functions(ROOT)
        for entry, expected in (('f15', 'compiler_parent'), ('f37', 'compiler_read64')):
            value = history.compiler_workspace(entry, ROOT)
            self.assertEqual(value['entry'], expected)
            self.assertEqual(len(value['modules']), 2)
            self.assertEqual(value['modules'][0]['core']['functions'], [functions['f15']])
            self.assertEqual(value['modules'][1]['core']['functions'], [functions['f37']])
            self.assertEqual(value['modules'][0]['imports'], [
                {'alias': 'f37', 'module': 'compiler_read64', 'symbol': 'f37'}])

    def test_complete_finite_cases_distinguish_full_u64_and_all_sixteen_slots(self):
        positives, values = cases.positives(ROOT)
        observed = cases.observations(values)
        refused = cases.refusals(ROOT)
        self.assertEqual((len(positives), len(observed), len(refused)), (5, 13, 13))
        self.assertEqual(len({row[0] for row in observed}), len(observed))
        self.assertEqual(sum(row[-1] for row in observed), 4)
        self.assertEqual(len(values), 15)
        self.assertTrue(all(1 << 63 < value < 1 << 64 for value in values))
        self.assertNotEqual(sum(v * (2 * i + 1) for i, v in enumerate(values)) & cases.MASK,
                            sum(v * (2 * i + 1) for i, v in enumerate(reversed(values))) & cases.MASK)
        fn = positives['slots-direct'][0]['modules'][1]['core']['functions'][0]
        self.assertEqual(fn['params'], [{'name': 'buf', 'type': 'mutbuf'}]
                         + [{'name': 'a' + str(i), 'type': 'u64'} for i in range(15)])
        f47 = next(row[1] for row in refused if row[0] == 'original-f47-outside-profile')
        functions = f47['modules'][0]['core']['functions']
        self.assertEqual((len(functions), sum(len(fn['blocks']) for fn in functions)), (14, 55))

    def test_independent_hia_carrier_prefix_has_complete_fixed_call_inventory(self):
        prefix, holes = pipeline.template(ROOT)
        self.assertEqual(len(prefix), 1372)
        self.assertEqual(sha256(prefix).hexdigest(),
                         'f87ff04d2188af8c1b9e0c98d754fe856993abd47a8d038004b7250158692119')
        self.assertEqual(holes, {'workspace': 400, 'admission': 501, 'projector': 607,
                                 'module': 1009, 'linker': 1218})
        self.assertEqual(prefix[96:112], bytes(16))
        for at in holes.values():
            self.assertEqual(prefix[at - 1:at + 4], b'\xe8' + bytes(4))

    def test_release_dag_compiles_captures_and_rechecks_complete_owners(self):
        recipe = release.build_recipe(ROOT)
        self.assertEqual((ROOT / release.RECIPE).read_bytes(), recipe.binary())
        self.assertEqual(tuple(recipe.published), ('hia-workspace-borrowed-link',))
        self.assertEqual(set(recipe.compiled), set(release.COMPILED))
        self.assertTrue(set(release.SOURCES) <= set(recipe.source_views))
        self.assertLessEqual(len(recipe.nodes), 8192)
        self.assertLessEqual(recipe.next_handle, 2049)
        self.assertLessEqual(len(recipe.binary()), 1048576)
        for source in release.SOURCES:
            self.assertTrue(any(node[0] == 8 and recipe.source_views[source] in node[2]
                                for node in recipe.nodes))

    def test_physical_custody_refuses_same_bytes_replacement_chmod_and_parent_changes(self):
        for kind in ('replace', 'chmod', 'parent'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                parent = root / 'source'
                parent.mkdir()
                path = parent / 'input'
                path.write_bytes(b'complete-current-input')
                held = Custody()
                held.read(path)
                held.verify()
                if kind == 'replace':
                    path.unlink()
                    path.write_bytes(b'complete-current-input')
                elif kind == 'chmod':
                    path.chmod(0o400)
                else:
                    parent.rename(root / 'original')
                    parent.mkdir()
                    path.write_bytes(b'complete-current-input')
                with self.assertRaises(ValueError):
                    held.verify()

    def test_expected_failure_requires_real_before_deadline_closed_owner(self):
        from types import SimpleNamespace
        base = {'status': 'QUALIFICATION_FAILED', 'returncode': -4, 'supervisor_returncode': 1,
                'timed_out': False, 'exit_observed_before_deadline': True, 'terminated_descendants': 0,
                'cleanup': {'complete': True, 'observed_echild': True}}
        completed(SimpleNamespace(returncode=-4), base)
        for patch in ({'status': 'OWNED_PROCESS_COMPLETED'}, {'timed_out': True},
                      {'exit_observed_before_deadline': False}, {'terminated_descendants': 1},
                      {'supervisor_returncode': 0}, {'cleanup': {'complete': True, 'observed_echild': False}}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                completed(SimpleNamespace(returncode=-4), {**base, **patch})


if __name__ == '__main__':
    unittest.main()
