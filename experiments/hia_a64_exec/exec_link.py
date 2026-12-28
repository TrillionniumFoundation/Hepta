"""Build a HIA linker for the original scalar object and four original service ABIs."""
import ast
from types import SimpleNamespace
from struct import pack_into
from cli_seed import need
import cli
from cli import bind,cold,layout,compose
from observer import STATE,CONDITIONS
from service_cases import ROLES

BSS = 0x3400000
META = 8160
RESULT = 0xc00010
SPACE = 0x1600010

ENTRY = r'''
def link(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<9 or length(s)>1048576 or length(o)!=1048576 or length(w)!=1048576:
        return INVALID
    profile = byte(s,0)
    pos = 0
    cap = 0
    scratch = 0
    n = 0
    if profile==0:
        n = object_size(s,w)
        pos = 73
    else:
        n = service_size(s,w)
        pos = 8193
        PROFILES
        else:
            return INVALID
    if n==0 or n>786432 or pos+n>length(s) or n & 3 != 0:
        return INVALID
    used = 8192+n
    total = (used+65535)&0xffffffffffff0000
    fill_range(o,0,total,0)
    fill_range(w,858112,187000,0)
    store_word(w,858112,240)
    runtime(o,w)
    if load_word(w,858120)!=0 or load_word(w,858112)>8160 or relocate(o,w)!=1:
        return INVALID
    headers(o,used,total)
    store_word(o,160,54525952)
    store_word(o,8160,profile)
    store_word(o,8168,cap)
    store_word(o,8176,scratch)
    i = 0
    while i+8<=n:
        store_word(o,8192+i,load_word(s,pos+i))
        i = i+8
    while i<n:
        store(o,8192+i,byte(s,pos+i))
        i = i+1
    return total

def service_size(s:readbuf,w:mutbuf) -> u64:
    if length(s)<65537:
        return 0
    used = load_word(s,97)
    if used<=8192 or used>794624 or used&3!=0:
        return 0
    total = (used+65535)&0xffffffffffff0000
    if length(s)!=total+1:
        return 0
    fill_range(w,0,240,0)
    headers(w,used,total)
    i = 0
    while i<240:
        if load_word(w,i)!=load_word(s,i+1):
            return 0
        i = i+8
    i = used
    while i<total:
        if byte(s,i+1)!=0:
            return 0
        i = i+1
    return used-8192

def object_size(s:readbuf,w:mutbuf) -> u64:
    if length(s)<721 or length(s)>4105 or load_word(s,1)!=length(s)-9:
        return 0
    table = load_word(s,49)
    if table!=length(s)-457 or table&7!=0:
        return 0
    code = load_word(s,table+105)
    name = load_word(s,table+297)
    if code<4 or code>2464 or code&3!=0 or name<19 or name>69:
        return 0
    strings = 64+((code+7)&0xfffffffffffffff8)+96
    if ((strings+name+67)&0xfffffffffffffff8)!=table:
        return 0
    p = 9+strings+4
    if load_word(s,p)!=0x74726f705f616968 or load_word(s,p+8)&0xffffffffff!=0x5f656c6261:
        return 0
    i = 13
    while i<name-5:
        c = byte(s,p+i)
        if c!=95 and (c<97 or c>122) and (c<48 or c>57):
            return 0
        i = i+1
    if rebuild(s,w,code,name)!=length(s)-9:
        return 0
    i = 0
    while i<length(s)-9:
        if byte(s,i+9)!=byte(w,i):
            return 0
        i = i+1
    return code
'''


def rebuild():
    # Derive the full expected metadata from the HIA object author,
    # using the scalar symbol's length and the actual text.
    raw = compose.MAIN[compose.MAIN.index("def single_entry"):]
    rewrite = compose.rewrite
    raw = rewrite(raw,"def single_entry(code:mutbuf, buf:mutbuf, at:u64, size:u64) -> u64:",
                  "def rebuild(s:readbuf, buf:mutbuf, size:u64, name:u64) -> u64:\n    at = 0")
    raw = rewrite(raw,"strings + 7","strings + name")
    raw = rewrite(raw,"move_bytes(code, buf, 0, at + 64, size)","""i = 0
    while i<size:
        store(buf,64+i,byte(s,73+i))
        i = i+1""")
    raw = rewrite(raw,"store_word(buf, at + strings, 0x306600782400)","""store_word(buf,strings,0x782400)
    i = 4
    while i+1<name:
        store(buf,strings+i,byte(s,9+strings+i))
        i = i+1""")
    return rewrite(raw,"strings, 7, 0, 1, 0)","strings, name, 0, 1, 0)")


