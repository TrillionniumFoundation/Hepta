"""Author the finite native formatter for the typed coordinator's two manifests.

The release DAG supplies SHA256 values computed by its native hash operation,
the six image lengths, and the same invocation's complete nominal executable.
This HIA program owns canonical JSON emission. It neither grants qualification
nor accepts a template, path, schema, or executable selected by a caller.
"""
from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_nominal_program_native import (
    PROFILE as NOMINAL_PROFILE, SCHEMA as NOMINAL_SCHEMA,
    SOURCE_FILES as NOMINAL_SOURCES,
)
from hepta.hia_typed_native_coordinator import (
    ADAPTER, PACKER, PROFILE, ROLE_SOURCES, ROLES, WORKSPACE_SCHEMA,
)
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = 'examples/hia_bootstrap/'
SOURCE = PROGRAMS + 'typed_native_coordinator_manifest.hepta'
RECIPE = PROGRAMS + 'release_stage_typed_coordinator_v6.hiastd'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PRODUCT_SCHEMA = 'hepta.hia.typed-native-coordinator-product.v1'
PRODUCT = 'hia-typed-workspace'
PRODUCT_MANIFEST = PRODUCT + '.json'
NOMINAL_MANIFEST = PRODUCT + '-nominal.json'
NOMINAL_PRODUCT = 'hia-nominal-constructor'
NATIVE_HELPERS = tuple(PROGRAMS + name for name in (
    'selfhost.hepta', 'source_native_filter_pack.hepta',
    'native_controller_filter_packer.hepta',
))
PRODUCT_SOURCES = tuple(sorted({
    *ROLE_SOURCES.values(), *NOMINAL_SOURCES, PACKER, ADAPTER,
    AUTHORITY, SOURCE, RECIPE, *NATIVE_HELPERS,
}))
MAGIC = b'HIATCM01'
HEADER_BYTES = 48
COMPILER_AT, COLD_AT, AUTHORITY_AT, CONTRACT_AT = 48, 80, 112, 144
EXECUTABLE_SIZE_AT, EXECUTABLE_HASH_AT = 176, 184
NOMINAL_SIZE_AT, NOMINAL_HASH_AT = 216, 224
PACKER_HASH_AT, NOMINAL_MANIFEST_HASH_AT = 256, 288
ROLES_AT, ROLE_BYTES = 320, 40
SOURCE_DIGESTS_AT = ROLES_AT + len(ROLES) * ROLE_BYTES
FRAME_BYTES = SOURCE_DIGESTS_AT + len(PRODUCT_SOURCES) * 32
OUTPUT_BYTES = 32768


@dataclass(frozen=True)
class Field:
    kind: str
    offset: int


def source_digest(path):
    return Field('hex', SOURCE_DIGESTS_AT + 32 * PRODUCT_SOURCES.index(path))


def manifest_templates():
    """Two closed structures; all variable values reference a fixed wire slot."""
    nominal = {
        'schema': NOMINAL_SCHEMA, 'profile': NOMINAL_PROFILE,
        'executable_path': NOMINAL_PRODUCT,
        'executable_bytes': Field('number', NOMINAL_SIZE_AT),
        'executable_sha256': Field('hex', NOMINAL_HASH_AT),
        'compiler_sha256': Field('hex', COMPILER_AT),
        'cold_report_sha256': Field('hex', COLD_AT),
        'source_sha256': {name: source_digest(name) for name in NOMINAL_SOURCES},
    }
    roles = {}
    for index, (role, _, schema) in enumerate(ROLES):
        roles[role] = {
            'schema': schema, 'source_path': ROLE_SOURCES[role],
            'source_sha256': source_digest(ROLE_SOURCES[role]),
            'image_bytes': Field('number', ROLES_AT + index * ROLE_BYTES),
            'image_sha256': Field('hex', ROLES_AT + index * ROLE_BYTES + 8),
            'offset': Field('role_offset', index),
        }
    product = {
        'schema': PRODUCT_SCHEMA, 'profile': PROFILE,
        'workspace_schema': WORKSPACE_SCHEMA, 'nominal_profile': 4,
        'compiler_sha256': Field('hex', COMPILER_AT),
        'cold_report_sha256': Field('hex', COLD_AT),
        'source_authority_sha256': Field('hex', AUTHORITY_AT),
        'source_contract_sha256': Field('hex', CONTRACT_AT),
        'executable_path': PRODUCT,
        'executable_bytes': Field('number', EXECUTABLE_SIZE_AT),
        'executable_sha256': Field('hex', EXECUTABLE_HASH_AT),
        'nominal_manifest_path': NOMINAL_MANIFEST,
        'nominal_manifest_sha256': Field('hex', NOMINAL_MANIFEST_HASH_AT),
        'packer_image_sha256': Field('hex', PACKER_HASH_AT),
        'source_sha256': {name: source_digest(name) for name in PRODUCT_SOURCES},
        'roles': roles,
    }
    return nominal, product


