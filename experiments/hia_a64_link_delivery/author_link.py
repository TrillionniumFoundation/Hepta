"""A closed scalar linker for the exact eleven local ET_REL objects and one HIA caller."""
from pathlib import Path
from struct import pack,unpack_from
import sys

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent/"hia_a64_tool_delivery"
sys.path[:0]=[str(HERE),str(TOOLS)]
import tool_flow as old
from tool_flow import cold,need,pin,canonical
from author_tools import render,prior

ENTRY="""
def batch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 48 or length(s) > 12288 or length(o) < 2048:
        return 4294967295
    at = 0
    pos = 0
    while pos+48 <= length(s):
        value = scalar(get(s,pos),get(s,pos+8),get(s,pos+16),get(s,pos+24),get(s,pos+32),get(s,pos+40))
        put(o,at,value)
        at = at+8
        pos = pos+48
    if pos != length(s):
        return 4294967295
    return at

def get(s:readbuf, at:u64) -> u64:
    i = 0
    value = 0
    while i < 8:
        value = value | (byte(s,at+i) << (8*i))
        i = i+1
    return value

def put(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o,at+i,(value >> (8*i)) & 255)
        i = i+1
    return 0

def scalar(a:u64, b:u64, c:u64, d:u64, e:u64, f:u64) -> u64:
    v = a+b+c+d+e+f
    v = v*31+a
    v = v*31+b
    v = v*31+c
    v = v*31+d
    v = v*31+e
    v = v*31+f
    return v
"""


def template():
    import cli
    source=render(ENTRY)
    image,text=cli.product(source)
    at=image.index(text)
    need(image.count(text)==1 and len(image)==65536,"one complete caller")
    sites=[]
    for p in range(0,len(text),4):
        value=unpack_from("<I",text,p)[0]
        if value>>26==37:
            dest=p+((value & 0x3ffffff) - (0x4000000 if value & 0x2000000 else 0))*4
            sites.append((p,dest))
    return source,image,text,at,sites



SLOT=4648
START=8192
SIZE=5124-SLOT
CALLER="04b0ba18e265e90d79f1d5f72c930b802e1e10b1a90638828ee4f9759e99596c"

# The final function has one direct call site, no incoming references to its
# interior, and 476 bytes of space. Accepted object texts have no relocations.
LINK="""
def link(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 65536 or length(w) < 8192 or length(s) < 66049 or length(s) > 69633:
        return 4294967295
    k = byte(s,0)
    if k < 97 or k > 107:
        return 4294967295
    copy(s,1,o,0,65536)
    if widen(hash_sha256(o,w,65536)) != 32:
        return 4294967295
    caller(o,0)
    if valid(o,w,0) == False:
        return 4294967295
    start = 65537
    n = length(s)-start
    copy(s,start,o,0,n)
    if widen(hash_sha256(o,w,n)) != 32:
        return 4294967295
    objects(o,0)
    if valid(o,w,(k-97)*64) == False:
        return 4294967295
    if get(s,start) != 282584257676671 or get(s,start+16) != 4306960385:
        return 4294967295
    sh = get(s,start+40)
    if sh < 64 or sh > n or sh+448 != n:
        return 4294967295
    section = start+sh+64
    if get(s,section) >> 32 != 1 or get(s,section+8) != 6 or get(s,section+96) != 0:
        return 4294967295
    pos = get(s,section+24)
    size = get(s,section+32)
    if pos != 64 or size == 0 or size > 452 or (size & 3) != 0 or pos+size > sh:
        return 4294967295
    copy(s,1,o,0,65536)
    reg = 6
    while reg > 0:
        reg = reg-1
        word(o,12840+(5-reg)*4,4181721088 | (reg << 11) | reg)
    copy(s,start+pos,o,12864,size)
    while size < 452:
        store(o,12864+size,0)
        size = size+1
    return 65536

def valid(o:mutbuf, w:mutbuf, at:u64) -> bool:
    hexdigest(o,1024,w)
    i = 0
    while i < 64:
        if byte(o,at+i) != byte(o,1024+i):
            return False
        i = i+1
    return True
"""


def linker(ordered):
    from tools.generate_hia_worker_request import hash_program
    need(len(ordered)==11,"complete approved set")
    helpers=prior.author.old.POLICY
    code=LINK+ENTRY[ENTRY.index("def get("):ENTRY.index("def put(")]
    code+=helpers[helpers.index("def widen("):helpers.index("def profile(")]
    for name,values in (("caller",CALLER),("objects","".join(pin(obj) for obj in ordered))):
        code+=f"\ndef {name}(o:mutbuf, at:u64) -> u64:\n"
        for i in range(0,len(values),8):
            raw=values[i:i+8].encode()
            code+=f"    word(o,at+{i},{int.from_bytes(raw,'little')})\n"
        code+=f"    return at+{len(values)}\n"
    return render(code+"\n"+hash_program())


def linked(image,code,blob,name):
    from plan import scalar_q
    import cli
    sh=unpack_from("<Q",blob,40)[0]
    offset,n=unpack_from("<2Q",blob,sh+64+24)
    need(offset==64 and sh+448==len(blob) and n<=SIZE-24 and n%4==0 and
         unpack_from("<Q",blob,sh+128+32)==(0,),"complete relocation-free text")
    program=scalar_q.elf_function(blob,name,n)
    need(program==blob[offset:offset+n],"public function body")
    # The HIA internal call passes the address of six 16-byte argument
    # cells in x0. Load the low 64 bits of each in reverse order so x0
    # remains the base until the final load. Fall through to the ELF body.
    need(unpack_from("<I",code,2540)==(0x910003e0,) and all(
        unpack_from("<I",code,4660+16*r)==(0xf9400009+(r<<11),) for r in range(6)),
        "HIA six-cell argument convention")
    bridge=pack("<6I",*(0xf9400000 | ((16*r//8)<<10) | r for r in reversed(range(6))))
    text=code[:SLOT]+bridge+program+bytes(SIZE-24-n)
    result=cli.standalone(text)
    need(result[:START+SLOT]==image[:START+SLOT] and result[START+len(text):]==image[START+len(text):]
         and len(result)==len(image),"fixed calling sequence and extent")
    return result,text,program


def counterpart(document):
    # Build a Linux HIA comparison from the admitted one-block Core operations.
    # This is an independent scalar evaluation, separate from object linkage.
    fn,=document["functions"]
    block,=fn["blocks"]
    width=int(fn["returns"][0][1:])
    need(width in (8,32,64) and block["term"]["op"]=="ret","integer block")
    mask=(1<<width)-1
    source=ENTRY[:ENTRY.index("    v = a+b+c+d+e+f")]
    names={"p"+str(i):c for i,c in enumerate("abcdef")}
    for i,op in enumerate(block["ops"]):
        var="value"+str(i)
        if op["op"]=="const":
            expr=str(op["attrs"]["value"])
        else:
            a,b=(names[k] for k in op["args"])
            symbol={"int.add.wrap":"+","int.sub.wrap":"-","int.mul.wrap":"*"}[op["op"]]
            expr=f"({a}{symbol}{b})"
        names[op["out"][0]["name"]]=var
        source+=f"    {var} = {expr} & {mask}\n"
    return render(source+"    return "+names[block["term"]["values"][0]]+"\n")
