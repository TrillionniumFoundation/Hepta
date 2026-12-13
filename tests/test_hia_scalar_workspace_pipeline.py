"""Actual installed-product path for finite typed HIA modules; component evidence only."""
from __future__ import annotations
import copy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_scalar_workspace_pipeline import MAGIC, ROLES, SOURCES, BUNDLE_LIMIT, template
ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / 'examples/hia_bootstrap'
WORKSPACE_SCHEMA = 'hepta.hia.core-workspace.v1'
LIMIT = 1 << 20
INVALID, NO_SPACE = 0xffffffff, 0xfffffffe


COMPONENT_OBSERVER = r'''
import ctypes,hashlib,json,resource,struct,sys
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(10,10))
resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20))
root,folder=map(Path,sys.argv[1:3])
request=json.loads((folder/'request.json').read_bytes())
sys.path.insert(0,str(root))
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_scalar_workspace_projector import CONFIG,STATE_BYTES
from tools.generate_hia_core_workspace_json_cli import WORKSPACE_BYTES
def call(role,payload,capacity,scratch,entry=None,initial=None):
    record=request['images'][role]
    image=(folder/record['path']).read_bytes()
    if hashlib.sha256(image).hexdigest()!=record['sha256']:raise ValueError('image identity differs')
    native=NativeHiaJsonImage(image,record['sha256'])
    source=ctypes.create_string_buffer(payload,max(1,len(payload)))
    output=ctypes.create_string_buffer(capacity+64)
    ctypes.memset(output,0xa5,capacity+64)
    if role=='installer':ctypes.memset(output,0,capacity)
    state=ctypes.create_string_buffer(scratch+64)
    ctypes.memset(ctypes.addressof(state)+scratch,0x5a,64)
    if initial is not None:
        if len(initial)!=scratch:raise ValueError('initial state extent differs')
        ctypes.memmove(state,initial,scratch)
    if entry is not None:
        encoded=struct.pack('<Q',len(entry))+entry
        ctypes.memmove(ctypes.addressof(state)+CONFIG,encoded,len(encoded))
    status=native._entry(source,len(payload),output,capacity,state,scratch)
    if source.raw[:len(payload)]!=payload:raise ValueError('input modified')
    if (ctypes.string_at(ctypes.addressof(output)+capacity,64)!=b'\xa5'*64
            or ctypes.string_at(ctypes.addressof(state)+scratch,64)!=b'\x5a'*64):
        raise ValueError('native image wrote beyond the exact supplied region')
    raw=ctypes.string_at(output,capacity)
    if initial is not None:(folder/'state.bin').write_bytes(ctypes.string_at(state,scratch))
    native._mapping.close()
    return status,raw
mode=request['mode'];payload=(folder/'input.bin').read_bytes()
if mode=='installer':
    status,raw=call(mode,bytes(128),128,4<<20,initial=payload)
    (folder/'output.bin').write_bytes(raw)
    print(json.dumps({'status':status,'input_unchanged':True,'both_canaries_unchanged':True}),flush=True)
elif mode in ('module','linker','packer'):
    status,raw=call(mode,payload,request['capacity'],request['workspace'])
    (folder/'output.bin').write_bytes(raw)
    print(json.dumps({'status':status,'input_unchanged':True,'both_canaries_unchanged':True}),flush=True)
else:
    entry=request['entry'].encode('ascii')
    n,linked=call('workspace',payload,16<<20,WORKSPACE_BYTES)
    if not 0<n<=8<<20:raise ValueError('native graph rejected trace workspace')
    (folder/'linked-core.json').write_bytes(linked[:n])
    n,raw=call('projector',payload,16<<20,STATE_BYTES,entry)
    if not 32<n<=8<<20:raise ValueError('native projector rejected trace workspace: '+str(n))
    raw=raw[:n];(folder/'projector.bin').write_bytes(raw)
    magic,count,entrylen,reserved=struct.unpack_from('<4Q',raw)
    if (magic!=int.from_bytes(b'HIATWS01','little') or not 1<=count<=64
            or entrylen!=len(entry) or reserved or raw[32:32+entrylen]!=entry):
        raise ValueError('actual projector frame differs')
    cursor=32+entrylen;objects=[]
    for index in range(count):
        length=struct.unpack_from('<Q',raw,cursor)[0];cursor+=8
        if not 64<=length<=1<<20 or cursor+length>len(raw):raise ValueError('actual module span differs')
        packet=raw[cursor:cursor+length];cursor+=length
        (folder/('module-'+str(index)+'.packet.bin')).write_bytes(packet)
        size,output=call('module',packet,1<<20,1<<20)
        if not 64<size<=1<<20 or output[size:]!=b'\xa5'*((1<<20)-size):
            raise ValueError('typed module rejected actual projector packet: '+str(size))
        obj=output[:size];objects.append(obj)
        (folder/('module-'+str(index)+'.o')).write_bytes(obj)
    if cursor!=len(raw):raise ValueError('projector trailing bytes')
    wire=struct.pack('<4Q',int.from_bytes(b'HIALNK01','little'),count,entrylen,0)+entry
    wire+=b''.join(struct.pack('<Q',len(obj))+obj for obj in objects)
    size,output=call('linker',wire,8<<20,16<<20)
    if not 64<size<=8<<20 or output[size:]!=b'\xa5'*((8<<20)-size):raise ValueError('actual linker result differs')
    (folder/'trace-linked.elf').write_bytes(output[:size])
    print(json.dumps({'modules':count,'input_unchanged':True,'all_canaries_unchanged':True,
        'linked_sha256':hashlib.sha256(output[:size]).hexdigest()}),flush=True)
'''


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


