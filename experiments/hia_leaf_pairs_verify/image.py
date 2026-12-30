"""Narrow, independent ELF and x86-64 reader for the measured json_marks loop."""

from dataclasses import dataclass
from hashlib import sha256
from struct import calcsize, unpack_from

TEXT = 72288
CODE = ((0x29A, 0x3D3), (0x4EA, 0x502), (0x538, 0x54E))
TABLES = ((0x840, 0x1040), (0x1040, 0x11040), (0x11040, TEXT))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def field(data, offset, format):
    require(0 <= offset <= len(data) - calcsize(format), "truncated structure")
    return unpack_from(format, data, offset)


def image(data, linked):
    """Locate the local function in .symtab and rebase to original object text offsets."""
    header = field(data, 0, "<16sHHIQQQIHHHHHH")
    ident, kind, machine, version, _, ph, sh, _, hsize, psize, pn, ssize, sn, names = header
    require(ident[:7] == b"\x7fELF\x02\x01\x01" and machine == 62 and version == 1
            and kind == (3 if linked else 1) and hsize == ssize == 64, "x86-64 ELF header")
    require(0 < names < sn <= 64 and sh + sn * ssize == len(data), "section bounds")
    rows = [field(data, sh + i * ssize, "<IIQQQQIIQQ") for i in range(sn)]

    def contents(section):
        _, _, _, _, offset, size, *_ = section
        require(offset + size <= len(data), "section extent")
        return data[offset:offset + size]

    def string(table, offset):
        end = table.find(b"\0", offset)
        require(end >= offset, "string table")
        return table[offset:end]

    labels = contents(rows[names])
    sections = {string(labels, row[0]): i for i, row in enumerate(rows)}
    require(len(sections) == sn and {b".text", b".symtab"} <= sections.keys(), "section inventory")
    text_idx = sections[b".text"]
    text = rows[text_idx]
    require(text[1:3] == (1, 6), "executable non-writable text")
    symbols = rows[sections[b".symtab"]]
    require(symbols[1] == 2 and symbols[9] == 24 and symbols[6] < sn, "symbol table")
    strings = contents(rows[symbols[6]])
    entries = contents(symbols)
    functions = {}
    fn_index = None
    for offset in range(0, len(entries), 24):
        idx, info, _, where, value, size = field(entries, offset, "<IBBHQQ")
        name = string(strings, idx)
        if name in (b"__hia_native_fn_1", b"json_marks"):
            require(where == text_idx and name not in functions and info & 15 == 2, "function metadata")
            functions[name] = (value, size)
            if name == b"__hia_native_fn_1":
                fn_index = offset // 24
    require(len(functions) == 2, "benchmark symbols")
    base = functions[b"__hia_native_fn_1"][0] - 0x1C9
    require(functions[b"__hia_native_fn_1"][1] == 916
            and functions[b"json_marks"] == (base + 0x6BB, 350), "benchmark symbol extent")
    skip = base - text[3]
    require(skip >= 0 and skip + TEXT == text[5], "object text extent")
    file_base = text[4] + skip
    if linked:
        require(psize == 56 and 0 < pn <= 32, "program headers")
        segments = [field(data, ph + i * psize, "<IIQQQQQQ") for i in range(pn)]
        require(any(t == 1 and flags == 5 and va <= base and va + size >= base + TEXT
                    and off + base - va == file_base for t, flags, off, va, _, size, _, _ in segments),
                "linked RX mapping")
    relocations = 0
    resolves = False
    for row in rows:
        require(row[1] not in (9, 19), "unexpected REL or RELR")
        if row[1] != 4:
            continue
        require(row[9] == 24 and (linked or row[7] == text_idx), "RELA layout")
        records = contents(row)
        for at in range(0, len(records), 24):
            address, info, addend = field(records, at, "<QQq")
            require((info & 0xffffffff) in ((6, 7, 8) if linked else (4,)), "relocation kind")
            pos = address - base
            width = 8 if linked else 4
            require(all(pos + width <= start or pos >= end for start, end in CODE + TABLES),
                    "relocation intersects checked region")
            if not linked and pos == 0x7D4:
                resolves = info >> 32 == fn_index and addend == -4 and row[6] == sections[b".symtab"]
            relocations += 1
    require(relocations == (8 if linked else 4), "relocation count")
    obj = contents(text)[skip:]
    opcode, disp = field(obj, 0x7D3, "<Bi")
    require(opcode == 0xE8 and ((0x7D8 + disp == 0x1C9) if linked else (resolves and disp == 0)),
            "json_marks call target")
    return obj, file_base


@dataclass(frozen=True)
class Lane:
    read: int
    shift: int
    low: int
    high_shift: int
    high: int
    carry_shift: int


@dataclass(frozen=True)
class Loop:
    states: int
    minimum: int
    bias: int
    lanes: tuple
    stride: int
    scalar_stride: int


