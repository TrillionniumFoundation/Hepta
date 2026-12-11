"""Independent ELF binding for the no-import scalar selfhost delivery profile.

This module consumes only supplied ELF bytes and the admitted Core export name.
It does not import the compiler, encoder or shared-output adapter.  The existing
Safe Core abort/PLT profile remains a separate, unchanged entry point.
"""
from __future__ import annotations

from hashlib import sha256
import struct

from .elf_shared_abi import inspect_owned_shared_elf
from .hia_safe_core_elf import _ELF, _elf_hash, _gnu_hash, require
from .hia_safe_core_x64 import decode, SELFHOST_SCALAR_DECODER_PROFILE


ELF_PROFILE = "hia.safe-core.selfhost-scalar.no-import-elf.x86_64.v1"
NULL_SYMBOL = {"name": "", "info": 0, "other": 0, "shndx": 0, "value": 0, "size": 0}


def _inventory(elf, expected):
    require(set(elf.by_name) == set(expected), "no-import section inventory differs")
    for name, (typ, flags) in expected.items():
        section = elf.section(name, typ)
        require(section["flags"] == flags, "section authority differs: " + name)
    null = elf.section("", 0)
    require(all(null[key] == 0 for key in ("index", "flags", "addr", "offset", "size",
                                         "link", "info", "align", "entsize")),
            "null section carries authority")
    require(elf.unpack("<H", 62)[0] == elf.section(".shstrtab", 3)["index"],
            "section names do not use the declared string table")
    ranges = sorted((s["offset"], s["offset"] + s["size"])
                    for s in elf.sections if s["size"])
    require(all(start >= 64 for start, _ in ranges) and
            all(left[1] <= right[0] for left, right in zip(ranges, ranges[1:])),
            "section bytes overlap each other or the ELF header")
    shoff = elf.unpack("<Q", 40)[0]
    shend = shoff + 64 * len(elf.sections)
    require(all(end <= shoff or start >= shend for start, end in ranges),
            "section data overlaps the section-header table")


