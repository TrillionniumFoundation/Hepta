"""Independent parser parity and actual native execution of the assembly frontend."""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import replace as _workspace_replace
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import (HIAAssemblyRejected, _parse_assembly_document,
                                     _render_assembly_document,
                                     assemble_program, assemble_program_with_map,
                                     diagnose_assembly, render_assembly)
from hepta.hia_assembly_core_native import NativeAssemblyCoreFrontend, installed_frontend
from tests import test_hia_assembly_workspace_native as _workspace_controls
from hepta.hia_program import HIAProgramRejected, verify_program
from tools.generate_hia_assembly_core_frontend import SOURCE_PATH, document
from tools.qualify_hia_selfhost import build_seed, compile_stage, _require_native_loader_host
from tests.test_hia_assembly_v2 import SOURCE as V2, function_header_whitespace_cases
from tests.test_hia_agent_assembly import SOURCE as V1, v6
from tests.test_hia_program import arithmetic, joined_loan_program, resource_program

ROOT = Path(__file__).resolve().parents[1]


class AssemblyCoreNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _require_native_loader_host()
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-assembly-core-')
        cls.addClassCleanup(cls.temporary.cleanup)
        root = Path(cls.temporary.name)
        selected = os.environ.get('HEPTA_HIA_ASSEMBLY_CORE_DEVELOPMENT_COMPILER')
        if selected:
            compiler = Path(selected)
        else:
            seed, _ = build_seed(root)
            compiler, _ = compile_stage(root, 'B1', seed,
                (ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes(), image_format='shared')
        image, _ = compile_stage(root, 'assembly-core', compiler, SOURCE_PATH.read_bytes())
        raw = image.read_bytes()
        cls.compiler, cls.image = compiler, raw
        cls.frontend = NativeAssemblyCoreFrontend(raw, sha256(raw).hexdigest())

    @contextmanager
    def selected(self):
        from hepta.hia_assembly_core_native import SCHEMA, SELECTOR
        from hepta.hia_native_helpers import ABI, SCHEMA as BUNDLE, TARGET, native_helpers_scope
        with tempfile.TemporaryDirectory(prefix='hia-assembly-core-selection-') as temporary:
            root = Path(temporary)
            image = root/'frontend.bin'
            image.write_bytes(self.image)
            manifest = root/'manifest.json'
            manifest.write_text(json.dumps({'schema': SCHEMA,
                'source_sha256': sha256(SOURCE_PATH.read_bytes()).hexdigest(),
                'image_path': image.name, 'image_sha256': sha256(self.image).hexdigest(),
                'compiler_sha256': sha256(self.compiler.read_bytes()).hexdigest()}))
            bundle = root/'bundle.json'
            bundle.write_text(json.dumps({'schema': BUNDLE, 'target': TARGET, 'abi': ABI,
                'helpers': [{'selector': SELECTOR, 'manifest_path': str(manifest),
                             'manifest_sha256': sha256(manifest.read_bytes()).hexdigest()}]}))
            with native_helpers_scope(str(bundle), sha256(bundle.read_bytes()).hexdigest()):
                yield root, manifest

    def assert_same(self, source):
        raw = source.encode() if isinstance(source, str) else source
        expected = _parse_assembly_document(raw)
        with patch('hepta.hia_agent_assembly._parse_assembly_document',
                   side_effect=AssertionError('host parser entered native translation')):
            actual = self.frontend.render(raw)
        self.assertEqual(json.loads(actual), expected)
        return actual

    def test_checked_in_source_and_all_existing_assembly_examples(self):
        self.assertEqual(SOURCE_PATH.read_text(), render_assembly(document()))
        count = 0
        for path in sorted((ROOT/'examples').rglob('*.hepta')):
            raw = path.read_bytes()
            if not raw.lstrip().startswith(b'hia-asm.'):
                continue
            with self.subTest(path=path.relative_to(ROOT)):
                self.assert_same(raw)
                count += 1
        self.assertGreater(count, 200)

    def test_v1_v2_canonical_core_unicode_and_comments(self):
        sources = [V1, V2, V2.replace('\n', '\r\n'), V2.rstrip('\n')]
        for rev in (6, 7, 8, 9):
            sources.append(V1.replace('program.v6', 'program.v'+str(rev)))
        for cp in ('\t','\u0085','\u00a0','\u1680','\u2000','\u2007',
                   '\u200a','\u2028','\u2029','\u202f','\u205f','\u3000'):
            sources.append(V1.replace('fn total', 'fn'+cp+'total').replace('a:u32,b:u32',
                'a'+cp+':'+cp+'u32,'+cp+'b:u32'))
        sources += [V2.replace('const 3', 'const -0'),
                    V2.replace('const 3', 'const() {"value":-0}'),
                    V2.replace('const 3', 'const() {"value":3,"note":"#中\\\"#"}')]
        for source in sources:
            with self.subTest(source=source[:100]):
                actual = self.assert_same(source)
                try:
                    expected = assemble_program(source)
                except HIAProgramRejected:
                    with self.assertRaises(HIAProgramRejected):
                        verify_program(actual)
                else:
                    self.assertEqual(verify_program(actual).canonical_bytes, expected.canonical_bytes)

        cases = list(function_header_whitespace_cases())
        expected = {}
        for label, raw, accepted, _ in cases:
            if accepted:
                with self.subTest(function_header=label):
                    expected[label] = assemble_program(raw).canonical_bytes
                    actual = self.assert_same(raw)
                    self.assertEqual(verify_program(actual).canonical_bytes, expected[label])
        with self.selected(), patch('hepta.hia_agent_assembly._parse_assembly_document',
                side_effect=AssertionError('host parser entered native function-header admission')):
            for label, raw, accepted, _ in cases:
                with self.subTest(function_header=label):
                    if accepted:
                        core, mapping = assemble_program_with_map(raw)
                        self.assertEqual(core.canonical_bytes, expected[label])
                        self.assertEqual(mapping['source_sha256'], sha256(raw).hexdigest())
                    else:
                        for parser in (self.frontend.render, assemble_program):
                            with self.subTest(parser=parser.__name__):
                                with self.assertRaises(HIAAssemblyRejected) as refused:
                                    parser(raw)
                                self.assertEqual(refused.exception.code, 'E_HIA_ASSEMBLY')
                                self.assertEqual(refused.exception.phase, 'syntax')
                                self.assertEqual(refused.exception.line, 3)

    def test_borrow_move_effects_cfg_and_semantic_refusals_remain_core_owned(self):
        for source in (render_assembly(v6(arithmetic('int.add.checked','u8'))),
                       render_assembly(v6(resource_program())),
                       render_assembly(v6(joined_loan_program()))):
            raw = self.assert_same(source)
            self.assertEqual(verify_program(raw).canonical_bytes, assemble_program(source).canonical_bytes)
        resource = render_assembly(v6(resource_program()))
        invalid = [V2.replace('call helper(x)','call absent(x)'),
                   V2.replace('three:u8 = const 3','three:u8 = const true'),
                   resource.replace('  _ = owner.drop(moved)\n',''),
                   resource.replace('owner.drop(moved)','owner.drop(owner)'),
                   resource.replace('  _ = loan.end(writer)\n','')]
        for source in invalid:
            with self.subTest(source=source[:120]):
                raw = self.assert_same(source)
                with self.assertRaises(HIAProgramRejected) as old:
                    assemble_program(source)
                with self.assertRaises(HIAProgramRejected) as new:
                    verify_program(raw)
                self.assertEqual(new.exception.code, old.exception.code)

    def test_strict_json_grammar_and_surface_refusals(self):
        invalid = [V2.replace('const 3','const '+x) for x in ('03','-00','+0','3.0')]
        invalid += [V2.replace('three:u8 = const 3','three = const 3'),
                    V2.replace('entry(start)','entry(other)',1),
                    V2.replace('effects() ',''), V2.replace('hia-asm.v2','hia-asm.v1'),
                    V2.replace('hia-asm.v2','hia-asm.v3'), V1+'garbage\n',
                    V1.replace('  ret(answer)\n',''), V1.removesuffix('end\n'),
                    V1.replace('exports(total)','exports(total)\nexports(total)'),
                    V1.replace('ret(answer)','ret(answer)\nret(answer)'),
                    V1.replace('block entry(a:u32,b:u32)','block entry(a:u32,b:u32,)')]
        for attrs in ('{"mode":"wrap","mode":"checked"}',
                      '{"mode":"wrap","\\u006dode":"checked"}',
                      '{"mode":NaN}', '["wrap"]', '{"mode":'+'['*17+'0'+']'*17+'}',
                      '{"mode":"\\ud800"}', '{"mode":"\\uDC00"}'):
            invalid.append(V1.replace('{"mode":"wrap"}',attrs,1))
        for source in invalid:
            with self.subTest(source=source[:100]):
                with self.assertRaises(HIAAssemblyRejected):
                    _parse_assembly_document(source)
                with self.assertRaises(HIAAssemblyRejected):
                    self.frontend.render(source.encode())
        for suffix in (b'\x00',b'\x80',b'\xc0\x80',b'\xed\xa0\x80',
                       b'\xf4\x90\x80\x80',b'\xe2\x82',b'\xef\xbb\xbf'):
            with self.subTest(suffix=suffix),self.assertRaises(HIAAssemblyRejected):
                self.frontend.render(V2.encode()+b'# invalid '+suffix)

    def test_input_and_output_bounds_have_no_success_on_partial_result(self):
        for raw in (b' '*(1048576+1), b' '*16385, b'\n'*16384):
            with self.assertRaises(HIAAssemblyRejected):
                self.frontend.render(raw)
        raw = V2.encode()
        expected = self.frontend.render(raw)
        source = ctypes.create_string_buffer(raw)
        output = ctypes.create_string_buffer(b'\xa5'*(len(expected)+32))
        work = ctypes.create_string_buffer(65568)
        for cap in (0,1,len(expected)-1):
            ctypes.memset(output,165,len(output))
            status = self.frontend._entry(source,len(raw),output,cap,work,65536)
            self.assertEqual(status,0xfffffffe)
            self.assertEqual(output.raw[cap:],b'\xa5'*(len(output)-cap))
        status = self.frontend._entry(source,len(raw),output,len(output),work,65535)
        self.assertEqual(status,0xfffffffd)
        self.assertEqual(source.raw[:len(raw)],raw)
        self.assertEqual(work.raw[65536:],bytes(32))

    def test_v2_canonical_wire_limits_count_normalized_json_and_expansion(self):
        samples = [V2, V2.replace('const 3','const -0')]
        for note in ('#中🧩','\\"#','\b\f\n\r\t\x00','\u007f\u2028'):
            for ascii_only in (False, True):
                attrs = json.dumps({'note':note,'value':3},ensure_ascii=ascii_only)
                samples.append(V2.replace('const 3','const() '+attrs))
        for raw in [source.encode() for source in samples]:
            with self.subTest(source=raw[:100]):
                expected = _render_assembly_document(_parse_assembly_document(raw)).encode()
                source = ctypes.create_string_buffer(raw)
                output = ctypes.create_string_buffer(8 << 20)
                work = ctypes.create_string_buffer(65536)
                status = self.frontend._entry(source,len(raw),output,len(output),work,len(work))
                self.assertLessEqual(status,len(output))
                self.assertEqual(struct.unpack_from('<Q',work,224)[0],len(expected))
                self.assertEqual(struct.unpack_from('<Q',work,248)[0],expected.count(b'\n'))
        params = ','.join('p'+str(i).zfill(3)+'x'*100+':u8' for i in range(100))
        oversized = 'hia-asm.v2 hepta.hia.program.v9 expansion\n'
        oversized += ''.join('fn f'+str(i)+'('+params+') -> () effects() entry(b)\n'
                             'block b(*)\nret()\nend\n' for i in range(65))
        self.assertLess(len(oversized.encode()),1 << 20)
        self.assertLess(max(map(len,oversized.splitlines())),16384)
        with self.assertRaises(HIAAssemblyRejected):
            _parse_assembly_document(oversized)
        with self.assertRaises(HIAAssemblyRejected) as rejected:
            self.frontend.render(oversized.encode())
        self.assertEqual(rejected.exception.code,'E_HIA_ASSEMBLY_LIMIT')

    def test_native_frontend_core_renderer_and_selfhost_execute_all_u8_inputs(self):
        from hepta.hia_core_json_frontend_native import NativeCoreJsonFrontend
        import subprocess
        root = Path(self.temporary.name)
        image, _ = compile_stage(root,'native-core-renderer',self.compiler,
            (ROOT/'examples/hia_bootstrap/core_json_frontend.hepta').read_bytes())
        code = image.read_bytes()
        renderer = NativeCoreJsonFrontend(code,sha256(code).hexdigest())
        with patch('hepta.hia_agent_assembly._parse_assembly_document',
                   side_effect=AssertionError('host assembly parser entered native composition')):
            wire = self.frontend.render(V2.encode())
            canonical_v1 = renderer.render(wire,output_profile='elf')
            object_path, receipt = compile_stage(root,'composed-program',self.compiler,
                                                canonical_v1)
        self.assertEqual(receipt['forbidden_compiler_modules_loaded'],[])
        shared = root/'composed-program.so'
        subprocess.run(['ld','-shared','-o',str(shared),str(object_path)],
                       check=True,capture_output=True,timeout=20)
        library = ctypes.CDLL(str(shared))
        function = library.transform
        function.argtypes,function.restype = [ctypes.c_uint8],ctypes.c_uint8
        for value in range(256):
            self.assertEqual(function(value),(value+3)&255)

    def test_native_positions_preserve_original_spans_and_refusal_identity(self):
        from hepta.hia_assembly_source_positions import decode_positions
        from tests.test_hia_source_map import (
            SOURCE as MAPPED, structural_refusal_sources, loan_refusal_sources,
            duplicate_function_source, returned_loan_span_sources,
            returned_loan_refusal_sources)
        sources = [V1.encode(), V2.encode(), MAPPED.replace('\n','\r\n').encode()]
        sources += [case['source'] for case in returned_loan_span_sources()]
        refused = []
        for version in (1, 2):
            refused += [row['source'] for row in structural_refusal_sources(version)]
            refused += [row['source'] for row in loan_refusal_sources(version)]
            refused += [duplicate_function_source(version, invalid_type=invalid)[0]
                        for invalid in (False, True)]
        escaped_refusals = list(returned_loan_refusal_sources())
        refused += [case['source'] for case in escaped_refusals
                    if case['phase'] == 'core_verification']
        for raw in sources + refused:
            with self.subTest(source=raw[:100]):
                expected = []
                _parse_assembly_document(raw, locations=expected)
                _, records = self.frontend.render_with_positions(raw)
                self.assertEqual(decode_positions(raw, records), expected)
        expected_diagnostics = [diagnose_assembly(raw, source_name='original.hepta')
                                for raw in refused]
        with self.selected(), patch('hepta.hia_agent_assembly._parse_assembly_document',
                    side_effect=AssertionError('host parser entered native diagnostics')):
            for raw, expected in zip(refused, expected_diagnostics):
                with self.subTest(source=raw[:100]):
                    self.assertEqual(diagnose_assembly(raw, source_name='original.hepta'), expected)
            for case in escaped_refusals:
                with self.subTest(escaped_refusal=case['label']):
                    report = diagnose_assembly(case['source'])
                    self.assertFalse(report['accepted'])
                    self.assertFalse(report['native_artifact_created'])
                    self.assertFalse(report['safety_certificate'])
                    self.assertEqual(report['diagnostic']['code'], case['code'])
                    self.assertEqual(report['diagnostic']['phase'], case['phase'])

    def test_ordinary_mcp_import_uses_pinned_native_frontend_and_exact_map(self):
        import subprocess
        import sys
        from hepta.hia_agent_service import HIAAgentService
        from tools.hia_agent_native_qualification import Session, ToolClient, exhaustive_u8_workload
        expected = [assemble_program_with_map(source) for source in (V1, V2)]
        with self.selected() as (root, manifest), patch(
                'hepta.hia_agent_assembly._parse_assembly_document',
                side_effect=AssertionError('host parser entered native MCP candidate')):
            service = HIAAgentService(root/'state')
            try:
                session = Session(ToolClient(service.call), prefix='native-assembly')
                discovery = session.manifest['selected_capabilities']['frontend']
                self.assertEqual(discovery['assembly_parser_owner'], 'hia-native')
                self.assertEqual(discovery['assembly_source_positions_owner'], 'hia-native')
                self.assertTrue(discovery['native_assembly_core_selected'])
                self.assertFalse(discovery['native_stdio_frontend_selected'])
                self.assertEqual(discovery['native_assembly_binding'], {
                    'source_sha256': sha256(SOURCE_PATH.read_bytes()).hexdigest(),
                    'image_sha256': sha256(self.image).hexdigest(),
                    'manifest_sha256': sha256(manifest.read_bytes()).hexdigest()})
                session.freeze(exhaustive_u8_workload())
                for format, source, (core, mapping) in zip(('hia-asm.v1', 'hia-asm.v2'),
                                                           (V1, V2), expected):
                    artifact = session.artifact(source)
                    response = session.client.result('hia_candidate', session.arguments(change={
                        'kind': 'import', 'format': format, 'source': artifact}))
                    self.assertEqual(session.read(response['candidate']), core.canonical_bytes)
                    self.assertTrue(response['core_admitted'])
                    self.assertFalse(response['adopted'])
                    details = session.read_json(response['diagnostics'])
                    index = session.read_json(details['source_map'])
                    self.assertEqual(index['schema'], 'hepta.hia.assembly-source-map-index.v1')
                    self.assertTrue(index['complete'])
                    nodes = []
                    for reference in index['pages']:
                        page = session.read_json(reference)
                        self.assertEqual(page['source_sha256'], mapping['source_sha256'])
                        self.assertEqual(page['core_sha256'], mapping['core_sha256'])
                        nodes.extend(page['nodes'])
                    self.assertEqual(index['node_count'], len(nodes))
                    actual_map = {key: value for key, value in index.items()
                                  if key not in ('pages', 'node_count', 'complete')}
                    actual_map.update(schema=mapping['schema'], nodes=nodes)
                    mapping['source_name'] = artifact['uri']
                    self.assertEqual(actual_map, mapping)
                invalid = session.artifact(V2.replace('call helper(x)', 'call missing(x)'))
                response = session.client.call('hia_candidate', session.arguments(change={
                    'kind': 'import', 'format': 'hia-asm.v2', 'source': invalid}),
                    expected_status='rejected')
                self.assertEqual(response['error']['code'], 'E_HIA_CALL')
                worker_arguments = session.arguments(change={'kind': 'import',
                    'format': 'hia-asm.v2', 'source': artifact})
            finally:
                service.close()
            # Reopen the durable context in the actual one-request worker.
            # The worker captures its own pinned helper scope; no parent mapping
            # or ambient selector crosses the process boundary.
            def encoded(value):
                return json.dumps(value, ensure_ascii=False, sort_keys=True,
                                  separators=(',', ':'), allow_nan=False).encode()
            bundle = root/'bundle.json'
            digest = sha256(bundle.read_bytes()).hexdigest()
            flags = ['--native-helpers-manifest', str(bundle),
                     '--expected-native-helpers-sha256', digest]
            environment = {key: value for key, value in os.environ.items()
                           if not (key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST'))}
            installation = subprocess.run([sys.executable, '-B', '-E', '-s',
                '-m', 'hepta.hia_agent_worker', '--installation-manifest', *flags],
                cwd=ROOT, env=environment, capture_output=True, timeout=60)
            self.assertEqual(installation.returncode, 0, installation.stderr.decode())
            pins = json.loads(installation.stdout)
            self.assertEqual(pins['native_helpers_sha256'], digest)
            request = {'schema': 'hia-agent-worker-request-v1', 'tool': 'hia_candidate',
                       'arguments': worker_arguments, 'profile_sha256': 'a'*64,
                       'catalog_sha256': pins['catalog_sha256']}
            request['request_sha256'] = sha256(encoded(request)).hexdigest()
            script = ('import hepta.hia_agent_assembly as a\n'
                      'def forbidden(*args, **kwargs):\n'
                      ' raise AssertionError("worker used hosted assembly parser")\n'
                      'a._parse_assembly_document=forbidden\n'
                      'from hepta.hia_agent_worker import main\n'
                      'raise SystemExit(main())\n')
            run = subprocess.run([sys.executable, '-B', '-E', '-s', '-c', script,
                '--state-root', str(root/'state'), '--request-json-stdin', *flags,
                '--expected-worker-sha256', pins['worker_sha256'],
                '--expected-backend-sha256', pins['backend_sha256'],
                '--expected-catalog-sha256', pins['catalog_sha256']],
                input=encoded(request), cwd=ROOT, env=environment,
                capture_output=True, timeout=60)
            self.assertEqual(run.returncode, 0, run.stderr.decode())
            report = json.loads(run.stdout)
            self.assertTrue(report['complete'])
            self.assertEqual(report['request_sha256'], request['request_sha256'])
            self.assertEqual(report['native_helpers_sha256'], digest)
            self.assertEqual(report['response']['status'], 'completed', report)
            self.assertEqual(report['response']['result']['candidate']['sha256'], expected[1][0].sha256)

    def test_empty_unpinned_and_changed_native_selection_cannot_fall_back(self):
        from hepta.hia_assembly_core_native import SELECTOR
        for selection, message in (('', 'must not be empty'),
                                    ('/unread-native-manifest.json', 'pinned helper bundle')):
            with self.subTest(selection=selection), patch.dict(os.environ, {SELECTOR: selection}), \
                    patch('hepta.hia_agent_assembly._parse_assembly_document',
                          side_effect=AssertionError('reference fallback entered')):
                with self.assertRaisesRegex(ValueError, message):
                    assemble_program(V2)
        with self.selected(), patch('hepta.hia_agent_assembly.MAX_OPERATIONS', 16385):
            with self.assertRaises(HIAAssemblyRejected) as refused:
                assemble_program(V2)
            self.assertEqual(refused.exception.code, 'E_HIA_ASSEMBLY_PROFILE')
        original = NativeAssemblyCoreFrontend.render_with_positions
        def changed(image, source):
            result = original(image, source)
            os.environ[SELECTOR] = '/replaced-after-native-entry.json'
            return result
        with self.selected(), patch.dict(os.environ, {}), \
                patch.object(NativeAssemblyCoreFrontend, 'render_with_positions', changed):
            with self.assertRaisesRegex(ValueError, 'selection changed'):
                assemble_program(V2)


    def _workspace_representation(self, inputs):
        # Use this class's existing current-cold image and manifest fixture.
        # No extra compiler build, default selection or environment patch.
        with self.selected() as (_root, manifest):
            frontend = installed_frontend(str(manifest))
            producer = _workspace_controls.producer_identity(frontend)
            with _workspace_controls.forbidden_implicit_paths():
                result = _workspace_controls.represent(
                    frontend, inputs, expected_producer=producer)
        return result, producer

    def test_workspace_actual_native_v2_complete_two_module_representation(self):
        result, producer = self._workspace_representation(_workspace_controls.modules())
        self.assertEqual(json.loads(result.workspace), _workspace_controls.WORKSPACE)
        self.assertEqual([row.submitted.source for row in result.modules],
                         [_workspace_controls.APP, _workspace_controls.WORD])
        for row in result.modules:
            self.assertEqual(row.producer_before, producer)
            self.assertEqual(row.producer_after, producer)
            self.assertGreater(row.position_records, 1)
            self.assertEqual(len(row.positions), 128 * row.position_records)
        manifest = json.loads(result.manifest_json)
        self.assertEqual(manifest['representation_invocations_returned'], 2)
        self.assertFalse(manifest['claims']['native_graph_resolution_performed'])
        self.assertFalse(manifest['claims']['whole_Core_admission_checked'])

    def test_workspace_actual_native_v1_v2_CRLF_preserve_Core_and_originals(self):
        inputs = _workspace_controls.modules()
        v2, _ = self._workspace_representation(inputs)
        explicit = 'block start(source:readbuf,target:mutbuf,result:mutbuf)'
        app = _workspace_controls.APP.decode().replace('hia-asm.v2', 'hia-asm.v1')
        app = app.replace('block start(*)', explicit)
        app = app.replace('copied:u32 = call copy_word(source,target,result)',
                          'copied:u32 = call(source,target,result) {"function":"copy_word"}')
        word = _workspace_controls.WORD.decode().replace('hia-asm.v2', 'hia-asm.v1')
        word = word.replace('block start(*)', explicit)
        word = word.replace('zero:usize = const 0', 'zero:usize = const() {"value":0}')
        word = word.replace('copied:u32 = const 8', 'copied:u32 = const() {"value":8}')
        v1_inputs = (_workspace_replace(inputs[0], source_format='hia-asm.v1', source=app.encode()),
                     _workspace_replace(inputs[1], source_format='hia-asm.v1', source=word.encode()))
        v1, _ = self._workspace_representation(v1_inputs)
        crlf_inputs = tuple(_workspace_replace(row, source=row.source.replace(b'\n', b'\r\n'))
                            for row in inputs)
        crlf, _ = self._workspace_representation(crlf_inputs)
        self.assertEqual(v1.workspace, v2.workspace)
        self.assertEqual(crlf.workspace, v2.workspace)
        self.assertEqual(v1.modules[0].submitted.source, app.encode())
        self.assertEqual(crlf.modules[0].submitted.source, crlf_inputs[0].source)
        self.assertNotEqual(v1.modules[0].positions, v2.modules[0].positions)

    def test_workspace_actual_native_return_loans_retained_and_refused(self):
        inputs = _workspace_controls.modules()
        source = inputs[0].source.replace(
            b'entry(start)\n', b'entry(start) return_loans([null])\n')
        inputs = (_workspace_replace(inputs[0], source=source), inputs[1])
        with self.assertRaises(_workspace_controls.AssemblyWorkspaceRejected) as caught:
            self._workspace_representation(inputs)
        error = caught.exception
        self.assertEqual(error.code, 'E_HIA_ASSEMBLY_WORKSPACE_LOANS')
        self.assertEqual(len(error.captures), 1)
        self.assertEqual(error.captures[0].submitted.source, source)
        self.assertIn('return_loans', json.loads(error.captures[0].core)['functions'][0])

    def test_workspace_actual_native_syntax_refusal_has_no_fallback(self):
        inputs = _workspace_controls.modules()
        source = inputs[0].source.replace(b'copied:u32 = call', b'copied = call')
        inputs = (_workspace_replace(inputs[0], source=source), inputs[1])
        with self.assertRaises(_workspace_controls.AssemblyWorkspaceRejected) as caught:
            self._workspace_representation(inputs)
        self.assertEqual(len(caught.exception.captures), 1)
        self.assertEqual(caught.exception.captures[0].submitted.source, source)
        self.assertIsNone(caught.exception.captures[0].core)


if __name__ == '__main__':
    unittest.main()
