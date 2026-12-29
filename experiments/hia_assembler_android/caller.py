"""Author a new HIA packer from the existing A64 cold emitter and branch resolver."""
import ast
from struct import pack

FRONT = 120864
CORE = 582352
CAP = 1 << 20
TEXT = 0x402000
SOURCE, EXPANDED, OUTPUT, FRONT_WORK, CORE_WORK = 0x500000, 0x610000, 0x710000, 0x810000, 0x820000

PACKER = """
def package(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) != 1048576 or length(w) != 1048576:
        return NO_SPACE
    if length(s) != IN_BYTES or load_word(s, 0) != FRONT_BYTES or load_word(s, 8) != CORE_BYTES:
        return INVALID
    fill_range(o, 0, TOTAL, 0)
    fill_range(w, 858112, 187000, 0)
    store_word(w, 858112, 240)
    runtime(o, w)
    if load_word(w, 858120) != 0 or load_word(w, 858112) > 8192 or relocate(o, w) != 1:
        return INVALID
    headers(o, USED, TOTAL)
    i = 0
    while i < CODE_BYTES:
        store_word(o, 8192 + i, load_word(s, 16 + i))
        i = i + 8
    return TOTAL
"""


def program():
    rows = []

    def op(key, d=0, a=0, b=0):
        rows.append((key, d, a, b))

    def imm(d, value):
        value %= 1 << 64
        op("movz", d, 0, value & 65535)
        for i in range(1, 4):
            half = (value >> (16 * i)) & 65535
            if half:
                op("movk", d, i, half)

    def jump(name, condition):
        op("skip", condition ^ 1)
        op("jump", name)

    def syscall(number):
        imm(8, number)
        op("svc")

    def invoke(address, src, length, dest, workspace, size):
        imm(0, src)
        op("add_i", 1, length, 0)
        imm(2, dest)
        imm(3, CAP)
        imm(4, workspace)
        imm(5, size)
        imm(9, address)
        op("blr", 9)
        # A nonempty compiler result must fit the exact supplied output.
        op("cmp_i", 0, 0)
        jump("invalid", 0)
        imm(10, CAP)
        op("cmp", 0, 10)
        jump("invalid", 8)

    # Linux AArch64 entry with no libc or interpreter. Preserve x18.
    op("ldr", 9, 31, 0)
    op("cmp_i", 9, 1)
    jump("usage", 1)
    imm(19, 0)
    imm(20, CAP + 1)
    imm(21, 8)
    op("label", "read")
    imm(0, 0)
    imm(1, SOURCE)
    op("add", 1, 1, 19)
    op("sub", 2, 20, 19)
    syscall(63)
    op("cmp_i", 0, 0)
    jump("received", 0)
    jump("read_positive", 12)
    imm(9, -4)
    op("cmp", 0, 9)
    jump("io", 1)
    op("cmp_i", 21, 0)
    jump("io", 0)
    op("sub_i", 21, 21, 1)
    op("jump", "read")
    op("label", "read_positive")
    op("add", 19, 19, 0)
    op("cmp", 19, 20)
    jump("oversize", 2)
    op("jump", "read")
    op("label", "received")
    op("cmp_i", 19, 0)
    jump("invalid", 0)
    invoke(TEXT, SOURCE, 19, EXPANDED, FRONT_WORK, 128)
    op("add_i", 19, 0, 0)
    invoke(TEXT + FRONT, EXPANDED, 19, OUTPUT, CORE_WORK, CAP)
    op("add_i", 19, 0, 0)
    imm(20, OUTPUT)
    imm(21, 8)
    op("label", "write")
    imm(0, 1)
    op("add_i", 1, 20, 0)
    op("add_i", 2, 19, 0)
    syscall(64)
    op("cmp_i", 0, 0)
    jump("written", 12)
    imm(9, -4)
    op("cmp", 0, 9)
    jump("io", 1)
    op("cmp_i", 21, 0)
    jump("io", 0)
    op("sub_i", 21, 21, 1)
    op("jump", "write")
    op("label", "written")
    op("cmp", 0, 19)
    jump("io", 8)
    op("add", 20, 20, 0)
    op("sub", 19, 19, 0)
    op("cmp_i", 19, 0)
    jump("write", 1)
    for label, code in (("success", 0), ("usage", 64), ("invalid", 2), ("oversize", 3), ("io", 4)):
        op("label", label)
        imm(0, code)
        syscall(93)
        op("brk")
    return rows


def assembly(cold):
    """Use the original HIA encoder and relocation helpers with new startup records."""
    statements = program()
    labels = [d for op, d, _, _ in statements if op == "label"]
    cold.need(len(labels) == len(set(labels)), "duplicate label")
    rows = []
    for op, d, a, b in statements:
        if op in ("label", "jump", "call"):
            d = labels.index(d)
        else:
            cold.need(d != 18, "reserved x18")
        cold.need(all(type(x) is int and 0 <= x < 65536 for x in (d, a, b)), "record field")
        rows.append((cold.TAGS.index(op) << 48) | (d << 32) | (a << 16) | b)
    functions, calls = [], []
    for i in range(0, len(rows), 48):
        name = "startup" + str(i // 48)
        calls.append("    " + name + "(o, w)")
        functions.append("def " + name + "(o:mutbuf, w:mutbuf) -> u64:")
        functions.extend(f"    ins(o, w, {r})" for r in rows[i:i + 48])
        functions.append("    return 0")
    runtime = "\n".join(["def runtime(o:mutbuf, w:mutbuf) -> u64:", *calls, "    return 0", *functions])
    code = FRONT + CORE
    used = 8192 + code
    source = PACKER
    for key, value in {"FRONT_BYTES": FRONT, "CORE_BYTES": CORE, "IN_BYTES": 16 + code,
                       "CODE_BYTES": code, "USED": used, "TOTAL": (used + 65535) & -65536}.items():
        source = source.replace(key, str(value))
    helpers = [n for n in cold.compose.compiler_input() if n.name in ("emit", "put32", "mark", "fix", "relocate")]
    nodes = [ast.parse(source).body[0], ast.parse(cold.START).body[1], *helpers,
             *ast.parse(cold.ASSEMBLE).body, *ast.parse(runtime).body]
    body = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return cold.author.source(text=body, module="arm64_assembler_packer")


def oracle(layout, front, core):
    """Independent checked operand encoding and ELF comparison. Never used as product."""
    layout.need(len(front) == FRONT and len(core) == CORE, "pinned text lengths")
    rows = program()
    labels = {}
    pc = 240
    for key, d, _, _ in rows:
        if key == "label":
            labels[d] = pc
        else:
            pc += 4
    layout.need(pc <= 8192, "startup overlaps text")
    buf = bytearray()
    for key, d, a, b in rows:
        if key != "label":
            buf.extend(pack("<I", layout.statement(key, d, a, b, 240 + len(buf), labels)))
    original, _ = layout.expected(front + core)
    return original[:240] + bytes(buf).ljust(8192 - 240, b"\0") + original[8192:]
