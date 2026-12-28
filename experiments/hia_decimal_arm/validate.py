"""Whole-inventory oracle, x86 host comparisons and Arm emulation."""
from argparse import ArgumentParser
from pathlib import Path
import ctypes
from hashlib import sha256
import json
import struct
import subprocess
import sys
import tempfile
import zlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import assemble
from manifest import body,digest,require,LIMIT,INVALID,SHORT,SOURCE,CORE
import pack
from a64rust import COMMON

SPANS=0x5000000
OUT=0x6000000
C=b"\x9e"
PAIR=struct.Struct("<II")
ROW=struct.Struct("<IQ")
TOP=(1<<64)-1


def oracle(src,a,b):
    if not a<b<=len(src) or b-a>20:
        return ROW.pack(0,0)
    data=src[a:b]
    if not data.isdigit() or (len(data)>1 and data[0]==48):
        return ROW.pack(0,0)
    value=int(data)
    return ROW.pack(1,value) if value<=TOP else ROW.pack(0,0)


def corpus(check):
    records,_=pack.materialize(HERE.parents[1],verify=False)
    lengths=[0]*21
    nonempty=digits=maximum=rows=bad=minus=fields=0
    span_crc=row_crc=0
    docs=sha256()
    for index,(data,total) in enumerate(records):
        pos=tokens=0
        previous=None
        spans=bytearray()
        values=bytearray()
        while pos<len(data):
            match=pack.TOKEN.match(data,pos)
            if match:
                tokens+=1
                if 48<=data[pos]<=57:
                    end=match.end()
                    spans+=PAIR.pack(pos,end)
                    row=oracle(data,pos,end)
                    values+=row
                    bad+=row[0]==0
                    digits+=end-pos
                    lengths[end-pos]+=1
                    minus+=data[pos-1:pos]==b"-"
                    fields+=previous==b":" and before==b'"value"'
                before,previous=previous,match[0]
            else:
                match=pack.SPACE.match(data,pos)
                require(match,"invalid source")
            pos=match.end()
        require(tokens==total,"token count mismatch")
        n=len(spans)//8
        maximum=max(maximum,n)
        rows+=n
        nonempty+=n!=0
        docs.update(struct.pack("<I",n))
        docs.update(spans)
        docs.update(values)
        span_crc=zlib.crc32(spans,span_crc)
        row_crc=zlib.crc32(values,row_crc)
        check(data,bytes(spans),bytes(values),index)
    return dict(digits=digits,rows=rows,invalid=bad,minus_adjacent=minus,value_fields=fields,
                nonempty=nonempty,max_rows=maximum,lengths=lengths,spans_crc32=f"{span_crc:08x}",
                rows_crc32=f"{row_crc:08x}",sha256=docs.hexdigest(),input_sha256=pack.STREAM)


