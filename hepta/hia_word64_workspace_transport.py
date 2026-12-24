"""Pure byte transport for the existing word64 workspace composition.

Derived from the five byte-only v5 transport functions and their original
literal ABI constants. This module does not select or load native images,
create a process owner, grant pointer ownership, or authorize target execution.
The original v5 transport and its owner selection remain unchanged.
"""
from __future__ import annotations

from hashlib import sha256
import re
import struct

MAGIC = 3837999600220850504
ELF_FLAGS = 893600584
PUBLIC_PREFIX = b'.hia_compiler_v5_r6m7m7_r3_e0e_p'
LINK_MAGIC = 3832647177616836936
ABI_MAGIC = 3839673005378718024
LIMIT = 1048576
LINK_LIMIT = 8388608
LINK_WORKSPACE = 16777216
ABI_BYTES = 256
BASE_ADDRESS = 4194304
PROFILE = 'hia.classic-compiler-slots.v5-linux-x86_64'
MEMORY_AUTHORITY = 'owned-disjoint-readbuf-two-exclusive-mutbuf.v1'


def digest(raw):
    return sha256(raw).hexdigest()


def packet_assembly(packet):
    """Check the exact v5 frame and read the HIA-authored assembly extent."""
    if type(packet) is not bytes or not 64 <= len(packet) <= LIMIT:
        raise ValueError('invalid compiler v5 packet extent')
    magic, version, size, imports, exports, source_size, zero1, zero2 = struct.unpack_from('<8Q', packet)
    if (magic != MAGIC or version != 5 or not 1 <= size <= 128
            or imports > 127 or exports > 128 or not 1 <= source_size <= LIMIT
            or zero1 != 0 or zero2 != 0):
        raise ValueError('invalid compiler v5 packet header')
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
    return PUBLIC_PREFIX + b'03.' + entry.encode('ascii')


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
    """Read the finite v5 ABI and rebind it to the supplied actual object."""
    if (type(payload) is not bytes or not 4096 + ABI_BYTES <= len(payload) <= LINK_LIMIT
            or type(entry_symbol) is not bytes or not 1 <= len(entry_symbol) <= 128):
        raise ValueError('invalid compiler link result')
    words = struct.unpack_from('<32Q', payload, len(payload) - ABI_BYTES)
    size, entry_at, entry_size, begin, end = words[2], words[4], words[5], words[6], words[7]
    if (words[:2] != (ABI_MAGIC, 5) or size != len(payload) - ABI_BYTES
            or words[3] != 232 or begin != 256 or entry_size != 13
            or not begin <= entry_at < end <= size or entry_size > end - entry_at
            or words[8:12] != (3, 16, 3, 14)
            or words[12:28] != (6, 7, 7) + (0,) * 13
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
        'schema': 'hepta.audit.compiler-module-slot-entry.v5', 'profile': PROFILE,
        'image_sha256': digest(image), 'descriptor_sha256': digest(payload[-ABI_BYTES:]),
        'payload_sha256': digest(payload), 'callable_offset': entry_at,
        'parameters': ['readbuf', 'mutbuf', 'mutbuf'], 'returns': ['u32'],
        'effects': ['read', 'write', 'trap'], 'pointer_ownership_established': False,
        'memory_authority_required': MEMORY_AUTHORITY, 'os_entry_action': 'trap', **symbol,
    }
