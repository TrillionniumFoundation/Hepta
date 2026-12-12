"""Independent bounded A64 relocatable-container binding to the text model.

The two public entry points consume immutable Core and object bytes only.
They do not import a producer, object writer, linker, inspector or executable
loader. This narrow profile deliberately rejects other valid object layouts.
See docs/HIA_ARM64_OBJECT_VALIDATION.md for the format references and limits.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
import struct

from .hia_arm64_text_decode import Arm64TextRejected
from .hia_arm64_text_validation import PROFILE as TEXT_PROFILE
from .hia_arm64_text_validation import TextEquivalence, validate_scalar_text

MACHO_PROFILE = "hepta.hia.arm64.macho-object-scalar-model.v1"
ELF_PROFILE = "hepta.hia.arm64.elf-object-scalar-model.v1"
MAX_OBJECT_BYTES = 8192
MAX_TEXT_BYTES = 4096
_C_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}\Z")


class Arm64ObjectRejected(Arm64TextRejected):
    """The supplied bytes did not establish this closed object/model claim."""


def _need(ok, reason):
    if not ok:
        raise Arm64ObjectRejected(reason)


def _object(data):
    _need(type(data) is bytes and 32 <= len(data) <= MAX_OBJECT_BYTES,
          "bounded immutable object bytes required")
    return data


def _span(data, offset, size):
    _need(type(offset) is int and type(size) is int and 0 <= offset <= len(data)
          and 0 <= size <= len(data) - offset, "object file range is outside bytes")
    return data[offset:offset + size]


def _unpack(data, offset, fmt):
    return struct.unpack(fmt, _span(data, offset, struct.calcsize(fmt)))


def _align(value, alignment):
    return (value + alignment - 1) // alignment * alignment


def _zero_gap(data, start, end):
    _need(start <= end and not any(_span(data, start, end - start)),
          "nonzero or overlapping object padding")


def _text_size(size):
    _need(type(size) is int and 0 < size <= MAX_TEXT_BYTES and size % 4 == 0,
          "bounded complete A64 text required")


def _strings(data, *, max_bytes):
    """Read every string, so suffix aliases and extra unused names cannot hide."""
    _need(type(data) is bytes and 1 <= len(data) <= max_bytes
          and data[0] == data[-1] == 0, "complete bounded string table required")
    result = {0: ""}
    position = 1
    while position < len(data):
        end = data.find(b"\0", position)
        _need(end > position and end - position <= 193,
              "nonempty bounded string-table entry required")
        try:
            value = data[position:end].decode("ascii")
        except UnicodeDecodeError as error:
            raise Arm64ObjectRejected("ASCII string-table entry required") from error
        result[position] = value
        position = end + 1
    _need(position == len(data), "unconsumed string-table bytes")
    return result


@dataclass(frozen=True)
class _Container:
    kind: str
    text_offset: int
    text_size: int
    symbol_offset: int
    symbol_index: int
    object_symbol: str
    core_export: str
    declared_symbol_size: int | None


def _macho(data):
    """Parse the declared Mach-O records and bind every byte of their layout."""
    header = _unpack(data, 0, "<8I")
    _need(header == (0xFEEDFACF, 0x0100000C, 0, 1, 4, 280, 0, 0),
          "fixed little-endian arm64 MH_OBJECT header required")
    command_end = 32 + header[5]
    commands = {}
    position = 32
    for kind, size in ((0x19, 152), (0x32, 24), (2, 24), (0x0B, 80)):
        observed = _unpack(data, position, "<II")
        _need(observed == (kind, size) and position + size <= command_end,
              "exact Mach-O load-command inventory required")
        _span(data, position, size)
        commands[kind] = position
        position += size
    _need(position == command_end, "unconsumed Mach-O command bytes")

    segment = _unpack(data, commands[0x19], "<II16sQQQQiiII")
    section = _unpack(data, commands[0x19] + 72, "<16s16sQQIIIIIIII")
    sectname, segname, address, size, text_at, alignment, reloc_at, reloc_count, flags, r1, r2, r3 = section
    _text_size(size)
    _need(sectname == b"__text" + b"\0" * 10
          and segname == b"__TEXT" + b"\0" * 10
          and address == 0 and alignment == 4 and flags == 0x80000400
          and (reloc_count, r1, r2, r3) == (0, 0, 0, 0),
          "sole ordinary complete Mach-O instruction section required")
    _need(segment == (0x19, 152, b"\0" * 16, 0, size, text_at, size,
                      7, 7, 1, 0),
          "exact unnamed Mach-O object segment required")
    _need(text_at == _align(command_end, 16),
          "fixed Mach-O section file alignment required")
    _span(data, text_at, size)
    _zero_gap(data, command_end, text_at)
    _need(reloc_at == _align(text_at + size, 8),
          "empty Mach-O relocation position required")

    build = _unpack(data, commands[0x32], "<6I")
    _need(build == (0x32, 24, 1, 13 << 16, 0, 0),
          "only the fixed macOS 13 object declaration is supported")
    _, _, symbol_at, symbol_count, strings_at, string_size = _unpack(data, commands[2], "<6I")
    _need(symbol_count == 1 and symbol_at == reloc_at
          and strings_at == symbol_at + 16 and strings_at + string_size == len(data),
          "sole complete Mach-O symbol/string tables required")
    _zero_gap(data, text_at + size, symbol_at)
    dynamic = _unpack(data, commands[0x0B], "<20I")
    _need(dynamic == (0x0B, 80, 0, 0, 0, 1, 1, 0) + (0,) * 12,
          "no Mach-O imports, indirect symbols or external relocations allowed")
    index, symbol_type, section_index, description, value = _unpack(data, symbol_at, "<IBBHQ")
    _need((index, symbol_type, section_index, description, value) == (1, 0x0F, 1, 0, 0),
          "sole strong Mach-O section export must start at whole text")
    names = _strings(_span(data, strings_at, string_size), max_bytes=195)
    _need(tuple(names) == (0, 1), "exact Mach-O symbol string inventory required")
    name = names[1]
    _need(name.startswith("_") and _C_NAME.fullmatch(name[1:]) is not None,
          "ordinary Darwin C symbol spelling required")
    return _Container("macho64-arm64-relocatable", text_at, size, symbol_at, 0,
                      name, name[1:], None)


def _elf(data):
    """Parse ELF64 tables independently; OSABI zero is not an Android witness."""
    header = _unpack(data, 0, "<16sHHIQQQIHHHHHH")
    ident, kind, machine, version, entry, phoff, shoff, flags, ehsize, phsize, phnum, shsize, shnum, shstrindex = header
    _need(ident == b"\x7fELF\x02\x01\x01\x00" + b"\0" * 8
          and (kind, machine, version, entry, phoff, flags, ehsize, phsize,
               phnum, shsize, shnum, shstrindex) == (1, 183, 1, 0, 0, 0, 64, 0, 0, 64, 7, 5),
          "fixed generic-OSABI little-endian AArch64 ET_REL header required")
    _need(shoff >= 64 and shoff % 8 == 0 and shoff + 7 * 64 == len(data),
          "complete final ELF section table required")
    sections = [_unpack(data, shoff + number * 64, "<IIQQQQIIQQ")
                for number in range(7)]
    _need(sections[0] == (0,) * 10, "zero ELF null section required")
    # Independent ELF declarations: type, flags, alignment, entry-size, link, info.
    expected = ((1, 6, 16, 0, 0, 0),
                (4, 0, 8, 24, 3, 1),
                (2, 0, 8, 24, 4, 3),
                (3, 0, 1, 0, 0, 0),
                (3, 0, 1, 0, 0, 0),
                (1, 0, 1, 0, 0, 0))
    cursor = 64
    for number, required in enumerate(expected, 1):
        _, typ, secflags, address, offset, size, link, info, alignment, entsize = sections[number]
        _need((typ, secflags, alignment, entsize, link, info) == required and address == 0,
              "exact ELF section declarations required")
        _need(offset == _align(cursor, alignment) and offset + size <= shoff,
              "ordered nonoverlapping ELF section ranges required")
        _zero_gap(data, cursor, offset)
        _span(data, offset, size)
        cursor = offset + size
    _need(shoff == _align(cursor, 8), "unconsumed ELF payload before section table")
    _zero_gap(data, cursor, shoff)
    text = sections[1]
    _text_size(text[5])
    _need(sections[2][5] == 0 and sections[3][5] == 4 * 24
          and sections[6][5] == 0,
          "empty ELF relocations/stack note and exactly four symbols required")

    section_names = _strings(_span(data, sections[5][4], sections[5][5]), max_bytes=256)
    wanted_names = ("", ".text", ".rela.text", ".symtab", ".strtab",
                    ".shstrtab", ".note.GNU-stack")
    _need(tuple(section_names.values()) == wanted_names,
          "exact complete ELF section-name strings required")
    _need(tuple(row[0] for row in sections) == tuple(section_names),
          "ELF section names must address complete unique strings")

    names = _strings(_span(data, sections[4][4], sections[4][5]), max_bytes=197)
    _need(len(names) == 3 and tuple(names.values())[:2] == ("", "$x"),
          "exact ELF code-mapping/export string inventory required")
    name_indices = tuple(names)
    export_index = name_indices[2]
    name = names[export_index]
    _need(_C_NAME.fullmatch(name) is not None, "ordinary ELF C export required")
    symbol_at = sections[3][4]
    symbols = [_unpack(data, symbol_at + number * 24, "<IBBHQQ")
               for number in range(4)]
    _need(symbols[0] == (0,) * 6 and symbols[1] == (0, 3, 0, 1, 0, 0),
          "exact ELF null and local section symbols required")
    _need(symbols[2] == (name_indices[1], 0, 0, 1, 0, 0),
          "sole local A64 mapping symbol must begin whole text")
    _need(symbols[3] == (export_index, 0x12, 0, 1, 0, text[5]),
          "sole strong default-PCS ELF function must cover whole text")
    return _Container("elf64-aarch64-relocatable", text[4], text[5],
                      symbol_at + 72, 3, name, name, text[5])


@dataclass(frozen=True)
class ObjectEquivalence:
    """Immutable observation of object bytes; never an execution permission."""
    profile: str
    object_format: str
    object_sha256: str
    object_bytes: int
    text_file_offset: int
    text_bytes: int
    symbol_file_offset: int
    symbol_index: int
    object_symbol: str
    declared_symbol_size: int | None
    text_model: TextEquivalence

    def evidence(self):
        macho = self.profile == MACHO_PROFILE
        return {
            "schema": self.profile,
            "status": "matched_object_text_under_explicit_model",
            "object_format": self.object_format,
            "object_sha256": self.object_sha256,
            "object_bytes": self.object_bytes,
            "core_sha256": self.text_model.core_sha256,
            "canonical_core_sha256": self.text_model.canonical_core_sha256,
            "text_sha256": self.text_model.text_sha256,
            "text_file_offset": self.text_file_offset,
            "text_bytes": self.text_bytes,
            "symbol_file_offset": self.symbol_file_offset,
            "symbol_index": self.symbol_index,
            "object_symbol": self.object_symbol,
            "core_export": self.text_model.export,
            "declared_symbol_size": self.declared_symbol_size,
            "object_binding": True,
            "whole_text_model": self.text_model.evidence(),
            "encoded_platform": ({"platform": "macos", "minimum": "13.0.0",
                                  "segment_maxprot": 7, "segment_initprot": 7}
                                 if macho else {"osabi": 0, "abi_version": 0,
                                                "machine": 183,
                                                "empty_nonexec_stack_note": True}),
            "platform_runtime_qualified": False,
            "abi_execution_qualified": False,
            "final_image_binding": False,
            "loaded_bytes_binding": False,
            "loaded_rx_observed": False,
            "producer_reemission_used": False,
            "solver_used": False,
            "native_execution_observed": False,
            "formal_model_proof_checked": False,
            "execution_authority": False,
            "global_safety_claim": False,
        }


def _bind(core_bytes, object_bytes, container, profile):
    text = _span(object_bytes, container.text_offset, container.text_size)
    try:
        model = validate_scalar_text(core_bytes, text, profile=TEXT_PROFILE)
    except Arm64TextRejected as error:
        raise Arm64ObjectRejected("text model did not establish object: " + str(error)) from error
    _need(model.export == container.core_export,
          "actual sole object export differs from verified Core function")
    return ObjectEquivalence(profile, container.kind, hashlib.sha256(object_bytes).hexdigest(),
                             len(object_bytes), container.text_offset, container.text_size,
                             container.symbol_offset, container.symbol_index,
                             container.object_symbol, container.declared_symbol_size, model)


def validate_macho_scalar_object(core_bytes, object_bytes):
    """Bind one exact macOS-declared arm64 MH_OBJECT to the existing text model."""
    data = _object(object_bytes)
    return _bind(core_bytes, data, _macho(data), MACHO_PROFILE)


def validate_elf_scalar_object(core_bytes, object_bytes):
    """Bind generic AArch64 ET_REL; this does not establish Android runtime ABI."""
    data = _object(object_bytes)
    return _bind(core_bytes, data, _elf(data), ELF_PROFILE)
