"""A byte reader for exactly the measured entry and its object and DSO layouts."""
from dataclasses import dataclass
from hashlib import sha256
from struct import unpack_from

ENTRY, FAST, EVEN = 0x6A0, 0x6F9, 0x71D
TREE, FIRST, RETURN, SLOW = 0x72B, 0x780, 0x844, 0x848
END, TEXT = 0x9A6, 0x11BE0
TABLES = ((0x9C0, 0x11C0), (0x11C0, 0x111C0), (0x111C0, TEXT))


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def extract(data, linked):
    """Independently bind the symbol, mapping and relocations of the pinned images."""
    need(len(data) == (84840 if linked else 73576), "image length")
    ident, kind, cpu, v, _, ph, sh, _, eh, ps, pn, ss, sn, names = unpack_from(
        "<16sHHIQQQIHHHHHH", data)
    need(ident[:7] == b"\x7fELF\x02\x01\x01" and cpu == 62 and kind == (3 if linked else 1)
         and v == 1 and eh == ss == 64 and sn == (25 if linked else 7)
         and names < sn and sh + sn*ss == len(data), "ELF profile")
    rows = [unpack_from("<IIQQQQIIQQ", data, sh+i*ss) for i in range(sn)]

    def section(n):
        need(0 <= n < sn, "section index")
        off, size = rows[n][4:6]
        need(off+size <= len(data), "section bounds")
        return data[off:off+size]

    def label(strings, index):
        end = strings.find(b"\0", index)
        need(end >= index, "unterminated label")
        return strings[index:end]

    strings = section(names)
    ids = {label(strings, row[0]):i for i,row in enumerate(rows)}
    need(len(ids) == sn and {b".text", b".symtab"} <= ids.keys(), "section names")
    tid = ids[b".text"]
    hdr = rows[tid]
    skip = 0xC0 if linked else 0
    off, base = hdr[4]+skip, hdr[3]+skip
    need(hdr[1:3] == (1, 6) and hdr[5] == TEXT+skip and
         (off, base) == ((0x1120, 0x1120) if linked else (64, 0)), "text profile")
    for name in ([b".symtab", b".dynsym"] if linked else [b".symtab"]):
        need(name in ids, "missing symbol table")
        sid = ids[name]
        need(rows[sid][9] == 24 and rows[sid][5] % 24 == 0, "symbol width")
        table, strings = section(sid), section(rows[sid][6])
        matches = []
        for i in range(0, len(table), 24):
            key, info, vis, idx, value, size = unpack_from("<IBBHQQ", table, i)
            if label(strings, key) == b"json_marks":
                matches.append((info, vis, idx, value-base, size))
        need(matches == [(18, 0, tid, ENTRY, END-ENTRY)], "entry binding")
    if linked:
        need(ps == 56 and pn == 7 and ph + ps*pn <= len(data), "program headers")
        segments = [unpack_from("<IIQQQQQQ", data, ph+i*ps) for i in range(pn)]
        overlap = [(flags, start, va, size, mem) for t,flags,start,va,_,size,mem,_ in segments
                   if t == 1 and va < base+TEXT and base < va+mem]
        need(len(overlap) == 1, "multiple mappings")
        flags, start, va, size, mem = overlap[0]
        need(flags == 5 and va <= base and base+TEXT <= va+size <= va+mem and
             start+base-va == off, "RX mapping")
    relocations = []
    for i,row in enumerate(rows):
        need(row[1] not in (9, 19), "unsupported relocation")
        if row[1] != 4:
            continue
        need(row[9] == 24 and row[5]%24 == 0 and
             (linked or (row[7] == tid and row[6] == ids[b".symtab"])), "RELA format")
        block = section(i)
        for j in range(0,len(block),24):
            addr, info, addend = unpack_from("<QQq", block, j)
            rel = addr-base
            end = rel + (8 if linked else 4)
            need(all(end <= a or rel >= b for a,b in ((ENTRY,SLOW),*TABLES)), "relocation in path")
            if linked:
                need(info & 0xffffffff in (6,7,8) and (end <= 0 or rel >= TEXT), "DSO relocation")
            else:
                need(info & 0xffffffff == 4 and addend == -4, "object relocation")
            relocations.append((rel,info >> 32))
    need(len(relocations) == 8 if linked else
         relocations == [(0x1c3,6),(0x52b,6),(0x64a,2),(0x961,3)], "relocation inventory")
    text = section(tid)[skip:]
    call, disp = unpack_from("<Bi", text, 0x960)
    need(call == 0xe8 and (0x965+disp == 0x1c9 if linked else disp == 0), "fallback call")
    return text, off


@dataclass(frozen=True)
class Lane:
    read: int
    scale: int
    write: int
    shift: int


