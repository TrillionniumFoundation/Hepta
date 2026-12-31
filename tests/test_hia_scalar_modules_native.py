"""Finite native HIA module ABI controls; no host-language call substitutes."""
from __future__ import annotations
import builtins
import copy
import ctypes
from contextlib import ExitStack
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

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_scalar_module_object_native import (
    MAGIC, SOURCE, LIMIT, LINK_LIMIT, LINK_WORKSPACE, ModuleImageSelection,
    NativeScalarModuleObject, NativeModuleElfLinker,
)
from hepta.hia_scalar_modules import module_packet, build_scalar_workspace
from hepta.hia_core_module_graph_native import NativeCoreModuleGraph, WORKSPACE_SCHEMA
ROOT = Path(__file__).resolve().parents[1]
INVALID, NO_SPACE = 0xffffffff, 0xfffffffe


def project(increment=7, typ='u32', initial=30):
    from tests.test_hia_program import b, c, f, i, m, ret
    app = m(
        f('entry', [], [typ], [], [
            b('b0', [], [c('value', typ, initial),
              i('call', ['value'], [('answer', typ)], function='local')], ret('answer'))]),
        f('local', [('a', typ)], [typ], [], [
            b('b0', [('a', typ)],
              [i('call', ['a'], [('answer', typ)], function='use')], ret('answer'))]))
    library = m(f('plus', [('a', typ)], [typ], [], [
        b('b0', [('a', typ)], [c('delta', typ, increment),
          i('int.add.wrap', ['a', 'delta'], [('answer', typ)])], ret('answer'))]))
    for core, name in ((app, 'app'), (library, 'lib')):
        core['schema'], core['module'] = 'hepta.hia.program.v8', name
    return {'schema': WORKSPACE_SCHEMA, 'entry': 'app', 'modules': [
        {'core': app, 'exports': ['entry'],
         'imports': [{'alias': 'use', 'module': 'lib', 'symbol': 'plus'}]},
        {'core': library, 'exports': ['plus'], 'imports': []}]}


def project_sixteen_u64():
    from tests.test_hia_program import b, c, f, i, m, ret
    values = [0x8100000000000001 + index * 0x001020304050607 for index in range(16)]
    weights = [2 * index + 1 for index in range(16)]
    actual = ['actual' + str(index) for index in range(16)]
    params = [('arg' + str(index), 'u64') for index in range(16)]
    caller_ops = [c(name, 'u64', value) for name, value in zip(actual, values)]
    caller_ops.append(i('call', actual, [('answer', 'u64')], function='use16'))
    app = m(f('entry', [], ['u64'], [], [b('b0', [], caller_ops, ret('answer'))]))
    callee_ops = [c('acc0', 'u64', 0)]
    for index, ((name, _), weight) in enumerate(zip(params, weights)):
        callee_ops.extend([c('weight' + str(index), 'u64', weight),
            i('int.mul.wrap', [name, 'weight' + str(index)], [('term' + str(index), 'u64')]),
            i('int.add.wrap', ['acc' + str(index), 'term' + str(index)],
              [('acc' + str(index + 1), 'u64')])])
    library = m(f('weighted', params, ['u64'], [], [b('b0', params, callee_ops, ret('acc16'))]))
    for core, name in ((app, 'app'), (library, 'lib')):
        core['schema'], core['module'] = 'hepta.hia.program.v8', name
    workspace = {'schema': WORKSPACE_SCHEMA, 'entry': 'app', 'modules': [
        {'core': app, 'exports': ['entry'],
         'imports': [{'alias': 'use16', 'module': 'lib', 'symbol': 'weighted'}]},
        {'core': library, 'exports': ['weighted'], 'imports': []}]}
    return workspace, values, weights


def constant_source(module='sample', value=37, *, count=1):
    parts = [f'hia-asm.v1 hepta.hia.program.v8 {module}\nexports(entry)\n']
    for index in range(count):
        name = 'entry' if index == 0 else 'body' + str(index)
        parts.append(f'fn {name}() -> (u32) effects() entry(b0)\nblock b0()\n'
                     f'  answer:u32 = const() {{"value":{value}}}\n  ret(answer)\nend\n')
    return ''.join(parts).encode()


def library_source(typ='u32', count=1, value=7):
    names = ['arg' + str(i) for i in range(count)]
    params = ','.join(name + ':' + typ for name in names)
    operations = ''
    if count:
        operations = f'  delta:{typ} = const() {{"value":{value}}}\n'
        operations += f'  answer:{typ} = int.add.wrap({names[-1]},delta)\n'
    else:
        operations = f'  answer:{typ} = const() {{"value":{value}}}\n'
    return (f'hia-asm.v1 hepta.hia.program.v8 lib\n'
            f'fn body({params}) -> ({typ}) effects() entry(b0)\n'
            f'block b0({params})\n' + operations + '  ret(answer)\nend\n').encode()


def independent_packet(module, source, imports=(), exports=(('entry', 'entry'),)):
    # This fixture spells all 64-bit fields independently of production marshalling.
    out = bytearray(struct.pack('<8Q', int.from_bytes(b'HIAMODC1', 'little'),
                                1, len(module), len(imports), len(exports), len(source), 0, 0))
    out.extend(module)
    for alias, target, symbol, codes, result in imports:
        out.extend(struct.pack('<21Q', len(alias), len(target), len(symbol),
                               len(codes), result, *codes, *([0] * (16 - len(codes)))))
        out.extend(alias + target + symbol)
    for local, symbol in exports:
        local = local.encode() if type(local) is str else local
        symbol = symbol.encode() if type(symbol) is str else symbol
        out.extend(struct.pack('<2Q', len(local), len(symbol)))
        out.extend(local + symbol)
    out.extend(source)
    return bytes(out)


