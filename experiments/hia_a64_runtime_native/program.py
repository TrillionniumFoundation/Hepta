"""Relocatable observer using the cold compiler's register-level statement vocabulary."""

from hashlib import sha256
import sys


def need(ok, why):
    if not ok:
        raise ValueError(why)


def import_profile(root):
    base = root / "experiments"
    for path, expected in (
        ("hia_a64_cold/cold.py", "01e7b18cf1caeaa581b00a8b10fb7a8775419a39a60fe43208953f4ad719d758"),
        ("hia_a64_cold/observer.py", "a978d41742954303d82b327bf9cee8b49a3866b858362ca08e23b5c34c87de43"),
        ("hia_a64_self/author.py", "c87bb61c552615b968aa9bdf181ec220c373f24f7ccc0e9458cab9e85c745788"),
    ):
        need(sha256((base / path).read_bytes()).hexdigest() == expected, path)
    sys.path[:0] = [str(base / name) for name in
                    ("hia_v9_arm64", "hia_a64_self", "hia_a64_cold", "hia_a64_native")] + [str(root)]
    # Several older experiments export a top-level module called qualify.
    import qualify
    import cold
    return cold


# ELF symbol indices. The linker supplies the two HIA text boundary symbols.
PATH, MAIN, CONTEXT, ABORT, MEMSET, LEAF, TARGET, BEGIN, END = range(1, 10)
BSS_SIZE = 0x530000


def address(reg, symbol, addend=0):
    need(0 <= reg < 31 and 0 <= addend < BSS_SIZE, "address field")
    return [("page", reg, symbol, addend), ("low", reg, symbol, addend)]


def invoke():
    # Match the 184-byte observe_leaf context. Its pointer lives in the
    # first word of BSS. x19 points to private state one page above it.
    ctx = 512
    rows = address(9, TARGET)
    for i, reg in enumerate((9, 21, 24, 22, 25, 23, 26)):
        rows.append(("str", reg, 19, ctx + 8*i))
    rows += [("add_i", 0, 19, ctx), ("external", 0, LEAF, 0),
             ("ldr", 0, 19, ctx+56), ("str", 0, 19, 64)]

    def check(left, right, failure):
        rows.extend([("cmp", left, right, 0), ("skip", 0, 0, 0), ("jump", failure, 0, 0)])

    for off in (64, 168):
        rows += [("ldr", 9, 19, ctx+off), ("ldr", 10, 19, ctx+off+8)]
        check(9, 10, "stack")
        if off == 64:
            rows += [("movz", 11, 0, 15), ("and", 10, 10, 11), ("movz", 9, 0, 0)]
            check(9, 10, "stack")
    rows += [("movz", 10, 0, 19), ("movk", 10, 1, 0x2468),
             ("movk", 10, 2, 0x9bdf), ("movk", 10, 3, 0x1357)]
    for reg in range(19, 30):
        rows.append(("ldr", 9, 19, ctx+80+8*(reg-19)))
        check(9, 10, "register")
        rows.append(("add_i", 10, 10, 1))
    return rows


def statements(profile):
    obs = profile.observer
    held = obs.program()
    need(len(held) == 721 and held[145] == ("str", 0, 19, 56)
         and held[237] == ("call", "clock", 0, 0)
         and held[456] == ("label", "readback", 0, 0)
         and held[518] == ("label", "line", 0, 0), "observer source drift")
    # Replace the fixed indirect call and inlined sentinel checks, put the
    # maps pathname in rodata, and relocate both ends of the HIA text.
    # The native ABI tests the full-readback scratch length *after* the
    # three observation words have been sent. The cold ABI checks earlier.
    need(held[82] == ("jump", "frame", 0, 0) and held[324] == ("jump", "partial", 0, 0),
         "full readback checks")
    late = [("cmp_i", 26, 8, 0), ("skip", 0, 0, 0), ("jump", "full_error", 0, 0)]
    code = (held[:78] + held[84:146] + invoke() + held[237:325] + late + held[325:458]
            + held[468:472] + address(1, PATH) + held[473:512] + address(25, BEGIN)
            + address(26, END) + held[518:])
    code += [("label", "full_error", 0, 0), ("movz", 0, 0, 75), ("jump", "finish", 0, 0)]
    # memset keeps x0 as the return value and writes the low byte of x1.
    code += [("label", "memset", 0, 0), ("add_i", 9, 0, 0), ("label", "set_loop", 0, 0),
             ("cmp_i", 2, 0, 0), ("skip", 1, 0, 0), ("jump", "return", 0, 0),
             ("strb", 1, 9, 0), ("add_i", 9, 9, 1), ("sub_i", 2, 2, 1),
             ("jump", "set_loop", 0, 0)]
    addresses = {obs.STATE, obs.MAPPING, obs.MAPPING + 131072, obs.ORIG}
    for base in (obs.INPUT, obs.OUTPUT, obs.WORK):
        addresses.update((base, base + 1, base + obs.MAX + 64))
    rows, seen = [], set()
    i = 0
    while i < len(code):
        op, reg, a, b = code[i]
        if op == "movz" and i + 1 < len(code) and code[i+1][:3] == ("movk", reg, 1):
            value = b + (code[i+1][3] << 16)
            if value in addresses:
                rows.extend(address(reg, CONTEXT, 4096 + value - obs.STATE))
                seen.add(value)
                i += 2
                continue
        rows.append(code[i])
        i += 1
    need(seen == addresses, "private memory address coverage")
    return rows
