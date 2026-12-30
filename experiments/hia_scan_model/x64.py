"""Offline semantics for the instructions in the four pinned HIA scan objects."""
from hashlib import sha256
from struct import unpack_from
import subprocess
import z3 as z


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def u64(n):
    return z.BitVecVal(n, 64)


def low32(n):
    return z.Extract(31, 0, n)


def wide(n):
    return z.ZeroExt(64-n.size(), n)


def signed(data):
    return int.from_bytes(data, "little", signed=True)


# Literal encodings of reached operations. Registers omitted by the decoder
# cannot be modified. All offsets below are relative to .text or the stack.
FIXED = {
    "55":"push", "4889e5":"mov", "488b0424":"mov", "4889f8":"mov", "4889f0":"mov",
    "89c0":"mov", "488b00":"mov", "0fb600":"movzx", "0fb6c0":"movzx",
    "480f45c1":"cmovne", "4825ff000000":"and", "48f7d0":"not", "4809c8":"or",
    "4821c8":"and", "4831c8":"xor", "4801c8":"add", "01c8":"add", "480fafc1":"imul",
    "0fafc1":"imul", "4829c8":"sub", "4829ca":"sub", "4839c8":"cmp", "4839d1":"cmp",
    "4885c0":"test", "4885c9":"test", "4885d2":"test", "0f92c0":"setb", "0f93c0":"setae",
    "0f94c0":"sete", "0f95c0":"setne", "c9":"leave", "c3":"ret", "0f0b":"ud2",
}
# A prefix followed by a fixed-size immediate or displacement.
EXTENDED = {
    "48b8": ("movabs",8), "48b9": ("movabs",8), "4881ec": ("sub",4), "48c1e8": ("shr",1),
    "4881f9": ("cmp",4), "4883fa": ("cmp",1), "488dbd": ("lea",4), "488db5": ("lea",4),
    "488985": ("mov",4), "4889b5": ("mov",4), "488982": ("mov",4), "488b85": ("mov",4),
    "488b87": ("mov",4), "488b8d": ("mov",4), "488b95": ("mov",4), "e8": ("call",4),
    "e9": ("jmp",4), "72": ("jb",1), "73": ("jae",1), "74": ("je",1),
    "75": ("jne",1), "76": ("jbe",1), "0f84": ("je",4),
}


def decode(raw):
    key = raw.hex()
    if key in FIXED:
        return key, FIXED[key], 0
    (prefix, name, width), = [(p, op, size) for p, (op, size) in EXTENDED.items()
                               if key.startswith(p) and len(key) == len(p)+2*size]
    return prefix, name, signed(raw[-width:])


def read_elf(path, raw):
    need(raw[:7] == b"\x7fELF\x02\x01\x01" and raw[16:20] == b"\x01\x00\x3e\x00", "x64 ELF")
    start, = unpack_from("<Q", raw, 40)
    size, count, names = unpack_from("<HHH", raw, 58)
    need((size, count, names) == (64, 7, 4), "section headers")
    rows = [unpack_from("<IIQQQQIIQQ", raw, start+size*i) for i in range(count)]
    namebase = rows[names][4]
    sections = {raw[namebase+r[0]:].split(b"\0",1)[0]:r for r in rows}
    t = sections[b".text"]
    need(t == rows[1] and t[1:4] == (1, 6, 0) and sections[b".rela.text"][5] == 0,
         ".text extent or relocation")
    text = raw[t[4]:t[4]+t[5]]
    s = sections[b".symtab"]
    need(s[5] == 72 and s[9] == 24 and s[6] == 3, "symbol table")
    name, info, other, section, entry, length = unpack_from("<IBBHQQ", raw, s[4]+48)
    need(raw[rows[3][4]+name:].startswith(b"both\0") and (info, other, section) == (18,0,1)
         and entry+length == len(text), "both function")
    listing = subprocess.check_output(
        ["/usr/bin/objdump","-d","-w","-M","intel","-j",".text",path],
        env={"LC_ALL":"C","PATH":"/usr/bin:/bin"}, text=True, timeout=15)
    code = {}
    offset = 0
    for line in listing.splitlines():
        if "\t" not in line:
            continue
        at, encoded, asm = line.split("\t")
        data = bytes.fromhex(encoded)
        end = offset+len(data)
        need(int(at.strip()[:-1], 16) == offset and data and data == text[offset:end], "instruction bytes")
        key, op, imm = decode(data)
        need(asm.split()[0] == op, ("mnemonic", offset, op))
        if op.startswith("j") or op == "call":
            need(end+imm == int(asm.split()[1], 16), "relative destination")
        code[offset] = (key, op, imm, end)
        offset = end
    need(offset == len(text) and path.read_bytes() == raw and entry in code, "incomplete .text")
    return entry, text, code


