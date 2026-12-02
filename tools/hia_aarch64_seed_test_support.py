"""Development-only Linux AArch64 leaf observer; no target compilation here.

The ELF envelope calls an already emitted six-word leaf ABI, records its return,
the callee-saved registers and the stack pointer, then writes the complete guarded
buffers. Only Linux read/write/exit mechanics belong to the observer. This helper
is not a production linker, install image or target runtime qualification.
"""
import struct

GUARD = bytes.fromhex("91d34a687e39b2c50183d7f4689caab4")
BASE = 0x400000
DATA = 0x800000
HEADER_BYTES = 128
REGISTERS = tuple(0x13579BDF24680000 + i for i in range(19, 30))


class Instructions:
    def __init__(self):
        self.words = []
        self.labels = {}
        self.branches = []

    def emit(self, word):
        assert type(word) is int and 0 <= word <= 0xFFFFFFFF
        self.words.append(word)

    def immediate(self, register, value):
        self.emit(0xD2800000 | ((value & 0xFFFF) << 5) | register)
        for half in range(1, 4):
            self.emit(0xF2800000 | (half << 21) |
                      (((value >> (half * 16)) & 0xFFFF) << 5) | register)

    def label(self, name):
        assert name not in self.labels
        self.labels[name] = len(self.words) * 4

    def branch(self, opcode, label, bits, shift=0):
        self.branches.append((len(self.words), label, bits, shift))
        self.emit(opcode)

    def finish(self):
        for index, label, bits, shift in self.branches:
            delta = self.labels[label] - index * 4
            assert delta % 4 == 0 and -(1 << (bits - 1)) <= delta // 4 < (1 << (bits - 1))
            self.words[index] |= ((delta // 4) & ((1 << bits) - 1)) << shift
        return struct.pack("<" + "I" * len(self.words), *self.words)


def observation_elf(flat, source, output, workspace):
    """Build a non-WX, static ET_EXEC envelope around the actual emitted flat."""
    if not flat or len(flat) % 4 or len(flat) > 1 << 20:
        raise ValueError("bounded four-byte AArch64 flat required")
    values = (source, output, workspace)
    if any(type(raw) is not bytes or len(raw) > 1 << 20 for raw in values):
        raise ValueError("bounded byte buffers required")
    payload = bytearray(HEADER_BYTES)
    pointers = []
    for raw in values:
        payload += GUARD
        pointers.append(DATA + len(payload))
        payload += raw + GUARD
    code = Instructions()
    for register, value in zip(range(19, 30), REGISTERS):
        code.immediate(register, value)
    code.immediate(16, DATA)
    code.emit(0x910003EF)  # add x15, sp, #0
    code.emit(0xF9000000 | (1 << 10) | (16 << 5) | 15)
    for index, (pointer, raw) in enumerate(zip(pointers, values)):
        code.immediate(index * 2, pointer)
        code.immediate(index * 2 + 1, len(raw))
    code.branch(0x94000000, "leaf", 26)
    code.immediate(16, DATA)
    code.emit(0xF9000000 | (16 << 5))  # return value, x0
    code.emit(0x910003EF)
    code.emit(0xF9000000 | (2 << 10) | (16 << 5) | 15)
    for index, register in enumerate(range(19, 30)):
        code.emit(0xF9000000 | ((3 + index) << 10) | (16 << 5) | register)
    code.immediate(1, DATA)
    code.immediate(2, len(payload))
    code.immediate(8, 64)  # Linux write
    code.label("write")
    code.immediate(0, 1)
    code.emit(0xD4000001)  # svc #0
    code.emit(0xF100001F)  # cmp x0, #0
    code.branch(0x5400000D, "failed", 19, 5)  # b.le
    code.emit(0xCB000042)  # sub x2, x2, x0
    code.emit(0x8B000021)  # add x1, x1, x0
    code.branch(0xB5000002, "write", 19, 5)  # cbnz x2
    code.immediate(0, 0)
    code.immediate(8, 93)  # Linux exit
    code.emit(0xD4000001)
    code.label("failed")
    code.immediate(0, 70)
    code.immediate(8, 93)
    code.emit(0xD4000001)
    code.label("leaf")
    body = code.finish() + flat
    entry = 64 + 3 * 56
    text_size = entry + len(body)
    data_offset = (text_size + 4095) & ~4095
    ident = b"\x7fELF\x02\x01\x01" + bytes(9)
    header = ident + struct.pack("<HHIQQQIHHHHHH", 2, 183, 1, BASE + entry,
                                 64, 0, 0, 64, 56, 3, 0, 0, 0)
    header += struct.pack("<IIQQQQQQ", 1, 5, 0, BASE, BASE, text_size, text_size, 4096)
    header += struct.pack("<IIQQQQQQ", 1, 6, data_offset, DATA, DATA,
                          len(payload), len(payload), 4096)
    header += struct.pack("<IIQQQQQQ", 0x6474E551, 6, 0, 0, 0, 0, 0, 16)
    return header + body + bytes(data_offset - text_size) + payload


def observation(raw, source, output, workspace):
    expected_size = HEADER_BYTES + sum(len(item) + 2 * len(GUARD)
                                       for item in (source, output, workspace))
    if len(raw) != expected_size:
        raise AssertionError(("incomplete observation", len(raw), expected_size))
    words = struct.unpack_from("<14Q", raw)
    if words[1] != words[2] or words[1] & 15 or words[3:] != REGISTERS:
        raise AssertionError(("AAPCS64 state changed", words))
    pos, buffers = HEADER_BYTES, []
    for original in (source, output, workspace):
        if raw[pos:pos + 16] != GUARD or raw[pos + 16 + len(original):pos + 32 + len(original)] != GUARD:
            raise AssertionError("buffer guard changed")
        buffers.append(raw[pos + 16:pos + 16 + len(original)])
        pos += 32 + len(original)
    if buffers[0] != source:
        raise AssertionError("read-only source changed")
    return words[0], *buffers
