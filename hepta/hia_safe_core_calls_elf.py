"""Independent binding for the bounded pure-call native-owned ELF profile.

This consumes complete untrusted object/final bytes. It does not import a linker,
encoder or producer symbol map. The existing single-function ELF profile is not
changed. The native-owned layout has a bounded RW zero-fill tail, one immediate
abort import and no startup hooks; every executable byte is bound.
"""
from __future__ import annotations

from hashlib import sha256
import struct

from .hia_safe_core_elf import _ELF, _elf_hash, _gnu_hash


MAX_BYTES = 8 << 20
MAX_TEXT = 65536
PROFILE = "hia.safe-core.pure-acyclic-calls.native-owned-elf.x86_64.v1"


class CallELFRejected(ValueError):
    pass


def require(value, message):
    if not value:
        raise CallELFRejected("E_HIA_CALL_ELF: " + message)


class CallELF(_ELF):
    """The reviewed generic record reader with a separate exact load policy."""
    def __init__(self, data, kind):
        require(type(data) is bytes and 64 <= len(data) <= MAX_BYTES, "bounded immutable ELF required")
        self._native_inventory, self.authorities, self.data = None, {}, data
        fields = self.unpack("<16sHHIQQQIHHHHHH", 0)
        ident, actual_kind, machine, version, entry, phoff, shoff, flags, ehsize, phsize, phnum, shsize, shnum, shstr = fields
        require(ident == b"\x7fELF\x02\x01\x01" + bytes(9)
                and (actual_kind, machine, version, entry, flags, ehsize, shsize) == (kind, 62, 1, 0, 0, 64, 64),
                "unsupported ELF identity")
        require(1 <= shnum <= 32 and 0 < shstr < shnum, "invalid section count")
        rows = [self.unpack("<IIQQQQIIQQ", shoff + 64 * i) for i in range(shnum)]
        strings = rows[shstr]
        require(strings[1] == 3, "section names are not a string table")
        self.sections, self.by_name = [], {}
        for index, row in enumerate(rows):
            name, typ, flags, addr, offset, size, link, info, align, entsize = row
            label = self.string(strings[4], strings[5], name)
            require(label not in self.by_name and typ != 8 and size <= MAX_BYTES,
                    "duplicate, NOBITS or oversized section")
            require(align in (0, 1) or align & (align - 1) == 0, "non-power-of-two section alignment")
            section = dict(index=index, name=label, type=typ, flags=flags, addr=addr, offset=offset,
                           size=size, link=link, info=info, align=align, entsize=entsize,
                           data=self.slice(offset, size))
            self.sections.append(section)
            self.by_name[label] = section
        require(rows[0] == (0,) * 10 and self.sections[0]["name"] == "", "non-null section zero")
        self.segments = []
        if kind == 1:
            require(phoff == phsize == phnum == 0, "object has program headers")
            return
        require(phoff == 64 and phsize == 56 and phnum == 6, "native-owned program-header inventory differs")
        for index in range(phnum):
            typ, flags, offset, addr, paddr, filesz, memsz, align = self.unpack("<IIQQQQQQ", phoff + 56 * index)
            require(typ in {1, 2, 0x6474E551, 0x6474E552} and paddr == addr
                    and filesz <= memsz <= MAX_BYTES and 0 <= addr <= (1 << 63) - memsz,
                    "invalid or unreviewed program header")
            self.slice(offset, filesz)
            if typ == 1:
                require(flags in (4, 5, 6) and align == 4096 and offset == addr
                        and offset % 4096 == 0, "native-owned load geometry or permissions differ")
                require(filesz == memsz or (flags == 6 and 0 < filesz <= memsz == 4096),
                        "zero-fill is outside the single nonexecutable RW page")
            self.segments.append(dict(type=typ, flags=flags, offset=offset, addr=addr,
                                      filesz=filesz, memsz=memsz, align=align))
        loads = [row for row in self.segments if row["type"] == 1]
        require(len(loads) == 3 and [row["flags"] for row in loads] == [4, 5, 6],
                "load inventory or ascending R/RX/RW order differs")
        require(all(a["addr"] + ((a["memsz"] + 4095) // 4096) * 4096 <= b["addr"]
                    for a, b in zip(loads, loads[1:])), "load page ranges overlap")


def _functions(obj, source, function_names, export):
    symbols = obj.symbols(".symtab")
    require(len(symbols) == len(function_names) + 4, "closed object symbol count differs")
    empty = {"name": "", "info": 0, "other": 0, "shndx": 0, "value": 0, "size": 0}
    require(symbols[0] == empty and symbols[1] == {
        "name": "", "info": 3, "other": 0, "shndx": source["index"], "value": 0, "size": 0},
        "object null/section symbol differs")
    expected = {"__hia_native_fn_" + str(i): name for i, name in enumerate(function_names)}
    expected[export] = export
    result = {}
    for row in symbols[2:]:
        if row["shndx"] == 0:
            require(row == {"name": "abort", "info": 16, "other": 0, "shndx": 0, "value": 0, "size": 0},
                    "unreviewed object import")
            continue
        name = row["name"]
        require(name in expected and name not in result and row["shndx"] == source["index"]
                and (row["info"], row["other"]) == ((18, 0) if name == export else (2, 2))
                and 0 < row["size"] <= source["size"]
                and 0 <= row["value"] <= source["size"] - row["size"],
                "function identity, visibility or extent differs")
        result[name] = {**row, "core_function": expected[name]}
    require(set(result) == set(expected)
            and sum(row["shndx"] == 0 and row["name"] == "abort" for row in symbols) == 1,
            "complete function/import inventory differs")
    spans = sorted(result.values(), key=lambda row: row["value"])
    require(spans[0]["value"] == 0 and spans[-1]["value"] + spans[-1]["size"] == source["size"]
            and all(a["value"] + a["size"] == b["value"] for a, b in zip(spans, spans[1:])),
            "actual function extents do not exactly partition text")
    return symbols, result


def _loader(final, export, source_function):
    require(set(final.by_name) == {"", ".text", ".plt", ".dynstr", ".dynsym", ".hash", ".gnu.hash",
                                  ".rela.dyn", ".got", ".dynamic", ".shstrtab"},
            "native-owned final section inventory differs")
    text, plt = final.section(".text", 1), final.section(".plt", 1)
    strings, dynsym = final.section(".dynstr", 3), final.section(".dynsym", 11)
    sysv, gnu = final.section(".hash", 5), final.section(".gnu.hash", 0x6ffffff6)
    rela, got, dynamic = final.section(".rela.dyn", 4), final.section(".got", 1), final.section(".dynamic", 6)
    expected_flags = {".text": 6, ".plt": 6, ".dynstr": 2, ".dynsym": 2, ".hash": 2, ".gnu.hash": 2,
                      ".rela.dyn": 2, ".got": 3, ".dynamic": 3, "": 0, ".shstrtab": 0}
    for name, flags in expected_flags.items():
        section = final.section(name)
        require(section["flags"] == flags, "section permissions differ: " + name)
        if flags & 2 and section["size"]:
            final.load_binding(section, 6 if flags & 1 else 5 if flags & 4 else 4)
    exports = final.symbols(".dynsym")
    expected_export = {"name": export, "info": 18, "other": 0, "shndx": text["index"],
                       "value": text["addr"] + source_function["value"], "size": source_function["size"]}
    require(exports == [
        {"name": "", "info": 0, "other": 0, "shndx": 0, "value": 0, "size": 0},
        {"name": "abort", "info": 16, "other": 0, "shndx": 0, "value": 0, "size": 0},
        expected_export], "actual dynamic export/import identities differ")
    require(dynsym["link"] == strings["index"] and dynsym["info"] == 1,
            "dynamic symbol table links differ")
    require(sysv["link"] == gnu["link"] == dynsym["index"]
            and sysv["data"] == struct.pack("<6I", 1, 3, 2, 0, 0, 0),
            "SysV lookup does not resolve the sole exact export")
    require(gnu["data"] == struct.pack("<4IQ2I", 1, 2, 1, 6, (1 << 64) - 1, 2, _gnu_hash(export) | 1),
            "GNU lookup does not resolve the sole exact export")
    require(rela["size"] == 24 and rela["entsize"] == 24 and rela["link"] == dynsym["index"]
            and rela["info"] == 0 and got["size"] == 8 and got["data"] == bytes(8),
            "unreviewed dynamic relocation/GOT inventory")
    require(struct.unpack("<QQq", rela["data"]) == (got["addr"], (1 << 32) | 6, 0),
            "the sole actual relocation is not the immediate abort GOT binding")
    require(plt["size"] == 16 and plt["align"] == 16 and plt["entsize"] == 16
            and plt["data"] == b"\xff\x25" + struct.pack("<i", got["addr"] - plt["addr"] - 6) + bytes(10),
            "the actual abort trampoline does not target the retained GOT")
    rx = final.load_binding(text, 5)
    require(final.load_binding(plt, 5) == rx and rx["addr"] == text["addr"]
            and 0 <= plt["addr"] - text["addr"] - text["size"] < 16
            and plt["addr"] + 16 == rx["addr"] + rx["filesz"]
            and rx["filesz"] == rx["memsz"],
            "executable mapping includes unbound bytes")
    gap = plt["offset"] - text["offset"] - text["size"]
    require(final.slice(text["offset"] + text["size"], gap) == bytes(gap),
            "executable alignment gap contains unreviewed code")
    require(dynamic["size"] == 192 and dynamic["entsize"] == 16 and dynamic["link"] == strings["index"],
            "closed dynamic table extent differs")
    rows = [struct.unpack_from("<QQ", dynamic["data"], at) for at in range(0, 192, 16)]
    require(len({tag for tag, _ in rows}) == len(rows) and rows[-1] == (0, 0),
            "dynamic tags repeat or omit their exact terminator")
    tags = dict(rows)
    require(set(tags) == {0, 1, 4, 5, 6, 7, 8, 9, 10, 11, 30, 0x6ffffef5}
            and tags[5] == strings["addr"] and tags[6] == dynsym["addr"]
            and tags[10] == strings["size"] and tags[11] == 24
            and tags[4] == sysv["addr"] and tags[0x6ffffef5] == gnu["addr"]
            and tags[30] == 8 and tags[7] == rela["addr"] and tags[8] == 24 and tags[9] == 24
            and final.string(strings["offset"], strings["size"], tags[1]) == "libc.so.6",
            "loader authorities, immediate binding or sole libc dependency differ")
    rw = final.load_binding(dynamic, 6)
    require(final.load_binding(got, 6) == rw and dynamic["addr"] == rw["addr"]
            and got["addr"] == dynamic["addr"] + dynamic["size"]
            and rw["filesz"] == dynamic["size"] + got["size"] and rw["memsz"] == 4096,
            "RW dynamic/GOT ownership differs")
    ph_dynamic = [row for row in final.segments if row["type"] == 2]
    require(ph_dynamic == [{"type": 2, "flags": 6, "offset": dynamic["offset"], "addr": dynamic["addr"],
                           "filesz": dynamic["size"], "memsz": dynamic["size"], "align": 8}],
            "PT_DYNAMIC does not name the exact validated dynamic bytes")
    require([row for row in final.segments if row["type"] == 0x6474E551] == [
        {"type": 0x6474E551, "flags": 6, "offset": 0, "addr": 0, "filesz": 0, "memsz": 0, "align": 16}],
        "nonexecutable stack declaration differs")
    require([row for row in final.segments if row["type"] == 0x6474E552] == [
        {"type": 0x6474E552, "flags": 4, "offset": rw["offset"], "addr": rw["addr"],
         "filesz": rw["filesz"], "memsz": 4096, "align": 1}],
        "RELRO does not seal the complete actual dynamic/GOT page")
    return text, plt, rx, got


def bind_call_artifact(object_bytes, final_bytes, function_names, export):
    require(type(function_names) is tuple and 2 <= len(function_names) <= 8
            and len(set(function_names)) == len(function_names) and export in function_names,
            "explicit bounded Core call-closure names required")
    obj, final = CallELF(object_bytes, 1), CallELF(final_bytes, 3)
    require(set(obj.by_name) == {"", ".text", ".rela.text", ".symtab", ".strtab", ".shstrtab", ".note.GNU-stack"},
            "closed direct object section inventory differs")
    source, relsec, symbols_section = obj.section(".text", 1), obj.section(".rela.text", 4), obj.section(".symtab", 2)
    require(source["flags"] == 6 and source["addr"] == 0 and 0 < source["size"] <= MAX_TEXT
            and source["align"] == 16, "bounded direct object text required")
    note = obj.section(".note.GNU-stack")
    require(note["flags"] == note["size"] == 0, "object requests executable or nonempty GNU stack")
    symbols, functions = _functions(obj, source, function_names, export)
    linked, plt, rx, got = _loader(final, export, functions[export])
    require(linked["size"] == source["size"], "final function text extent differs")
    require(relsec["entsize"] == 24 and relsec["size"] % 24 == 0
            and 0 < relsec["size"] <= 24 * 128 and relsec["info"] == source["index"]
            and relsec["link"] == symbols_section["index"],
            "bounded exact call relocation table required")
    expected, calls, records = bytearray(source["data"]), {}, []
    for at in range(0, relsec["size"], 24):
        offset, info, addend = struct.unpack_from("<QQq", relsec["data"], at)
        require(0 < offset <= len(expected) - 4 and info & 0xffffffff == 4
                and info >> 32 < len(symbols) and addend == -4
                and source["data"][offset - 1:offset + 4] == b"\xe8\0\0\0\0"
                and offset - 1 not in calls, "relocation is not one exact unresolved E8 rel32 field")
        name = symbols[info >> 32]["name"]
        require(name == "abort" or name in functions and name != export, "unreviewed call target")
        target = plt["addr"] if name == "abort" else linked["addr"] + functions[name]["value"]
        displacement = target - (linked["addr"] + offset + 4)
        require(-(1 << 31) <= displacement < 1 << 31, "call target is outside rel32")
        expected[offset:offset + 4] = struct.pack("<i", displacement)
        calls[offset - 1] = "abort" if name == "abort" else functions[name]["value"]
        records.append({"offset": offset, "symbol": name, "type": 4, "addend": -4,
                        "linked_target": target, "displacement": displacement})
    require(bytes(expected) == linked["data"], "final text differs outside its complete resolved call fields")
    binding = {"profile": PROFILE, "object_sha256": sha256(object_bytes).hexdigest(),
               "final_image_sha256": sha256(final_bytes).hexdigest(),
               "linked_text_sha256": sha256(linked["data"]).hexdigest(),
               "linked_text_file_offset": linked["offset"], "linked_text_vaddr": linked["addr"],
               "entry_symbol": export, "entry_offset": functions[export]["value"],
               "relocations": records, "function_extents": [
                   {"symbol": name, "core_function": row["core_function"], "offset": row["value"],
                    "bytes": row["size"], "sha256": sha256(linked["data"][row["value"]:row["value"] + row["size"]]).hexdigest()}
                   for name, row in sorted(functions.items(), key=lambda item: item[1]["value"])],
               "dynamic_binding": "NOW", "external_semantics": "libc abort is nonreturning",
               "producer_symbol_map_consumed": False}
    return {"text": linked["data"], "text_vaddr": linked["addr"], "entry": functions[export]["value"],
            "calls": calls, "functions": functions, "binding": binding,
            "executable_segment": rx, "got_vaddr": got["addr"]}


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
