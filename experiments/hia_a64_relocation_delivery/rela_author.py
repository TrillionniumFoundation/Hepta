"""Generate a relocation-bearing caller on the phone and use the original HIA CALL26 implementation."""
import ast
from pathlib import Path
from struct import pack,pack_into,unpack_from
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
LINK=HERE.parent/"hia_a64_link_delivery"
STATIC=HERE.parent/"hia_a64_static"
sys.path[:0]=[str(HERE),str(LINK)]
import link_flow as prior
from author_link import START,SIZE,SLOT,CALLER,template,render,need,pin,canonical,cold,old
import author_profile

WRITER="5de61dd4d97d902708392a7916686b7ae02548c9b688ee20f07fa79f77fae30c"
PATCHER="cc3fea67204033200b13613bb0fd533d7a3e2f544e15c081944861c900132f77"

# Use the exact internal HIA call sequence for f1 and f2. f3 is an ABI
# bridge with a ninth, external call. Its frame saves FP and LR.
PROLOGUE=pack("<2I",0xa9bf7bfd,0x910003fd)
LOADS=pack("<6I",*(0xf9400000 | (r<<11) | r for r in reversed(range(6))))
EPILOGUE=pack("<2I",0xa8c17bfd,0xd65f03c0)
BL=0x94000000
EXTERNAL="__hia_scalar"
LENGTH=SLOT+44
ALIGNED=(LENGTH+15)&-16


def caller():
    from hepta import hia_machine_aarch64_elf as owner
    need(pin(Path(owner.__file__).read_bytes())==WRITER,"direct ELF writer")
    _,base,original,start,branches=template()
    need(pin(base)==CALLER and start==START and len(branches)==8,"known internal call sites")
    limits=[0,3036,3840,SLOT,LENGTH]
    symbols=[{"name":"f"+str(i),"global":i==0,"offset":limits[i],"size":limits[i+1]-limits[i]} for i in range(4)]
    raw=bytearray(original[:SLOT]+PROLOGUE+LOADS+pack("<I",BL)+EPILOGUE)
    rel=[]
    for offset,to in sorted(branches+[(SLOT+32,ALIGNED)]):
        name=EXTERNAL if to==ALIGNED else "f"+str(limits.index(to))
        rel.append(dict(offset=offset,symbol=name,type=283,addend=0))
        pack_into("<I",raw,offset,BL)
    obj=owner.write_elf_object(bytes(raw),symbols,rel)
    sh=unpack_from("<Q",obj,40)[0]
    rela,n=unpack_from("<2Q",obj,sh+2*64+24)
    need(len(raw)==LENGTH and ALIGNED==4704 and rela==4760 and n==216,"nine zero-addend CALL26 records")
    damaged={}
    def change(tag,offset,value):
        altered=bytearray(obj)
        need(value!=altered[offset],"changed byte")
        altered[offset]=value
        damaged[tag]=(offset,value,bytes(altered))
    change("kind",rela+8,28)
    change("symbol",rela+12,0)
    change("overlap",rela+24,rel[0]["offset"]&255)
    change("misaligned",rela,rel[0]["offset"]%256+1)
    change("opcode",64+rel[0]["offset"]+3,0x14)
    change("external-addend",rela+8*24+16,1)
    change("external-name",obj.index(EXTERNAL.encode()),88)
    return SimpleNamespace(base=base,original=original,obj=obj,raw=bytes(raw),symbols=symbols,
                           rel=rel,sh=sh,rela=rela,damaged=damaged)