def emission_plan(value):
    parts = []

    def literal(raw):
        if parts and type(parts[-1]) is bytes:
            parts[-1] += raw
        else:
            parts.append(raw)

    def emit(item):
        if isinstance(item, Field):
            if item.kind == 'hex':
                literal(b'"')
            parts.append(item)
            if item.kind == 'hex':
                literal(b'"')
        elif type(item) is dict:
            literal(b'{')
            for index, key in enumerate(sorted(item)):
                if index:
                    literal(b',')
                literal(json.dumps(key, ensure_ascii=False).encode('utf-8') + b':')
                emit(item[key])
            literal(b'}')
        elif type(item) in (str, int):
            literal(json.dumps(item, ensure_ascii=False, allow_nan=False).encode('utf-8'))
        else:
            raise ValueError('manifest template contains an unsupported value')

    emit(value)
    literal(b'\n')
    return parts


def source_program(prefix_bytes):
    if type(prefix_bytes) is not int or not 176 < prefix_bytes < 65536:
        raise ValueError('coordinator prefix must retain its finite native envelope')
    if len(PRODUCT_SOURCES) != 38 or FRAME_BYTES != 1776:
        raise ValueError('the explicit product source/wire domain changed')
    plans = [emission_plan(value) for value in manifest_templates()]
    pool = bytearray()
    literals = {}
    for plan in plans:
        for item in plan:
            if type(item) is bytes and item not in literals:
                literals[item] = (len(pool), len(item))
                pool.extend(item)
    padded = bytes(pool) + bytes((-len(pool)) % 8)
    scratch = len(padded)
    if scratch + 32 > 16384:
        raise ValueError('manifest literals exceed the declared small workspace')
    source = f'''def manifest(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != {FRAME_BYTES}:
        return 4294967295
    if length(o) < {OUTPUT_BYTES} or length(w) < {scratch + 32}:
        return 4294967294
    if read_word(s, 0) != {int.from_bytes(MAGIC, 'little')} or read_word(s, 8) != 1:
        return 4294967295
    mode = read_word(s, 16)
    if mode != 1 and mode != 2:
        return 4294967295
    if read_word(s, 24) != 6 or read_word(s, 32) != 38 or read_word(s, 40) != {prefix_bytes}:
        return 4294967295
    nominal = read_word(s, {NOMINAL_SIZE_AT})
    if nominal <= 176 or nominal > 8388608:
        return 4294967295
    size = {prefix_bytes} + nominal
    index = 0
    while index < 6:
        image = read_word(s, {ROLES_AT} + index * {ROLE_BYTES})
        if image == 0 or image > 1048576:
            return 4294967295
        size = size + image
        index = index + 1
    if size > 14745600 or read_word(s, {EXECUTABLE_SIZE_AT}) != size:
        return 4294967295
    if equal_digest(s, {AUTHORITY_AT}, {source_digest(AUTHORITY).offset}) == 0:
        return 4294967295
    if equal_digest(s, {CONTRACT_AT}, {source_digest(CONTRACT).offset}) == 0:
        return 4294967295
    if mode == 1:
        index = 0
        while index < 32:
            if byte(s, {NOMINAL_MANIFEST_HASH_AT} + index) != 0:
                return 4294967295
            index = index + 1
'''
    for index in range(0, len(padded), 512):
        source += f'    initialize_{index // 512}(w)\n'
    source += '''    if mode == 1:
        return render_nominal(s, o, w)
    return render_product(s, o, w)
'''
    for name, plan in zip(('nominal', 'product'), plans, strict=True):
        calls = []
        for item in plan:
            if type(item) is bytes:
                at, size = literals[item]
                calls.append(f'    p = append_literal(w, o, p, {at}, {size})')
            elif item.kind == 'hex':
                calls.append(f'    p = append_digest(s, o, p, {item.offset})')
            elif item.kind == 'number':
                calls.append(f'    p = append_decimal(w, o, p, read_word(s, {item.offset}))')
            elif item.kind == 'role_offset':
                calls.append(f'    p = append_decimal(w, o, p, role_offset(s, {item.offset}))')
            else:
                raise ValueError('unknown fixed manifest field')
        chunks = [calls[i:i + 20] for i in range(0, len(calls), 20)]
        source += f'\ndef render_{name}(s:readbuf, o:mutbuf, w:mutbuf) -> u64:\n    p = 0\n'
        for index in range(len(chunks)):
            source += f'    p = render_{name}_{index}(s, o, w, p)\n'
        source += '    return p\n'
        for index, chunk in enumerate(chunks):
            source += f'\ndef render_{name}_{index}(s:readbuf, o:mutbuf, w:mutbuf, p:u64) -> u64:\n'
            source += '\n'.join(chunk) + '\n    return p\n'
    for index in range(0, len(padded), 512):
        source += f'\ndef initialize_{index // 512}(w:mutbuf) -> u64:\n'
        for at in range(index, min(index + 512, len(padded)), 8):
            source += f'    put_word(w, {at}, {int.from_bytes(padded[at:at + 8], "little")})\n'
        source += '    return 0\n'
    source += f'''
def read_word(s:readbuf, at:u64) -> u64:
    value = 0
    index = 0
    while index < 8:
        value = value | (byte(s, at + index) << (index * 8))
        index = index + 1
    return value

def put_word(w:mutbuf, at:u64, value:u64) -> u64:
    index = 0
    while index < 8:
        store(w, at + index, (value >> (index * 8)) & 255)
        index = index + 1
    return 0

def equal_digest(s:readbuf, left:u64, right:u64) -> u64:
    index = 0
    while index < 32:
        if byte(s, left + index) != byte(s, right + index):
            return 0
        index = index + 1
    return 1

def role_offset(s:readbuf, role:u64) -> u64:
    value = {prefix_bytes}
    index = 0
    while index < role:
        value = value + read_word(s, {ROLES_AT} + index * {ROLE_BYTES})
        index = index + 1
    return value

def append_literal(w:mutbuf, o:mutbuf, at:u64, start:u64, size:u64) -> u64:
    index = 0
    while index < size:
        store(o, at + index, byte(w, start + index))
        index = index + 1
    return at + size

def hex_digit(value:u64) -> u64:
    if value < 10:
        return 48 + value
    return 87 + value

def append_digest(s:readbuf, o:mutbuf, at:u64, start:u64) -> u64:
    index = 0
    while index < 32:
        value = byte(s, start + index)
        store(o, at + index * 2, hex_digit(value >> 4))
        store(o, at + index * 2 + 1, hex_digit(value & 15))
        index = index + 1
    return at + 64

def append_decimal(w:mutbuf, o:mutbuf, at:u64, value:u64) -> u64:
    position = 7
    while position > 0 and decimal_power(position) > value:
        position = position - 1
    while True:
        digit = 0
        power = decimal_power(position)
        while value >= power:
            value = value - power
            digit = digit + 1
        store(o, at, 48 + digit)
        at = at + 1
        if position == 0:
            return at
        position = position - 1
    return 0
'''
    # Every numeric field has already been bounded to at most 14 MiB + 64 KiB.
    # Use the retained Core's add/subtract domain; no divide/modulo extension.
    source += '\ndef decimal_power(position:u64) -> u64:\n'
    for position in range(8):
        source += f'    if position == {position}:\n        return {10 ** position}\n'
    source += '    return 0\n'
    # The longest dynamic integer uses at most twenty decimal digits. This
    # static bound protects every output store independently of input values.
    maximum = max(sum(len(item) if type(item) is bytes else
                      64 if item.kind == 'hex' else 20 for item in plan)
                  for plan in plans)
    if maximum > OUTPUT_BYTES:
        raise ValueError('canonical manifest could exceed the original finite output envelope')
    return source, {'literal_bytes': len(pool), 'workspace_bytes': scratch + 32,
                    'maximum_output_bytes': maximum, 'input_bytes': FRAME_BYTES}


