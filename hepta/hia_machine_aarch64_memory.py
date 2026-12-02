"""Byte memory encodings for the separate direct AArch64 owned-memory profile.

The retained scalar encoder remains unchanged. No assembler is invoked here.
"""
from .hia_machine_aarch64 import Code as ScalarCode, AArch64EncodingError, _register


class Code(ScalarCode):
    def byte(self, load, rt, rn, offset=0):
        """Unsigned immediate LDRB/STRB; byte offsets need no alignment."""
        if type(load) is not bool or type(offset) is not int or not 0 <= offset < 4096:
            raise AArch64EncodingError("invalid A64 byte memory access")
        self.word((0x39400000 if load else 0x39000000) | (offset << 10)
                  | (_register(rn) << 5) | _register(rt))
