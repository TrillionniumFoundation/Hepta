"""Independent closed A64 byte decoder for scalar text validation.

No producer, encoder, assembler, linker, loader or solver is imported here.
Unknown forms fail closed. See HIA_ARM64_TEXT_VALIDATION.md for assumptions.
"""
from __future__ import annotations
from dataclasses import dataclass
import struct

MAX_TEXT_BYTES = 4096
_DATA = frozenset({0, 1, 2, 3, 4, 5, 9, 10, 16})


class Arm64TextRejected(ValueError):
    """The supplied bytes/Core do not establish this limited model claim."""


def _need(value, message):
    if not value:
        raise Arm64TextRejected(message)


@dataclass(frozen=True)
class Instruction:
    offset: int
    word: int
    kind: str
    operands: tuple[int, ...] = ()


def _destination(number):
    # X31 is XZR in the data classes below. Discarded writes are not admitted.
    _need(number in _DATA, "unreviewed integer destination")
    return number


def _source(number):
    _need(number in _DATA or number == 31, "unreviewed integer source")
    return number


def decode_text(data):
    """Decode every immutable little-endian word without executing it."""
    _need(type(data) is bytes and 0 < len(data) <= MAX_TEXT_BYTES
          and len(data) % 4 == 0, "bounded complete immutable A64 text required")
    decoded = []
    for offset in range(0, len(data), 4):
        word = struct.unpack_from("<I", data, offset)[0]
        rd, rn, rm = word & 31, (word >> 5) & 31, (word >> 16) & 31
        fixed = {
            0xA9BF7BFD: "save_fp_lr",    # STP X29,X30,[SP,#-16]!
            0x910003FD: "set_fp",        # ADD X29,SP,#0
            0x910003BF: "restore_sp",    # ADD SP,X29,#0
            0xA8C17BFD: "restore_fp_lr", # LDP X29,X30,[SP],#16
            0xD65F03C0: "return_lr",     # RET X30
        }
        if word in fixed:
            row = Instruction(offset, word, fixed[word])
        elif word & 0xFFC00000 == 0xD1000000:
            # SUB immediate, sf=1,S=0,shift=0; R31 denotes SP in this class.
            amount = (word >> 10) & 4095
            if rn == rd == 31:
                _need(16 <= amount <= 560 and amount % 16 == 0,
                      "bounded aligned private frame required")
                row = Instruction(offset, word, "allocate", (amount,))
            else:
                _need(rn == 29 and rd == 16 and 8 <= amount <= 560
                      and amount % 8 == 0, "only FP-relative private-slot address")
                row = Instruction(offset, word, "address", (amount,))
        elif word & 0xFFE0FFE0 == 0xAA0003E0:
            # ORR Xd,XZR,Xm,LSL #0; neither operand denotes SP.
            row = Instruction(offset, word, "move", (_destination(rd), _source(rm)))
        elif word & 0xFF800000 in {0xD2800000, 0xF2800000}:
            kind = "movz" if word & 0xFF800000 == 0xD2800000 else "movk"
            row = Instruction(offset, word, kind,
                              (_destination(rd), (word >> 5) & 65535,
                               16 * ((word >> 21) & 3)))
        elif word & 0xFFC00000 == 0xD3400000:
            # UBFM, sf=1,N=1; only its LSR and LSL aliases are modeled.
            immr, imms = (word >> 16) & 63, (word >> 10) & 63
            if imms == 63:
                kind, amount = "lsr", immr
            else:
                _need(immr == imms + 1, "unreviewed UBFM form")
                kind, amount = "lsl", 64 - immr
            row = Instruction(offset, word, kind,
                              (_destination(rd), _source(rn), amount))
        elif word & 0xFFE0FC00 in {
                0xAB000000, 0xEB000000, 0x9B007C00, 0xCA000000}:
            # ADDS/SUBS LSL #0, MUL=MADD with Ra=XZR, EOR LSL #0,N=0.
            # There is no accepted flags consumer.
            kind = {0xAB000000: "add", 0xEB000000: "sub",
                    0x9B007C00: "mul", 0xCA000000: "xor"}[word & 0xFFE0FC00]
            row = Instruction(offset, word, kind,
                              (_destination(rd), _source(rn), _source(rm)))
        elif word & 0xFFC00000 in {0xF9400000, 0xF9000000}:
            # 64-bit unsigned-offset load/store, offset=0, no writeback.
            _need(rn == 16 and ((word >> 10) & 4095) == 0,
                  "only a checked private-slot address can be dereferenced")
            kind = "load" if word & 0xFFC00000 == 0xF9400000 else "store"
            row = Instruction(offset, word, kind, (_destination(rd),))
        else:
            raise Arm64TextRejected(f"unreviewed A64 encoding at byte {offset}")
        decoded.append(row)
    return tuple(decoded)