def document(prefix_bytes):
    source, bounds = source_program(prefix_bytes)
    nodes = ast.parse(source).body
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
    value = compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'typed_native_coordinator_manifest', 'functions': functions})
    counts = {'functions': len(value['functions']),
              'blocks': sum(len(fn['blocks']) for fn in value['functions']),
              'operations': sum(len(block['ops']) for fn in value['functions'] for block in fn['blocks']),
              'max_function_blocks': max(len(fn['blocks']) for fn in value['functions'])}
    if (counts['functions'] > 128 or counts['blocks'] > 1536 or
            counts['operations'] > 8192 or counts['max_function_blocks'] > 256):
        raise ValueError('manifest writer exceeds the retained native compiler limits')
    return value, {**bounds, 'counts': counts}


def generated(root=ROOT):
    from tools.generate_hia_native_filter import read_adapter_binding
    root = Path(root)
    _, adapter_bytes, _ = read_adapter_binding(
        (root / PACKER).read_bytes(), (root / ADAPTER).read_bytes(), calls=8)
    value, report = document(176 + adapter_bytes)
    raw = render_assembly(value).encode('ascii')
    if len(raw) > 1048576:
        raise ValueError('manifest writer exceeds the retained source envelope')
    return raw, {**report, 'prefix_bytes': 176 + adapter_bytes,
                 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw, report = generated(args.root)
    path = args.root / SOURCE
    if args.check:
        if path.read_bytes() != raw:
            raise ValueError('retained native coordinator manifest source differs')
    else:
        with path.open('xb') as stream:
            stream.write(raw)
    print(json.dumps({'schema': 'hepta.hia.typed-coordinator-manifest-authoring.v1',
        'source': SOURCE, **report, 'native_product_executions': 0,
        'cold_qualification_granted': False}, sort_keys=True))


if __name__ == '__main__':
    main()
