"""Offline concrete model of the instructions reached by the 57 registered cases."""
from hashlib import sha256
import re
from struct import unpack_from
import subprocess

from check import digest, encode, require, U64


def section(image):
    shoff, = unpack_from("<Q", image, 40)
    size, count, names = unpack_from("<HHH", image, 58)
    require(image[:7] == b"\x7fELF\x02\x01\x01" and size == 64, "ELF64")
    headers = [unpack_from("<IIQQQQIIQQ", image, shoff+i*size) for i in range(count)]
    strings = headers[names][4]
    row, = [h for h in headers if image[strings+h[0]:strings+h[0]+6] == b".text\0"]
    require(row[1:3] == (1, 6), "executable .text")
    return row[3], image[row[4]:row[4]+row[5]]


def listing(lib, pin, binary):
    """Independently require instruction boundaries and matching file bytes."""
    blob = lib.read_bytes()
    require(digest(blob) == pin, "linked identity")
    base, text = section(blob)
    zero, obj = section(binary)
    require(zero == 0 and len(obj) == len(text), "object extent")
    output = subprocess.check_output(
        ["/usr/bin/objdump", "-d", "-w", "-M", "intel", "-j", ".text", lib],
        text=True, timeout=15, env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"})
    symbols, code = {}, {}
    offset = 0
    for line in output.splitlines():
        label = re.fullmatch(r"([0-9a-f]+) <(\w+)>:", line)
        if label:
            require(label[2] not in symbols, "duplicate symbol")
            symbols[label[2]] = int(label[1], 16) - base
        if "\t" not in line:
            continue
        address, hex_bytes, ins = line.split("\t")
        raw = bytes.fromhex(hex_bytes)
        end = offset+len(raw)
        require(raw and int(address.strip()[:-1], 16) == base+offset and
                text[offset:end] == raw, "linked .text coverage")
        op, _, args = ins.partition(" ")
        external = re.fullmatch(r"\s*[0-9a-f]+ <(calloc|free)@plt>", args) if op == "call" else None
        if external:
            require(raw[0] == 0xe8 and obj[offset:end] == b"\xe8\0\0\0\0", "external call")
        else:
            require(obj[offset:end] == raw, "linked .text changed beyond PLT calls")
        if op.startswith("j") or op == "call":
            width = 1 if len(raw) == 2 else 4
            dest = base+end+int.from_bytes(raw[-width:], "little", signed=True)
            require(dest == int(args.split()[0], 16), "branch displacement")
        code[offset] = (raw, op, external[1] if external else None)
        offset = end
    require(offset == len(text) and digest(lib.read_bytes()) == pin, "complete listing")
    return symbols, code


# Register numbers are the native ModR/M fields. Addresses are internal integers.
AX, CX, DX, SP, BP, SI, DI = 0, 1, 2, 4, 5, 6, 7
STACK, ROOT = 0x1000008, 0x200000
JCC = {2: "b", 3: "ae", 4: "e", 5: "ne", 6: "be", 8: "s"}


class Replay:
    def __init__(self, args, data):
        words = tuple(int(a) & U64 for a in args)
        if data is not None:
            words = (ROOT, len(data), *words)
        require(len(words) <= 5, "argument registers")
        self.r = dict(zip((DI, SI, DX, CX, 8), words))
        self.r.update({SP: STACK, BP: 0})
        self.mem = {}
        self.allocations = {}
        self.flags = {}
        self.branches = []
        self.direction = 1
        self.digest = sha256()

    def memory(self, addr, width, value=None):
        # External read_byte must trap before *any* user payload access.
        require(STACK-65536 <= addr <= STACK-width or any(
            start <= addr <= start+n-width for start, n in self.allocations.items()),
            ("unmodelled access", addr, width))
        if value is not None:
            for i, b in enumerate((value & ((1 << (width*8))-1)).to_bytes(width, "little")):
                self.mem[addr+i] = b
        else:
            return int.from_bytes(bytes(self.mem[addr+i] for i in range(width)), "little")

    def push(self, value):
        self.r[SP] -= 8
        self.memory(self.r[SP], 8, value)

    def pop(self):
        value = self.memory(self.r[SP], 8)
        self.r[SP] += 8
        return value

    def allocate(self):
        r = self.r
        size = r[DI]*r[SI]
        require(1 <= size <= 16 and len(self.allocations) < 4, "small successful calloc")
        addr = 0x300000+256*len(self.allocations)
        self.allocations[addr] = size
        self.memory(addr, size, 0)
        self.r = {AX: addr, SP: r[SP], BP: r[BP]}
        self.flags = {}

    def alu(self, op, a, b):
        sign = 1 << 63
        if op == "add":
            v = (a+b) & U64
            cf = a+b > U64
            of = bool((~(a^b) & (a^v)) & sign)
        elif op in ("sub", "cmp"):
            v = (a-b) & U64
            cf = a < b
            of = bool(((a^b) & (a^v)) & sign)
        else:
            require(op in ("test", "xor", "and"), "alu")
            v = a^b if op == "xor" else a&b
            cf = of = False
        sf = bool(v & sign)
        self.flags = dict(e=v == 0, ne=v != 0, b=cf, ae=not cf, be=cf or v == 0,
                          s=sf, ge=sf == of)
        self.operands = (op, a, b)
        return v

    def step(self, pc, raw, external):
        n = len(raw)
        end = pc+n
        r = self.r
        if raw == b"\x55":
            self.push(r[BP])
            return "push", end
        if raw == b"\xc9":
            r[SP] = r[BP]
            r[BP] = self.pop()
            return "leave", end
        if raw == b"\xc3":
            return "ret", self.pop()
        if raw == b"\x48\x8b\x04\x24":
            # Stack-page touch in the prologue. The loaded value is dead.
            require(STACK-65536 <= r[SP] <= STACK-8, "stack touch")
            r.pop(AX, None)
            return "mov", end
        if raw == b"\x48\x81\xf9\0\0\x10\0":
            self.alu("cmp", r[CX], 1 << 20)
            return "cmp", end
        if raw == b"\x48\x83\xe0\x01":
            r[AX] = self.alu("and", r[AX], 1)
            return "and", end
        if raw == b"\x48\x25\xff\0\0\0":
            r[AX] = self.alu("and", r[AX], 255)
            return "and", end
        if raw == b"\x89\xc0":
            r[AX] &= 0xffffffff
            return "mov", end
        if raw == b"\x88\x10":
            self.memory(r[AX], 1, r[DX])
            return "mov", end
        if raw == b"\x0f\xb6\xc0":
            r[AX] &= 255
            return "movzx", end
        if raw == b"\xfc":
            self.direction = 1
            return "cld", end
        if raw == b"\xf3\xa4":
            require(r[CX] <= 16 and self.direction == 1, "forward movsb")
            while r[CX]:
                self.memory(r[DI], 1, self.memory(r[SI], 1))
                r[DI] += 1
                r[SI] += 1
                r[CX] -= 1
            return "rep", end
        if raw[0] == 0xe8 and n == 5:
            if external:
                require(external == "calloc", "modelled import")
                self.allocate()
                return "call", end
            self.push(end)
            return "call", end+int.from_bytes(raw[1:], "little", signed=True)
        if raw[0] in (0xe9, 0xeb) and n == (5 if raw[0] == 0xe9 else 2):
            return "jmp", end+int.from_bytes(raw[1:], "little", signed=True)
        if ((n == 2 and 0x70 <= raw[0] <= 0x7f) or
                (n == 6 and raw[0] == 15 and 0x80 <= raw[1] <= 0x8f)):
            prefix = 1 if n == 2 else 2
            cc = JCC[raw[prefix-1] & 15]
            dest = end+int.from_bytes(raw[prefix:], "little", signed=True)
            taken = self.flags[cc]
            self.branches.append((pc, end, dest, "j"+cc, taken, *self.operands))
            return "j"+cc, dest if taken else end
        if n == 3 and raw[0] == 15 and raw[2] == 0xc0:
            cc = {0x92: "b", 0x96: "be", 0x9d: "ge"}[raw[1]]
            r[AX] = (r[AX] & ~255) | int(self.flags[cc])
            return "set"+cc, end
        if n == 10 and raw[0] in (0x48, 0x49) and 0xb8 <= raw[1] <= 0xbf:
            reg = (raw[1] & 7)+8*(raw[0] & 1)
            r[reg] = int.from_bytes(raw[2:], "little")
            return "movabs", end
        if n == 7 and raw[:3] == b"\x48\x81\xec":
            r[SP] = self.alu("sub", r[SP], int.from_bytes(raw[3:], "little", signed=True) & U64)
            return "sub", end
        if n in (3, 7) and raw[0] in (0x48, 0x4c):
            opcode, m = raw[1:3]
            reg = ((m >> 3) & 7) + (8 if raw[0] == 0x4c else 0)
            rm = m & 7
            if m >> 6 == 2 and rm != SP and n == 7:
                addr = (r[rm]+int.from_bytes(raw[3:], "little", signed=True)) & U64
                if opcode == 0x8d:
                    r[reg] = addr
                    return "lea", end
                if opcode == 0x89:
                    self.memory(addr, 8, r[reg])
                    return "mov", end
                if opcode == 0x8b:
                    r[reg] = self.memory(addr, 8)
                    return "mov", end
            if m >> 6 == 3 and n == 3:
                if opcode == 0x89:
                    r[rm] = r[reg]
                    return "mov", end
                op = {0x01: "add", 0x29: "sub", 0x39: "cmp", 0x85: "test",
                      0x21: "and", 0x31: "xor"}[opcode]
                v = self.alu(op, r[rm], r[reg])
                if op not in ("test", "cmp"):
                    r[rm] = v
                return op, end
        raise ValueError(("unsupported reached bytes", hex(pc), raw.hex()))

    def run(self, program, name):
        symbols, code = program
        pc = symbols[name]
        prev = None
        for step in range(1, 5001):
            raw, mnemonic, external = code[pc]
            self.digest.update(encode((pc, raw.hex()))+b"\n")
            if raw == b"\x0f\x0b":
                require(mnemonic == "ud2", "UD2 boundary")
                return dict(offset=pc, preceding=prev, steps=step, path_sha256=self.digest.hexdigest(),
                            branches=self.branches)
            decoded, target = self.step(pc, raw, external)
            require(decoded == mnemonic, ("instruction disagreement", hex(pc), mnemonic, decoded))
            prev, pc = (pc, decoded), target
        raise ValueError("path exceeds model")
