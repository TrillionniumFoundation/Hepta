"""Complete typed resource module owners and independently bound slot metadata.

These trusted HIA images are not executable sandboxes. The build interfaces
accept no raw pointers and execute no produced target. The linked descriptor
binds ordered parameter/result/effect signatures and actual object/image bytes.
Bool is internal-only: public wrappers accept no bool parameter. A separate
owned-buffer adapter must establish read-only and exclusive mutable storage,
lifetimes, extents and disjointness before using the two-pointer C wrapper.
"""
from __future__ import annotations
import ctypes
from hashlib import sha256
import re
import struct
from .hia_json_decode_native import arena_sizes
from .hia_json_preflight_native import (
    MAX_BYTES, MAX_DEPTH, MAX_NODES, MAX_IMAGE_BYTES,
    NativeHiaJsonImage, _installed_json_image, _source_resource_path,
)
from .hia_native_helpers import _decode, _path, _read

SOURCES = {
    'resource-object-v2': _source_resource_path('examples/hia_bootstrap/resource_module_object_v2.hepta'),
    'resource-module-frontend-v2': _source_resource_path('examples/hia_bootstrap/resource_module_frontend_v2.hepta'),
    'resource-linker-v2': _source_resource_path('examples/hia_bootstrap/resource_module_linker_v2.hepta'),
}
SOURCE = SOURCES['resource-object-v2']
FRONTEND_SOURCE = SOURCES['resource-module-frontend-v2']
LINK_SOURCE = SOURCES['resource-linker-v2']
SCHEMA = 'hepta.hia.resource-module-object-native.v2'
FRONTEND_SCHEMA = 'hepta.hia.resource-module-frontend-native.v2'
LINK_SCHEMA = 'hepta.hia.resource-module-linker-native.v2'
PROFILE = 'hia.resource-module-kernel.v2-linux-x86_64'
BUILD_PROFILE = 'hia.resource-module-native.v2-linux-x86_64'
INPUT_SCHEMA = 'hepta.hia.rsrc-json.v2'
MAGIC = int.from_bytes(b'HIARSC02', 'little')
LINK_MAGIC = int.from_bytes(b'HIARLK02', 'little')
ABI_MAGIC = int.from_bytes(b'HIARABI2', 'little')
ELF_FLAGS = int.from_bytes(b'HRK2', 'little')
PUBLIC_PREFIX = b'.hia_resource_entry_v2.p'
LIMIT = OUTPUT_LIMIT = 1 << 20
LINK_LIMIT = 8 << 20
LINK_WORKSPACE = 16 << 20
ABI_BYTES = 256
BASE_ADDRESS = 4194304
MEMORY_AUTHORITY = 'owned-disjoint-resource-slots.v2'
PARAMETER_CODES = {'u64': 1, 'readbuf': 6, 'mutbuf': 7}
RESULT_CODES = {'u64': 1, 'u32': 3}


def _return_code(return_type):
    if type(return_type) is not str or return_type not in RESULT_CODES:
        raise ValueError('exact u64 or u32 logical result type required')
    return RESULT_CODES[return_type]


def _signature(parameter_types, effect_mask):
    if (type(parameter_types) is not tuple or len(parameter_types) > 16
            or any(type(value) is not str or value not in PARAMETER_CODES for value in parameter_types)
            or type(effect_mask) is not int or not 0 <= effect_mask <= 14 or effect_mask & 1):
        raise ValueError('complete bounded u64/readbuf/mutbuf signature and declared mask required')
    return tuple(PARAMETER_CODES[value] for value in parameter_types)


def public_entry_symbol(entry: str, parameter_types: tuple[str, ...], return_type: str,
                        effect_mask: int) -> bytes:
    codes = _signature(parameter_types, effect_mask)
    result_code = _return_code(return_type)
    if type(entry) is not str or re.fullmatch('[A-Za-z_][A-Za-z_0-9]{0,63}', entry) is None:
        raise ValueError('resource entry requires its explicit bounded logical symbol')
    symbol = (PUBLIC_PREFIX + format(len(codes), '02x').encode('ascii')
              + ''.join(format(code, '02x') for code in codes).encode('ascii')
              + b'r' + format(result_code, '02x').encode('ascii')
              + b'e' + format(effect_mask, '02x').encode('ascii')
              + b'.' + entry.encode('ascii'))
    if len(symbol) > 128:
        raise ValueError('complete typed public symbol exceeds the unchanged 128-byte entry bound')
    return symbol