def boundaries(check):
    # Include each byte in every position of valid decimal tokens, with
    # the exact overflow limit and neighbors among the length-20 seeds.
    numbers=[b"",b"0",b"00",b"-1",b"+1",b" 0",b"1 ",b"1.0",b"0x0",b"0\x00",
             b"18446744073709551614",b"18446744073709551615",b"18446744073709551616",b"99999999999999999999",
             b"184467440737095516100",b"100000000000000000000",b"000000000000000000001"]
    for data in (b"1",b"10",b"999",b"1000000000000000000",b"18446744073709551615",b"100000000000000000000"):
        for i in range(len(data)):
            numbers.extend(data[:i]+bytes([b])+data[i+1:] for b in range(256))
    for n in range(1,24):
        numbers.extend([b"9"*n,b"0"*n,b"1"+b"0"*(n-1)])
    # Check single calls with spans at both ends of a mapping and repeated
    # out-of-order spans crossing neither output nor source boundaries.
    for idx in range(0,len(numbers),503):
        raw=bytearray()
        spans=bytearray()
        expected=bytearray()
        for word in numbers[idx:idx+503]:
            a=len(raw)
            raw.extend(word)
            spans.extend(PAIR.pack(a,len(raw)))
            expected+=oracle(raw,a,len(raw))
        for a,b in ((10,3),(0,INVALID),(INVALID,INVALID),(12,len(raw)+1),(INVALID,0),(0,0),(0,1)):
            spans.extend(PAIR.pack(a,b))
            expected+=oracle(raw,a,b)
        check(bytes(raw),bytes(spans),bytes(expected),idx)
    # One full-size source and the largest successful output batches.
    src=b"7"*LIMIT
    spans=PAIR.pack(0,LIMIT)+PAIR.pack(LIMIT-1,LIMIT)+PAIR.pack(LIMIT,LIMIT)
    check(src,spans,ROW.pack(0,0)+ROW.pack(1,7)+ROW.pack(0,0),1)
    check(b"001",PAIR.pack(2,3)*(LIMIT//12),ROW.pack(1,1)*(LIMIT//12),0)
    check(b"",PAIR.pack(0,0),ROW.pack(0,0),0)
    return len(numbers)


def guards(fn,a,read):
    expected=read()
    tests=[(0,0,0,0,0,0,0),(a,1,0,0,a+1,4,0),(a,1,a,8,a+8,11,SHORT),
           (a,1,a,1,a+1,12,INVALID),(0,0,a,1,0,0,INVALID),(0,0,0,0,0,1,2<<32),
           (0,1,0,LIMIT+1,0,0,2<<32),(TOP,1,0,LIMIT+1,0,0,3<<32),
           (a,8,a,8,a+7,2,4<<32),(a+1,2,a+8,8,a,2,4<<32),(a,1,a+8,8,a+8,12,4<<32),
           (a,1,a+2,8,a+1,2,4<<32),(a,2,a+2,8,a,0,SHORT),(0,0,a,LIMIT,0,0,SHORT)]
    for i in range(3):
        for p,n,status in ((0,1,2),(0,LIMIT+1,1),(TOP,1,3),(TOP-LIMIT+1,LIMIT,3)):
            args=[0]*6
            args[2*i:2*i+2]=[p,n]
            tests.append((*args,status<<32))
    for *params,want in tests:
        require(fn(*params)==want and read()==expected,f"bad status or unexpected write {params}")
    return len(tests)


class Native:
    def __init__(self,lib,key):
        self.call=getattr(ctypes.CDLL(str(lib)),key)
        self.call.argtypes=[ctypes.c_void_p,ctypes.c_uint64]*3
        self.call.restype=ctypes.c_uint64

    def guards(self):
        buf=ctypes.create_string_buffer(C*LIMIT,LIMIT)
        return guards(self.call,ctypes.addressof(buf),lambda:buf.raw)

    def check(self,src,spans,cap,expected,want,right):
        raw=ctypes.create_string_buffer(C*(cap+32),cap+32)
        got=self.call(src,len(src),spans,len(spans),ctypes.addressof(raw)+15,cap)
        require(got==want and raw.raw==C*15+expected+C*(cap+17-len(expected)),"native mismatch")


class Arm:
    def __init__(self,text):
        from emulate import Machine,U
        self.cpu=Machine(text)
        self.m=self.cpu.m
        self.m.mem_map(SPANS,LIMIT,U.UC_PROT_READ)
        self.m.mem_map(OUT,LIMIT,U.UC_PROT_READ|U.UC_PROT_WRITE)

    def call(self,p,n,s,z,d,cap):
        from emulate import A
        for i,v in enumerate((s,z,d,cap),2):
            self.m.reg_write(getattr(A,"UC_ARM64_REG_X"+str(i)),v)
        result=self.cpu.raw(p,n)
        self.cpu.preserved()
        return result

    def guards(self):
        self.m.mem_write(OUT,C*32)
        return guards(self.call,OUT,lambda:bytes(self.m.mem_read(OUT,32)))

    def check(self,src,spans,cap,expected,want,right):
        from emulate import DATA
        p=DATA+(LIMIT-len(src) if right else 0)
        s=SPANS+(LIMIT-len(spans) if right else 0)
        d=OUT+(LIMIT-cap if right else 0)
        pre=min(16,d-OUT)
        tail=min(16,OUT+LIMIT-d-cap)
        self.m.mem_write(p,src)
        self.m.mem_write(s,spans)
        self.m.mem_write(d-pre,C*(cap+pre+tail))
        got=self.call(p,len(src),s,len(spans),d,cap)
        result=bytes(self.m.mem_read(d-pre,cap+pre+tail))
        require(got==want and result==C*pre+expected+C*(tail+cap-len(expected)),"A64 mismatch")


def peers(lib,text,tmp,rustc):
    cpp=tmp/"cpp.so"
    subprocess.run(["g++","-O3","-std=c++17","-fPIC","-shared","-fno-exceptions","-fno-rtti",HERE/"controls.cc","-o",cpp],
                   check=True)
    yield "host_stock",Native(lib,"decimal_batch")
    for key,code in text.items():
        yield key,Arm(code)
    for fmt in ("decimal","checked"):
        yield "host_cpp_"+fmt,Native(cpp,"cpp_"+fmt)
        key="rust_"+fmt
        out=tmp/(key+".so")
        obj=tmp/(key+".host.o")
        subprocess.run([rustc,*COMMON,"--emit=obj",key+".rs","-o",obj],cwd=HERE,check=True)
        subprocess.run(["gcc","-shared","-Wl,-z,defs",obj,"-o",out],check=True)
        yield "host_"+key,Native(out,key)


def audit(tmp,args):
    rustc=args.rustc.resolve()
    lib,text,raw,src=assemble.build(tmp,rustc,args.hepta)
    entries=dict(peers(lib,text,tmp,rustc))
    g={name:f.guards() for name,f in entries.items()}
    calls=0
    def check(b,spans,out,index):
        nonlocal calls
        n=len(out)
        cases=[(spans,n,out,n//12),(spans+b"\x11",0,b"",INVALID)]
        if n:
            cases.append((spans,n-1,b"",SHORT))
        if n<LIMIT-1 and index%13==0:
            cases.append((spans,n+1,out,n//12))
        for data,cap,want,result in cases:
            for name,f in entries.items():
                try:
                    f.check(b,data,cap,want,result,index%2)
                except Exception as e:
                    raise RuntimeError((name,len(b),len(data),index,cap)) from e
            calls+=1
    cases=boundaries(check)
    result=corpus(check)
    if args.write:
        with args.write.open("xb") as out:
            out.write(raw)
    return {"abi_guards":g,"generated_examples":cases,"calls_per_peer":calls,"corpus":result,
            "source_sha256":SOURCE,"core_sha256":CORE,"cpp_source":digest((HERE/"controls.cc").read_bytes()),
            "objects_sha256":digest(raw),"code":{key:{"bytes":len(v),"sha256":digest(v)} for key,v in text.items()},
            "metadata":{key:obj.get("plan",obj.get("rust")) for key,obj in json.loads(raw)["objects"].items()}}


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--write",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),args),sort_keys=True,indent=2))
