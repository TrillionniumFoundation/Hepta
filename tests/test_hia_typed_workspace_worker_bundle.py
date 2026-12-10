"""Real metadata constructors and FD captures; executable mapping is stubbed.

The fixture ELF and images are data only and are never executed. These are
custody/constructibility controls, not a native Worker or language result.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_native_helpers as helpers
from hepta import hia_typed_workspace_worker_bundle as bundle
from hepta.hia_nominal_program_native import (
    SOURCE_FILES, SEMANTIC_SOURCES, LEGACY_SELECTORS, SCHEMA, PROFILE, lower_nominal,
)
from hepta.hia_worker_store_profile import IMPORT_SCHEMA, profile_images


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def put(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    path.chmod(0o600)
    return sha256(raw).hexdigest()


class DormantImage:
    mapped = 0
    def __init__(self, raw, expected):
        self.__class__.mapped += 1
        if sha256(raw).hexdigest() != expected:
            raise AssertionError('fixture image identity')


@contextmanager
def fixture():
    with tempfile.TemporaryDirectory(prefix='hia-typed-bundle-data-') as directory, ExitStack() as stack:
        root = Path(directory)
        sources = {}
        for name in SOURCE_FILES:
            sources[name] = put(root / 'sources' / name, ('fixture source ' + name).encode())
        compiler = 'c' * 64
        semantics = {name: put(root / 'images' / (name + '.flat'), ('fixture image ' + name).encode())
                     for name in SEMANTIC_SOURCES}
        elf = bytearray(192)
        elf[:16] = b'\x7fELF\x02\x01\x01' + bytes(9)
        struct.pack_into('<HHIQQQIHHHHHH', elf, 16, 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 1, 0, 0, 0)
        struct.pack_into('<IIQQQQQQ', elf, 64, 1, 5, 0, 0x400000, 0x400000, 192, 192, 4096)
        nominal_image = put(root / 'program' / 'hia-nominal-constructor', bytes(elf))
        program = {'schema':SCHEMA,'profile':PROFILE,'executable_path':'hia-nominal-constructor',
                   'executable_sha256':nominal_image,'executable_bytes':len(elf),
                   'compiler_sha256':compiler,'cold_report_sha256':None,
                   'source_sha256':sources,'semantic_image_sha256':semantics}
        program_pin = put(root / 'program' / 'manifest.json', wire(program))

        def component(label, schema):
            return {'schema':schema,'source_sha256':sources[SEMANTIC_SOURCES[label]],
                    'image_path':'images/' + label + '.flat','image_sha256':semantics[label],
                    'compiler_sha256':compiler}
        groups = []
        for index, selector in enumerate(LEGACY_SELECTORS):
            name = ('constructor', 'types', 'functions', 'helpers', 'outer')[index]
            if index in (1, 3):
                value = component(name, 'hepta.hia.' + ('composite-types' if index == 1 else 'task-helpers') + '-native.v1')
            else:
                labels = ({'owner':'owner','render':'render'} if index == 0 else
                          {k:'function-render' if k=='render' else k for k in ('admit','records','advanced','terms','render')}
                          if index == 2 else {'owner':'outer-owner','render':'outer-render'})
                stem = ('composite-constructor' if index == 0 else 'composite-function' if index == 2 else 'composite-outer')
                components = {}
                for key,label in labels.items():
                    path = name + '-' + key + '.json'
                    put(root/path, wire(component(label,'hepta.hia.'+stem+'-'+key+'-native.v1')))
                    components[key] = path
                value = {'schema':'hepta.hia.'+('composite-functions' if index==2 else stem)+'-native.v1',
                         'kernels':components,'types_source_sha256':sources[SEMANTIC_SOURCES['types']]}
                if index in (2,4):value['helpers_source_sha256']=sources[SEMANTIC_SOURCES['helpers']]
                if index==4:
                    value['function_sources_sha256']={k:sources[SEMANTIC_SOURCES['function-render' if k=='render' else k]]
                                                      for k in ('admit','records','advanced','terms','render')}
                    value['complete_program']={'manifest_path':'program/manifest.json','manifest_sha256':program_pin}
            path = 'nominal-'+name+'.json'
            groups.append({'selector':selector,'manifest_path':path,'manifest_sha256':put(root/path,wire(value))})
        modules={};entries=[]
        for selector in bundle.REQUIRED:
            module,factory=helpers.HELPERS[selector]
            source=root/'helper-sources'/selector
            source_pin=put(source,('helper source '+selector).encode())
            image_name=selector+'.flat';image_pin=put(root/image_name,('helper image '+selector).encode())
            schema='unit.data.'+selector
            manifest={'schema':schema,'source_sha256':source_pin,'compiler_sha256':compiler,
                      'image_path':image_name,'image_sha256':image_pin}
            name=selector+'.json'
            entries.append({'selector':selector,'manifest_path':name,'manifest_sha256':put(root/name,wire(manifest))})
            modules['.'+module]=SimpleNamespace(SOURCE=source,SCHEMA=schema,**{factory:DormantImage})
        helper_record={'schema':helpers.SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,'helpers':entries}
        helper_pin=put(root/'helpers.json',wire(helper_record))
        release=root/'release';release.mkdir(mode=0o700)
        executable_pins={field:put(release/name,bytes(elf)) for field,(name,limit) in profile_images(IMPORT_SCHEMA).items()}
        release.chmod(0o500)
        worker={'schema':IMPORT_SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,
                'base_bundle':'helpers.json','base_bundle_sha256':helper_pin,'release_path':'release',**executable_pins}
        worker_pin=put(root/'worker.json',wire(worker))
        profile={'schema':bundle.SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,
                 'worker_bundle':'worker.json','worker_bundle_sha256':worker_pin,
                 'nominal_manifest':'program/manifest.json','nominal_manifest_sha256':program_pin,
                 'nominal_groups':groups}
        profile_pin=put(root/'typed-worker.json',wire(profile))
        real_import=helpers.importlib.import_module
        def module(name, package=None):
            return modules[name] if name in modules else real_import(name,package)
        DormantImage.mapped=0
        stack.enter_context(patch.dict(os.environ,{},clear=True))
        stack.enter_context(patch('hepta.hia_json_preflight_native._source_resource_path',
                                  side_effect=lambda name:root/'sources'/name))
        stack.enter_context(patch.object(helpers.importlib,'import_module',side_effect=module))
        yield SimpleNamespace(root=root,profile=profile,profile_pin=profile_pin,program=program,
                              helpers=helper_record,worker=worker,entries=entries)
        release.chmod(0o700)


class TypedWorkerConstructibilityControls(unittest.TestCase):
    def _rewrite_profile(self, data):
        return put(data.root/'typed-worker.json',wire(data.profile))

    def _rewrite_worker(self, data):
        data.profile['worker_bundle_sha256']=put(data.root/'worker.json',wire(data.worker))
        return self._rewrite_profile(data)

    def test_v1_required_legacy_groups_cannot_enter_original_single_image_bundle(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'legacy.json'
            raw=wire({'schema':helpers.SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,
                      'helpers':[{'selector':s,'manifest_path':'missing.json','manifest_sha256':'a'*64}
                                 for s in LEGACY_SELECTORS]})
            put(path,raw)
            with patch.object(helpers.importlib,'import_module',side_effect=AssertionError('must not map')), \
                    self.assertRaisesRegex(ValueError,'unknown, duplicate or unpinned'):
                helpers.NativeHelpersBinding(str(path),sha256(raw).hexdigest())

    def test_new_exact_profile_constructs_through_real_worker_scope(self):
        with fixture() as data:
            with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                self.assertIs(type(active),bundle.NativeTypedWorkspaceWorkerBinding)
                self.assertEqual(DormantImage.mapped,len(bundle.REQUIRED))
                self.assertEqual(set(active.selections),set(bundle.REQUIRED))
                self.assertFalse(set(LEGACY_SELECTORS)&set(active.selections))
                program=active.nominal_program()
                self.assertIs(bundle.require_nominal_program(program),program)
                self.assertEqual(set(program.value['source_sha256']),set(SOURCE_FILES))
                self.assertEqual(set(program.value['semantic_image_sha256']),set(SEMANTIC_SOURCES))
                self.assertEqual(program.executable,active.native_candidate_import._nominal)
                active.check()
        self.assertIsNone(helpers._ACTIVE)

    def test_each_missing_helper_refuses_before_mapping(self):
        for selector in bundle.REQUIRED:
            with self.subTest(selector=selector),fixture() as data:
                data.helpers['helpers']=[row for row in data.entries if row['selector']!=selector]
                data.worker['base_bundle_sha256']=put(data.root/'helpers.json',wire(data.helpers))
                data.profile['worker_bundle_sha256']=put(data.root/'worker.json',wire(data.worker))
                digest=put(data.root/'typed-worker.json',wire(data.profile))
                with self.assertRaisesRegex(ValueError,'every typed and inspection role'):
                    with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),digest):pass
                self.assertEqual(DormantImage.mapped,0)

    def test_all_five_nominal_groups_are_required_and_ordered(self):
        for index in range(5):
            with self.subTest(index=index),fixture() as data:
                data.profile['nominal_groups'][index]['selector']='other'
                digest=put(data.root/'typed-worker.json',wire(data.profile))
                with self.assertRaisesRegex(ValueError,'complete and ordered'):
                    with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),digest):pass
                self.assertEqual(DormantImage.mapped,0)

    def test_all_twentyfive_sources_are_reread(self):
        from hepta.hia_program_selfhost import SelfhostBuildRejected
        for source in SOURCE_FILES:
            with self.subTest(source=source),fixture() as data:
                with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                    put(data.root/'sources'/source,b'changed')
                    with self.assertRaisesRegex(SelfhostBuildRejected,'selection changed'):active.check()

    def test_all_eleven_semantic_images_are_reread(self):
        for image in SEMANTIC_SOURCES:
            with self.subTest(image=image),fixture() as data:
                with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                    put(data.root/'images'/(image+'.flat'),b'changed')
                    with self.assertRaisesRegex(ValueError,'captured inputs changed'):active.check()

    def test_complete_program_manifest_not_just_executable_is_bound(self):
        with fixture() as data:
            with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                active.nominal_program().value['cold_report_sha256']='d'*64
                with self.assertRaisesRegex(ValueError,'original import or nominal authority'):active.check()

    def test_same_metadata_replacement_program_object_is_not_authority(self):
        with fixture() as data:
            with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                import copy
                active._program=copy.copy(active._program)
                with self.assertRaisesRegex(ValueError,'original import or nominal authority'):active.check()

    def test_explicit_program_outside_its_worker_refuses_before_any_exec(self):
        with fixture() as data:
            with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                program=active.nominal_program()
            with patch('hepta.hia_program_selfhost._sealed_executable',side_effect=AssertionError('must not execute')), \
                    self.assertRaisesRegex(ValueError,'explicitly selected typed Worker authority'):
                lower_nominal(b'{}',native_program=program)

    def test_ambient_program_never_overrides_explicit_worker_program(self):
        from hepta.hia_nominal_program_native import SELECTOR,PIN_SELECTOR
        from hepta.hia_program_selfhost import SelfhostBuildRejected
        with fixture() as data:
            with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                program=active.nominal_program()
                for name in (SELECTOR,PIN_SELECTOR):
                    with self.subTest(name=name),patch.dict(os.environ,{name:''}), \
                            patch('hepta.hia_program_selfhost._sealed_executable',side_effect=AssertionError('must not execute')), \
                            self.assertRaisesRegex(SelfhostBuildRejected,'ambient selection'):
                        lower_nominal(b'{}',native_program=program)


    def test_program_without_eleven_semantic_pins_is_not_typed_authority(self):
        with fixture() as data:
            del data.program['semantic_image_sha256']
            data.profile['nominal_manifest_sha256']=put(data.root/'program/manifest.json',wire(data.program))
            digest=self._rewrite_profile(data)
            with self.assertRaisesRegex(ValueError,'all eleven semantic image pins'):
                with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),digest):pass
            self.assertEqual(DormantImage.mapped,0)

    def test_group_source_hash_cannot_self_describe_a_new_origin(self):
        with fixture() as data:
            row=data.profile['nominal_groups'][1]
            value=json.loads((data.root/row['manifest_path']).read_bytes())
            value['source_sha256']='d'*64
            row['manifest_sha256']=put(data.root/row['manifest_path'],wire(value))
            digest=self._rewrite_profile(data)
            with self.assertRaisesRegex(ValueError,'nominal image identity differs'):
                with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),digest):pass
            self.assertEqual(DormantImage.mapped,0)

    def test_helper_compiler_must_match_complete_program_compiler(self):
        with fixture() as data:
            row=data.entries[0]
            value=json.loads((data.root/row['manifest_path']).read_bytes())
            value['compiler_sha256']='d'*64
            row['manifest_sha256']=put(data.root/row['manifest_path'],wire(value))
            data.worker['base_bundle_sha256']=put(data.root/'helpers.json',wire(data.helpers))
            digest=self._rewrite_worker(data)
            with self.assertRaisesRegex(ValueError,'exact nominal compiler identity'):
                with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),digest):pass
            self.assertEqual(DormantImage.mapped,0)

    def test_other_captured_import_executable_refuses_before_mapping(self):
        with fixture() as data:
            release=data.root/'release';release.chmod(0o700)
            path=release/'hia-nominal-constructor';raw=bytearray(path.read_bytes());raw[-1]^=1
            data.worker['json_admission_sha256']=put(path,bytes(raw));release.chmod(0o500)
            digest=self._rewrite_worker(data)
            with self.assertRaisesRegex(ValueError,'captured import executable'):
                with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),digest):pass
            self.assertEqual(DormantImage.mapped,0)

    def test_identical_program_bytes_cannot_disconnect_outer_manifest_path(self):
        with fixture() as data:
            put(data.root/'other-program/manifest.json',wire(data.program))
            put(data.root/'other-program/hia-nominal-constructor',(data.root/'program/hia-nominal-constructor').read_bytes())
            data.profile['nominal_manifest']='other-program/manifest.json'
            digest=self._rewrite_profile(data)
            with self.assertRaisesRegex(ValueError,'outer group differs from the exact nominal program'):
                with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),digest):pass
            self.assertEqual(DormantImage.mapped,0)

    def test_unknown_profile_field_cannot_select_code(self):
        with fixture() as data:
            data.profile['shell']='/unexpected'
            digest=self._rewrite_profile(data)
            with self.assertRaisesRegex(ValueError,'unsupported typed-v3 Worker bundle'):
                with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),digest):pass
            self.assertEqual(DormantImage.mapped,0)

    def test_original_worker_is_the_ordinary_scheduler_view(self):
        from hepta.hia_worker_store_profile import NativeWorkerStoreBinding
        with fixture() as data:
            with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                ordinary=helpers._ordinary_active_binding()
                self.assertIs(type(ordinary),NativeWorkerStoreBinding)
                self.assertIs(ordinary,active._base_binding)
                self.assertIs(helpers._scheduling_owner_binding(),ordinary.base_binding)

    def test_replacement_worker_object_is_not_forwarding_authority(self):
        import copy
        with fixture() as data:
            with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                active._base_binding=copy.copy(active._base_binding)
                with self.assertRaisesRegex(ValueError,'original import binding'):
                    helpers._ordinary_active_binding()

    def test_finite_existing_base_chain_captures_every_manifest(self):
        # Only metadata traversal is exercised here; the original constructors
        # retain ownership of their image/source/runtime contracts.
        with fixture() as data:
            path='helpers.json';pin=sha256((data.root/path).read_bytes()).hexdigest()
            names=[path]
            for index,schema in enumerate(('hepta.hia.native-helpers.v2',
                    'hepta.hia.native-helpers.v3','hepta.hia.artifact-page-worker-bundle.v1',
                    'hepta.hia.core-companion-worker-bundle.v1')):
                field='helpers_bundle' if schema.endswith('helpers.v2') else 'base_bundle'
                value={'schema':schema,'target':helpers.TARGET,'abi':helpers.ABI,
                       field:path,field+'_sha256':pin}
                path='chain-'+str(index)+'.json';pin=put(data.root/path,wire(value));names.append(path)
            owner=object.__new__(bundle.NativeTypedWorkspaceWorkerBinding);owner.snapshots=[]
            first=owner.capture(data.root/path,helpers.MAX_BUNDLE_BYTES,pin)
            leaf,record=owner.helper_base(first)
            self.assertEqual(leaf.path,data.root/'helpers.json')
            self.assertEqual(record,data.helpers)
            self.assertEqual([row.path.name for row,limit in owner.snapshots],list(reversed(names)))
            self.assertTrue(all(limit==helpers.MAX_BUNDLE_BYTES for row,limit in owner.snapshots))
            self.assertEqual(DormantImage.mapped,0)

    def test_unknown_inverted_and_cyclic_base_edges_refuse_before_mapping(self):
        for schema,child in (('unknown','helpers.json'),
                ('hepta.hia.native-helpers.v2','invalid.json'),
                ('hepta.hia.native-helpers.v3','invalid.json')):
            with self.subTest(schema=schema),fixture() as data:
                field='helpers_bundle' if schema.endswith('helpers.v2') else 'base_bundle'
                value={'schema':schema,'target':helpers.TARGET,'abi':helpers.ABI,
                       field:child,field+'_sha256':'a'*64}
                pin=put(data.root/'invalid.json',wire(value))
                owner=object.__new__(bundle.NativeTypedWorkspaceWorkerBinding);owner.snapshots=[]
                first=owner.capture(data.root/'invalid.json',helpers.MAX_BUNDLE_BYTES,pin)
                with self.assertRaisesRegex(ValueError,'base (schema|cycle|identity)|captured input identity'):
                    owner.helper_base(first)
                self.assertEqual(DormantImage.mapped,0)
        with fixture() as data:
            scheduler={'schema':'hepta.hia.native-helpers.v3','target':helpers.TARGET,'abi':helpers.ABI,
                       'base_bundle':'helpers.json','base_bundle_sha256':sha256((data.root/'helpers.json').read_bytes()).hexdigest()}
            scheduler_pin=put(data.root/'inverted-child.json',wire(scheduler))
            report={'schema':'hepta.hia.native-helpers.v2','target':helpers.TARGET,'abi':helpers.ABI,
                    'helpers_bundle':'inverted-child.json','helpers_bundle_sha256':scheduler_pin}
            pin=put(data.root/'inverted-parent.json',wire(report))
            owner=object.__new__(bundle.NativeTypedWorkspaceWorkerBinding);owner.snapshots=[]
            first=owner.capture(data.root/'inverted-parent.json',helpers.MAX_BUNDLE_BYTES,pin)
            with self.assertRaisesRegex(ValueError,'base schema or identity'):
                owner.helper_base(first)
            self.assertEqual(DormantImage.mapped,0)

    def test_captured_base_domain_cannot_drop_a_manifest(self):
        with fixture() as data:
            with helpers.native_helpers_scope(str(data.root/'typed-worker.json'),data.profile_pin) as active:
                active.snapshots.pop()
                with self.assertRaisesRegex(ValueError,'captured input domain changed'):active.check()

    def test_unknown_typed_wrapper_subclass_is_not_an_ordinary_view(self):
        foreign=type('ForeignTypedWorker',(bundle.NativeTypedWorkspaceWorkerBinding,),
                     {'__module__':bundle.__name__})
        with patch.object(helpers,'_ACTIVE',object.__new__(foreign)):
            with self.assertRaisesRegex(ValueError,'unknown typed workspace Worker custody type'):
                helpers._ordinary_active_binding()

    def test_core_and_page_scheduler_accessors_keep_exact_original_objects(self):
        from hepta.hia_core_companion_worker_bundle import NativeCoreCompanionWorkerBinding
        from hepta.hia_artifact_page_worker_bundle import NativeArtifactPageWorkerBinding
        from hepta.hia_worker_scheduling_bundle import NativeWorkerSchedulingBinding
        from hepta.hia_worker_store_profile import NativeWorkerStoreBinding
        # Accessor identity only: no scheduler image is constructed or run.
        scheduling=object.__new__(NativeWorkerSchedulingBinding)
        page=object.__new__(NativeArtifactPageWorkerBinding);page.base_binding=scheduling
        core=object.__new__(NativeCoreCompanionWorkerBinding);core.base_binding=page
        ordinary=object.__new__(NativeWorkerStoreBinding);ordinary.base_binding=core
        active=object.__new__(bundle.NativeTypedWorkspaceWorkerBinding)
        active.ordinary_binding=lambda:ordinary
        with patch.object(helpers,'_ACTIVE',active):
            self.assertIs(helpers._ordinary_active_binding(),ordinary)
            self.assertIs(helpers._core_companion_binding(),core)
            self.assertIs(helpers._scheduling_owner_binding(),scheduling)


if __name__=='__main__':unittest.main()