def _check_public_symbol(symbol, parameter_types, return_type, effect_mask):
    _signature(parameter_types, effect_mask)
    _return_code(return_type)
    if type(symbol) is not bytes or not 1 <= len(symbol) <= 128:
        raise ValueError('bounded typed resource public symbol required')
    # A canonical name contains exactly the complete ordered signature; no
    # alias, abbreviation or caller-selected descriptor can override it.
    split = 33 + 2 * len(parameter_types)
    try:
        logical = symbol[split:].decode('ascii')
    except UnicodeDecodeError as exc:
        raise ValueError('resource public symbol is not ASCII') from exc
    if public_entry_symbol(logical, parameter_types, return_type, effect_mask) != symbol:
        raise ValueError('resource public symbol and complete signature differ')


def packet_assembly(packet: bytes) -> bytes:
    """Extract the HIA-produced body; never assign type/effect codes or repack."""
    if type(packet) is not bytes or not 64 <= len(packet) <= OUTPUT_LIMIT:
        raise ValueError('invalid HIA module packet extent')
    magic, version, module_size, imports, exports, source_size, zero1, zero2 = (
        struct.unpack_from('<8Q', packet))
    if (magic != MAGIC or version != 2 or not 1 <= module_size <= 128
            or imports > 127 or exports > 128 or not 1 <= source_size <= OUTPUT_LIMIT
            or zero1 != 0 or zero2 != 0):
        raise ValueError('invalid fixed HIARSC02 packet header')
    offset = 64 + module_size
    if offset > len(packet):
        raise ValueError('truncated HIA module name')
    for _ in range(imports):
        if offset > len(packet) or 176 > len(packet) - offset:
            raise ValueError('truncated HIA module import')
        sizes = struct.unpack_from('<3Q', packet, offset)
        if any(not 1 <= size <= 128 for size in sizes):
            raise ValueError('invalid HIA module import name extent')
        offset += 176 + sum(sizes)
        if offset > len(packet):
            raise ValueError('truncated HIA module import names')
    for _ in range(exports):
        if offset > len(packet) or 16 > len(packet) - offset:
            raise ValueError('truncated HIA module export')
        sizes = struct.unpack_from('<2Q', packet, offset)
        if any(not 1 <= size <= 128 for size in sizes):
            raise ValueError('invalid HIA module export name extent')
        offset += 16 + sum(sizes)
        if offset > len(packet):
            raise ValueError('truncated HIA module export names')
    if source_size != len(packet) - offset:
        raise ValueError('HIA module packet and assembly extents disagree')
    return packet[offset:]


class NativeResourceModuleFrontend(NativeHiaJsonImage):
    """Same resource three-buffer ABI; a distinct source/image/schema."""

    def pack_module(self, wire: bytes, *, max_nodes: int = MAX_NODES,
                    max_depth: int = MAX_DEPTH, output_profile: str = 'flat') -> bytes:
        if (type(wire) is not bytes or len(wire) > MAX_BYTES
                or type(max_nodes) is not int or not 1 <= max_nodes <= MAX_NODES
                or type(max_depth) is not int or not 0 <= max_depth <= MAX_DEPTH
                or type(output_profile) is not str or output_profile not in ('flat', 'elf')):
            raise ValueError('outside explicit HIA module JSON representation profile')
        workspace_size, key_size = arena_sizes(len(wire), max_nodes, max_depth)
        output_size = max(OUTPUT_LIMIT, key_size)
        source = ctypes.create_string_buffer(wire, max(1, len(wire)))
        output = ctypes.create_string_buffer(output_size)
        workspace = ctypes.create_string_buffer(workspace_size)
        struct.pack_into('<QQ', workspace, 48, max_nodes, max_depth)
        struct.pack_into('<Q', workspace, 40, ('flat', 'elf').index(output_profile))
        result = self._entry(source, len(wire), output, output_size, workspace, workspace_size)
        if source.raw[:len(wire)] != wire:
            raise RuntimeError('HIA module frontend changed retained input bytes')
        if result == 0xfffffffe:
            raise OverflowError('HIA module JSON node/depth budget exceeded')
        if result == 0xfffffffa:
            raise OverflowError('HIA module packet exceeds unchanged 1 MiB compiler input')
        if result in (0xffffffff, 0xfffffffc, 0xfffffffb):
            raise ValueError('invalid JSON, duplicate key or outside fixed module representation')
        if result == 0xfffffffd:
            raise RuntimeError('HIA module frontend rejected its scratch profile')
        if not 64 <= result <= OUTPUT_LIMIT:
            raise RuntimeError('invalid HIA module frontend full-width return')
        packet = output.raw[:result]
        packet_assembly(packet)
        return packet

