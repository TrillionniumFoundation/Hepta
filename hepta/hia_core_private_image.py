"""Read and compare a complete private linked image as data, without a loader.

The HIACPL01 packet and corresponding HIACPR01 packets are explicit inputs.
Every object is independently checked, every import including unused imports
must resolve by its complete type, and each placed text byte is compared with
its object except the declared E8 rel32 fields. Each such field must equal
S - P - 4 once. The ELF headers, padding and 256-byte ABI descriptor are exact.

This establishes concrete input/output byte relationships. It does not prove
the instruction semantics of input objects, source equivalence, ownership,
termination or native qualification, and does not authorize execution.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re
import struct

from .hia_core_private_module_packet import decode_packet, PacketError, Signature
from .hia_core_private_elf import decode_private_object, PrivateElfError, PrivateObject


LINK_MAGIC = b'HIACPL01'
DESCRIPTOR_MAGIC = b'HIACPAB1'
LINK_LIMIT = 8 << 20
IMAGE_LIMIT = 8 << 20
MODULE_LIMIT = 64
BASE_ADDRESS = 0x400000
CODE_START = 256
PROCESS_ENTRY = 232
DESCRIPTOR_BYTES = 256
INITIAL_LIVE_BUDGET = 3221225728
ELF_FLAGS = int.from_bytes(b'HCP1', 'little')
_IDENT = b'\x7fELF\x02\x01\x01' + bytes(9)
_TYPES = {'u64': 1, 'usize': 2, 'u32': 3, 'u8': 4, 'bool': 5, 'readbuf': 6, 'mutbuf': 7}


class PrivateImageError(ValueError):
    """The complete image differs from its exact private link inputs."""


def _need(condition, reason):
    if not condition:
        raise PrivateImageError(reason)


def _digest(raw, expected, label):
    digest = sha256(raw).hexdigest()
    if expected is not None:
        _need(type(expected) is str and re.fullmatch(r'[0-9a-f]{64}', expected) is not None
              and digest == expected, 'externally bound complete ' + label + ' SHA256 differs')
    return digest


@dataclass(frozen=True)
class ObjectPlacement:
    module: str
    image_offset: int
    text_size: int
    object: PrivateObject


@dataclass(frozen=True)
class AppliedRelocation:
    source_module: str
    import_alias: str
    typed_symbol: str
    field_offset: int
    target_offset: int
    signed_displacement: int


@dataclass(frozen=True)
class PrivateImage:
    image_sha256: str
    link_packet_sha256: str
    byte_count: int
    image_size: int
    descriptor_offset: int
    code_end: int
    entry_offset: int
    entry_size: int
    entry_signature: Signature
    placements: tuple[ObjectPlacement, ...]
    relocations: tuple[AppliedRelocation, ...]
    code_start: int = CODE_START
    initial_live_budget: int = INITIAL_LIVE_BUDGET
    abi_version: int = 1
    declared_text_byte_relationships_checked: bool = True
    all_text_instructions_decoded: bool = False
    source_body_equivalence_proved: bool = False
    borrowed_authority_proved: bool = False
    native_qualified: bool = False


def _link_inputs(raw, module_packets, expected_sha256):
    _need(type(raw) is bytes and 32 <= len(raw) <= LINK_LIMIT, 'invalid complete HIACPL01 packet extent')
    digest = _digest(raw, expected_sha256, 'link packet')
    magic, count, name_size, version = struct.unpack_from('<8s3Q', raw)
    _need(magic == LINK_MAGIC and version == 1 and 1 <= count <= MODULE_LIMIT,
          'link packet magic, version or count differs from HIACPL01')
    _need(type(module_packets) is tuple and len(module_packets) == count
          and all(type(value) is bytes for value in module_packets)
          and sum(map(len, module_packets)) <= LINK_LIMIT,
          'provide one complete bounded HIACPR01 packet for every object, in order')
    _need(1 <= name_size <= 512 and name_size <= len(raw) - 32, 'entry typed name extent is invalid')
    try:
        entry_name = raw[32:32 + name_size].decode('ascii')
    except UnicodeError as failure:
        raise PrivateImageError('entry typed name is not ASCII') from failure
    at, inputs, modules = 32 + name_size, [], set()
    for module_packet in module_packets:
        _need(8 <= len(raw) - at, 'missing complete object length')
        size = struct.unpack_from('<Q', raw, at)[0]
        at += 8
        _need(size <= len(raw) - at, 'object extends past the complete link packet')
        body = raw[at:at + size]
        at += size
        try:
            module = decode_packet(module_packet)
            obj = decode_private_object(body, module_packet)
        except (PacketError, PrivateElfError) as failure:
            raise PrivateImageError('link input refused: ' + str(failure)) from failure
        _need(module.module not in modules, 'duplicate module input')
        modules.add(module.module)
        inputs.append((body, module, obj))
    _need(at == len(raw), 'trailing bytes after the complete link packet objects')
    return digest, entry_name, tuple(inputs)


def _placements(inputs, entry_name):
    cursor, placed, exports = CODE_START, [], {}
    for _, module, obj in inputs:
        cursor = (cursor + 15) & ~15
        _need(obj.text_size <= IMAGE_LIMIT - cursor, 'placed text exceeds the bounded image')
        placed.append(ObjectPlacement(module.module, cursor, obj.text_size, obj))
        functions = {function.name: function for function in module.functions}
        for symbol in obj.exports:
            _need(symbol.name not in exports, 'duplicate strong typed export')
            exports[symbol.name] = (cursor + symbol.text_offset, symbol.size,
                                    functions[symbol.local_name].signature(module.module))
        cursor += obj.text_size
    for placement in placed:
        for symbol in placement.object.imports:
            _need(symbol.name in exports, 'an imported complete typed interface has no provider')
    _need(entry_name in exports, 'entry is not a defined complete typed export')
    entry_offset, entry_size, signature = exports[entry_name]
    image_size = (cursor + 4095) & ~4095
    _need(image_size + DESCRIPTOR_BYTES <= IMAGE_LIMIT, 'image and descriptor exceed the bounded output')
    return tuple(placed), exports, cursor, image_size, entry_offset, entry_size, signature


def _headers(code_end, image_size):
    header = struct.pack('<16sHHIQQQIHHHHHH', _IDENT, 2, 62, 1,
                         BASE_ADDRESS + PROCESS_ENTRY, 64, 0, ELF_FLAGS, 64, 56, 3, 0, 0, 0)
    records = (
        (1, 5, 0, BASE_ADDRESS, BASE_ADDRESS, code_end, code_end, 4096),
        (1, 6, image_size, BASE_ADDRESS + image_size, BASE_ADDRESS + image_size, 0, 0, 4096),
        (0x6474e551, 6, 0, 0, 0, 0, 0, 16),
    )
    return header + b''.join(struct.pack('<IIQQQQQQ', *record) for record in records)


def _descriptor(image_size, code_end, entry_offset, entry_size, signature):
    types = tuple(_TYPES[typ] for typ in signature.parameters)
    return struct.pack('<8s31Q', DESCRIPTOR_MAGIC, 1, image_size, PROCESS_ENTRY,
                       entry_offset, entry_size, CODE_START, code_end, len(types), 16,
                       _TYPES[signature.result], 14, *types, *([0] * (16 - len(types))),
                       ELF_FLAGS, INITIAL_LIVE_BUDGET, DESCRIPTOR_BYTES, 1)


def decode_private_image(raw, link_packet, module_packets, *, expected_sha256=None, expected_link_sha256=None):
    """Compare the complete final bytes against all explicit complete inputs.

    module_packets is a tuple in the same order as the objects in HIACPL01.
    The returned entry is a data description, not an executable function.
    """
    _need(type(raw) is bytes and 4096 + DESCRIPTOR_BYTES <= len(raw) <= IMAGE_LIMIT,
          'invalid complete private image extent')
    digest = _digest(raw, expected_sha256, 'private image')
    link_digest, entry_name, inputs = _link_inputs(link_packet, module_packets, expected_link_sha256)
    placed, exports, code_end, image_size, entry_offset, entry_size, signature = _placements(inputs, entry_name)
    _need(len(raw) == image_size + DESCRIPTOR_BYTES, 'complete image plus descriptor extent differs')
    _need(raw[:PROCESS_ENTRY] == _headers(code_end, image_size),
          'ELF or program headers differ from the exact RX, empty RW and nonexecuting stack layout')
    _need(raw[PROCESS_ENTRY:CODE_START] == b'\x0f\x0b' + bytes(22),
          'process entry must be UD2 and zero padding, without a public wrapper')
    applied, cursor = [], CODE_START
    for (body, _, obj), placement in zip(inputs, placed):
        at = placement.image_offset
        _need(not any(raw[cursor:at]), 'inter-object alignment padding is not zero')
        expected_text = bytearray(body[64:64 + obj.text_size])
        for relocation in obj.relocations:
            field = at + relocation.text_offset
            target, _, _ = exports[relocation.typed_symbol]
            # Both addresses share BASE_ADDRESS; it cancels without unsigned
            # wrapping. P is the field address, not the E8 opcode address.
            value = target - field - 4
            _need(-(1 << 31) <= value < (1 << 31), 'resolved rel32 is outside the signed 32-bit range')
            struct.pack_into('<i', expected_text, relocation.text_offset, value)
            applied.append(AppliedRelocation(obj.module, relocation.import_alias,
                                             relocation.typed_symbol, field, target, value))
        _need(raw[at:at + obj.text_size] == bytes(expected_text),
              'placed text differs from its object or exact declared S-P-4 relocation')
        cursor = at + obj.text_size
    _need(cursor == code_end and not any(raw[code_end:image_size]), 'final image alignment padding is not zero')
    _need(raw[image_size:] == _descriptor(image_size, code_end, entry_offset, entry_size, signature),
          'complete private ABI descriptor differs from the resolved entry and fixed budget')
    return PrivateImage(digest, link_digest, len(raw), image_size, image_size, code_end,
                        entry_offset, entry_size, signature, placed, tuple(applied))
