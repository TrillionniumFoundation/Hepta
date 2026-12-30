"""Fixed-image reader for the measured x86-64 histogram function."""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from types import SimpleNamespace
import json


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def read_image(path, linked, identity):
    data = path.read_bytes()
    require(digest(data) == identity, 'artifact changed')
    require(data[:7] == b'\x7fELF\x02\x01\x01' and unpack_from('<HH', data, 16) ==
            (3 if linked else 1, 62), 'x86-64 ELF')
    # File offsets, section inventory and symbol positions are fixed by hash.
    ph, sh = unpack_from('<QQ', data, 32)
    _, pn, ssize, sn = unpack_from('<HHHH', data, 54)
    require(ssize == 64 and sh+sn*ssize == len(data), 'section table')
    sections = [unpack_from('<IIQQQQIIQQ', data, sh+64*i) for i in range(sn)]
    base = 0x1110 if linked else 0
    offset = 0x1110 if linked else 64
    text = sections[12 if linked else 1]
    require(text[1:3] == (1, 6) and text[4]+base-text[3] == offset and
            text[3] <= base and base+0x2f1 <= text[3]+text[5], 'executable extent')
    if linked:
        segments = [unpack_from('<IIQQQQQQ', data, ph+56*i) for i in range(pn)]
        require(any(t == 1 and flags == 5 and va <= base and base+0x2f1 <= va+size
                    and off+base-va == offset for t, flags, off, va, _, size, _, _ in segments),
                'RX load mapping')
    for section in sections:
        require(section[1] not in (9, 19), 'unexpected REL or RELR')
        if section[1] == 4:
            require(section[9] == 24, 'RELA layout')
            for pos in range(section[4], section[4]+section[5], 24):
                target, info = unpack_from('<QQ', data, pos)
                require((info & 0xffffffff) in ((6, 7, 8) if linked else (4,)), 'relocation kind')
                require(target+8 <= base or target >= base+0x2ea, 'relocation intersects checked code')
    return data[offset:offset+0x2ea]


def load(folder):
    raw = (Path(__file__).resolve().parent.parent/'hia_leaf_lanes/results.json').read_bytes()
    require(digest(raw) == '631b1cad48d895dd0388324701b6fce0244834b2356363c869edbf4e19605113', 'receipt')
    receipt = json.loads(raw)
    obj = read_image(folder/'lanes.o', False, receipt['images']['lanes']['object_sha256'])
    so = read_image(folder/'lanes.so', True, receipt['artifacts']['lanes.so'])
    require(obj == so and len(obj) == 746, 'checked region changed at link')
    return obj


class Reader:
    """Match exact REX, opcode, ModRM and SIB forms and resolve all branches."""
    def __init__(self, raw):
        self.raw = raw
        self.pc = 0

    def take(self, n):
        offset = self.pc
        self.pc += n
        require(self.pc <= len(self.raw), 'truncated instruction')
        return self.raw[offset:self.pc]

    def fixed(self, pattern):
        b = bytes.fromhex(pattern)
        require(self.take(len(b)) == b, f'unexpected instruction at {self.pc-len(b):x}')

    def imm(self, pattern, width=1):
        self.fixed(pattern)
        return int.from_bytes(self.take(width), 'little', signed=True)

    def jump(self, pattern, target):
        delta = self.imm(pattern, 4)
        require(self.pc+delta == target, 'wrong branch target')

    def exit(self, result):
        self.fixed('4c8b95f8ffffff')                    # r10 = saved result pointer
        require(self.imm('b8', 4) == result, 'result')
        self.fixed('49898200000000')                    # store rax
        self.fixed('488b9df0ffffff 4c8ba5e8ffffff 4c8bade0ffffff 4c8bb5d8ffffff 4c8bbdd0ffffff c9 c3')

    def updates(self, private):
        # Ordered movzx of an input byte and addq to the selected scaled bin.
        sequence = []
        for k in range(8):
            if k:
                disp = self.imm('4a0fb6443b' if private else '4e0fb6443b')
            else:
                self.fixed('4a0fb6043b' if private else '4e0fb6043b')
                disp = 0
            if private:
                bases = ('488304c7', '498304c0', '498304c1', '488304c6')
                form = self.take(4).hex()
                require(form in bases, 'qword update form')
                lane = bases.index(form)
            else:
                self.fixed('4b8344c500')
                lane = 0
            sequence.append((disp, lane, self.imm('')))
        return sequence


