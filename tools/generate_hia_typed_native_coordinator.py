"""Author the separate fixed v6 coordinator container; never run user JSON here.

The retained Linux adapter is assembled only while authoring. The checked-in
HIA packer performs all runtime image copying/relocation. It is a new fixed
container, not a larger version of the old HIAWCP02 four-image profile.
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
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_core_json_cli import source_program as old_json_packer_source

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = 'tools/hia_typed_native_coordinator.S'
SOURCE = 'examples/hia_bootstrap/typed_native_coordinator_packer.hepta'
MAGIC = int.from_bytes(b'HIATCP06', 'little')
HEADER_BYTES = 128
IMAGE_LIMIT = 1 << 20
NOMINAL_LIMIT = 8 << 20
CONTAINER_LIMIT = (14 << 20) + (64 << 10)
ROLES = ('facts', 'types', 'functions', 'materializer', 'exports', 'primitive')
SYMBOLS = tuple(name + '_call_hole' for name in ROLES) + ('nominal_address_hole', 'nominal_length_hole')


def elf_header():
    # Same closed static ET_EXEC+non-executable-stack envelope as native_filter.
    return (b'\x7fELF\x02\x01\x01' + bytes(9)
        + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
        + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16))


def author_adapter(directory, source):
    """Bounded authoring-only as/readelf/nm/objcopy, no produced code execution."""
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    path = directory / 'coordinator.S'
    path.write_bytes(source)
    commands = (
        ('assemble', ['/usr/bin/prlimit', '--cpu=10:10', '--as=268435456:268435456',
            '--stack=8388608:8388608', '--fsize=1048576:1048576', '--core=0:0', '--',
            '/usr/bin/as', '--64', '-o', 'coordinator.o', 'coordinator.S']),
        ('relocations', ['/usr/bin/readelf', '-r', 'coordinator.o']),
        ('symbols', ['/usr/bin/nm', '--target=elf64-x86-64', '-n', 'coordinator.o']),
        ('text', ['/usr/bin/objcopy', '-O', 'binary', '-j', '.text', 'coordinator.o', 'coordinator.text.bin']),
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
        raise ValueError('fixed adapter has an unresolved ELF relocation')
    symbols = {}
    for line in (directory / 'symbols.stdout').read_bytes().splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[1] in (b'T', b't'):
            symbols[fields[2].decode('ascii')] = int(fields[0], 16)
    raw = (directory / 'coordinator.text.bin').read_bytes()
    holes = tuple(symbols[name] for name in SYMBOLS)
    if not raw or len(raw) >= 65536 - 176 or symbols.get('_start') != 0 or len(set(holes)) != 8:
        raise ValueError('invalid fixed coordinator adapter size or holes')
    prefixes = (b'\xe8',) * 6 + (b'\x48\x8d\x35', b'\xba')
    for hole, prefix in zip(holes, prefixes, strict=True):
        if not len(prefix) <= hole <= len(raw)-4 or raw[hole-len(prefix):hole+4] != prefix + bytes(4):
            raise ValueError('fixed adapter hole does not have its declared instruction')
    if path.read_bytes() != source:
        raise ValueError('authoring adapter source changed')
    return raw, holes, observations


def packer_source(adapter, holes):
    prefix = elf_header() + adapter
    body = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < {HEADER_BYTES} or length(s) > {CONTAINER_LIMIT}:
        return 4294967295
    if read_word(s, 0) != {MAGIC} or read_word(s, 8) != 6 or read_word(s, 16) != 7 or read_word(s, 24) != 4:
        return 4294967295
'''
    for i, role in enumerate(ROLES):
        body += f'    {role} = read_word(s, {32+i*8})\n'
        body += f'    if {role} == 0 or {role} > {IMAGE_LIMIT}:\n        return 4294967295\n'
    body += f'''    nominal = read_word(s, 80)
    if nominal <= 176 or nominal > {NOMINAL_LIMIT}:
        return 4294967295
'''
    for at in range(88, 128, 8):
        body += f'    if read_word(s, {at}) != 0:\n        return 4294967295\n'
    total = ' + '.join(ROLES)
    body += f'''    nominal_at = {HEADER_BYTES} + {total}
    if length(s) != nominal_at + nominal:
        return 4294967295
    if read_word(s, nominal_at) != {int.from_bytes(b'\x7fELF\x02\x01\x01\0', 'little')} or read_word(s, nominal_at + 16) != {2 + (62 << 16) + (1 << 32)}:
        return 4294967295
    size = {len(prefix)} + {total} + nominal
    if size > {CONTAINER_LIMIT} or length(o) < size:
        return 4294967294
'''
    chunks = [prefix[i:i+1024] for i in range(0, len(prefix), 1024)]
    for i in range(len(chunks)):
        body += f'    template_{i}(o)\n'
    body += '    put_word(o, 96, size)\n    put_word(o, 104, size)\n'
    running = []
    for role, hole in zip(ROLES, holes[:6], strict=True):
        expr = str(len(adapter) - hole - 4)
        if running: expr += ' + ' + ' + '.join(running)
        body += f'    put_four(o, {176+hole}, {expr})\n'
        running.append(role)
    body += f'    put_four(o, {176+holes[6]}, {len(adapter)-holes[6]-4} + {total})\n'
    body += f'    put_four(o, {176+holes[7]}, nominal)\n'
    body += f'''    i = {HEADER_BYTES}
    while i < length(s):
        store(o, {len(prefix)} + i - {HEADER_BYTES}, byte(s, i))
        i = i + 1
    return size
'''
    # Split literal construction to preserve the compiler's per-function SSA
    # and instruction bounds; no bound in the compiler or owner is increased.
    for i, chunk in enumerate(chunks):
        body += f'\ndef template_{i}(o:mutbuf) -> u64:\n'
        for at in range(0, len(chunk), 8):
            piece = chunk[at:at+8]; offset = i*1024+at
            if len(piece) == 8:
                body += f'    put_word(o, {offset}, {int.from_bytes(piece, "little")})\n'
            else:
                for n, byte in enumerate(piece): body += f'    store(o, {offset+n}, {byte})\n'
        body += '    return 0\n'
    helpers = old_json_packer_source()
    return body + helpers[helpers.index('\ndef read_word('):]


def binding_declaration(source, adapter, holes):
    payload = struct.pack('<32s32s9Q', sha256(source).digest(), sha256(adapter).digest(), len(adapter), *holes)
    return {'name': 'adapter_binding', 'params': [], 'returns': [], 'effects': [], 'entry': 'entry',
        'blocks': [{'id': 'entry', 'params': [], 'ops': [
            {'op': 'const', 'args': [], 'attrs': {'value': word}, 'out': [{'name': 'word'+str(i), 'type': 'u64'}]}
            for i, word in enumerate(struct.unpack('<17Q', payload))], 'term': {'op': 'ret', 'values': []}}]}


def document(adapter_source, adapter, holes):
    nodes = ast.parse(packer_source(adapter, holes)).body
    names = {node.name: 'f'+str(i) for i,node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read','write','trap'], 'entry': 'b0', 'blocks': builder.blocks})
    doc = compact_authoring_cfg({'schema':'hepta.hia.program.v8', 'module':'typed_native_coordinator_packer', 'functions':functions})
    doc['functions'].append(binding_declaration(adapter_source, adapter, holes))
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--author-output', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    source = (ROOT / ADAPTER).read_bytes()
    adapter, holes, commands = author_adapter(args.author_output, source)
    doc = document(source, adapter, holes)
    raw = render_assembly(doc).encode('ascii')
    counts = {'functions':len(doc['functions']), 'blocks':sum(len(f['blocks']) for f in doc['functions']),
              'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
              'max_function_blocks':max(len(f['blocks']) for f in doc['functions'])}
    if (len(raw) > IMAGE_LIMIT or counts['functions']>128 or counts['blocks']>1536 or
            counts['operations']>8192 or counts['max_function_blocks']>256):
        raise ValueError('new packer exceeds unchanged compiler source or function/CFG limits')
    target=ROOT/SOURCE
    if args.check:
        if target.read_bytes()!=raw:raise ValueError('retained HIA coordinator packer differs')
    else:
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    report={'schema':'hepta.hia.typed-native-coordinator-authoring.v1','native_product_executions':0,
        'source_bytes':len(raw),'source_sha256':sha256(raw).hexdigest(),'counts':counts,
        'adapter_source_bytes':len(source),'adapter_source_sha256':sha256(source).hexdigest(),
        'adapter_bytes':len(adapter),'adapter_sha256':sha256(adapter).hexdigest(),'holes':dict(zip(SYMBOLS,holes)),
        'compiler_caps_unchanged':True,'container_profile_is_new':True,'container_cap':CONTAINER_LIMIT,
        'host_assembler_authoring_only':commands}
    (args.author_output/'RESULT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('source_bytes','source_sha256','counts','adapter_bytes','native_product_executions')}))


if __name__=='__main__':main()