def reference(checked, payload, capacity=4096, workspace=LIMIT):
    machine = _Machine(checked, 50000000, 64 << 20, None, 256)
    roots = [_Owner(-1, bytearray(payload)),
             _Owner(-2, bytearray(b'\xa5' * capacity)),
             _Owner(-3, bytearray(workspace))]
    result = machine.invoke(checked.as_dict()['functions'][0],
                            [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)])
    assert bytes(roots[0].data) == payload
    return result[0], bytes(roots[1].data)


def object_tables(raw):
    # Independent fixed ELF structure reader; it never emits an object or resolves a name.
    if raw[:16] != b'\x7fELF\x02\x01\x01' + bytes(9):
        raise AssertionError('ELF identification differs')
    if struct.unpack_from('<HHI', raw, 16) != (1, 62, 1):
        raise AssertionError('not an x86-64 relocatable module')
    at = struct.unpack_from('<Q', raw, 40)[0]
    count, names_index = struct.unpack_from('<HH', raw, 60)
    if count != 7 or names_index != 4 or at + count * 64 != len(raw):
        raise AssertionError('module section extent differs')
    sections = [struct.unpack_from('<IIQQQQIIQQ', raw, at + i * 64) for i in range(count)]
    table = sections[2]
    strings = sections[3]
    strraw = raw[strings[4]:strings[4] + strings[5]]
    rows = []
    for pos in range(table[4], table[4] + table[5], 24):
        name, info, other, section, value, size = struct.unpack_from('<IBBHQQ', raw, pos)
        end = strraw.index(b'\0', name)
        rows.append({'name': strraw[name:end], 'binding': info >> 4, 'kind': info & 15,
                     'other': other, 'section': section, 'value': value, 'size': size})
    rela = sections[6]
    relocations = [struct.unpack_from('<QQq', raw, pos)
                   for pos in range(rela[4], rela[4] + rela[5], 24)]
    return sections, rows, relocations


