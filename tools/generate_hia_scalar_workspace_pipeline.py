"""Author a five-owner native typed-module workspace product packer.

The development assembler only fixes the syscall/call carrier. HIA validates
and packs every actual native image. Public execution owns no host runtime.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path
import struct
import subprocess
import tempfile
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_core_workspace_json_cli import WORKSPACE_BYTES
from tools.generate_hia_scalar_workspace_projector import CONFIG, STATE_BYTES
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = 'tools/hia_scalar_workspace_pipeline.S'
PACKER = 'examples/hia_bootstrap/scalar_workspace_pipeline_packer.hepta'
MAGIC = int.from_bytes(b'HIATWP01', 'little')
ROLES = ('workspace', 'admission', 'projector', 'module', 'linker')
SOURCES = ('core_workspace_json.hepta', 'core_admission.hepta',
           'scalar_workspace_projector.hepta', 'scalar_module_object.hepta', 'elf_static_linker.hepta')
IMAGE_LIMIT = 1 << 20
BUNDLE_LIMIT = 5 * IMAGE_LIMIT + 4096
WIRE_LIMIT = 8 << 20
JSON_BYTES = 16 << 20
META = WIRE_LIMIT + 16
JSON_OFFSET = WIRE_LIMIT + 4096
FRAMES_OFFSET = JSON_OFFSET + JSON_BYTES
OBJECT_OFFSET = FRAMES_OFFSET + JSON_BYTES
LINK_OFFSET = OBJECT_OFFSET + IMAGE_LIMIT
FINAL_OFFSET = LINK_OFFSET + WIRE_LIMIT
WORK_OFFSET = FINAL_OFFSET + WIRE_LIMIT
CORE_STATE, CORE_ARENA = 64 << 20, 32 << 20
CORE_BYTES = CORE_STATE + CORE_ARENA
LINKER_STATE = 16 << 20
MAPPING_BYTES = WORK_OFFSET + max(CORE_BYTES, STATE_BYTES)


def template(*, root=ROOT):
    source = Path(root) / ADAPTER
    captured = source.read_bytes()
    constants = {name: globals()[name] for name in (
        'MAPPING_BYTES', 'META', 'WIRE_LIMIT', 'JSON_OFFSET', 'JSON_BYTES',
        'WORK_OFFSET', 'WORKSPACE_BYTES', 'CORE_BYTES', 'CORE_STATE', 'CORE_ARENA',
        'FRAMES_OFFSET', 'OBJECT_OFFSET', 'LINK_OFFSET', 'FINAL_OFFSET', 'IMAGE_LIMIT',
        'LINKER_STATE')}
    constants.update(PROJECTOR_BYTES=STATE_BYTES, PROJECTOR_CONFIG=CONFIG)
    with tempfile.TemporaryDirectory(prefix='hia-scalar-workspace-author-') as temporary:
        output = Path(temporary)
        obj, flat = output / 'carrier.o', output / 'carrier.bin'
        adapter = output / 'captured.S'
        adapter.write_bytes(captured)
        argv = ['as', '--64']
        for name, value in constants.items():
            argv += ['--defsym', name + '=' + str(value)]
        subprocess.run([*argv, str(adapter), '-o', str(obj)], check=True, capture_output=True, timeout=30)
        if 'R_X86_64' in subprocess.check_output(['objdump', '-r', str(obj)], text=True, timeout=30):
            raise ValueError('workspace carrier contains an unresolved relocation')
        symbols = {name: int(address, 16) for address, _, name in
                   (line.split() for line in subprocess.check_output(['nm', '-n', str(obj)], text=True, timeout=30).splitlines())}
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', str(obj), str(flat)], check=True, capture_output=True, timeout=30)
        raw = flat.read_bytes()
    if source.read_bytes() != captured:
        raise ValueError('workspace carrier changed during authoring')
    if symbols['_start'] != 0 or len(raw) + 176 > 4096:
        raise ValueError('workspace carrier is outside its fixed envelope')
    header = (b'\x7fELF\x02\x01\x01' + bytes(9)
              + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
              + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
              + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    holes = {name: 176 + symbols[name + '_hole'] for name in ROLES}
    for at in holes.values():
        if (header + raw)[at - 1:at + 4] != b'\xe8' + bytes(4):
            raise ValueError('workspace call site is not the fixed rel32 instruction')
    return header + raw, holes


def source_program():
    prefix, holes = template()
    text = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > {BUNDLE_LIMIT} or uint(s, 0) != {MAGIC} or uint(s, 8) != 5 or uint(s, 56) != 0:
        return 4294967295
    total = 64
    i = 0
    while i < 5:
        size = uint(s, 16 + i * 8)
        if size == 0 or size > 1048576:
            return 4294967295
        total = total + size
        i = i + 1
    if total != length(s):
        return 4294967295
    size = total - 64 + {len(prefix)}
    if size > {BUNDLE_LIMIT} or length(o) < size:
        return 4294967294
'''
    for at in range(0, len(prefix), 8):
        part = prefix[at:at + 8]
        if len(part) == 8:
            text += f'    write(o, {at}, {int.from_bytes(part, "little")}, 8)\n'
        else:
            for index, value in enumerate(part):
                text += f'    store(o, {at + index}, {value})\n'
    text += f'    write(o, 96, size, 8)\n    write(o, 104, size, 8)\n    offset = {len(prefix)}\n'
    for index, name in enumerate(ROLES):
        text += f'    write(o, {holes[name]}, offset - {holes[name] + 4}, 4)\n'
        text += f'    offset = offset + uint(s, {16 + index * 8})\n'
    text += f'''    i = 64
    while i < length(s):
        store(o, {len(prefix)} + i - 64, byte(s, i))
        i = i + 1
    return size

def uint(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def write(o:mutbuf, at:u64, value:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
'''
    return text


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'scalar_workspace_pipeline_packer', 'functions': functions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = render_assembly(document()).encode()
    target = ROOT / PACKER
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('scalar workspace pipeline packer source differs')
    else:
        target.write_bytes(raw)
    print(PACKER, len(raw))


if __name__ == '__main__':
    main()
