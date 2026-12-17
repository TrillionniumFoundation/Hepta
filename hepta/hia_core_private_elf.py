"""Independent, data-only reader for canonical HCP1 private Core ELF objects.

The input HIACPR01 packet supplies the exact typed interfaces and source calls.
This reader checks every ELF metadata field and all canonical layout bytes,
each external E8 relocation and the complete exported private entry prefixes.
It hashes the whole object, including text, but does not decode all text as
instructions or prove that a body implements its HIA source. Passing is not
native qualification, borrow authority, termination or an ISA safety proof.

There is no producer, compiler, loader, FFI, process or filesystem dependency.
Only the separate pure-data packet reader is used to admit the input packet.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re
import struct

from .hia_core_private_module_packet import decode_packet, PacketError


PROFILE = 'hia.core-private-slots-budget.v1-linux-x86_64'
OBJECT_LIMIT = 1 << 20
RELOCATION_LIMIT = 12000
ELF_IDENT = b'\x7fELF\x02\x01\x01' + bytes(9)
ELF_FLAGS = int.from_bytes(b'HCP1', 'little')
SECTION_NAMES = b'\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0'
_HEADER = struct.Struct('<16sHHIQQQIHHHHHH')
_SECTION = struct.Struct('<IIQQQQIIQQ')
_SYMBOL = struct.Struct('<IBBHQQ')
_RELA = struct.Struct('<QQq')


class PrivateElfError(ValueError):
    """An object violates the exact packet-bound private ELF data contract."""


def _need(condition, message):
    if not condition:
        raise PrivateElfError(message)


def _extent(raw, offset, size, label):
    _need(type(offset) is int and type(size) is int and 0 <= offset <= len(raw)
          and 0 <= size <= len(raw) - offset, label + ' is outside the complete object')
    return raw[offset:offset + size]


def _digest(raw, expected):
    digest = sha256(raw).hexdigest()
    if expected is not None:
        _need(type(expected) is str and re.fullmatch(r'[0-9a-f]{64}', expected) is not None
              and digest == expected, 'externally bound complete object SHA256 differs')
    return digest


@dataclass(frozen=True)
class Section:
    name: str
    offset: int
    size: int


@dataclass(frozen=True)
class PrivateSymbol:
    index: int
    name: str
    local_name: str
    defined: bool
    text_offset: int
    size: int
    frame_bytes: int | None
    packed_frame_cost: int | None
    checked_entry_bytes: int


@dataclass(frozen=True)
class PrivateRelocation:
    text_offset: int
    symbol_index: int
    import_alias: str
    typed_symbol: str
    addend: int


@dataclass(frozen=True)
class PrivateObject:
    module: str
    object_sha256: str
    packet_sha256: str
    source_sha256: str
    byte_count: int
    text_size: int
    sections: tuple[Section, ...]
    exports: tuple[PrivateSymbol, ...]
    imports: tuple[PrivateSymbol, ...]
    relocations: tuple[PrivateRelocation, ...]
    profile: str = PROFILE
    complete_metadata_checked: bool = True
    exported_entry_prefixes_checked: bool = True
    all_text_instructions_decoded: bool = False
    source_body_equivalence_proved: bool = False
    borrowed_authority_proved: bool = False
    native_qualified: bool = False


def _memory(opcode, register, base, displacement):
    """Canonical low-GPR x86-64 memory operand with disp8 or disp32."""
    short = -128 <= displacement <= 127
    modrm = (0x40 if short else 0x80) | (register << 3) | base
    return bytes((0x48, opcode, modrm)) + struct.pack('<b' if short else '<i', displacement)


def _entry_prefix(function):
    # read_value_name interns distinct SSA identities in encounter order. Every
    # admitted identity has one definition, so the maximum index is n - 1.
    # Numeric vN spelling is not the index and is never used in this formula.
    count = function.distinct_value_names
    _need(1 <= count <= 2048, 'source has an invalid private frame value count')
    frame = (count + 1) * 16 + 640
    cost = (frame + 16) * 512 + 1
    packed_cost = struct.pack('<I', cost)
    prefix = bytearray.fromhex('f7 c2 ff 01 00 00 74 09 48 81 fa')
    prefix.extend(packed_cost)
    prefix.extend(bytes.fromhex('73 02 0f 0b 48 81 ea'))
    prefix.extend(packed_cost)
    prefix.extend(bytes.fromhex('55 48 89 e5'))
    remaining = frame
    while remaining:
        amount = min(remaining, 4096)
        prefix.extend(bytes.fromhex('48 81 ec') + struct.pack('<I', amount)
                      + bytes.fromhex('48 8b 04 24'))
        remaining -= amount
    # Save the decremented value in RDX and caller-owned result pointer in RSI.
    prefix.extend(bytes.fromhex('48 89 55 f0 48 89 75 f8'))
    for index, (_, typ) in enumerate(function.parameters):
        prefix.extend(_memory(0x8b, 0, 7, index * 16))
        prefix.extend(_memory(0x89, 0, 5, -32 - index * 16))
        if typ in ('readbuf', 'mutbuf'):
            prefix.extend(_memory(0x8b, 0, 7, index * 16 + 8))
            prefix.extend(_memory(0x89, 0, 5, -24 - index * 16))
    return bytes(prefix), frame, cost


def _read_sections(raw, table, packet):
    _need(table >= 64 and table % 8 == 0 and table + 7 * 64 == len(raw),
          'seven section headers must be aligned and end the complete object')
    _extent(raw, table, 448, 'section table')
    rows = tuple(_SECTION.unpack_from(raw, table + index * 64) for index in range(7))
    # name/type/flags/address/link/info/alignment/entry-size are fixed. Only
    # extents are variable, and the following equations cover every file byte.
    metadata = (
        (0, 0, 0, 0, 0, 0, 0, 0), (1, 1, 6, 0, 0, 0, 16, 0),
        (7, 2, 0, 0, 3, 2, 8, 24), (15, 3, 0, 0, 0, 0, 1, 0),
        (23, 3, 0, 0, 0, 0, 1, 0), (33, 1, 0, 0, 0, 0, 1, 0),
        (49, 4, 0, 0, 2, 1, 8, 24),
    )
    for index, row in enumerate(rows):
        _need(row[:4] + row[6:] == metadata[index], 'section metadata differs from canonical HCP1')
        _extent(raw, row[4], row[5], 'section ' + str(index))
    _need(rows[0][4:6] == (0, 0), 'null section must be entirely zero')
    text_size = rows[1][5]
    _need(text_size > 0, 'private text is empty')
    symbol_size = (2 + len(packet.exports) + len(packet.imports)) * 24
    symbol_at = (64 + text_size + 7) & ~7
    string_at = symbol_at + symbol_size
    string_size = rows[3][5]
    _need(string_size > 0, 'symbol string table is empty')
    names_at = string_at + string_size
    reloc_at = (names_at + len(SECTION_NAMES) + 7) & ~7
    reloc_size = rows[6][5]
    _need(reloc_size % 24 == 0 and reloc_size // 24 <= RELOCATION_LIMIT,
          'relocation table has an invalid record extent')
    extents = ((0, 0), (64, text_size), (symbol_at, symbol_size),
               (string_at, string_size), (names_at, len(SECTION_NAMES)),
               (names_at + len(SECTION_NAMES), 0), (reloc_at, reloc_size))
    _need(all(row[4:6] == expected for row, expected in zip(rows, extents)),
          'section extents are not the canonical contiguous layout')
    _need(reloc_at + reloc_size == table, 'RELA must immediately precede the final section table')
    _need(_extent(raw, names_at, len(SECTION_NAMES), 'section names') == SECTION_NAMES,
          'complete section-name table differs')
    _need(not any(_extent(raw, 64 + text_size, symbol_at - 64 - text_size, 'text alignment'))
          and not any(_extent(raw, names_at + len(SECTION_NAMES),
                              reloc_at - names_at - len(SECTION_NAMES), 'RELA alignment')),
          'alignment padding must be zero')
    names = ('', '.text', '.symtab', '.strtab', '.shstrtab', '.note.GNU-stack', '.rela.text')
    sections = tuple(Section(name, offset, size) for name, (offset, size) in zip(names, extents))
    return sections


def _read_symbols(raw, text, sections, packet):
    symtab, strtab = sections[2], sections[3]
    _need(_extent(raw, symtab.offset, 24, 'null symbol') == bytes(24), 'null symbol must be zero')
    _need(_SYMBOL.unpack_from(raw, symtab.offset + 24) == (0, 3, 0, 1, 0, 0),
          'the second symbol must be the sole local .text section symbol')
    functions = {function.name: function for function in packet.functions}
    interfaces = [(name, functions[name].signature(packet.module), True) for name in packet.exports]
    interfaces.extend((item.alias, item.signature, False) for item in packet.imports)
    expected_strings = bytearray(b'\0')
    exports, imports = [], []
    for ordinal, (local, signature, defined) in enumerate(interfaces):
        index = ordinal + 2
        name = signature.private_symbol()
        row = _SYMBOL.unpack_from(raw, symtab.offset + index * 24)
        name_at, info, other, section, value, size = row
        _need((name_at, info, other, section) == (len(expected_strings), 0x12, 2, int(defined)),
              'symbol order, visibility or type differs from the packet interface')
        expected_strings.extend(name.encode('ascii') + b'\0')
        frame = cost = None
        checked = 0
        if defined:
            body = _extent(text, value, size, 'exported function')
            prefix, frame, cost = _entry_prefix(functions[local])
            _need(len(body) > len(prefix) and body.startswith(prefix),
                  'export does not begin with its source-bound private budget, probes and slots')
            checked = len(prefix)
        else:
            _need(value == size == 0, 'undefined private import must have zero value and extent')
        symbol = PrivateSymbol(index, name, local, defined, value, size, frame, cost, checked)
        (exports if defined else imports).append(symbol)
    _need(_extent(raw, strtab.offset, strtab.size, 'symbol strings') == bytes(expected_strings),
          'complete string table differs from the exact packet typed namespaces')
    return tuple(exports), tuple(imports)


def _regions(text_size, exports, packet):
    """Bind known export spans and intervening source-function groups in order."""
    ordinals = {function.name: index for index, function in enumerate(packet.functions)}
    ordered = sorted(exports, key=lambda symbol: ordinals[symbol.local_name])
    regions, start, source_index = [], 0, 0
    for symbol in ordered:
        index = ordinals[symbol.local_name]
        _need(symbol.text_offset >= start, 'export spans overlap or contradict source function order')
        gap_functions = packet.functions[source_index:index]
        _need((symbol.text_offset > start) == bool(gap_functions),
              'export position or extent omits or inserts a source function region')
        if gap_functions:
            regions.append((start, symbol.text_offset, gap_functions, 0))
        regions.append((symbol.text_offset, symbol.text_offset + symbol.size,
                        (packet.functions[index],), symbol.checked_entry_bytes))
        start, source_index = symbol.text_offset + symbol.size, index + 1
    tail_functions = packet.functions[source_index:]
    _need((text_size > start) == bool(tail_functions), 'text tail does not match the retained source functions')
    if tail_functions:
        regions.append((start, text_size, tail_functions, 0))
    return tuple(regions)


def _read_relocations(raw, text, sections, exports, imports, packet):
    table = sections[6]
    by_index = {symbol.index: symbol for symbol in imports}
    aliases = {item.alias for item in packet.imports}
    relocations, previous_end = [], 0
    for at in range(table.offset, table.offset + table.size, 24):
        offset, info, addend = _RELA.unpack_from(raw, at)
        index, kind = info >> 32, info & 0xffffffff
        _need(kind == 4 and addend == -4 and index in by_index,
              'RELA requires an undefined typed import, PLT32 and addend -4')
        _need(1 <= offset <= len(text) - 4 and offset >= previous_end,
              'relocation is out of bounds, duplicated, overlapping or unordered')
        _need(text[offset - 1] == 0xe8 and text[offset:offset + 4] == bytes(4),
              'unresolved displacement must be four zero bytes immediately after E8')
        symbol = by_index[index]
        relocations.append(PrivateRelocation(offset, index, symbol.local_name, symbol.name, addend))
        previous_end = offset + 4
    # Metadata alone cannot establish instruction boundaries. The exact E8
    # byte relation is checked, and that limitation remains explicit above.
    cursor = 0
    for start, end, functions, prefix_size in _regions(len(text), exports, packet):
        expected = tuple(call.target for function in functions for call in function.calls if call.target in aliases)
        actual = []
        while cursor < len(relocations) and relocations[cursor].text_offset - 1 < end:
            record = relocations[cursor]
            _need(record.text_offset - 1 >= start + prefix_size and record.text_offset + 4 <= end,
                  'external relocation intersects an entry prefix or source function boundary')
            actual.append(record.import_alias)
            cursor += 1
        _need(tuple(actual) == expected, 'external relocation targets do not match source call order and counts')
    _need(cursor == len(relocations), 'relocations remain outside the complete text regions')
    return tuple(relocations)


def decode_private_object(raw, module_packet, *, expected_sha256=None, expected_packet_sha256=None):
    """Read one complete object and its complete packet without executing text."""
    _need(type(raw) is bytes and 64 + 448 <= len(raw) <= OBJECT_LIMIT,
          'invalid complete HCP1 object extent')
    digest = _digest(raw, expected_sha256)
    try:
        packet = decode_packet(module_packet, expected_sha256=expected_packet_sha256)
    except PacketError as failure:
        raise PrivateElfError('module packet refused: ' + str(failure)) from failure
    header = _HEADER.unpack_from(raw)
    ident, kind, machine, version, entry, phoff, table, flags, ehsize, phentsize, phnum, shentsize, shnum, shstr = header
    _need((ident, kind, machine, version, entry, phoff, flags, ehsize, phentsize, phnum, shentsize, shnum, shstr)
          == (ELF_IDENT, 1, 62, 1, 0, 0, ELF_FLAGS, 64, 0, 0, 64, 7, 4),
          'ELF header does not select the exact private HCP1 relocatable profile')
    sections = _read_sections(raw, table, packet)
    text = _extent(raw, sections[1].offset, sections[1].size, 'private text')
    exports, imports = _read_symbols(raw, text, sections, packet)
    relocations = _read_relocations(raw, text, sections, exports, imports, packet)
    return PrivateObject(packet.module, digest, packet.packet_sha256, packet.source_sha256,
                         len(raw), len(text), sections, exports, imports, relocations)