def _object_entry(objects, object_index, symbol_index, entry_symbol):
    if (type(objects) is not tuple or not 1 <= len(objects) <= 64
            or type(object_index) is not int or not 0 <= object_index < len(objects)
            or type(symbol_index) is not int or not 0 <= symbol_index < 32768
            or type(entry_symbol) is not bytes or not 1 <= len(entry_symbol) <= 128):
        raise ValueError('resource descriptor lacks exact retained object inputs')
    obj = objects[object_index]
    if (type(obj) is not bytes or not 64 <= len(obj) <= LIMIT
            or obj[:7] != b'\x7fELF\x02\x01\x01'
            or struct.unpack_from('<HHI', obj, 16) != (1, 62, 1)
            or struct.unpack_from('<I', obj, 48)[0] != ELF_FLAGS
            or struct.unpack_from('<HHH', obj, 58) != (64, 7, 4)):
        raise ValueError('resource entry object has the wrong internal ELF profile')
    table = struct.unpack_from('<Q', obj, 40)[0]
    if table < 64 or table > len(obj) or 7 * 64 > len(obj) - table:
        raise ValueError('resource object section table is truncated')

    def section(index):
        return struct.unpack_from('<IIQQQQIIQQ', obj, table + index * 64)

    text, symbols, strings = (section(index) for index in (1, 2, 3))
    for row in (text, symbols, strings):
        if row[4] > len(obj) or row[5] > len(obj) - row[4]:
            raise ValueError('resource object section range differs')
    if (text[1:4] != (1, 6, 0) or text[4] != 64
            or symbols[1:4] != (2, 0, 0) or symbols[6] != 3 or symbols[9] != 24
            or symbols[5] % 24 or symbol_index >= symbols[5] // 24
            or strings[1:4] != (3, 0, 0)):
        raise ValueError('resource object entry tables differ')
    name, info, other, section_index, value, size = struct.unpack_from(
        '<IBBHQQ', obj, symbols[4] + symbol_index * 24)
    if (info != 0x12 or other != 0 or section_index != 1 or size != 13
            or value > text[5] or size > text[5] - value
            or name >= strings[5]):
        raise ValueError('resource descriptor does not select its public function')
    name_at = strings[4] + name
    name_end = obj.find(b'\0', name_at, min(strings[4] + strings[5], name_at + 129))
    if name_end < 0 or obj[name_at:name_end] != entry_symbol:
        raise ValueError('resource entry symbol and retained signature differ')
    wrapper = obj[text[4] + value:text[4] + value + size]
    if wrapper[:5] != b'\x55\x48\x89\xe5\xe8' or wrapper[9:] != b'\x31\xc0\xc9\xc3':
        raise ValueError('resource entry is not the declared two-pointer wrapper')
    target = value + 9 + struct.unpack_from('<i', wrapper, 5)[0]
    if not 0 <= target < value:
        raise ValueError('resource wrapper does not call its preceding real body')
    return wrapper, {'object_index': object_index, 'symbol_index': symbol_index,
                     'object_symbol_value': value, 'object_symbol_size': size,
                     'object_sha256': sha256(obj).hexdigest(),
                     'entry_symbol': entry_symbol.decode('ascii')}


