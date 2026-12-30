"""Strict ELF and instruction profile of the measured word-store variant."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hia_leaf_pairs_verify"))
from image import Reader, Loop, Lane, field, require

TEXT = 0x11A20
CODE = ((0x29A, 0x3A7), (0x4BE, 0x4E0), (0x50C, 0x522))
TABLES = ((0x800, 0x1000), (0x1000, 0x11000), (0x11000, TEXT))


def image16(data, linked):
    """Check the specific section, function, call and relocation layout before hashing."""
    ident, kind, machine, version, _, ph, sh, _, hs, ps, pn, ss, sn, names = field(
        data, 0, "<16sHHIQQQIHHHHHH")
    require(ident[:7] == b"\x7fELF\x02\x01\x01" and kind == (3 if linked else 1)
            and machine == 62 and version == 1 and hs == ss == 64, "x86-64 ELF header")
    require(0 < names < sn == (25 if linked else 7) and sh + ss * sn == len(data),
            "section bounds")
    rows = [field(data, sh + ss * index, "<IIQQQQIIQQ") for index in range(sn)]

    def contents(index):
        require(index < sn, "section index")
        offset, size = rows[index][4:6]
        require(offset + size <= len(data), "section extent")
        return data[offset:offset + size]

    def string(table, offset):
        end = table.find(b"\0", offset)
        require(end >= offset, "section string")
        return table[offset:end]

    labels = contents(names)
    entries = {string(labels, row[0]): i for i, row in enumerate(rows)}
    require(len(entries) == sn and {b".symtab", b".text"} <= entries.keys(), "section inventory")
    text_id = entries[b".text"]
    text = rows[text_id]
    skip = 0xC0 if linked else 0
    require(text[1:3] == (1, 6) and text[5] == skip + TEXT, "executable text extent")
    base, start = text[3] + skip, text[4] + skip
    code = contents(text_id)[skip:]
    sym_id = entries[b".symtab"]
    sym = rows[sym_id]
    require(sym[1] == 2 and sym[9] == 24, "symbol table")
    strings, records = contents(sym[6]), contents(sym_id)
    functions = {}
    for off in range(0, len(records), 24):
        idx, info, _, where, value, size = field(records, off, "<IBBHQQ")
        name = string(strings, idx)
        if name in (b"__hia_native_fn_1", b"json_marks"):
            require(name not in functions and info & 15 == 2 and where == text_id, "function metadata")
            functions[name] = (value - base, size)
            if name == b"__hia_native_fn_1":
                body_index = off // 24
    require(functions == {b"__hia_native_fn_1": (0x1C9, 872), b"json_marks": (0x68F, 350)},
            "scanner symbols")
    if linked:
        require(ps == 56 and pn == 7, "program headers")
        segments = [field(data, ph + n * ps, "<IIQQQQQQ") for n in range(pn)]
        require(any(t == 1 and flags == 5 and va <= base and va + size >= base + TEXT
                    and offset + base - va == start and size <= mem
                    for t, flags, offset, va, _, size, mem, _ in segments), "RX mapping")
    count = 0
    resolves = False
    for n, row in enumerate(rows):
        require(row[1] not in (9, 19), "unexpected REL or RELR")
        if row[1] != 4:
            continue
        require(row[9] == 24 and (linked or (row[7] == text_id and row[6] == sym_id)), "RELA")
        records = contents(n)
        for off in range(0, len(records), 24):
            addr, info, addend = field(records, off, "<QQq")
            at = addr - base
            require(info & 0xffffffff in ((6, 7, 8) if linked else (4,)), "relocation type")
            width = 8 if linked else 4
            require(all(at + width <= left or at >= right for left, right in CODE + TABLES),
                    "relocation intersects checked region")
            if not linked and at == 0x7A8:
                resolves = info >> 32 == body_index and addend == -4
            count += 1
    require(count == (8 if linked else 4), "relocation count")
    opcode, disp = field(code, 0x7A7, "<Bi")
    require(opcode == 0xE8 and ((0x7AC + disp == 0x1C9) if linked else (resolves and disp == 0)),
            "wrapper call target")
    return code, start


class Reader16(Reader):
    """Reuse the old exact byte reader, with this binary's own physical targets."""

    def __init__(self, text):
        super().__init__(text)
        self.pc = CODE[0][0]
        self.stores = []

    def lane(self, first):
        if first:
            self.take("4a 0f b7 04 3b")        # movzx rax,word [rbx+r15]
            read = 0
        else:
            self.take("4a 0f b7 44 3b")
            read = self.number()
        self.take("49 0f b6 0c 03 48 c1 e1")  # class byte and row shift
        shift = self.number("<B") & 63
        self.take("48 01 f9 4e 8b 04 c1")     # add rdi; load [rcx+r8*8] into r8
        self.stores.append(self.pc)
        self.take("66 47 89 44 3d")           # mov word ptr [r13+r15+disp8],r8w
        low = self.number()
        self.take("49 c1 e8")
        carry = self.number("<B") & 63
        # Derived byte observations of the word store, discharged by prove_store.
        return Lane(read, shift, low, 8, low + 1, carry)

    def decode(self):
        self.take("4d 39 e7")                  # unsigned index vs length
        self.relative("0f 83", 0x51A)
        self.take("49 83 f8")
        states = self.number()
        self.relative("0f 83", 0x372)
        self.take("4d 39 f4")
        self.relative("0f 85", 0x372)
        self.take("49 83 fc")
        minimum = self.number()
        self.relative("0f 82", 0x372)
        self.take("4d 89 e2 49 83 ea")
        bias = self.number()
        self.take("4d 39 d7")
        self.relative("0f 83", 0x372)
        self.relative("4c 8d 1d", TABLES[2][0])
        self.take("4c 89 df")
        self.relative("4c 8d 1d", TABLES[1][0])
        require(self.pc == 0x2E1, "loop entry")
        lanes = tuple(self.lane(n == 0) for n in range(4))
        self.take("49 83 c7")
        stride = self.number()
        self.take("4d 39 d7")
        self.relative("0f 82", 0x2E1)
        self.relative("e9", 0x29A)
        require(self.pc == 0x372, "tail start")
        self.take("49 83 f8 04")
        self.relative("0f 83", 0x3A7)
        self.take("4a 0f b6 04 3b")            # scalar tail byte
        self.relative("4c 8d 1d", TABLES[0][0])
        self.take("49 8d 0c c3 4a 0f b7 14 41")
        self.take("49 89 d0 49 81 e0 ff 00 00 00")
        self.take("48 c1 ea 08 49 89 d1")
        self.relative("e9", 0x4BE)
        require(self.pc == CODE[0][1], "tail read end")
        self.pc = CODE[1][0]
        self.take("47 88 44 3d 00 49 83 c7")
        scalar_stride = self.number()
        self.take("4d 89 c8 4d 39 e7")
        self.relative("0f 82", 0x2A3)
        self.take("4c 89 c3")                  # carry to rbx
        require(self.pc == 0x4D6, "result block")
        self.take("4c 8b 95 f8 ff ff ff 48 89 d8")  # restore r10; overwrite scratch rax
        require(self.pc == CODE[1][1], "result prefix end")
        self.pc = CODE[2][0]
        self.take("4d 89 f8 41 bf 00 00 00 00")
        self.relative("e9", 0x29A)
        self.take("4c 89 c3")
        self.relative("e9", 0x4D6)
        require(self.pc == CODE[2][1], "header exit")
        return Loop(states, minimum, bias, lanes, stride, scalar_stride)