def runtime(sparse=False):
    code = cli.program(sparse)
    point = code.index(("blr",9,0,0))
    code[point:point+1] = [("jump","dispatch",0,0),("label","checked_result",0,0)]

    def op(k,d=0,a=0,b=0):
        code.append((k,d,a,b))

    def jump(label,condition=None):
        if condition:
            op("skip",CONDITIONS[condition]^1)
        op("jump",label)

    def word(reg,n):
        op("movz",reg,0,n&65535)
        op("movk",reg,1,n>>16)

    def state():
        word(12,STATE+512)

    def marker(checking):
        word(14,0xbd58647a)
        for i in (2,4):
            op("sub_i",13,i,8)
            op("add",15,i,i+1)
            for addr in (13,15):
                if checking:
                    op("ldr",11,addr)
                    op("cmp",11,14)
                    jump("canary","ne")
                else:
                    op("str",14,addr)

    def view():
        word(10,0x400000+META)
        word(2,RESULT)
        op("ldr",3,10,8)
        word(4,SPACE)
        op("ldr",5,10,16)

    op("label","dispatch")
    state()
    for i in range(6):
        op("str",i,12,i*8)
    word(11,1048576)
    op("cmp",5,11)
    jump("invalid_call","ne")
    word(10,0x400000+META)
    op("ldr",11,10)
    op("cmp_i",11,0)
    jump("scalar_batch","eq")
    view()
    marker(False)
    op("blr",9)
    state()
    op("str",0,12,48)
    view()
    marker(True)
    op("ldr",0,12,48)
    op("cmp",0,3)
    jump("length_ok","ls")
    word(11,0xfffffff0)
    op("cmp",0,11)
    jump("invalid_call","lo")
    jump("checked_result")
    op("label","length_ok")
    op("ldr",11,12,24)
    op("cmp",0,11)
    jump("invalid_call","hi")
    op("add_i",0,2,0)
    op("ldr",1,12,16)
    op("ldr",2,12,48)
    op("call","copy")
    state()
    op("ldr",0,12,48)
    jump("checked_result")

    op("label","scalar_batch")
    op("cmp_i",1,0)
    jump("invalid_call","eq")
    word(11,0)
    op("str",11,12,48)
    op("label","scalar_again")
    op("ldr",10,12,0)
    op("ldr",11,12,8)
    op("cmp_i",11,48)
    jump("invalid_call","lo")
    op("sub_i",11,11,48)
    op("str",11,12,8)
    op("add_i",11,10,48)
    op("str",11,12,0)
    for i in range(6):
        op("ldr",i,10,i*8)
    word(9,0x402000)
    op("blr",9)
    state()
    op("ldr",10,12,48)
    op("ldr",11,12,24)
    op("add_i",13,10,8)
    op("cmp",13,11)
    jump("invalid_call","hi")
    op("ldr",11,12,16)
    op("add",11,11,10)
    op("str",0,11)
    op("str",13,12,48)
    op("ldr",11,12,8)
    op("cmp_i",11,0)
    jump("scalar_again","ne")
    op("add_i",0,13,0)
    jump("checked_result")
    op("label","invalid_call")
    word(0,0xffffffff)
    jump("checked_result")
    return code


def source():
    selected = []
    for i,(cap,scratch) in enumerate(ROLES.values(),1):
        selected.append(("if" if i==1 else "elif")+f" profile=={i}:\n            cap = {cap}\n            scratch = {scratch}")
    body = ENTRY.replace("PROFILES","\n        ".join(selected))
    spec = SimpleNamespace(program=runtime)
    parts = bind(cold.runtime,records=bind(cold.records,observer=spec))()
    helper = [n for n in compose.compiler_input() if n.name in ("put32","emit","mark","fix","relocate")]
    nodes = [*ast.parse(body).body,ast.parse(cold.START).body[1],*ast.parse(rebuild()).body,*helper,
             *ast.parse(cold.ASSEMBLE).body,*parts]
    text = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return cold.author.source(text=text,module="native64_exec_link")


def expected(profile,text):
    spec = SimpleNamespace(program=runtime,START=240,TEXT=META)
    entry = bind(layout.entry,observer=spec)
    elf = bytearray(bind(layout.expected,entry=entry)(text)[0])
    cap,work = list(ROLES.values())[profile-1] if profile else (0,0)
    need(RESULT+cap+8<SPACE and SPACE+work+8<STATE+BSS,"separate service buffers")
    pack_into("<Q",elf,160,BSS)
    pack_into("<3Q",elf,META,profile,cap,work)
    return bytes(elf)