def expected(c,body):
    import cli
    text=bytearray(c.raw+bytes(ALIGNED-LENGTH)+body)
    need(len(text)<=len(c.original),"reserved text size")
    text.extend(bytes(len(c.original)-len(text)))
    symbols={r["name"]:r["offset"] for r in c.symbols}
    symbols[EXTERNAL]=ALIGNED
    for r in c.rel:
        site=r["offset"]
        need(unpack_from("<I",text,site)[0]==BL,"real BL placeholder")
        delta=symbols[r["symbol"]]-site
        need(delta%4==0 and -(1<<27)<=delta<(1<<27),"CALL26 extent")
        pack_into("<I",text,site,BL | ((delta//4)&0x3ffffff))
    need(text[:SLOT]==c.original[:SLOT],"all eight original call sites restored")
    return cli.standalone(bytes(text)),bytes(text)


def words(name,data):
    text=f"\ndef {name}(o:mutbuf, at:u64) -> u64:\n"
    for i in range(0,len(data),8):
        text+=f"    word(o,at+{i},{int.from_bytes(data[i:i+8],'little')})\n"
    return text+f"    return at+{len(data)}\n"


def finish(source):
    from tools.generate_hia_worker_request import hash_program
    helpers=author_profile.author.old.POLICY
    code=source+helpers[helpers.index("def widen("):helpers.index("def deny(")]+helpers[helpers.index("def copy("):helpers.index("def profile(")]
    code+="""
def approved(s:readbuf, o:mutbuf, w:mutbuf, start:u64, n:u64, low:u64, high:u64) -> u64:
    copy(s,start,o,0,n)
    if widen(hash_sha256(o,w,n)) != 32:
        return 0
    hexdigest(o,70000,w)
    bindings(o,70100)
    while low < high:
        equal_row = True
        j = 0
        while j < 64:
            if byte(o,70000+j) != byte(o,70100+low*64+j):
                equal_row = False
            j = j+1
        if equal_row:
            return 1
        low = low+1
    return 0
"""
    import cli
    return cli.cold.author.source(text=code+"\n"+hash_program(),module="selfhost_exec")


def write_source(c):
    # Only the ELF metadata and ABI interface are fixed here. The 4,648
    # bytes of HIA functions and all internal targets come from the image.
    source=f"""
def make(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 65536 or length(o) < 80000 or length(w) < 8192:
        return 4294967295
    if approved(s,o,w,0,65536,0,1) == 0:
        return 4294967295
    header(o,0)
    copy(s,8192,o,64,4648)
    stub(o,4712)
    tables(o,4976)
    pos = 0
    count = 0
    while pos < 4648:
        inst = load_word(s,8192+pos) & 4294967295
        if inst >> 26 == 37:
            dest = pos+((inst & 67108863) << 2)
            if count >= 8:
                return 4294967295
            index = 3
            if dest == 3840:
                index = 4
            elif dest == 4648:
                index = 5
            elif dest != 3036:
                return 4294967295
            relocation(o,count,pos,index)
            store(o,64+pos,0)
            store(o,65+pos,0)
            store(o,66+pos,0)
            store(o,67+pos,148)
            count = count+1
        pos = pos+4
    if count != 8:
        return 4294967295
    relocation(o,count,4680,7)
    return {len(c.obj)}

def relocation(o:mutbuf, i:u64, offset:u64, sym:u64) -> u64:
    at = 4760+i*24
    word(o,at,offset)
    word(o,at+8,(sym << 32) | 283)
    word(o,at+16,0)
    return 0
"""
    # The last, partially filled word following the bridge zeroes the
    # required four alignment bytes. The eight original BL fields are
    # decoded before the HIA writer emits the corresponding RELA entries.
    return finish(source+words("bindings",CALLER.encode())+words("header",c.obj[:64])+
                  words("stub",c.raw[SLOT:])+words("tables",c.obj[4976:]))


def original():
    source=(STATIC/"static.py").read_bytes()
    need(pin(source)==PATCHER,"original HIA static linker")
    ast_source=ast.parse(source)
    text=next(ast.literal_eval(n.value) for n in ast_source.body if isinstance(n,ast.Assign)
              and n.targets[0].id=="TEXT")
    return (text[text.index("def symtab("):text.index("def place(")]+
            text[text.index("def scalar_name("):text.index("def bind(")]+
            text[text.index("def resolve("):text.index("def copy(")])


def link_source(c,rows):
    p=65544
    t=p+len(c.obj)
    names=[CALLER,pin(c.obj)]+[pin(item[2]) for item in c.damaged.values()]
    first=len(names)
    names.extend(pin(row.obj) for row in rows.values())
    source=f"""
def run(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < {t+512} or length(s) > {t+4096} or length(o) < 80000 or length(w) < 8192:
        return 4294967295
    key = load_word(s,0)
    if key >= 11:
        return 4294967295
    if approved(s,o,w,8,65536,0,1) == 0:
        return 4294967295
    if approved(s,o,w,{p},{len(c.obj)},1,{first}) == 0:
        return 4294967295
    if approved(s,o,w,{t},length(s)-{t},{first}+key,{first+1}+key) == 0:
        return 4294967295
    unit = {t}
    sh = unit+load_word(s,unit+40)
    pos = load_word(s,sh+88)
    n = load_word(s,sh+96)
    if pos != 64 or n > 420 or n < 4 or (n & 3) != 0:
        return 4294967295
    sym = unit+load_word(s,sh+216)+72
    if load_word(s,sym+8) != 0 or load_word(s,sym+16) != n:
        return 4294967295
    if load_word(s,sym) >> 32 != 65554:
        return 4294967295
    name = load_word(s,sym) & 4294967295
    offset = unit+load_word(s,sh+280)+name
    if scalar_name(s,offset,load_word(s,sh+288)-name) != 7:
        return 4294967295
    store_word(w,32,{p})
    store_word(w,40,7)
    store_word(w,328,8192)
    store_word(w,568,12896)
    store_word(w,600,12896+n)
    copy(s,8,o,0,65536)
    copy(s,{p+64},o,8192,4692)
    i = 4692
    while i < 5124:
        store(o,8192+i,0)
        i = i+1
    copy(s,unit+pos,o,12896,n)
    if apply(s,o,w,2,2,1) != 1:
        return 4294967295
    return 65536

def name_id(s:readbuf, w:mutbuf, obj:u64, code:u64) -> u64:
    h = section(s,w,obj,strings(obj))
    n = load_word(s,h+32)
    if code >= n:
        return 0
    p = load_word(w,16*obj)+load_word(s,h+24)+code
    return choose(same(s,p,n-code,12,{int.from_bytes(b'__hia_sc','little')},{int.from_bytes(b'alar','little')}) == 1,7,0)
"""
    return finish(source+original()+words("bindings","".join(names).encode()))
