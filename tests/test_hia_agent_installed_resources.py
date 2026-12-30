"""Actual sdist/wheel/installed native-worker resources, not source-path borrowing."""
from pathlib import Path
from hashlib import sha256
import json,os,shutil,subprocess,sys,tarfile,tempfile,unittest,zipfile
from hepta.hia_agent_contract import DISCOVERY_FILES, NATIVE_SOURCE_FILES, SOURCE_BUILD_FILES, COMPILER_BUILD_FILES, SCALAR_LEAF_BUILD_FILES, PUBLICATION_BUILD_FILES, installation_manifest, BACKEND_BUILD_FILES, EMITTER_BUILD_FILES, BYTE_WRAPPER_BUILD_FILES, MACHINE_OBJECT_BUILD_FILES, EXECUTION_OBSERVATION_BUILD_FILES, CONTINUATION_BUILD_FILES, OBJECT_VALIDATION_FILES
from hepta.hia_agent_store import wire
ROOT=Path(__file__).resolve().parents[1]
RESOURCES=(tuple('docs/'+n for n in DISCOVERY_FILES)+NATIVE_SOURCE_FILES+SOURCE_BUILD_FILES+COMPILER_BUILD_FILES+SCALAR_LEAF_BUILD_FILES+PUBLICATION_BUILD_FILES) + BACKEND_BUILD_FILES + EMITTER_BUILD_FILES + BYTE_WRAPPER_BUILD_FILES + MACHINE_OBJECT_BUILD_FILES + EXECUTION_OBSERVATION_BUILD_FILES + CONTINUATION_BUILD_FILES + OBJECT_VALIDATION_FILES
# Source-distribution test inputs and standalone guides are not installed
# Agent resources and must not expand production discovery or _data roles.
SDIST_SUPPORT_FILES=(
    'tests/fixtures/hia_compiler_rename_reference.json.gz',
    'tests/fixtures/hia_selfhost_original_afe63724.hepta',
    'docs/HIA_NATIVE_SCALAR_LEAF_V1.md',
    'docs/HIA_NATIVE_SCALAR_LEAF_IMMEDIATES_V2.md',
    'docs/HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md',
    'docs/HIA_ARM64_LINKED_FUNCTION_V1.md',
    'tests/fixtures/hia_arm64_linked_retained.json.gz',
    'docs/HIA_WORKER_ARTIFACT_CUSTODY.md',
    'docs/HIA_SOURCE_SCALAR_CALLS.md',
    'docs/HIA_SOURCE_SCALAR_CALLS_LOADED.md',
    'docs/HIA_SOURCE_U32_CALLS.md',
)
# An explicit source filename need not be the Python bridge's module name.
SINGLE_SOURCE_BINDINGS={
    'slot_status_result':'hepta.hia_slot_result_native',
    'assembly_core_frontend':'hepta.hia_assembly_core_native',
}
BUNDLED_SOURCE_BINDINGS={
    'borrowed_module_object':('hepta.hia_borrowed_module_native','borrowed-object'),
    'borrowed_module_frontend':('hepta.hia_borrowed_module_native','borrowed-module-frontend'),
    'borrowed_module_linker':('hepta.hia_borrowed_module_native','borrowed-linker'),
    'borrowed_write_module_object':('hepta.hia_borrowed_write_native','borrowed-write-object'),
    'borrowed_write_module_frontend':('hepta.hia_borrowed_write_native','borrowed-write-module-frontend'),
    'borrowed_write_module_linker':('hepta.hia_borrowed_write_native','borrowed-write-linker'),
    'borrowed_cfg_module_object':('hepta.hia_borrowed_cfg_native','borrowed-cfg-object'),
    'borrowed_cfg_module_frontend':('hepta.hia_borrowed_cfg_native','borrowed-cfg-module-frontend'),
    'borrowed_cfg_module_linker':('hepta.hia_borrowed_cfg_native','borrowed-cfg-linker'),
    'scalar_helper_module_object':('hepta.hia_scalar_module_object_native','helper-object'),
    'elf_static_linker':('hepta.hia_scalar_module_object_native','linker'),
    'cli_control':('hepta.hia_cli_native','control'),
    'cli_format':('hepta.hia_cli_native','format'),
    'composite_function_admit':('hepta.hia_composite_functions_native','admit'),
    'composite_function_records':('hepta.hia_composite_functions_native','records'),
    'composite_function_advanced':('hepta.hia_composite_functions_native','advanced'),
    'composite_function_terms':('hepta.hia_composite_functions_native','terms'),
    'composite_function_render':('hepta.hia_composite_functions_native','render'),
    'composite_constructor_owner':('hepta.hia_composite_constructor_native','owner'),
    'composite_constructor_render':('hepta.hia_composite_constructor_native','render'),
    'composite_outer_owner':('hepta.hia_composite_outer_native','owner'),
    'composite_outer_render':('hepta.hia_composite_outer_native','render'),
}