class ScalarWorkspaceSourceTests(unittest.TestCase):
    def test_actual_authored_images_preserve_original_typed_producer(self):
        from tools.generate_hia_scalar_module_object import document as module_document
        from tools.generate_hia_scalar_workspace_projector import document as projector_document
        from tools.generate_hia_scalar_workspace_pipeline import document as packer_document
        for path, author in ((SOURCES[2], projector_document), (SOURCES[3], module_document),
                             ('scalar_workspace_pipeline_packer.hepta', packer_document)):
            checked = author()
            self.assertEqual(render_assembly(checked).encode(), (SOURCE_ROOT / path).read_bytes())
            self.assertLessEqual(len(checked['functions']), 128)
            self.assertLessEqual(sum(len(fn['blocks']) for fn in checked['functions']), 1536)
            self.assertLessEqual(sum(len(block['ops']) for fn in checked['functions']
                                     for block in fn['blocks']), 8192)
        self.assertEqual(sha256((SOURCE_ROOT / SOURCES[3]).read_bytes()).hexdigest(),
                         'd614d4493f49be1d4c0723c7ae5c4a68ff26626ed85533e58995e7903e1e6d06')

    def test_actual_release_dag_closes_sources_without_changing_prior_36_stages(self):
        from tools.generate_hia_scalar_workspace_release import build_recipe, RECIPE, SOURCES as inputs
        from tools.hia_native_release_dependencies import read_recipe, registered_dags, release_dependencies, TABLE
        from tools.generate_hia_release_extension_catalog import generated_table
        raw = (ROOT / RECIPE).read_bytes()
        self.assertEqual(raw, build_recipe().binary())
        decoded = read_recipe(raw)
        self.assertEqual(decoded['publications'], ['hia-workspace-scalar-link'])
        self.assertEqual(set(decoded['sources']), set(inputs))
        self.assertTrue(all(Path(name).suffix in ('.hepta', '.S') for name in inputs))
        self.assertEqual(registered_dags(ROOT)[-1], 'scalar_workspace')
        generated, report = generated_table(ROOT)
        self.assertEqual(generated, (ROOT / TABLE).read_bytes())
        self.assertEqual((report['stages'], report['publications']), (37, 153))
        rows = generated.decode('ascii').splitlines()
        predecessor = '\n'.join(['stage\t36\t152',
            *(row for row in rows[1:] if int(row.split('\t')[1]) <= 36)]) + '\n'
        self.assertEqual(sha256(predecessor.encode('ascii')).hexdigest(),
                         '73210a3c17161befd2afdc05d14ae12593dbfa69deb563dc31bfd1da5a37bb6e')
        closure = release_dependencies(ROOT)
        self.assertEqual(closure['publication_count'], 153)
        self.assertIn(RECIPE, closure['required_sources'])
        self.assertTrue(set(inputs).issubset(closure['required_sources']))

    def test_installed_alias_binds_actual_product_sources_and_preserves_workspace_alias(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe, entry
        from tools.generate_hia_worker_install_workspace import (
            WORKSPACE_ALIASES, SCALAR_WORKSPACE_ALIASES, SCALAR_DESCRIPTOR,
            SCALAR_SOURCES, publish_scalar_workspace,
        )
        from tools.hia_worker_protocols import recipe_path
        self.assertEqual(WORKSPACE_ALIASES, (('hia-workspace-compile', 'hia-workspace-compile', 0o500),))
        self.assertEqual(SCALAR_WORKSPACE_ALIASES,
                         (('hia-workspace-scalar-link', 'hia-workspace-scalar-link', 0o500),))
        recipe = WorkerRecipe()
        publish_scalar_workspace(recipe)
        self.assertEqual(recipe.published, ['hia-workspace-scalar-link', SCALAR_DESCRIPTOR])
        self.assertEqual(set(recipe.source_views), set(SCALAR_SOURCES))
        aliases = [node for node in recipe.nodes if node[0] == 23]
        self.assertEqual(len(aliases), 1)
        self.assertEqual((aliases[0][2][1], aliases[0][3]),
                         (0o500, b'hia-workspace-scalar-link\0hia-workspace-scalar-link'))
        self.assertGreater(aliases[0][2][2], 0)
        self.assertIn(b'worker-package-pin.bin', [node[3] for node in recipe.nodes if node[0] == 11])
        for number in ('01', '02'):
            with self.assertRaises(ValueError):
                publish_scalar_workspace(WorkerRecipe(number))
        actual = WorkerRecipe(); entry(actual, None); actual.release_dead_views()
        self.assertEqual(actual.binary(), (ROOT / recipe_path('03', 'entry')).read_bytes())
        self.assertEqual(actual.published[-4:], ['hia-workspace-scalar-link', SCALAR_DESCRIPTOR,
                                               'hia-workspace-compile', 'workspace-toolchain.json'])

    def test_independent_alias_policy_preserves_custody_and_atomic_refusals(self):
        from tests.hia_worker_release_alias_controls import vm, word
        state = scalar_alias_fixture()
        status, output, after = vm('worker_release_alias', state)
        self.assertEqual((status, output), (1, bytes(128)))
        self.assertEqual(after[1600000:1600000 + 5 * 160], state[1600000:1600000 + 5 * 160])
        name = b'hia-workspace-scalar-link'
        logical = b'@mcp-file/' + name
        self.assertEqual(after[1820400:1820400 + len(name) + 1], name + b'\0')
        self.assertEqual(after[1821000:1821000 + len(logical)], logical)
        self.assertEqual((word(after, 1500072), word(after, 1500080)), (1821000, len(logical)))
        for label, rejected in scalar_alias_refusals():
            with self.subTest(label=label):
                self.assertEqual(vm('worker_release_alias', rejected), (0, bytes(128), bytes(rejected)))


def scalar_alias_fixture():
    from tests.hia_worker_release_alias_controls import HANDLE, PAYLOAD, RETAINED, fixture, put, registry
    state = fixture()
    payload = b'hia-workspace-scalar-link\0hia-workspace-scalar-link'
    state[PAYLOAD:PAYLOAD + len(payload)] = payload
    put(state, 1500080, len(payload)); put(state, 1500088, PAYLOAD + len(payload))
    put(state, HANDLE, 105); put(state, HANDLE + 16, 1945800)
    registry(state, (*RETAINED, ('hia-workspace-scalar-link', 105, 1945800)))
    return state


def scalar_alias_refusals():
    from tests.hia_worker_release_alias_controls import ARGS, HANDLE, DIGEST_HANDLE, RETAINED, put, registry
    for label, offset, value in (
        ('wrong-fd', HANDLE, 106), ('slice', HANDLE + 8, 1),
        ('partial-product', HANDLE + 16, 1945799), ('long-product', HANDLE + 16, 1945801),
        ('writable-mode', ARGS + 8, 0o700), ('missing-digest', ARGS + 16, 0),
        ('closed-digest', DIGEST_HANDLE, 0), ('short-digest', DIGEST_HANDLE + 16, 31),
        ('long-digest', DIGEST_HANDLE + 16, 33), ('registry-overflow', 1599904, 769),
        ('initial-overflow', 104, 257)):
        state = scalar_alias_fixture(); put(state, offset, value)
        yield label, state
    state = scalar_alias_fixture(); registry(state, RETAINED)
    yield 'missing-retained-product', state
    state = scalar_alias_fixture(); registry(state, (*RETAINED,
        ('hia-workspace-scalar-link', 105, 1945800),
        ('@mcp-file/hia-workspace-scalar-link', 106, 1945800)))
    yield 'duplicate', state


@unittest.skipUnless(os.environ.get('HEPTA_HIA_SCALAR_WORKSPACE_COMPILER'),
                     'explicit original cold B3 required for native component campaign')
class ScalarWorkspaceNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import compile_stage
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        cls.temporary = None
        selected = os.environ.get('HEPTA_HIA_SCALAR_WORKSPACE_EVIDENCE')
        if selected:
            cls.folder = Path(selected)
            cls.folder.mkdir(mode=0o700)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix='hia-scalar-workspace-')
            cls.folder = Path(cls.temporary.name)
        compiler = Path(os.environ['HEPTA_HIA_SCALAR_WORKSPACE_COMPILER'])
        compiler_raw = compiler.read_bytes()
        expected = os.environ['HEPTA_HIA_SCALAR_WORKSPACE_COMPILER_SHA256']
        if sha256(compiler_raw).hexdigest() != expected:
            raise AssertionError('explicit original B3 identity differs')
        cls.images = {}
        cls.source_pins = {}
        for role, filename in (*zip(ROLES, SOURCES),
                                ('packer', 'scalar_workspace_pipeline_packer.hepta')):
            source = (SOURCE_ROOT / filename).read_bytes()
            source_pin = sha256(source).hexdigest()
            label = role + '-' + source_pin[:16] + '-' + expected[:16]
            path = cls.folder / (label + '.image.bin')
            receipt = cls.folder / (label + '.receipt.json')
            if path.exists() and receipt.exists():
                record = json.loads(receipt.read_bytes())
                if (record['source_sha256'] != source_pin or record['artifact_sha256'] != expected
                        or record['produced_sha256'] != sha256(path.read_bytes()).hexdigest()):
                    raise AssertionError('retained component compilation receipt differs')
            else:
                path, record = compile_stage(cls.folder, label, compiler, source)
            cls.images[role] = path.read_bytes()
            cls.source_pins[str(Path('examples/hia_bootstrap') / filename)] = source_pin
            print('native component', role, len(cls.images[role]), flush=True)
        if compiler.read_bytes() != compiler_raw:
            raise AssertionError('compiler changed during component build')
        cls.compiler_sha256 = expected
        parts = [cls.images[role] for role in ROLES]
        frame = struct.pack('<8Q', MAGIC, 5, *map(len, parts), 0) + b''.join(parts)
        packer = NativeHiaJsonImage(cls.images['packer'], sha256(cls.images['packer']).hexdigest())
        size, packed = cls.call(packer, frame, BUNDLE_LIMIT, 0)
        prefix, holes = template()
        wanted = bytearray(prefix + b''.join(parts))
        struct.pack_into('<QQ', wanted, 96, len(wanted), len(wanted))
        offset = len(prefix)
        for role, part in zip(ROLES, parts):
            struct.pack_into('<i', wanted, holes[role], offset - holes[role] - 4)
            offset += len(part)
        if size != len(wanted) or packed != wanted:
            raise AssertionError('HIA packed product differs from exact five-image bytes')
        cls.executable = cls.folder / 'hia-workspace-scalar-link'
        cls.executable.write_bytes(packed)
        cls.executable.chmod(0o700)
        write_json(cls.folder / 'component-build.json', {
            'status': 'DEVELOPMENT_COMPONENT_NOT_CURRENT_SOURCE_QUALIFICATION',
            'compiler_sha256': expected, 'source_sha256': cls.source_pins,
            'image_sha256': {role: sha256(value).hexdigest() for role, value in cls.images.items()},
            'product_sha256': sha256(packed).hexdigest(),
            'current_aggregate_source_qualified': False,
            'whole_native_delivery_qualified': False,
            'ordinary_per_image_limits_unchanged': True})

    @classmethod
    def tearDownClass(cls):
        if cls.temporary is not None:
            cls.temporary.cleanup()

    @staticmethod
    def call(image, payload, capacity, workspace):
        source = ctypes.create_string_buffer(payload, max(1, len(payload)))
        output = ctypes.create_string_buffer(b'\xa5' * (capacity + 64), capacity + 64)
        state = ctypes.create_string_buffer(workspace + 64)
        ctypes.memset(ctypes.addressof(state) + workspace, 0x5a, 64)
        size = image._entry(source, len(payload), output, capacity, state, workspace)
        assert source.raw[:len(payload)] == payload
        assert output.raw[capacity:] == b'\xa5' * 64 and state.raw[workspace:] == b'\x5a' * 64
        return size, output.raw[:size] if size <= capacity else output.raw[:capacity]

    @staticmethod
    def native_limits():
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
        resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))

    def run_cli(self, workspace, *arguments):
        payload = workspace if type(workspace) is bytes else json.dumps(workspace, separators=(',', ':')).encode()
        return subprocess.run([str(self.executable), *(arguments or ('entry',))],
                              input=payload, capture_output=True, env={'PATH': ''},
                              timeout=20, preexec_fn=self.native_limits)

    def accepted(self, label, workspace, expected):
        result = self.run_cli(workspace)
        directory = self.folder / label
        directory.mkdir(exist_ok=True)
        write_json(directory / 'workspace.json', workspace)
        (directory / 'stdout.raw').write_bytes(result.stdout)
        (directory / 'stderr.raw').write_bytes(result.stderr)
        self.assertEqual((result.returncode, result.stderr), (0, b''), label)
        self.assertEqual(result.stdout[:4], b'\x7fELF')
        executable = directory / 'linked.elf'
        executable.write_bytes(result.stdout)
        executable.chmod(0o700)
        child = subprocess.run([str(executable)], capture_output=True, env={'PATH': ''},
                               timeout=20, preexec_fn=self.native_limits)
        self.assertEqual((child.returncode, child.stdout, child.stderr), (expected & 255, b'', b''))
        write_json(directory / 'native-result.json', {'expected_exit_code': expected & 255,
            'actual_exit_code': child.returncode, 'linked_sha256': sha256(result.stdout).hexdigest()})
        return directory, result.stdout

    def observed(self, label, mode, payload, *, entry='entry', capacity=4096, workspace=LIMIT):
        folder = self.folder / label
        folder.mkdir(exist_ok=True)
        images = {}
        roles = ('workspace', 'projector', 'module', 'linker') if mode == 'trace' else (mode,)
        for role in roles:
            name = role + '.image.bin'
            (folder / name).write_bytes(self.images[role])
            images[role] = {'path': name, 'sha256': sha256(self.images[role]).hexdigest()}
        (folder / 'input.bin').write_bytes(payload)
        write_json(folder / 'request.json', {'mode': mode, 'entry': entry, 'capacity': capacity,
                                           'workspace': workspace, 'images': images})
        child = folder / 'observer.py'
        child.write_text(COMPONENT_OBSERVER)
        result = subprocess.run([sys.executable, '-I', '-B', str(child), str(ROOT), str(folder)],
            capture_output=True, env={'PATH': ''}, timeout=20, preexec_fn=self.native_limits)
        (folder / 'observer.stdout.raw').write_bytes(result.stdout)
        (folder / 'observer.stderr.raw').write_bytes(result.stderr)
        self.assertEqual((result.returncode, result.stderr), (0, b''), label)
        return folder, json.loads(result.stdout)

    def traced(self, label, document, expected):
        folder, linked = self.accepted(label, document, expected)
        observed, report = self.observed(label + '-trace', 'trace',
            json.dumps(document, separators=(',', ':')).encode())
        self.assertEqual((observed / 'trace-linked.elf').read_bytes(), linked)
        core = json.loads((observed / 'linked-core.json').read_bytes())
        independent = execute_program(core, 'entry', [])
        self.assertEqual(independent['result'], expected)
        write_json(observed / 'independent-Core-result.json', independent)
        return observed, report

    def full_u64(self, label, document, expected):
        folder, _ = self.traced(label, document, expected)
        from tools.hia_selfhost_process_owner import run_owned
        child = folder / 'full-u64-observer.py'
        child.write_text(FULL_WIDTH_OBSERVER)
        image, caller = folder / 'trace-linked.elf', folder / 'module-0.o'
        loader_sha = sha256((ROOT / 'hepta/hia_json_preflight_native.py').read_bytes()).hexdigest()
        command = [sys.executable, '-I', '-B', str(child), str(ROOT), str(image), str(caller),
                   sha256(image.read_bytes()).hexdigest(), sha256(caller.read_bytes()).hexdigest(),
                   loader_sha, str(expected)]
        owned = run_owned(command, cwd=folder, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
            stdout_path=folder / 'full-u64.stdout.raw', stderr_path=folder / 'full-u64.stderr.raw',
            receipt_path=folder / 'full-u64.owner.json', qualification_seconds=2)
        self.assertEqual(owned['status'], 'OWNED_PROCESS_COMPLETED')
        self.assertEqual(owned['returncode'], 0)
        self.assertTrue(owned['exit_observed_before_deadline'])
        self.assertFalse(owned['timed_out'])
        self.assertTrue(owned['cleanup']['complete'])
        self.assertTrue(owned['cleanup']['observed_echild'])
        self.assertEqual((folder / 'full-u64.stderr.raw').read_bytes(), b'')
        report = json.loads((folder / 'full-u64.stdout.raw').read_bytes())
        self.assertEqual(report['actual_result_u64'], expected)
        self.assertEqual(report['native_calls'], 1)
        self.assertTrue(report['mapping_before_after_identical'])
        write_json(folder / 'full-u64-accepted.json', report)

    def test_exact_typed_symbols_relocations_callee_edit_and_full_u64(self):
        before, _ = self.traced('typed-original', project(), 37)
        after, _ = self.traced('typed-edited-callee', project(8), 38)
        caller = (before / 'module-0.o').read_bytes()
        callee = (before / 'module-1.o').read_bytes()
        self.assertEqual(caller, (after / 'module-0.o').read_bytes())
        self.assertNotEqual(callee, (after / 'module-1.o').read_bytes())
        _, caller_symbols, relocations = object_tables(caller)
        _, callee_symbols, _ = object_tables(callee)
        signature = b'.hia_slots_v1_effect0.m0003libf0004plusp0103r03'
        imported = [item for item in caller_symbols if item['section'] == 0 and item['binding']]
        self.assertEqual([item['name'] for item in imported], [signature])
        self.assertTrue(all(item['value'] == item['size'] == 0 for item in imported))
        self.assertEqual([item['name'] for item in callee_symbols[2:]], [signature])
        self.assertEqual(len(relocations), 1)
        _, info, addend = relocations[0]
        self.assertEqual((info & 0xffffffff, addend), (4, -4))
        self.assertEqual(caller_symbols[info >> 32]['name'], signature)
        for label, initial, delta in (
                ('full-u64-high', 0xfedcba9876543210, 0x0102030405060708),
                ('full-u64-wrap', 0xfffffffffffffff0, 0x1000000000000021)):
            self.full_u64(label, project(delta, typ='u64', initial=initial),
                          (initial + delta) & ((1 << 64) - 1))
        document, values, weights = project_sixteen_u64()
        self.full_u64('full-u64-sixteen-slots', document,
                      sum(value * weight for value, weight in zip(values, weights)) & ((1 << 64) - 1))

    def test_original_module_full_width_bounds_and_atomic_refusals(self):
        source = library_source()
        good = independent_packet(b'lib', source,
            [(b'use', b'other', b'plus', [3], 3)], [(b'body', b'plus')])
        start = 64 + len(b'lib')
        cases = [('truncated', good[:-1]), ('trailing', good + b'\0')]
        for field, offset, value in (
            ('magic', 0, int.from_bytes(b'HIAMODC1', 'little') ^ (1 << 63)),
            ('version', 8, (1 << 32) | 1), ('name', 16, (1 << 64) - 1),
            ('imports', 24, 1 << 32), ('exports', 32, 1 << 32),
            ('source-length', 40, (1 << 64) - 1), ('reserved', 48, 1),
            ('param-count', start + 24, (1 << 32) | 1),
            ('return-type', start + 32, (1 << 32) | 3),
            ('param-type', start + 40, (1 << 32) | 3), ('unused-param', start + 48, 1)):
            bad = bytearray(good); struct.pack_into('<Q', bad, offset, value)
            cases.append((field, bytes(bad)))
        for label, payload in cases:
            folder, report = self.observed('module-refusal-' + label, 'module', payload, capacity=257)
            self.assertEqual(report['status'], INVALID)
            self.assertEqual((folder / 'output.bin').read_bytes(), b'\xa5' * 257)
        for label, capacity, scratch in (('output-space', 31, LIMIT), ('workspace', 257, LIMIT - 1)):
            folder, report = self.observed('module-refusal-' + label, 'module', good,
                                           capacity=capacity, workspace=scratch)
            self.assertEqual(report['status'], NO_SPACE)
            self.assertEqual((folder / 'output.bin').read_bytes(), b'\xa5' * capacity)
        for count, accepted in ((128, True), (129, False)):
            packet = independent_packet(b'sample', constant_source(count=count))
            folder, report = self.observed('module-definitions-' + str(count), 'module', packet, capacity=LIMIT)
            raw = (folder / 'output.bin').read_bytes()
            if accepted:
                self.assertTrue(64 < report['status'] < LIMIT)
                object_tables(raw[:report['status']])
                self.assertEqual(raw[report['status']:], b'\xa5' * (LIMIT - report['status']))
            else:
                self.assertEqual((report['status'], raw), (INVALID, b'\xa5' * LIMIT))
        for count, accepted in ((16, True), (17, False)):
            packet = independent_packet(b'lib', library_source(count=count), exports=[(b'body', b'plus')])
            folder, report = self.observed('module-parameters-' + str(count), 'module', packet, capacity=16384)
            raw = (folder / 'output.bin').read_bytes()
            if accepted:
                self.assertTrue(64 < report['status'] < 16384)
                self.assertEqual(raw[report['status']:], b'\xa5' * (16384 - report['status']))
            else:
                self.assertEqual((report['status'], raw), (INVALID, b'\xa5' * 16384))
        for count, accepted in ((2048, True), (2049, False)):
            source = ('hia-asm.v1 hepta.hia.program.v8 sample\nexports(entry)\n'
                'fn entry() -> (u32) effects() entry(b0)\nblock b0()\n'
                + ''.join(f'  v{i}:u32 = const() {{"value":{i}}}\n' for i in range(count))
                + f'  ret(v{count-1})\nend\n').encode()
            packet = independent_packet(b'sample', source)
            folder, report = self.observed('module-SSA-' + str(count), 'module', packet, capacity=LIMIT)
            raw = (folder / 'output.bin').read_bytes()
            if accepted:
                self.assertTrue(64 < report['status'] < LIMIT)
                self.assertEqual(raw[report['status']:], b'\xa5' * (LIMIT - report['status']))
            else:
                self.assertEqual((report['status'], raw), (INVALID, b'\xa5' * LIMIT))
        recursion = (b'hia-asm.v1 hepta.hia.program.v8 sample\nexports(entry)\n'
            b'fn entry() -> (u32) effects() entry(b0)\nblock b0()\n'
            b'  answer:u32 = call() {"function":"entry"}\n  ret(answer)\nend\n')
        for label, source in (
            ('recursion', recursion), ('effect', constant_source().replace(b'effects()', b'effects(read)')),
            ('signed', constant_source().replace(b'u32', b'i32')),
            ('multiple-results', constant_source().replace(b'-> (u32)', b'-> (u32,u32)'))):
            folder, report = self.observed('module-semantic-refusal-' + label, 'module',
                                           independent_packet(b'sample', source))
            self.assertEqual((report['status'], (folder / 'output.bin').read_bytes()),
                             (INVALID, b'\xa5' * 4096))

    def test_native_linker_rejects_unresolved_changed_types_and_changed_abi(self):
        original, _ = self.traced('linker-actual-types', project(), 37)
        caller = (original / 'module-0.o').read_bytes()
        callee = (original / 'module-1.o').read_bytes()
        packet = independent_packet(b'lib', library_source('u64'), exports=[(b'body', b'plus')])
        folder, report = self.observed('linker-incompatible-producer', 'module', packet, capacity=LIMIT)
        self.assertTrue(64 < report['status'] < LIMIT)
        other = (folder / 'output.bin').read_bytes()[:report['status']]
        self.assertIn(b'.hia_slots_v1_effect0.m0003libf0004plusp0101r01',
                      [item['name'] for item in object_tables(other)[1]])
        changed_marker = callee.replace(b'.hia_slots_v1_effect0.', b'.hia_slots_v2_effect0.')
        self.assertNotEqual(callee, changed_marker)
        for label, objects in (('unresolved', (caller,)), ('types', (caller, other)),
                               ('abi', (caller, changed_marker))):
            wire = struct.pack('<4Q', int.from_bytes(b'HIALNK01', 'little'), len(objects), 5, 0) + b'entry'
            wire += b''.join(struct.pack('<Q', len(obj)) + obj for obj in objects)
            folder, report = self.observed('linker-refusal-' + label, 'linker', wire,
                                           capacity=8 << 20, workspace=16 << 20)
            self.assertEqual((report['status'], (folder / 'output.bin').read_bytes()),
                             (INVALID, b'\xa5' * (8 << 20)))

    def test_mandatory_core_gate_and_copied_product_need_no_host_runtime(self):
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        packer = NativeHiaJsonImage(self.images['packer'], sha256(self.images['packer']).hexdigest())
        wire = json.dumps(project(), separators=(',', ':')).encode()
        self.assertEqual(self.run_cli(wire).returncode, 0)
        for status, expected in ((0xfffffff8, 2), (0xfffffffe, 3), (0xfffffffd, 2)):
            # A refusal-only selected owner proves the actual Core call is
            # mandatory before all otherwise-valid downstream owners.
            parts = [self.images[role] for role in ROLES]
            parts[1] = b'\xb8' + struct.pack('<I', status) + b'\xc3'
            frame = struct.pack('<8Q', MAGIC, 5, *map(len, parts), 0) + b''.join(parts)
            size, raw = self.call(packer, frame, BUNDLE_LIMIT, 0)
            self.assertTrue(64 < size <= BUNDLE_LIMIT)
            target = self.folder / ('mandatory-core-' + str(status))
            target.write_bytes(raw); target.chmod(0o700)
            result = subprocess.run([str(target), 'entry'], input=wire, capture_output=True,
                env={'PATH': ''}, timeout=20, preexec_fn=self.native_limits)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (expected, b'', b''))
        tracer = shutil.which('strace')
        self.assertIsNotNone(tracer, 'actual process/file-open observation is required')
        copied = self.folder / 'copied-product'; copied.mkdir(exist_ok=True)
        target = copied / 'hia-workspace-scalar-link'
        shutil.copyfile(self.executable, target); target.chmod(0o700)
        trace = copied / 'native.trace'
        result = subprocess.run([tracer, '-f', '-e', 'trace=execve,openat,clone,fork,vfork',
            '-o', str(trace), str(target), 'entry'], input=wire, capture_output=True, env={'PATH': ''},
            cwd=copied, timeout=20, preexec_fn=self.native_limits)
        expected = self.run_cli(wire)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, expected.stdout, b''))
        observed = trace.read_text()
        self.assertEqual(observed.count('execve('), 1)
        for forbidden in ('openat(', 'clone(', 'fork(', 'vfork('):
            self.assertNotIn(forbidden, observed)

    def test_actual_release_and_install_owners_compile_and_alias_matches_independent_vm(self):
        from tools.qualify_hia_selfhost import compile_stage
        from tests.hia_worker_release_alias_controls import vm, word
        compiler = Path(os.environ['HEPTA_HIA_SCALAR_WORKSPACE_COMPILER'])
        self.assertEqual(sha256(compiler.read_bytes()).hexdigest(), self.compiler_sha256)
        for name in ('release_owner', 'release_dag', 'worker_install_owner', 'worker_install_dag'):
            source = (SOURCE_ROOT / (name + '.hepta')).read_bytes()
            label = name + '-' + sha256(source).hexdigest()[:16] + '-' + self.compiler_sha256[:16]
            path, receipt = compile_stage(self.folder, label, compiler, source)
            self.assertTrue(0 < path.stat().st_size <= LIMIT)
            self.assertEqual(receipt['limits']['workspace_bytes'], LIMIT)
            if name == 'worker_install_dag':
                self.images['installer'] = path.read_bytes()
        for label, state in (('accepted', scalar_alias_fixture()), *scalar_alias_refusals()):
            expected = vm('stage', state)
            folder, report = self.observed('actual-install-alias-' + label, 'installer', bytes(state))
            actual = (report['status'], (folder / 'output.bin').read_bytes(), (folder / 'state.bin').read_bytes())
            self.assertEqual(actual, expected, label)
            self.assertEqual((actual[0], word(actual[1], 0)), (1, 319 if label == 'accepted' else 60))

    def test_actual_two_modules_and_129_definitions(self):
        self.accepted('two-modules', project(), 37)
        aggregate = project()
        from tests.test_hia_program import b, c, f, ret
        for index in range(126):
            aggregate['modules'][1]['core']['functions'].append(
                f('unused' + str(index), [], ['u32'], [], [
                    b('b0', [], [c('value', 'u32', index)], ret('value'))]))
        self.assertEqual([len(m['core']['functions']) for m in aggregate['modules']], [2, 127])
        directory, _ = self.accepted('aggregate-129-real-functions', aggregate, 37)
        write_json(directory / 'aggregate-capacity.json', {
            'actual_definitions': 129, 'definitions_per_module': [2, 127],
            'records_including_used_imports': [3, 127], 'per_image_limit': 128,
            'actual_cross_module_call_and_execution': True,
            'general_module_ABI': False, 'whole_native_delivery_qualified': False})

    def test_all_declared_unsigned_and_boolean_scalar_types(self):
        for scalar in ('u8', 'u16', 'u32', 'u64', 'usize'):
            self.traced('scalar-type-' + scalar, project(typ=scalar), 37)
        boolean = project(increment=False, typ='bool', initial=True)
        block = boolean['modules'][1]['core']['functions'][0]['blocks'][0]
        block['ops'] = []
        block['term'] = {'op': 'ret', 'values': ['a']}
        self.traced('scalar-type-bool', boolean, True)

    def test_original_graph_and_scalar_profile_refusals_emit_nothing(self):
        original = project()
        cases = []
        private = copy.deepcopy(original); private['modules'][1]['exports'] = []
        cases.append(('private', private))
        missing = copy.deepcopy(original); missing['modules'][0]['imports'][0]['symbol'] = 'absent'
        cases.append(('missing', missing))
        cyclic = copy.deepcopy(original)
        cyclic['modules'][1]['imports'].append({'alias': 'back', 'module': 'app', 'symbol': 'entry'})
        cases.append(('module-cycle', cyclic))
        cases.append(('signed', project(typ='i32')))
        effect = copy.deepcopy(original); effect['modules'][1]['core']['functions'][0]['effects'] = ['read']
        cases.append(('effect', effect))
        recursion = copy.deepcopy(original)
        recursion['modules'][0]['core']['functions'][1]['blocks'][0]['ops'][0]['attrs']['function'] = 'local'
        cases.append(('recursion', recursion))
        invalid = copy.deepcopy(original)
        invalid['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][1]['out'][0]['type'] = 'u64'
        cases.append(('whole-Core-type-mismatch', invalid))
        from tests.test_hia_program import b, c, f, ret
        over = copy.deepcopy(original)
        for index in range(128):
            over['modules'][1]['core']['functions'].append(
                f('unused' + str(index), [], ['u32'], [], [
                    b('b0', [], [c('value', 'u32', index)], ret('value'))]))
        cases.append(('per-module-129', over))
        for label, workspace in cases:
            with self.subTest(label=label):
                result = self.run_cli(workspace)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))
        for entry in ('absent', 'local', 'plus'):
            result = self.run_cli(original, entry)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_input_and_argv_bounds(self):
        for payload in (b'', b'{}', b'{"schema":"hepta.hia.core-workspace.v1"}', b'[]'):
            result = self.run_cli(payload)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))
        result = self.run_cli(b' ' * (8 << 20) + b'0')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (3, b'', b''))
        result = self.run_cli(project(), 'entry', 'extra')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (64, b'', b''))



