"""Real-file/Git controls for exec-release cold custody; no native code executes.

The full native data admission and Git object checks run on explicitly synthetic
fixtures. Producer boundary stubs always stop before native compilation/install
and cannot create a finite qualification or replace the original five methods.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from tests import test_hia_component_cold_readback as cold_fixture
from tools import read_hia_exec_release as reader
from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS
from tools.hia_component_cold_readback import native_cold_inputs
from tools.hia_component_input_custody import capture_component_custody


ROOT = Path(__file__).resolve().parents[1]
encoded = cold_fixture.encoded


class ExecReleaseColdInputTests(unittest.TestCase):
    write_cold = cold_fixture.ComponentColdReadbackTests.write_cold

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root,
                                       text=True, stderr=subprocess.STDOUT).strip()

    def commit(self, *args):
        self.git('-c', 'user.name=Exec custody control', '-c',
                 'user.email=control@example.invalid', 'commit', '-qm',
                 'synthetic files, no native execution', *args)

    def setUp(self):
        cold_fixture.ComponentColdReadbackTests.setUp(self)
        names = set(reader.EXEC_INPUTS) | set(reader.INSTALL_INPUTS) | {
            'tools/hia_sqlite_build_inputs.py', *NATIVE_CUSTODY_INPUTS}
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(('synthetic unexecuted input: ' + name + '\n').encode())
        self.paths = sorted(set(self.paths) | {
            name for name in names if name.endswith(('.hepta', '.S'))})
        authority = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
        contract_name = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
        (self.root / authority).write_bytes(encoded({
            'schema': 'hepta.hia.native-source-authority.v1', 'paths': self.paths}))
        self.sources = {name: sha256((self.root / name).read_bytes()).hexdigest()
                        for name in self.paths if name != contract_name}
        contract = json.loads((self.root / 'docs/HIA_NATIVE_SELFHOST_METADATA.json').read_bytes())
        contract['source_identity']['files'] = dict(self.sources)
        (self.root / contract_name).write_bytes(encoded(contract))
        self.sources[contract_name] = sha256((self.root / contract_name).read_bytes()).hexdigest()
        self.git('add', '.')
        self.commit()
        self.head = self.git('rev-parse', 'HEAD')
        self.report['source_manifest'] = self.sources
        self.write_cold(self.report)
        self.index_path = self.cold.with_suffix('.generations.json')
        index = json.loads(self.index_path.read_bytes())
        index['source_head'] = self.head
        self.index_path.write_bytes(encoded(index))
        self.inputs = native_cold_inputs(self.root, self.cold, read=Path.read_bytes)
        self.authority = {
            'schema': 'hepta.hia.exec-release-native-cold-inputs.v1',
            'source_head': self.head,
            'cold_report': {'path': str(self.cold), **reader.pin(self.cold.read_bytes())},
            'generation_index': {'path': str(self.index_path), **reader.pin(self.index_path.read_bytes())},
            'generations': [{'name': 'B' + str(index), 'path': str(path),
                            **reader.pin(path.read_bytes())}
                            for index, path in enumerate(self.images, 1)],
            'host_authoring_is_native_qualified': False,
        }
        self.ledger_paths = {str(path) for path, _ in self.inputs.files}
        self.build = self.component(reader.EXEC_INPUTS)
        self.installer = self.component(reader.INSTALL_INPUTS)

    def component(self, names):
        captured = {name: (self.root / name).read_bytes()
                    for name in (*names, 'tools/hia_sqlite_build_inputs.py')}
        development = {name: (self.root / name).read_bytes() for name in NATIVE_CUSTODY_INPUTS}
        return {
            'source_manifest': self.sources,
            'compiler_sha256': sha256(self.compiler).hexdigest(),
            'cold_report_sha256': sha256(self.cold.read_bytes()).hexdigest(),
            'source_sha256': {name: sha256(captured[name]).hexdigest() for name in names},
            'component_inputs': {name: sha256(raw).hexdigest() for name, raw in captured.items()},
            'development_inputs': {name: sha256(raw).hexdigest() for name, raw in development.items()},
            'component_input_custody': capture_component_custody(self.compiler,
                self.cold.read_bytes(), self.sources, {**captured, **development}, root=self.root),
        }

    def authority_read(self, authority=None, *, development=False, paths=None):
        return reader.native_authority(reader.Capture(), self.root,
            {'native_cold_authority': self.authority if authority is None else authority},
            self.sources, development, self.ledger_paths if paths is None else paths)

    def component_read(self, build=None, inputs=None, names=None):
        return reader.component_custody(reader.Capture(), self.root,
            self.build if build is None else build, self.compiler,
            self.inputs if inputs is None else inputs,
            reader.EXEC_INPUTS if names is None else names)

    def test_complete_native_authority_retains_five_original_files_and_both_domains(self):
        inputs = self.authority_read()
        self.assertEqual(inputs.files, self.inputs.files)
        self.assertEqual(inputs.source_head, self.head)
        captured = self.component_read(inputs=inputs)
        for name in reader.FIXED_HOST_SOURCES:
            self.assertIn(name, captured)
            self.assertIn(name, self.build['component_input_custody']['host_authoring_inputs'])
            self.assertNotIn(name, self.sources)
        self.component_read(self.installer, inputs, reader.INSTALL_INPUTS)
        self.assertFalse(self.authority['host_authoring_is_native_qualified'])

    def test_captured_report_copy_without_its_original_index_cannot_be_authority(self):
        copied = self.base / 'captured-cold.json'
        copied.write_bytes(self.cold.read_bytes())
        changed = deepcopy(self.authority)
        changed['cold_report']['path'] = str(copied)
        with self.assertRaises(ValueError):
            self.authority_read(changed)
        copied.with_suffix('.generations.json').write_bytes(self.index_path.read_bytes())
        with self.assertRaisesRegex(ValueError, 'exact original report'):
            self.authority_read(changed)
        self.assertEqual(self.authority_read().files, self.inputs.files)

    def test_missing_index_and_each_changed_physical_generation_are_refused(self):
        index_raw = self.index_path.read_bytes()
        self.index_path.unlink()
        with self.assertRaises(ValueError):
            self.authority_read()
        self.index_path.write_bytes(index_raw)
        for path in self.images:
            with self.subTest(path=path.name):
                path.write_bytes(self.compiler + b'changed')
                with self.assertRaises(ValueError):
                    self.authority_read()
                path.write_bytes(self.compiler)

    def test_declared_generation_order_path_and_complete_capture_ledger_are_required(self):
        for mutation in ('order', 'path', 'pin', 'false-native-claim'):
            changed = deepcopy(self.authority)
            if mutation == 'order':
                changed['generations'].reverse()
            elif mutation == 'path':
                changed['generations'][2]['path'] = str(self.images[0])
            elif mutation == 'pin':
                changed['generation_index']['bytes'] += 1
            else:
                changed['host_authoring_is_native_qualified'] = True
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.authority_read(changed)
        for path in self.ledger_paths:
            with self.subTest(missing=path), self.assertRaisesRegex(ValueError, 'every original'):
                self.authority_read(paths=self.ledger_paths - {path})

    def test_native_phase_check_and_original_180_plus_3_limits_still_refuse(self):
        original, index_raw = self.cold.read_bytes(), self.index_path.read_bytes()
        for field, value in (('nested_wall_elapsed_ns', 180_000_000_001),
                             ('cleanup_wall_elapsed_ns', 3_000_000_001),
                             ('phases', self.report['phases'][:-1])):
            changed = deepcopy(self.report)
            changed[field] = value
            self.write_cold(changed)
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.authority_read()
        changed = deepcopy(self.report)
        changed['checks'][next(iter(changed['checks']))] = 1
        self.write_cold(changed)
        with self.assertRaises(ValueError):
            self.authority_read()
        self.cold.write_bytes(original)
        self.index_path.write_bytes(index_raw)
        self.authority_read()

    def test_another_campaign_head_cannot_lend_unchanged_native_source_bytes(self):
        index = json.loads(self.index_path.read_bytes())
        index['source_head'] = '1' * 40
        self.index_path.write_bytes(encoded(index))
        inputs = native_cold_inputs(self.root, self.cold, read=Path.read_bytes)
        with self.assertRaisesRegex(ValueError, 'another native cold campaign'):
            self.component_read(inputs=inputs)
        self.commit('--allow-empty')
        with self.assertRaises(ValueError):
            self.component_read()

    def test_fixed_owner_setup_and_original_cannot_be_removed_from_host_custody(self):
        for name in reader.FIXED_HOST_SOURCES:
            for field in ('source_sha256', 'component_inputs'):
                changed = deepcopy(self.build)
                changed[field].pop(name)
                with self.subTest(name=name, field=field), self.assertRaises(ValueError):
                    self.component_read(changed)
        for field in ('component_input_custody', 'development_inputs'):
            changed = deepcopy(self.build)
            changed.pop(field)
            with self.subTest(missing=field), self.assertRaises(ValueError):
                self.component_read(changed)

    def test_changed_fixed_host_file_and_concealed_git_change_are_refused(self):
        name = reader.FIXED_HOST_SOURCES[0]
        path = self.root / name
        self.git('update-index', '--assume-unchanged', name)
        path.write_bytes(path.read_bytes() + b'concealed change\n')
        with self.assertRaises(ValueError):
            self.component_read()

    def test_retained_inputs_refuse_post_capture_report_index_and_generation_changes(self):
        for path, original in self.inputs.files:
            with self.subTest(path=path.name):
                path.write_bytes(original + b'changed after complete capture')
                with self.assertRaises(ValueError):
                    self.inputs.unchanged()
                path.write_bytes(original)
        self.inputs.unchanged()

    def test_legacy_and_dev_keep_original_branch_without_native_authority(self):
        for development in (False, True):
            self.assertIsNone(reader.native_authority(reader.Capture(), self.root,
                {}, self.sources, development, set()))
        with self.assertRaisesRegex(ValueError, 'DEV'):
            self.authority_read(development=True)

    def test_producer_selects_only_original_physical_b3_and_retains_all_inputs(self):
        from tools import qualify_hia_exec_release as producer
        run = producer.Run(self.base / 'capture')
        with patch.object(producer, 'read_cold_build_inputs',
                side_effect=lambda path: native_cold_inputs(self.root, path, read=Path.read_bytes)):
            inputs, authority = producer.capture_native_cold(run, self.images[-1], self.cold, self.sources)
            self.assertEqual(authority, self.authority)
            self.assertEqual(inputs.files, self.inputs.files)
            self.assertTrue({path for path, _ in self.inputs.files} <= set(run.captured))
            with self.assertRaisesRegex(AssertionError, 'physical B3'):
                producer.capture_native_cold(run, self.images[0], self.cold, self.sources)

    def test_qualifier_passes_original_compiler_and_report_to_installer(self):
        from tools import qualify_hia_exec_release as producer
        seen = []

        def original(run, identity):
            raw = producer.wire({'cases': [{'id': name, 'source_hex': b'unexecuted'.hex()}
                                          for name in producer.VALID_CASES]})
            path = run.remember(run.directory / (identity + '.json'), raw)
            run.commands.append({'id': identity, 'group': 'original',
                                 'original': {'path': str(path), **producer.pin(raw)}})
            return raw

        def build(folder, compiler, cold, **_):
            folder.mkdir()
            (folder / 'captured-compiler.image.bin').write_bytes(self.compiler)
            (folder / 'captured-cold.json').write_bytes(self.cold.read_bytes())
            (folder / 'build.json').write_bytes(encoded(self.build))
            path = folder / 'hia-exec-release'
            path.write_bytes(b'synthetic boundary only, never executable')
            return path

        def stop(run, compiler, cold, development):
            seen.append((compiler, cold, development))
            raise ValueError('control stops before installer construction')

        with patch.object(producer, 'ROOT', self.root), \
                patch.object(producer, 'current_sources', return_value=self.sources), \
                patch.object(producer.Run, 'original', original), \
                patch.object(producer, 'request_cases', return_value=[]), \
                patch.object(producer, 'build', side_effect=build), \
                patch.object(producer, 'installer', side_effect=stop), \
                patch.object(producer, 'read_cold_build_inputs', side_effect=lambda path:
                    native_cold_inputs(self.root, path, read=Path.read_bytes)):
            report = producer.qualify(self.base / 'boundary', self.images[-1], self.cold)
        self.assertEqual(seen, [(self.images[-1], self.cold, False)])
        self.assertEqual(report['status'], 'HOLD')
        self.assertEqual(report['native_cold_authority'], self.authority)
        self.assertEqual(len(report['commands']), 2)
        self.assertIn('control stops before installer construction', report['errors'][0])

    def test_independent_reader_admission_imports_no_product_producer_vm_or_compiler(self):
        authority = self.base / 'authority.json'
        authority.write_bytes(encoded(self.authority))
        build = self.base / 'component.json'
        build.write_bytes(encoded(self.build))
        code = '''import importlib.abc,json,pathlib,sys
sys.path.insert(0,sys.argv[1])
class RefuseExecution(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname=='hepta' or fullname.startswith(('hepta.','tests.','tools.build_','tools.generate_','tools.qualify_')):
   raise AssertionError('forbidden independent reader import: '+fullname)
sys.meta_path.insert(0,RefuseExecution())
from tools import read_hia_exec_release as r
root=pathlib.Path(sys.argv[2]);authority=json.loads(pathlib.Path(sys.argv[3]).read_bytes());build=json.loads(pathlib.Path(sys.argv[4]).read_bytes())
paths={authority['cold_report']['path'],authority['generation_index']['path'],*[x['path'] for x in authority['generations']]}
capture=r.Capture();inputs=r.native_authority(capture,root,{'native_cold_authority':authority},build['source_manifest'],False,paths)
r.component_custody(capture,root,build,inputs.compiler_bytes,inputs,r.EXEC_INPUTS)
inputs.unchanged();capture.stable()
'''
        result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', code,
            str(ROOT), str(self.root), str(authority), str(build)], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stdout, b'')


if __name__ == '__main__':
    unittest.main()
