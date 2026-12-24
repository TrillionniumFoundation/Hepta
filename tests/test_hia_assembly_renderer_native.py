"""Actual separate HIA presentation image and ordinary pinned Agent controls."""
from __future__ import annotations
from contextlib import contextmanager
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_agent_assembly as assembly
from hepta.hia_assembly_core_native import NativeAssemblyCoreFrontend
from hepta.hia_assembly_renderer_native import NativeAssemblyRenderer, SOURCE, SCHEMA, SELECTOR
from hepta.hia_program import verify_program, HIAProgramRejected
from tools.generate_hia_assembly_renderer import document
from tools.qualify_hia_selfhost import build_seed, compile_stage, _require_native_loader_host
from tests.test_hia_assembly_v2 import SOURCE as V2
from tests.test_hia_agent_assembly import SOURCE as V1, v6
from tests.test_hia_program import arithmetic, resource_program, joined_loan_program

ROOT = Path(__file__).resolve().parents[1]

def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()

class AssemblyRendererNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _require_native_loader_host()
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-assembly-renderer-')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        selected = os.environ.get('HEPTA_HIA_ASSEMBLY_RENDERER_DEVELOPMENT_COMPILER')
        if selected:
            cls.compiler = Path(selected)
        else:
            seed, _ = build_seed(cls.root)
            cls.compiler, _ = compile_stage(cls.root, 'B1', seed,
                (ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes(), image_format='seed-shared')
        image, cls.receipt = compile_stage(cls.root, 'renderer', cls.compiler, SOURCE.read_bytes())
        cls.image = image.read_bytes()
        cls.renderer = NativeAssemblyRenderer(cls.image, sha256(cls.image).hexdigest())
        source = ROOT/'examples/hia_bootstrap/assembly_core_frontend.hepta'
        parser, _ = compile_stage(cls.root, 'parser', cls.compiler, source.read_bytes())
        cls.parser_image = parser.read_bytes()

    @contextmanager
    def selected(self, roles=('renderer', 'parser')):
        from hepta.hia_native_helpers import ABI, TARGET, SCHEMA as BUNDLE, native_helpers_scope
        from hepta.hia_assembly_core_native import SCHEMA as PARSER_SCHEMA, SELECTOR as PARSER_SELECTOR
        with tempfile.TemporaryDirectory(prefix='hia-assembly-presentation-pins-') as folder:
            root = Path(folder)
            entries = []
            for name, source, image, schema, selector in (
                    ('renderer', SOURCE, self.image, SCHEMA, SELECTOR),
                    ('parser', ROOT/'examples/hia_bootstrap/assembly_core_frontend.hepta',
                     self.parser_image, PARSER_SCHEMA, PARSER_SELECTOR)):
                if name not in roles:
                    continue
                (root/(name+'.bin')).write_bytes(image)
                manifest = root/(name+'.json')
                manifest.write_bytes(wire({'schema':schema,'source_sha256':sha256(source.read_bytes()).hexdigest(),
                    'image_path':name+'.bin','image_sha256':sha256(image).hexdigest(),
                    'compiler_sha256':sha256(self.compiler.read_bytes()).hexdigest()}))
                entries.append({'selector':selector,'manifest_path':str(manifest),
                    'manifest_sha256':sha256(manifest.read_bytes()).hexdigest()})
            bundle = root/'bundle.json'
            bundle.write_bytes(wire({'schema':BUNDLE,'target':TARGET,'abi':ABI,'helpers':entries}))
            with native_helpers_scope(str(bundle),sha256(bundle.read_bytes()).hexdigest()):
                yield root, bundle

    def test_source_generation_preserves_original_compiler_facing_image_source(self):
        from tools.generate_hia_core_json_frontend import document as original
        self.assertEqual(SOURCE.read_text(), assembly.render_assembly(document()))
        self.assertEqual((ROOT/'examples/hia_bootstrap/core_json_frontend.hepta').read_text(),
                         assembly.render_assembly(original()))
        self.assertEqual(self.receipt['forbidden_compiler_modules_loaded'], [])

    def test_every_existing_assembly_example_has_exact_native_presentation(self):
        count = 0
        for path in sorted((ROOT/'examples').rglob('*.hepta')):
            raw = path.read_bytes()
            if not raw.lstrip().startswith(b'hia-asm.'):
                continue
            data = assembly._parse_assembly_document(raw)
            expected = assembly._render_assembly_document(data).encode()
            with self.subTest(path=path.relative_to(ROOT)), patch.object(assembly,
                    '_render_assembly_document',side_effect=AssertionError('host renderer entered')):
                self.assertEqual(self.renderer.render(wire(data)), expected)
            count += 1
        self.assertGreater(count, 200)

    def test_public_core_admission_and_all_four_schema_round_trips_stay_exact(self):
        sources = [V1.replace('program.v6','program.v'+str(v)) for v in (6,7,8,9)]
        sources += [source.replace('exports(total)','exports()') for source in tuple(sources)]
        sources += [V2, assembly.render_assembly(v6(resource_program())),
                    assembly.render_assembly(v6(joined_loan_program()))]
        values = [assembly.assemble_program(source) for source in sources]
        expected = [assembly.render_assembly(value) for value in values]
        # JSON fragments exercise quoted Unicode/control text and numeric
        # spelling separately from semantic admission of operation attributes.
        raw = assembly._parse_assembly_document(V2)
        for text in ('#中🧩','\b\f\n\r\t\x00','quote"\\line','\u007f\u2028'):
            raw['functions'][0]['blocks'][0]['ops'][0]['attrs']['note'] = text
            self.assertEqual(self.renderer.render(wire(raw)),assembly._render_assembly_document(raw).encode())
        with self.selected(), patch.object(assembly,'_parse_assembly_document',
                side_effect=AssertionError('host parser entered')), patch.object(assembly,
                '_render_assembly_document',side_effect=AssertionError('host renderer entered')):
            for value, text in zip(values,expected):
                with self.subTest(schema=value.as_dict()['schema']):
                    self.assertEqual(assembly.render_assembly(value),text)
                    self.assertEqual(assembly.assemble_program(text).canonical_bytes,value.canonical_bytes)
            bad = values[0].as_dict()
            bad['functions'][0]['blocks'][0]['term']['values'] = ['missing']
            with patch.object(NativeAssemblyRenderer,'render',side_effect=AssertionError('invalid Core reached image')):
                with self.assertRaises(HIAProgramRejected):
                    assembly.render_assembly(bad)

    def test_original_flat_elf_exec_profiles_and_profile_three_refusal_are_unchanged(self):
        from hepta.hia_core_json_frontend_native import NativeCoreJsonFrontend
        source = ROOT/'examples/hia_bootstrap/core_json_frontend.hepta'
        path, _ = compile_stage(self.root,'original-compiler-frontend',self.compiler,source.read_bytes())
        code = path.read_bytes()
        original = NativeCoreJsonFrontend(code,sha256(code).hexdigest())
        data = assembly.assemble_program(V2).canonical_bytes
        self.assertEqual(original.render(data,output_profile='elf'),self.renderer.render(data))
        with self.assertRaises(ValueError):
            original.render(data,output_profile='flat')
        with self.assertRaises(ValueError):
            original.render(assembly.assemble_program(V1).canonical_bytes,output_profile='elf')
        from hepta.hia_json_decode_native import arena_sizes
        work_size,key_size = arena_sizes(len(data),1<<20,128)
        work = ctypes.create_string_buffer(work_size)
        output = ctypes.create_string_buffer(max(1<<20,key_size))
        source_buffer = ctypes.create_string_buffer(data)
        struct.pack_into('<QQQ',work,40,3,1<<20,128)
        self.assertEqual(original._entry(source_buffer,len(data),output,len(output),work,len(work)),0xfffffffb)

    def test_native_text_profile_and_buffer_bounds_refuse_partial_success(self):
        data = assembly.assemble_program(V2).canonical_bytes
        expected = self.renderer.render(data)
        from hepta.hia_json_decode_native import arena_sizes
        work_size,key_size = arena_sizes(len(data),1<<20,128)
        work = ctypes.create_string_buffer(work_size)
        allocation = max(1<<20,key_size)+32
        output = ctypes.create_string_buffer(b'\xa5'*allocation,allocation)
        source_buffer = ctypes.create_string_buffer(data)
        for flag in (1,2,3):
            struct.pack_into('<QQQ',work,40,flag,1<<20,128)
            self.assertEqual(self.renderer._entry(source_buffer,len(data),output,len(output)-32,work,len(work)),0xfffffffb)
            self.assertEqual(output.raw,b'\xa5'*len(output))
        struct.pack_into('<QQQ',work,40,0,1<<20,128)
        cap = len(expected)-1
        self.assertGreaterEqual(cap,128)
        # This ABI first needs the caller's output area for JSON key scratch.
        # A shorter area is refused before text publication, under its original
        # scratch status; the guard must still preserve every byte past cap.
        self.assertEqual(self.renderer._entry(source_buffer,len(data),output,cap,work,len(work)),0xfffffffd)
        self.assertEqual(output.raw[cap:],b'\xa5'*(len(output)-cap))
        self.assertEqual(source_buffer.raw[:len(data)],data)
        for invalid in (b'{',b'{"schema":0,"schema":1}',b'\xff',data.replace(b'program.v9',b'program.v5')):
            with self.assertRaises(ValueError):
                self.renderer.render(invalid)

    def test_unpinned_changed_and_wrong_round_trip_images_cannot_fall_back(self):
        core = assembly.assemble_program(V2)
        from hepta.hia_assembly_core_native import SELECTOR as PARSER_SELECTOR, selected_frontend
        from hepta.hia_assembly_renderer_native import selected_renderer
        for value, message in (('', 'must not be empty'),('/unread-renderer.json','pinned helper bundle')):
            with patch.dict(os.environ,{SELECTOR:value}), patch.object(assembly,
                    '_render_assembly_document',side_effect=AssertionError('host fallback')):
                with self.assertRaisesRegex(ValueError,message):
                    assembly.render_assembly(core)
        # Each helper is independently selectable. Removing its selector from
        # an active bundle must fail before either hosted or native dispatch,
        # including when no second selected helper can catch the stale scope.
        routes = (
            ('renderer', SELECTOR, lambda: assembly.render_assembly(core)),
            ('renderer', SELECTOR, selected_renderer),
            ('parser', PARSER_SELECTOR, lambda: assembly.assemble_program(V2)),
            ('parser', PARSER_SELECTOR, lambda: assembly.assemble_program_with_map(V2)),
            ('parser', PARSER_SELECTOR, selected_frontend),
        )
        for role, selector, route in routes:
            with self.subTest(removed_selector=selector, route=route.__name__), self.selected((role,)):
                self.assertIsNotNone(route())
                with patch.dict(os.environ, {}), patch.object(assembly, '_parse_assembly_document',
                        side_effect=AssertionError('host parser fallback after selector removal')), \
                        patch.object(assembly, '_render_assembly_document',
                        side_effect=AssertionError('host renderer fallback after selector removal')), \
                        patch.object(NativeAssemblyCoreFrontend, 'render_with_positions',
                        side_effect=AssertionError('native parser entered stale scope')), \
                        patch.object(NativeAssemblyRenderer, 'render',
                        side_effect=AssertionError('native renderer entered stale scope')):
                    del os.environ[selector]
                    with self.assertRaisesRegex(ValueError, 'selection changed'):
                        route()
        original = NativeAssemblyRenderer.render
        def changed(renderer,raw,**kw):
            result = original(renderer,raw,**kw)
            os.environ[SELECTOR]='/changed-after-native-render.json'
            return result
        with self.selected(), patch.dict(os.environ,{}), patch.object(NativeAssemblyRenderer,'render',changed):
            with self.assertRaisesRegex(ValueError,'selection changed'):
                assembly.render_assembly(core)
        def wrong(renderer,raw,**kw):
            return original(renderer,raw,**kw).replace(b'"value":3',b'"value":4',1)
        with self.selected(), patch.object(NativeAssemblyRenderer,'render',wrong):
            with self.assertRaises(assembly.HIAAssemblyRejected) as refused:
                assembly.render_assembly(core)
            self.assertEqual(refused.exception.code,'E_HIA_ASSEMBLY_ROUNDTRIP')

    def test_ordinary_agent_and_separate_worker_use_both_native_images(self):
        from hepta.hia_agent_service import HIAAgentService
        from tools.hia_agent_native_qualification import Session,ToolClient,exhaustive_u8_workload
        expected = assembly.assemble_program(V2)
        with self.selected() as (root,bundle), patch.object(assembly,'_parse_assembly_document',
                side_effect=AssertionError('Agent used hosted parser')), patch.object(assembly,
                '_render_assembly_document',side_effect=AssertionError('Agent used hosted renderer')):
            service = HIAAgentService(root/'state')
            try:
                session = Session(ToolClient(service.call),prefix='native-presentation')
                frontend = session.manifest['selected_capabilities']['frontend']
                self.assertEqual(frontend['assembly_parser_owner'],'hia-native')
                self.assertEqual(frontend['assembly_renderer_owner'],'hia-native')
                self.assertTrue(frontend['native_assembly_core_selected'])
                self.assertTrue(frontend['native_assembly_renderer_selected'])
                self.assertEqual(frontend['native_assembly_renderer_binding']['image_sha256'],sha256(self.image).hexdigest())
                session.freeze(exhaustive_u8_workload(increment=3))
                reference = session.artifact(V2)
                candidate = session.client.result('hia_candidate',session.arguments(change={
                    'kind':'import','format':'hia-asm.v2','source':reference}))
                self.assertEqual(session.read(candidate['candidate']),expected.canonical_bytes)
                arguments = session.arguments(change={'kind':'import','format':'hia-asm.v2','source':reference})
            finally:
                service.close()
            digest = sha256(bundle.read_bytes()).hexdigest()
            flags = ['--native-helpers-manifest',str(bundle),'--expected-native-helpers-sha256',digest]
            environment = {key:value for key,value in os.environ.items()
                if not (key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST'))}
            script = ('import hepta.hia_agent_assembly as a\n'
                'def forbidden(*args,**kwargs):\n raise AssertionError("Worker used hosted assembly presentation")\n'
                'a._parse_assembly_document=forbidden\na._render_assembly_document=forbidden\n'
                'from hepta.hia_agent_worker import main\nraise SystemExit(main())\n')
            command = [sys.executable,'-B','-E','-s','-c',script]
            discovery = subprocess.run([*command,'--installation-manifest',*flags],cwd=ROOT,
                env=environment,capture_output=True,timeout=60)
            self.assertEqual(discovery.returncode,0,discovery.stderr)
            pins = json.loads(discovery.stdout)
            request = {'schema':'hia-agent-worker-request-v1','tool':'hia_candidate','arguments':arguments,
                'profile_sha256':'a'*64,'catalog_sha256':pins['catalog_sha256']}
            request['request_sha256']=sha256(wire(request)).hexdigest()
            run = subprocess.run([*command,'--state-root',str(root/'state'),'--request-json-stdin',*flags,
                '--expected-worker-sha256',pins['worker_sha256'],'--expected-backend-sha256',pins['backend_sha256'],
                '--expected-catalog-sha256',pins['catalog_sha256']],cwd=ROOT,env=environment,
                input=wire(request),capture_output=True,timeout=60)
            self.assertEqual(run.returncode,0,run.stderr)
            result=json.loads(run.stdout)
            self.assertTrue(result['complete'])
            self.assertEqual(result['response']['status'],'completed',result)
            self.assertEqual(result['request_sha256'],request['request_sha256'])
            self.assertEqual(result['native_helpers_sha256'],digest)
            self.assertEqual(result['response']['result']['candidate']['sha256'],expected.sha256)

if __name__=='__main__':
    unittest.main()
