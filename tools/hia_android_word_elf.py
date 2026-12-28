"""Independent bounded ELF/CALL26 observer for the Android word qualification.

This reader does not use the HIA object writer or linker to calculate its
expected bytes. It allows exactly the original zero-addend BL relocation and
requires every other byte and every whole original function extent unchanged.
"""
import struct
from tools.qualify_hia_android_arm64_scalar import elf_function


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_ANDROID_WORD_ELF: " + message)


def tables(blob, *, executable):
    require(type(blob) is bytes and 64 <= len(blob) <= 16 * 1024 * 1024, "bounded ELF image")
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", blob)
    require(header[0][:8] == b"\x7fELF\x02\x01\x01\x00" and header[1] == (2 if executable else 1)
            and header[2:4] == (183, 1) and header[8] == 64, "ordinary A64 ELF64 image")
    shoff, shsize, shnum, shnames = header[6], header[11], header[12], header[13]
    require(shsize == 64 and 1 <= shnum <= 4096 and 0 < shnames < shnum
            and shoff + shnum * 64 <= len(blob), "complete bounded sections")
    rows = [struct.unpack_from("<IIQQQQIIQQ", blob, shoff + i * 64) for i in range(shnum)]
    def data(row):
        require(row[4] + row[5] <= len(blob), "complete section contents")
        return blob[row[4]:row[4] + row[5]]
    def string(raw, offset):
        require(offset < len(raw), "bounded string offset")
        end = raw.find(b"\0", offset)
        require(end >= offset, "terminated ELF string")
        return raw[offset:end].decode("ascii")
    require(rows[shnames][1] == 3, "section string table")
    strings = data(rows[shnames])
    sections = {}
    for index, row in enumerate(rows):
        name = string(strings, row[0])
        require(name not in sections, "unique ELF section names")
        sections[name] = {"index": index, "row": row}
    symbols, symtables = {}, {}
    for index, row in enumerate(rows):
        if row[1] != 2:
            continue
        require(row[9] == 24 and row[5] % 24 == 0 and row[5] // 24 <= 65536
                and 0 < row[6] < shnum and rows[row[6]][1] == 3, "bounded symbol table")
        names, values = data(rows[row[6]]), []
        for position in range(0, len(data(row)), 24):
            name, info, visibility, section, address, size = struct.unpack_from("<IBBHQQ", data(row), position)
            item = {"name": string(names, name), "info": info, "visibility": visibility,
                    "section": section, "address": address, "size": size}
            values.append(item)
            symbols.setdefault(item["name"], []).append(item)
        symtables[index] = values
    return rows, sections, symbols, symtables, data


def relocated_text(text, relocations, symbols, base):
    """Apply only independently checked CALL26s to immutable original text."""
    result, occupied = bytearray(text), set()
    for offset, name, kind, addend in relocations:
        require(type(offset) is int and offset % 4 == 0 and 0 <= offset <= len(text) - 4
                and offset not in occupied and kind == 283 and addend == 0
                and text[offset:offset + 4] == b"\0\0\0\x94", "unique exact CALL26 placeholder")
        require(name in symbols, "every call resolves to one admitted whole function")
        delta = symbols[name] - (base + offset)
        require(delta % 4 == 0 and -(1 << 27) <= delta < (1 << 27), "CALL26 displacement range")
        struct.pack_into("<I", result, offset, 0x94000000 | ((delta // 4) & 0x3ffffff))
        occupied.add(offset)
    return bytes(result)


def linked_text(obj, final, *, exports, imports):
    original_rows, original, original_symbols, symtables, odata = tables(obj, executable=False)
    final_rows, sections, symbols, _, fdata = tables(final, executable=True)
    require(".text" in original and ".hia_text" in sections, "dedicated original and final HIA text")
    old, new = original[".text"], sections[".hia_text"]
    text, actual = odata(old["row"]), fdata(new["row"])
    base = new["row"][3]
    require(old["row"][1:3] == (1, 6) and new["row"][1:3] == (1, 6)
            and 0 < len(text) == len(actual) <= 65536 and base % 16 == 0,
            "one exact complete nonwritable executable HIA contribution")
    def unique(name):
        values = [item for item in symbols.get(name, ()) if item["section"] != 0]
        require(len(values) == 1, "one defined final symbol: " + name)
        return values[0]
    require(unique("__hia_text_start")["address"] == base
            and unique("__hia_text_end")["address"] == base + len(text), "whole HIA range markers")
    addresses, publics, undefined = {}, set(), set()
    for name, values in original_symbols.items():
        if not name or name == "$x":
            continue
        require(len(values) == 1, "one original named symbol")
        item = values[0]
        current = unique(name)
        if item["section"] == 0:
            require(name in imports and current["info"] & 15 == 2, "closed function imports")
            undefined.add(name)
        else:
            require(item["section"] == old["index"] and item["info"] in (2, 0x12)
                    and 0 < item["size"] and item["address"] + item["size"] <= len(text)
                    and current["section"] == new["index"]
                    and current["address"] == base + item["address"]
                    and current["size"] == item["size"], "whole unchanged original function coordinate")
            if item["info"] == 0x12:
                publics.add(name)
                # The existing independent reader also checks final program
                # segments, RX entry, nonexec stack and 16-KiB page alignment.
                elf_function(final, name, item["size"], executable=True)
        require(0 < current["section"] < len(final_rows), "ordinary defined function section")
        section = final_rows[current["section"]]
        require(section[1] == 1 and section[2] & 7 == 6 and current["size"] > 0
                and section[3] <= current["address"]
                and current["address"] + current["size"] <= section[3] + section[5],
                "every resolved call names an entire RX function")
        addresses[name] = current["address"]
    require(publics == set(exports), "same exact public HIA exports")
    relocations = []
    for row in original_rows:
        if row[1] not in (4, 9):
            continue
        require(row[1] == 4 and row[9] == 24 and row[5] % 24 == 0
                and row[7] == old["index"] and row[6] in symtables, "only complete text RELA")
        raw = odata(row)
        for offset in range(0, len(raw), 24):
            position, info, addend = struct.unpack_from("<QQq", raw, offset)
            require(info >> 32 < len(symtables[row[6]]), "bounded relocation symbol")
            relocations.append((position, symtables[row[6]][info >> 32]["name"], info & 0xffffffff, addend))
    expected = relocated_text(text, relocations, addresses, base)
    require(expected == actual, "every final HIA byte equals original plus admitted CALL26s")
    return actual, {"text_address": base, "text_bytes": len(actual), "relocations": len(relocations),
                    "exports": sorted(publics), "imports": sorted(undefined),
                    "all_nonrelocated_bytes_unchanged": True, "whole_function_coordinates_equal": True}
