"""Generate a separate wider HIA compiler with a private 3 MiB scratch ABI."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import runpy
import sys


MIB = 1 << 20
SOURCE = "42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71"
STOCK = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
# Function records grow in place at 4096. The old block range is unused.
# No other first MiB table moves. Sizes include each full final record.
TABLES = (
    (45056, "blocks", 3072*320),
    (536576, "values", 4096*16),
    (570368, "fixups", 24000*24),
    (858368, "edges", 192*192),
    (874752, "marks", 192*8),
    (875776, "capabilities", 4096*24),
    (924928, "block_flags", 3072),
    (928528, "origins", 4096),
    (930576, "block_origins", 3072*16),
    (955152, "names", 4096*24),
    (1022128, "literals", 4096*8),
    (1038512, "literal_flags", 4096),
)


def require(value, reason):
    if not value:
        raise ValueError(reason)


def replace(text, a, b, count=1):
    require(text.count(a) == count, "author context changed " + a)
    return text.replace(a, b)


def entry(text, pack):
    # Keep the input and output limits at 1 MiB. The CLI maps another
    # 3 MiB for the compiler's borrowed scratch starting at offset 2 MiB.
    a = "31 ff be 00 00 30 00 ba"
    b = ("4c 89 e7 4c 89 ee 49 8d 94 24 00 00 10 00 b9 00 00 10 00"
         " 4d 8d 84 24 00 00 20 00 41 b9 00 00 10 00 e8")
    text = replace(text, pack(a), pack(a.replace("30", "50")))
    return replace(text, pack(b), pack(b.replace("10 00 e8", "30 00 e8")))


def layout():
    offset = MIB
    records = {}
    for old, name, size in TABLES:
        require(offset % 8 == 0 and offset + size <= 3*MIB, "table bounds " + name)
        records[old] = offset
        offset += size
    require(records[874752] == records[858368]+192**2 and 4096+192*320 <= 569344, "graph or functions")
    return records


def widen(text):
    text = replace(text, "if n < 1048576:", "if n < 3145728:")
    text = replace(text, "f >= 128:", "f >= 192:", 2)
    for before, after in (("x >= 128:", "x >= 192:"), ("while target < 128:", "while target < 192:"),
                          ("* 128 + x,", "* 192 + x,"), ("* 128 + target)", "* 192 + target)"),
                          ("4294967295) >> 21", "4294967295) >> 20")):
        text = replace(text, before, after)
    numbers = {**layout(), 17408: 192*(192+8), 1536: 3072, 49152: 4096*24, 32768: 4096*16,
               2048: 4096, 2047: 4095, 8192: 16384, 12000: 24000}
    found = set()

    def move(match):
        value = int(match[0])
        found.add(value)
        return str(numbers.get(value, value))

    result = re.sub(r"\b[0-9]+\b", move, text)
    require(numbers.keys() <= found, "incomplete table substitution")
    return result


def bounded(text):
    # This command accepts an explicit four-byte calling-convention tag
    # in addition to the original protocol. Unframed programs keep every
    # original cycle check, including the tail-call-only self edge.
    text = replace(text, "    put(w, 432, 1)\n    while phase < 3:", """    put(w, 1032, 0)
    if length(s) >= 4:
        if byte(s, 0) == 72 and byte(s, 1) == 66 and byte(s, 2) == 82 and byte(s, 3) == 49:
            put(w, 1032, 1)
    put(w, 432, 1)
    while phase < 3:""")
    text = replace(text, "        store(w, 48, phase)\n        next_token(s, w)", """        store(w, 48, phase)
        if get(w, 1032) == 1:
            state_put32(w, 0, 4)
        next_token(s, w)""")
    text = replace(text, "        read_exports(s, w)\n", """        read_exports(s, w)
        if get(w, 1032) == 1:
            if get(w, 640) != 0 or byte(w, 232) == 2:
                return 4294967295
""")
    text = replace(text, "    function_start(o, w)\n", """    if get(w, 1032) == 1:
        require_effects(w, 8)
    function_start(o, w)
""")
    text = replace(text, "if x == byte(w, 72):", "if x == byte(w, 72) and get(w, 1032) == 0:", 2)
    # The first scan of all rows and all target bounds remains mandatory.
    # Only the final acyclicity decision differs for the metered ABI.
    text = replace(text, "    while f < n:\n        if get(w, 2710016 + f * 8) == 0:\n            return fail(w, 56)",
                   """    while f < n:
        if get(w, 2710016 + f * 8) == 0 and get(w, 1032) == 0:
            return fail(w, 56)""")
    # RDX holds the remaining stack allowance, in bytes. The wrapper
    # reserves 80 bytes for its entry and 16 for a rejected callee.
    text = replace(text, """    emit(o, w, 232)
    relocation(o, w, 1, 0)""", """    if get(w, 1032) == 1:
        emit(o, w, 186)
        emit4(o, w, 4194208)
    emit(o, w, 232)
    relocation(o, w, 1, 0)""")
    text = replace(text, "    remain = frame(w)\n", """    remain = frame(w)
    if get(w, 1032) == 1:
        # sub edx, frame+16 ; jae success ; ud2
        emit_bytes(o, w, 0xea81, 2)
        emit4(o, w, remain + 16)
        emit_bytes(o, w, 0x0b0f0273, 4)
""")
    # [rbp-8] is the result pointer. SSA slot zero starts at [rbp-32]
    # and ends at [rbp-17]. The 8 bytes in between are private.
    text = replace(text, "    mem(o, w, 137, 6, 5, 18446744073709551608)\n", """    mem(o, w, 137, 6, 5, 18446744073709551608)
    if get(w, 1032) == 1:
        mem(o, w, 137, 2, 5, 0 - 16)
""")
    return replace(text, """                    emit(o, w, 232)
                    relocation(o, w, 1, x)""", """                    if get(w, 1032) == 1:
                        mem(o, w, 139, 2, 5, 0 - 16)
                    emit(o, w, 232)
                    relocation(o, w, 1, x)""")


def generate(root):
    sys.path.insert(0, str(root))
    from tools import generate_hia_selfhost as author
    from tools.hia_selfhost_cli import _bytes
    backend = runpy.run_path(str(root / "experiments/hia_partition_next/backend.py"))
    original = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    text = author.source_program()
    require(sha256(original).hexdigest() == STOCK and sha256(text.encode()).hexdigest() == SOURCE
            and backend["emit"](author, text) == original, "original compiler regeneration")
    shim = entry(text, _bytes)
    for key, code in (("shim", shim), ("wide", widen(shim)), ("bounded", bounded(widen(shim)))):
        assembly = backend["emit"](author, code)
        require(assembly.startswith(backend["HEADER"]) and len(assembly)+5 <= MIB, "profile " + key)
        yield key, assembly.replace(b" selfhost\n", b" selfhost_exec\n", 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    for name, data in generate(args.root.resolve(strict=True)):
        (args.output / (name+".hepta")).write_bytes(data)
        print(name, len(data), sha256(data).hexdigest())
