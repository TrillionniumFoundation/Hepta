# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent A64 assembly oracle for the large internal-call and ownership profile."""


def once(text,old,new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old,new)


def upgraded(text):
    text = once(text,"reg = 0\n        for name in names:", """registers = iter([*range(10),13,14,15,16])
        for name in names:""")
    text = once(text, """            if signature:
                truncate(reg, kind)
            for offset in ([0, 8] if kind in DOUBLE else [0]):
                need(reg < 10, "register profile")
                stack("str" if dst else "ldr", reg, pos + offset)
                reg += 1""", """            for offset in ([0, 8] if kind in DOUBLE else [0]):
                reg = next(registers)
                if signature and not offset:
                    truncate(reg,kind)
                stack("str" if dst else "ldr", reg, pos + offset)""")
    text = once(text,'"movz x8, #4096"','"movz x8, #64, lsl #16"')
    text = once(text, """            for _ in range(4):
                op("sub sp, sp, #1, lsl #12", "str x30, [sp]")
            op("add x10, sp, #16", "add x11, sp, #4, lsl #12", "bl .+16",
               "ldr x30, [sp]", "add sp, sp, #4, lsl #12", "ret")""", """            op("movz x12, #1024")
            op("sub sp, sp, #1, lsl #12", "str x30, [sp]", "subs x12, x12, #1", "b.ne .-12")
            op("add x10, sp, #16", "add x11, sp, #1024, lsl #12", "bl .+16",
               "ldr x30, [sp]", "add sp, sp, #1024, lsl #12", "ret")""")
    return text
