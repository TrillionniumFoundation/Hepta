"""Explicit direct x86-64 bitpattern leaf, not a typed HIA Core profile."""
from __future__ import annotations
from hepta.hia_machine_elf import write_elf_object

PROFILE = "hepta.hia.experimental.x86_64.binary64-add-finite-rne.v1"
EXPORT = "binary64_add_bits_v1"


def emit_text() -> bytes:
    text = bytearray()
    refusals = []
    def instruction(encoded):
        text.extend(bytes.fromhex(encoded))
    # Both exponent fields must differ from 0x7ff, before any FP operation.
    for move in ("48 89 f8", "48 89 f0"):  # MOV rax,rdi / rax,rsi
        instruction(move)
        instruction("48 c1 e8 34")  # SHR rax,52
        instruction("25 ff 07 00 00")  # AND eax,0x7ff
        instruction("3d ff 07 00 00")  # CMP eax,0x7ff
        instruction("0f 84")          # JE rel32 (exact refusal owner)
        refusals.append(len(text))
        text.extend(b"\0"*4)
    instruction("48 83 ec 10")         # SUB rsp,16; private owned frame
    instruction("0f ae 1c 24")          # STMXCSR [rsp+0]
    instruction("c7 44 24 04 80 1f 00 00") # MOV dword [rsp+4],0x1f80
    instruction("0f ae 54 24 04")       # LDMXCSR [rsp+4]: RNE, all masks, no DAZ/FTZ
    instruction("66 48 0f 6e c7")       # MOVQ xmm0,rdi
    instruction("66 48 0f 6e ce")       # MOVQ xmm1,rsi
    instruction("f2 0f 58 c1")          # ADDSD xmm0,xmm1
    instruction("66 48 0f 7e c2")       # MOVQ rdx,xmm0 (bitpattern result)
    instruction("0f ae 14 24")          # LDMXCSR [rsp+0]: exact incoming environment
    instruction("48 83 c4 10")         # ADD rsp,16
    instruction("31 c0")                # XOR eax,eax: status 0
    instruction("c3")                   # RET
    refuse = len(text)
    instruction("b8 01 00 00 00")       # MOV eax,1: nonfinite input
    instruction("31 d2")                # XOR edx,edx: no result bits
    instruction("c3")
    for patch in refusals:
        text[patch:patch+4] = (refuse-(patch+4)).to_bytes(4,"little",signed=True)
    return bytes(text)


def emit_object() -> bytes:
    text=emit_text()
    return write_elf_object(text,[{"name":EXPORT,"offset":0,"size":len(text),"global":True}],[],text_alignment=16)
