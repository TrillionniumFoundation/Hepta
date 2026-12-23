"""Fixed installed Typed APIs: actual three owners, data-only output, no tools fallback."""
from __future__ import annotations
import base64
import ctypes
from contextlib import ExitStack, contextmanager, nullcontext
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_contract as contract
from hepta import hia_native_helpers as helpers
from hepta import hia_scalar_modules as modules
from hepta import hia_typed_workspace_producer as producer_module
from hepta.hia_scalar_module_object_native import ModuleImageSelection
from tests import test_hia_scalar_modules_native as legacy

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'hepta.hia.agent.typed-scalar-workspace-elf.v1'
COLD = 'HEPTA_HIA_TYPED_WORKSPACE_INSTALLED_COLD_REPORT'
EVIDENCE = 'HEPTA_HIA_TYPED_WORKSPACE_INSTALLED_FIXTURE_EVIDENCE'
ROLES = ('graph', 'object', 'linker')


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def absent_process(*args, **kwargs):
    raise AssertionError('the installed Typed build attempted process or target execution')


@contextmanager
def no_target_processes():
    with ExitStack() as stack:
        stack.enter_context(patch.object(subprocess, 'Popen', absent_process))
        for name in ('system', 'execv', 'execve', 'execl', 'execlp', 'execvp',
                     'execvpe', 'posix_spawn', 'posix_spawnp'):
            if hasattr(os, name):
                stack.enter_context(patch.object(os, name, absent_process))
        yield


