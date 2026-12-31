"""Read the complete, source-bound layouts for the six installed launchers.

This module executes the declared packer in the Core VM only to recover its
constant layout. Every recovered byte is independently checked against the
retained platform digest or the original adapter declaration. It never runs
an ELF, substitutes an installed subject, or grants native qualification.
"""
from __future__ import annotations

from hashlib import sha1, sha256
import json
import re
import struct

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import hia_native_worker_capsule_roles as roles

MODEL = 'docs/HIA_CURRENT_WORKER_LAUNCHERS.json'
SOURCE_AUTHORITY_SHA256 = 'bcbf2722db606f6decbbc4413cb46797c7949b901a6d8c9996b7f9385e1484fd'
ROLE_SOURCE = 'tools/hia_native_worker_capsule_roles.py'
KINDS = ('read', 'readonly', 'native', 'evaluate-replay', 'evaluate-intake', 'evaluate-full')
PROGRAMS = 'examples/hia_bootstrap/'
FLOW = 'tools/hia_worker_flow_syscalls.S'
PORTS = 'tools/hia_worker_descriptor_ports.S'
PEERS = 'tools/hia_worker_peer_ports.S'
LAUNCHER = 'tools/hia_worker_launcher_ports.S'
FLOW_PACKER = PROGRAMS + 'worker_launcher_flow_packer.hepta'
FLOW_MAGIC = int.from_bytes(b'HIADPK01', 'little')
IMAGE_LIMIT = 1 << 20
HEADER_BYTES = 176
MODEL_KEYS = {
    'schema', 'historical_commit', 'current_role_source', 'sources', 'kinds',
    'role_order_relation', 'read_platforms', 'flow_adapter', 'bounds', 'qualified',
}
BOUNDS = {
    'source_bytes': 64 << 20, 'image_bytes': IMAGE_LIMIT,
    'flow_input_bytes': IMAGE_LIMIT, 'recipe_bytes': 1 << 20,
    'nodes': 8192, 'handles': 2048, 'source_roles': 384,
}


def _pairs(values):
    result = {}
    for name, value in values:
        if name in result:
            raise ValueError('duplicate launcher source authority field')
        result[name] = value
    return result


def source_names():
    result = {FLOW, PORTS, PEERS, LAUNCHER, FLOW_PACKER}
    for kind in KINDS:
        label = kind.replace('-', '_')
        result.add(PROGRAMS + 'worker_' + label + '_capsule.hepta')
        if kind in ('read', 'readonly'):
            result.add(PROGRAMS + 'agent_' + kind + '_launcher_packer.hepta')
        else:
            result.add(PROGRAMS + ('worker_launcher_flow.hepta' if kind == 'native'
                                  else 'worker_' + label + '_launcher.hepta'))
    return tuple(sorted(result))


