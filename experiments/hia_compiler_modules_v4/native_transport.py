"""Explicit v4 experiment owners using the existing trusted HIA image loader.

These local selections are deliberately not install/release manifests. They
bind the three unchanged HIA sources and optional existing HIA graph source,
their actual native compilation receipts
and their executable bytes. The existing v1/v2/v3 selectors, compiler child's
one-MiB ABI and complete-cold admission remain unchanged.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import re
import struct

from workspace import REPO, SOURCE_ROOT
from generate_compiler_module_v4 import MAGIC, ELF_FLAGS, PUBLIC_PREFIX
from generate_compiler_module_v4_transport import LINK_MAGIC, ABI_MAGIC
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_json_preflight_native import (
    NativeHiaJsonImage, MAX_BYTES, MAX_DEPTH, MAX_NODES, MAX_IMAGE_BYTES,
)
from hepta.hia_native_helpers import _decode, _path, _read, native_helpers_scope_active
from hepta.hia_core_module_graph_image import NativeCoreModuleGraph, SOURCE as GRAPH_SOURCE

LIMIT = 1 << 20
LINK_LIMIT = 8 << 20
LINK_WORKSPACE = 16 << 20
ABI_BYTES = 256
BASE_ADDRESS = 4194304
SELECTION_SCHEMA = 'hepta.audit.compiler-module-image-selection.v4'
PROFILE = 'hia.compiler-closure-slots.v4-linux-x86_64'
MEMORY_AUTHORITY = 'owned-disjoint-readbuf-exclusive-mutbuf.v1'


def digest(raw):
    return sha256(raw).hexdigest()


def packet_assembly(packet):
    """Check the exact v4 frame and read the HIA-authored assembly extent."""
    if type(packet) is not bytes or not 64 <= len(packet) <= LIMIT:
        raise ValueError('invalid compiler v4 packet extent')
    magic, version, size, imports, exports, source_size, zero1, zero2 = struct.unpack_from('<8Q', packet)
    if (magic != MAGIC or version != 4 or not 1 <= size <= 128
            or imports > 127 or exports > 128 or not 1 <= source_size <= LIMIT
            or zero1 != 0 or zero2 != 0):
        raise ValueError('invalid compiler v4 packet header')
    offset = 64 + size
    if offset > len(packet):
        raise ValueError('truncated compiler module name')
    for _ in range(imports):
        if 176 > len(packet) - offset:
            raise ValueError('truncated compiler import')
        sizes = struct.unpack_from('<3Q', packet, offset)
        if any(not 1 <= value <= 128 for value in sizes):
            raise ValueError('invalid compiler import name extent')
        offset += 176 + sum(sizes)
        if offset > len(packet):
            raise ValueError('truncated compiler import names')
    for _ in range(exports):
        if 16 > len(packet) - offset:
            raise ValueError('truncated compiler export')
        sizes = struct.unpack_from('<2Q', packet, offset)
        if any(not 1 <= value <= 128 for value in sizes):
            raise ValueError('invalid compiler export name extent')
        offset += 16 + sum(sizes)
        if offset > len(packet):
            raise ValueError('truncated compiler export names')
    if source_size != len(packet) - offset:
        raise ValueError('compiler packet and assembly extents disagree')
    return packet[offset:]


def public_entry_symbol(entry):
    if type(entry) is not str or re.fullmatch('[A-Za-z_][A-Za-z_0-9]{0,63}', entry) is None:
        raise ValueError('bounded compiler entry name required')
    return PUBLIC_PREFIX + b'02.' + entry.encode('ascii')


def _object_entry(objects, object_index, symbol_index, entry_symbol):
    if (type(objects) is not tuple or not 1 <= len(objects) <= 64
            or type(object_index) is not int or not 0 <= object_index < len(objects)
            or type(symbol_index) is not int or not 0 <= symbol_index < 32768):
        raise ValueError('compiler descriptor lacks retained object inputs')
    obj = objects[object_index]
    if (type(obj) is not bytes or not 64 <= len(obj) <= LIMIT
            or obj[:7] != b'\x7fELF\x02\x01\x01'
            or struct.unpack_from('<HHI', obj, 16) != (1, 62, 1)
            or struct.unpack_from('<I', obj, 48)[0] != ELF_FLAGS
            or struct.unpack_from('<HHH', obj, 58) != (64, 7, 4)):
        raise ValueError('compiler entry object profile differs')
    table = struct.unpack_from('<Q', obj, 40)[0]
    if table < 64 or table > len(obj) or 7 * 64 > len(obj) - table:
        raise ValueError('compiler section table is truncated')
    text, symbols, strings = (struct.unpack_from('<IIQQQQIIQQ', obj, table + index * 64)
                              for index in (1, 2, 3))
    for row in (text, symbols, strings):
        if row[4] > len(obj) or row[5] > len(obj) - row[4]:
            raise ValueError('compiler object section extent differs')
    if (text[1:4] != (1, 6, 0) or text[4] != 64
            or symbols[1:4] != (2, 0, 0) or symbols[6] != 3 or symbols[9] != 24
            or symbols[5] % 24 or symbol_index >= symbols[5] // 24
            or strings[1:4] != (3, 0, 0)):
        raise ValueError('compiler object entry tables differ')
    name, info, other, section, value, size = struct.unpack_from('<IBBHQQ', obj, symbols[4] + symbol_index * 24)
    if (info != 0x12 or other != 0 or section != 1 or size != 13
            or value > text[5] or size > text[5] - value or name >= strings[5]):
        raise ValueError('compiler descriptor does not select its real public wrapper')
    begin = strings[4] + name
    end = obj.find(b'\0', begin, min(strings[4] + strings[5], begin + 129))
    if end < 0 or obj[begin:end] != entry_symbol:
        raise ValueError('compiler entry symbol differs')
    wrapper = obj[text[4] + value:text[4] + value + size]
    if wrapper[:5] != b'\x55\x48\x89\xe5\xe8' or wrapper[9:] != b'\x31\xc0\xc9\xc3':
        raise ValueError('compiler public wrapper bytes differ')
    target = value + 9 + struct.unpack_from('<i', wrapper, 5)[0]
    if not 0 <= target < value:
        raise ValueError('compiler wrapper target differs')
    return wrapper, {'object_index': object_index, 'symbol_index': symbol_index,
                     'object_sha256': digest(obj), 'entry_symbol': entry_symbol.decode('ascii')}


def unpack_linked(payload, objects, entry_symbol):
    """Read the finite v4 ABI and rebind it to the supplied actual object."""
    if (type(payload) is not bytes or not 4096 + ABI_BYTES <= len(payload) <= LINK_LIMIT
            or type(entry_symbol) is not bytes or not 1 <= len(entry_symbol) <= 128):
        raise ValueError('invalid compiler link result')
    words = struct.unpack_from('<32Q', payload, len(payload) - ABI_BYTES)
    size, entry_at, entry_size, begin, end = words[2], words[4], words[5], words[6], words[7]
    if (words[:2] != (ABI_MAGIC, 4) or size != len(payload) - ABI_BYTES
            or words[3] != 232 or begin != 256 or entry_size != 13
            or not begin <= entry_at < end <= size or entry_size > end - entry_at
            or words[8:12] != (2, 16, 1, 14)
            or words[12:28] != (6, 7) + (0,) * 14
            or words[28] != ELF_FLAGS or words[30] != ABI_BYTES):
        raise ValueError('compiler descriptor bounds/signature differ')
    image = payload[:size]
    if (image[:16] != b'\x7fELF\x02\x01\x01' + bytes(9)
            or struct.unpack_from('<HHI', image, 16) != (2, 62, 1)
            or struct.unpack_from('<QQQ', image, 24) != (BASE_ADDRESS + 232, 64, 0)
            or struct.unpack_from('<I6H', image, 48) != (ELF_FLAGS, 64, 56, 3, 0, 0, 0)
            or struct.unpack_from('<II6Q', image, 64) !=
               (1, 5, 0, BASE_ADDRESS, BASE_ADDRESS, end, end, 4096)
            or struct.unpack_from('<II6Q', image, 120) !=
               (1, 6, size, BASE_ADDRESS + size, BASE_ADDRESS + size, 0, 0, 4096)
            or struct.unpack_from('<II6Q', image, 176) != (1685382481, 6, 0, 0, 0, 0, 0, 16)
            or image[232:256] != b'\x0f\x0b' + bytes(22)):
        raise ValueError('compiler ELF layout or OS-entry refusal differs')
    wrapper, symbol = _object_entry(objects, words[29], words[31], entry_symbol)
    if image[entry_at:entry_at + entry_size] != wrapper:
        raise ValueError('compiler linked wrapper differs from actual object')
    target = entry_at + 9 + struct.unpack_from('<i', wrapper, 5)[0]
    if not begin <= target < entry_at:
        raise ValueError('compiler linked wrapper target differs')
    return image, payload[-ABI_BYTES:], {
        'schema': 'hepta.audit.compiler-module-slot-entry.v4', 'profile': PROFILE,
        'image_sha256': digest(image), 'descriptor_sha256': digest(payload[-ABI_BYTES:]),
        'payload_sha256': digest(payload), 'callable_offset': entry_at,
        'parameters': ['readbuf', 'mutbuf'], 'returns': ['u64'],
        'effects': ['read', 'write', 'trap'], 'pointer_ownership_established': False,
        'memory_authority_required': MEMORY_AUTHORITY, 'os_entry_action': 'trap', **symbol,
    }


class NativeCompilerFrontend(NativeHiaJsonImage):
    def pack_module(self, wire, *, max_nodes=MAX_NODES, max_depth=MAX_DEPTH, output_profile='flat'):
        if (type(wire) is not bytes or len(wire) > MAX_BYTES
                or type(max_nodes) is not int or not 1 <= max_nodes <= MAX_NODES
                or type(max_depth) is not int or not 0 <= max_depth <= MAX_DEPTH
                or type(output_profile) is not str or output_profile not in ('flat', 'elf')):
            raise ValueError('outside compiler frontend representation profile')
        workspace_size, key_size = arena_sizes(len(wire), max_nodes, max_depth)
        output_size = max(LIMIT, key_size)
        source = ctypes.create_string_buffer(wire, max(1, len(wire)))
        output = ctypes.create_string_buffer(output_size)
        workspace = ctypes.create_string_buffer(workspace_size)
        struct.pack_into('<QQQ', workspace, 40, ('flat', 'elf').index(output_profile), max_nodes, max_depth)
        result = self._entry(source, len(wire), output, output_size, workspace, workspace_size)
        if source.raw[:len(wire)] != wire:
            raise RuntimeError('compiler frontend modified retained source')
        if result in (0xfffffffe, 0xfffffffa):
            raise OverflowError('compiler frontend node/depth or packet budget exceeded')
        if result in (0xffffffff, 0xfffffffc, 0xfffffffb):
            raise ValueError('invalid JSON, duplicate key or compiler module representation')
        if result == 0xfffffffd:
            raise RuntimeError('compiler frontend rejected its scratch profile')
        if not 64 <= result <= LIMIT:
            raise RuntimeError('compiler frontend returned an invalid full-width length')
        packet = output.raw[:result]
        packet_assembly(packet)
        return packet


class NativeCompilerObject(NativeHiaJsonImage):
    def emit_module(self, packet):
        packet_assembly(packet)
        source = ctypes.create_string_buffer(packet, len(packet))
        output = ctypes.create_string_buffer(b'\xa5' * LIMIT, LIMIT)
        workspace = ctypes.create_string_buffer(LIMIT)
        result = self._entry(source, len(packet), output, LIMIT, workspace, LIMIT)
        if source.raw != packet:
            raise RuntimeError('compiler object producer modified retained packet')
        if result in (0xffffffff, 0xfffffffe):
            if output.raw != b'\xa5' * LIMIT:
                raise RuntimeError('compiler refusal modified output')
            if result == 0xfffffffe:
                raise OverflowError('compiler object exceeds unchanged capacity')
            raise ValueError('outside compiler module signature, effect or operation profile')
        if not 64 <= result <= LIMIT:
            raise RuntimeError('compiler producer returned an invalid full-width length')
        obj = output.raw[:result]
        if (obj[:7] != b'\x7fELF\x02\x01\x01'
                or struct.unpack_from('<HHI', obj, 16) != (1, 62, 1)
                or struct.unpack_from('<I', obj, 48)[0] != ELF_FLAGS
                or output.raw[result:] != b'\xa5' * (LIMIT - result)):
            raise RuntimeError('compiler internal object profile or untouched tail differs')
        return obj


class NativeCompilerLinker(NativeHiaJsonImage):
    def link(self, objects, entry):
        if (type(objects) is not tuple or not 1 <= len(objects) <= 64
                or any(type(obj) is not bytes or not 64 <= len(obj) <= LIMIT for obj in objects)):
            raise ValueError('outside compiler linker object extent profile')
        symbol = public_entry_symbol(entry)
        packet = (struct.pack('<4Q', LINK_MAGIC, len(objects), len(symbol), 2) + symbol
                  + b''.join(struct.pack('<Q', len(obj)) + obj for obj in objects))
        if len(packet) > LINK_LIMIT:
            raise OverflowError('compiler linker frame exceeds original 8 MiB')
        source = ctypes.create_string_buffer(packet, len(packet))
        output = ctypes.create_string_buffer(b'\xa5' * LINK_LIMIT, LINK_LIMIT)
        workspace = ctypes.create_string_buffer(LINK_WORKSPACE)
        result = self._entry(source, len(packet), output, LINK_LIMIT, workspace, LINK_WORKSPACE)
        if source.raw != packet:
            raise RuntimeError('compiler linker changed retained inputs')
        if result in (0xffffffff, 0xfffffffe):
            if output.raw != b'\xa5' * LINK_LIMIT:
                raise RuntimeError('compiler link refusal modified output')
            if result == 0xfffffffe:
                raise OverflowError('compiler link output exceeds original 8 MiB')
            raise ValueError('invalid compiler object, interface or relocation')
        if not 4096 + ABI_BYTES <= result <= LINK_LIMIT:
            raise RuntimeError('compiler linker returned an invalid full-width length')
        if output.raw[result:] != b'\xa5' * (LINK_LIMIT - result):
            raise RuntimeError('compiler linker wrote outside its reported result')
        payload = output.raw[:result]
        unpack_linked(payload, objects, symbol)
        return payload


ROLES = {
    'object': ('compiler_module_v4', 'compiler-module-v4', NativeCompilerObject),
    'frontend': ('compiler_module_v4_frontend', 'compiler_module_v4_frontend', NativeCompilerFrontend),
    'linker': ('compiler_module_v4_linker', 'compiler_module_v4_linker', NativeCompilerLinker),
}
GRAPH_ROLE = ('core_module_graph', 'core-module-graph', NativeCoreModuleGraph)
IMAGE_ROLES = {**ROLES, 'graph': GRAPH_ROLE}


def role_source(role):
    """Bind the real graph source without copying or replacing its policy."""
    if role == 'graph':
        return GRAPH_SOURCE
    return SOURCE_ROOT / 'sources' / (ROLES[role][0] + '.hepta')


class ExperimentalImageSelection:
    """Source/receipt/image pinning for explicit local experiments only."""
    def __init__(self, role, manifest_path, expected_sha256):
        if type(role) is not str or role not in IMAGE_ROLES or native_helpers_scope_active():
            raise ValueError('explicit compiler experiment role outside worker scopes required')
        if type(expected_sha256) is not str or re.fullmatch('[0-9a-f]{64}', expected_sha256) is None:
            raise ValueError('exact compiler experiment manifest SHA256 required')
        _stem, case, factory = IMAGE_ROLES[role]
        manifest = _read(_path(manifest_path), 16384)
        if digest(manifest.raw) != expected_sha256:
            raise ValueError('compiler experiment manifest identity differs')
        value = _decode(manifest.raw)
        if (type(value) is not dict or set(value) != {
                'schema', 'role', 'source_sha256', 'image_path', 'image_sha256',
                'receipt_path', 'receipt_sha256', 'compiler_sha256', 'release_qualified'}
                or value['schema'] != SELECTION_SCHEMA or value['role'] != role
                or value['release_qualified'] is not False
                or any(type(value[k]) is not str or re.fullmatch('[0-9a-f]{64}', value[k]) is None
                       for k in ('source_sha256', 'image_sha256', 'receipt_sha256', 'compiler_sha256'))):
            raise ValueError('invalid compiler experiment image selection')
        source = _read(role_source(role), LIMIT)
        image = _read(_path(value['image_path'], manifest.path.parent), MAX_IMAGE_BYTES)
        receipt = _read(_path(value['receipt_path'], manifest.path.parent), 65536)
        child = _read(REPO / 'tools/hia_selfhost_child.py', LIMIT)
        record = _decode(receipt.raw)
        if (digest(source.raw) != value['source_sha256'] or digest(image.raw) != value['image_sha256']
                or digest(receipt.raw) != value['receipt_sha256']
                or type(record) is not dict or record.get('case') != case
                or record.get('status') != 'returned'
                or type(record.get('abi_status')) is not int or record['abi_status'] != 0
                or record.get('format') != 'flat-x86-64'
                or record.get('source_unchanged') is not True
                or record.get('forbidden_compiler_modules_loaded') != []
                or record.get('artifact_sha256') != value['compiler_sha256']
                or record.get('image_sha256') != value['compiler_sha256']
                or record.get('input_sha256') != value['source_sha256']
                or record.get('source_sha256') != value['source_sha256']
                or record.get('produced_sha256') != value['image_sha256']
                or any(type(record.get(key)) is not int or record[key] != len(image.raw)
                       for key in ('produced_bytes', 'result_u64', 'core_u32'))
                or record.get('return_encoding') != 'zero-extended-u32'
                or record.get('runner_sha256') != digest(child.raw)
                or record.get('limits', {}).get('output_capacity') != LIMIT
                or record.get('limits', {}).get('workspace_bytes') != LIMIT):
            raise ValueError('compiler experiment source/image/native-receipt binding differs')
        self._snapshots = ((manifest, 16384), (source, LIMIT), (image, MAX_IMAGE_BYTES),
                           (receipt, 65536), (child, LIMIT))
        self.identity = {**value, 'manifest_sha256': expected_sha256}
        self.check()
        self.native = factory(image.raw, value['image_sha256'])
        self.check()

    def check(self):
        for original, maximum in self._snapshots:
            if _read(original.path, maximum) != original:
                raise ValueError('selected compiler experiment file changed')
