"""Independent section-name based oracle for the three retained ELF inputs."""
from collections import Counter
from struct import pack, pack_into, unpack_from
from packet import need, pin


def request(start, runtime, program, name=""):
    tag = b"HIALINK2" if name else b"HIALINK1"
    return pack("<8s3Q", tag, len(start), len(runtime), len(program))+start+runtime+program


def aligned(x, n):
    return (x+n-1) & -n


class Relocatable:
    def __init__(self, raw):
        self.raw = raw
        ident, kind, cpu, rev, entry, ph, sh, flags, eh, phsiz, pn, ss, sn, names = unpack_from(
            "<16sHHIQQQIHHHHHH", raw)
        need(ident == b"\x7fELF\x02\x01\x01"+bytes(9) and (kind, cpu, rev, entry, ph, flags, eh, phsiz, pn, ss)
             == (1, 183, 1, 0, 0, 0, 64, 0, 0, 64) and 0 < names < sn <= 16 and sh+64*sn == len(raw),
             "ELF64 A64 ET_REL")
        self.sections = [unpack_from("<IIQQQQIIQQ", raw, sh+64*i) for i in range(sn)]
        self.names = [self.string(names, s[0]) for s in self.sections]
        need(len(set(self.names)) == len(self.names), "unique sections")
        self.table = dict(zip(self.names, self.sections))
        self.locations = {}
        sym = self.table[".symtab"]
        need(sym[1] == 2 and sym[9] == 24 and sym[5] % 24 == 0, "symbol table")
        self.symbols = []
        for off in range(sym[4], sym[4]+sym[5], 24):
            name, info, other, section, value, length = unpack_from("<IBBHQQ", raw, off)
            self.symbols.append((self.string(sym[6], name), info, section, value, length))

    def string(self, section, i):
        s = self.sections[section]
        need(s[1] == 3 and i < s[5], "string")
        start = s[4]+i
        return self.raw[start:self.raw.index(0, start, s[4]+s[5])].decode("ascii")

    def address(self, sec, offset, size=1):
        s = self.sections[sec]
        need(0 <= offset < s[5] and offset+size <= s[5], "symbol range")
        return self.locations[self.names[sec]]+offset

    def append(self, output, name):
        s = self.table[name]
        need(s[1] == 1 and s[2] in (6, 50) and 0 < s[8] <= 16 and s[4]+s[5] <= len(self.raw), "allocated section")
        output.extend(bytes(aligned(len(output), 16)-len(output)))
        self.locations[name] = len(output)
        output.extend(self.raw[s[4]:s[4]+s[5]])


def expected(start, runtime, program, scalar=""):
    boot, host, unit = owners = tuple(Relocatable(x) for x in (start, runtime, program))
    result = bytearray(64+3*56)
    for owner, section in ((boot, ".text.start"), (boot, ".text.observe_leaf"),
                           (host, ".text"), (host, ".text.unlikely."), (host, ".rodata.str1.1"), (unit, ".text")):
        owner.append(result, section)
    used = len(result)
    total = aligned(used, 65536)
    result.extend(bytes(total-used))
    host.locations[".bss"] = total
    memory = host.table[".bss"][5]
    need(total <= 1 << 20 and 0 < memory < 1 << 23, "ELF extent")
    defs = {"__hia_begin": unit.locations[".text"], "__hia_end": used}
    for owner in owners:
        for name, info, sec, off, n in owner.symbols:
            if sec and info >> 4:
                need(info in (17, 18) and name not in defs and n, "global definition")
                defs[name] = owner.address(sec, off, n)
    if scalar:
        need(scalar.startswith("hia_portable_") and defs[scalar] == defs["__hia_begin"] and
             "f0" not in defs, "scalar fixture entry")
        defs["__hia_scalar"] = defs[scalar]
    entry = defs["__hia_scalar" if scalar else "f0"]
    need(defs["_start"] == 240 and defs["__hia_begin"] <= entry < used, "entrypoints")
    counts = Counter()
    touched = set()
    for obj in owners:
        for key, section in obj.table.items():
            if section[1] != 4:
                continue
            target = obj.names[section[7]]
            need(section[9] == 24 and section[5] % 24 == 0 and key == ".rela"+target, "RELA table")
            for at in range(section[4], section[4]+section[5], 24):
                offset, kind, index, addend = unpack_from("<QIIq", obj.raw, at)
                counts[str(kind)] += 1
                place = obj.address(section[7], offset, 4)
                need(place % 4 == 0 and place not in touched, "unique instruction")
                touched.add(place)
                name, _, sec, value, _ = obj.symbols[index]
                symbol = obj.address(sec, value+addend) if sec else defs[name]+addend
                ins, = unpack_from("<I", result, place)
                if kind == 283:
                    delta = symbol-place
                    need(ins == 0x94000000 and symbol < used and delta % 4 == 0 and
                         -(1 << 27) <= delta < 1 << 27, "CALL26")
                    bits = (delta//4) % (1 << 26)
                elif kind == 275:
                    pages = symbol//4096-place//4096
                    need(ins >> 5 == 0x90000000 >> 5 and -(1 << 20) <= pages < 1 << 20, "ADRP")
                    upper, low = divmod(pages % (1 << 21), 4)
                    bits = (upper << 5) + (low << 29)
                else:
                    need(kind in (277, 278, 286) and not (ins & 0x003ffc00), "LO12 relocation")
                    stride = 8 if kind == 286 else 1
                    need(symbol % stride == 0, "load/store scale")
                    bits = ((symbol % 4096)//stride) << 10
                pack_into("<I", result, place, ins | bits)
    ident = b"\x7fELF\x02\x01\x01"+bytes(9)
    pack_into("<16sHHIQQQIHHHHHH", result, 0, ident, 2, 183, 1, 0x400000+defs["_start"],
              64, 0, 0, 64, 56, 3, 0, 0, 0)
    for i, (off, flags, size, mem) in enumerate(((0, 5, used, used), (total, 6, 0, memory))):
        addr = 0x400000+off
        pack_into("<II6Q", result, 64+56*i, 1, flags, off, addr, addr, size, mem, 65536)
    pack_into("<II6Q", result, 176, 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    text = bytes(result[defs["__hia_begin"]:used])
    return bytes(result), text, dict(relocations=dict(counts), text_offset=defs["__hia_begin"],
                                    entry_offset=entry, rx_bytes=used, rw_bytes=memory, file_bytes=total,
                                    text_sha256=pin(text), executable_sha256=pin(result))
