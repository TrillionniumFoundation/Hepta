"""The phone assembles the startup prefix with HIA. The host recomputes every byte for comparison."""
import ast
from struct import pack_into, pack
from types import FunctionType, SimpleNamespace
import run_cold as r
import controller as c
from run_cold import cold, layout, need, pin

RW = 0x1000000
ARENA = 0x2000000
SIZE = ARENA+c.MEM-RW
BASE = cold.observer.BASE
TEXT = cold.observer.TEXT
GENERATOR = r'''
def prefix(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != 1048576 or length(o) != 1048576 or length(s) != 16:
        return INVALID
    if load_word(s, 0) != USED or load_word(s, 8) != TOTAL:
        return INVALID
    fill_range(o, 0, 8192, 0)
    fill_range(w, 858112, 187000, 0)
    store_word(w, 858112, 240)
    runtime(o, w)
    if load_word(w, 858120) != 0 or load_word(w, 858112) > 8192 or relocate(o, w) != 1:
        return INVALID
    headers(o, load_word(s, 0), load_word(s, 8))
    return 8192
'''


def specialized(fn, **kw):
    return FunctionType(fn.__code__, dict(fn.__globals__, **kw), argdefs=fn.__defaults__)


def observer_rows(addresses):
    prior = cold.observer
    offsets = {k:getattr(prior, k)+RW-prior.STATE for k in ("ORIG", "INPUT", "OUTPUT", "WORK", "MAPPING", "STATE")}
    rows = specialized(prior.program, **offsets)()
    # One request batch per process. A second frame must never reuse the arena.
    pos = rows.index(("cmp_i", 9, 128, 0))
    rows[pos] = ("cmp_i", 9, 1, 0)
    pos = rows.index(("blr", 9, 0, 0))
    rows[pos:pos+1] = [("jump", "service", 0, 0), ("label", "service_done", 0, 0)]

    def op(tag, d=0, a=0, b=0):
        rows.append((tag, d, a, b))

    def imm(reg, n):
        need(0 <= n < 2**32, "addressable region")
        op("movz", reg, 0, n & 65535)
        op("movk", reg, 1, n >> 16)

    def branch(condition, label):
        op("skip", prior.CONDITIONS[condition]^1)
        op("jump", label)

    op("label", "service")
    imm(11, RW+512)
    for i in range(4):
        op("str", i, 11, i*8)
    op("label", "controller")
    imm(11, RW+512)
    for i in range(4):
        op("ldr", i, 11, i*8)
    imm(4, ARENA)
    imm(5, c.MEM)
    imm(9, addresses[0])
    op("blr", 9)
    op("cmp_i", 0, 1)
    branch("ne", "service_done")
    imm(11, RW+512)
    op("ldr", 11, 11, 16)
    op("ldr", 10, 11, 0)
    for i in c.ROLES:
        op("cmp_i", 10, i)
        branch("eq", "role"+str(i))
    op("jump", "frame")
    for i in c.ROLES:
        op("label", "role"+str(i))
        imm(9, addresses[i])
        op("jump", "args")
    op("label", "args")
    for i in range(6):
        op("ldr", i, 11, 16+i*8)
    # Each view lies wholly in the arena. All nonempty views are disjoint.
    imm(12, c.MEM)
    imm(14, ARENA)
    for i in (0, 2, 4):
        op("cmp", i+1, 12)
        branch("hi", "frame")
        op("sub", 13, 12, i+1)
        op("cmp", i, 13)
        branch("hi", "frame")
        op("add", i, 14, i)
        for j in range(0, i, 2):
            label = "clear"+str(i)+str(j)
            for a, b in ((i, j), (j, i)):
                op("cmp_i", a+1, 0)
                branch("eq", label)
                op("add", 13, a, a+1)
                op("cmp", 13, b)
                branch("ls", label)
            op("jump", "frame")
            op("label", label)
    op("blr", 9)
    imm(11, RW+512)
    op("ldr", 11, 11, 16)
    op("str", 0, 11, 8)
    op("jump", "controller")
    return rows


def product(bodies):
    need(list(bodies) == [0, *c.ROLES], "closed call table")
    addresses = {}
    used = TEXT
    for key, blob in bodies.items():
        need(0 < len(blob) <= 786432 and len(blob) % 4 == 0, "compiled body")
        addresses[key] = BASE+used
        used += len(blob)
    total = (used+65535) & -65536
    need(total+BASE <= RW, "separate RX and RW")
    rows = observer_rows(addresses)
    observer = SimpleNamespace(program=lambda sparse:rows, START=cold.observer.START, TEXT=TEXT)
    records = specialized(cold.records, observer=observer)
    runtime = specialized(cold.runtime, records=records)()
    selected = {"put32", "emit", "mark", "fix", "relocate"}
    support = [n for n in cold.compose.compiler_input() if n.name in selected]
    entry = GENERATOR.replace("USED", str(used)).replace("TOTAL", str(total))
    header = cold.START.replace("0x500000)", str(RW)+")").replace("0x540000)", str(SIZE)+")")
    nodes = [*ast.parse(entry).body, ast.parse(header).body[1], *support, *ast.parse(cold.ASSEMBLE).body, *runtime]
    source = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    raw = cold.author.source(text=source, module="memory_service_link")
    # Independently serialize the expected header with struct and checked
    # instructions. This output is retained on the host only for comparison.
    startup = specialized(layout.entry, observer=observer)()
    prefix = bytearray(TEXT)
    ident = b"\x7fELF\x02\x01\x01"+bytes(9)
    pack_into("<16sHHIQQQIHHHHHH", prefix, 0, ident, 2, 183, 1, BASE+240, 64, 0, 0, 64, 56, 3, 0, 0, 0)
    pack_into("<II6Q", prefix, 64, 1, 5, 0, BASE, BASE, used, used, 65536)
    pack_into("<II6Q", prefix, 120, 1, 6, total, RW, RW, 0, SIZE, 65536)
    pack_into("<II6Q", prefix, 176, 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    prefix[240:240+len(startup)] = startup
    image = bytes(prefix)+b"".join(bodies.values())+bytes(total-used)
    need(len(image) == total, "service extent")
    return raw, pack("<2Q", used, total), image, addresses