def _lookup(final, tags, export, expected_symbol):
    symbols = final.symbols(".dynsym")
    require(symbols == [NULL_SYMBOL, expected_symbol],
            "no-import dynamic symbols are not exactly null and the checked export")
    strings, symtab = final.section(".dynstr", 3), final.section(".dynsym", 11)
    require(strings["data"] == b"\0" + export.encode("ascii") + b"\0" and
            symtab["link"] == strings["index"] and symtab["info"] == 1 and
            tags[5] == strings["addr"] and tags[6] == symtab["addr"] and
            tags[10] == strings["size"] and tags[11] == 24,
            "loader string/symbol authority differs from loaded sections")

    table = final.section(".hash", 5)
    require(table["link"] == symtab["index"] and table["entsize"] == 4 and
            tags[4] == table["addr"] and table["size"] >= 8,
            "SysV lookup authority differs")
    buckets, chains = struct.unpack_from("<II", table["data"])
    require(1 <= buckets <= 64 and chains == 2 and
            table["size"] == 8 + 4 * (buckets + chains), "SysV lookup shape differs")
    words = struct.unpack("<" + "I" * (buckets + chains), table["data"][8:])
    heads, nexts = words[:buckets], words[buckets:]
    require(nexts[0] == 0 and all(index < chains for index in words),
            "SysV lookup index is outside the closed table")
    seen = set()
    for bucket, index in enumerate(heads):
        while index:
            require(index not in seen and _elf_hash(symbols[index]["name"]) % buckets == bucket,
                    "SysV lookup has a cycle, duplicate or wrong bucket")
            seen.add(index)
            index = nexts[index]
    require(seen == {1}, "SysV lookup does not resolve exactly the checked export")

    table = final.section(".gnu.hash", 0x6ffffff6)
    require(table["link"] == symtab["index"] and tags[0x6ffffef5] == table["addr"] and
            table["size"] >= 16, "GNU lookup authority differs")
    count, first, bloom_size, shift = struct.unpack_from("<IIII", table["data"])
    require(1 <= count <= 64 and first == 1 and bloom_size in {1, 2, 4, 8} and shift < 32 and
            table["size"] == 16 + bloom_size * 8 + count * 4 + 4,
            "GNU lookup shape differs")
    bloom = list(struct.unpack_from("<" + "Q" * bloom_size, table["data"], 16))
    buckets = list(struct.unpack_from("<" + "I" * count, table["data"], 16 + bloom_size * 8))
    chain = struct.unpack_from("<I", table["data"], table["size"] - 4)[0]
    value = _gnu_hash(export)
    expected_bloom, expected_buckets = [0] * bloom_size, [0] * count
    expected_bloom[(value // 64) % bloom_size] = (1 << (value % 64)) | (1 << ((value >> shift) % 64))
    expected_buckets[value % count] = 1
    require(bloom == expected_bloom and buckets == expected_buckets and chain == value | 1,
            "GNU lookup does not exactly resolve the checked export")


def bind_selfhost_scalar_artifact(object_bytes, final_bytes, export):
    """Bind the entire no-import image without trusting producer symbol maps."""
    obj, final = _ELF(object_bytes, 1), _ELF(final_bytes, 3)
    inspect_owned_shared_elf(final_bytes, (export,))
    _inventory(obj, {"": (0, 0), ".text": (1, 6), ".symtab": (2, 0),
                     ".strtab": (3, 0), ".shstrtab": (3, 0),
                     ".note.GNU-stack": (1, 0), ".rela.text": (4, 0)})
    _inventory(final, {"": (0, 0), ".hash": (5, 2), ".gnu.hash": (0x6ffffff6, 2),
                       ".dynsym": (11, 2), ".dynstr": (3, 2), ".text": (1, 6),
                       ".eh_frame": (1, 2), ".dynamic": (6, 3), ".symtab": (2, 0),
                       ".strtab": (3, 0), ".shstrtab": (3, 0)})
    source, linked = obj.section(".text", 1), final.section(".text", 1)
    require(source["addr"] == 0 and 0 < source["size"] <= 65536 and
            source["data"] == linked["data"],
            "complete no-relocation object and final text bytes differ")
    require(obj.section(".note.GNU-stack")["size"] == final.section(".eh_frame")["size"] == 0,
            "nonempty stack note or unwind metadata is outside the profile")
    rel = obj.section(".rela.text", 4)
    require(rel["size"] == 0 and rel["entsize"] == 24 and
            rel["link"] == obj.section(".symtab")["index"] and rel["info"] == source["index"],
            "selfhost scalar object contains a relocation")
    source_symbols = obj.symbols(".symtab")
    require(len(source_symbols) == 3 and source_symbols[0] == NULL_SYMBOL and
            source_symbols[1] == dict(NULL_SYMBOL, info=3, shndx=source["index"]),
            "object symbols are not null, text section and a single export")
    function = source_symbols[2]
    entry = function["value"]
    require(function == {"name": export, "info": 18, "other": 0, "shndx": source["index"],
                         "value": entry, "size": source["size"] - entry} and
            0 < entry < source["size"] and obj.section(".symtab")["info"] == 2 and
            obj.section(".symtab")["link"] == obj.section(".strtab")["index"] and
            obj.section(".strtab")["data"] == b"\0" + export.encode("ascii") + b"\0",
            "object wrapper does not exactly bound the exported suffix")
    final_function = dict(function, shndx=linked["index"], value=linked["addr"] + entry)

    # Every allocated section is bound to the loader's actual file mapping.
    for section in final.sections:
        if section["flags"] & 2 and section["size"]:
            final.load_binding(section, 6 if section["flags"] & 1 else 5 if section["flags"] & 4 else 4)
    loads = [segment for segment in final.segments if segment["type"] == 1]
    require(len(loads) == 4 and [s["flags"] for s in loads] == [4, 5, 4, 6],
            "no-import load segment inventory differs")
    textload = final.load_binding(linked, 5)
    require(loads[1] == textload and textload["offset"] == linked["offset"] and
            textload["addr"] == linked["addr"] and textload["filesz"] == linked["size"],
            "executable segment contains unbound bytes")
    metadata_end = max(s["offset"] + s["size"] for s in final.sections
                       if s["name"] in {".hash", ".gnu.hash", ".dynsym", ".dynstr"})
    require(loads[0]["offset"] == loads[0]["addr"] == 0 and loads[0]["filesz"] == metadata_end and
            loads[2]["offset"] == final.section(".eh_frame")["offset"] and
            loads[2]["addr"] == final.section(".eh_frame")["addr"] and loads[2]["filesz"] == 0,
            "read-only metadata load mapping differs")
    phoff = final.unpack("<Q", 32)[0]
    require(phoff >= 64 and phoff + 56 * len(final.segments) <= loads[0]["filesz"] and
            all(s["offset"] >= phoff + 56 * len(final.segments) for s in final.sections if s["size"]),
            "loaded section overlaps the program-header table")

    dynamic = final.section(".dynamic", 6)
    writable = final.load_binding(dynamic, 6)
    require(writable == loads[3] and writable["offset"] == dynamic["offset"] and
            writable["addr"] == dynamic["addr"] and writable["filesz"] == dynamic["size"] and
            dynamic["entsize"] == 16 and dynamic["link"] == final.section(".dynstr")["index"] and
            16 <= dynamic["size"] <= 16 * 64 and dynamic["size"] % 16 == 0,
            "dynamic section differs from the sole writable load")
    authorities = [s for s in final.segments if s["type"] == 2]
    require(authorities == [dict(writable, type=2, align=8)],
            "PT_DYNAMIC is not exactly the checked loader table")
    stacks = [s for s in final.segments if s["type"] == 0x6474e551]
    require(stacks == [{"type": 0x6474e551, "flags": 6, "offset": 0, "addr": 0,
                        "filesz": 0, "memsz": 0, "align": 16}],
            "stack program-header authority differs")
    relros = [s for s in final.segments if s["type"] == 0x6474e552]
    require(relros == [dict(writable, type=0x6474e552, flags=4, align=1)],
            "RELRO is not exactly the checked dynamic load range")
    protected_start = writable["addr"] // 4096 * 4096
    protected_end = (writable["addr"] + writable["memsz"]) // 4096 * 4096
    require(protected_start < protected_end and protected_start <= dynamic["addr"] and
            dynamic["addr"] + dynamic["size"] <= protected_end,
            "dynamic bytes lie outside effective RELRO page protection")
    require(len(final.segments) == 7, "additional loader authority")

    tags, terminated = {}, False
    permitted = {4, 5, 6, 10, 11, 30, 0x6ffffef5, 0x6ffffffb}
    for at in range(0, dynamic["size"], 16):
        tag, value = struct.unpack_from("<QQ", dynamic["data"], at)
        if tag == 0:
            require(dynamic["data"][at:] == b"\0" * (dynamic["size"] - at),
                    "nonzero loader authority follows DT_NULL")
            terminated = True
            break
        require(tag in permitted and tag not in tags,
                "import, relocation, startup hook or duplicate dynamic authority")
        tags[tag] = value
    require(terminated and set(tags) == permitted and tags[30] == 8 and tags[0x6ffffffb] == 1,
            "no-import dynamic tag inventory or immediate binding differs")
    _lookup(final, tags, export, final_function)
    require(final.section(".symtab")["link"] == final.section(".strtab")["index"] and
            final.section(".symtab")["info"] == 2 and final.symbols(".symtab") == [NULL_SYMBOL,
                {"name": "_DYNAMIC", "info": 1, "other": 0, "shndx": dynamic["index"],
                 "value": dynamic["addr"], "size": 0}, final_function],
            "final static function identity or dynamic marker differs")

    instructions = decode(linked["data"], profile=SELFHOST_SCALAR_DECODER_PROFILE)
    require(0 in instructions and entry in instructions and entry - 1 in instructions and
            len(linked["data"]) - 1 in instructions and
            instructions[entry - 1].op == "ret" and instructions[len(linked["data"]) - 1].op == "ret",
            "body and wrapper are not complete instruction ranges")
    calls = {pc: instruction.args[0] for pc, instruction in instructions.items() if instruction.op == "call"}
    require(len(calls) == 1 and next(iter(calls)) >= entry and next(iter(calls.values())) == 0,
            "expected one wrapper direct call to the anonymous body at byte zero")
    for pc, instruction in instructions.items():
        require(pc + instruction.size <= (entry if pc < entry else len(linked["data"])),
                "instruction crosses the body/wrapper boundary")
        if instruction.op in {"jmp", "jcc"}:
            require((pc < entry) == (instruction.args[-1] < entry),
                    "branch crosses the body/wrapper boundary")
    return {"text": linked["data"], "text_vaddr": linked["addr"], "entry": entry,
            "calls": calls, "decoder_profile": SELFHOST_SCALAR_DECODER_PROFILE,
            "binding": {"profile": ELF_PROFILE, "object_sha256": sha256(object_bytes).hexdigest(),
                        "final_image_sha256": sha256(final_bytes).hexdigest(),
                        "linked_text_sha256": sha256(linked["data"]).hexdigest(),
                        "linked_text_file_offset": linked["offset"], "linked_text_vaddr": linked["addr"],
                        "entry_offset": entry, "entry_symbol": export, "body_offset": 0,
                        "body_bytes": entry, "wrapper_bytes": len(linked["data"]) - entry,
                        "relocations": [], "imports": [], "dynamic_binding": "NOW",
                        "external_semantics": "none; the image has no imported symbols",
                        "direct_calls": [{"offset": pc, "target": target} for pc, target in calls.items()]}}
