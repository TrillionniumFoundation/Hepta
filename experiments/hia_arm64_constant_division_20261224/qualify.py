"""Finite original #1427 corpus and independent actual linked/loaded byte checks."""
from __future__ import annotations
import hashlib,json,random,struct
from pathlib import Path

DIVISORS=(2,3,5,10,16)
Q=(1<<64)-1

def values():
    rng=random.Random(1423)
    return [0,1,2,3,9,10,11,Q,Q-1,Q-2,Q-6,1<<63,(1<<63)-1]+[rng.getrandbits(64) for _ in range(4096)]

def expected_header(divisor,text):
    if divisor not in DIVISORS or type(text) is not bytes or len(text)!=(16 if divisor in (2,16) else 28):raise ValueError("reviewed finite divisor/text extent required")
    rows=[f"#define DIVISOR {divisor}","static const unsigned char expected_text[]={"+','.join(f"0x{x:02x}" for x in text)+"};","static const struct division_case cases[]={"]
    rows += [f"{{UINT64_C(0x{n:016x}),UINT64_C(0x{n//divisor:016x})}}," for n in values()]
    return ('\n'.join(rows+['};',''])).encode()

def check(ok,why):
    if not ok:raise ValueError(why)

def unpack(data,fmt,at):
    check(at>=0 and at+struct.calcsize(fmt)<=len(data),"bounded file unpack")
    return struct.unpack_from(fmt,data,at)

def string_at(data,at):
    check(0<=at<len(data),"bounded string index"); end=data.find(b'\0',at);check(end>=0,"terminated string")
    return data[at:end]

def linked_text(data,target,expected):
    """Locate the actual unique definition in the final Mach-O/ELF image and compare every byte."""
    check(type(data) is bytes and 0<len(data)<=32*1024*1024,"bounded linked image")
    check(type(expected) is bytes and len(expected) in (16,28),"known complete source text extent")
    rows=[]
    if target=='macos':
        magic,cpu,sub,filetype,ncmds,cmdsize,flags,reserved=unpack(data,'<8I',0)
        check(magic==0xfeedfacf and cpu==0x0100000c and filetype==2 and ncmds<=128 and 32+cmdsize<=len(data),"ARM64 Mach-O executable required")
        at=32; sections=[]; symtab=[]
        for i in range(ncmds):
            cmd,size=unpack(data,'<II',at);check(size>=8 and at+size<=32+cmdsize,"bounded Mach commands")
            if cmd==0x19:
                seg=unpack(data,'<II16sQQQQiiII',at);num=seg[9]
                check(size==72+80*num,"closed segment-section extent")
                for j in range(num):sections.append((unpack(data,'<16s16sQQIIIIIIII',at+72+80*j),seg))
            if cmd==2:symtab.append(unpack(data,'<6I',at)[2:])
            at+=size
        check(at==32+cmdsize and len(symtab)==1,"one Mach symbol table")
        sym,n,strat,strsize=symtab[0];check(sym+16*n<=len(data) and strat+strsize<=len(data),"bounded symbols")
        strings=data[strat:strat+strsize]
        for i in range(n):
            name,typ,section,desc,address=unpack(data,'<IBBHQ',sym+16*i)
            if string_at(strings,name)==b'_divide':
                check(typ==0x0f and 1<=section<=len(sections),"one public text section definition")
                sec,seg=sections[section-1];check(sec[0].rstrip(b'\0')==b'__text' and sec[1].rstrip(b'\0')==b'__TEXT',"actual __TEXT,__text")
                check(seg[8]==5 and seg[7]&2==0,"Mach segment actual RX and max not writable")
                check(address>=sec[2] and address-sec[2]<=sec[3]-len(expected),"complete definition lies within section")
                rows.append((address,sec[4]+address-sec[2],len(expected),"__TEXT,__text"))
    elif target=='android':
        e=unpack(data,'<16sHHIQQQIHHHHHH',0)
        check(e[0][:7]==b'\x7fELF\x02\x01\x01' and e[1] in (2,3) and e[2]==183 and e[11]==64 and 0<e[12]<=256 and e[13]<e[12],"AArch64 ELF executable/PIE required")
        sec=[unpack(data,'<IIQQQQIIQQ',e[6]+64*i) for i in range(e[12])];names=sec[e[13]];strings=data[names[4]:names[4]+names[5]]
        for tbl in sec:
            if tbl[1]!=2:continue # ordinary full symbol table only
            check(tbl[9]==24 and tbl[5]%24==0 and tbl[6]<len(sec),"closed ELF symbols")
            st=sec[tbl[6]];strings2=data[st[4]:st[4]+st[5]]
            for pos in range(tbl[4],tbl[4]+tbl[5],24):
                name,info,other,idx,address,size=unpack(data,'<IBBHQQ',pos)
                if string_at(strings2,name)==b'divide':
                    check(info==0x12 and idx<len(sec) and size==len(expected),"exact exported STT_FUNC extent")
                    row=sec[idx];check(string_at(strings,row[0])==b'.text' and row[2]&7==6,"actual nonwritable executable text section")
                    check(address>=row[3] and address-row[3]<=row[5]-size,"complete symbol inside text")
                    rows.append((address,row[4]+address-row[3],size,".text"))
    else:raise ValueError("explicit target")
    check(len(rows)==1,"exact unique linked symbol")
    address,offset,size,section=rows[0];check(offset+size<=len(data) and data[offset:offset+size]==expected,"linked text differs")
    return {"symbol":"divide","size":size,"section":section,"text_sha256":hashlib.sha256(expected).hexdigest(),"whole_linked_extent_equal":True,"linked_sha256":hashlib.sha256(data).hexdigest()}

def verify_raw(raw,divisor,text):
    cases=values();lines=raw.decode('ascii').splitlines()
    check(len(lines)==len(cases)+3,"complete exact output row count")
    for line,phase in ((lines[0],'before'),(lines[-2],'after')):
        check(line==f"mapping {phase} {len(text)} RX {text.hex()}","complete exact loaded mapping record")
    for i,n in enumerate(cases):
        check(lines[i+1]==f"case {i} {n:016x} {n//divisor:016x} 00000000a0000000 00000000a0000000 ABI","actual row differs from independent original quotient or flags")
    check(lines[-1]==f"terminal {divisor} {len(cases)} ABIx18x19x29x30SP_D8D15_NZCV","exact terminal ABI row")
    return {"divisor":divisor,"calls":len(cases),"mapping_rows":2,"actual_abi_rows":len(cases),"raw_sha256":hashlib.sha256(raw).hexdigest()}