def unpack_linked(payload: bytes, objects: tuple[bytes, ...], entry_symbol: bytes,
                  parameter_types: tuple[str, ...], return_type: str, effect_mask: int):
    """Cross-check native entry metadata against retained image and real object.

    This reads bounded representation only. It neither grants a valid pointer
    nor maps/executes the linked image.
    """
    codes = _signature(parameter_types, effect_mask)
    result_code = _return_code(return_type)
    _check_public_symbol(entry_symbol, parameter_types, return_type, effect_mask)
    argument_count = len(codes)
    if type(payload) is not bytes or not 4096 + ABI_BYTES <= len(payload) <= LINK_LIMIT:
        raise ValueError('invalid explicit resource link result')
    words = struct.unpack_from('<32Q', payload, len(payload) - ABI_BYTES)
    image_size, entry_at, entry_size, begin, end, argc = words[2], words[4], words[5], words[6], words[7], words[8]
    padded_codes = codes + (0,) * (16 - argument_count)
    if (words[:2] != (ABI_MAGIC, 2) or image_size != len(payload) - ABI_BYTES
            or words[3] != 232 or begin != 256 or entry_size != 13
            or not begin <= entry_at < end <= image_size or entry_size > end - entry_at
            or argc != argument_count or words[9:12] != (16, result_code, effect_mask)
            or words[12:28] != padded_codes or words[28] != ELF_FLAGS or words[30] != ABI_BYTES):
        raise ValueError('resource descriptor bounds/signature differ')
    image = payload[:image_size]
    if (image[:16] != b'\x7fELF\x02\x01\x01' + b'\0' * 9
            or struct.unpack_from('<HHI', image, 16) != (2, 62, 1)
            or struct.unpack_from('<QQQ', image, 24) != (BASE_ADDRESS + 232, 64, 0)
            or struct.unpack_from('<I6H', image, 48) != (ELF_FLAGS, 64, 56, 3, 0, 0, 0)
            or struct.unpack_from('<II6Q', image, 64) !=
               (1, 5, 0, BASE_ADDRESS, BASE_ADDRESS, end, end, 4096)
            or struct.unpack_from('<II6Q', image, 120) !=
               (1, 6, image_size, BASE_ADDRESS + image_size, BASE_ADDRESS + image_size, 0, 0, 4096)
            or struct.unpack_from('<II6Q', image, 176) !=
               (1685382481, 6, 0, 0, 0, 0, 0, 16)
            or image[232:256] != b'\x0f\x0b' + b'\0' * 22):
        raise ValueError('resource ELF layout, permissions or OS refusal differs')
    wrapper, symbol = _object_entry(objects, words[29], words[31], entry_symbol)
    if image[entry_at:entry_at + entry_size] != wrapper:
        raise ValueError('linked resource entry differs from the actual object wrapper')
    # The relative local call survives the native linker's byte-preserving text
    # placement. It must remain in this RX interval, before the wrapper.
    target = entry_at + 9 + struct.unpack_from('<i', wrapper, 5)[0]
    if not begin <= target < entry_at:
        raise ValueError('linked resource body target differs')
    descriptor = payload[-ABI_BYTES:]
    binding = {
        'schema': 'hepta.hia.resource-slot-entry.v2', 'profile': PROFILE,
        'image_sha256': sha256(image).hexdigest(), 'image_bytes': len(image),
        'descriptor_sha256': sha256(descriptor).hexdigest(),
        'descriptor_bytes': ABI_BYTES, 'payload_sha256': sha256(payload).hexdigest(),
        'os_entry_offset': 232, 'os_entry_action': 'trap',
        'callable_offset': entry_at, 'callable_bytes': entry_size,
        'rx_begin': begin, 'rx_end': end, 'logical_slot_bytes': 16,
        'parameters': list(parameter_types), 'returns': [return_type],
        'effects': [name for bit, name in ((2, 'read'), (4, 'write'), (8, 'trap'))
                    if effect_mask & bit], 'c_adapter': 'u32 status(void *slots, void *result)',
        'pointer_ownership_established': False,
        'memory_authority_required': MEMORY_AUTHORITY,
        'write_semantics': 'ordered-byte-stores-with-visible-prefix-on-trap', **symbol,
    }
    return image, descriptor, binding

class NativeResourceModuleObject(NativeHiaJsonImage):
    def emit_module(self, packet: bytes) -> bytes:
        if type(packet) is not bytes or not 64 <= len(packet) <= LIMIT:
            raise ValueError('resource module packet exceeds unchanged 1 MiB input')
        source = ctypes.create_string_buffer(packet, len(packet))
        output = ctypes.create_string_buffer(b'\xa5' * LIMIT, LIMIT)
        workspace = ctypes.create_string_buffer(LIMIT)
        result = self._entry(source, len(packet), output, LIMIT, workspace, LIMIT)
        if source.raw != packet:
            raise RuntimeError('resource object producer changed retained input bytes')
        if result in (0xffffffff, 0xfffffffe):
            if output.raw != b'\xa5' * LIMIT:
                raise RuntimeError('resource object refusal modified output')
            if result == 0xfffffffe:
                raise OverflowError('resource object exceeds unchanged capacity')
            raise ValueError('outside the explicit complete typed resource module kernel policy')
        if not 64 <= result <= LIMIT:
            raise RuntimeError('resource object producer returned an invalid full-width length')
        obj = output.raw[:result]
        if (obj[:7] != b'\x7fELF\x02\x01\x01'
                or struct.unpack_from('<HHI', obj, 16) != (1, 62, 1)
                or struct.unpack_from('<I', obj, 48)[0] != ELF_FLAGS
                or output.raw[result:] != b'\xa5' * (LIMIT - result)):
            raise RuntimeError('resource object internal ELF profile differs')
        return obj