def write_json(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


FULL_WIDTH_OBSERVER = r'''"""Read one full scalar result from this test's exact HIA-linked ELF wrapper."""
from __future__ import annotations
import ctypes, hashlib, json, struct, sys
from pathlib import Path

root, image_path, object_path = map(Path, sys.argv[1:4])
image_sha, object_sha, loader_sha = sys.argv[4:7]
expected = int(sys.argv[7])
if not 0 <= expected < 1 << 64 or sys.flags.isolated != 1 or not sys.dont_write_bytecode:
    raise SystemExit("bounded isolated full-width observation required")
loader_path = root / "hepta/hia_json_preflight_native.py"
if hashlib.sha256(loader_path.read_bytes()).hexdigest() != loader_sha:
    raise SystemExit("original trusted loader source differs")
image, obj = image_path.read_bytes(), object_path.read_bytes()
if (hashlib.sha256(image).hexdigest() != image_sha
        or hashlib.sha256(obj).hexdigest() != object_sha):
    raise SystemExit("actual linked/object bytes differ")
if (image[:16] != b"\x7fELF\x02\x01\x01" + bytes(9)
        or struct.unpack_from("<HHI", image, 16) != (2, 62, 1)
        or struct.unpack_from("<Q", image, 24)[0] != 4194536
        or struct.unpack_from("<Q", image, 32)[0] != 64
        or struct.unpack_from("<HH", image, 54) != (56, 3)):
    raise SystemExit("closed HIA linked ELF header differs")
segments = [struct.unpack_from("<IIQQQQQQ", image, 64 + i * 56) for i in range(3)]
rx, rw, stack = segments
if (rx[0:5] != (1, 5, 0, 4194304, 4194304)
        or rx[5] != rx[6] or not 256 <= rx[5] <= len(image) or rx[7] != 4096
        or rw[0:2] != (1, 6) or rw[5] != 0 or rw[6] != 0
        or rw[2] > len(image) or rw[3] != 4194304 + rw[2]
        or stack[0:2] != (0x6474e551, 6) or stack[5] != 0 or stack[6] != 0):
    raise SystemExit("only the exact pure-scalar RX and empty-RW linked profile is observed")
if (image[232:238] != bytes.fromhex("31ed4883e4f0") or image[238] != 0xe8
        or image[243:255] != bytes.fromhex("4889c7b83c0000000f050f0b")):
    raise SystemExit("the existing HIA linker's fixed entry stub differs")
wrapper_at = 243 + struct.unpack_from("<i", image, 239)[0]
if (obj[:16] != b"\x7fELF\x02\x01\x01" + bytes(9)
        or struct.unpack_from("<HHI", obj, 16) != (1, 62, 1)):
    raise SystemExit("original module is not a typed ELF object")
shoff = struct.unpack_from("<Q", obj, 40)[0]
if struct.unpack_from("<HH", obj, 60) != (7, 4) or shoff + 7 * 64 != len(obj):
    raise SystemExit("original module section extent differs")
sections = [struct.unpack_from("<IIQQQQIIQQ", obj, shoff + i * 64) for i in range(7)]
text, symtab, strings = sections[1:4]
if symtab[5] % 24 or symtab[9] != 24 or symtab[4] + symtab[5] > len(obj):
    raise SystemExit("original module symbol table differs")
string_bytes = obj[strings[4]:strings[4] + strings[5]]
exports = []
for at in range(symtab[4], symtab[4] + symtab[5], 24):
    name, info, other, section, value, size = struct.unpack_from("<IBBHQQ", obj, at)
    if name >= len(string_bytes):
        raise SystemExit("original symbol name outside table")
    end = string_bytes.index(b"\0", name)
    if string_bytes[name:end] == b"entry":
        exports.append((info, other, section, value, size))
if len(exports) != 1 or exports[0][:3] != (0x12, 0, 1):
    raise SystemExit("exact public SysV wrapper is missing")
_, _, _, value, size = exports[0]
if (not size or value + size > text[5]
        or text[4] + value + size > len(obj) or not 256 <= wrapper_at
        or wrapper_at + size > rx[5]):
    raise SystemExit("original SysV wrapper extent differs")
wrapper = obj[text[4] + value:text[4] + value + size]
if image[wrapper_at:wrapper_at + size] != wrapper:
    raise SystemExit("linked entry is not the actual module's unchanged SysV wrapper")
sys.path.insert(0, str(root))
from hepta.hia_json_preflight_native import NativeHiaJsonImage
if Path(sys.modules["hepta.hia_json_preflight_native"].__file__).resolve() != loader_path.resolve():
    raise SystemExit("trusted loader resolved outside frozen source")
loaded = NativeHiaJsonImage(image, image_sha)
base = ctypes.cast(loaded._entry, ctypes.c_void_p).value
if not base or ctypes.string_at(base, len(image)) != image:
    raise SystemExit("actual RX mapping differs")
entry = ctypes.CFUNCTYPE(ctypes.c_uint64)(base + wrapper_at)
actual = entry()
if ctypes.string_at(base, len(image)) != image:
    raise SystemExit("trusted scalar entry changed mapped bytes")
if image_path.read_bytes() != image or object_path.read_bytes() != obj:
    raise SystemExit("original artifacts changed")
report = {"schema": "hepta.audit.typed-module-full-u64-result.v1",
          "actual_result_u64": actual, "expected_result_u64": expected,
          "image_sha256": image_sha, "caller_object_sha256": object_sha,
          "trusted_loader_sha256": loader_sha, "wrapper_offset": wrapper_at,
          "wrapper_bytes": size, "wrapper_sha256": hashlib.sha256(wrapper).hexdigest(),
          "mapping_before_after_identical": True, "native_calls": 1,
          "scope": "own just-produced HIA pure-scalar object and HIA-linked ELF only"}
print(json.dumps(report, sort_keys=True), flush=True)
if actual != expected:
    raise SystemExit("full unsigned 64-bit native result differs")
'''


class ScalarModuleSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checked = assemble_program(SOURCE.read_bytes())

    def test_generated_component_retains_original_compiler_caps(self):
        import ast
        ast.parse(FULL_WIDTH_OBSERVER)
        from tools.generate_hia_scalar_module_object import document
        from tools.hia_selfhost_limits import (MODULE_MAX_INSTRUCTIONS, MAX_CORE_NODES,
                                               MODULE_MAX_RELOCATIONS, MODULE_RELOCATION_STRIDE)
        doc = document()
        self.assertEqual(SOURCE.read_bytes(), render_assembly(doc).encode())
        self.assertEqual((MODULE_MAX_INSTRUCTIONS, MAX_CORE_NODES, MODULE_MAX_RELOCATIONS),
                         (8192, 262144, 12000))
        self.assertEqual(MODULE_RELOCATION_STRIDE, 24)
        self.assertLessEqual(len(doc['functions']), 128)
        self.assertLessEqual(sum(len(fn['blocks']) for fn in doc['functions']), 1536)
        self.assertLessEqual(sum(len(b['ops']) for fn in doc['functions'] for b in fn['blocks']), 8192)
        for fn in doc['functions']:
            self.assertLessEqual(len(fn['blocks']), 256)
            self.assertLessEqual(len({p['name'] for b in fn['blocks']
                for p in [*b['params'], *(v for op in b['ops'] for v in op['out'])]}), 2048)
            for block in fn['blocks']:
                self.assertLessEqual(len(block['params']), 16)

    def test_full_typed_packet_matches_independent_u64_frame(self):
        source = library_source()
        request = [{'alias': 'use', 'module': 'other', 'symbol': 'plus',
                    'params': ['u64', 'usize', 'u32', 'u8', 'bool', 'u16'], 'returns': ['u32']}]
        actual = module_packet('lib', request, [{'local': 'body', 'symbol': 'plus'}], source)
        expected = independent_packet(b'lib', source,
            [(b'use', b'other', b'plus', [1, 2, 3, 4, 5, 10], 3)], [(b'body', b'plus')])
        self.assertEqual(actual, expected)
        for params in ([True], ['readbuf'], ['i64'], ['unit'], ['u32'] * 17):
            bad = copy.deepcopy(request); bad[0]['params'] = params
            with self.subTest(params=params), self.assertRaises(ValueError):
                module_packet('lib', bad, [], source)
        with self.assertRaises(ValueError):
            module_packet('lib', [], [], b'x' * (LIMIT + 1))

    def test_independent_Core_VM_emits_an_actual_single_body_object(self):
        raw = independent_packet(b'sample', constant_source())
        status, output = reference(self.checked, raw)
        self.assertTrue(64 < status < 4096)
        self.assertEqual(output[status:], b'\xa5' * (4096 - status))
        sections, symbols, relocations = object_tables(output[:status])
        self.assertEqual(relocations, [])
        self.assertEqual([s['name'] for s in symbols[2:]],
            [b'.hia_slots_v1_effect0.m0006samplef0005entryp00r03', b'entry'])
        self.assertTrue(all(s['section'] == 1 for s in symbols[2:]))
        self.assertEqual([s['other'] for s in symbols[2:]], [2, 0])
        self.assertGreater(sections[1][5], 0)

    def test_Core_VM_full_width_and_late_declaration_refusals_leave_output(self):
        source = library_source()
        good = independent_packet(b'lib', source,
                                  [(b'use', b'other', b'plus', [3], 3)],
                                  [(b'body', b'plus')])
        import_at = 64 + len(b'lib')
        cases = []
        for at, value in ((8, 1 << 32 | 1), (16, (1 << 64) - 1),
                          (24, 1 << 32), (48, 1), (import_at + 32, 1 << 32 | 3),
                          (import_at + 48, 1)):
            changed = bytearray(good); struct.pack_into('<Q', changed, at, value)
            cases.append(bytes(changed))
        for payload in cases:
            with self.subTest(input_sha256=sha256(payload).hexdigest()):
                self.assertEqual(reference(self.checked, payload, 257),
                                 (INVALID, b'\xa5' * 257))
        self.assertEqual(reference(self.checked, good, 31), (NO_SPACE, b'\xa5' * 31))

    def test_ambient_selector_presence_refuses_before_selection_even_when_empty(self):
        for value in ('', '/not-a-selection'):
            with tempfile.TemporaryDirectory(prefix='hia-module-source-') as d:
                output = Path(d) / 'uncreated'
                with patch.dict(os.environ, {'HEPTA_HIA_JSON_DECODE_MANIFEST': value}), \
                        patch('hepta.hia_scalar_modules.ModuleImageSelection',
                              side_effect=AssertionError('selection reached')):
                    with self.assertRaisesRegex(ValueError, 'ambient native helper'):
                        build_scalar_workspace(None, output, entry='entry',
                            graph_manifest=None, graph_manifest_sha256=None,
                            object_manifest=None, object_manifest_sha256=None,
                            linker_manifest=None, linker_manifest_sha256=None)
                self.assertFalse(output.exists())

        # Local builders return Path objects; the public selection API still
        # requires explicit text. Refusal must precede any file read or load.
        from hepta.hia_native_helpers import _path
        manifest = ROOT / 'native-path-contract-only' / 'manifest.json'
        self.assertEqual(_path(manifest.as_posix()), manifest)

        class UncoerciblePath:
            def __str__(self):
                raise AssertionError('manifest input was string-coerced')
            def __fspath__(self):
                raise AssertionError('manifest input was path-coerced')

        text_error = 'explicit text without control characters'
        location_error = 'absolute or relative to its pinned manifest'
        cases = (
            ('Path', manifest, text_error),
            ('bytes', manifest.as_posix().encode(), text_error),
            ('non-text', UncoerciblePath(), text_error),
            ('empty', '', text_error),
            ('NUL', manifest.as_posix() + '\0', text_error),
            ('newline', manifest.as_posix() + '\n', text_error),
            ('relative', 'manifest.json', location_error),
            ('parent', manifest.parent.as_posix() + '/../manifest.json', location_error),
        )
        with patch('hepta.hia_scalar_module_object_native._read',
                   side_effect=AssertionError('invalid path reached file read')) as read, \
                patch('hepta.hia_scalar_module_object_native._installed_json_image',
                      side_effect=AssertionError('invalid path reached image load')) as load:
            for role in ('graph', 'object', 'linker'):
                for label, value, message in cases:
                    with self.subTest(role=role, path=label), \
                            self.assertRaisesRegex(ValueError, message):
                        ModuleImageSelection(role, value, '0' * 64)
            read.assert_not_called()
            load.assert_not_called()

    def test_partial_module_renderer_does_not_gain_a_fake_verified_body(self):
        from hepta.hia_agent_assembly import _render_assembly_document
        from hepta.hia_program import HIAProgramRejected
        doc = project()['modules'][0]['core']
        source = _render_assembly_document(doc)
        self.assertIn('"use"', source)
        self.assertNotIn('fn use(', source)
        with self.assertRaises(HIAProgramRejected):
            assemble_program(source)


class ScalarModuleNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold_name = os.environ.get('HEPTA_HIA_SCALAR_MODULES_COLD_REPORT')
        evidence_name = os.environ.get('HEPTA_HIA_SCALAR_MODULES_FIXTURE_EVIDENCE')
        if not cold_name or not evidence_name:
            raise RuntimeError('matching cold report and fresh evidence directory are required')
        cls.folder = Path(evidence_name).absolute()
        if cls.folder.exists() or cls.folder.is_symlink() or cls.folder.parent.resolve() != cls.folder.parent:
            raise RuntimeError('a fresh ordinary module fixture directory is required')
        cls.folder.mkdir(mode=0o700)
        cls.cold = Path(cold_name).absolute()
        raw = cls.cold.read_bytes()
        qualification = json.loads(raw)
        nested = json.loads(Path(qualification['nested_report']).read_bytes())
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        from tools.build_hia_json_preflight import build, admit_cold_build
        cls.source_map = admit_cold_build(cls.compiler.read_bytes(), raw)
        cls.cold_raw = raw
        cls.manifests = {}
        for role, candidate in (('graph', 'core-module-graph'),
                                ('object', 'scalar-module-object'), ('linker', 'elf-linker')):
            path = build(cls.folder / ('build-' + role), cls.compiler, cls.cold, candidate=candidate)
            cls.manifests[role] = (path, sha256(path.read_bytes()).hexdigest())
        cls.options = {}
        for role, (path, digest) in cls.manifests.items():
            cls.options[role + '_manifest'] = path.as_posix()
            cls.options[role + '_manifest_sha256'] = digest
        cls.selected = {role: ModuleImageSelection(role, path.as_posix(), digest)
                        for role, (path, digest) in cls.manifests.items()}
        for selected in cls.selected.values():
            assert isinstance(selected.native._entry, ctypes._CFuncPtr)
        identities = {role: dict(value.identity) for role, value in cls.selected.items()}
        assert len({value['compiler_sha256'] for value in identities.values()}) == 1
        write_json(cls.folder / 'selection.json', {
            'schema': 'hepta.audit.typed-scalar-module-native-selection.v1',
            'mode': 'MATCHING_SOURCE_COLD', 'cold_report_sha256': sha256(raw).hexdigest(),
            'compiler_sha256': sha256(cls.compiler.read_bytes()).hexdigest(),
            'three_native_images': identities, 'source_manifest': cls.source_map})
        cls.checked = assemble_program(SOURCE.read_bytes())

    @classmethod
    def tearDownClass(cls):
        from tools.build_hia_json_preflight import current_sources
        assert cls.cold.read_bytes() == cls.cold_raw
        assert current_sources() == cls.source_map
        for selected in cls.selected.values():
            selected.check()
        # Complete success/failure fixtures stay in the caller-selected evidence
        # directory; the outer owned gate retains process lifetime and source maps.

    def observe_entries(self):
        counts = {'graph': 0, 'module_object': 0, 'linker': 0}
        original_graph = NativeCoreModuleGraph.run
        original_object = NativeScalarModuleObject.emit_module
        original_link = NativeModuleElfLinker.link
        def graph(instance, *args, **kwargs):
            counts['graph'] += 1
            return original_graph(instance, *args, **kwargs)
        def module(instance, *args, **kwargs):
            counts['module_object'] += 1
            return original_object(instance, *args, **kwargs)
        def linker(instance, *args, **kwargs):
            counts['linker'] += 1
            return original_link(instance, *args, **kwargs)
        stack = ExitStack()
        stack.enter_context(patch.object(NativeCoreModuleGraph, 'run', graph))
        stack.enter_context(patch.object(NativeScalarModuleObject, 'emit_module', module))
        stack.enter_context(patch.object(NativeModuleElfLinker, 'link', linker))
        return stack, counts

    def build_case(self, label, value):
        destination = self.folder / label
        original_import = builtins.__import__
        forbidden = {'hepta.modules', 'hepta.packages', 'hepta.pipeline', 'hepta.parser',
                     'hepta.semantics', 'hepta.hia_machine_x64', 'tools.compile_hia_core_json'}
        def guarded(name, *args, **kwargs):
            if name in forbidden:
                raise AssertionError('retained hosted resolver/emitter reached: ' + name)
            return original_import(name, *args, **kwargs)
        stack, counts = self.observe_entries()
        with stack, patch.object(builtins, '__import__', guarded):
            executable = build_scalar_workspace(value, destination, entry='entry', **self.options)
        record = json.loads((destination / 'build.json').read_bytes())
        self.assertEqual(counts, {'graph': 1, 'module_object': len(record['modules']), 'linker': 1})
        self.assertEqual(record['native_entries'], counts)
        self.assertFalse(record['fake_import_bodies'])
        self.assertFalse(record['host_instruction_or_relocation_emission'])
        self.assertFalse(record['target_executed'])
        self.assertFalse(record['general_module_ABI'])
        self.assertEqual(record['source_manifest'], self.source_map)
        write_json(destination / 'actual-entry-counts.json', counts)
        checked = assemble_program(render_assembly(json.loads((destination / 'linked-core.json').read_bytes())))
        expected = execute_program(checked, 'entry', [])
        self.assertEqual(expected['status'], 'returned')
        self.assertEqual(expected['resources']['live_owners'], 0)
        self.assertEqual(expected['resources']['live_local_loans'], 0)
        self.run_elf(executable, expected['values'][0] & 255, destination)
        write_json(destination / 'independent-Core-result.json', expected)
        return destination, record

    def run_elf(self, executable, expected, directory):
        from tools.hia_selfhost_process_owner import run_owned
        raw = executable.read_bytes()
        self.assertEqual(struct.unpack_from('<HH', raw, 16), (2, 62))
        self.assertEqual(struct.unpack_from('<H', raw, 56)[0], 3)
        headers = [struct.unpack_from('<IIQQQQQQ', raw, 64 + i * 56) for i in range(3)]
        self.assertEqual([row[0] for row in headers], [1, 1, 0x6474e551])
        self.assertTrue(all(row[1] & 3 != 3 for row in headers))
        executable.chmod(0o700)
        observed = run_owned([str(executable)], cwd=str(directory),
            env={'PATH': '/usr/bin:/bin', 'HOME': str(directory), 'LANG': 'C.UTF-8',
                 'LC_ALL': 'C.UTF-8', 'TZ': 'UTC'},
            stdout_path=directory / 'execution.stdout.raw',
            stderr_path=directory / 'execution.stderr.raw',
            receipt_path=directory / 'execution.owner.json', qualification_seconds=2)
        self.assertEqual(observed['returncode'], expected)
        self.assertTrue(observed['cleanup']['complete'])
        self.assertEqual((directory / 'execution.stdout.raw').read_bytes(), b'')
        self.assertEqual((directory / 'execution.stderr.raw').read_bytes(), b'')
        self.assertEqual(executable.read_bytes(), raw)

    def run_full_u64(self, directory):
        from tools.hia_selfhost_process_owner import run_owned
        record = json.loads((directory / 'build.json').read_bytes())
        reference_result = json.loads((directory / 'independent-Core-result.json').read_bytes())
        expected = reference_result['values'][0]
        self.assertTrue(0 <= expected < 1 << 64)
        image, caller = directory / 'linked.elf', directory / 'module-0.o'
        child = directory / 'full-u64-observer.py'
        child.write_text(FULL_WIDTH_OBSERVER)
        loader_sha = self.source_map['hepta/hia_json_preflight_native.py']
        command = [sys.executable, '-I', '-B', str(child), str(ROOT), str(image),
                   str(caller), record['executable_sha256'],
                   sha256(caller.read_bytes()).hexdigest(), loader_sha, str(expected)]
        owned = run_owned(command, cwd=directory, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
            stdout_path=directory / 'full-u64.stdout.raw',
            stderr_path=directory / 'full-u64.stderr.raw',
            receipt_path=directory / 'full-u64.owner.json', qualification_seconds=2)
        self.assertEqual(owned['status'], 'OWNED_PROCESS_COMPLETED')
        self.assertEqual(owned['returncode'], 0)
        self.assertTrue(owned['exit_observed_before_deadline'])
        self.assertFalse(owned['timed_out'])
        self.assertTrue(owned['cleanup']['complete'])
        self.assertTrue(owned['cleanup']['observed_echild'])
        self.assertEqual((directory / 'full-u64.stderr.raw').read_bytes(), b'')
        observed = json.loads((directory / 'full-u64.stdout.raw').read_bytes())
        self.assertEqual(observed['actual_result_u64'], expected)
        self.assertEqual(observed['expected_result_u64'], expected)
        self.assertEqual(observed['native_calls'], 1)
        self.assertEqual(observed['image_sha256'], record['executable_sha256'])
        self.assertEqual(observed['caller_object_sha256'], sha256(caller.read_bytes()).hexdigest())
        self.assertEqual(observed['trusted_loader_sha256'], loader_sha)
        self.assertTrue(observed['mapping_before_after_identical'])
        write_json(directory / 'full-u64-accepted.json', observed)

    def raw_call(self, payload, *, capacity=4096, workspace=LIMIT, label):
        path = self.folder / ('raw-' + label)
        path.mkdir()
        source = ctypes.create_string_buffer(payload, len(payload))
        output = ctypes.create_string_buffer(b'\xa5' * capacity, capacity)
        scratch = ctypes.create_string_buffer(workspace)
        code = self.selected['object'].native
        self.assertIsInstance(code._entry, ctypes._CFuncPtr)
        status = code._entry(source, len(payload), output, capacity, scratch, workspace)
        (path / 'input.bin').write_bytes(payload)
        (path / 'output.bin').write_bytes(output.raw)
        write_json(path / 'result.json', {
            'status_u64': status, 'capacity': capacity, 'workspace': workspace,
            'source_unchanged': source.raw == payload,
            'input_sha256': sha256(payload).hexdigest(),
            'output_sha256': sha256(output.raw).hexdigest()})
        self.assertEqual(source.raw, payload)
        return status, output.raw

    def test_real_HIA_caller_callee_symbols_relocations_and_execution(self):
        path, record = self.build_case('actual-two-modules', project())
        self.assertEqual(len(record['modules']), 2)
        caller = (path / 'module-0.o').read_bytes()
        callee = (path / 'module-1.o').read_bytes()
        _, caller_symbols, relocations = object_tables(caller)
        _, callee_symbols, _ = object_tables(callee)
        imports = [s for s in caller_symbols if s['section'] == 0 and s['binding']]
        name = b'.hia_slots_v1_effect0.m0003libf0004plusp0103r03'
        self.assertEqual([s['name'] for s in imports], [name])
        self.assertTrue(all(s['value'] == s['size'] == 0 for s in imports))
        self.assertEqual([s['name'] for s in callee_symbols[2:]], [name])
        self.assertEqual(len(relocations), 1)
        _, info, addend = relocations[0]
        self.assertEqual((info & 0xffffffff, addend), (4, -4))
        self.assertEqual(caller_symbols[info >> 32]['name'], name)
        self.assertIn(b'"f2"', (path / 'module-0.hepta').read_bytes())
        self.assertNotIn(b'fn f2(', (path / 'module-0.hepta').read_bytes())
        self.assertIn(b'fn f2(', (path / 'module-1.hepta').read_bytes())

        for label, initial, delta in (
                ('full-u64-high', 0xfedcba9876543210, 0x0102030405060708),
                ('full-u64-wrap', 0xfffffffffffffff0, 0x1000000000000021)):
            full_path, _ = self.build_case(label, project(delta, typ='u64', initial=initial))
            self.run_full_u64(full_path)
        sixteen, arguments, weights = project_sixteen_u64()
        sixteen_path, _ = self.build_case('full-u64-sixteen-slots', sixteen)
        self.run_full_u64(sixteen_path)
        observed = json.loads((sixteen_path / 'full-u64-accepted.json').read_bytes())
        expected_weighted = sum(value * weight for value, weight in zip(arguments, weights)) & ((1 << 64) - 1)
        self.assertEqual(observed['actual_result_u64'], expected_weighted)
        self.assertEqual(len(set(arguments)), 16)
        self.assertNotEqual(expected_weighted,
            sum(value * weight for value, weight in zip(arguments[::-1], weights)) & ((1 << 64) - 1))
        write_json(sixteen_path / 'sixteen-slot-ABI.json', {
            'arguments_u64': arguments, 'ordered_weights_u64': weights,
            'actual_result_u64': observed['actual_result_u64'],
            'independent_weighted_result_u64': expected_weighted,
            'real_cross_module_argument_count': 16,
            'slot_stride_bytes': 16, 'order_sensitive': True,
            'observed_full_u64_not_exit_status': True})

    def test_changed_callee_and_HIA_owned_exact_type_ABI_matching(self):
        before, _ = self.build_case('changed-before', project(7))
        after, _ = self.build_case('changed-after', project(8))
        caller = (before / 'module-0.o').read_bytes()
        self.assertEqual(caller, (after / 'module-0.o').read_bytes())
        self.assertNotEqual((before / 'module-1.o').read_bytes(), (after / 'module-1.o').read_bytes())
        producer, linker = self.selected['object'].native, self.selected['linker'].native
        alternate = module_packet('lib', [], [{'local': 'body', 'symbol': 'plus'}],
                                  library_source('u64'))
        incompatible = producer.emit_module(alternate)
        folder = self.folder / 'different-type'
        folder.mkdir()
        (folder / 'actual-module.packet.bin').write_bytes(alternate)
        (folder / 'actual-module.o').write_bytes(incompatible)
        _, symbols, _ = object_tables(incompatible)
        self.assertIn(b'.hia_slots_v1_effect0.m0003libf0004plusp0101r01',
                      [s['name'] for s in symbols])
        with self.assertRaisesRegex(ValueError, 'symbols or relocations'):
            linker.link((caller, incompatible), b'entry')
        # This altered metadata object is only a refusal control, never a
        # producer-verified module or an executed target.
        callee = (before / 'module-1.o').read_bytes()
        bad_abi = callee.replace(b'.hia_slots_v1_effect0.', b'.hia_slots_v2_effect0.')
        self.assertNotEqual(callee, bad_abi)
        (folder / 'negative-only-ABI-marker.o').write_bytes(bad_abi)
        with self.assertRaisesRegex(ValueError, 'symbols or relocations'):
            linker.link((caller, bad_abi), b'entry')
        with self.assertRaisesRegex(ValueError, 'symbols or relocations'):
            linker.link((caller,), b'entry')


    def test_full_byte_VM_correspondence_and_original_per_object_capacity(self):
        # Real modules exceed the whole-image function cap without increasing
        # any per-object bound. Every added declaration has its own real body.
        from tests.test_hia_program import b, c, f, ret
        aggregate = project()
        for index in range(126):
            aggregate['modules'][1]['core']['functions'].append(
                f('unused' + str(index), [], ['u32'], [], [
                    b('b0', [], [c('value', 'u32', index)], ret('value'))]))
        self.assertEqual([len(m['core']['functions']) for m in aggregate['modules']], [2, 127])
        self.assertEqual(sum(len(m['core']['functions']) for m in aggregate['modules']), 129)
        self.assertTrue(all(len(m['core']['functions']) + len(m['imports']) <= 128
                            for m in aggregate['modules']))
        aggregate_path, aggregate_record = self.build_case('aggregate-129-real-functions', aggregate)
        linked = json.loads((aggregate_path / 'linked-core.json').read_bytes())
        self.assertEqual(len(linked['functions']), 129)
        self.assertEqual(len(aggregate_record['modules']), 2)
        counts = [(aggregate_path / ('module-' + str(index) + '.hepta')).read_bytes().count(b'\nfn ')
                  for index in range(2)]
        self.assertEqual(counts, [2, 127])
        self.assertEqual(json.loads((aggregate_path / 'independent-Core-result.json').read_bytes())['values'], [37])
        write_json(aggregate_path / 'aggregate-capacity.json', {
            'actual_functions': 129, 'functions_per_module': counts,
            'function_records_including_imports': [3, 127], 'per_object_limit': 128,
            'real_inter_module_call_and_execution': True,
            'single_compiler_capacity_unchanged': True, 'general_module_ABI': False})
        wire = independent_packet(b'sample', constant_source())
        expected = reference(self.checked, wire)
        self.assertEqual(self.raw_call(wire, label='Core-comparison'), expected)
        for n, accepted in ((128, True), (129, False)):
            packet = independent_packet(b'sample', constant_source(count=n))
            status, output = self.raw_call(packet, capacity=LIMIT, label='functions-' + str(n))
            if accepted:
                self.assertTrue(64 < status < LIMIT)
                object_tables(output[:status])
                self.assertEqual(output[status:], b'\xa5' * (LIMIT - status))
            else:
                self.assertEqual((status, output), (INVALID, b'\xa5' * LIMIT))
        for n, accepted in ((2048, True), (2049, False)):
            source = ('hia-asm.v1 hepta.hia.program.v8 sample\nexports(entry)\n'
                      'fn entry() -> (u32) effects() entry(b0)\nblock b0()\n'
                      + ''.join(f'  v{i}:u32 = const() {{"value":{i}}}\n' for i in range(n))
                      + f'  ret(v{n-1})\nend\n').encode()
            packet = independent_packet(b'sample', source)
            status, output = self.raw_call(packet, capacity=LIMIT, label='SSA-' + str(n))
            if accepted:
                self.assertTrue(64 < status < LIMIT)
                self.assertEqual(output[status:], b'\xa5' * (LIMIT - status))
            else:
                self.assertEqual((status, output), (INVALID, b'\xa5' * LIMIT))
        for count, accepted in ((16, True), (17, False)):
            packet = independent_packet(b'lib', library_source(count=count),
                                        exports=[(b'body', b'plus')])
            status, output = self.raw_call(packet, capacity=16384, label='params-' + str(count))
            if accepted:
                self.assertTrue(64 < status < 16384)
            else:
                self.assertEqual((status, output), (INVALID, b'\xa5' * 16384))

    def test_native_full_width_late_type_unsupported_and_no_output_refusals(self):
        source = library_source()
        good = independent_packet(b'lib', source,
            [(b'use', b'other', b'plus', [3], 3)], [(b'body', b'plus')])
        start = 64 + len(b'lib')
        cases = [('truncated', good[:-1]), ('trailing', good + b'\0')]
        for field, offset, value in (
            ('magic', 0, MAGIC ^ (1 << 63)), ('version', 8, (1 << 32) | 1),
            ('name', 16, (1 << 64) - 1), ('imports', 24, 1 << 32),
            ('exports', 32, 1 << 32), ('source-length', 40, (1 << 64) - 1),
            ('reserved', 48, 1), ('param-count', start + 24, (1 << 32) | 1),
            ('return-type', start + 32, (1 << 32) | 3),
            ('param-type', start + 40, (1 << 32) | 3),
            ('unused-param', start + 48, 1)):
            bad = bytearray(good); struct.pack_into('<Q', bad, offset, value)
            cases.append((field, bytes(bad)))
        for label, data in cases:
            with self.subTest(case=label):
                self.assertEqual(self.raw_call(data, capacity=257, label='reject-' + label),
                                 (INVALID, b'\xa5' * 257))
        self.assertEqual(self.raw_call(good, capacity=31, label='no-output-space'),
                         (NO_SPACE, b'\xa5' * 31))
        self.assertEqual(self.raw_call(good, capacity=257, workspace=LIMIT-1, label='no-workspace'),
                         (NO_SPACE, b'\xa5' * 257))
        recursive = (b'hia-asm.v1 hepta.hia.program.v8 sample\nexports(entry)\n'
            b'fn entry() -> (u32) effects() entry(b0)\nblock b0()\n'
            b'  answer:u32 = call() {"function":"entry"}\n  ret(answer)\nend\n')
        effects = constant_source().replace(b'effects()', b'effects(read)')
        signed = constant_source().replace(b'u32', b'i32')
        multiply_results = constant_source().replace(b'-> (u32)', b'-> (u32,u32)')
        for label, text in (('self-recursion', recursive), ('effect', effects),
                            ('signed', signed), ('multi-result', multiply_results)):
            packet = independent_packet(b'sample', text)
            self.assertEqual(self.raw_call(packet, label=label), (INVALID, b'\xa5' * 4096))
        caller = (b'hia-asm.v1 hepta.hia.program.v8 app\nexports(entry)\n'
            b'fn entry() -> (u32) effects() entry(b0)\nblock b0()\n'
            b'  answer:u32 = call() {"function":"use"}\n  ret(answer)\nend\n')
        packet = independent_packet(b'app', caller,
                                    [(b'use', b'lib', b'plus', [], 1)])
        self.assertEqual(self.raw_call(packet, label='real-call-return-type'),
                         (INVALID, b'\xa5' * 4096))

    def clone_selection(self, role, label, mutate=None):
        root = self.folder / label; root.mkdir()
        old_path, _ = self.manifests[role]
        value = json.loads(old_path.read_bytes())
        image = old_path.parent / value['image_path']
        (root / 'image.bin').write_bytes(image.read_bytes())
        value['image_path'] = 'image.bin'
        if mutate is not None:
            mutate(value)
        manifest = root / 'manifest.json'
        write_json(manifest, value)
        return manifest, sha256(manifest.read_bytes()).hexdigest()

    def test_real_selection_pins_pairing_before_entries_and_warm_custody(self):
        wrong = dict(self.options)
        wrong['object_manifest_sha256'] = '0' * 64
        stack, counts = self.observe_entries()
        with stack, self.assertRaisesRegex(ValueError, 'manifest identity'):
            build_scalar_workspace(project(), self.folder/'bad-pin', entry='entry', **wrong)
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        path, digest = self.clone_selection('object', 'compiler-mismatch',
                                           lambda value: value.update(compiler_sha256='0' * 64))
        wrong = dict(self.options)
        wrong.update(object_manifest=path.as_posix(), object_manifest_sha256=digest)
        stack, counts = self.observe_entries()
        with stack, self.assertRaisesRegex(ValueError, 'same compiler'):
            build_scalar_workspace(project(), self.folder/'bad-compiler', entry='entry', **wrong)
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        for role in ('graph', 'object', 'linker'):
            path, digest = self.clone_selection(role, 'warm-drift-' + role)
            selected = ModuleImageSelection(role, path.as_posix(), digest)
            self.assertIsInstance(selected.native._entry, ctypes._CFuncPtr)
            image = path.parent / 'image.bin'
            data = image.read_bytes()
            image.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
            with self.assertRaisesRegex(ValueError, 'changed'):
                selected.check()
        self.assertFalse((self.folder/'bad-pin').exists())
        self.assertFalse((self.folder/'bad-compiler').exists())

    def test_source_tree_CLI_original_graph_refusals_and_new_path_only(self):
        original = project()
        refused = []
        private = copy.deepcopy(original); private['modules'][1]['exports'] = []
        refused.append(('private', private))
        missing = copy.deepcopy(original); missing['modules'][0]['imports'][0]['symbol'] = 'absent'
        refused.append(('unknown', missing))
        cyclic = copy.deepcopy(original)
        cyclic['modules'][1]['imports'].append({'alias': 'back', 'module': 'app', 'symbol': 'entry'})
        refused.append(('module-cycle', cyclic))
        for label, value in refused:
            path = self.folder / ('graph-reject-' + label)
            stack, counts = self.observe_entries()
            with stack, self.assertRaises(ValueError):
                build_scalar_workspace(value, path, entry='entry', **self.options)
            self.assertEqual(counts, {'graph': 1, 'module_object': 0, 'linker': 0})
            self.assertFalse(path.exists())
        real_parent = self.folder / 'real-parent'; real_parent.mkdir()
        alias = self.folder / 'symlink-parent'; alias.symlink_to(real_parent, target_is_directory=True)
        stack, counts = self.observe_entries()
        with stack, self.assertRaisesRegex(ValueError, 'non-symlink'):
            build_scalar_workspace(original, alias/'uncreated', entry='entry', **self.options)
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        self.assertEqual(list(real_parent.iterdir()), [])
        raw = (json.dumps(original, sort_keys=True, separators=(',', ':')) + '\n').encode()
        (self.folder/'CLI-input.json').write_bytes(raw)
        output = self.folder/'CLI-output'
        command = [sys.executable, '-I', '-S', '-B', '-c',
            'import runpy,sys;sys.path.insert(0,sys.argv.pop(1));'
            'runpy.run_module("tools.compile_hia_scalar_modules",run_name="__main__")',
            str(ROOT), '--source', str(self.folder/'CLI-input.json'), '--output', str(output),
            '--entry', 'entry']
        for role, (path, digest) in self.manifests.items():
            command += ['--'+role+'-manifest', str(path), '--'+role+'-manifest-sha256', digest]
        stdout = stderr = b''
        try:
            result = subprocess.run(command, cwd=self.folder, env=dict(os.environ),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20, check=False)
            stdout, stderr = result.stdout, result.stderr
        except subprocess.TimeoutExpired as error:
            stdout = error.output if error.output is not None else b''
            stderr = error.stderr if error.stderr is not None else b''
            raise
        finally:
            (self.folder/'CLI.stdout.raw').write_bytes(stdout)
            (self.folder/'CLI.stderr.raw').write_bytes(stderr)
        self.assertEqual(result.returncode, 0, stderr.decode(errors='replace'))
        self.assertEqual(stdout, (str(output/'linked.elf')+'\n').encode())
        record = json.loads((output/'build.json').read_bytes())
        self.assertEqual(record['workspace_sha256'], sha256(raw).hexdigest())
        self.assertEqual(record['native_entries'], {'graph':1, 'module_object':2, 'linker':1})
        self.assertFalse(record['default_MCP_or_compiler_activated'])
        self.run_elf(output/'linked.elf', 37, output)