# Fresh installed processes separate the producer and independent consumer.
# Only the pinned copied Z3 dependency is added; no checkout path is admitted.
INSTALLED_PROOF_CHILD = r'''
import importlib.abc, json, sys
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
installed, dependencies = map(Path, sys.argv[1:3])
sys.path[:0] = [str(installed), str(dependencies)]
class NoCheckout(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in ('tools', 'tests') or fullname.startswith(('tools.', 'tests.')):
            raise AssertionError('installed proof imported checkout code: ' + fullname)
sys.meta_path.insert(0, NoCheckout())
import hepta
assert Path(hepta.__file__).resolve().parent == installed / 'hepta'
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_program import verify_program
from hepta import hia_program_native as producer
document = json.loads(sys.stdin.buffer.read())
directory = Path(sys.argv[4])
if sys.argv[3] == 'produce':
    checked = verify_program(document)
    image = producer.emit_program_machine(checked)
    build = producer.compile_program_machine(image, program=checked,
        output=directory / 'program.so', linker=sys.argv[5])
    (directory / 'program.o').write_bytes(image.object_bytes)
    print(json.dumps({'installation': installation_manifest(), 'build': build}, sort_keys=True))
else:
    from hepta.hia_safe_core import validate_safe_core_artifact
    from hepta.hia_safe_core_elf import SafeCoreELFRejected, _ELF
    from hepta.hia_agent_runner import _sealed_native_functions
    from hepta import native_mapping_identity
    object_bytes = (directory / 'program.o').read_bytes()
    final_bytes = (directory / 'program.so').read_bytes()
    def absent(*args, **kwargs):
        raise AssertionError('independent installed consumer invoked a producer or child')
    with (patch.object(producer, 'emit_program_machine', side_effect=absent),
          patch.object(producer, 'compile_program_machine', side_effect=absent),
          patch.object(producer._Emitter, 'render', side_effect=absent),
          patch('subprocess.Popen', side_effect=absent)):
        if sys.argv[3] == 'changed-final':
            changed = bytearray(final_bytes)
            changed[_ELF(final_bytes, 3).section('.text', 1)['offset']] ^= 1
            try:
                validate_safe_core_artifact(document, object_bytes, bytes(changed))
            except SafeCoreELFRejected:
                print(json.dumps({'changed_final_rejected': True}))
            else:
                raise AssertionError('changed installed final image received a proof')
        else:
            proof = validate_safe_core_artifact(document, object_bytes, final_bytes)
            assert proof['ok'] and proof['complete']
            assert proof['checker']['producer_reemission_used'] is False
            assert proof['subject']['final_image_sha256'] == sha256(final_bytes).hexdigest()
            for name, digest in proof['checker']['source_identity'].items():
                assert sha256((installed / 'hepta' / name).read_bytes()).hexdigest() == digest
            mappings = []
            verify_mapping = native_mapping_identity.verify_loaded_symbols
            def observe(fd, functions):
                mapping = verify_mapping(fd, functions)
                mappings.append(mapping)
                return mapping
            signature = {'calculate': {'params': ['u32', 'u32'], 'returns': ['u32']}}
            values = (0, 1, 127, 255, 65535, 2**31 - 1, 2**31, 2**32 - 1)
            with patch.object(native_mapping_identity, 'verify_loaded_symbols', side_effect=observe):
                with _sealed_native_functions(final_bytes, signature) as functions:
                    for left in values:
                        for right in values:
                            assert functions['calculate'](left, right) == (left + right) % 2**32
            assert functions == {} and len(mappings) == 1
            print(json.dumps({'installation': installation_manifest(), 'proof': proof,
                              'loaded_mapping': mappings[0], 'native_cases': len(values)**2}, sort_keys=True))
for name, module in tuple(sys.modules.items()):
    if name == 'hepta' or name.startswith('hepta.'):
        assert installed in Path(module.__file__).resolve().parents, (name, module.__file__)
assert not any(name in ('tools', 'tests') or name.startswith(('tools.', 'tests.')) for name in sys.modules)
'''

class AgentInstalledResourceSourceTests(unittest.TestCase):
    def test_source_builder_roles_remain_closed_and_compiler_data_remains_packaged(self):
        self.assertEqual(SOURCE_BUILD_FILES,(
            'examples/hia_bootstrap/source_build_policy.hepta',
            'examples/hia_bootstrap/selfhost.hepta',
            'examples/hia_bootstrap/source_build_packer.hepta',
        ))
        self.assertEqual(COMPILER_BUILD_FILES,(
            'examples/hia_bootstrap/core_json_cli_packer.hepta',
            'examples/hia_bootstrap/selfhost_keyword_table.hepta',
            'examples/hia_bootstrap/selfhost_keyword_core.hepta',
            'examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta',
        ))
        self.assertEqual(SCALAR_LEAF_BUILD_FILES,(
            'examples/hia_bootstrap/scalar_leaf_native.hepta',
            'examples/hia_bootstrap/scalar_leaf_immediates_native.hepta',
        ))
        self.assertTrue(set(SCALAR_LEAF_BUILD_FILES).isdisjoint((*NATIVE_SOURCE_FILES,*SOURCE_BUILD_FILES,*COMPILER_BUILD_FILES)))
        self.assertTrue(set(COMPILER_BUILD_FILES).isdisjoint(
            (*NATIVE_SOURCE_FILES,*SOURCE_BUILD_FILES,*PUBLICATION_BUILD_FILES)))
        self.assertLessEqual(set(COMPILER_BUILD_FILES),set(RESOURCES))
        self.assertEqual(len(RESOURCES),len(set(RESOURCES)))
        from hepta.hia_core_lowering_selection import ABI_SOURCE, checked_abi, source_names
        backend_abi=checked_abi((ROOT/ABI_SOURCE).read_bytes())
        self.assertEqual(BACKEND_BUILD_FILES,(ABI_SOURCE,*source_names(backend_abi)))
        self.assertEqual(len(source_names(backend_abi)),33)
        self.assertTrue(set(BACKEND_BUILD_FILES).isdisjoint(
            (*NATIVE_SOURCE_FILES,*SOURCE_BUILD_FILES,*COMPILER_BUILD_FILES,*PUBLICATION_BUILD_FILES)))
        self.assertLessEqual(set(BACKEND_BUILD_FILES),set(RESOURCES))

    def test_actual_build_hook_uses_distinct_discovery_and_native_resource_paths(self):
        import ast
        source=ast.parse((ROOT/'setup.py').read_text())
        functions=[n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='agent_resources']
        self.assertEqual(len(functions),1)
        namespace={'ast':ast,'Path':Path,'ROOT':ROOT}
        exec(compile(ast.Module(body=functions,type_ignores=[]),'setup.py','exec'),namespace)
        self.assertEqual(namespace['agent_resources'](),RESOURCES)

    def test_sdist_manifest_explicitly_preserves_every_agent_resource(self):
        declared=[line.removeprefix('include ') for line in (ROOT/'MANIFEST.in').read_text().splitlines() if line.startswith('include ')]
        self.assertTrue(set(RESOURCES).isdisjoint(SDIST_SUPPORT_FILES))
        self.assertEqual(set(declared),set(RESOURCES)|set(SDIST_SUPPORT_FILES))
        self.assertEqual(len(declared),len(RESOURCES)+len(SDIST_SUPPORT_FILES))
        for name in SDIST_SUPPORT_FILES:
            self.assertTrue((ROOT/name).is_file(),name)

    def test_every_actual_worker_asset_is_in_source_release_and_shared_identity(self):
        from tools.hia_selfhost_contract import SOURCE_FILES,CONTRACT_PATH
        from tools.hia_release import BOOTSTRAP_FILES
        for paths in ((*SOURCE_FILES,CONTRACT_PATH),BOOTSTRAP_FILES):
            self.assertLessEqual(set(RESOURCES),set(paths))

    def test_complete_source_binding_map_matches_each_actual_runtime_bridge(self):
        from importlib import import_module
        observed={}
        for resource in NATIVE_SOURCE_FILES:
            name=Path(resource).stem
            if name in BUNDLED_SOURCE_BINDINGS:
                module,key=BUNDLED_SOURCE_BINDINGS[name]
                source=import_module(module).SOURCES[key]
            else:
                source=import_module(SINGLE_SOURCE_BINDINGS.get(name,'hepta.hia_'+name+'_native')).SOURCE
            self.assertEqual(source,ROOT/resource)
            observed[name]=source
        self.assertEqual(len(observed),len(NATIVE_SOURCE_FILES))
        self.assertLessEqual(set(BUNDLED_SOURCE_BINDINGS),set(observed))
        self.assertLessEqual(set(SINGLE_SOURCE_BINDINGS),set(observed))

class AgentInstalledResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_hia_agent_identity_native import witnesses
        witnesses() # Complete independent VM bytes precede native seed.
        from tests.test_hia_agent_slice_native import references
        references() # Graph result bytes also precede native seed.
        from tools.qualify_hia_selfhost import build_seed,compile_stage
        from hepta.hia_agent_identity_native import SOURCE,SCHEMA
        from tests.test_hia_agent_entry import CHILD
        from tests.test_hia_artifact_publication_native import observe,fields,vm_pack
        observe(b'abc',b'abc',fields(p0=3,p16=3,p24=3))
        vm_pack(b'\xc3',b'\xc3')  # Publication policy/packer VM before native seed.
        cls.temp=tempfile.TemporaryDirectory(prefix='hia-installed-resources-');cls.folder=Path(cls.temp.name)
        source=cls.folder/'source';source.mkdir();cls.source=source
        shutil.copytree(ROOT/'hepta',source/'hepta',ignore=shutil.ignore_patterns('__pycache__'))
        for name in (*RESOURCES,*SDIST_SUPPORT_FILES,'setup.py','pyproject.toml','MANIFEST.in'):
            target=source/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)
        def build(name,args):
            with (cls.folder/(name+'.log')).open('xb') as out:
                result=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=source,
                    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},stdout=out,stderr=subprocess.STDOUT)
            if result.returncode:raise AssertionError(name+': '+(cls.folder/(name+'.log')).read_text())
        # Exercise both source-distribution and wheel packaging, outside ROOT.
        build('sdist',['setup.py','sdist','--dist-dir',cls.folder/'sdist'])
        archive,=(cls.folder/'sdist').glob('*.tar.gz')
        with tarfile.open(archive) as tar:
            paths=tar.getnames();prefix=paths[0].split('/')[0]+'/'
            for name in (*RESOURCES,*SDIST_SUPPORT_FILES):
                assert tar.extractfile(prefix+name).read()==(ROOT/name).read_bytes()
        build('wheel',['-m','pip','wheel','--no-deps','--no-build-isolation','--wheel-dir',cls.folder/'wheels',archive])
        wheel,=(cls.folder/'wheels').glob('*.whl');cls.wheel=wheel;cls.installed=cls.folder/'installed'
        build('install',['-m','pip','install','--no-deps','--no-index','--target',cls.installed,wheel])
        cls.native=cls.folder/'native';cls.native.mkdir()
        seed,_=build_seed(cls.native);compiler=(ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
        first,_=compile_stage(cls.native,'B1',seed,compiler,image_format='seed-shared')
        second,_=compile_stage(cls.native,'B2',first,compiler);assert first.read_bytes()==second.read_bytes()
        cls.compiler=second
        image,_=compile_stage(cls.native,'identity',second,SOURCE.read_bytes())
        cls.manifest=cls.native/'manifest.json';cls.manifest.write_text(json.dumps(dict(schema=SCHEMA,source_sha256=sha256(SOURCE.read_bytes()).hexdigest(),image_path=image.name,image_sha256=sha256(image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        from hepta.hia_agent_slice_native import SOURCE as SLICE_SOURCE,SCHEMA as SLICE_SCHEMA
        slice_image,_=compile_stage(cls.native,'slice',second,SLICE_SOURCE.read_bytes())
        cls.slice_manifest=cls.native/'slice-manifest.json'
        cls.slice_manifest.write_text(json.dumps(dict(schema=SLICE_SCHEMA,
            source_sha256=sha256(SLICE_SOURCE.read_bytes()).hexdigest(),image_path=slice_image.name,
            image_sha256=sha256(slice_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        from hepta.hia_agent_data_json_native import SOURCE as DATA_SOURCE, SCHEMA as DATA_SCHEMA
        data_image,_=compile_stage(cls.native,'agent-data-json',second,DATA_SOURCE.read_bytes())
        cls.data_manifest=cls.native/'data-manifest.json'
        cls.data_manifest.write_text(json.dumps(dict(schema=DATA_SCHEMA,
            source_sha256=sha256(DATA_SOURCE.read_bytes()).hexdigest(),image_path=data_image.name,
            image_sha256=sha256(data_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        from hepta.hia_agent_binary64_native import SOURCE as FLOAT_SOURCE, SCHEMA as FLOAT_SCHEMA
        float_image,_=compile_stage(cls.native,'agent-binary64',second,FLOAT_SOURCE.read_bytes())
        cls.float_manifest=cls.native/'binary64-manifest.json'
        cls.float_manifest.write_text(json.dumps(dict(schema=FLOAT_SCHEMA,
            source_sha256=sha256(FLOAT_SOURCE.read_bytes()).hexdigest(),image_path=float_image.name,
            image_sha256=sha256(float_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        # These are the genuine B2-produced Core-policy images, not a fixture ABI.
        cls.core_manifests={}
        from importlib import import_module
        for key in ('program_shape','instruction_policy','core_admission'):
            module=import_module('hepta.hia_'+key+'_native')
            core_image,_=compile_stage(cls.native,key,second,module.SOURCE.read_bytes())
            core_manifest=cls.native/(key+'-manifest.json')
            core_manifest.write_text(json.dumps(dict(schema=module.SCHEMA,
                source_sha256=sha256(module.SOURCE.read_bytes()).hexdigest(),image_path=core_image.name,
                image_sha256=sha256(core_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
            cls.core_manifests[key]=core_manifest
        from hepta.hia_agent_binary64_format_native import SOURCE as PRINT_SOURCE, SCHEMA as PRINT_SCHEMA
        print_image,_=compile_stage(cls.native,'agent-binary64-format',second,PRINT_SOURCE.read_bytes())
        cls.print_manifest=cls.native/'binary64-format-manifest.json'
        cls.print_manifest.write_text(json.dumps(dict(schema=PRINT_SCHEMA,
            source_sha256=sha256(PRINT_SOURCE.read_bytes()).hexdigest(),image_path=print_image.name,
            image_sha256=sha256(print_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        from hepta.hia_native_helpers import SCHEMA as HELPERS_SCHEMA, TARGET as HELPERS_TARGET, ABI as HELPERS_ABI
        cls.helpers_manifest=cls.native/'worker-helpers.json'
        cls.helpers_manifest.write_text(json.dumps({
            'schema':HELPERS_SCHEMA,'target':HELPERS_TARGET,'abi':HELPERS_ABI,
            'helpers':[{'selector':selector,'manifest_path':manifest.name,
                        'manifest_sha256':sha256(manifest.read_bytes()).hexdigest()}
                       for selector,manifest in (
                           ('HEPTA_HIA_AGENT_IDENTITY_MANIFEST',cls.manifest),
                           ('HEPTA_HIA_AGENT_SLICE_MANIFEST',cls.slice_manifest),
                           ('HEPTA_HIA_AGENT_DATA_JSON_MANIFEST',cls.data_manifest),
                           ('HEPTA_HIA_AGENT_BINARY64_MANIFEST',cls.float_manifest),
                           ('HEPTA_HIA_AGENT_BINARY64_FORMAT_MANIFEST',cls.print_manifest))]},
            sort_keys=True),encoding='utf-8')
        cls.helpers_sha256=sha256(cls.helpers_manifest.read_bytes()).hexdigest()
        cls.helper_flags=('--native-helpers-manifest',str(cls.helpers_manifest),
                          '--expected-native-helpers-sha256',cls.helpers_sha256)
        from tools.build_hia_artifact_publication import build,current_sources,SOURCES,OPERATIONS
        from tools.hia_selfhost_contract import PROFILE
        cls.publication=cls.native/'publication';cold_path=os.environ.get('HEPTA_HIA_ARTIFACT_PUBLICATION_COLD_REPORT')
        if cold_path:
            cold=json.loads(Path(cold_path).read_bytes());nested=json.loads(Path(cold['nested_report']).read_bytes())
            qualified=Path(nested['generations'][-1]['produced_image'])
            assert qualified.read_bytes()==second.read_bytes()
            build(cls.publication,qualified,Path(cold_path))
        else:
            # Honest actual B2 development build; never invent a cold PASS.
            from tools.qualify_hia_selfhost import invoke
            from tools.generate_hia_artifact_publication import MAGIC
            from tools.qualify_hia_selfhost_cli import inspect_executable
            import struct
            cls.publication.mkdir();images={}
            for label,name in zip(('policy','packer','sha256'),SOURCES[:3]):
                images[label],_=compile_stage(cls.publication,label,second,(ROOT/name).read_bytes())
            policy=images['policy'].read_bytes();sha=images['sha256'].read_bytes()
            result,raw=invoke(cls.publication,'pack',images['packer'],struct.pack('<3Q',MAGIC,len(policy),len(sha))+policy+sha)
            assert result['status']=='returned' and 0<result['core_u32']<=len(raw)
            code=raw[:result['core_u32']];inspect_executable(code)
            app=cls.publication/'hia-artifact';app.write_bytes(code);app.chmod(0o700)
            (cls.publication/'build.json').write_text(json.dumps(dict(schema='hepta.hia.artifact-publication-build.v1',
                status='NATIVE_ARTIFACT_PUBLICATION_BUILT',profile=PROFILE,source_manifest=current_sources(),operations=OPERATIONS,
                executable_path='hia-artifact',executable_sha256=sha256(code).hexdigest(),
                source_sha256={name:sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCES},development_only=True)))
        # Reuse this actual sdist/wheel and genuine compiler for the two new
        # components. A configured cold path must use each strict real builder.
        from hepta.hia_nominal_json_native import SOURCE as NOMINAL_SOURCE,SCHEMA as NOMINAL_SCHEMA
        nominal_cold=os.environ.get('HEPTA_HIA_NOMINAL_JSON_COLD_REPORT')
        if nominal_cold:
            from tools.build_hia_nominal_json import build as build_nominal
            outer=json.loads(Path(nominal_cold).read_bytes())
            nested=json.loads(Path(outer['nested_report']).read_bytes())
            qualified=Path(nested['generations'][-1]['produced_image'])
            assert qualified.read_bytes()==second.read_bytes()
            cls.nominal_manifest=build_nominal(cls.native/'nominal-cold',qualified,Path(nominal_cold))
        else:
            nominal_image,_=compile_stage(cls.native,'nominal-json',second,NOMINAL_SOURCE.read_bytes())
            cls.nominal_manifest=cls.native/'nominal-manifest.json'
            cls.nominal_manifest.write_text(json.dumps(dict(schema=NOMINAL_SCHEMA,
                source_sha256=sha256(NOMINAL_SOURCE.read_bytes()).hexdigest(),image_path=nominal_image.name,
                image_sha256=sha256(nominal_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        cls.source_build=cls.native/'source-build'
        source_build_cold=os.environ.get('HEPTA_HIA_SOURCE_BUILD_COLD_REPORT')
        if source_build_cold:
            from tools.build_hia_source_build import build as build_sources
            outer=json.loads(Path(source_build_cold).read_bytes())
            nested=json.loads(Path(outer['nested_report']).read_bytes())
            qualified=Path(nested['generations'][-1]['produced_image'])
            assert qualified.read_bytes()==second.read_bytes()
            cls.source_builder=build_sources(cls.source_build,qualified,Path(source_build_cold))
        else:
            # Actual bootstrap development, with no fabricated cold receipt.
            from tools.qualify_hia_selfhost import invoke
            from tools.generate_hia_source_build import PACK_MAGIC
            from tests.test_hia_source_build import vm_packer,expected_elf
            import struct
            vm_packer()
            cls.source_build.mkdir()
            images=[]
            for name in ('source_build_policy','source_build_packer'):
                image,_=compile_stage(cls.source_build,name,second,
                    (ROOT/'examples/hia_bootstrap'/(name+'.hepta')).read_bytes())
                images.append(image)
            policy,packer=images
            parts=(policy.read_bytes(),second.read_bytes(),packer.read_bytes())
            packet=struct.pack('<4Q',PACK_MAGIC,*map(len,parts))+b''.join(parts)
            receipt,raw=invoke(cls.source_build,'bootstrap-pack',packer,packet)
            assert receipt['status']=='returned' and type(receipt['core_u32']) is int
            code=raw[:receipt['core_u32']]
            assert code==expected_elf(parts)
            cls.source_builder=cls.source_build/'hia-source-build'
            cls.source_builder.write_bytes(code);cls.source_builder.chmod(0o500)
        prefix=CHILD.split('from hepta.cli import')[0]
        cls.child='import sys\nsys.path.insert(0,sys.argv[1])\n'+prefix+'\nSINGLE_SOURCE_BINDINGS='+repr(SINGLE_SOURCE_BINDINGS)+'\nBUNDLED_SOURCE_BINDINGS='+repr(BUNDLED_SOURCE_BINDINGS)+'\n'+'''
from pathlib import Path
from hepta import hia_agent_store as store
from hepta.hia_agent_identity_native import SOURCE
assert Path(sys.argv[1]) in SOURCE.parents,SOURCE
assert not any('agent-identity-install-development' in p for p in sys.path)
def absent(*a,**kw):raise AssertionError('foreign scalar identity predicate')
store._reference_uint64=absent;store._reference_digest=absent
assert store.uint64('18446744073709551615','epoch')==18446744073709551615
assert store.canonical_digest('a'*64)
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_worker import main
if sys.argv[2]=='identity':print(__import__('json').dumps(installation_manifest()))
elif sys.argv[2]=='printing':
    from hepta.hia_agent_binary64_format_native import SOURCE as PRINT_SOURCE
    assert Path(sys.argv[1]) in PRINT_SOURCE.parents,PRINT_SOURCE
    import json
    json.JSONEncoder.iterencode=absent
    sys.stdout.buffer.write(store.wire({'zero':-0.0,'ratio':1.25,'tiny':5e-324,'large':1e16,'text':'中'}))
elif sys.argv[2] in ('publication','artifact-store'):
    import importlib.abc,os,inspect
    class NoBuildTools(importlib.abc.MetaPathFinder):
        def find_spec(self,fullname,path=None,target=None):
            if fullname=='tools' or fullname.startswith('tools.'):
                raise AssertionError('installed runtime tried to import checkout build tools')
    sys.meta_path.insert(0,NoBuildTools())
    manifest=sys.argv[3];case=Path(sys.argv[4]);payload=b'installed\\x00native\\xff'
    if sys.argv[2]=='publication':
        from hepta import artifact_publication as publication
        os.environ['HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST']=manifest
        publication._read_exact=absent;publication.sha256=absent
        stage=case/'stage';dest=case/'published'
        receipt=publication.publish_verified(stage,dest,payload)
        assert publication.verify_published(stage,dest,payload)==receipt
        assert stage.stat().st_ino==dest.stat().st_ino
        assert publication.withdraw_own_link(stage,dest) and not dest.exists()
        print(json.dumps(receipt,sort_keys=True))
    else:
        os.environ['HEPTA_HIA_AGENT_ARTIFACT_STORE_MANIFEST']=manifest
        original_hash=store.sha256;original_read=store.stable_read
        def guard_hash(data):
            if inspect.currentframe().f_back.f_code.co_name in ('put','get'):absent()
            return original_hash(data)
        def guard_read(*args,**kwargs):
            if inspect.currentframe().f_back.f_code.co_name in ('put','get'):absent()
            return original_read(*args,**kwargs)
        store.sha256=guard_hash;store.stable_read=guard_read
        state=store.AgentStore(case/'state')
        try:
            ref=state.put(payload,'input',{'installed':True})
            assert state.get(ref)==(payload,{'installed':True})
            assert state.put(payload,'input',{'installed':True})==ref
        finally:state.close()
        state=store.AgentStore(case/'state')
        try:assert state.get(ref)==(payload,{'installed':True})
        finally:state.close()
        print(json.dumps(ref,sort_keys=True))
    assert not any(n=='tools' or n.startswith('tools.') for n in sys.modules)
elif sys.argv[2]=='data':
    from hepta.hia_agent_data_json_native import SOURCE as DATA_SOURCE
    assert Path(sys.argv[1]) in DATA_SOURCE.parents,DATA_SOURCE
    import json
    json.loads=absent;store.re.compile=absent;store.preflight_hia_json=absent
    store.float=absent
    from hepta.hia_agent_binary64_native import SOURCE as FLOAT_SOURCE
    assert Path(sys.argv[1]) in FLOAT_SOURCE.parents,FLOAT_SOURCE
    print(json.dumps(store.decode_data(sys.stdin.buffer.read()),ensure_ascii=False,sort_keys=True))
elif sys.argv[2] in ('source-build','nominal-json'):
    import importlib.abc,struct,subprocess
    class NoBuildTools(importlib.abc.MetaPathFinder):
        def find_spec(self,fullname,path=None,target=None):
            if fullname=='tools' or fullname.startswith('tools.'):
                raise AssertionError('installed runtime tried to import checkout build tools')
    sys.meta_path.insert(0,NoBuildTools())
    if sys.argv[2]=='nominal-json':
        from hepta.hia_nominal_json_native import SOURCE,installed_nominal_json
        assert SOURCE==Path(sys.argv[1])/'hepta/_data/examples/hia_bootstrap/nominal_json.hepta'
        image=installed_nominal_json(sys.argv[3])
        import json
        from hepta import hia_instruction_policy_native as old_transport
        old_transport.transport=absent
        json.loads=absent;json.load=absent;json.dumps=absent;json.JSONDecoder.raw_decode=absent
        packet=image.constructor_packet(sys.stdin.buffer.read(),integer_digit_limit=4300)
        sys.stdout.buffer.write(packet)
    else:
        from hepta.hia_agent_contract import SOURCE_BUILD_FILES
        from hepta.artifact_publication_native import _installed_source_custody
        from hepta.hia_json_preflight_native import _source_resource_path
        _,source_pins=_installed_source_custody(Path(sys.argv[1]))
        from hashlib import sha256
        entries=[]
        for name in SOURCE_BUILD_FILES:
            source=_source_resource_path(name)
            assert source==Path(sys.argv[1])/'hepta/_data'/name
            assert source.suffix=='.hepta'
            raw=source.read_bytes();label=source.name.encode('ascii')
            assert sha256(raw).hexdigest()==source_pins[name]
            entries.append(struct.pack('<3Q',len(label),0o400,len(raw))+label+raw)
        wire=struct.pack('<3Q',int.from_bytes(b'HIAREL01','little'),len(entries),0)+b''.join(entries)
        executable=Path(sys.argv[3]);before=executable.read_bytes()
        built=subprocess.run([str(executable),'build'],input=wire,capture_output=True,env={'PATH':''},timeout=20)
        assert built.returncode==0 and not built.stderr,(built.returncode,built.stderr)
        packed=subprocess.run([str(executable),'pack'],input=built.stdout,capture_output=True,env={'PATH':''},timeout=20)
        assert packed.returncode==0 and not packed.stderr,(packed.returncode,packed.stderr)
        assert packed.stdout==before and executable.read_bytes()==before
        _installed_source_custody(Path(sys.argv[1]))
        sys.stdout.buffer.write(packed.stdout)
    assert not any(n=='tools' or n.startswith('tools.') for n in sys.modules)
elif sys.argv[2]=='source-bindings':
    from importlib import import_module
    from hepta.hia_agent_contract import NATIVE_SOURCE_FILES
    names=[Path(name).stem for name in NATIVE_SOURCE_FILES]
    observed={}
    for name in names:
        if name in BUNDLED_SOURCE_BINDINGS:
            module,key=BUNDLED_SOURCE_BINDINGS[name]
            source=import_module(module).SOURCES[key]
        else:
            source=import_module(SINGLE_SOURCE_BINDINGS.get(name,'hepta.hia_'+name+'_native')).SOURCE
        assert Path(sys.argv[1]) in source.parents,source
        assert source.is_file(),source
        observed[name]=str(source.relative_to(Path(sys.argv[1])/'hepta/_data'))
    print(__import__('json').dumps(observed,sort_keys=True))
elif sys.argv[2] in ('native-Core','native-Core-whole'):
    import os
    from hepta import hia_program as Core
    from hepta.hia_program_tools import decode_json
    os.environ['HEPTA_HIA_PROGRAM_SHAPE_MANIFEST']=sys.argv[3]
    os.environ['HEPTA_HIA_INSTRUCTION_POLICY_MANIFEST']=sys.argv[4]
    Core._reference_primitive_structure=absent;Core._reference_function_shape=absent
    Core.opcode_spec=absent;Core.check_instruction=absent
    if sys.argv[2]=='native-Core-whole':
        os.environ['HEPTA_HIA_CORE_ADMISSION_MANIFEST']=sys.argv[5]
        Core._verify_function=absent
    checked=Core.verify_program(decode_json(sys.stdin.buffer.read()))
    print(__import__('json').dumps(Core.execute_program(checked,'answer',[])))
elif sys.argv[2]=='slice':
    from hepta import hia_edit_query as editing
    from hepta.hia_agent_slice_native import SOURCE as SLICE_SOURCE
    assert Path(sys.argv[1]) in SLICE_SOURCE.parents,SLICE_SOURCE
    editing._reference_edit_slice=absent;editing._cfg_downstream_slice=absent
    doc=__import__('json').loads(sys.stdin.buffer.read())
    print(__import__('json').dumps(editing.prepare_edit(doc,function='calculate',block='entry',output='y',fields=['op'])))
else:
    # Direct installed-helper controls above keep their explicit selectors.
    # Worker entry receives only the administrator-pinned CLI bundle.
    import os
    for key in tuple(os.environ):
        if key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST'):
            del os.environ[key]
    result=main(['--state-root',sys.argv[2],'--request-json-stdin',*sys.argv[3:]])
    assert not blocked.intersection(sys.modules)
    raise SystemExit(result)
assert not blocked.intersection(sys.modules)
'''
        cls.identity=json.loads(cls.invoke('identity',b'').stdout)
        cls.request=dict(schema='hia-agent-worker-request-v1',tool='hia_describe',arguments={'section':'language'},profile_sha256='a'*64,catalog_sha256=cls.identity['catalog_sha256'])
        cls.request['request_sha256']=sha256(wire(cls.request)).hexdigest()

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    @classmethod
    def invoke(cls,state,request,extra=(),timeout=15):
        if str(state) not in ('identity','printing','publication','artifact-store','data',
                              'source-build','nominal-json','source-bindings',
                              'native-Core','native-Core-whole','slice'):
            extra=(*cls.helper_flags,*extra)
        return subprocess.run([sys.executable,'-I','-S','-B','-c',cls.child,str(cls.installed),str(state),*extra],input=request,capture_output=True,timeout=timeout,cwd=cls.folder,
            env={'PATH':'','LANG':'C','LC_ALL':'C','HEPTA_HIA_AGENT_IDENTITY_MANIFEST':str(cls.manifest),'HEPTA_HIA_AGENT_SLICE_MANIFEST':str(cls.slice_manifest),
                 'HEPTA_HIA_AGENT_DATA_JSON_MANIFEST':str(cls.data_manifest),
                 'HEPTA_HIA_AGENT_BINARY64_MANIFEST':str(cls.float_manifest),
                 'HEPTA_HIA_AGENT_BINARY64_FORMAT_MANIFEST':str(cls.print_manifest)})

    def publication_case(self,label):
        case=self.folder/label;case.mkdir()
        (case/'stage').write_bytes(b'installed\x00native\xff')
        return case

    def test_installed_source_builder_uses_exact_wheel_inputs_for_native_build_and_pack(self):
        before=self.source_builder.read_bytes()
        result=self.invoke('source-build',b'',(str(self.source_builder),),timeout=60)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stderr,b'')
        self.assertEqual(result.stdout,before)
        self.assertEqual(self.source_builder.read_bytes(),before)

    def test_installed_source_builder_refuses_missing_or_changed_package_inputs(self):
        for name in SOURCE_BUILD_FILES:
            source=self.installed/'hepta/_data'/name
            original=source.read_bytes()
            held=source.with_suffix('.held')
            for action in ('missing','changed'):
                with self.subTest(source=name,action=action):
                    if action=='missing':source.rename(held)
                    else:source.write_bytes(original+b'\n')
                    try:
                        result=self.invoke('source-build',b'',(str(self.source_builder),))
                        self.assertNotEqual(result.returncode,0)
                        self.assertEqual(result.stdout,b'')
                    finally:
                        if action=='missing':held.rename(source)
                        else:source.write_bytes(original)

    def test_installed_nominal_packet_has_no_host_payload_parser_or_missing_source_fallback(self):
        from hepta.hia_instruction_policy_native import transport
        raw=b'{"z":[null,true,-0,18446744073709551616],"a":"\\ud83d\\ude00"}'
        expected=transport([json.loads(raw),False])
        result=self.invoke('nominal-json',raw,(str(self.nominal_manifest),))
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stderr,b'')
        self.assertEqual(result.stdout,expected)
        source=self.installed/'hepta/_data/examples/hia_bootstrap/nominal_json.hepta'
        original=source.read_bytes();held=source.with_suffix('.held')
        for action in ('missing','changed'):
            with self.subTest(action=action):
                if action=='missing':source.rename(held)
                else:source.write_bytes(original+b'\n')
                try:
                    refused=self.invoke('nominal-json',raw,(str(self.nominal_manifest),))
                    self.assertNotEqual(refused.returncode,0)
                    self.assertEqual(refused.stdout,b'')
                finally:
                    if action=='missing':held.rename(source)
                    else:source.write_bytes(original)

    def test_actual_installed_native_publication_and_store_without_tools_or_host_payload_fallback(self):
        for mode in ('publication','artifact-store'):
            case=self.publication_case('installed-'+mode)
            result=self.invoke(mode,b'',(str(self.publication/'build.json'),str(case)))
            self.assertEqual(result.returncode,0,result.stderr)
            value=json.loads(result.stdout)
            self.assertEqual(value['sha256'],sha256(b'installed\x00native\xff').hexdigest())
            self.assertFalse((case/'published').exists())

    def test_installed_publication_missing_build_assets_refuse_before_filesystem_effects(self):
        for index,name in enumerate((*PUBLICATION_BUILD_FILES,*SCALAR_LEAF_BUILD_FILES,*OBJECT_VALIDATION_FILES)):
            source=self.installed/'hepta/_data'/name;held=source.with_suffix(source.suffix+'.held')
            source.rename(held)
            try:
                case=self.publication_case('missing-publication-input-'+str(index))
                result=self.invoke('publication',b'',(str(self.publication/'build.json'),str(case)))
                self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
                self.assertFalse((case/'published').exists())
                self.assertEqual((case/'stage').read_bytes(),b'installed\x00native\xff')
            finally:held.rename(source)

    def test_installed_publication_rejects_tampered_package_contract_code_and_inventory(self):
        manifest=self.publication/'build.json';original_manifest=manifest.read_bytes()
        targets=[self.installed/'hepta/artifact_publication_native.py',
                 self.installed/'hepta/_data/docs/HIA_SELFHOST_CORE_SUPPORT.json',
                 self.publication/'hia-artifact',
                 *(self.installed/'hepta/_data'/name
                   for name in (*SCALAR_LEAF_BUILD_FILES,*OBJECT_VALIDATION_FILES))]
        for index,target in enumerate(targets):
            original=target.read_bytes();target.write_bytes(original+b'\n')
            try:
                case=self.publication_case('tampered-publication-'+str(index))
                result=self.invoke('publication',b'',(str(manifest),str(case)))
                self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
                self.assertFalse((case/'published').exists())
            finally:target.write_bytes(original)
        extra=self.installed/'hepta/unexpected_installed_module.py';extra.write_text('# unbound production module\n')
        try:
            case=self.publication_case('extra-publication-module')
            result=self.invoke('publication',b'',(str(manifest),str(case)))
            self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
            self.assertFalse((case/'published').exists())
        finally:extra.unlink()
        record=json.loads(original_manifest);record['source_sha256']['tools/hia_artifact_publication_syscalls.S']='0'*64
        manifest.write_text(json.dumps(record))
        try:
            case=self.publication_case('mismatched-publication-source')
            result=self.invoke('publication',b'',(str(manifest),str(case)))
            self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
            self.assertFalse((case/'published').exists())
        finally:manifest.write_bytes(original_manifest)

    def test_installed_binary64_printing_has_no_host_printer_or_checkout_fallback(self):
        result=self.invoke('printing',b'')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,'{"large":1e+16,"ratio":1.25,"text":"中","tiny":5e-324,"zero":-0.0}'.encode())
        source=self.installed/'hepta/_data/examples/hia_bootstrap/agent_binary64_format.hepta'
        held=source.with_suffix('.held');source.rename(held)
        try:
            result=self.invoke('printing',b'')
            self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
        finally:held.rename(source)

    def test_all_native_Source_bindings_are_actual_installed_package_bytes(self):
        result=self.invoke('source-bindings',b'')
        self.assertEqual(result.returncode,0,result.stderr)
        observed=json.loads(result.stdout)
        self.assertEqual(set(observed.values()),set(NATIVE_SOURCE_FILES))
        self.assertEqual(len(observed),len(NATIVE_SOURCE_FILES))
        for name in observed.values():
            self.assertEqual((self.installed/'hepta/_data'/name).read_bytes(),(ROOT/name).read_bytes())

    def test_actual_installed_native_Core_policies_preserve_body_guards_and_missing_source_refusal(self):
        from tests.test_hia_program import b,c,f,m,ret
        doc=m(f('answer',[],['u32'],[],[b('entry',[],[c('v','u32',42)],ret('v'))]))
        doc['schema']='hepta.hia.program.v8'
        manifests=tuple(str(self.core_manifests[key]) for key in ('program_shape','instruction_policy'))
        result=self.invoke('native-Core',wire(doc),manifests)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['result'],42)
        # Existing body type obligations remain mandatory after native shape.
        doc['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='u64'
        refused=self.invoke('native-Core',wire(doc),manifests)
        self.assertNotEqual(refused.returncode,0)
        self.assertEqual(refused.stdout,b'')
        self.assertIn(b'E_HIA_TYPE',refused.stderr)
        doc['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='u32'
        resource=self.installed/'hepta/_data/examples/hia_bootstrap/program_shape.hepta'
        held=resource.with_suffix('.held');resource.rename(held)
        try:
            refused=self.invoke('native-Core',wire(doc),manifests)
            self.assertNotEqual(refused.returncode,0)
            self.assertEqual(refused.stdout,b'')
        finally:held.rename(resource)

    def test_actual_installed_whole_native_Core_preserves_body_guards_and_missing_source_refusal(self):
        from tests.test_hia_program import b,c,f,m,ret
        doc=m(f('answer',[],['u32'],[],[b('entry',[],[c('v','u32',42)],ret('v'))]))
        doc['schema']='hepta.hia.program.v8'
        manifests=tuple(str(self.core_manifests[key]) for key in ('program_shape','instruction_policy','core_admission'))
        result=self.invoke('native-Core-whole',wire(doc),manifests)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['result'],42)
        # Existing body type obligations remain mandatory inside the selected native whole-body kernel.
        doc['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='u64'
        refused=self.invoke('native-Core-whole',wire(doc),manifests)
        self.assertNotEqual(refused.returncode,0)
        self.assertEqual(refused.stdout,b'')
        self.assertIn(b'E_HIA_TYPE',refused.stderr)
        doc['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='u32'
        resource=self.installed/'hepta/_data/examples/hia_bootstrap/core_admission.hepta'
        held=resource.with_suffix('.held');resource.rename(held)
        try:
            refused=self.invoke('native-Core-whole',wire(doc),manifests)
            self.assertNotEqual(refused.returncode,0)
            self.assertEqual(refused.stdout,b'')
        finally:held.rename(resource)

    def test_installed_binary64_source_has_no_decimal_converter_or_checkout_fallback(self):
        source=self.installed/'hepta/_data/examples/hia_bootstrap/agent_binary64.hepta'
        held=source.with_suffix('.held');source.rename(held)
        try:
            result=self.invoke('data',b'1.25e-3')
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(result.stdout,b'')
        finally:held.rename(source)

    def test_installed_data_decoder_has_no_payload_parser_or_source_fallback(self):
        wire=b'{"ratio":1.25e-3,"negative_zero":-0.0,"n":18446744073709551616}'
        result=self.invoke('data',wire)
        self.assertEqual(result.returncode,0,result.stderr)
        value=json.loads(result.stdout)
        self.assertEqual(value['ratio'],0.00125)
        self.assertEqual(value['negative_zero'].hex(),'-0x0.0p+0')
        self.assertEqual(value['n'],18446744073709551616)
        source=self.installed/'hepta/_data/examples/hia_bootstrap/agent_data_json.hepta'
        held=source.with_suffix('.held');source.rename(held)
        try:
            rejected=self.invoke('data',wire)
            self.assertNotEqual(rejected.returncode,0)
        finally:held.rename(source)

    def test_wheel_resources_are_exact_and_worker_identity_matches_source(self):
        with zipfile.ZipFile(self.wheel) as z:
            bundled={name.removeprefix('hepta/_data/') for name in z.namelist()
                     if name.startswith('hepta/_data/') and not name.endswith('/')}
            self.assertEqual(bundled,set(RESOURCES))
            for name in RESOURCES:
                self.assertEqual(z.read('hepta/_data/'+name),(ROOT/name).read_bytes())
                self.assertEqual((self.installed/'hepta/_data'/name).read_bytes(),(ROOT/name).read_bytes())
            for name in SDIST_SUPPORT_FILES:
                self.assertNotIn(name,z.namelist())
                self.assertFalse((self.installed/name).exists())
        self.assertEqual(self.identity,installation_manifest())

    def test_binary64_profiles_load_their_installed_core_and_emit_objects(self):
        archive, = (self.folder / 'sdist').glob('*.tar.gz')
        with tarfile.open(archive) as source, zipfile.ZipFile(self.wheel) as wheel:
            prefix = source.getnames()[0].split('/')[0]
            for name in ('hepta/hia_binary64_r50_reference.hepta',
                         'hepta/hia_binary64_gemm2x128_reference.hepta'):
                expected = (ROOT / name).read_bytes()
                self.assertEqual(source.extractfile(prefix + '/' + name).read(), expected)
                self.assertEqual(wheel.read(name), expected)
                self.assertEqual((self.installed / name).read_bytes(), expected)
        child = '''
import sys
from pathlib import Path
installed = Path(sys.argv[1])
sys.path.insert(0, str(installed))
from hepta import hia_binary64_gemm as gemm, hia_binary64_sse2 as scalar
from hepta.hia_program_native import emit_program_machine
for profile, exports in ((scalar, ()), (gemm, gemm.BUFFER_EXPORTS)):
    assert Path(profile.__file__).resolve().parent == installed / 'hepta'
    program = profile.reference_program()
    image = emit_program_machine(program, binary64_sse2=profile.SELECTION, foreign_buffer_exports=exports)
    assert image.profile == profile.PROFILE and image.core_sha256 == program.sha256
    assert image.object_bytes.startswith(b'\\x7fELF')
'''
        result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', child, str(self.installed)],
                                cwd=self.folder, env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'},
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_installed_final_image_is_independently_proved_and_actually_loaded(self):
        """One wheel supplies producer, checker and loader across fresh processes."""
        import importlib.util
        from tests.test_hia_program import arithmetic
        solver = importlib.util.find_spec('z3')
        self.assertIsNotNone(solver, 'the pinned verification dependency must be installed')
        directory = self.folder / 'installed-final-image'
        directory.mkdir()
        dependencies = directory / 'dependencies'
        shutil.copytree(Path(solver.origin).parent, dependencies / 'z3',
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        linker = shutil.which('ld')
        self.assertIsNotNone(linker, 'the direct GNU linker must be available')
        document = wire(arithmetic('int.add.wrap', 'u32'))
        observations = {}
        for mode in ('produce', 'consume', 'changed-final'):
            result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c',
                INSTALLED_PROOF_CHILD, str(self.installed), str(dependencies), mode,
                str(directory), str(Path(linker).resolve())], input=document,
                cwd=directory, env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'},
                capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stderr, b'')
            observations[mode] = json.loads(result.stdout)
        produced, consumed = observations['produce'], observations['consume']
        self.assertEqual(produced['installation'], self.identity)
        self.assertEqual(consumed['installation'], self.identity)
        self.assertEqual(produced['build']['artifact_sha256'],
                         consumed['proof']['subject']['final_image_sha256'])
        self.assertEqual(produced['build']['object_sha256'],
                         consumed['proof']['subject']['object_sha256'])
        self.assertEqual(consumed['native_cases'], 64)
        self.assertEqual(observations['changed-final'], {'changed_final_rejected': True})
        (directory / 'observations.json').write_text(json.dumps(observations, sort_keys=True, indent=2) + '\n')

    def test_real_installed_native_worker_without_checkout_or_reference_predicates(self):
        state=self.folder/'valid';r=self.invoke(state,wire(self.request))
        self.assertEqual(r.returncode,0,r.stderr.decode(errors='replace'));self.assertEqual(r.stderr,b'')
        report=json.loads(r.stdout)
        self.assertEqual(report['native_helpers_sha256'],self.helpers_sha256)
        self.assertEqual(report['response']['status'],'completed');self.assertTrue(state.is_dir())

    def test_real_installed_edit_query_without_reference_graph_algorithms(self):
        from tests.test_hia_edit_query import fixture
        from hepta.hia_edit_query import prepare_edit
        doc=fixture();expected=prepare_edit(doc,function='calculate',block='entry',output='y',fields=['op'])
        result=self.invoke('slice',wire(doc))
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
        self.assertEqual(result.stderr,b'');self.assertEqual(json.loads(result.stdout),expected)

    def test_missing_slice_source_refuses_before_state_without_checkout_fallback(self):
        p=self.installed/'hepta/_data/examples/hia_bootstrap/agent_slice.hepta';hold=p.with_suffix('.held');p.rename(hold)
        try:
            state=self.folder/'missing-slice';result=self.invoke(state,wire(self.request))
            self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'');self.assertFalse(state.exists())
        finally:hold.rename(p)

    def test_missing_native_source_fails_before_service_no_source_fallback(self):
        p=self.installed/'hepta/_data/examples/hia_bootstrap/agent_identity.hepta';hold=p.with_suffix('.held');p.rename(hold)
        try:
            state=self.folder/'missing';r=self.invoke(state,wire(self.request))
            self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,b'');self.assertFalse(state.exists())
        finally:hold.rename(p)

    def test_tampered_native_source_fails_before_service(self):
        p=self.installed/'hepta/_data/examples/hia_bootstrap/agent_identity.hepta';raw=p.read_bytes();p.write_bytes(raw+b'\n')
        try:
            state=self.folder/'tampered';r=self.invoke(state,wire(self.request))
            self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,b'');self.assertFalse(state.exists())
            self.assertIn(b'source identity mismatch',r.stderr)
        finally:p.write_bytes(raw)

    def test_tampered_discovery_doc_invalidates_worker_pin_before_state(self):
        p=self.installed/'hepta/_data/docs/HIA_PROGRAM.md';raw=p.read_bytes();p.write_bytes(raw+b'\n')
        try:
            state=self.folder/'stale';r=self.invoke(state,wire(self.request),('--expected-worker-sha256',self.identity['worker_sha256']))
            self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'');self.assertFalse(state.exists())
            self.assertIn(b'administrator source pin differs',r.stderr)
        finally:p.write_bytes(raw)

    def test_missing_entire_installed_resource_root_has_no_cwd_fallback(self):
        p=self.installed/'hepta/_data';hold=p.with_name('_data-held');p.rename(hold)
        try:
            state=self.folder/'no-data';r=self.invoke(state,wire(self.request))
            self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,b'');self.assertFalse(state.exists())
        finally:hold.rename(p)