class TypedWorkspaceInstalledSourceTests(unittest.TestCase):
    def test_declared_adapter_reads_the_actual_selected_image_identity_shape(self):
        from hepta import hia_installed_module_workspace as declared
        from hepta import hia_scalar_module_object_native as images

        # Exercise the real selection constructor and its immutable identity.
        # Native mapping and graph transport are isolated here; the separate
        # native Agent gate executes the complete installed three-owner path.
        with tempfile.TemporaryDirectory(prefix='hia-module-identity-contract-') as folder:
            image_path = Path(folder) / 'unmapped-image.bin'
            image_path.write_bytes(b'source-control-only; never mapped or executed')
            image_sha256 = sha256(image_path.read_bytes()).hexdigest()
            source_sha256 = sha256(images.GRAPH_SOURCE.read_bytes()).hexdigest()
            manifest_raw = wire({
                'schema': images.GRAPH_SCHEMA, 'source_sha256': source_sha256,
                'image_path': str(image_path), 'image_sha256': image_sha256,
                'compiler_sha256': 'a' * 64,
            })
            manifest_path = Path(folder) / 'graph.json'
            manifest_path.write_bytes(manifest_raw)
            native = object.__new__(images.NativeCoreModuleGraph)
            native.image_sha256 = image_sha256
            native.admitted_source_sha256 = source_sha256
            with patch.object(images, '_installed_json_image', return_value=native) as mapping:
                selected = images.ModuleImageSelection(
                    'graph', str(manifest_path), sha256(manifest_raw).hexdigest())
            mapping.assert_called_once()
            self.assertIs(type(selected.identity), tuple)
            self.assertEqual(dict(selected.identity)['image_sha256'], image_sha256)

            scope = (SimpleNamespace(selections=(selected,)), object(), object())
            raw, projection, canonical = b'outer', b'projection', b'canonical'
            checked = SimpleNamespace(canonical_bytes=canonical)
            receipt, graph, linked, frames = object(), object(), object(), object()
            with patch.object(declared, '_capture_installed_scalar_scope', return_value=scope), \
                    patch.object(declared, '_check_module_images') as initial_check, \
                    patch.object(declared, '_link_module_workspace_with_projection',
                                 return_value=(checked, receipt, projection)) as link, \
                    patch.object(declared, 'check_module_workspace_receipt',
                                 return_value=(projection, graph)) as receipt_check, \
                    patch.object(declared, '_frames', return_value=(linked, frames)) as render, \
                    patch.object(declared, '_scalar_workspace_entry', return_value=b'entry') as entry, \
                    patch.object(declared, '_check_installed_scalar_source') as final_check:
                self.assertEqual(declared._prepare(raw, 'entry'),
                                 (scope, checked, receipt, projection, frames, b'entry'))
            initial_check.assert_called_once_with(scope[0].selections, scope)
            link.assert_called_once_with(raw, native=native, target=declared.TARGET)
            receipt_check.assert_called_once_with(receipt, raw, canonical, image_sha256)
            render.assert_called_once_with(projection, checked, graph, helper_v2=False)
            entry.assert_called_once_with(linked, graph, 'entry')
            final_check.assert_called_once_with(scope)

    def test_absent_and_empty_worker_scopes_refuse_before_graph_or_mapping(self):
        raw = wire(legacy.project())
        with tempfile.TemporaryDirectory(prefix='hia-typed-installed-source-') as folder:
            for empty in (False, True):
                scope = helpers.native_helpers_scope() if empty else nullcontext()
                with self.subTest(empty_worker_scope=empty), scope, \
                        patch.object(modules, 'link_workspace',
                                     side_effect=AssertionError('graph reached')) as graph, \
                        patch.object(modules, 'ModuleImageSelection',
                                     side_effect=AssertionError('mapping reached')) as mapping:
                    with self.assertRaises(ValueError):
                        modules.admit_installed_scalar_workspace(raw, entry='entry')
                    output = Path(folder) / ('empty' if empty else 'absent')
                    with self.assertRaises(ValueError):
                        modules.build_installed_scalar_workspace(
                            raw, output, entry='entry', expected_canonical_core=b'{}')
                    self.assertFalse(output.exists())
                    graph.assert_not_called()
                    mapping.assert_not_called()

    def test_source_public_contract_failure_cannot_fall_back_to_installed_scope(self):
        from tools import build_hia_json_preflight as builder
        options = {role + suffix: None for role in ROLES
                   for suffix in ('_manifest', '_manifest_sha256')}
        with tempfile.TemporaryDirectory(prefix='hia-typed-source-contract-') as folder, \
                patch.object(builder, 'current_sources',
                             side_effect=ValueError('original full source contract failed')) as authority, \
                patch.object(modules, '_capture_installed_scalar_scope',
                             side_effect=AssertionError('installed fallback reached')) as fallback, \
                patch.object(modules, 'ModuleImageSelection',
                             side_effect=AssertionError('image mapping reached')) as mapping:
            output = Path(folder) / 'unpublished'
            with self.assertRaisesRegex(ValueError, 'original full source contract failed'):
                modules.build_scalar_workspace(legacy.project(), output, entry='entry', **options)
            authority.assert_called_once_with()
            fallback.assert_not_called()
            mapping.assert_not_called()
            self.assertFalse(output.exists())


