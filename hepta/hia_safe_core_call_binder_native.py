"""Source-bound HIA binding for the canonical native-owned pure-call ELF subset.

Python only transports immutable bytes and decodes the bounded native inventory.
The HIA component validates both complete ELFs, all loader authorities, function
extents and every resolved call field. No hosted ELF parser or producer map runs.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import os
import struct

from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image, _source_resource_path

SOURCE = _source_resource_path("examples/hia_bootstrap/safe_core_call_binder.hepta")
SCHEMA = "hepta.hia.safe-core-call-binder-native.v1"
SELECTOR = "HEPTA_HIA_SAFE_CORE_CALL_BINDER_MANIFEST"
PROFILE = "hia.safe-core.pure-acyclic-calls.native-canonical-elf.x86_64.v1"
REQUEST = int.from_bytes(b"HIACBQ01", "little")
REPLY = int.from_bytes(b"HIACBR01", "little")
MAX_ELF = 8 << 20
MAX_TEXT = 65536
MAX_FUNCTIONS = 9
MAX_RELOCATIONS = 128
REQUEST_HEAD = struct.Struct("<8Q256s")
REPLY_HEAD = struct.Struct("<16Q")
FUNCTION_ROW = struct.Struct("<4Q")
RELOCATION_ROW = struct.Struct("<3Q")
WORKSPACE = 131072
OUTPUT = REPLY_HEAD.size + MAX_FUNCTIONS * FUNCTION_ROW.size + MAX_RELOCATIONS * RELOCATION_ROW.size + MAX_TEXT


def require(value, message):
    if not value:
        raise ValueError("E_HIA_NATIVE_CALL_BINDER: " + message)


class NativeCallELFBinder(NativeHiaJsonImage):
    def bind(self, obj, final, function_names, export):
        require(type(function_names) is tuple and 2 <= len(function_names) <= 8
                and len(set(function_names)) == len(function_names) and export in function_names,
                "explicit bounded Core closure names required")
        require(all(type(raw) is bytes and 64 <= len(raw) <= MAX_ELF for raw in (obj, final)),
                "bounded immutable object and final bytes required")
        name = export.encode("ascii")
        require(0 < len(name) <= 256 and b"\0" not in name, "bounded ASCII export required")
        header = REQUEST_HEAD.pack(REQUEST, len(obj), len(final), len(function_names),
                                   len(name), 0, 0, 0, name)
        frame = header + obj + final
        source = ctypes.create_string_buffer(frame, len(frame))
        output, scratch = ctypes.create_string_buffer(OUTPUT), ctypes.create_string_buffer(WORKSPACE)
        size = self._checked_default_entry(source, len(source), output, len(output), scratch, len(scratch))
        require(source.raw == frame, "binder changed its immutable input")
        if size == 0:
            return None
        require(REPLY_HEAD.size <= size <= OUTPUT and not any(output.raw[size:]),
                "native binding extent or zero tail differs")
        fields = REPLY_HEAD.unpack_from(output)
        (magic, text_offset, text_address, text_size, entry, plt, got, rx_offset,
         rx_address, rx_size, functions_count, relocations_count, object_text_offset,
         reserved1, reserved2, reserved3) = fields
        require(magic == REPLY and not (reserved1 or reserved2 or reserved3)
                and functions_count == len(function_names) + 1
                and 0 < relocations_count <= MAX_RELOCATIONS and 0 < text_size <= MAX_TEXT
                and entry < text_size and rx_offset == text_offset and rx_address == text_address,
                "native binding closed counters differ")
        expected = REPLY_HEAD.size + functions_count * FUNCTION_ROW.size + relocations_count * RELOCATION_ROW.size + text_size
        require(size == expected and text_offset <= len(final) - text_size,
                "native binding complete output extent differs")
        function_rows = []
        at = REPLY_HEAD.size
        for index in range(functions_count):
            ordinal, offset, count, symbol_index = FUNCTION_ROW.unpack_from(output, at)
            require(ordinal == index and count > 0 and offset <= text_size - count
                    and symbol_index == index + 2, "native function row transport differs")
            function_rows.append((offset, count))
            at += FUNCTION_ROW.size
        relocations = []
        for _ in range(relocations_count):
            offset, kind, target = RELOCATION_ROW.unpack_from(output, at)
            require(0 < offset <= text_size - 4 and kind in (0, 1)
                    and (target == 0 if kind else target < len(function_names)),
                    "native relocation row transport differs")
            relocations.append((offset, kind, target))
            at += RELOCATION_ROW.size
        text = bytes(output.raw[at:size])
        require(text == final[text_offset:text_offset + text_size],
                "native reply text is not the captured final bytes")
        functions = {}
        for index, (offset, count) in enumerate(function_rows):
            symbol = export if index == len(function_names) else "__hia_native_fn_" + str(index)
            functions[symbol] = {"name": symbol, "info": 18 if symbol == export else 2,
                                "other": 0 if symbol == export else 2, "shndx": 1,
                                "value": offset, "size": count,
                                "core_function": export if symbol == export else function_names[index]}
        calls, records = {}, []
        for offset, external, target_index in relocations:
            symbol = "abort" if external else "__hia_native_fn_" + str(target_index)
            target = plt if external else text_address + function_rows[target_index][0]
            calls[offset - 1] = "abort" if external else function_rows[target_index][0]
            records.append({"offset": offset, "symbol": symbol, "type": 4, "addend": -4,
                            "linked_target": target, "displacement": target - text_address - offset - 4})
        binding = {"profile": PROFILE, "object_sha256": sha256(obj).hexdigest(),
                   "final_image_sha256": sha256(final).hexdigest(),
                   "linked_text_sha256": sha256(text).hexdigest(),
                   "linked_text_file_offset": text_offset, "linked_text_vaddr": text_address,
                   "entry_symbol": export, "entry_offset": entry,
                   "relocations": records, "function_extents": [
                       {"symbol": symbol, "core_function": row["core_function"],
                        "offset": row["value"], "bytes": row["size"],
                        "sha256": sha256(text[row["value"]:row["value"] + row["size"]]).hexdigest()}
                       for symbol, row in functions.items()],
                   "dynamic_binding": "NOW", "external_semantics": "libc abort is nonreturning",
                   "producer_symbol_map_consumed": False, "hosted_ELF_parser_used": False,
                   "native_canonical_section_and_symbol_order_required": True}
        return {"text": text, "text_vaddr": text_address, "entry": entry,
                "calls": calls, "functions": functions, "binding": binding,
                "executable_segment": {"type": 1, "flags": 5, "offset": rx_offset,
                    "addr": rx_address, "filesz": rx_size, "memsz": rx_size, "align": 4096},
                "got_vaddr": got}


def selected_call_binder():
    manifest = os.environ.get(SELECTOR)
    if manifest is None:
        return None
    require(bool(manifest), "selector must not be empty")
    return _installed_json_image(manifest, SOURCE, SCHEMA, NativeCallELFBinder)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
