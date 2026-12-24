"""Independent VM and actual native original-wire position observations."""
from __future__ import annotations
from hashlib import sha256
import ctypes
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from hepta.hia_json_source_positions_native import (
    NativeJsonSourcePositions, PositionedJson, SOURCE, SCHEMA, arena_sizes,
    installed_source_positions,
)
from tools.generate_hia_json_source_positions import document

ROOT = Path(__file__).resolve().parents[1]


class JsonSourcePositionSourceTests(unittest.TestCase):
    def test_existing_decoder_bytes_and_parser_algorithm_are_retained(self):
        from hepta.hia_agent_assembly import render_assembly, assemble_program
        from tools.generate_hia_json_decode import document as legacy, source_program as original
        from tools.generate_hia_json_source_positions import source_program
        self.assertEqual((ROOT / 'examples/hia_bootstrap/json_decode.hepta').read_text(),
                         render_assembly(legacy()))
        self.assertEqual(SOURCE.read_text(), render_assembly(document()))
        self.assertEqual(len(assemble_program(SOURCE.read_bytes()).as_dict()['functions']), 15)
        suffix = '\ndef preflight('
        self.assertEqual(source_program().split(suffix, 1)[1], original().split(suffix, 1)[1])

    def test_independent_vm_reports_real_original_spans(self):
        from tests.test_hia_json_decode_native import vm_arena
        for wire in (b'null', b'-13', b'[]', b'{}', b'[0]', b'"\\ud83d\\ude00"'):
            with self.subTest(wire=wire):
                size, arena = vm_arena(wire, source_path=SOURCE,
                                       sizes=arena_sizes(len(wire), 32, 4))
                self.assertLessEqual(size, 240)
                result = PositionedJson(arena, wire)
                self.assertEqual(result.value, json.loads(wire))
                self.assertEqual(result.span(''), {
                    'kind': 'json_value', 'path': '', 'byte_start': 0,
                    'byte_end': len(wire), 'line': 1, 'column': 1,
                    'end_line': 1, 'end_column': len(wire) + 1})
                if wire == b'[0]':
                    self.assertEqual(result.span('/0')['byte_start'], 1)


class JsonSourcePositionNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        keep = os.environ.get('HIA_SOURCE_POSITIONS_EVIDENCE_DIR')
        cls.temporary = None if keep else tempfile.TemporaryDirectory(prefix='hia-json-source-positions-')
        cls.folder = Path(keep if keep else cls.temporary.name)
        if keep:
            cls.folder.mkdir(parents=True, exist_ok=False)
        seed, seed_receipt = build_seed(cls.folder)
        source = (ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()
        first, first_receipt = compile_stage(cls.folder, 'B1', seed, source, image_format='seed-shared')
        second, second_receipt = compile_stage(cls.folder, 'B2', first, source)
        assert first.read_bytes() == second.read_bytes()
        image, component_receipt = compile_stage(cls.folder, 'json-source-positions', second, SOURCE.read_bytes())
        cls.image = image.read_bytes()
        cls.native = NativeJsonSourcePositions(cls.image, sha256(cls.image).hexdigest())
        cls.manifest = cls.folder / 'manifest.json'
        cls.manifest.write_text(json.dumps({
            'schema': SCHEMA, 'source_sha256': sha256(SOURCE.read_bytes()).hexdigest(),
            'image_path': image.name, 'image_sha256': sha256(cls.image).hexdigest(),
            'compiler_sha256': sha256(second.read_bytes()).hexdigest()}))
        cls.calls = []
        original_entry = cls.native._entry

        def observed(source, source_size, output, output_size, workspace, workspace_size):
            wire = ctypes.string_at(source, source_size)
            result = original_entry(source, source_size, output, output_size, workspace, workspace_size)
            raw = ctypes.string_at(output, result) if 64 <= result <= output_size else b''
            ordinal = len(cls.calls)
            (cls.folder / f'call-{ordinal:03d}.input').write_bytes(wire)
            (cls.folder / f'call-{ordinal:03d}.arena').write_bytes(raw)
            cls.calls.append({'ordinal': ordinal, 'input_bytes': len(wire),
                'input_sha256': sha256(wire).hexdigest(), 'status': result,
                'arena_bytes': len(raw), 'arena_sha256': sha256(raw).hexdigest(),
                'output_capacity': output_size, 'workspace_capacity': workspace_size})
            return result

        cls.native._entry = observed
        cls.receipts = {'seed': seed_receipt, 'B1': first_receipt,
                        'B2': second_receipt, 'component': component_receipt}

    @classmethod
    def tearDownClass(cls):
        (cls.folder / 'ACTUAL_NATIVE_CALLS.json').write_text(json.dumps({
            'schema': 'hepta.json-source-positions-original-observations.v1',
            'source_sha256': sha256(SOURCE.read_bytes()).hexdigest(),
            'image_sha256': sha256(cls.image).hexdigest(), 'calls': cls.calls,
            'compile_receipts': cls.receipts,
            'core_admission_granted': False, 'whole_product_qualified': False,
        }, indent=2) + '\n')
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def test_original_bytes_unicode_key_escapes_crlf_and_empty_keys(self):
        wire = '{\r\n  "é": ["😀", -0, {"a/b~": true}],\r  "\\u0061": null, "": []\n}'.encode()
        value = self.native.positions(wire)
        self.assertEqual(value.value, json.loads(wire))
        expected = {'/é/0': '"😀"'.encode(), '/é/1': b'-0',
                    '/é/2/a~1b~0': b'true', '/a': b'null', '/': b'[]'}
        for path, raw in expected.items():
            with self.subTest(path=path):
                span = value.span(path)
                self.assertEqual(wire[span['byte_start']:span['byte_end']], raw)
                self.assertEqual(span['byte_start'], wire.index(raw))
        self.assertEqual(value.span('/é/0')['line'], 2)
        self.assertEqual(value.span('/é/0')['column'], 9)
        self.assertEqual(value.span('/a')['line'], 3)
        key = value.span('/a', key=True)
        self.assertEqual(wire[key['byte_start']:key['byte_end']], b'"\\u0061"')
        self.assertEqual(value.source_sha256, sha256(wire).hexdigest())

    def test_source_order_distinguishes_repeated_identical_spellings(self):
        wire = b'{"functions":[{"name":"same","params":[]},{"name":"same","params":[]}]}'
        value = self.native.positions(wire)
        paths = ['/functions/0/name', '/functions/1/name', '/functions/0', '/functions/1']
        spans = value.spans(paths)
        first = wire.index(b'"same"')
        second = wire.index(b'"same"', first + 1)
        self.assertEqual([spans[0]['byte_start'], spans[1]['byte_start']], [first, second])
        self.assertLess(spans[2]['byte_end'], spans[3]['byte_start'])
        self.assertEqual(json.loads(wire[spans[2]['byte_start']:spans[2]['byte_end']]), value.value['functions'][0])

    def test_native_positions_match_reference_for_actual_core_refusals(self):
        from hepta.hia_json_source_positions import ReferenceJsonPositions
        from hepta.hia_core_json_source_map import core_json_locations
        from tests.test_hia_rejection_diagnostics import core_refusal_documents
        for name, document in core_refusal_documents():
            wire = json.dumps(document, indent=2).replace('\n', '\r\n').encode()
            expected = core_json_locations(ReferenceJsonPositions(wire))
            with self.subTest(context=name):
                with (patch('json.loads', side_effect=AssertionError('host JSON parse')),
                      patch.object(json.JSONDecoder, 'decode', side_effect=AssertionError('host JSON decode'))):
                    actual = core_json_locations(self.native.positions(wire))
                self.assertEqual(actual, expected)

    def test_selected_native_position_owner_reaches_public_core_diagnostics(self):
        from hepta.hia_core_api import verify_core
        from hepta.hia_diagnostics import program_diagnostic
        from hepta.hia_program import HIAProgramRejected
        from tests.test_hia_rejection_diagnostics import core_refusal_documents
        for name, document in core_refusal_documents():
            wire = json.dumps(document, indent=2).encode()
            with self.assertRaises(HIAProgramRejected) as refusal:
                verify_core(wire, source_name='native-original.json')
            expected = program_diagnostic(refusal.exception)
            with (patch.dict('os.environ', {'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST': str(self.manifest)}),
                  patch('hepta.hia_json_source_positions.ReferenceJsonPositions', side_effect=AssertionError('reference position fallback'))):
                with self.assertRaises(HIAProgramRejected) as refusal:
                    verify_core(wire, source_name='native-original.json')
            self.assertEqual(program_diagnostic(refusal.exception), expected)

    def test_explicit_helper_bundle_pins_the_actual_position_owner(self):
        from hepta.hia_json_source_positions import SELECTOR, source_positions
        from hepta.hia_native_helpers import (
            ABI, SCHEMA as BUNDLE_SCHEMA, TARGET, native_helpers_scope,
            native_helpers_identity,
        )
        bundle = self.folder / 'position-helpers.json'
        bundle.write_text(json.dumps({'schema': BUNDLE_SCHEMA, 'target': TARGET,
            'abi': ABI, 'helpers': [{'selector': SELECTOR,
                'manifest_path': self.manifest.name,
                'manifest_sha256': sha256(self.manifest.read_bytes()).hexdigest()}]}))
        digest = sha256(bundle.read_bytes()).hexdigest()
        clean = {key: value for key, value in os.environ.items()
                 if not (key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST'))}
        wire = b'{"items":[0,true]}'
        with patch.dict(os.environ, clean, clear=True):
            with native_helpers_scope(str(bundle), digest):
                with (patch('hepta.hia_json_source_positions.ReferenceJsonPositions',
                            side_effect=AssertionError('reference position fallback')),
                      patch('json.loads', side_effect=AssertionError('host JSON parse')),
                      patch.object(json.JSONDecoder, 'decode',
                                   side_effect=AssertionError('host JSON decode'))):
                    positioned = source_positions(wire)
                    self.assertEqual(positioned.value, {'items': [0, True]})
                    span = positioned.span('/items/1')
                    self.assertEqual(wire[span['byte_start']:span['byte_end']], b'true')
                self.assertEqual(native_helpers_identity(), {'native_helpers_sha256': digest})
            self.assertNotIn(SELECTOR, os.environ)

    def test_position_owner_never_uses_a_host_json_parser(self):
        loaded = installed_source_positions(str(self.manifest))
        with (patch('json.loads', side_effect=AssertionError('host JSON parse')),
              patch.object(json.JSONDecoder, 'decode', side_effect=AssertionError('host JSON decode'))):
            value = loaded.positions(b'{"a":[1,"\\u00e9",true,null]}')
            self.assertEqual(value.value, {'a': [1, 'é', True, None]})
            span = value.span('/a/1')
            self.assertEqual(span['byte_end'] - span['byte_start'], 8)
        self.assertEqual(self.receipts['component']['forbidden_compiler_modules_loaded'], [])

    def test_nested_containers_all_types_and_empty_object_keys(self):
        values = [None, True, False, -2**128, 2**128, '', 'a\\"\x00é😀', [], {},
                  {'': [0, {'é': '😀', '/~': [[], {}, False]}]}]
        for document in values:
            for escaped in (False, True):
                wire = json.dumps(document, ensure_ascii=escaped, indent=2).encode()
                with self.subTest(document=document, escaped=escaped):
                    positioned = self.native.positions(wire)
                    self.assertEqual(positioned.value, document)
                    root = positioned.span('')
                    self.assertEqual(wire[root['byte_start']:root['byte_end']], wire)

    def test_original_duplicate_key_syntax_unicode_and_budget_refusals(self):
        invalid = [b'{"a":0,"\\u0061":1}', b'[1,]', b'{"x":}', b'"\\ud800"',
                   b'"\xff"', b'01', b'1.0', b'NaN', b'{}x', b'']
        for wire in invalid:
            with self.subTest(wire=wire), self.assertRaises(ValueError):
                self.native.positions(wire)
        for nodes in (1, 2, 64):
            good = b'0' if nodes == 1 else b'[' + b','.join([b'0'] * (nodes - 1)) + b']'
            self.native.positions(good, max_nodes=nodes)
            with self.assertRaises(OverflowError):
                self.native.positions(b'[' + b','.join([b'0'] * nodes) + b']', max_nodes=nodes)
        for depth in (0, 1, 8, 64):
            self.native.positions(b'[' * depth + b'0' + b']' * depth, max_depth=depth)
            with self.assertRaises(OverflowError):
                self.native.positions(b'[' * (depth + 1) + b'0' + b']' * (depth + 1), max_depth=depth)
        for options in ({'max_nodes': True}, {'max_nodes': 262145}, {'max_depth': 65}):
            with self.assertRaises(ValueError):
                self.native.positions(b'0', **options)

    def test_bridge_rejects_corrupted_headers_spans_links_and_key_ranges(self):
        wire = b'{"a":[0,true],"b":"x"}'
        arena = self.native.arena(wire)
        mutations = [(0, 0), (8, 262145), (16, 64), (24, len(arena)+1), (48, 1), (56, 56),
                     (64+56, len(wire)), (64+64, 1),
                     (64+88+8, 1), (64+88+72, 0), (64+88+80, len(wire)+1),
                     (64+176+56, 0), (64+176+64, len(wire)),
                     (64+176+72, 1)]
        for offset, value in mutations:
            broken = bytearray(arena); struct.pack_into('<Q', broken, offset, value)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                PositionedJson(bytes(broken), wire)
        positioned = PositionedJson(arena, wire)
        for path in ('/missing', '/a/01', '/a/-1', '/a/10000000', '/a/0/x'):
            with self.assertRaises(KeyError):
                positioned.span(path)
        for path in ('wrong', '/bad~', '/bad~2', '/'+'x'*4096):
            with self.assertRaises(ValueError):
                positioned.span(path)
        with self.assertRaises(KeyError):
            positioned.span('', key=True)

    def test_actual_sdist_wheel_installed_positions_without_checkout_fallback(self):
        import shutil, subprocess, sys, tarfile, zipfile
        from tests.test_hia_agent_installed_resources import RESOURCES, SDIST_SUPPORT_FILES
        from tests.test_hia_core_json_source_map import simple_program
        from hepta.hia_core_api import verify_core_with_map
        from hepta.hia_json_source_positions import ReferenceJsonPositions
        case = self.folder / 'installed-position-control'
        case.mkdir()
        source, installed = case / 'source', case / 'installed'
        shutil.copytree(ROOT / 'hepta', source / 'hepta',
                        ignore=shutil.ignore_patterns('__pycache__'))
        for name in (*RESOURCES, *SDIST_SUPPORT_FILES, 'setup.py', 'pyproject.toml', 'MANIFEST.in'):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        records = []
        def command(arguments, label, *, cwd=case, env=None):
            record = {'arguments': arguments, 'label': label, 'timeout_seconds': 120}
            records.append(record)
            with (case / (label + '.stdout')).open('xb') as out, (case / (label + '.stderr')).open('xb') as err:
                try:
                    result = subprocess.run(arguments, cwd=cwd, env=env,
                                            stdout=out, stderr=err, timeout=120)
                    record.update(returncode=result.returncode, timed_out=False)
                except subprocess.TimeoutExpired:
                    record.update(timed_out=True)
                    raise
                finally:
                    (case / 'processes.json').write_text(json.dumps(records, indent=2) + '\n')
            self.assertEqual(result.returncode, 0,
                (case / (label + '.stdout')).read_bytes() + (case / (label + '.stderr')).read_bytes())
        command([sys.executable, '-B', 'setup.py', 'sdist', '--dist-dir', str(case / 'sdists')],
                'sdist', cwd=source)
        archive, = (case / 'sdists').glob('*.tar.gz')
        names = ('docs/HIA_CORE_JSON_SOURCE_MAP.md', 'examples/hia_bootstrap/json_source_positions.hepta')
        with tarfile.open(archive) as stream:
            prefix, = {item.name.split('/', 1)[0] for item in stream.getmembers()}
            for name in names:
                member = stream.extractfile(prefix + '/' + name)
                self.assertIsNotNone(member, name)
                with member:
                    self.assertEqual(member.read(), (ROOT / name).read_bytes())
        command([sys.executable, '-B', '-m', 'pip', 'wheel', '--no-cache-dir', '--no-deps',
                 '--no-index', '--no-build-isolation', '--wheel-dir', str(case / 'wheels'),
                 str(archive)], 'wheel')
        wheel, = (case / 'wheels').glob('*.whl')
        with zipfile.ZipFile(wheel) as stream:
            for name in names:
                self.assertEqual(stream.read('hepta/_data/' + name), (ROOT / name).read_bytes())
        command([sys.executable, '-B', '-m', 'pip', 'install', '--no-cache-dir', '--no-deps',
                 '--no-index', '--target', str(installed), str(wheel)], 'install')
        shutil.rmtree(source)
        cases = []
        for raw, paths in ((b'{"items":[0,true]}', ['', '/items/1']),
                           ('{\r\n"é":["😀",null],"\\u0061":true}'.encode(), ['', '/é/0', '/a']),
                           (b'{"":[]}', ['', '/'])):
            reference = ReferenceJsonPositions(raw)
            cases.append({'raw': raw.hex(), 'paths': paths,
                          'value': reference.value, 'spans': reference.spans(paths)})
        raw = ('\r\n' + json.dumps(simple_program(), indent=2).replace('\n', '\r\n')).encode()
        checked, mapping = verify_core_with_map(raw, source_name='installed-original.json')
        inputs = case / 'inputs.json'
        inputs.write_text(json.dumps({'cases': cases, 'core_raw': raw.hex(),
                                      'core': checked.canonical_bytes.hex(), 'map': mapping}))
        child = r'''import importlib.abc,json,os,sys
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
installed=Path(sys.argv[1]);sys.path.insert(0,str(installed))
class NoCheckout(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in ('tools','tests') or fullname.startswith(('tools.','tests.')):
            raise AssertionError('installed position owner imported checkout: '+fullname)
sys.meta_path.insert(0,NoCheckout())
from hepta.hia_json_source_positions_native import SOURCE,installed_source_positions
from hepta.hia_core_api import verify_core_with_map
assert installed in SOURCE.parents
inputs=json.loads(Path(sys.argv[3]).read_bytes());manifest=sys.argv[2]
native=installed_source_positions(manifest)
with (patch('json.loads',side_effect=AssertionError('host JSON parser')),
      patch.object(json.JSONDecoder,'decode',side_effect=AssertionError('host JSON decoder'))):
    for case in inputs['cases']:
        actual=native.positions(bytes.fromhex(case['raw']))
        assert actual.value==case['value'] and actual.spans(case['paths'])==case['spans']
    try:native.positions(b'{"a":0,"\\u0061":1}')
    except ValueError:pass
    else:raise AssertionError('installed owner accepted duplicate keys')
os.environ['HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST']=manifest
with patch('hepta.hia_json_source_positions.ReferenceJsonPositions',
           side_effect=AssertionError('reference position fallback')):
    checked,mapping=verify_core_with_map(bytes.fromhex(inputs['core_raw']),source_name='installed-original.json')
    assert checked.canonical_bytes.hex()==inputs['core'] and mapping==inputs['map']
    assert mapping['mapping_grants_admission'] is False
original=SOURCE.read_bytes();mode=SOURCE.stat().st_mode&0o777
try:
    SOURCE.write_bytes(original+b'\n')
    try:installed_source_positions(manifest)
    except ValueError:pass
    else:raise AssertionError('warm owner accepted changed packaged source')
    SOURCE.write_bytes(original);SOURCE.unlink()
    try:installed_source_positions(manifest)
    except (ValueError,FileNotFoundError):pass
    else:raise AssertionError('warm owner accepted missing packaged source')
finally:SOURCE.write_bytes(original);SOURCE.chmod(mode)
assert installed_source_positions(manifest).image_sha256==native.image_sha256
for name,module in tuple(sys.modules.items()):
    if name=='hepta' or name.startswith('hepta.'):
        assert installed in Path(module.__file__).resolve().parents,(name,module.__file__)
assert not any(n in ('tools','tests') or n.startswith(('tools.','tests.')) for n in sys.modules)
print(json.dumps({'status':'INSTALLED_NATIVE_JSON_POSITIONS_PASS','position_cases':len(inputs['cases']),
    'source_sha256':sha256(original).hexdigest(),'image_sha256':native.image_sha256,
    'core_sha256':checked.sha256,'source_drift_and_missing_refused':True,
    'isolated':sys.flags.isolated,'no_site':sys.flags.no_site,
    'path':os.environ.get('PATH'),'pythonpath':os.environ.get('PYTHONPATH'),
    'whole_product_qualified':False},sort_keys=True))
'''
        script = case / 'installed_check.py'
        script.write_text(child)
        environment = {key: value for key, value in os.environ.items() if not key.startswith('HEPTA_HIA_')}
        environment.update(PATH='', PYTHONPATH='', PYTHONDONTWRITEBYTECODE='1')
        command([sys.executable, '-I', '-S', '-B', str(script), str(installed),
                 str(self.manifest), str(inputs)], 'installed-check', env=environment)
        observed = json.loads((case / 'installed-check.stdout').read_bytes())
        self.assertEqual(observed['status'], 'INSTALLED_NATIVE_JSON_POSITIONS_PASS')
        self.assertEqual((observed['isolated'], observed['no_site']), (1, 1))
        self.assertEqual((observed['path'], observed['pythonpath']), ('', ''))
        self.assertEqual(observed['source_sha256'], sha256(SOURCE.read_bytes()).hexdigest())
        self.assertEqual(observed['image_sha256'], sha256(self.image).hexdigest())
        self.assertTrue(observed['source_drift_and_missing_refused'])
        (case / 'INSTALLED_OBSERVATION.json').write_text(json.dumps({
            'sdist_sha256': sha256(archive.read_bytes()).hexdigest(),
            'wheel_sha256': sha256(wheel.read_bytes()).hexdigest(),
            'observation': observed}, indent=2) + '\n')


if __name__ == '__main__':
    unittest.main()
