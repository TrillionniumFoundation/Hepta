"""Build a HIA application linker with a bounded initial-state and readback interface."""
from pathlib import Path
from struct import pack_into
from types import SimpleNamespace
import ast
from cli_seed import need
from cli import bind,cold,compose,layout
from observer import STATE,CONDITIONS
import cli
import exec_link

M = 1<<20
BSS = 440*M
OUT = 12*M+16
WORK = 48*M+16
MAX_OUT = 32*M
MAX_WORK = 384*M
ELF_TAG = 82


def runtime(sparse=False):
    # Frame: payload bytes, output capacity, workspace capacity, patch
    # count, projection count (u64), payload, patches and projections.
    # A range is three u64 fields (region, offset, byte length).
    # Patches are immediately followed by the bytes to place.
    code = cli.program(sparse)
    point = code.index(("blr",9,0,0))
    code[point:point+1] = [("jump","prepare",0,0),("label","back",0,0)]

    def op(name,d=0,a=0,b=0):
        code.append((name,d,a,b))

    def jump(target,cc=None):
        if cc is not None:
            op("skip",CONDITIONS[cc]^1)
        op("jump",target)

    def imm(d,n):
        op("movz",d,0,n&65535)
        op("movk",d,1,n>>16)

    def state():
        imm(12,STATE+512)

    def check(reg,maximum):
        imm(13,maximum)
        op("cmp",reg,13)
        jump("invalid","hi")

    def advance(needed):
        # x10 = current position, x11 = one past end, x17 = records left.
        op("sub",13,11,10)
        if needed:
            op("cmp_i",13,needed)
        else:
            op("cmp",13,2)
        jump("invalid","lo")

    def views():
        imm(2,OUT)
        op("ldr",3,12,48)
        imm(4,WORK)
        op("ldr",5,12,56)

    def guards(verify):
        imm(14,0x79febd54)
        for r in (2,4):
            op("sub_i",13,r,8)
            op("add",15,r,r+1)
            for addr in (13,15):
                if verify:
                    op("ldr",16,addr)
                    op("cmp",16,14)
                    jump("canary","ne")
                else:
                    op("str",14,addr)

    def move(a,b):
        op("add_i",a,b,0)

    def region(key):
        op("cmp_i",17,0)
        jump(key+"_done","eq")
        advance(24)
        op("ldr",14,10)
        op("ldr",15,10,8)
        op("ldr",2,10,16)
        op("add_i",10,10,24)
        op("cmp_i",14,1)
        jump("invalid","hi")
        jump(key+"_work","eq")
        imm(1,OUT)
        op("ldr",16,12,48)
        jump(key+"_check")
        op("label",key+"_work")
        imm(1,WORK)
        op("ldr",16,12,56)
        op("label",key+"_check")
        op("cmp",15,16)
        jump("invalid","hi")
        op("sub",16,16,15)
        op("cmp",2,16)
        jump("invalid","hi")
        op("add",1,1,15)
        op("sub_i",17,17,1)

    op("label","prepare")
    state()
    for i in range(6):
        op("str",i,12,i*8)
    op("cmp_i",1,40)
    jump("invalid","lo")
    imm(13,M)
    for i in (3,5):
        op("cmp",i,13)
        jump("invalid","ne")
    op("add",11,0,1)
    op("str",11,12,64)
    for off,cap in ((8,MAX_OUT),(16,MAX_WORK)):
        op("ldr",14,0,off)
        check(14,cap)
        op("str",14,12,40+off)
    op("ldr",17,0,24)
    check(17,4096)
    op("ldr",14,0,32)
    check(14,4096)
    op("str",14,12,72)
    op("add_i",10,0,40)
    op("ldr",2,0)
    advance(0)
    op("add",10,10,2)
    op("label","patch")
    region("patch")
    advance(0)
    move(0,10)
    op("add",10,10,2)
    op("call","copy")
    jump("patch")
    op("label","patch_done")
    op("str",10,12,80)
    views()
    guards(False)
    op("ldr",0,12,0)
    op("ldr",1,0)
    op("add_i",0,0,40)
    imm(9,0x402000)
    op("blr",9)
    state()
    op("str",0,12,88)
    views()
    guards(True)
    op("ldr",10,12,80)
    op("ldr",11,12,64)
    op("ldr",17,12,72)
    op("ldr",13,12,16)
    op("ldr",14,12,88)
    op("str",14,13)
    imm(14,8)
    op("str",14,12,96)
    op("label","collect")
    region("collect")
    op("ldr",14,12,96)
    op("add",15,14,2)
    check(15,M)
    op("str",15,12,96)
    move(0,1)
    op("ldr",1,12,16)
    op("add",1,1,14)
    op("call","copy")
    jump("collect")
    op("label","collect_done")
    op("cmp",10,11)
    jump("invalid","ne")
    op("ldr",0,12,96)
    jump("back")
    op("label","invalid")
    imm(0,0xffffffff)
    jump("back")
    return code


def source():
    original = exec_link.ENTRY
    start = original[:original.index("    profile = byte")]
    end = original[original.index("    if n==0"):original.index("def object_size")]
    body = start+"""    if byte(s,0)!=82:
        return INVALID
    pos = 8193
    n = service_size(s,w)
"""+end
    body = body[:body.index("    store_word(o,160")]+f"    store_word(o,160,{BSS})\n"+body[body.index("    i = 0\n    while i+8<=n:"):]
    spec = SimpleNamespace(program=runtime)
    parts = bind(cold.runtime,records=bind(cold.records,observer=spec))()
    helpers = [n for n in compose.compiler_input() if n.name in ("put32","emit","mark","fix","relocate")]
    nodes = [*ast.parse(body).body,ast.parse(cold.START).body[1],*helpers,*ast.parse(cold.ASSEMBLE).body,*parts]
    text = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return cold.author.source(text=text,module="native64_role_link")


def expected(text):
    spec = SimpleNamespace(program=runtime,START=240,TEXT=8160)
    elf = bytearray(bind(layout.expected,entry=bind(layout.entry,observer=spec))(text)[0])
    need(OUT+MAX_OUT+8<WORK and WORK+MAX_WORK+8<STATE+BSS,"separate guarded ranges")
    pack_into("<Q",elf,160,BSS)
    return bytes(elf)