class NativeResourceModuleLinker(NativeHiaJsonImage):
    def link(self, objects: tuple[bytes, ...], entry: bytes, *,
             parameter_types: tuple[str, ...], return_type: str, effect_mask: int) -> bytes:
        _signature(parameter_types, effect_mask)
        _return_code(return_type)
        _check_public_symbol(entry, parameter_types, return_type, effect_mask)
        if (type(objects) is not tuple or not 1 <= len(objects) <= 64
                or any(type(obj) is not bytes or not 64 <= len(obj) <= LIMIT for obj in objects)):
            raise ValueError('outside explicit resource linker input profile')
        packet = (struct.pack('<4Q', LINK_MAGIC, len(objects), len(entry), len(parameter_types))
                  + entry + b''.join(struct.pack('<Q', len(obj)) + obj for obj in objects))
        if len(packet) > LINK_LIMIT:
            raise OverflowError('resource linker frame exceeds original 8 MiB limit')
        source = ctypes.create_string_buffer(packet, len(packet))
        output = ctypes.create_string_buffer(b'\xa5' * LINK_LIMIT, LINK_LIMIT)
        workspace = ctypes.create_string_buffer(LINK_WORKSPACE)
        result = self._entry(source, len(packet), output, LINK_LIMIT, workspace, LINK_WORKSPACE)
        if source.raw != packet:
            raise RuntimeError('resource linker changed retained input bytes')
        if result in (0xffffffff, 0xfffffffe):
            if output.raw != b'\xa5' * LINK_LIMIT:
                raise RuntimeError('resource linker refusal modified output')
            if result == 0xfffffffe:
                raise OverflowError('resource link output exceeds original 8 MiB capacity')
            raise ValueError('invalid resource object, interface or relocation')
        if not 4096 + ABI_BYTES <= result <= LINK_LIMIT:
            raise RuntimeError('resource linker returned an invalid full-width length')
        payload = output.raw[:result]
        if output.raw[result:] != b'\xa5' * (LINK_LIMIT - result):
            raise RuntimeError('resource linker wrote outside its reported result')
        unpack_linked(payload, objects, entry, parameter_types, return_type, effect_mask)
        return payload


class ResourceModuleImageSelection:
    """Closed image roles with complete manifest/source/image custody."""
    def __init__(self, role: str, manifest_path, expected_sha256: str):
        roles = {
            'resource-object-v2': (SOURCE, SCHEMA, NativeResourceModuleObject),
            'resource-module-frontend-v2': (FRONTEND_SOURCE, FRONTEND_SCHEMA, NativeResourceModuleFrontend),
            'resource-linker-v2': (LINK_SOURCE, LINK_SCHEMA, NativeResourceModuleLinker),
        }
        if type(role) is not str or role not in roles:
            raise ValueError('unknown writable resource image role')
        if type(expected_sha256) is not str or re.fullmatch('[0-9a-f]{64}', expected_sha256) is None:
            raise ValueError('an exact selected manifest SHA256 is required')
        source_path, schema, factory = roles[role]
        manifest = _read(_path(manifest_path), 16384)
        if sha256(manifest.raw).hexdigest() != expected_sha256:
            raise ValueError('resource image manifest identity mismatch')
        value = _decode(manifest.raw)
        if (type(value) is not dict or set(value) != {
                'schema', 'source_sha256', 'image_path', 'image_sha256', 'compiler_sha256'}
                or value['schema'] != schema
                or any(type(value[k]) is not str or re.fullmatch('[0-9a-f]{64}', value[k]) is None
                       for k in ('source_sha256', 'image_sha256', 'compiler_sha256'))):
            raise ValueError('invalid writable resource image manifest')
        source = _read(source_path, 1 << 20)
        image = _read(_path(value['image_path'], manifest.path.parent), MAX_IMAGE_BYTES)
        if (sha256(source.raw).hexdigest() != value['source_sha256']
                or sha256(image.raw).hexdigest() != value['image_sha256']):
            raise ValueError('resource module source/image identity mismatch')
        self._snapshots = ((manifest, 16384), (source, 1 << 20), (image, MAX_IMAGE_BYTES))
        self.identity = tuple(sorted({
            'role': role, 'schema': schema, 'host': 'linux-x86_64-lp64',
            'manifest_path': str(manifest.path), 'manifest_sha256': expected_sha256,
            'source_sha256': value['source_sha256'], 'image_path': str(image.path),
            'image_sha256': value['image_sha256'], 'compiler_sha256': value['compiler_sha256'],
        }.items()))
        self.native = _installed_json_image(str(manifest.path), source_path, schema, factory)
        if (type(self.native) is not factory
                or self.native.image_sha256 != value['image_sha256']
                or self.native.admitted_source_sha256 != value['source_sha256']):
            raise ValueError('loaded writable resource image identity mismatch')
        self.check()

    def check(self):
        for original, maximum in self._snapshots:
            if _read(original.path, maximum) != original:
                raise ValueError('selected resource module file changed')
