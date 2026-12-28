"""SSE2 integer-lane instructions for the ordinary direct x86-64 backend.

This small encoder emits instruction bytes directly. It does not select
functions or scan kernels. The original scalar Code methods remain frozen.
The selected byte owner uses appended HIA packet commands for every SIMD byte.
Public operands and scheduling remain hosted, as for its original scalar ABI.
"""
from .hia_machine_x64 import Code, MachineEncodingError


def _xmm(value):
    if type(value) is not int or not 0 <= value < 16:
        raise MachineEncodingError('SSE2 register must be an integer in 0..15')
    return value


def supported_code(code):
    if type(code) is Code:
        return True
    from .hia_machine_encoding_native import selected_simd_encoding
    return selected_simd_encoding(code) is not None


class SSE2:
    """A checked SIMD instruction surface over one ordinary Code buffer."""
    def __init__(self, code):
        if not supported_code(code):
            raise MachineEncodingError('SSE2 producer requires the ordinary byte owner or its selected HIA encoder')
        self.code = code
        self.native = None if type(code) is Code else code.encoding

    def _rr(self, opcode, reg, rm, *, wide=False):
        if self.native is not None:
            commands = {(0x6e, True): 0, (0x7e, True): 1, (0x6f, False): 2,
                        (0x6c, False): 3, (0xd4, False): 4, (0xfb, False): 5,
                        (0xdb, False): 6, (0xeb, False): 7, (0xef, False): 8,
                        (0x76, False): 9}
            self.code.emit(self.native.encode('simd_rr', r=reg, m=rm,
                                             auxiliary=commands[opcode, wide]))
        else:
            self._hosted_rr(opcode, reg, rm, wide=wide)

    def _hosted_rr(self, opcode, reg, rm, *, wide=False):
        # All admitted SSE2 instructions here have the mandatory 66 prefix.
        # REX follows that prefix; its bits address either bank of 16 registers.
        rex = 0x40 | (8 if wide else 0) | ((reg >> 3) << 2) | (rm >> 3)
        prefix = b'\x66' + (bytes([rex]) if rex != 0x40 else b'')
        self.code.emit(prefix + b'\x0f' + bytes([opcode, 0xc0 | ((reg & 7) << 3) | (rm & 7)]))

    def from_gpr(self, destination, source):
        self._rr(0x6e, _xmm(destination), self.code._reg(source), wide=True)

    def to_gpr(self, destination, source):
        self._rr(0x7e, _xmm(source), self.code._reg(destination), wide=True)

    def move(self, destination, source):
        self._rr(0x6f, _xmm(destination), _xmm(source))

    def pack_low(self, destination, source):
        self._rr(0x6c, _xmm(destination), _xmm(source))

    def binary(self, operation, destination, source):
        opcodes = {'add': 0xd4, 'sub': 0xfb, 'and': 0xdb, 'or': 0xeb, 'xor': 0xef}
        if type(operation) is not str or operation not in opcodes:
            raise MachineEncodingError('unreviewed SSE2 integer operation')
        self._rr(opcodes[operation], _xmm(destination), _xmm(source))

    def ones(self, destination):
        register = _xmm(destination)
        self._rr(0x76, register, register)

    def shift(self, operation, destination, count):
        if type(operation) is not str or operation not in ('shl', 'shr'):
            raise MachineEncodingError('unreviewed SSE2 lane shift')
        if type(count) is not int or not 0 <= count < 64:
            raise MachineEncodingError('SSE2 lane shift count must be 0..63')
        self._shift(6 if operation == 'shl' else 2, _xmm(destination), count)

    def high_to_low(self, destination):
        self._shift(3, _xmm(destination), 8)

    def _shift(self, group, register, count):
        if self.native is not None:
            self.code.emit(self.native.encode('simd_shift', r=register, value=count,
                                             auxiliary={6: 0, 2: 1, 3: 2}[group]))
        else:
            self._hosted_shift(group, register, count)

    def _hosted_shift(self, group, register, count):
        prefix = b'\x66' + (b'\x41' if register >= 8 else b'')
        self.code.emit(prefix + b'\x0f\x73' + bytes([0xc0 | (group << 3) | (register & 7), count]))