class ScalarCarrierEncodingSourceTests(unittest.TestCase):
    """Actual HIA encoding and labels; the assembler is only an independent oracle."""
    @classmethod
    def setUpClass(cls):
        import ast
        from tools import generate_hia_scalar_workspace_pipeline as author
        cls.author = author
        cls.raw = (ROOT / author.PACKER).read_bytes()
        cls.checked = assemble_program(cls.raw)
        cls.names = {node.name: 'f' + str(i) for i, node in
                     enumerate(ast.parse(author.source_program()).body)}
        cls.functions = {fn['name']: fn for fn in cls.checked.as_dict()['functions']}

    def invoke(self, name, arguments, data=None, capacity=4096):
        owner = _Owner(-23, bytearray(b'\xa5' * capacity) if data is None else bytearray(data))
        machine = _Machine(self.checked, 50000000, 64 << 20, None, 256)
        result = machine.invoke(self.functions[self.names[name]], [_View(owner, True), *arguments])
        return result[0], bytes(owner.data)

    def test_authoring_and_actual_template_require_no_assembler_or_assembly_input(self):
        from unittest import mock
        actual_read = Path.read_bytes
        def read(path):
            if path.name == 'hia_scalar_workspace_pipeline.S':
                raise AssertionError('production author consulted the assembly oracle')
            return actual_read(path)
        with mock.patch.object(Path, 'read_bytes', read), \
             mock.patch.object(subprocess, 'run', side_effect=AssertionError('external process')), \
             mock.patch.object(subprocess, 'check_output', side_effect=AssertionError('external process')), \
             mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('external process')), \
             mock.patch.dict(os.environ, {'PATH': ''}):
            self.assertEqual(render_assembly(self.author.document()).encode(), self.raw)
            prefix, holes = self.author.template()
        self.assertEqual(prefix[:16], b'\x7fELF\x02\x01\x01' + bytes(9))
        self.assertEqual(tuple(holes), ROLES)
        self.assertLess(len(prefix), 4096)
        self.assertEqual(len(set(holes.values())), 5)
        for at in holes.values():
            self.assertEqual(prefix[at - 1:at + 4], b'\xe8' + bytes(4))
        with tempfile.TemporaryDirectory(prefix='hia-carrier-changed-source-') as folder:
            path = Path(folder) / self.author.PACKER
            path.parent.mkdir(parents=True)
            path.write_bytes(self.raw + b'\n')
            with self.assertRaisesRegex(ValueError, 'actual HIA carrier encoder source'):
                self.author.template(root=Path(folder))


    def test_real_hia_encoder_changes_with_operands_and_refuses_unknown_domains(self):
        cases = (
            ((1, 64, 0, 1, 16, 0, 0), bytes.fromhex('4889c8')),
            ((1, 64, 0, 2, 16, 0, 0), bytes.fromhex('4889d0')),
            ((1, 32, 13, 0, 16, 0, 0), bytes.fromhex('4189c5')),
            ((3, 64, 9, 12, 13, 8, 0), bytes.fromhex('4f8b4c2c08')),
            ((2, 64, 8, 0, 16, 0, 0xffffffffffffffff), bytes.fromhex('49c7c0ffffffff')),
        )
        for fields, wanted in cases:
            with self.subTest(fields=fields):
                result, data = self.invoke('instruction', [1, 176, *fields])
                self.assertEqual(result, 176 + len(wanted))
                self.assertEqual(data, b'\xa5' * 176 + wanted + b'\xa5' * (4096 - result))
        base = [1, 64, 0, 1, 16, 0, 0]
        mutations = [(0, 0), (0, 21), (1, 8), (1, 16), (2, 16), (3, 16),
                     (4, 4), (4, 17), (5, 1), (6, 1)]
        rejected = []
        for offset, value in mutations:
            item = list(base); item[offset] = value; rejected.append(item)
        rejected += [[2, 32, 0, 0, 16, 0, 1 << 32],
                     [3, 64, 0, 12, 16, 1 << 31, 0],
                     [18, 64, 0, 0, 16, 0, 1 << 31]]
        for fields in rejected:
            with self.subTest(fields=fields):
                self.assertEqual(self.invoke('instruction', [1, 176, *fields]),
                                 (INVALID, b'\xa5' * 4096))
        for phase, at in ((3, 176), (1, 175), (2, 4097)):
            self.assertEqual(self.invoke('instruction', [phase, at, *base]),
                             (INVALID, b'\xa5' * 4096))

    def test_real_hia_labels_and_role_fixups_refuse_duplicate_missing_and_changed_inputs(self):
        state = bytes(4096)
        result, selected = self.invoke('mark', [0, 176, 0], state)
        self.assertEqual(result, 176)
        self.assertEqual(struct.unpack_from('<Q', selected)[0], 176)
        self.assertEqual(self.invoke('mark', [0, 176, 0], selected), (INVALID, selected))
        self.assertEqual(self.invoke('mark', [1, 177, 0], selected), (INVALID, selected))
        self.assertEqual(self.invoke('mark', [1, 176, 0], selected), (176, selected))
        self.assertEqual(self.invoke('mark', [0, 176, 19], selected), (INVALID, selected))
        self.assertEqual(self.invoke('branch', [1, 176, 16, 1], selected), (INVALID, selected))
        self.assertEqual(self.invoke('branch', [1, 176, 17, 0], selected), (INVALID, selected))
        result, target = self.invoke('mark', [0, 200, 1], selected)
        self.assertEqual(result, 200)
        end, forward = self.invoke('branch', [1, 176, 16, 1], target)
        self.assertEqual((end, forward[176:181]), (181, bytes.fromhex('e913000000')))
        end, backward = self.invoke('branch', [1, 240, 5, 0], target)
        self.assertEqual((end, backward[240:246]), (246, bytes.fromhex('0f85baffffff')))
        self.assertEqual(self.invoke('external_call', [0, 220, 14], target), (INVALID, target))
        end, role = self.invoke('external_call', [0, 220, 5], target)
        self.assertEqual(end, 225)
        self.assertEqual(struct.unpack_from('<Q', role, 40)[0], 221)
        self.assertEqual(self.invoke('external_call', [0, 220, 5], role), (INVALID, role))
        self.assertEqual(self.invoke('external_call', [1, 221, 5], role), (INVALID, role))
        end, emitted = self.invoke('external_call', [1, 220, 5], role)
        self.assertEqual((end, emitted[220:225]), (225, b'\xe8' + bytes(4)))
        self.assertEqual(self.invoke('carrier', [0], bytes(175)), (INVALID, bytes(175)))
        measured, untouched = self.invoke('carrier', [2], b'')
        self.assertEqual(untouched, b'')
        self.assertGreater(measured, 176)
        self.assertLess(measured, 4096)


    def test_actual_packer_keeps_zero_scratch_and_atomic_frame_and_capacity_refusals(self):
        prefix, holes = self.author.template()
        parts = [b'\xc3'] * 5
        frame = struct.pack('<8Q', MAGIC, 5, *map(len, parts), 0) + b''.join(parts)
        wanted = bytearray(prefix + b''.join(parts))
        struct.pack_into('<QQ', wanted, 96, len(wanted), len(wanted))
        cursor = len(prefix)
        for name, part in zip(ROLES, parts):
            struct.pack_into('<i', wanted, holes[name], cursor - holes[name] - 4)
            cursor += len(part)
        status, output = reference(self.checked, frame, len(wanted) + 16, workspace=0)
        self.assertEqual((status, output), (len(wanted), bytes(wanted) + b'\xa5' * 16))
        for capacity in (0, 175, len(wanted) - 1):
            self.assertEqual(reference(self.checked, frame, capacity, workspace=0),
                             (NO_SPACE, b'\xa5' * capacity))
        bad = [b'', frame[:63], frame + b'x']
        for offset, value in ((0, MAGIC ^ 1), (8, 4), (8, 6), (16, 0),
                              (16, LIMIT + 1), (56, 1)):
            selected = bytearray(frame); struct.pack_into('<Q', selected, offset, value)
            bad.append(bytes(selected))
        for payload in bad:
            with self.subTest(bytes=len(payload)):
                self.assertEqual(reference(self.checked, payload, 4096, workspace=0),
                                 (INVALID, b'\xa5' * 4096))


    def test_complete_carrier_matches_independent_assembly_instructions_and_control_flow(self):
        import re
        # This is the exact existing public ABI and allocation domain, independent
        # of the encoder's instruction mapping and address-length decisions.
        constants = {'MAPPING_BYTES': 160436224, 'META': 8388624, 'WIRE_LIMIT': 8388608,
            'JSON_OFFSET': 8392704, 'JSON_BYTES': 16777216, 'WORK_OFFSET': 59772928,
            'WORKSPACE_BYTES': 75874440, 'CORE_BYTES': 100663296, 'CORE_STATE': 67108864,
            'CORE_ARENA': 33554432, 'FRAMES_OFFSET': 25169920, 'OBJECT_OFFSET': 41947136,
            'LINK_OFFSET': 42995712, 'FINAL_OFFSET': 51384320, 'IMAGE_LIMIT': 1048576,
            'LINKER_STATE': 16777216, 'PROJECTOR_BYTES': 75878536, 'PROJECTOR_CONFIG': 75874440}
        for name, value in constants.items():
            selected = {'PROJECTOR_BYTES': 'STATE_BYTES', 'PROJECTOR_CONFIG': 'CONFIG'}.get(name, name)
            self.assertEqual(getattr(self.author, selected), value)
        oracle_path = ROOT / 'tools/hia_scalar_workspace_pipeline.S'
        oracle_source = oracle_path.read_bytes()
        self.assertEqual(sha256(oracle_source).hexdigest(),
                         'b1a9ab71894b3b6ce3a37b3a7c3571a9e350fa06dd577029e9acfa850457c6f4')
        prefix, holes = self.author.template()
        with tempfile.TemporaryDirectory(prefix='hia-carrier-independent-oracle-') as folder:
            folder = Path(folder)
            source = folder / 'original.S'; source.write_bytes(oracle_source)
            obj, legacy, actual = folder / 'original.o', folder / 'original.bin', folder / 'hia.bin'
            command = ['as', '--64']
            for name, value in constants.items():
                command.extend(('--defsym', name + '=' + str(value)))
            subprocess.run([*command, str(source), '-o', str(obj)],
                           check=True, capture_output=True, timeout=30)
            subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', str(obj), str(legacy)],
                           check=True, capture_output=True, timeout=30)
            relocations = subprocess.check_output(['objdump', '-r', str(obj)], text=True, timeout=30)
            self.assertNotIn('R_X86_64', relocations)
            symbols = {parts[-1]: int(parts[0], 16)
                       for line in subprocess.check_output(['nm', '-n', str(obj)], text=True, timeout=30).splitlines()
                       if len(parts := line.split()) == 3}
            actual.write_bytes(prefix[176:])

            def decode(path, selected_holes):
                raw = path.read_bytes()
                dump = subprocess.check_output(['objdump', '-D', '-b', 'binary', '-m',
                    'i386:x86-64', '-M', 'intel', '--insn-width=16', str(path)],
                    text=True, timeout=30)
                instructions = []
                for line in dump.splitlines():
                    fields = line.split('\t')
                    if len(fields) < 3 or re.fullmatch(r'\s*[0-9a-f]+:', fields[0]) is None:
                        continue
                    offset = int(fields[0].strip()[:-1], 16)
                    encoded = bytes.fromhex(fields[1])
                    text = ' '.join(fields[2].split())
                    self.assertEqual(encoded, raw[offset:offset + len(encoded)])
                    self.assertNotIn('(bad)', text); self.assertNotIn('.byte', text)
                    instructions.append((offset, encoded, text))
                self.assertTrue(instructions)
                self.assertEqual(instructions[0][0], 0)
                for i, (offset, encoded, _text) in enumerate(instructions):
                    expected = instructions[i + 1][0] if i + 1 < len(instructions) else len(raw)
                    self.assertEqual(offset + len(encoded), expected)
                positions = {offset: i for i, (offset, _, _) in enumerate(instructions)}
                calls = {offset - 1: name for name, offset in selected_holes.items()}
                normalized = []
                for offset, encoded, text in instructions:
                    mnemonic, *operands = text.split(None, 1)
                    if mnemonic.startswith('j'):
                        target = int(operands[0].split()[0], 16)
                        self.assertIn(target, positions)
                        normalized.append((mnemonic, positions[target]))
                    elif mnemonic == 'call':
                        self.assertIn(offset, calls)
                        self.assertEqual(encoded, b'\xe8' + bytes(4))
                        normalized.append(('external_call', calls[offset]))
                    else:
                        normalized.append((mnemonic, operands[0] if operands else ''))
                self.assertEqual(sum(row[0] == 'external_call' for row in normalized), 5)
                return normalized

            old = decode(legacy, {name: symbols[name + '_hole'] for name in ROLES})
            current = decode(actual, {name: offset - 176 for name, offset in holes.items()})
            self.assertEqual(len(old), 225)
            self.assertEqual(current, old)
        self.assertEqual(oracle_path.read_bytes(), oracle_source)


if __name__ == '__main__':
    unittest.main()