class Reader:
    """Recognize only these specific REX, opcode, ModRM and SIB combinations."""

    def __init__(self, text):
        self.text = text
        self.pc = CODE[0][0]

    def take(self, pattern):
        expected = bytes.fromhex(pattern)
        end = self.pc + len(expected)
        require(self.text[self.pc:end] == expected, f"instruction at {self.pc:#x}")
        self.pc = end

    def number(self, fmt="<b"):
        value, = field(self.text, self.pc, fmt)
        self.pc += calcsize(fmt)
        return value

    def relative(self, opcode, target):
        self.take(opcode)
        disp = self.number("<i")
        require(self.pc + disp == target, f"relative target at {self.pc - 4:#x}")

    def lane(self, first):
        if first:
            self.take("4a 0f b7 04 3b")        # movzx rax, word [rbx+r15]
            read = 0
        else:
            self.take("4a 0f b7 44 3b")        # movzx rax, word [rbx+r15+disp8]
            read = self.number()
        self.take("49 0f b6 0c 03")            # movzx rcx, byte [r11+rax]
        self.take("48 c1 e1")                  # shl rcx, imm8
        shift = self.number("<B") & 63
        self.take("48 01 f9")                  # add rcx, rdi
        self.take("4e 8b 04 c1")               # mov r8, [rcx+r8*8]
        self.take("47 88 44 3d")               # mov [r13+r15+disp8], r8b
        low = self.number()
        self.take("4c 89 c0 48 c1 e8")         # mov rax, r8 then shr rax, imm8
        high_shift = self.number("<B") & 63
        self.take("43 88 44 3d")               # mov [r13+r15+disp8], al
        high = self.number()
        self.take("49 c1 e8")                  # shr r8, imm8
        return Lane(read, shift, low, high_shift, high, self.number("<B") & 63)

    def decode(self):
        self.take("4d 39 e7")                  # cmp r15, r12
        self.relative("0f 83", 0x546)           # jae done
        self.take("49 83 f8")                  # cmp r8, imm8
        states = self.number()
        self.relative("0f 83", 0x39E)
        self.take("4d 39 f4")                  # cmp r12, r14
        self.relative("0f 85", 0x39E)           # jne tail
        self.take("49 83 fc")                  # cmp r12, imm8
        minimum = self.number()
        self.relative("0f 82", 0x39E)           # jb tail
        self.take("4d 89 e2 49 83 ea")         # mov r10, r12 then sub r10, imm8
        bias = self.number()
        self.take("4d 39 d7")                  # cmp r15, r10
        self.relative("0f 83", 0x39E)
        self.relative("4c 8d 1d", TABLES[2][0])  # lea r11, RIP-relative rows
        self.take("4c 89 df")                  # mov rdi, r11
        self.relative("4c 8d 1d", TABLES[1][0])  # lea r11, RIP-relative keys
        require(self.pc == 0x2E1, "pair loop start")
        lanes = tuple(self.lane(i == 0) for i in range(4))
        self.take("49 83 c7")                  # add r15, imm8
        stride = self.number()
        self.take("4d 39 d7")
        self.relative("0f 82", 0x2E1)           # jb bulk
        self.relative("e9", 0x29A)             # jmp header
        require(self.pc == 0x39E, "tail start")
        self.take("49 83 f8 04")               # cmp r8, 4
        self.relative("0f 83", 0x3D3)           # unmodeled fallback, unreachable for closed states
        self.take("4a 0f b6 04 3b")            # movzx rax, byte [rbx+r15]
        self.relative("4c 8d 1d", TABLES[0][0])
        self.take("49 8d 0c c3 4a 0f b7 14 41")  # [r11+rax*8] then load u16 at state*2
        self.take("49 89 d0 49 81 e0 ff 00 00 00")  # r8 = rdx & 255
        self.take("48 c1 ea 08 49 89 d1")      # r9 = rdx >> 8
        self.relative("e9", 0x4EA)
        require(self.pc == CODE[0][1], "tail read end")
        self.pc = CODE[1][0]
        self.take("47 88 44 3d 00 49 83 c7")   # store low byte then add r15, imm8
        scalar_stride = self.number()
        self.take("4d 89 c8 4d 39 e7")         # r8 = r9 then cmp r15, r12
        self.relative("0f 82", 0x2A3)
        self.take("4c 89 c3")                  # mov rbx, r8
        require(self.pc == CODE[1][1], "tail exit")
        self.pc = CODE[2][0]
        self.take("4d 89 f8 41 bf 00 00 00 00")  # r8 = seed then r15 = 0
        self.relative("e9", 0x29A)
        self.take("4c 89 c3")                  # mov rbx, r8
        self.relative("e9", 0x502)             # common return block
        require(self.pc == CODE[2][1], "header exit")
        return Loop(states, minimum, bias, lanes, stride, scalar_stride)
