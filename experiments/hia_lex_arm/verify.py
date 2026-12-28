"""Whole-file byte checks for the public one-MiB ABI and safe source partitioning."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import ctypes
import json
import struct
import subprocess
import sys
import tempfile
import zlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import setup_lex as env
from setup_lex import body,digest,require,LIMIT,INVALID,SHORT,MATCH
import pack
import rust_codegen
from a64rust import COMMON

ROW=struct.Struct("<III")
MAX_BYTES=LIMIT//12
CANARY=b"\x9e"
OUT=0x5000000


def oracle(data):
    result=bytearray()
    pos=0
    while pos<len(data):
        m=pack.TOKEN.match(data,pos)
        if m:
            x=data[pos]
            kind=2 if 48<=x<=57 else 3 if x==34 else 1 if 65<=x<=90 or x==95 or 97<=x<=122 else x+128
            result.extend(ROW.pack(kind,pos,m.end()))
        else:
            m=pack.SPACE.match(data,pos)
            if not m:
                return None
        pos=m.end()
    return bytes(result)


def chunks(data,expected,stats):
    start=0
    while start<len(data):
        limit=min(start+MAX_BYTES,len(data))
        end=limit
        if limit<len(data):
            end=data.rfind(b"\n",start,limit)+1
            if end<=start:
                # A complete valid input with a very long line can still
                # be split at a known token edge using the scalar scanner.
                end=limit
                for _,a,b in ROW.iter_unpack(expected):
                    if a<limit<b:
                        end=a if a>start else b
                        break
                stats["fallback"]+=1
            else:
                stats["lf_probes"]+=limit-end+1
        require(start<end and end<=len(data),"not progressing")
        yield start,data[start:end]
        start=end


def adjust(rows,base):
    if not base:
        return rows
    return b"".join(ROW.pack(k,a+base,b+base) for k,a,b in ROW.iter_unpack(rows))


class Native:
    def __init__(self,lib,key):
        self.fn=getattr(lib,key)
        self.fn.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64]
        self.fn.restype=ctypes.c_uint64

    def check(self,b,cap,want,right):
        buf=ctypes.create_string_buffer(CANARY*(cap+32),cap+32)
        r=self.fn(b,len(b),ctypes.addressof(buf)+16,cap)
        safe=0 if r>=SHORT else r*12
        require(safe<=cap,"oversized host result")
        data=buf.raw
        require(data[:16]==CANARY*16 and data[16+safe:]==CANARY*(cap-safe+16),"host write escape")
        return r,data[16:16+safe]

    def guards(self):
        buf=ctypes.create_string_buffer(b"123+"+CANARY*28,32)
        addr=ctypes.addressof(buf)
        return guard_checks(self.fn,addr,lambda:buf.raw)


class Arm:
    def __init__(self,text):
        from emulate import Machine,U
        self.peer=Machine(text)
        self.m=self.peer.m
        self.m.mem_map(OUT,LIMIT,U.UC_PROT_READ|U.UC_PROT_WRITE)

    def call(self,p,n,d,size):
        from emulate import A
        self.m.reg_write(A.UC_ARM64_REG_X2,d)
        self.m.reg_write(A.UC_ARM64_REG_X3,size)
        value=self.peer.raw(p,n)
        self.peer.preserved()
        return value

    def check(self,b,cap,want,right):
        from emulate import DATA
        p=DATA+(LIMIT-len(b) if right else 0)
        d=OUT+(LIMIT-cap if right else 0)
        before=min(16,d-OUT)
        after=min(16,OUT+LIMIT-d-cap)
        self.m.mem_write(p,b)
        self.m.mem_write(d-before,CANARY*(cap+before+after))
        r=self.call(p,len(b),d,cap)
        safe=0 if r>=SHORT else 12*r
        require(safe<=cap,"oversized machine result")
        data=bytes(self.m.mem_read(d-before,cap+before+after))
        require(data[:before]==CANARY*before and data[before+safe:]==CANARY*(cap-safe+after),"machine write escape")
        return r,data[before:before+safe]

    def guards(self):
        self.m.mem_write(OUT,b"123+"+CANARY*28)
        return guard_checks(self.call,OUT,lambda:bytes(self.m.mem_read(OUT,32)))


def guard_checks(fn,a,read):
    high=(1<<64)-1
    start=read()
    cases=[(0,0,0,0,0),(0,1,0,0,2),(0,LIMIT+1,0,0,1),(high,1,0,0,3),
           (a,1,0,LIMIT+1,1),(a,1,0,1,2),(a,1,high,1,3),(a,4,a,1,4),
           (a,4,a+3,2,4),(a+3,1,a,4,4),(0,1,0,LIMIT+1,2),(0,0,0,1,2),
           (0,0,a,1,0),(a,0,a,1,0),(high-1,2,0,0,3),(0,0,high-LIMIT+1,LIMIT,3)]
    for p,n,d,cap,s in cases:
        actual=fn(p,n,d,cap)
        require(actual==s<<32 and read()==start,f"guard changed {p} {n} {cap} {s} {actual}")
    require(fn(a,3,a,0)==SHORT and read()==start,"empty alias")
    require(fn(a,4,a+4,12)==INVALID and read()==start,"malformed priority")
    require(fn(a,3,a+3,12)==1 and read()==b"123"+ROW.pack(2,0,3)+start[15:],"adjacent output")
    return len(cases)+3


def host(tmp,rustc):
    for src in (HERE/"rust_lex.rs",MATCH/"rust_table.rs"):
        subprocess.run([rustc,*COMMON,"--emit=obj",src,"-o",tmp/(src.stem+".o")],check=True)
    dll=tmp/"host.so"
    subprocess.run(["g++","-fPIC","-shared","-std=c++17","-O3","-march=x86-64","-Wl,-z,defs",
             HERE/"cpp_lex.cc",MATCH/"cpp_table.cc",tmp/"rust_lex.o",tmp/"rust_table.o","-o",dll],check=True)
    return ctypes.CDLL(str(dll))


def controls():
    yield from (b"",b" ",b"foo",b'""',b'"unterminated',b'fn f() -> (u32)',b'\t\r\n',b"*=><",b"\xff",
                b'''x.1.x 12*(){}[],:=>- "a\\\\" ''',b"1a2",b"(\n)"*500,b'9'*LIMIT,b'"'+b'x'*(LIMIT-2)+b'"',
                b"\t"*LIMIT,b'a'*(LIMIT-1)+b"\x80",b','*MAX_BYTES,b','*(MAX_BYTES+1),b','*LIMIT)
    for n in (0,1,7,8,15,16,17,31,32,33,128):
        for b in range(256):
            for start,end in ((b"",b""),(b"q",b"r"),(b"0",b"1"),(b'"',b'"'),(b'"\\',b'"')):
                yield b" "*n+start+bytes([b])+end


def validate(peers):
    groups={}
    for key,fn in peers.items():
        groups[key]=fn.guards()
    def check(data,expected,cap,rhs):
        total=INVALID if expected is None else SHORT if len(expected)>cap else len(expected)//12
        wanted=b"" if total>=SHORT else expected
        for k,peer in peers.items():
            result,raw=peer.check(data,cap,total,rhs)
            require(result==total and raw==wanted,
                    f"{k}: length {len(data)}, cap {cap}, got {result} expected {total}, row bytes {len(raw)}")
        return total
    rejected=short=0
    for i,data in enumerate(controls()):
        expected=oracle(data)
        cap=min(LIMIT,len(data)*12)
        code=check(data,expected,cap,i%2)
        if code==INVALID:
            rejected+=1
        elif code==SHORT:
            short+=1
        elif code:
            check(data,expected,code*12-1,1-i%2)
            check(data,expected,code*12,1-i%2)
    return groups,{"inputs":i+1,"invalid":rejected,"oversized":short},check


def corpus(check):
    stream=sha256()
    records,packed=pack.materialize(HERE.parents[1],verify=False)
    crc=0
    stats=dict(files=0,source_bytes=0,output_bytes=0,tokens=0,retries=0,extra_input_bytes=0,parts=0,
               rebased=0,lf_probes=0,fallback=0,largest=0,abi_calls=0)
    for i,(data,total) in enumerate(records):
        expected=oracle(data)
        require(expected is not None and len(expected)==12*total,"changed corpus")
        stats["files"]+=1
        stats["source_bytes"]+=len(data)
        stats["output_bytes"]+=len(expected)
        stats["tokens"]+=total
        stats["largest"]=max(stats["largest"],len(expected))
        stream.update(expected)
        crc=zlib.crc32(expected,crc)
        cap=min(12*len(data),LIMIT)
        code=check(data,expected,cap,i%2)
        stats["abi_calls"]+=1
        if code==SHORT:
            stats["retries"]+=1
            stats["extra_input_bytes"]+=len(data)
            pieces=[]
            for off,chunk in chunks(data,expected,stats):
                out=oracle(chunk)
                require(out is not None and len(out)<=LIMIT,"invalid split")
                n=check(chunk,out,min(12*len(chunk),LIMIT),i%2)
                require(n<=MAX_BYTES,"failed piece")
                if off:
                    stats["rebased"]+=n
                stats["parts"]+=1
                stats["abi_calls"]+=1
                pieces.append(adjust(out,off))
            require(b"".join(pieces)==expected,"different concatenation")
    return dict(stats,stream_sha256=digest(packed),rows_sha256=stream.hexdigest(),rows_crc32=f"{crc:08x}")


def main():
    parser=ArgumentParser()
    parser.add_argument("--rustc",type=Path,required=True)
    parser.add_argument("--hepta",type=Path,default=HERE.parents[1])
    parser.add_argument("--objects",type=Path,required=True)
    args=parser.parse_args()
    rustc=args.rustc.resolve()
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        tmp=Path(work)
        p,m=env.fixture(tmp,rustc,args.hepta)
        stock,arm,x86=env.stock(tmp,p)
        import lex_hia
        hia,hmeta=lex_hia.build(p,m)
        rust,rmeta=rust_codegen.build(tmp,rustc,m)
        from hepta.hia_agent_assembly import assemble_program
        altered=assemble_program(env.program(args.hepta)[1].replace(b'{"value":42}',b'{"value":43}',1))
        negative=0
        broken=json.loads(json.dumps(m))
        broken["objects"]["hia_table"]["elf"]=m["objects"]["hia_neon"]["elf"]
        for prog,counters in ((altered,m),(p,broken)):
            try:
                lex_hia.build(prog,counters)
            except ValueError:
                negative+=1
            else:
                raise ValueError("modified specialization accepted")
        host_dll=host(tmp,rustc)
        peers={"hia_stock_x86":Native(ctypes.CDLL(str(stock)),"lex_assembly"),
               "cpp_x86":Native(host_dll,"cpp_lex"),"rust_x86":Native(host_dll,"rust_lex"),
               "hia_arm":Arm(body(hia,"hia_lex")),"rust_arm":Arm(body(rust,"rust_lex"))}
        guards,edge,check=validate(peers)
        print("controls",guards,edge,file=sys.stderr,flush=True)
        results=corpus(check)
        for key,obj,meta,field in (("hia_lex",hia,hmeta,"plan"),("rust_lex",rust,rmeta,"rust")):
            m["objects"][key]={"elf":b64encode(obj).decode(),"sha256":digest(obj),"text_sha256":digest(body(obj,key)),field:meta}
        for key in ("hia_neon","rust_swar"):
            del m["objects"][key]
        m["count_source_sha256"]=m["source_sha256"]
        m["count_core_sha256"]=m["core_sha256"]
        m["count_revision"]=m["revision"]
        m["source_sha256"]=env.SOURCE
        m["core_sha256"]=env.CORE
        m["revision"]=env.REV
        objects=(json.dumps(m,sort_keys=True,indent=2)+"\n").encode()
        with args.objects.open("xb") as f:
            f.write(objects)
        print(json.dumps(dict(core=env.CORE,source=env.SOURCE,revision=env.REV,guards=guards,controls=edge,results=results,
                        stock_arm=arm.sha256,stock_x86=x86.sha256,objects_sha256=digest(objects),
                        hia=hmeta,rust=rmeta,cpp_source=digest((HERE/"cpp_lex.cc").read_bytes()),
                        rejected_profiles=negative),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
