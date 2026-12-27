"""Decode the fixed static pair8 profile. PCs are linked virtual addresses."""
from dataclasses import dataclass
import struct
from static_images import require


@dataclass(frozen=True)
class Ins:
    pc: int
    next_pc: int
    op: str
    args: tuple


@dataclass(frozen=True)
class Image:
    start: tuple[Ins, ...]
    entry: tuple[Ins, ...]
    leaf: tuple[Ins, ...]

    def constants(self):
        return self.entry[1].args[1], self.entry[2].args[1], self.entry[5].args[0]

    def lift(self):
        """Replace only the three decoded imm32 fields. Keep every destination."""
        ops = list(self.entry)
        for i, name in ((1, "x"), (2, "y"), (5, "expected")):
            ins = ops[i]
            require(ins.next_pc - ins.pc == 5, "wrong imm32 instruction width")
            ops[i] = Ins(ins.pc, ins.next_pc, ins.op, (*ins.args[:-1], name))
        return Image(self.start, tuple(ops), self.leaf)


def _one(buf, pc):
    require(len(buf) >= 1, "truncated instruction")
    first = buf[0]

    def ins(n, name, *args):
        require(n <= len(buf), "truncated operand")
        return Ins(pc, pc + n, name, args)

    if first == 0xc3:
        return ins(1, "ret")
    if first in (0xe8, 0xb8, 0xbe, 0xbf):
        require(len(buf) >= 5, "truncated imm32")
        if first == 0xe8:
            rel, = struct.unpack_from("<i", buf, 1)
            return ins(5, "call", pc + 5 + rel)
        return ins(5, "imm", {0xb8: "rax", 0xbe: "rsi", 0xbf: "rdi"}[first],
                   int.from_bytes(buf[1:5], "little"))
    if first == 0x3d:
        return ins(5, "cmp_imm", int.from_bytes(buf[1:5], "little"))
    if buf.startswith(b"\x48\x83"):
        require(len(buf) >= 4 and buf[2] in (0xe4, 0xec, 0xc4), "unknown RSP arithmetic")
        return ins(4, {0xe4: "align", 0xec: "sub", 0xc4: "add"}[buf[2]],
                   int.from_bytes(buf[3:4], "little", signed=True))
    if buf.startswith(b"\x48\x89\xc7"):
        return ins(3, "exit_arg")
    if buf.startswith(b"\x31\xed"):
        return ins(2, "zero_ebp")
    if buf.startswith(b"\x83\xc0"):
        return ins(3, "add_eax", int.from_bytes(buf[2:3], "little", signed=True))
    if buf[:2] in (b"\x89\xf0", b"\x89\xf8"):
        return ins(2, "mov_eax", "rsi" if buf[1] == 0xf0 else "rdi")
    if buf[:2] in (b"\x39\xf7", b"\x39\xfe"):
        return ins(2, "cmp", *(("rdi", "rsi") if buf[1] == 0xf7 else ("rsi", "rdi")))
    if buf.startswith(b"\x0f\x05"):
        return ins(2, "syscall")
    if buf.startswith(b"\x0f\x0b"):
        return ins(2, "ud2")
    if buf.startswith(b"\x0f\xb6\xc0"):
        return ins(3, "movzx")
    if buf[:3] in (b"\x0f\x94\xc0", b"\x0f\x95\xc0"):
        return ins(3, "set", buf[1] & 15)
    if len(buf) >= 3 and first == 0x0f and 0x42 <= buf[1] <= 0x47 and buf[2] in (0xc6, 0xc7):
        return ins(3, "cmov", buf[1] & 15, "rsi" if buf[2] == 0xc6 else "rdi")
    raise ValueError(f"unsupported instruction at {pc:#x}")


def decode(raw):
    """Follow e_entry and both decoded rel32 calls. Enforce disjoint live code."""
    require(type(raw) is bytes and len(raw) == 4096, "expected one ELF file page")
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", raw)
    ident, kind, machine, version, ip, phoff = header[:6]
    require(ident == b"\x7fELF\x02\x01\x01" + bytes(9) and (kind, machine, version) == (2, 62, 1)
            and phoff == 64 and header[6:] == (0, 0, 64, 56, 3, 0, 0, 0), "ELF64 header")
    rx, rw, stack = tuple(struct.iter_unpack("<IIQQQQQQ", raw[phoff:phoff + 168]))
    base, limit = rx[3], rx[5]
    require(base == 0x400000 and 256 < limit < 4096 and rx == (1, 5, 0, base, base, limit, limit, 4096)
            and rw == (1, 6, 4096, base + 4096, base + 4096, 0, 0, 4096)
            and stack == (0x6474e551, 6, 0, 0, 0, 0, 0, 16), "ELF load or stack profile")
    live = set(range(phoff + 168))

    def straight(pc, sequence):
        result = []
        for op in sequence.split():
            offset = pc - base
            require(phoff + 168 <= offset < limit, "target outside executable code")
            ins = _one(raw[offset:limit], pc)
            used = range(offset, ins.next_pc - base)
            require(ins.op == op and live.isdisjoint(used), "unexpected opcode or overlapping instructions")
            live.update(used)
            result.append(ins)
            pc = ins.next_pc
        return tuple(result)

    start = straight(ip, "zero_ebp align call exit_arg imm syscall ud2")
    entry = straight(start[2].args[0], "sub imm imm call add cmp_imm set movzx add_eax ret")
    leaf = straight(entry[3].args[0], "mov_eax cmp cmov ret")
    offsets = sorted([entry[0].pc - base, leaf[0].pc - base])
    require(ip == base + phoff + 168 and offsets[0] == 256 and offsets[1] % 16 == 0
            and max(live) + 1 == limit and not any(b for i, b in enumerate(raw) if i not in live),
            "nonzero padding or noncanonical code extent")
    return Image(start, entry, leaf)