class State:
    """Concrete stack-relative addresses, symbolic input words and integer registers."""
    def __init__(self, registers, memory):
        self.r = registers
        self.mem = memory
        self.flags = {}
        self.guards = []
        self.reads = []
        self.trace = []
        self.lowest = registers["sp"]

    def set_sp(self, x):
        need(type(x) is int and -4096 <= x <= 8 and x % 8 == 0, "stack pointer")
        self.r["sp"] = x
        self.lowest = min(x, self.lowest)

    def stack(self, addr, value=None):
        need(type(addr) is int and addr % 8 == 0 and self.r["sp"] <= addr <= 0, "stack address")
        if value is None:
            need(addr in self.mem, ("uninitialised stack word", addr))
            return self.mem[addr]
        need(addr < 0, "overwrite caller return address")
        self.mem[addr] = value

    def push(self, x):
        self.set_sp(self.r["sp"]-8)
        self.stack(self.r["sp"], x)

    def pop(self):
        old = self.r["sp"]
        x = self.stack(old)
        self.set_sp(old+8)
        return x

    def flags64(self, value, carry):
        self.flags = dict(e=value == 0, ne=value != 0, b=carry,
                          ae=z.Not(carry), be=z.Or(carry, value == 0))

    def step(self, pc, instruction, decisions):
        key, op, imm, end = instruction
        r = self.r
        if op == "jmp":
            return end+imm
        if op.startswith("j"):
            taken = decisions(pc, op)
            flag = self.flags[op[1:]]
            self.guards.append(flag if taken else z.Not(flag))
            return end+imm if taken else end
        if op == "call":
            need(end+imm == 0 and r["sp"] % 16 == 8, "internal call and stack alignment")
            self.push(end)
            return end+imm
        if op == "ret":
            return self.pop()
        if op == "push":
            self.push(r["bp"])
        elif op == "leave":
            self.set_sp(r["bp"])
            r["bp"] = self.pop()
        elif key == "4889e5":
            r["bp"] = r["sp"]
        elif key == "4881ec":
            need(0 < imm <= 4096 and imm % 16 == 0, "frame size")
            self.set_sp(r["sp"]-imm)
            self.flags = {}
        elif key == "488b0424":
            # A page touch of a word inside the reserved writable stack.
            # RAX becomes unknown and must be defined before its next use.
            need(-4096 <= r["sp"] <= -8, "stack probe")
            r.pop("ax", None)
        elif key in ("4889f8","4889f0"):
            r["ax"] = r["di" if key == "4889f8" else "si"]
        elif op == "lea":
            r["di" if key == "488dbd" else "si"] = r["bp"]+imm
        elif key in ("488985","4889b5"):
            self.stack(r["bp"]+imm, r["ax" if key == "488985" else "si"])
        elif key == "488982":
            need(r["dx"]+imm == -72, "only the caller result word")
            self.stack(r["dx"]+imm, r["ax"])
        elif key == "488b87":
            r["ax"] = self.stack(r["di"]+imm)
        elif key in ("488b85","488b8d","488b95"):
            dest = {"488b85":"ax","488b8d":"cx","488b95":"dx"}[key]
            r[dest] = self.stack(r["bp"]+imm)
        elif key in ("488b00","0fb600"):
            width = 8 if key == "488b00" else 1
            word = z.BitVec("load"+str(len(self.reads)), 8*width)
            self.reads.append((r["ax"], width, word))
            r["ax"] = wide(word)
        elif op == "movabs":
            r["ax" if key == "48b8" else "cx"] = u64(imm)
        elif key == "89c0":
            r["ax"] = wide(low32(r["ax"]))
        elif key == "0fb6c0":
            r["ax"] = wide(z.Extract(7, 0, r["ax"]))
        elif op.startswith("set"):
            bit = z.If(self.flags[op[3:]], z.BitVecVal(1,8), z.BitVecVal(0,8))
            r["ax"] = z.Concat(z.Extract(63,8,r["ax"]), bit)
        elif op == "cmovne":
            r["ax"] = z.If(self.flags["ne"], r["cx"], r["ax"])
        elif op == "test":
            reg = {"4885c0":"ax","4885c9":"cx","4885d2":"dx"}[key]
            self.flags64(r[reg], z.BoolVal(False))
        elif op in ("sub","cmp"):
            a, b = {"4829c8":("ax","cx"),"4829ca":("dx","cx"),"4839c8":("ax","cx"),
                    "4839d1":("cx","dx"),"4881f9":("cx",None),"4883fa":("dx",None)}[key]
            x, y = r[a], r[b] if b else u64(imm)
            self.flags64(x-y, z.ULT(x,y))
            if op == "sub":
                r[a] = x-y
        elif key == "4801c8":
            s = r["ax"]+r["cx"]
            self.flags64(s, z.ULT(s, r["ax"]))
            r["ax"] = s
        elif op == "not":
            r["ax"] = ~r["ax"]
        else:
            # No subsequent flag consumer may rely on these instructions.
            self.flags = {}
            if key in ("01c8","0fafc1"):
                a, b = low32(r["ax"]), low32(r["cx"])
                r["ax"] = wide(a+b if op == "add" else a*b)
            elif key == "480fafc1":
                r["ax"] = r["ax"]*r["cx"]
            elif op == "shr":
                r["ax"] = z.LShR(r["ax"], imm & 63)
            elif op == "and":
                r["ax"] &= u64(255) if key == "4825ff000000" else r["cx"]
            elif op == "xor":
                r["ax"] ^= r["cx"]
            elif op == "or":
                r["ax"] |= r["cx"]
            else:
                raise ValueError(("unmodelled or trapping path", pc, op))
        return end

    def run(self, code, start, cuts, decisions):
        pc = start
        while True:
            need(pc in code and pc not in self.trace, "path must hit a cut or return")
            self.trace.append(pc)
            pc = self.step(pc, code[pc], decisions)
            if pc == "return" or pc in cuts:
                return pc
