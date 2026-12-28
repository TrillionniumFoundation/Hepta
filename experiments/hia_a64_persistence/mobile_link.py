"""A HIA layout pass computes call targets from on-device fragment descriptors and checks all digests."""
import ast
from struct import pack, pack_into
from types import SimpleNamespace
import router
import service_layout as reference
from service_layout import BASE, RW, TEXT, ARENA, cold, layout, specialized, pin, need

SIZE = ARENA+router.MEM-RW
COUNT = 1+len(router.ROLES)
ORDER = [0, *router.ROLES]
MARK = 0x33000000
LINK = r'''
def assemble(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != EXTENT or length(w) != 1048576 or length(o) != 1048576:
        return INVALID
    used = 8192
    i = 0
    while i < ITEMS:
        at = ITEMS*32+i*40
        n = load_word(s, at)
        if n == 0 or n > 786432 or (n & 3) != 0:
            return INVALID
        j = 0
        while j < 32:
            if load_word(s, i*32+j) != load_word(s, at+8+j):
                return INVALID
            j = j+8
        store_word(w, i*8, 4194304+used)
        used = used+n
        i = i+1
    total = (used+65535) & 0xffffffffffff0000
    if total > 12582912:
        return INVALID
    fill_range(o, 0, 8192, 0)
    fill_range(w, 858112, 187000, 0)
    store_word(w, 858112, 240)
    runtime(o, w)
    if load_word(w, 858120) != 0 or load_word(w, 858112) > 8192 or relocate(o, w) != 1:
        return INVALID
    headers(o, used, total)
    store_word(o, 8192, used)
    store_word(o, 8200, total-used)
    store_word(o, 8208, total)
    return 8216
'''


def rows(addresses):
    code = specialized(reference.observer_rows, c=router)(addresses)
    start = code.index(("label","controller",0,0))
    site = code.index(("cmp_i",0,1,0),start)
    code[site:site] = [("cmp_i",0,2,0),("skip",1,0,0),("jump","syscall",0,0)]

    def op(tag,d=0,a=0,b=0):
        code.append((tag,d,a,b))

    def imm(reg,n):
        op("movz",reg,0,n & 65535)
        op("movk",reg,1,n >> 16)

    op("label","syscall")
    imm(11,RW+512)
    op("ldr",11,11,16)
    for i in range(6):
        op("ldr",i,11,16+8*i)
    op("ldr",8,11,88)
    imm(12,router.STATE-65537)
    imm(14,ARENA)
    groups = []
    for n, pointers in router.SYSCALLS.items():
        if pointers not in groups:
            groups.append(pointers)
        op("cmp_i",8,n)
        op("skip",1)
        op("jump","buffers"+str(groups.index(pointers)))
    op("jump","frame")
    for i, pointers in enumerate(groups):
        op("label","buffers"+str(i))
        for reg in pointers:
            op("cmp",reg,12)
            op("skip",9)
            op("jump","frame")
            op("add",reg,14,reg)
        op("jump","issue")
    op("label","issue")
    op("svc")
    imm(11,RW+512)
    op("ldr",11,11,16)
    op("str",0,11,8)
    op("jump","controller")
    return code


def runtime():
    # Hand the HIA assembler the logical register operations. Replace
    # each target's movz/movk pair with loads of its computed address.
    template = rows({k:MARK+i for i,k in enumerate(ORDER)})
    observer = SimpleNamespace(program=lambda sparse:template)
    records = specialized(cold.records, observer=observer)
    nodes = specialized(cold.runtime, records=records)()
    values = records()
    exprs = [node for block in nodes[1:] for node in block.body if isinstance(node,ast.Expr)]
    need(len(exprs) == len(values), "all startup operations")
    for i in range(COUNT):
        idx = template.index(("movk",9,1,MARK >> 16),
                             next(j+1 for j in range(len(template)-1)
                                  if template[j:j+2] == [("movz",9,0,i),("movk",9,1,MARK >> 16)]))
        for j, shift in ((idx-1,0),(idx,16)):
            base = values[j] & ~65535
            operand = f"{base} | ((load_word(w, {i*8}) >> {shift}) & 65535)"
            exprs[j].value.args[2] = ast.parse(operand, mode="eval").body
    return nodes


def source():
    entry = LINK.replace("EXTENT",str(COUNT*72)).replace("ITEMS",str(COUNT))
    header = cold.START.replace("0x500000)", str(RW)+")").replace("0x540000)", str(SIZE)+")")
    support = [n for n in cold.compose.compiler_input() if n.name in ("put32","emit","mark","fix","relocate")]
    nodes = [*ast.parse(entry).body, ast.parse(header).body[1], *support, *ast.parse(cold.ASSEMBLE).body, *runtime()]
    text = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return cold.author.source(text=text, module="a64_archive_link")


def expected(bodies):
    need(list(bodies) == ORDER, "original role order")
    addresses = {}
    used = TEXT
    for key, body in bodies.items():
        need(0 < len(body) <= 786432 and len(body)%4 == 0, "executable extent")
        addresses[key] = BASE+used
        used += len(body)
    total = (used+65535) & -65536
    need(BASE+total <= RW, "executable boundary")
    observer = SimpleNamespace(program=lambda sparse:rows(addresses), START=240, TEXT=TEXT)
    startup = specialized(layout.entry, observer=observer)()
    prefix = bytearray(TEXT)
    ident = b"\x7fELF\x02\x01\x01"+bytes(9)
    pack_into("<16sHHIQQQIHHHHHH", prefix, 0, ident,2,183,1,BASE+240,64,0,0,64,56,3,0,0,0)
    pack_into("<II6Q",prefix,64,1,5,0,BASE,BASE,used,used,65536)
    pack_into("<II6Q",prefix,120,1,6,total,RW,RW,0,SIZE,65536)
    pack_into("<II6Q",prefix,176,0x6474e551,6,0,0,0,0,0,16)
    prefix[240:240+len(startup)] = startup
    return bytes(prefix)+pack("<3Q",used,total-used,total), bytes(prefix)+b"".join(bodies.values())+bytes(total-used)


def descriptors(bodies):
    pins = [bytes.fromhex(pin(blob)) for blob in bodies.values()]
    return b"".join(pins), b"".join(pack("<Q",len(blob))+digest for blob,digest in zip(bodies.values(),pins))