def admit_model(captured):
    if any(name not in captured for name in (*source_names(), MODEL, ROLE_SOURCE)):
        raise ValueError('complete launcher source domain required')
    raw = captured[MODEL]
    if (type(raw) is not bytes or not 0 < len(raw) <= 1 << 20
            or sha256(raw).hexdigest() != SOURCE_AUTHORITY_SHA256):
        raise ValueError('launcher source authority extent differs')
    model = json.loads(raw, object_pairs_hook=_pairs)
    if (type(model) is not dict or set(model) != MODEL_KEYS
            or model['schema'] != 'hepta.hia.current-worker-launcher-source-authority.v1'
            or model['historical_commit'] != 'ce8a38df1f242d2edd655f60a881c7651f010faf'
            or model['current_role_source'] != ROLE_SOURCE
            or model['qualified'] is not False or model['bounds'] != BOUNDS
            or type(model['sources']) is not dict or set(model['sources']) != set(source_names())
            or type(model['kinds']) is not dict or set(model['kinds']) != set(KINDS)
            or type(model['read_platforms']) is not dict or set(model['read_platforms']) != {'read', 'readonly'}):
        raise ValueError('closed launcher source authority differs')
    for name, spec in model['sources'].items():
        if (type(spec) is not dict or set(spec) != {'bytes', 'sha256', 'blob'}
                or type(spec['bytes']) is not int or not 0 < spec['bytes'] <= 64 << 20
                or not re.fullmatch('[0-9a-f]{64}', str(spec['sha256']))
                or not re.fullmatch('[0-9a-f]{40}', str(spec['blob']))
                or type(captured[name]) is not bytes or len(captured[name]) != spec['bytes']
                or sha256(captured[name]).hexdigest() != spec['sha256']
                or sha1(b'blob ' + str(len(captured[name])).encode() + b'\0'
                        + captured[name]).hexdigest() != spec['blob']):
            raise ValueError('complete launcher source differs: ' + name)
    for kind in KINDS:
        spec = model['kinds'][kind]
        label = kind.replace('-', '_')
        expected = {
            'output': 'hia-agent-' + kind + '-launcher',
            'authority': PROGRAMS + 'worker_' + label + '_capsule.hepta',
            'policy': None if kind in ('read', 'readonly') else PROGRAMS + (
                'worker_launcher_flow.hepta' if kind == 'native' else 'worker_' + label + '_launcher.hepta'),
            'packer': PROGRAMS + ('agent_' + kind + '_launcher_packer.hepta'
                                 if kind in ('read', 'readonly') else 'worker_launcher_flow_packer.hepta'),
        }
        current = roles.checked_roles(kind)
        if (type(spec) is not dict or set(spec) != {*expected, 'role_count', 'ordered_roles_sha256'}
                or any(spec[key] != value for key, value in expected.items())
                or type(spec['role_count']) is not int or spec['role_count'] != len(current)
                or spec['ordered_roles_sha256'] != sha256(json.dumps(
                    list(current), separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()):
            raise ValueError('current ordered launcher roles or kind differ: ' + kind)
    return model


def elf_header():
    return (b'\x7fELF\x02\x01\x01' + bytes(9)
            + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
            + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
            + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16))


def adapter_source(captured):
    flow = captured[FLOW] + b'\n' + captured[LAUNCHER]
    flow = flow.replace(b'call hia_worker_', b'call .Lhia_worker_')
    ports = captured[PORTS] + b'\n.text\n' + captured[PEERS]
    ports = ports.replace(b'call hia_worker_', b'call .Lhia_worker_')
    ports = re.sub(br'(?m)^\.section \.note\.GNU-stack[^\n]*$', b'.text', ports)
    ports = re.sub(br'^(hia_worker_[a-z_]+):$', br'\1:\n.L\1:', ports, flags=re.MULTILINE)
    ports = ports.replace(b'.section .rodata', b'.text')
    return (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
            b'.equ WORKER_ARTIFACT, 1\n.equ WORKER_LAUNCHER, 1\n' + flow + b'\n' + ports)


def _binding_declaration(words):
    return {'name': 'adapter_binding', 'params': [], 'returns': [], 'effects': [], 'entry': 'entry',
            'blocks': [{'id': 'entry', 'params': [],
                        'ops': [{'op': 'const', 'args': [], 'attrs': {'value': value},
                                 'out': [{'name': f'word{index}', 'type': 'u64'}]}
                                for index, value in enumerate(words)],
                        'term': {'op': 'ret', 'values': []}}]}


def adapter_binding(packer, source):
    parsed = assemble_program(packer).as_dict()
    records = [fn for fn in parsed['functions'] if fn['name'] == 'adapter_binding']
    if len(records) != 1:
        raise ValueError('one original adapter binding required')
    record = records[0]
    try:
        words = tuple(op['attrs']['value'] for op in record['blocks'][0]['ops'])
        if any(type(word) is not int or not 0 <= word < 1 << 64 for word in words):
            raise ValueError('adapter binding word differs')
        wire = struct.pack('<11Q', *words)
    except (KeyError, IndexError, TypeError, struct.error) as exc:
        raise ValueError('original adapter binding shape differs') from exc
    if record != _binding_declaration(words):
        raise ValueError('original adapter declaration differs')
    source_sha, adapter_sha, size, first, second = struct.unpack('<32s32s3Q', wire)
    if (source_sha != sha256(source).digest() or not 0 < size < IMAGE_LIMIT
            or first == second or any(not 0 < at <= size - 4 for at in (first, second))):
        raise ValueError('adapter source or two original relocations differ')
    return source_sha, adapter_sha, size, (first, second)


def vm_pack(source, frame, capacity):
    """Bounded source-layout evaluation; returned bytes are never executed."""
    if (type(source) is not bytes or type(frame) is not bytes or type(capacity) is not int
            or not 0 < len(source) <= 64 << 20 or len(frame) > IMAGE_LIMIT + 8
            or not 0 <= capacity <= IMAGE_LIMIT + 16384):
        raise ValueError('source-layout VM input extent differs')
    program = assemble_program(source)
    machine = _Machine(program, 50_000_000, 64 << 20, None, 256)
    input_owner = _Owner(-1, bytearray(frame))
    output_owner = _Owner(-2, bytearray([205]) * capacity)
    work_owner = _Owner(-3, bytearray())
    code = machine.invoke(program.as_dict()['functions'][0], [
        _View(input_owner, False), _View(output_owner, True), _View(work_owner, True)])[0]
    if bytes(input_owner.data) != frame or work_owner.data:
        raise ValueError('source-layout VM changed input or workspace')
    return code, bytes(output_owner.data)


def templates(captured, model):
    answer = {}
    for kind, size, digest, magic in (
            ('read', 6192, '3f0463c32d607c007e3367662f0f813df604bf95ae5dd3aadf1dfa90edf3f8b2', b'HIARLK01'),
            ('readonly', 10624, '9ed4eaee5ecd255df7bc81df34d586a3238661188b1ed72f9d12d2a1882920af', b'HIADLK01')):
        spec = model['read_platforms'][kind]
        if spec != {'magic': magic.decode(), 'bytes': size, 'sha256': digest}:
            raise ValueError('original read platform contract differs')
        sample = b'opaque-authority-image'
        count = HEADER_BYTES + size + len(sample)
        code, output = vm_pack(captured[model['kinds'][kind]['packer']], magic + sample, count + 16)
        header = bytearray(elf_header());struct.pack_into('<2Q', header, 96, count, count)
        platform = output[HEADER_BYTES:HEADER_BYTES + size]
        if (code != count or output[:HEADER_BYTES] != header or len(platform) != size
                or sha256(platform).hexdigest() != digest
                or output[HEADER_BYTES + size:count] != sample
                or output[count:] != bytes([205]) * 16):
            raise ValueError('complete read platform, ELF or authority extent differs')
        answer[kind] = (elf_header() + platform, {})
    source = adapter_source(captured)
    source_sha, stub_sha, size, holes = adapter_binding(captured[FLOW_PACKER], source)
    if model['flow_adapter'] != {'source_sha256': source_sha.hex(), 'sha256': stub_sha.hex(),
                                 'bytes': size, 'holes': list(holes)}:
        raise ValueError('complete source/adapter binding differs')
    policy, authority = b'opaque-flow-image', b'opaque-authority-image'
    frame = struct.pack('<3Q', FLOW_MAGIC, len(policy), len(authority)) + policy + authority
    count = HEADER_BYTES + size + len(policy) + len(authority)
    code, output = vm_pack(captured[FLOW_PACKER], frame, count + 16)
    header = bytearray(elf_header());struct.pack_into('<2Q', header, 96, count, count)
    stub = bytearray(output[HEADER_BYTES:HEADER_BYTES + size])
    if (code != count or output[:HEADER_BYTES] != header
            or output[HEADER_BYTES + size:count] != policy + authority
            or output[count:] != bytes([205]) * 16):
        raise ValueError('complete flow ELF or two application images differ')
    for at, offset in zip(holes, (0, len(policy)), strict=True):
        if stub[at - 1:at + 4] != b'\xe8' + struct.pack('<i', size + offset - at - 4):
            raise ValueError('original flow relocation differs')
        stub[at:at + 4] = bytes(4)
    if sha256(stub).digest() != stub_sha:
        raise ValueError('complete original flow adapter bytes differ')
    prefix = elf_header() + bytes(stub)
    offsets = dict(zip(('policy', 'authority'), (HEADER_BYTES + at for at in holes), strict=True))
    for kind in KINDS[2:]:
        answer[kind] = (prefix, offsets.copy())
    return answer
