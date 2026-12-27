"""Independent section/symbol/relocation analysis for the fixed small ELF pairs."""
from pathlib import Path
import re
from struct import pack,unpack_from,iter_unpack
import subprocess
from tempfile import TemporaryDirectory
from profile_v5 import HERE,digest,require

INTERNAL = "__hia_native_fn_0"


def inventory(raw,kind):
    fields = unpack_from("<16sHHIQQQIHHHHHH",raw)
    ident,typ,target,version,entry,ph,sh,flags,hs,ps,pn,ss,sn,ni = fields
    require(ident==b"\x7fELF\x02\x01\x01"+bytes(9) and (typ,target,version,entry,flags,hs,ss)==(kind,62,1,0,0,64,64)
            and 0<ni<sn<=32 and sh+ss*sn==len(raw),"ELF64 table")
    rows = [unpack_from("<IIQQQQIIQQ",raw,sh+i*ss) for i in range(sn)]
    def blob(row):
        off,n = row[4:6]
        require(off+n<=len(raw),"section extent")
        return raw[off:off+n]
    def label(table,pos):
        require(0<=pos<len(table),"label")
        return table[pos:table.index(0,pos)].decode("ascii")
    names = blob(rows[ni])
    sections = {label(names,r[0]):(r,blob(r)) for r in rows}
    require(len(sections)==sn and (kind==1 and sn==7 and ph==pn==ps==0 or
            kind==3 and ph==64 and ps==56 and 0<pn<12),"section or segment count")
    row,body = sections[".text"]
    require(row[1:3]==(1,6) and 0<len(body)<2048,"executable text")
    def symbols(table):
        header,records = sections[table]
        strings = blob(rows[header[6]])
        require(header[9]==24,"symbol size")
        return [(label(strings,n),info,vis,index,start,size) for n,info,vis,index,start,size in
                iter_unpack("<IBBHQQ",records)]
    syms = symbols(".symtab")
    functions = [(name,start-row[3],size) for name,info,vis,index,start,size in syms
                 if info&15==2 and index==rows.index(row)]
    if kind==3:
        phdrs = [unpack_from("<IIQQQQQQ",raw,ph+i*ps) for i in range(pn)]
        rx, = [r for r in phdrs if r[0]==1 and r[1]&1]
        stack, = [r for r in phdrs if r[0]==0x6474e551]
        plt,stubs = sections[".plt"]
        require(rx[1]==5 and rx[2:4]==(plt[4],plt[3]) and rx[5]==rx[6]==len(body)+32
                and row[4]==rx[2]+32 and row[3]==rx[3]+32 and plt[5]==32 and stack[1]==6,
                "closed executable ranges")
        got,_ = sections[".got"]
        slot,info,addend = next(iter_unpack("<QQq",sections[".rela.plt"][1]))
        dyn = symbols(".dynsym")
        require(len(sections[".rela.plt"][1])==24 and info&0xffffffff==7 and addend==0
                and dyn[info>>32][0]=="abort" and slot==got[3]+24 and stubs[16:18]==b"\xff\x25"
                and plt[3]+22+unpack_from("<i",stubs,18)[0]==slot,"abort PLT binding")
    return sections,syms,sorted(functions,key=lambda x:x[1])


def compare(name,obj,final,*,allow_padding=False):
    o,syms,functions = inventory(obj,1)
    f,_,linked = inventory(final,3)
    require(functions==linked and len(functions)==2,"function map")
    (local,zero,size),(public,entry,width) = functions
    (head,old),(section,body) = o[".text"],f[".text"]
    require((local,zero,public)==(INTERNAL,0,name) and entry+width==len(old)==len(body)
            and 0<size<=entry and head[3]==0,"wrapper and body")
    gap = old[size:entry]
    require(gap==b"\x90"*len(gap) and (allow_padding or not gap),"alignment gap")
    start = section[3]
    expected = bytearray(old)
    calls = {}
    for pos,info,delta in iter_unpack("<QQq",o[".rela.text"][1]):
        symbol = syms[info>>32][0]
        require(1<=pos<=len(old)-4 and old[pos-1:pos+4]==bytes.fromhex("e800000000")
                and info&0xffffffff==4 and delta==-4 and symbol in (INTERNAL,"abort")
                and pos-1 not in calls,"R_X86_64_PLT32")
        dest = 0 if symbol==INTERNAL else f[".plt"][0][3]+16-start
        expected[pos:pos+4] = pack("<i",dest-(pos+4))
        calls[pos-1] = dest
    require(bytes(expected)==body and sorted(calls.values())==[-16,0] and len(calls)==2
            and min(calls)==size-7 and max(calls)>entry,"relocated text")
    return body,dict(entry=entry,private_size=size,alignment_gap=len(gap),public_size=width,
                     calls=sorted([pc,to] for pc,to in calls.items()),text_bytes=len(body),
                     object_text_offset=head[4],text_base=start,linked_text_offset=section[4],
                     object_text_sha256=digest(old),linked_text_sha256=digest(body),
                     object_sha256=digest(obj),linked_sha256=digest(final))


def disassembly(final,meta,body):
    with TemporaryDirectory(dir=HERE) as folder:
        file = Path(folder)/"artifact.data"
        file.write_bytes(final)
        file.chmod(0o400)
        done = subprocess.run(["/usr/bin/objdump","-dwz","-M","intel","-j",".text",file.name],
                    cwd=folder,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},capture_output=True,
                    check=True,text=True,timeout=10)
        require(not done.stderr and file.read_bytes()==final,"GNU static inspection")
    listing = []
    base = meta["text_base"]
    for line in done.stdout.splitlines():
        if not re.match(r"^\s*[0-9a-f]+:",line):
            continue
        addr,hexbytes,operands = line.split("\t",2)
        pc = int(addr[:-1],16)-base
        raw = bytes.fromhex(hexbytes)
        asm = " ".join(operands.split()).removeprefix("rex ")
        if asm.startswith(("j","call ")):
            op,where,*_ = asm.split()
            n = int(where,16)-base
            require(n==pc+len(raw)+unpack_from("<i",raw,len(raw)-4)[0],"direct displacement")
            asm = f"{op} {n}"
        listing.append([pc,raw.hex(),asm])
    code(meta,body,listing)
    return listing


def code(meta,body,listing):
    pos,ops,calls = 0,{},{}
    for pc,field,asm in listing:
        data = bytes.fromhex(field)
        require(pos==pc and 1<=len(data)<=15 and data==body[pos:pos+len(data)],"exact raw instruction")
        pos += len(data)
        name,_,args = asm.partition(" ")
        if name.startswith("j") or name=="call":
            require((data[0]==(0xe8 if name=="call" else 0xe9) and len(data)==5 or
                    name.startswith("j") and len(data)==6 and data[0]==0x0f)
                    and int(args)==pos+unpack_from("<i",data,len(data)-4)[0],"control transfer")
            if name=="call":
                calls[pc] = int(args)
        ops[pc] = (pos,name,args.split(",") if args else [])
    require(pos==len(body) and sorted([k,v] for k,v in calls.items())==meta["calls"]
            and all(int(a[0]) in ops for _,op,a in ops.values() if op.startswith("j")),"byte partition")
    return ops