INSTALLED_CHILD = r'''import base64,ctypes,importlib.abc,json,os,subprocess,sys
from contextlib import ExitStack,contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
installed=Path(sys.argv[1]).resolve(strict=True)
inputs=json.loads(Path(sys.argv[2]).read_bytes())
output=Path(sys.argv[3]).resolve(strict=True)
sys.path.insert(0,str(installed))
class NoAuthoring(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in {'tools','tests'} or fullname.startswith(('tools.','tests.')):
            raise AssertionError('installed pipeline imported checkout authoring code')
sys.meta_path.insert(0,NoAuthoring())
from hepta import hia_agent_contract as contract
from hepta import hia_native_helpers as helpers
from hepta import hia_scalar_modules as modules
from hepta import hia_typed_workspace_producer as producer_module
from hepta import hia_scalar_module_object_native as images
from hepta import hia_core_module_graph_native as graph
locations={m.__name__:str(Path(m.__file__).resolve()) for m in
           (contract,helpers,modules,producer_module,images,graph)}
assert all(installed in Path(path).parents for path in locations.values())
for source in (images.GRAPH_SOURCE,images.SOURCE,images.LINK_SOURCE):
    assert installed in source.resolve(strict=True).parents
assert not any(name=='tools' or name.startswith('tools.') for name in sys.modules)
PROFILE='hepta.hia.agent.typed-scalar-workspace-elf.v1'
roles=('graph','object','linker')
options=inputs['options']
selection=(PROFILE,*(options[role+suffix] for role in roles
                     for suffix in ('_manifest','_manifest_sha256')))
raw=base64.b64decode(inputs['workspace_base64'],validate=True)
assert sha256(raw).hexdigest()==inputs['workspace_sha256']
def write_record(name,value):
    (output/name).write_text(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n')
def forbidden(*args,**kwargs):
    raise AssertionError('unexecuted build attempted process/target execution')
@contextmanager
def selected_scope(graph_after=None):
    counts={'graph':0,'module_object':0,'linker':0}
    with helpers.native_helpers_scope(typed_workspace_owner=selection), \
         producer_module.typed_workspace_producer_scope(PROFILE,**options) as producer, \
         ExitStack() as stack:
        binding=helpers.require_typed_workspace_composition(selection)
        assert producer.composition is binding
        assert [dict(s.identity) for s in binding.selections]==inputs['native_images']
        for key,selected in zip(counts,binding.selections,strict=True):
            entry=selected.native._entry
            assert isinstance(entry,ctypes._CFuncPtr)
            def call(*args,_entry=entry,_key=key):
                counts[_key]+=1
                result=_entry(*args)
                if _key=='graph' and graph_after is not None:
                    graph_after()
                return result
            stack.enter_context(patch.object(selected.native,'_entry',call))
        stack.enter_context(patch.object(subprocess,'Popen',forbidden))
        for name in ('system','execv','execve','execl','execlp','execvp','execvpe',
                     'posix_spawn','posix_spawnp'):
            if hasattr(os,name):stack.enter_context(patch.object(os,name,forbidden))
        yield producer,binding,counts

cases=[]
with selected_scope() as (producer,binding,counts):
    before=contract.installation_manifest()
    assert before==inputs['installation']
    checked,receipt,installed_binding=producer.admit_workspace(raw,entry='entry')
    assert counts=={'graph':1,'module_object':0,'linker':0}
    assert installed_binding['installation']==before
    assert installed_binding['native_images']==inputs['native_images']
    assert installed_binding['source_scope']=='installed-worker-and-three-typed-module-owners.v1'
    destination=output/'installed-success'
    path=producer.build_workspace(raw,destination,entry='entry',
                                  expected_canonical_core=checked.canonical_bytes)
    assert path==destination/'linked.elf'
    assert counts=={'graph':2,'module_object':2,'linker':1}
    record=json.loads((destination/'build.json').read_bytes())
    assert record['schema']=='hepta.hia.typed-scalar-module-installed-build.v1'
    assert record['installed_binding']==installed_binding
    assert 'source_manifest' not in record
    assert record['compiler_sha256']==inputs['compiler_sha256']
    assert record['native_images']==inputs['native_images']
    assert record['workspace_sha256']==sha256(raw).hexdigest()
    assert record['core_sha256']==checked.sha256
    assert record['native_graph_receipt']['linked_core_sha256']==checked.sha256
    assert record['native_entries']=={'graph':1,'module_object':2,'linker':1}
    assert record['status']=='NATIVE_MODULE_OBJECTS_LINKED_UNEXECUTED'
    assert record['profile']=='hia.scalar-module-slots.v1-linux-x86_64'
    assert record['producer_profile']==PROFILE
    assert record['ordinary_mcp_producer_selected'] is True
    for key in ('target_executed','all_input_refinement_proved','general_module_ABI',
                'fake_import_bodies','host_instruction_or_relocation_emission',
                'default_MCP_or_compiler_activated'):
        assert record[key] is False,key
    for name,expected in inputs['expected_payload'].items():
        actual=(destination/name).read_bytes()
        assert {'bytes':len(actual),'sha256':sha256(actual).hexdigest()}==expected,name
    assert path.stat().st_mode&0o111==0
    assert contract.installation_manifest()==before
    canonical=checked.canonical_bytes
    cases.append({'case':'real-installed-api','entries':dict(counts),
                  'installed_binding':installed_binding,'target_executed':False})

with selected_scope() as (producer,binding,counts):
    destination=output/'exact-core-mismatch'
    try:
        producer.build_workspace(raw,destination,entry='entry',
                                 expected_canonical_core=canonical+b'\n')
    except ValueError as error:
        assert 'retained canonical candidate' in str(error)
    else:
        raise AssertionError('nonidentical canonical bytes accepted')
    assert counts=={'graph':1,'module_object':0,'linker':0}
    assert not destination.exists()
    cases.append({'case':'exact-canonical-refusal','entries':dict(counts),
                  'published':False,'target_executed':False})

catalog=contract.CATALOG_PATH.resolve(strict=True)
assert installed in catalog.parents
catalog_raw=catalog.read_bytes()
(output/'original-catalog.bin').write_bytes(catalog_raw)
def changed_catalog(label):
    changed=catalog_raw+b'\n'
    catalog.write_bytes(changed)
    (output/(label+'.catalog.bin')).write_bytes(changed)
    assert sha256(changed).hexdigest()!=sha256(catalog_raw).hexdigest()
destination=output/'catalog-drift-after-graph'
try:
    with selected_scope(lambda:changed_catalog('after-graph')) as (producer,binding,counts):
        try:
            producer.build_workspace(raw,destination,entry='entry',
                                     expected_canonical_core=canonical)
        except ValueError as error:
            assert 'typed installed composition identity changed' in str(error)
        else:
            raise AssertionError('catalog changed before object entry but build returned')
        assert counts=={'graph':1,'module_object':0,'linker':0}
        assert not destination.exists()
        cases.append({'case':'catalog-drift-between-graph-and-object',
                      'entries':dict(counts),'published':False,'target_executed':False})
finally:
    catalog.write_bytes(catalog_raw)
assert catalog.read_bytes()==catalog_raw

original_write=modules._write_scalar_module_build_record
def change_after_receipt(destination,record):
    original_write(destination,record)
    changed_catalog('after-build-receipt')
destination=output/'catalog-drift-after-receipt'
try:
    with selected_scope() as (producer,binding,counts), \
         patch.object(modules,'_write_scalar_module_build_record',change_after_receipt):
        try:
            producer.build_workspace(raw,destination,entry='entry',
                                     expected_canonical_core=canonical)
        except ValueError as error:
            assert 'typed installed composition identity changed' in str(error)
        else:
            raise AssertionError('post-publication changed identity returned a product')
        assert counts=={'graph':1,'module_object':2,'linker':1}
        assert (destination/'build.json').is_file()
        assert (destination/'linked.elf').is_file()
        cases.append({'case':'catalog-drift-after-build-receipt','entries':dict(counts),
                      'partial_publication_preserved':True,'product_returned':False,
                      'target_executed':False})
finally:
    catalog.write_bytes(catalog_raw)
assert catalog.read_bytes()==catalog_raw
with selected_scope() as (producer,binding,counts):
    assert contract.installation_manifest()==inputs['installation']
    assert counts=={'graph':0,'module_object':0,'linker':0}
assert not any(name=='tools' or name.startswith('tools.') for name in sys.modules)
write_record('installed-summary.json',{'schema':'hepta.audit.typed-installed-api-control.v1',
    'status':'PASS','locations':locations,'cases':cases,'case_count':4,
    'ordinary_MCP_tested':False,'proof_executed':False,'target_executed':False,
    'source_tree_contract_inherited':False,'original_catalog_sha256':sha256(catalog_raw).hexdigest()})
print('INSTALLED_TYPED_API_CONTROLS 4')
'''


class TypedWorkspaceInstalledNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold_name, evidence_name = os.environ.get(COLD), os.environ.get(EVIDENCE)
        if not cold_name or not evidence_name:
            raise RuntimeError('this source requires its own matching cold and fresh installed evidence')
        cls.folder = Path(evidence_name).absolute()
        if cls.folder.exists() or cls.folder.is_symlink() or cls.folder.parent.resolve() != cls.folder.parent:
            raise RuntimeError('a fresh ordinary installed-pipeline evidence directory is required')
        cls.folder.mkdir(mode=0o700)
        cls.cold = Path(cold_name).absolute()
        cls.cold_raw = cls.cold.read_bytes()
        outer = json.loads(cls.cold_raw)
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        from tools.build_hia_json_preflight import build, admit_cold_build
        cls.source_map = admit_cold_build(cls.compiler.read_bytes(), cls.cold_raw)
        cls.manifests = {}
        for role, candidate in (('graph', 'core-module-graph'),
                                ('object', 'scalar-module-object'), ('linker', 'elf-linker')):
            path = build(cls.folder / ('build-' + role), cls.compiler, cls.cold, candidate=candidate)
            cls.manifests[role] = (str(path), sha256(path.read_bytes()).hexdigest())
        cls.options = {role + suffix: cls.manifests[role][index]
                       for role in ROLES
                       for index, suffix in enumerate(('_manifest', '_manifest_sha256'))}
        cls.selection = (PROFILE, *(value for role in ROLES for value in cls.manifests[role]))
        cls.selected = {role: ModuleImageSelection(role, *cls.manifests[role]) for role in ROLES}
        cls.identities = [dict(cls.selected[role].identity) for role in ROLES]
        if len({row['compiler_sha256'] for row in cls.identities}) != 1:
            raise AssertionError('the three actual owners were not built by the same compiler')
        legacy.write_json(cls.folder / 'selection.json', {
            'schema': 'hepta.audit.typed-installed-pipeline-selection.v1',
            'mode': 'MATCHING_SOURCE_COLD', 'source_manifest': cls.source_map,
            'cold_report_sha256': sha256(cls.cold_raw).hexdigest(),
            'compiler_sha256': sha256(cls.compiler.read_bytes()).hexdigest(),
            'native_images': cls.identities, 'ordinary_MCP_tested': False,
            'target_execution_requested': False})

    @classmethod
    def tearDownClass(cls):
        from tools.build_hia_json_preflight import current_sources
        assert cls.cold.read_bytes() == cls.cold_raw
        assert current_sources() == cls.source_map
        for selected in cls.selected.values():
            selected.check()

    @contextmanager
    def selected_scope(self):
        counts = {'graph': 0, 'module_object': 0, 'linker': 0}
        with helpers.native_helpers_scope(typed_workspace_owner=self.selection), \
                producer_module.typed_workspace_producer_scope(PROFILE, **self.options) as producer, \
                ExitStack() as stack:
            composition = helpers.require_typed_workspace_composition(self.selection)
            self.assertIs(producer.composition, composition)
            self.assertEqual([dict(s.identity) for s in composition.selections], self.identities)
            for key, selected in zip(counts, composition.selections, strict=True):
                entry = selected.native._entry
                self.assertIsInstance(entry, ctypes._CFuncPtr)
                def counted(*args, _entry=entry, _key=key):
                    counts[_key] += 1
                    return _entry(*args)
                stack.enter_context(patch.object(selected.native, '_entry', counted))
            yield producer, composition, counts

    def assert_installed_record(self, destination, record, binding, raw, canonical):
        self.assertEqual(record['schema'], 'hepta.hia.typed-scalar-module-installed-build.v1')
        self.assertEqual(record['status'], 'NATIVE_MODULE_OBJECTS_LINKED_UNEXECUTED')
        self.assertEqual(record['profile'], 'hia.scalar-module-slots.v1-linux-x86_64')
        self.assertEqual(record['producer_profile'], PROFILE)
        self.assertTrue(record['ordinary_mcp_producer_selected'])
        self.assertEqual(record['installed_binding'], binding)
        self.assertNotIn('source_manifest', record)
        self.assertEqual(record['native_images'], self.identities)
        self.assertEqual(record['compiler_sha256'], sha256(self.compiler.read_bytes()).hexdigest())
        self.assertEqual(record['workspace_sha256'], sha256(raw).hexdigest())
        self.assertEqual(record['core_sha256'], sha256(canonical).hexdigest())
        self.assertEqual((destination / 'workspace.json').read_bytes(), raw)
        self.assertEqual((destination / 'linked-core.json').read_bytes(), canonical)
        self.assertEqual(record['native_graph_receipt']['linked_core_sha256'], record['core_sha256'])
        self.assertEqual(record['native_entries'], {'graph': 1, 'module_object': 2, 'linker': 1})
        for row in record['modules']:
            obj = (destination / row['object_path']).read_bytes()
            self.assertEqual((len(obj), sha256(obj).hexdigest()),
                             (row['object_bytes'], row['object_sha256']))
        executable = (destination / 'linked.elf').read_bytes()
        self.assertEqual(executable[:4], b'\x7fELF')
        self.assertEqual(record['executable_sha256'], sha256(executable).hexdigest())
        self.assertEqual((destination / 'linked.elf').stat().st_mode & 0o111, 0)
        for name in ('target_executed', 'all_input_refinement_proved', 'general_module_ABI',
                     'fake_import_bodies', 'host_instruction_or_relocation_emission',
                     'default_MCP_or_compiler_activated'):
            self.assertFalse(record[name], name)

    def test_actual_three_owners_preserve_source_objects_and_separate_installed_identity(self):
        raw = wire(legacy.project())
        baseline, destination = self.folder / 'source-oracle', self.folder / 'installed-api'
        with no_target_processes():
            modules.build_scalar_workspace(raw, baseline, entry='entry', **self.options)
        source_record = json.loads((baseline / 'build.json').read_bytes())
        self.assertEqual(source_record['source_manifest'], self.source_map)
        self.assertNotIn('installed_binding', source_record)
        with self.selected_scope() as (producer, composition, counts), no_target_processes():
            before = contract.installation_manifest()
            checked, graph, binding = producer.admit_workspace(raw, entry='entry')
            self.assertEqual(counts, {'graph': 1, 'module_object': 0, 'linker': 0})
            self.assertEqual(binding['installation'], before)
            self.assertEqual(binding['schema'], 'hepta.hia.typed-scalar-installed-source.v1')
            self.assertEqual(binding['source_scope'], 'installed-worker-and-three-typed-module-owners.v1')
            self.assertEqual(binding['native_images'], self.identities)
            self.assertEqual(graph['linked_core_sha256'], checked.sha256)
            executable = producer.build_workspace(
                raw, destination, entry='entry', expected_canonical_core=checked.canonical_bytes)
            self.assertEqual(executable, destination / 'linked.elf')
            self.assertEqual(counts, {'graph': 2, 'module_object': 2, 'linker': 1})
            self.assertEqual(contract.installation_manifest(), before)
            record = json.loads((destination / 'build.json').read_bytes())
            self.assert_installed_record(destination, record, binding, raw, checked.canonical_bytes)
            for name in ('workspace.json', 'linked-core.json', 'module-0.hepta', 'module-1.hepta',
                         'module-0.packet.bin', 'module-1.packet.bin',
                         'module-0.o', 'module-1.o', 'linked.elf'):
                self.assertEqual((baseline / name).read_bytes(), (destination / name).read_bytes(), name)
            legacy.write_json(destination / 'actual-entry-counts.json', {
                'admission_and_build': counts, 'ordinary_MCP_tested': False,
                'target_executed': False, 'installation_before_after': before})

    def test_exact_core_mismatch_and_original_source_guard_do_not_reach_byte_owners(self):
        raw = wire(legacy.project())
        with self.selected_scope() as (producer, composition, counts), no_target_processes():
            checked, _, _ = producer.admit_workspace(raw, entry='entry')
            counts.update(graph=0, module_object=0, linker=0)
            destination = self.folder / 'canonical-mismatch'
            with self.assertRaisesRegex(ValueError, 'retained canonical candidate'):
                producer.build_workspace(raw, destination, entry='entry',
                    expected_canonical_core=checked.canonical_bytes + b'\n')
            self.assertEqual(counts, {'graph': 1, 'module_object': 0, 'linker': 0})
            self.assertFalse(destination.exists())
            from tools import build_hia_json_preflight as builder
            counts.update(graph=0, module_object=0, linker=0)
            destination = self.folder / 'selected-scope-cannot-relax-source'
            with patch.object(builder, 'current_sources',
                              side_effect=ValueError('original full source contract failed')):
                with self.assertRaisesRegex(ValueError, 'original full source contract failed'):
                    modules.build_scalar_workspace(raw, destination, entry='entry', **self.options)
            self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
            self.assertFalse(destination.exists())
            legacy.write_json(self.folder / 'refusals.json', {
                'canonical_mismatch': {'graph': 1, 'module_object': 0, 'linker': 0},
                'source_authority_failure_under_selected_scope': dict(counts),
                'ordinary_MCP_tested': False, 'target_executed': False})

    def test_real_sdist_wheel_installed_api_and_resource_drift_without_tools(self):
        case = self.folder / 'real-installed-package'
        case.mkdir(mode=0o700)
        source = case / 'source'
        source.mkdir(mode=0o700)
        shutil.copytree(ROOT / 'hepta', source / 'hepta', ignore=shutil.ignore_patterns('__pycache__'))
        resources = {'docs/' + name for name in contract.DISCOVERY_FILES}
        for group in (
                contract.NATIVE_SOURCE_FILES, contract.SOURCE_BUILD_FILES,
                contract.COMPILER_BUILD_FILES, contract.BACKEND_BUILD_FILES,
                contract.SCALAR_LEAF_BUILD_FILES,
                contract.PUBLICATION_BUILD_FILES, contract.EMITTER_BUILD_FILES,
                contract.BYTE_WRAPPER_BUILD_FILES, contract.MACHINE_OBJECT_BUILD_FILES,
                contract.EXECUTION_OBSERVATION_BUILD_FILES, contract.CONTINUATION_BUILD_FILES,
                contract.OBJECT_VALIDATION_FILES):
            resources.update(group)
        for line in (ROOT / 'MANIFEST.in').read_text().splitlines():
            if line.startswith('include '):
                resources.add(line.removeprefix('include ').strip())
        from hepta import hia_scalar_module_object_native as images
        native_sources = (images.GRAPH_SOURCE, images.SOURCE, images.LINK_SOURCE)
        for path in native_sources:
            self.assertIn(path.relative_to(ROOT).as_posix(), contract.NATIVE_SOURCE_FILES)
        for name in sorted(resources | {'setup.py', 'pyproject.toml', 'MANIFEST.in'}):
            destination = source / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        records = []
        def command(argv, label, *, timeout=120, cwd=case):
            stdout = stderr = b''
            result = None
            try:
                result = subprocess.run(argv, cwd=cwd, env=dict(os.environ),
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, check=False)
                stdout, stderr = result.stdout, result.stderr
            except subprocess.TimeoutExpired as error:
                stdout = error.output if error.output is not None else b''
                stderr = error.stderr if error.stderr is not None else b''
                raise
            finally:
                (case / (label + '.stdout')).write_bytes(stdout)
                (case / (label + '.stderr')).write_bytes(stderr)
                records.append({
                    'argv': argv, 'timeout_seconds': timeout,
                    'returncode': None if result is None else result.returncode,
                    'status': 'TIMEOUT_OR_EXCEPTION' if result is None else 'RETURNED',
                    'stdout_sha256': sha256(stdout).hexdigest(),
                    'stderr_sha256': sha256(stderr).hexdigest()})
                legacy.write_json(case / 'processes.json', records)
            self.assertEqual(result.returncode, 0, stdout + stderr)
            return result

        sdists, wheels, installed = case / 'sdists', case / 'wheels', case / 'installed'
        command([sys.executable, '-B', 'setup.py', 'sdist', '--dist-dir', str(sdists)],
                'sdist', cwd=source)
        sdist, = sdists.glob('*.tar.gz')
        with tarfile.open(sdist, 'r:gz') as archive:
            prefix, = {member.name.split('/', 1)[0] for member in archive.getmembers()}
            expected = [path.relative_to(ROOT).as_posix() for path in native_sources]
            expected += ['hepta/hia_scalar_modules.py', 'hepta/hia_typed_workspace_producer.py',
                         'hepta/hia_native_helpers.py']
            for name in expected:
                member = archive.extractfile(prefix + '/' + name)
                self.assertIsNotNone(member, name)
                with member:
                    self.assertEqual(member.read(), (ROOT / name).read_bytes(), name)
        command([sys.executable, '-B', '-m', 'pip', 'wheel', '--no-cache-dir', '--no-deps',
                 '--no-index', '--no-build-isolation', '--wheel-dir', str(wheels), str(sdist)],
                'wheel')
        wheel, = wheels.glob('*.whl')
        command([sys.executable, '-B', '-m', 'pip', 'install', '--no-cache-dir', '--no-deps',
                 '--no-index', '--target', str(installed), str(wheel)], 'install')
        raw = wire(legacy.project())
        oracle = case / 'source-oracle'
        with no_target_processes():
            modules.build_scalar_workspace(raw, oracle, entry='entry', **self.options)
        payload_names = ('workspace.json', 'linked-core.json', 'module-0.hepta', 'module-1.hepta',
                         'module-0.packet.bin', 'module-1.packet.bin',
                         'module-0.o', 'module-1.o', 'linked.elf')
        expected = {name: {'bytes': len((oracle / name).read_bytes()),
                          'sha256': sha256((oracle / name).read_bytes()).hexdigest()}
                    for name in payload_names}
        with self.selected_scope() as (_producer, _composition, counts):
            installation = contract.installation_manifest()
            self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        inputs = case / 'inputs.json'
        legacy.write_json(inputs, {
            'workspace_base64': base64.b64encode(raw).decode('ascii'),
            'workspace_sha256': sha256(raw).hexdigest(), 'options': self.options,
            'native_images': self.identities, 'installation': installation,
            'compiler_sha256': sha256(self.compiler.read_bytes()).hexdigest(),
            'expected_payload': expected})
        outside = case / 'outside-checkout'
        outside.mkdir(mode=0o700)
        (case / 'installed-child.py').write_text(INSTALLED_CHILD)
        result = command([sys.executable, '-I', '-B', '-c', INSTALLED_CHILD,
                          str(installed), str(inputs), str(outside)],
                         'installed-api-child', timeout=20, cwd=outside)
        self.assertEqual(result.stdout, b'INSTALLED_TYPED_API_CONTROLS 4\n')
        report = json.loads((outside / 'installed-summary.json').read_bytes())
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['case_count'], 4)
        self.assertEqual([row['case'] for row in report['cases']], [
            'real-installed-api', 'exact-canonical-refusal',
            'catalog-drift-between-graph-and-object', 'catalog-drift-after-build-receipt'])
        self.assertTrue(report['cases'][3]['partial_publication_preserved'])
        self.assertFalse(report['cases'][3]['product_returned'])
        for key in ('ordinary_MCP_tested', 'proof_executed', 'target_executed',
                    'source_tree_contract_inherited'):
            self.assertFalse(report[key], key)
