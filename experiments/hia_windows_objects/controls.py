# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent checked .seh_* templates and a bounded abstract stack model."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model_win import (encoded_frame, need, u32, digest, ENTRY, PROBE, FINISH, words,
                       inspect_pe, reverse)
from verify_win import checked, shell


def oracle(pages, returns):
    head = ".text\n.globl hia\n.seh_proc hia\nhia:\n" + """
    stp x29,x30,[sp,#-16]!
    .seh_save_fplr_x 16
    mov x29,sp
    .seh_set_fp
"""
    one = """
    sub sp,sp,#1,lsl#12
    .seh_stackalloc 4096
    str xzr,[sp]
    .seh_nop
"""
    tail = """
    .seh_startepilogue
    mov sp,x29
    .seh_set_fp
    ldp x29,x30,[sp],#16
    .seh_save_fplr_x 16
    .seh_endepilogue
    ret
"""
    asm = head + one*pages + ".seh_endprologue\n    nop\n" + tail*returns + ".seh_endproc\n"
    reference = shell(["clang-21", "--target=aarch64-pc-windows-msvc", "-x", "assembler",
                       "-c", "-o", "-", "-"], asm.encode())
    sections = {}
    for i in range(5):
        p = 20+40*i
        begin, length = u32(reference, p+20), u32(reference, p+16)
        sections[reference[p:p+8].rstrip(b"\0")] = reference[begin:begin+length]
    prefix = ENTRY+PROBE*pages+words(0xd503201f)
    text = prefix+FINISH*returns
    need(sections[b".text"] == text, "reference instructions")
    scopes = [len(prefix)+i*12 for i in range(returns)]
    expected = encoded_frame(len(text), pages, scopes)
    need(sections[b".xdata"] == expected, ("reference unwind", pages, returns))
    return expected


def recover(data, pages):
    # A complete or interrupted prologue, and every epilogue cut. One unwind
    # operation covers one instruction, including the stack probe NOP.
    first = u32(data, 0)
    width = first >> 27
    total = (first >> 22) & 31
    base = 4
    if width == 0:
        base = 8
        total = u32(data, 4) & 65535
        width = u32(data, 4) >> 16
    code = data[base+4*total:base+4*total+width*4]
    operations = []
    p = 0
    while code[p] != 0xe4:
        step = 2 if code[p] == 0xc1 else 1
        operations.append(int.from_bytes(code[p:p+step], "big"))
        p += step
    need(len(operations) == 2+2*pages, "prologue length")
    # Abstract parent SP = 0. The saved parent FP and LR are opaque values.
    starts = [(0, 113, 227), (-16, 113, 227), (-16, -16, 227)]
    for k in range(1, pages+1):
        starts += [(-16-4096*k, -16, 227)]*2

    def inverse(state, ops):
        sp, fp, lr = state
        for op in ops:
            if op == 0xc100:
                sp += 4096
            elif op == 0xe1:
                sp = fp
            elif op == 0x81:
                need(sp == -16, "reload location")
                sp, fp, lr = sp+16, 113, 227
            else:
                need(op == 0xe3, "unwind NOP")
        need((sp, fp, lr) == (0, 113, 227), "parent state")

    for i, state in enumerate(starts):
        inverse(state, operations[len(operations)-i:])
    for j in range(total):
        idx = u32(data, base+4*j) >> 22
        need(code[idx:idx+3] == b"\xe1\x81\xe4", "epilogue starts at FP reset")
        for i, state in enumerate(((-16-4096*pages, -16, 441), (-16, -16, 441), (0, 113, 227))):
            inverse(state, [0xe1, 0x81][i:])
    return len(starts)+3*total


def identity_controls(samples):
    # A changed synthetic reference is only inspected as data, never linked or run.
    raw = checked(samples/"math.obj", "acf16e31035e56229a008a9992e850406546ed75806f44ef90955c247fc92b0b")
    pe = checked(samples/"case.dll", "d276b47b40e2a87c8587f194e9dc83d5b23b953c409e6005708f9dce1256bf4d")
    short = checked(samples/"case.obj", "77dd6f8526c5413c66cf64775fc1dc87a3433f8821b12d1ad144095607b70840")
    ref = reverse(raw, False)
    inspect_pe(pe, short, [("f0", False, 0)])
    for key, offset in (("stack increment", 148), ("probe", 152), ("ret", 188),
                        ("set_fp", u32(raw, 80)+11), ("scope", u32(raw, 80)+4)):
        changed = bytearray(raw)
        changed[offset] ^= 1
        try:
            equal = reverse(changed, False) == ref
        except ValueError:
            equal = False
        need(not equal, key)
    for key, offset in (("linked instructions", 152), ("unwind", u32(short, 80)),
                        ("descriptor", u32(short, 120))):
        changed = bytearray(short)
        changed[offset] ^= 1
        try:
            inspect_pe(pe, changed, [("f0", False, 0)])
        except ValueError:
            continue
        raise ValueError(key)
    return 8


def main(samples):
    cuts, sections = 0, []
    for pages in range(1, 17):
        for returns in (0, 2, 31, 32, 65):
            data = oracle(pages, returns)
            sections.append(data)
            cuts += recover(data, pages)
    print(json.dumps(dict(clang_templates=len(sections), abstract_cuts=cuts,
                          xdata=digest(b"".join(sections)), controls=identity_controls(samples)),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
