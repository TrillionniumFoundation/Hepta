"""Current encoder integration and refusal controls; no native qualification."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from tools import hia_native_encoder_profile as current
from tools import hia_native_encoder_source_successor as source
from tools import hia_scalar_workspace_native_prepare as previous

ROOT = Path(__file__).resolve().parents[1]


class NativeEncoderProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.preparation = current.preparation()

    def test_full_source_relations_reconstruct_every_original_endpoint(self):
        capture = previous.custody._Capture(ROOT)
        selected = source.relation(capture.take)
        for name in source.RELATIONS:
            actual = capture.take(name)
            before = source.predecessor(actual, name, selected)
            row = selected['source_relations'][name]
            self.assertEqual(source.pin(before), row['before'])
            self.assertEqual(source.pin(actual), row['after'])
            self.assertEqual(previous.catalogs.engine.project(before, row, reverse=False), actual)
        self.assertEqual(set(selected['additions']), set(source.NEW_SOURCES) - {source.SELF, source.PROFILE})
        self.assertTrue(all(value is False for value in selected['qualification'].values()))
        capture.verify()

    def test_each_changed_added_or_retained_input_is_required_in_full(self):
        names = (*source.RELATIONS, *source.NEW_SOURCES, *source.PARENTS)
        for target in names:
            def read(name):
                raw = (ROOT / name).read_bytes()
                return raw + b' ' if name == target else raw
            with self.subTest(path=target), self.assertRaises(ValueError):
                source.relation(read)

    def test_original_pins_still_reject_current_encoders_and_catalog(self):
        with self.assertRaisesRegex(ValueError, 'complete current catalog or authoring addition'):
            previous.catalogs.checked_catalog_additions(lambda name: (ROOT / name).read_bytes())
        with self.assertRaisesRegex(ValueError, 'complete current authority'):
            previous.compose_authority((ROOT / source.AUTHORITY).read_bytes())
        with self.assertRaisesRegex(ValueError, 'complete package comparison support'):
            previous.catalogs.Comparison(ROOT)
        self.assertEqual(previous.CATALOG_PINS[source.AUTHORITY],
                         (113215, '5f833aaae7811d6323b635087f01e0099106e0397a415b7f4f677064b37dc772'))
        self.assertEqual(previous.catalogs.CURRENT_NATIVE_SOURCE_COUNT, 1884)

    def test_retained_comparison_uses_actual_separate_predecessor_files(self):
        capture = previous.custody._Capture(ROOT)
        with source.retained_comparison(capture) as compared:
            self.assertNotEqual(compared.current.root, ROOT)
            self.assertEqual(compared.current.root, compared.support.root)
            self.assertEqual(len(json.loads(compared.physical[source.AUTHORITY])['paths']), 1884)
            self.assertEqual(len(json.loads(compared.physical[source.COLD])['files']), 1883)
            for name, expected in previous.catalogs.PARENTS.items():
                raw = compared.support.take(name)
                self.assertEqual(source.pin(raw), expected)
                if name in source.CHANGED_ENCODERS:
                    self.assertNotEqual(raw, capture.take(name))
            self.assertTrue(all(value is False for value in compared.review['qualification'].values()))
        capture.verify()

    def test_current_selection_binds_real_1885_sources_and_unchanged_ndu_domain(self):
        selected = self.preparation.capture_selection(ROOT)
        record = selected.record()
        self.assertEqual(record['schema'], current.SCHEMA)
        self.assertEqual(record['profile'], current.PROFILE)
        self.assertEqual((record['source_count'], record['cold_source_count']), (1885, 1884))
        self.assertEqual((record['release']['stages'], record['release']['publications']), (37, 153))
        self.assertEqual((record['ndu_sources'], record['ndu_inputs'], record['ndu_outputs']), (89, 99, 8))
        self.assertEqual(record['ndu_profile'], 'constructor-dispatch-v99')
        self.assertEqual(record['encoder_source_relation'], {'path': source.PROFILE, **source.PROFILE_PIN})
        self.assertEqual(record['release']['retained_catalog_domain'],
                         {'native_sources': 1884, 'cold_sources': 1883, 'stages': 37, 'publications': 153})
        self.assertEqual(record['release']['retained_package_domain'], 'PHYSICAL_PREDECESSOR_PACKAGE_DATA_ONLY')
        for name in (*source.NEW_SOURCES, *source.RELATIONS, *source.PARENTS):
            self.assertIn(name, record['selection_sources'])
            self.assertEqual(record['selection_sources'][name]['sha256'], sha256((ROOT / name).read_bytes()).hexdigest())
        self.assertEqual(record['construction_plans'],
                         {name: source.pair(value) for name, value in previous.CONSTRUCTION_PLANS.items()})
        for key in ('historical_qualification_transferred', 'native_execution_claimed',
                    'whole_cold_qualified', 'whole_native_delivery_qualified'):
            self.assertIs(record[key], False)
        selected.verify()

    def test_all_original_preparation_assertions_and_process_owner_bodies_remain(self):
        old = ast.parse(Path(previous.retained.__file__).read_bytes())
        original = next(node for node in old.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        actual = self.preparation.selected_main().body[0]
        dump = lambda node: ast.dump(node, include_attributes=False)
        self.assertEqual([dump(node) for node in ast.walk(original) if isinstance(node, ast.Assert)],
                         [dump(node) for node in ast.walk(actual) if isinstance(node, ast.Assert)])
        for name in ('invoke', 'module', 'save', 'write_json'):
            before = next(node for node in ast.walk(original) if isinstance(node, ast.FunctionDef) and node.name == name)
            after = next(node for node in ast.walk(actual) if isinstance(node, ast.FunctionDef) and node.name == name)
            self.assertEqual(dump(before), dump(after), name)
        for changed in (Path(previous.__file__).read_bytes() + b' ', Path(previous.__file__).read_bytes()[:-1]):
            with self.assertRaises(ValueError):
                current.preparation_program(changed)

    def test_current_catalog_rejects_same_count_mutations_and_does_not_rewrite(self):
        path = ROOT / source.COLD
        before = previous.custody.history._read(path)
        self.preparation.write_cold_catalog(path, json.loads(before[0]))
        self.assertEqual(previous.custody.history._read(path), before)
        authority = (ROOT / source.AUTHORITY).read_bytes()
        self.assertEqual(self.preparation.compose_authority(authority), authority)
        selected = source.relation(lambda name: (ROOT / name).read_bytes())
        retained = source.catalog_predecessor(authority, cold=False, selected=selected)
        changed = json.loads(authority)
        changed['paths'][-1] = 'tools/undeclared-same-count.S'
        for raw in (retained, authority + b' ', source.canonical(changed)):
            with self.subTest(mutation=source.pin(raw)), self.assertRaises(ValueError):
                self.preparation.compose_authority(raw)

    def test_common_graph_and_metadata_keep_the_complete_original_domains(self):
        metadata = ROOT / previous.common.METADATA
        before = previous.custody.history._read(metadata)
        build = self.preparation.graph(ROOT)
        self.assertEqual(len(build.stages), 7)
        self.assertTrue(all(len(stage.bindings) <= 64 for stage in build.stages))
        self.assertEqual({f'{stage.index:02d}-{stage.name}.hiacases': previous.pin(stage.p.pack())
                          for stage in build.stages}, previous.CONSTRUCTION_PLANS)
        self.preparation.phases.publish_phase(ROOT, previous.common.METADATA, before[0])
        self.assertEqual(previous.custody.history._read(metadata), before)

    def test_real_encoder_authors_need_no_gnu_process_and_keep_exact_outputs(self):
        from tools import generate_hia_cold_sha_alias as alias
        from tools import generate_hia_scalar_workspace_pipeline as scalar
        with (patch('subprocess.run', side_effect=AssertionError('external author process')),
              patch('subprocess.check_output', side_effect=AssertionError('external author process'))):
            prefix, old, fast = alias.template()
            carrier, holes = scalar.template(root=ROOT)
        self.assertEqual((len(prefix), old, fast), (89, 80, 85))
        self.assertEqual(sha256(prefix).hexdigest(),
                         'f8854771debc2f88f8d51d1cdf3b55b2766fc5094531547169b2dd267b969f0b')
        self.assertEqual(len(carrier), 1354)
        self.assertEqual(sha256(carrier).hexdigest(),
                         '83137d7a326ac14fcbfa58ade2a5313a1f2bcf58b88874bccacdbc895b8cc30f')
        self.assertEqual(holes, {'workspace': 403, 'admission': 504, 'projector': 610,
                                 'module': 993, 'linker': 1202})

    def test_export_uses_all_original_readers_and_exact_new_author_calls(self):
        from tools import export_hia_scalar_workspace_bootstrap as old
        selected = current.export()
        self.assertEqual(selected.ORIGINALS, old.ORIGINALS)
        source.loaded_functions(selected, Path(old.__file__).read_bytes())
        actual = selected.expected_calls(ROOT, '/actual-native-producer')
        retained = old.expected_calls(ROOT, '/actual-native-producer')
        self.assertEqual(len(actual), len(retained))
        self.assertEqual([row[0] for row in actual], [row[0] for row in retained])
        for (label, module, arguments), (_, before, old_arguments) in zip(actual, retained):
            self.assertEqual(arguments, old_arguments)
            self.assertEqual(module, current.MODULE if before == previous.MODULE else before, label)
        self.assertEqual(selected.PROFILE, current.PROFILE)

    def test_publication_keeps_original_thirteen_product_methods(self):
        from tools import bind_hia_scalar_workspace_delivery as old
        selected = current.binding()
        modules = selected.modules()
        original = old.modules()
        self.assertIs(modules.publication.Observation.bind_delivery,
                      original.publication.Observation.bind_delivery)
        self.assertIs(modules.portable.project, original.portable.project)
        self.assertEqual(selected.PINS, old.PINS)
        self.assertEqual(selected.REPORTS, old.REPORTS)
        self.assertEqual(selected.PROFILE, current.PROFILE)
        self.assertNotEqual(selected.SCHEMA, old.SCHEMA)
        for changed in (Path(old.__file__).read_bytes() + b' ', Path(old.__file__).read_bytes()[:-1]):
            with self.assertRaises(ValueError):
                current.binding_program(changed)

    def test_source_only_observation_calls_the_real_contract_gate(self):
        from tools import build_hia_json_preflight as preflight
        observed = source.current_observation()
        self.assertEqual((observed['source_count'], observed['cold_source_count']), (1885, 1884))
        self.assertEqual(observed['development_count'], 28)
        self.assertEqual(observed['retained_comparison_domain'], 'PHYSICAL_PREDECESSOR_PACKAGE_DATA_ONLY')
        self.assertTrue(all(value is False for value in observed['qualification'].values()))
        if observed['contract_status'] == 'HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT':
            with self.assertRaisesRegex(ValueError, '^release source contract differs from the current source closure$'):
                preflight.current_sources()
        else:
            self.assertEqual(observed['contract_status'], 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED')
            self.assertEqual(set(preflight.current_sources()),
                             set(json.loads((ROOT / source.AUTHORITY).read_bytes())['paths']))

    def test_changed_loaded_parent_functions_are_refused(self):
        with patch.object(previous, 'capture_selection', lambda *_: None):
            with self.assertRaisesRegex(ValueError, 'loaded complete original function'):
                current.preparation()
        with patch.object(previous.worker, 'main', lambda: None):
            with self.assertRaisesRegex(ValueError, 'loaded complete original function'):
                self.preparation.author_function('worker')

    def test_actual_ndu_catalog_and_entry_help_paths_execute(self):
        for arguments in (['--ndu', '--check'], ['--catalog', '--check'], ['--help'],
                          ['--export', '--help'], ['--bind', '--help']):
            with self.subTest(arguments=arguments):
                result = subprocess.run([sys.executable, '-B', '-m', current.MODULE, *arguments],
                                        cwd=ROOT, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
                self.assertTrue(result.stdout)


    def test_original_owner_runpy_namespace_keeps_actual_function_custody(self):
        script = '''import runpy,sys
from types import FunctionType
sys.path.insert(0, ROOT)
main = sys.modules['__main__']
assert '__file__' not in vars(main)
sys.argv = [MODULE, '--ndu', '--check']
actual = runpy.run_module(MODULE, run_name='__main__')
assert sys.modules['__main__'] is main and '__file__' not in vars(main)
assert actual['_capture'].__globals__ is actual
actual['_capture']().verify()
original = actual['generate']
wrong_owner = FunctionType(original.__code__, dict(actual), original.__name__,
                           original.__defaults__, original.__closure__)
for changed in (lambda *args, **kwargs: None, wrong_owner):
    actual['generate'] = changed
    try:
        actual['_capture']()
    except ValueError as error:
        assert 'loaded complete original function differs' in str(error)
    else:
        raise AssertionError('changed function body or globals were admitted')
actual['generate'] = original
actual['_capture']().verify()
print('ORIGINAL_OWNER_RUNPY_CUSTODY_PASS')
'''
        result = subprocess.run([sys.executable, '-I', '-B', '-c',
                                 'ROOT=' + repr(str(ROOT)) + ';MODULE=' + repr(current.MODULE)
                                 + '\n' + script], cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        self.assertTrue(result.stdout.endswith(b'ORIGINAL_OWNER_RUNPY_CUSTODY_PASS\n'))
        command = ('import sys,runpy;sys.path.insert(0,' + repr(str(ROOT)) + ');'
                   'sys.argv=[' + repr(current.MODULE) + ", '--worker', '--help'];"
                   'runpy.run_module(' + repr(current.MODULE) + ",run_name='__main__')")
        result = subprocess.run([sys.executable, '-I', '-B', '-c', command],
                                cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        self.assertIn(b'--native-source-authority', result.stdout)


if __name__ == '__main__':
    unittest.main()
