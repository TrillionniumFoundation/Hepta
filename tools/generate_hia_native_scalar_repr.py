"""Native Python scalar str/repr with separately counted fixed HIA children.

This policy consumes bytes obtained from the actual Value owner.  It performs
the type/mode/decimal/UTF-8 checks itself, then dispatches only to the fixed
Unicode repr or binary64 formatter.  It contains no hosted formatting path.
"""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document

ROOT = Path(__file__).resolve().parents[1]
MAGIC = int.from_bytes(b"HIASRP01", "little")
REPR_MAGIC = int.from_bytes(b"HIAREPR1", "little")

SOURCE = r'''
def scalar_repr(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)<16384:
        return 4294967293
    phase=get(w,0)
    if phase==1:
        result=get(w,8)
        put(w,0,2)
        if result>4294967295:
            put(w,8,4294967293)
        return 0
    if phase!=0:
        return 4294967293
    if length(s)<32 or read(s,0)!=MAGIC or length(s)>18446744073709535231:
        return fail(w,4294967293)
    if length(w)<length(s)+16384:
        return fail(w,4294967294)
    kind=read(s,8)
    mode=read(s,16)
    limit=read(s,24)
    n=length(s)-32
    if mode>1:
        return fail(w,4294967293)
    if kind==0:
        if n!=0:
            return fail(w,4294967293)
        return literal(o,w,1701736270,4)
    if kind==1:
        if n!=1 or byte(s,32)>1:
            return fail(w,4294967293)
        if byte(s,32)==0:
            return literal(o,w,435728179526,5)
        return literal(o,w,1702195796,4)
    if kind==2:
        if n==0:
            return fail(w,4294967293)
        start=32
        if byte(s,start)==45:
            start=start+1
        digits=length(s)-start
        if digits==0:
            return fail(w,4294967293)
        if byte(s,start)==48 and (digits!=1 or start!=32):
            return fail(w,4294967293)
        i=start
        while i<length(s):
            c=byte(s,i)
            if c<48 or c>57:
                return fail(w,4294967293)
            i=i+1
        if limit!=0 and digits>limit:
            return fail(w,4294967291)
        return copied(s,o,w,32,n)
    if kind==3:
        if n!=8:
            return fail(w,4294967293)
        bits=read(s,32)
        if ((bits>>52)&2047)==2047:
            if (bits&4503599627370495)!=0:
                return literal(o,w,7233902,3)
            if (bits>>63)!=0:
                return literal(o,w,1718511917,4)
            return literal(o,w,6712937,3)
        put(w,0,1)
        put(w,24,length(s)+512)
        return 2
    if kind==4:
        if utf8(s,32,length(s))==0:
            return fail(w,4294967293)
        if mode==0:
            return copied(s,o,w,32,n)
    elif kind!=7:
        return fail(w,4294967293)
    put(w,256,REPR_MAGIC)
    put(w,264,choose(kind==7,1,0))
    i=0
    while i<n:
        store(w,272+i,byte(s,32+i))
        i=i+1
    put(w,16,n+16)
    put(w,24,length(s)+512)
    put(w,0,1)
    return 1

def utf8(s:readbuf,start:u64,end:u64) -> u64:
    i=start
    while i<end:
        a=byte(s,i)
        n=1
        if a<128:
            i=i+1
        else:
            low=128
            high=191
            if a>=194 and a<=223:
                n=2
            elif a>=224 and a<=239:
                n=3
                if a==224:
                    low=160
            elif a>=240 and a<=244:
                n=4
                if a==240:
                    low=144
                elif a==244:
                    high=143
            else:
                return 0
            if end-i<n:
                return 0
            b=byte(s,i+1)
            if b<low or b>high:
                return 0
            j=2
            while j<n:
                b=byte(s,i+j)
                if b<128 or b>191:
                    return 0
                j=j+1
            i=i+n
    return 1

def copied(s:readbuf,o:mutbuf,w:mutbuf,at:u64,n:u64) -> u32:
    if n>4294967295:
        return fail(w,4294967292)
    if length(o)<n:
        return fail(w,4294967294)
    i=0
    while i<n:
        store(o,i,byte(s,at+i))
        i=i+1
    return fail(w,n)

def literal(o:mutbuf,w:mutbuf,value:u64,n:u64) -> u32:
    if length(o)<n:
        return fail(w,4294967294)
    i=0
    while i<n:
        store(o,i,(value>>(i*8))&255)
        i=i+1
    return fail(w,n)

def fail(w:mutbuf,result:u64) -> u32:
    put(w,8,result)
    put(w,0,2)
    return 0

def read(s:readbuf,at:u64) -> u64:
    result=0
    i=0
    while i<8:
        result=result|(byte(s,at+i)<<(i*8))
        i=i+1
    return result

def get(w:mutbuf,at:u64) -> u64:
    result=0
    i=0
    while i<8:
        result=result|(byte(w,at+i)<<(i*8))
        i=i+1
    return result

def put(w:mutbuf,at:u64,value:u64) -> u64:
    i=0
    while i<8:
        store(w,at+i,(value>>(i*8))&255)
        i=i+1
    return 0
'''


def source_program():
    return SOURCE.replace("REPR_MAGIC", str(REPR_MAGIC)).replace("MAGIC", str(MAGIC))


def main():
    doc = document(source_program(), "native_scalar_repr")
    target = ROOT / "examples/hia_bootstrap/native_scalar_repr.hepta"
    target.write_text(render_assembly(doc))
    print(target.name, target.stat().st_size, len(doc["functions"]),
          sum(len(f["blocks"]) for f in doc["functions"]),
          sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"]), flush=True)


if __name__ == "__main__":
    main()