@dataclass(frozen=True)
class Entry:
    limit: int
    state_limit: int
    parity_mask: int
    scalar_shift: int
    branches: dict
    lanes: tuple

    def trace(self, n):
        """Follow the actual, unsigned length tests for a concrete short length."""
        need(type(n) is int and 0 <= n < 16, "length outside finite model")
        pc = TREE
        nodes = []
        while pc < FIRST:
            need(pc in self.branches and len(nodes)<len(self.branches), "invalid dispatch PC")
            nodes.append(pc)
            opcode, threshold, yes, no = self.branches[pc]
            take = opcode == "jmp" or (n < threshold if opcode == "jb" else n >= threshold)
            pc = yes if take else no
        need(FIRST <= pc <= RETURN and (pc-FIRST)%28 == 0, "mid-instruction target")
        return bool(n & self.parity_mask), self.lanes[(pc-FIRST)//28:], nodes


class Reader:
    """Reject all encodings outside the stated REX, opcode, ModRM and SIB forms."""
    def __init__(self,text):
        self.text, self.pc = text, ENTRY

    def take(self, pattern):
        data = bytes.fromhex(pattern)
        need(self.text[self.pc:self.pc+len(data)] == data, f"instruction at {self.pc:#x}")
        self.pc += len(data)

    def imm(self, signed=True):
        v = self.text[self.pc]
        self.pc += 1
        return v-256 if signed and v >= 128 else v

    def rel(self, pattern, expected=None):
        self.take(pattern)
        delta, = unpack_from("<i", self.text, self.pc)
        self.pc += 4
        addr = self.pc + delta
        need(expected is None or addr == expected, f"relative target at {self.pc-4:#x}")
        return addr

    def decode(self):
        need(len(self.text) == TEXT, "text length")
        # No memory access, push, argument clobber or write to a nonvolatile
        # register. R9 and R10, the only scratch registers, are caller-saved.
        self.take("48 83 fe")                       # cmp rsi,sign-extended imm8
        limit = self.imm()
        self.rel("0f 87", SLOW)                     # ja
        self.take("48 39 ce")                       # cmp rsi,rcx
        self.rel("0f 85", SLOW)                     # jne
        self.take("49 83 f8")                       # cmp r8,sign-extended imm8
        state_limit = self.imm()
        self.rel("0f 87", SLOW)
        self.take("48 85 ff")                       # test rdi,rdi
        self.rel("0f 84", SLOW)
        self.take("49 89 f9 49 01 f1")              # r9=rdi+rsi
        self.rel("0f 82", SLOW)                     # jb on carry
        self.take("48 85 d2")
        self.rel("0f 84", SLOW)
        self.take("49 89 d2 49 01 f2")              # r10=rdx+rsi
        self.rel("0f 82", SLOW)
        self.take("49 39 d1")                       # cmp r9,rdx
        self.rel("0f 86", FAST)                     # jbe
        self.take("49 39 fa")                       # cmp r10,rdi
        self.rel("0f 87", SLOW)
        need(self.pc == FAST, "guard extent")
        self.take("40 f6 c6")                       # test sil,imm8
        parity = self.imm(False)
        self.rel("0f 84", EVEN)
        self.rel("4c 8d 1d", TABLES[0][0])           # r11=scalar base
        self.take("0f b6 07 49 8d 04 c3")           # eax=*p; rax=r11+8*rax
        self.take("46 0f b7 04 40 44 88 02")        # r8d=word [rax+r8*2]; [rdx]=r8b
        self.take("41 c1 e8")                       # shr r8d,imm8
        shift = self.imm(False) & 31
        need(self.pc == EVEN, "odd byte extent")
        self.rel("48 8d 0d", TABLES[1][0])           # rcx=key base
        self.rel("4c 8d 1d", TABLES[2][0])           # r11=row base
        need(self.pc == TREE, "tree entry")
        tree = {}
        while self.pc < FIRST:
            pos = self.pc
            if self.text[pos] == 0xe9:
                tree[pos] = ("jmp", 0, self.rel("e9"), None)
                continue
            self.take("48 83 fe")                   # cmp rsi,sign-extended imm8
            imm = self.imm() & ((1 << 64)-1)
            if self.text[self.pc:self.pc+2] == b"\x0f\x82":
                op, target = "jb", self.rel("0f 82")
            else:
                op, target = "jae", self.rel("0f 83")
            tree[pos] = (op, imm, target, self.pc)
        need(self.pc == FIRST and len(tree)==10, "dispatch extent")
        starts = set(tree) | set(range(FIRST,RETURN+1,28))
        for pos, (_,_,yes,no) in tree.items():
            need(yes > pos and yes in starts and (no is None or no in starts), "invalid tree target")
        lanes = []
        for _ in range(7):
            self.take("41 0f b7 41")                # eax=word [r9+disp8]
            read = self.imm()
            self.take("0f b6 04 01 c1 e0")          # eax=byte [rcx+rax]; shl eax,imm8
            scale = self.imm(False) & 31
            self.take("4c 01 d8 46 8b 04 c0")       # rax+=r11; r8d=dword [rax+r8*8]
            self.take("66 45 89 42")                # word [r10+disp8]=r8w
            write = self.imm()
            self.take("41 c1 e8")
            lanes.append(Lane(read,scale,write,self.imm(False)&31))
        need(self.pc == RETURN, "return target")
        self.take("4c 89 c0 c3")                     # rax=r8; ret
        need(self.pc == SLOW, "fallback target")
        return Entry(limit,state_limit,parity,shift,tree,tuple(lanes))
