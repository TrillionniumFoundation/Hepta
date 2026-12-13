"""Author a syscall-only HIA ARM64 scalar-object pipeline.

Core admission, JSON packet construction, complete scalar lowering, container
input construction and ELF/Mach-O bytes execute as five embedded HIA images.
HIA emits the carrier with the existing structured x86-64 encoder. Python only
authors the sources; no captured machine-code carrier is embedded here.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_arm64_scalar_packet as packet
from tools import generate_hia_scalar_workspace_pipeline as encoding
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

INPUT = 'examples/hia_bootstrap/arm64_pipeline_input.hepta'
JOIN = 'examples/hia_bootstrap/arm64_container_input.hepta'
PACKER = 'examples/hia_bootstrap/arm64_pipeline_packer.hepta'
MAGIC = int.from_bytes(b'HIAARM01', 'little')
INPUT_MAGIC = int.from_bytes(b'HIAARP01', 'little')
OBJECT_MAGIC = int.from_bytes(b'HIAA64O1', 'little')
ROLES = ('admission', 'input', 'lowering', 'join', 'container')
PART_SOURCES = ('examples/hia_bootstrap/core_admission.hepta', INPUT,
                'examples/hia_bootstrap/arm64_scalar_lowering.hepta', JOIN,
                'examples/hia_bootstrap/arm64_object_container.hepta')
IMAGE_LIMIT = 1 << 20
BUNDLE_LIMIT = 5 * IMAGE_LIMIT + 4096
WIRE_LIMIT = 8 << 20
INPUT_BYTES = 32 << 20
INPUT_WORKSPACE = 32 << 20
CORE_STATE, CORE_ARENA = 64 << 20, 32 << 20
META = WIRE_LIMIT + 16
INPUT_OFFSET = WIRE_LIMIT + 4096
JOIN_OFFSET = INPUT_OFFSET + INPUT_BYTES
LOWER_OFFSET = JOIN_OFFSET + 256
CONTAINER_INPUT = JOIN_OFFSET + 4096
OBJECT_OFFSET = CONTAINER_INPUT + 4096
WORK_OFFSET = OBJECT_OFFSET + 8192
MAPPING_BYTES = WORK_OFFSET + CORE_STATE + CORE_ARENA
LABELS = ('_start', 'try_macos', 'target_ready', 'read_input', 'build',
          'admission_hole', 'input_hole', 'lowering_hole', 'join_hole', 'container_hole',
          'write_output', 'success', 'invalid', 'space', 'io', 'usage', 'exit')
BAD = 0xffffffff
ENCODER_FUNCTIONS = ('instruction', 'rex', 'memory', 'signed32', 'signed8',
                     'mark', 'branch', 'emit', 'get', 'uint', 'write', 'elf_header')

INPUT_SOURCE = r'''
def input_request(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 8388608 or length(o) < 30688:
        return 4294967293
    size = widen(pack_core(s, o, w))
    if size >= 4294967291:
        return size
    if size < 192 or size > 30432:
        return 4294967293
    fn = pk_child(w, pk_field(w, 0, 4))
    name = pk_field(w, fn, 16)
    count = pk_count(w, name)
    start = get(w, 64 + name * 56 + 24)
    if count < 1 or count > 128:
        return 4294967291
    i = size
    while i > 0:
        i = i - 1
        store(o, 256 + i, byte(o, i))
    i = 0
    while i < 256:
        store(o, i, 0)
        i = i + 1
    put(o, 0, INPUT_MAGIC)
    put(o, 8, size)
    put(o, 16, count)
    i = 0
    while i < count:
        store(o, 64 + i, byte(w, start + i))
        i = i + 1
    return size + 256
'''

JOIN_SOURCE = r'''
def container_input(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 2736 or length(o) != 2720 or length(w) != 8:
        return 4294967293
    if word(s, 0) != INPUT_MAGIC:
        return 4294967293
    packet_size = word(s, 8)
    name_size = word(s, 16)
    target = word(s, 24)
    if packet_size < 624 or packet_size > 30432:
        return 4294967293
    remainder = packet_size - 192
    while remainder >= 432:
        remainder = remainder - 432
    if remainder != 0:
        return 4294967293
    if name_size < 1 or name_size > 128 or (target != 1 and target != 2):
        return 4294967293
    if word(s, 32) != 0 or word(s, 40) != 0 or word(s, 48) != 0 or word(s, 56) != 0:
        return 4294967293
    i = 0
    while i < name_size:
        ch = byte(s, 64 + i)
        if alpha(ch) == 0 and (i == 0 or ch < 48 or ch > 57):
            return 4294967293
        i = i + 1
    while i < 192:
        if byte(s, 64 + i) != 0:
            return 4294967293
        i = i + 1
    size = word(s, 256)
    frame = word(s, 264)
    if size == 0 or size > 2464 or (size & 3) != 0:
        return 4294967293
    if frame < 16 or frame > 560 or (frame & 15) != 0:
        return 4294967293
    i = size
    while i < 2464:
        if byte(s, 272 + i) != 165:
            return 4294967293
        i = i + 1
    i = 0
    while i < 64:
        store(o, i, 0)
        i = i + 1
    put(o, 0, OBJECT_MAGIC)
    put(o, 8, target)
    put(o, 16, name_size)
    put(o, 24, size)
    i = 0
    while i < name_size:
        store(o, 64 + i, byte(s, 64 + i))
        i = i + 1
    i = 0
    while i < size:
        store(o, 64 + name_size + i, byte(s, 272 + i))
        i = i + 1
    return 64 + name_size + size

def alpha(ch:u64) -> u64:
    return choose(ch == 95 or (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122), 1, 0)

def word(s:readbuf, at:u64) -> u64:
    result = 0
    i = 0
    while i < 8:
        result = result | (byte(s, at + i) << (i * 8))
        i = i + 1
    return result

def put(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
'''

PACK_SOURCE = r'''
def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > BUNDLE_LIMIT:
        return BAD
    if uint(s, 0) != MAGIC or uint(s, 8) != 5 or uint(s, 56) != 0:
        return BAD
    total = 64
    i = 0
    while i < 5:
        size = uint(s, 16 + i * 8)
        if size == 0 or size > IMAGE_LIMIT:
            return BAD
        total = total + size
        i = i + 1
    if total != length(s):
        return BAD
    prefix = carrier(o, 2)
    if prefix == BAD:
        return BAD
    size = total - 64 + prefix
    if size > BUNDLE_LIMIT or length(o) < size:
        return 4294967294
    i = 0
    while i < 176:
        store(o, i, 0)
        i = i + 1
    if carrier(o, 0) != prefix:
        return BAD
    i = 0
    while i < LABEL_COUNT:
        at = get(o, i * 8)
        if at < 176 or at >= prefix:
            return BAD
        i = i + 1
    if carrier(o, 1) != prefix:
        return BAD
    offset = prefix
    i = 0
    while i < 5:
        hole = get(o, (5 + i) * 8)
        write(o, hole, offset - hole - 4, 4)
        offset = offset + uint(s, 16 + i * 8)
        i = i + 1
    elf_header(o, size)
    i = 64
    while i < length(s):
        store(o, prefix + i - 64, byte(s, i))
        i = i + 1
    return size

def external_call(o:mutbuf, phase:u64, at:u64, label:u64) -> u64:
    if at < 176 or at > 4091 or label < 5 or label > 9:
        return BAD
    selected = mark(o, phase, at + 1, label)
    if selected == BAD:
        return BAD
    at = emit(o, phase, at, 232, 1)
    return emit(o, phase, at, 0, 4)
'''


def carrier_source():
    lines = ['def carrier(o:mutbuf, phase:u64) -> u64:', '    at = 176']
    def mark(name):
        lines.append(f'    at = mark(o, phase, at, {LABELS.index(name)})')
    def branch(condition, name):
        lines.append(f'    at = branch(o, phase, at, {condition}, {LABELS.index(name)})')
    def ins(command, width=64, r=0, base=0, index=16, displacement=0, value=0):
        row = (command, width, r, base, index, displacement & ((1 << 64) - 1), value & ((1 << 64) - 1))
        lines.append('    at = instruction(o, phase, at, ' + ', '.join(map(str, row)) + ')')
    def imm(register, value, width=64): ins(2, width, register, value=value)
    def move(destination, source, width=64): ins(1, width, destination, source)
    def load(register, offset, base=12): ins(3, 64, register, base, displacement=offset)
    def save(register, offset, base=12): ins(4, 64, register, base, displacement=offset)
    def lea(register, offset=0, base=12, index=16): ins(5, 64, register, base, index, offset)
    def zero(register): ins(8, 32, register, register)
    def compare(register, value, width=64): ins(18, width, register, value=value)
    def test(register, width=64): ins(10, width, register, register)
    def system(): ins(15, 0)
    def fill(offset, size, value=0):
        lea(7, offset); imm(0, value, 32); imm(1, size, 32)
        ins(15, 0, value=1); ins(15, 0, value=2)
    def call(role, source_offset, length, output_offset, capacity, workspace_offset, workspace_size,
             *, length_slot=False, status=False, minimum=1, maximum=0):
        lea(7, source_offset)
        if length_slot: load(6, length)
        else: imm(6, length, 32)
        lea(2, output_offset); imm(1, capacity, 32)
        lea(8, workspace_offset); imm(9, workspace_size, 32)
        lines.append(f'    at = external_call(o, phase, at, {LABELS.index(role + "_hole")})')
        compare(0, 0xfffffffe, 32); branch(4, 'space')
        if status:
            test(0, 32); branch(5, 'invalid')
        else:
            compare(0, minimum, 32); branch(2, 'invalid')
            compare(0, maximum, 32); branch(7, 'invalid')
            move(0, 0, 32)

    mark('_start')
    ins(11, 64, base=4, value=2); branch(5, 'usage')
    load(15, 16, 4)
    for offset, value in enumerate(b'aarch64-linux-android\0'):
        ins(11, 8, base=15, displacement=offset, value=value); branch(5, 'try_macos')
    imm(14, 1, 32); branch(16, 'target_ready')
    mark('try_macos')
    for offset, value in enumerate(b'arm64-apple-macos13\0'):
        ins(11, 8, base=15, displacement=offset, value=value); branch(5, 'usage')
    imm(14, 2, 32)
    mark('target_ready')
    zero(7); imm(6, MAPPING_BYTES, 32); imm(2, 3, 32)
    imm(10, 0x22, 32); imm(8, -1); zero(9); imm(0, 9, 32); system()
    compare(0, -4095); branch(3, 'io')
    move(12, 0); save(14, META + 8); zero(13)
    mark('read_input')
    zero(0); zero(7); lea(6, base=12, index=13)
    imm(2, WIRE_LIMIT + 1, 32); ins(7, 64, 2, 13); system()
    compare(0, -4); branch(4, 'read_input')
    test(0); branch(8, 'io'); branch(4, 'build')
    ins(6, 64, 13, 0); compare(13, WIRE_LIMIT); branch(7, 'space')
    branch(16, 'read_input')
    mark('build'); save(13, META)
    call('admission', 0, META, WORK_OFFSET, CORE_STATE, WORK_OFFSET + CORE_STATE, CORE_ARENA,
         length_slot=True, status=True)
    fill(WORK_OFFSET, CORE_STATE + CORE_ARENA)
    call('input', 0, META, INPUT_OFFSET, INPUT_BYTES, WORK_OFFSET, INPUT_WORKSPACE,
         length_slot=True, minimum=448, maximum=30688)
    ins(17, 64, 0, value=256); save(0, META + 16)
    ins(19, 64, 0, 12, displacement=INPUT_OFFSET + 8); branch(5, 'invalid')
    fill(LOWER_OFFSET, 2480, 165); fill(WORK_OFFSET, 4096, 90)
    call('lowering', INPUT_OFFSET + 256, META + 16, LOWER_OFFSET, 2480, WORK_OFFSET, 8,
         length_slot=True, status=True)
    lea(6, INPUT_OFFSET); lea(7, JOIN_OFFSET); imm(1, 256, 32)
    ins(15, 0, value=1); ins(15, 0, value=3)
    load(0, META + 8); save(0, JOIN_OFFSET + 24)
    fill(WORK_OFFSET, 4096)
    call('join', JOIN_OFFSET, 2736, CONTAINER_INPUT, 2720, WORK_OFFSET, 8,
         minimum=69, maximum=2656)
    save(0, META + 24)
    fill(OBJECT_OFFSET, 4104, 165); fill(WORK_OFFSET, 4096, 90)
    call('container', CONTAINER_INPUT, META + 24, OBJECT_OFFSET, 4104, WORK_OFFSET, 8,
         length_slot=True, status=True)
    load(14, OBJECT_OFFSET); compare(14, 1); branch(2, 'invalid')
    compare(14, 4096); branch(7, 'invalid')
    lea(13, OBJECT_OFFSET + 8)
    mark('write_output')
    test(14); branch(4, 'success')
    imm(0, 1, 32); imm(7, 1, 32); move(6, 13); move(2, 14); system()
    compare(0, -4); branch(4, 'write_output')
    test(0); branch(14, 'io')
    ins(6, 64, 13, 0); ins(7, 64, 14, 0); branch(16, 'write_output')
    mark('success'); zero(7); branch(16, 'exit')
    for label, status in (('invalid', 2), ('space', 3), ('io', 4), ('usage', 64)):
        mark(label); imm(7, status, 32); branch(16, 'exit')
    mark('exit'); imm(0, 60, 32); system(); ins(15, 0, value=4)
    lines.append('    return at')
    return '\n'.join(lines)


def source_program(kind):
    constants = {'INPUT_MAGIC': INPUT_MAGIC, 'OBJECT_MAGIC': OBJECT_MAGIC,
                 'MAGIC': MAGIC, 'BAD': BAD, 'IMAGE_LIMIT': IMAGE_LIMIT,
                 'BUNDLE_LIMIT': BUNDLE_LIMIT, 'LABEL_COUNT': len(LABELS)}
    if kind == 'input':
        source = INPUT_SOURCE + '\n' + packet.source_program()
    elif kind == 'join':
        source = JOIN_SOURCE
    elif kind == 'packer':
        helpers = [n for n in ast.parse(encoding.SOURCE).body if n.name in ENCODER_FUNCTIONS]
        if {n.name for n in helpers} != set(ENCODER_FUNCTIONS):
            raise ValueError('complete current structured encoder helper inventory differs')
        source = PACK_SOURCE + '\n' + carrier_source() + '\n' + ast.unparse(ast.Module(body=helpers, type_ignores=[]))
    else:
        raise ValueError('unknown ARM64 pipeline source role')
    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node
    tree = Expand().visit(ast.parse(source))
    return ast.unparse(ast.fix_missing_locations(tree)) + '\n'


def document(kind):
    nodes = ast.parse(source_program(kind)).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    if len(nodes) != len(names) or len(nodes) > 128:
        raise ValueError('ARM64 pipeline source function inventory differs')
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'], 'entry': 'b0', 'blocks': builder.blocks})
    module = {'input': 'arm64_pipeline_input', 'join': 'arm64_container_input', 'packer': 'arm64_pipeline_packer'}[kind]
    result = compact_authoring_cfg({'schema': 'hepta.hia.program.v8', 'module': module, 'functions': functions})
    blocks = [block for fn in result['functions'] for block in fn['blocks']]
    if len(blocks) > 1536 or sum(len(b['ops']) for b in blocks) > 8192:
        raise ValueError('ARM64 pipeline authoring exceeds the original compiler domain')
    if any(len(fn['blocks']) > 256 for fn in result['functions']):
        raise ValueError('ARM64 pipeline authoring exceeds the original per-function block domain')
    return result


def template(root=ROOT):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    raw = (Path(root) / PACKER).read_bytes()
    if raw != render_assembly(document('packer')).encode():
        raise ValueError('physical ARM64 carrier source differs')
    checked = assemble_program(raw)
    names = {n.name: 'f' + str(i) for i, n in enumerate(ast.parse(source_program('packer')).body)}
    functions = {fn['name']: fn for fn in checked.as_dict()['functions']}
    machine = _Machine(checked, 50000000, 64 << 20, None, 256)
    owner = _Owner(-1, bytearray(4096)); view = _View(owner, True)
    def invoke(name, *args): return machine.invoke(functions[names[name]], [view, *args])[0]
    size = invoke('carrier', 2)
    if not 176 < size <= 4096 or invoke('carrier', 0) != size:
        raise ValueError('ARM64 carrier measured layout differs')
    holes = {role: struct.unpack_from('<Q', owner.data, LABELS.index(role + '_hole') * 8)[0] for role in ROLES}
    if invoke('carrier', 1) != size:
        raise ValueError('ARM64 carrier encoding differs from its measured layout')
    invoke('elf_header', 0)
    result = bytes(owner.data[:size])
    if len(set(holes.values())) != 5 or any(result[p - 1:p + 4] != b'\xe8' + bytes(4) for p in holes.values()):
        raise ValueError('ARM64 carrier lost an exact embedded image call')
    if (Path(root) / PACKER).read_bytes() != raw:
        raise ValueError('physical ARM64 carrier source changed')
    return result, holes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for kind, name in (('input', INPUT), ('join', JOIN), ('packer', PACKER)):
        raw = render_assembly(document(kind)).encode()
        if args.check:
            if (ROOT / name).read_bytes() != raw:
                raise SystemExit('ARM64 pipeline source differs: ' + name)
        else:
            (ROOT / name).write_bytes(raw)
        print(name, len(raw))
