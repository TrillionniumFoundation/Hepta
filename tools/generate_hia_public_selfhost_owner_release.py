"""Author the source-bound complete public native container and release DAG.

Assembly is restricted to development-time byte authoring. Native release
uses the checked-in HIA packer and independently compares every output byte.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_native_filter import bind_adapter
from tools.generate_hia_typed_native_coordinator import elf_header
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
OWNER = 'examples/hia_bootstrap/core_public_selfhost_owner.hepta'
PACKER = 'examples/hia_bootstrap/core_public_selfhost_owner_packer.hepta'
ADAPTER = 'tools/hia_public_selfhost_owner.S'
RECIPE = 'examples/hia_bootstrap/release_stage_public_selfhost.hiastd'
PRODUCT = 'hia-public-selfhost-native'
PRODUCT_MANIFEST = PRODUCT + '.json'
MAGIC = b'HIAPOK01'
HEADER_BYTES = 192
IMAGE_LIMIT = 1 << 20
PUBLIC_LIMIT = 2 << 20
CONTAINER_LIMIT = 8 << 20
SYMBOLS = ('owner_call_hole', 'public_address_hole', 'public_length_hole',
    'nominal_address_hole', 'nominal_length_hole', 'binding_address_hole')
SIGNATURES = (b'\xe8', b'\x48\x8d\x35', b'\xba', b'\x48\x8d\x35', b'\xba', b'\x48\x8d\x35')


def author_adapter(directory, source):
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    path = directory / 'owner.S'
    path.write_bytes(source)
    commands = (
        ('assemble', ['/usr/bin/prlimit', '--cpu=10:10', '--as=268435456:268435456',
            '--stack=8388608:8388608', '--fsize=1048576:1048576', '--core=0:0', '--',
            '/usr/bin/as', '--64', '-o', 'owner.o', 'owner.S']),
        ('relocations', ['/usr/bin/readelf', '-r', 'owner.o']),
        ('symbols', ['/usr/bin/nm', '--target=elf64-x86-64', '-n', 'owner.o']),
        ('text', ['/usr/bin/objcopy', '-O', 'binary', '-j', '.text', 'owner.o', 'owner.text.bin']),
    )
    observations = {}
    for label, command in commands:
        result = subprocess.run(command, input=b'', capture_output=True, cwd=directory,
            env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'}, timeout=20)
        (directory / (label + '.stdout')).write_bytes(result.stdout)
        (directory / (label + '.stderr')).write_bytes(result.stderr)
        observations[label] = {'argv': command, 'returncode': result.returncode,
            'stdout_sha256': sha256(result.stdout).hexdigest(), 'stderr_sha256': sha256(result.stderr).hexdigest()}
        (directory / 'AUTHORING-COMMANDS.json').write_text(json.dumps(observations, indent=2) + '\n')
        result.check_returncode()
    if (directory / 'relocations.stdout').read_bytes().strip() != b'There are no relocations in this file.':
        raise ValueError('fixed owner adapter has an unresolved ELF relocation')
    symbols = {}
    for line in (directory / 'symbols.stdout').read_bytes().splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[1] in (b'T', b't'):
            symbols[fields[2].decode('ascii')] = int(fields[0], 16)
    raw = (directory / 'owner.text.bin').read_bytes()
    holes = tuple(symbols[name] for name in SYMBOLS)
    if not raw or len(raw) >= 65536 - 176 or symbols.get('_start') != 0 or len(set(holes)) != len(SYMBOLS):
        raise ValueError('invalid fixed owner adapter size or holes')
    for hole, prefix in zip(holes, SIGNATURES, strict=True):
        if not len(prefix) <= hole <= len(raw) - 4 or raw[hole - len(prefix):hole + 4] != prefix + bytes(4):
            raise ValueError('fixed owner adapter patch is not its declared instruction')
    if path.read_bytes() != source:
        raise ValueError('fixed owner source changed while authoring')
    return raw, holes, observations


def packer_source(adapter, holes):
    prefix = elf_header() + adapter
    code = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < {HEADER_BYTES} or length(s) > {CONTAINER_LIMIT}:
        return 4294967295
    if read_word(s, 0) != {int.from_bytes(MAGIC, 'little')} or read_word(s, 8) != 1 or read_word(s, 16) != 3:
        return 4294967295
    owner = read_word(s, 24)
    public = read_word(s, 32)
    nominal = read_word(s, 40)
    if owner == 0 or owner > {IMAGE_LIMIT} or public <= 176 or public > {PUBLIC_LIMIT} or nominal <= 176 or nominal > {CONTAINER_LIMIT}:
        return 4294967295
    if read_word(s, 48) != 0 or read_word(s, 56) != 0 or length(s) != {HEADER_BYTES} + owner + public + nominal:
        return 4294967295
    i = 0
    compiler = 0
    contract = 0
    while i < 64:
        if byte(s, 64 + i) != byte(s, 128 + i):
            return 4294967295
        if i < 32:
            compiler = compiler | byte(s, 64 + i)
        else:
            contract = contract | byte(s, 64 + i)
        i = i + 1
    if compiler == 0 or contract == 0:
        return 4294967295
    public_at = {HEADER_BYTES} + owner
    nominal_at = public_at + public
    if child(s, public_at, public) == False or child(s, nominal_at, nominal) == False:
        return 4294967295
    size = {len(prefix)} + owner + public + nominal + 128
    if size > {CONTAINER_LIMIT} or length(o) < size:
        return 4294967294
'''
    chunks = [prefix[i:i + 1024] for i in range(0, len(prefix), 1024)]
    for index in range(len(chunks)):
        code += f'    template_{index}(o)\n'
    code += '    put_word(o, 96, size)\n    put_word(o, 104, size)\n'
    patches = ('0', 'owner', None, 'owner + public', None, 'owner + public + nominal')
    for index, (hole, preceding) in enumerate(zip(holes, patches, strict=True)):
        value = 'public' if index == 2 else 'nominal' if index == 4 else f'{len(adapter) - hole - 4} + {preceding}'
        code += f'    put_four(o, {176 + hole}, {value})\n'
    code += f'''    i = {HEADER_BYTES}
    while i < length(s):
        store(o, {len(prefix)} + i - {HEADER_BYTES}, byte(s, i))
        i = i + 1
    i = 0
    while i < 128:
        store(o, size - 128 + i, byte(s, 64 + i))
        i = i + 1
    return size

def child(s:readbuf, at:u64, n:u64) -> bool:
    if read_word(s, at) != {int.from_bytes(b'\x7fELF\x02\x01\x01\0', 'little')} or read_word(s, at + 8) != 0:
        return False
    if read_word(s, at + 16) != {2 + (62 << 16) + (1 << 32)} or read_word(s, at + 24) != 4194480:
        return False
    if read_word(s, at + 32) != 64 or read_word(s, at + 40) != 0 or read_word(s, at + 48) != {64 << 32 | 56 << 48}:
        return False
    if read_word(s, at + 56) != 2 or read_word(s, at + 64) != {1 + (5 << 32)}:
        return False
    if read_word(s, at + 72) != 0 or read_word(s, at + 80) != 4194304 or read_word(s, at + 88) != 4194304:
        return False
    if read_word(s, at + 96) != n or read_word(s, at + 104) != n or read_word(s, at + 112) != 4096:
        return False
    if read_word(s, at + 120) != {0x6474e551 + (6 << 32)} or read_word(s, at + 128) != 0 or read_word(s, at + 136) != 0:
        return False
    return read_word(s, at + 144) == 0 and read_word(s, at + 152) == 0 and read_word(s, at + 160) == 0 and read_word(s, at + 168) == 16
'''
    for index, chunk in enumerate(chunks):
        code += f'\ndef template_{index}(o:mutbuf) -> u64:\n'
        for at in range(0, len(chunk), 8):
            piece = chunk[at:at + 8]
            offset = index * 1024 + at
            if len(piece) == 8:
                code += f'    put_word(o, {offset}, {int.from_bytes(piece, "little")})\n'
            else:
                for byte_index, value in enumerate(piece):
                    code += f'    store(o, {offset + byte_index}, {value})\n'
        code += '    return 0\n'
    code += '''
def read_word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def put_four(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
'''
    return code


def document(source, adapter, holes):
    nodes = ast.parse(packer_source(adapter, holes)).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total, functions = total_scalar_functions(nodes), []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'], 'entry': 'b0', 'blocks': builder.blocks})
    doc = compact_authoring_cfg({'schema': 'hepta.hia.program.v8', 'module': 'core_public_selfhost_owner_packer', 'functions': functions})
    return bind_adapter(doc, source, adapter, holes)


def expected_container(adapter, holes, owner, public, nominal, bindings):
    if len(bindings) != 128:
        raise ValueError('both compiler/contract identities are required')
    prefix = bytearray(elf_header() + adapter)
    result = prefix + owner + public + nominal + bindings
    struct.pack_into('<2Q', result, 96, len(result), len(result))
    values = (len(prefix), len(prefix) + len(owner), len(public),
        len(prefix) + len(owner) + len(public), len(nominal), len(result) - 128)
    for index, (hole, value) in enumerate(zip(holes, values, strict=True)):
        at = 176 + hole
        struct.pack_into('<I', result, at, value if index in (2, 4) else value - at - 4)
    return bytes(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--author-output', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    source = (ROOT / ADAPTER).read_bytes()
    adapter, holes, commands = author_adapter(args.author_output, source)
    doc = document(source, adapter, holes)
    raw = render_assembly(doc).encode('ascii')
    counts = {'functions': len(doc['functions']), 'blocks': sum(len(f['blocks']) for f in doc['functions']),
        'operations': sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
        'max_function_blocks': max(len(f['blocks']) for f in doc['functions'])}
    if len(raw) > IMAGE_LIMIT or counts['functions'] > 128 or counts['blocks'] > 1536 or counts['operations'] > 8192 or counts['max_function_blocks'] > 256:
        raise ValueError('owner packer exceeds the original compiler bounds')
    target = ROOT / PACKER
    if args.check:
        if target.read_bytes() != raw:
            raise ValueError('retained public owner packer differs')
    else:
        target.write_bytes(raw)
    report = {'source': PACKER, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'counts': counts,
        'adapter_source_sha256': sha256(source).hexdigest(), 'adapter_bytes': len(adapter),
        'adapter_sha256': sha256(adapter).hexdigest(), 'holes': dict(zip(SYMBOLS, holes)),
        'authoring_commands': commands, 'whole_cold_qualified': False, 'default_native_owner_installed': False}
    (args.author_output / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ('source', 'bytes', 'sha256', 'counts', 'adapter_bytes')}, sort_keys=True))


if __name__ == '__main__':
    main()