def decode(raw):
    r = Reader(raw)
    v = SimpleNamespace()
    r.fixed('55 4889e5')                              # frame and stack probes
    v.probes = []
    for _ in range(2):
        v.probes.append(r.imm('4881ec', 4))
        r.fixed('4c8b9c2400000000')
    r.fixed('48899df0ffffff 4c89a5e8ffffff 4c89ade0ffffff 4c89b5d8ffffff 4c89bdd0ffffff 4889b5f8ffffff')
    # rbx, r12, r13, r14 and r15 receive source, length, output, capacity and seed.
    r.fixed('488b8700000000 4889c3 488b8708000000 4989c4 488b8710000000 4989c5')
    r.fixed('488b8718000000 4989c6 488b8720000000 4989c7 4d89f0')
    v.capacity = r.imm('4981f8', 4)
    r.fixed('41b800000000 410f94c0')
    v.seed = r.imm('4983ff')
    r.fixed('41bf00000000 410f94c7 4c89c0 4c21f8 4989c7 4d85ff')
    r.jump('0f85', 0x2df)
    r.exit(8)
    require(r.pc == 0xea, 'prefix entry')
    v.threshold = r.imm('4981fc', 4)
    r.jump('0f82', 0x200)
    r.fixed('4d89e2')
    v.bias = r.imm('4983ea')
    r.fixed('4d39d7')
    r.jump('0f83', 0x200)
    r.fixed('4c89ef')
    v.private = [r.imm(lea, 4) for lea in ('4c8d8424', '4c8d8c24', '488db424')]
    r.fixed('4831c9 4831c0')
    require(r.pc == 0x128, 'zero loop')
    r.fixed('498904c8 498904c9 488904ce')
    v.zero = r.imm('4883c1'), r.imm('4881f9', 4)
    r.jump('0f82', 0x128)
    r.fixed('90' * 27)
    require(r.pc == 0x160, 'four-way loop')
    v.lanes = r.updates(True)
    v.step = r.imm('4983c7')
    r.fixed('4d39d7')
    r.jump('0f82', 0x160)
    r.fixed('4831c9')
    require(r.pc == 0x1c7, 'merge loop')
    r.fixed('498b04c8 498b14c9 4801d0 488b14ce 4801d0 4885c0')
    r.jump('0f84', 0x1ef)
    r.fixed('498b54cd00 4801d0 498944cd00')
    require(r.pc == 0x1ef, 'skip zero')
    v.merge = r.imm('4883c1'), r.imm('4881f9', 4)
    r.jump('0f82', 0x1c7)
    require(r.pc == 0x200, 'ordinary unroll')
    r.fixed('4d89e2')
    v.minimum = r.imm('4983fa')
    r.jump('0f82', 0x286)
    v.old_bias = r.imm('4983ea')
    r.fixed('4d39d7')
    r.jump('0f83', 0x286)
    require(r.pc == 0x21a, 'ordinary body')
    v.ordinary = r.updates(False)
    v.old_step = r.imm('4983c7')
    r.fixed('4d39d7')
    r.jump('0f82', 0x21a)
    require(r.pc == 0x286, 'tail entry')
    r.fixed('4d39e7')
    r.jump('0f83', 0x2a7)
    require(r.pc == 0x28f, 'scalar loop')
    r.fixed('4e0fb6043b')
    v.scalar = [(0, 0, r.imm('4b8344c500'))]
    v.tail = r.imm('4983c7')
    r.fixed('4d39e7')
    r.jump('0f82', 0x28f)
    require(r.pc == 0x2a7, 'normal return')
    r.exit(0)
    require(r.pc == 0x2df, 'initial index')
    r.fixed('41bf00000000')
    r.jump('e9', 0xea)
    require(r.pc == len(raw), 'unexpected trailing bytes')
    return v
