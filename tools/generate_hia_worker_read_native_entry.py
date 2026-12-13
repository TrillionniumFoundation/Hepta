"""Author the Read dispatcher with HIA-owned x86-64 encoding and labels.

The four existing Read member ABIs are retained. Each mode comparison reloads
argv[1], so a partial match cannot move the next comparison into the argument.
No assembler, captured instruction template, or legacy adapter is an input.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_scalar_workspace_pipeline as encoding
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/worker_read_native_entry_packer.hepta'
MAGIC = int.from_bytes(b'HIARLF01', 'little')
ENTRIES = ('read', 'read-store', 'cost', 'read-external')
LABELS = ('start', 'external', 'main', 'store', 'cost', 'matches',
          'different', 'same', 'main-mode', 'store-mode', 'cost-mode',
          'main-hole', 'store-hole', 'cost-hole', 'external-hole')
BAD = 0xffffffff
LIMIT = 1 << 20

PROGRAM = r'''
def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) <= 40 or length(s) > LIMIT or uint(s, 0) != MAGIC:
        return 4294967295
    prefix = carrier(o, 2)
    if prefix == BAD:
        return 4294967295
    if length(o) < prefix:
        return 4294967294
    i = 0
    while i < 176:
        store(o, i, 0)
        i = i + 1
    if carrier(o, 0) != prefix:
        return 4294967295
    i = 0
    while i < LABEL_COUNT:
        target = get(o, i * 8)
        if target < 176 or target >= prefix:
            return 4294967295
        i = i + 1
    if carrier(o, 1) != prefix:
        return 4294967295
    source_at = 40
    cursor = prefix
    role = 0
    while role < 4:
        begin = align_entry(o, cursor)
        amount = uint(s, 8 + role * 8)
        if amount == 0 or amount > length(s) - source_at or begin > length(o) or amount > length(o) - begin:
            return 4294967294
        hole = get(o, (11 + role) * 8)
        if hole <= 176 or hole + 4 > prefix or byte(o, hole - 1) != 233:
            return 4294967295
        write(o, hole, begin - hole - 4, 4)
        copy_bytes(s, o, source_at, begin, amount)
        source_at = source_at + amount
        cursor = begin + amount
        role = role + 1
    if source_at != length(s):
        return 4294967295
    elf_header(o, cursor)
    return cursor

def carrier(o:mutbuf, phase:u64) -> u64:
    at = mark(o, phase, 176, 0)
    at = instruction(o, phase, at, 11, 64, 0, 4, 16, 0, 2)
    at = transfer(o, phase, at, 2, 1, 1)
    # Every comparison owns the original argv[1], including its first byte.
    at = instruction(o, phase, at, 3, 64, 6, 4, 16, 16, 0)
    at = pointer(o, phase, at, 7, 8)
    at = transfer(o, phase, at, 17, 5, 4)
    at = instruction(o, phase, at, 10, 32, 0, 0, 16, 0, 0)
    at = transfer(o, phase, at, 5, 2, 1)
    at = instruction(o, phase, at, 3, 64, 6, 4, 16, 16, 0)
    at = pointer(o, phase, at, 7, 9)
    at = transfer(o, phase, at, 17, 5, 4)
    at = instruction(o, phase, at, 10, 32, 0, 0, 16, 0, 0)
    at = transfer(o, phase, at, 5, 3, 1)
    at = instruction(o, phase, at, 3, 64, 6, 4, 16, 16, 0)
    at = pointer(o, phase, at, 7, 10)
    at = transfer(o, phase, at, 17, 5, 4)
    at = instruction(o, phase, at, 10, 32, 0, 0, 16, 0, 0)
    at = transfer(o, phase, at, 5, 4, 1)
    at = mark(o, phase, at, 1)
    at = external_jump(o, phase, at, 14)
    at = mark(o, phase, at, 2)
    at = external_jump(o, phase, at, 11)
    at = mark(o, phase, at, 3)
    at = external_jump(o, phase, at, 12)
    at = mark(o, phase, at, 4)
    at = external_jump(o, phase, at, 13)
    at = mark(o, phase, at, 5)
    at = byte_memory(o, phase, at, 0, 0, 6)
    at = byte_memory(o, phase, at, 1, 0, 7)
    at = transfer(o, phase, at, 5, 6, 1)
    at = byte_test(o, phase, at, 0, 0)
    at = transfer(o, phase, at, 4, 7, 1)
    at = instruction(o, phase, at, 13, 64, 6, 0, 16, 0, 0)
    at = instruction(o, phase, at, 13, 64, 7, 0, 16, 0, 0)
    at = transfer(o, phase, at, 16, 5, 1)
    at = mark(o, phase, at, 6)
    at = instruction(o, phase, at, 8, 32, 0, 0, 16, 0, 0)
    at = return_instruction(o, phase, at)
    at = mark(o, phase, at, 7)
    at = instruction(o, phase, at, 2, 32, 0, 0, 16, 0, 1)
    at = return_instruction(o, phase, at)
    at = mark(o, phase, at, 8)
    at = mode_text(o, phase, at, 0)
    at = mark(o, phase, at, 9)
    at = mode_text(o, phase, at, 1)
    at = mark(o, phase, at, 10)
    at = mode_text(o, phase, at, 2)
    return at

def pointer(o:mutbuf, phase:u64, at:u64, reg:u64, label:u64) -> u64:
    if phase > 2 or at < 176 or at > 4089 or reg > 15 or label >= LABEL_COUNT:
        return BAD
    at = rex(o, phase, at, 64, reg, 0, 16)
    at = emit(o, phase, at, 141, 1)
    at = emit(o, phase, at, 5 | ((reg & 7) << 3), 1)
    displacement = 0
    if phase == 1:
        target = get(o, label * 8)
        if target < 176 or target >= 4096:
            return BAD
        displacement = target - at - 4
        if signed32(displacement) == 0:
            return BAD
    return emit(o, phase, at, displacement, 4)

def transfer(o:mutbuf, phase:u64, at:u64, kind:u64, label:u64, extent:u64) -> u64:
    if phase > 2 or at < 176 or at > 4091 or kind > 17 or label >= LABEL_COUNT:
        return BAD
    if (kind == 17 and extent != 4) or (kind != 17 and extent != 1):
        return BAD
    displacement = 0
    if phase == 1:
        target = get(o, label * 8)
        if target < 176 or target >= 4096:
            return BAD
        displacement = target - at - extent - 1
        if (extent == 1 and signed8(displacement, 64) == 0) or signed32(displacement) == 0:
            return BAD
    opcode = 112 + kind
    if kind == 16:
        opcode = 235
    if kind == 17:
        opcode = 232
    at = emit(o, phase, at, opcode, 1)
    return emit(o, phase, at, displacement, extent)

def byte_memory(o:mutbuf, phase:u64, at:u64, kind:u64, reg:u64, base:u64) -> u64:
    if kind > 1 or reg > 3 or base > 15:
        return BAD
    at = rex(o, phase, at, 32, reg, base, 16)
    opcode = choose(kind == 0, 138, 58)
    at = emit(o, phase, at, opcode, 1)
    return memory(o, phase, at, reg, base, 16, 0)

def byte_test(o:mutbuf, phase:u64, at:u64, left:u64, right:u64) -> u64:
    if left > 3 or right > 3:
        return BAD
    at = emit(o, phase, at, 132, 1)
    return emit(o, phase, at, 192 | (right << 3) | left, 1)

def return_instruction(o:mutbuf, phase:u64, at:u64) -> u64:
    return emit(o, phase, at, 195, 1)

def external_jump(o:mutbuf, phase:u64, at:u64, label:u64) -> u64:
    if label < 11 or label > 14 or mark(o, phase, at + 1, label) == BAD:
        return BAD
    at = emit(o, phase, at, 233, 1)
    return emit(o, phase, at, 0, 4)

def mark(o:mutbuf, phase:u64, at:u64, label:u64) -> u64:
    if phase > 2 or at < 176 or at >= 4096 or label >= LABEL_COUNT:
        return BAD
    if phase == 2:
        return at
    if length(o) < 176:
        return BAD
    current = get(o, label * 8)
    if phase == 0:
        if current != 0:
            return BAD
        write(o, label * 8, at, 8)
    else:
        if current != at:
            return BAD
    return at

def align_entry(o:mutbuf, at:u64) -> u64:
    aligned = ((at - 176 + 7) & 18446744073709551608) + 176
    while at < aligned and at < length(o):
        store(o, at, 0)
        at = at + 1
    return aligned

def copy_bytes(s:readbuf, o:mutbuf, src:u64, dest:u64, extent:u64) -> u64:
    i = 0
    while i < extent:
        store(o, dest + i, byte(s, src + i))
        i = i + 1
    return extent
'''


def source_program():
    # The retained encoder provides typed instruction rules, not machine bytes.
    names = ('instruction', 'rex', 'memory', 'signed32', 'signed8',
             'emit', 'get', 'uint', 'write', 'elf_header')
    nodes = ast.parse(encoding.SOURCE).body
    helpers = {n.name: ast.get_source_segment(encoding.SOURCE, n) for n in nodes}
    source = PROGRAM + '\n' + '\n\n'.join(helpers[name] for name in names)
    source += '\n\ndef mode_text(o:mutbuf, phase:u64, at:u64, mode:u64) -> u64:\n'
    for ordinal, value in enumerate((b'--worker-read\0', b'--own-store\0', b'--own-cost\0')):
        source += f'    if mode == {ordinal}:\n'
        for byte in value:
            source += f'        at = emit(o, phase, at, {byte}, 1)\n'
        source += '        return at\n'
    source += '    return BAD\n'
    constants = dict(BAD=BAD, MAGIC=MAGIC, LIMIT=LIMIT, LABEL_COUNT=len(LABELS))

    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node

    return ast.unparse(ast.fix_missing_locations(Expand().visit(ast.parse(source)))) + '\n'


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
                          'params': [builder.param(v) for v in builder.params],
                          'returns': [builder.returns],
                          'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'worker_read_native_entry_packer',
                                  'functions': functions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = render_assembly(document()).encode()
    path = ROOT / SOURCE
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit('Read native entry packer differs from its complete author')
    else:
        path.write_bytes(raw)
    print(json.dumps({'source': SOURCE, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}))


if __name__ == '__main__':
    main()
