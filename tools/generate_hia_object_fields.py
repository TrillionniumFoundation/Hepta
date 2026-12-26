"""Author the four fixed ELF record layouts using only HIA byte stores.

This is a separate finite primitive family. It does not replace Python object
semantics, the ELF policy, the old 18-operation ABI, or any default selector.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'examples/hia_bootstrap/object_fields.hepta'
MAGIC = int.from_bytes(b'HIAFLD01', 'little')

SOURCE = r'''
def encode_fields(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 160:
        return 4294967295
    if read64(s, 0) != FRAME_MAGIC:
        return 4294967295
    mode = read64(s, 8)
    count = 0
    size = 0
    if mode == 1:
        count = 6
        size = 24
    else:
        if mode == 2:
            count = 3
            size = 24
        else:
            if mode == 3:
                count = 10
                size = 64
            else:
                if mode == 4:
                    count = 13
                    size = 64
                else:
                    return 4294967295
    if read64(s, 16) != count or read64(s, 152) != 0:
        return 4294967295
    if mode == 4:
        if read64(s, 24) != 16:
            return 4294967295
    else:
        if read64(s, 24) != 0 or read64(s, 32) != 0 or read64(s, 40) != 0:
            return 4294967295
    index = 0
    while index < 13:
        value = read64(s, 48 + index * 8)
        if index >= count:
            if value != 0:
                return 4294967295
        else:
            width = field_width(mode, index)
            if width < 8:
                if (value >> (width * 8)) != 0:
                    return 4294967295
        index = index + 1
    if length(o) < size or length(w) < 8:
        return 4294967293
    # All frame, range and capacity checks precede the first output effect.
    offset = 0
    if mode == 4:
        while offset < 16:
            store(o, offset, byte(s, 32 + offset))
            offset = offset + 1
    index = 0
    while index < count:
        width = field_width(mode, index)
        value = read64(s, 48 + index * 8)
        offset = write_le(o, offset, value, width)
        index = index + 1
    return offset

def field_width(mode:u64, index:u64) -> u64:
    if mode == 1:
        if index == 0:
            return 4
        if index == 1 or index == 2:
            return 1
        if index == 3:
            return 2
        return 8
    if mode == 2:
        return 8
    if mode == 3:
        if index == 0 or index == 1 or index == 6 or index == 7:
            return 4
        return 8
    if index == 2 or index == 6:
        return 4
    if index == 3 or index == 4 or index == 5:
        return 8
    return 2

def read64(s:readbuf, at:u64) -> u64:
    value = 0
    index = 0
    while index < 8:
        value = value | (byte(s, at + index) << (index * 8))
        index = index + 1
    return value

def write_le(o:mutbuf, at:u64, value:u64, width:u64) -> u64:
    index = 0
    while index < width:
        store(o, at + index, value & 255)
        value = value >> 8
        index = index + 1
    return at + width
'''


def source_program():
    return SOURCE.replace('FRAME_MAGIC', str(MAGIC))


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'object_fields', 'functions': functions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    arguments = parser.parse_args()
    raw = render_assembly(document()).encode()
    if arguments.check:
        if TARGET.read_bytes() != raw:
            raise SystemExit('committed object field HIA source differs')
    else:
        TARGET.write_bytes(raw)
    print(TARGET.name, len(raw))


if __name__ == '__main__':
    main()
