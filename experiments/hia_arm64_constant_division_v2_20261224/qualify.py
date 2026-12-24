"""Original #1433 finite values plus high-divisor boundaries; exact independent linked/loaded checks.
The linked-image parser is the pinned #1429 independent parser with only the v2 text extent admission changed.
"""
from __future__ import annotations
import hashlib,random,struct
Q=(1<<64)-1
# Exact #1433 source fixture SHA256 dc97551a22e7dec291fd57bb16d9510bc0a5ca94a2bee474fc11b39454b73521.
ORIGINAL_SPECS=((2,"power_shift",None,1),(4,"power_shift",None,2),(32,"power_shift",None,5),(1<<63,"power_shift",None,63),
 (7,"mulhi_add_shift",2635249153387078803,2),(14,"mulhi_add_shift",2635249153387078803,3),
 (19,"mulhi_add_shift",12621456471485482685,4),(31,"mulhi_add_shift",595056260442243601,4),
 (63,"mulhi_add_shift",292805461487453201,5),(65535,"mulhi_add_shift",281479271743490,15))
EXTRA_SPECS=((9223372036854775807,"mulhi_add_shift",3,62),
 (100000000000000003,"mulhi_add_shift",8137815841988765045,56),
 (18446744073709551615,"mulhi_add_shift",2,63))
SPECS=ORIGINAL_SPECS+EXTRA_SPECS
DIVISORS=tuple(s[0] for s in SPECS)

def original_values():
 rng=random.Random(1427)
 return [0,1,2,3,4,5,6,7,8,9,10,Q,Q-1,Q-2,Q>>1,1<<63]+[rng.getrandbits(64) for _ in range(4096)]

def values(divisor):
 if divisor not in DIVISORS:raise ValueError("reviewed finite divisor required")
 original=original_values();seen=set(original);added=[]
 for bound in (divisor,2*divisor,3*divisor,(Q//divisor)*divisor):
  for delta in (-2,-1,0,1,2):
   n=bound+delta
   if 0<=n<=Q and n not in seen:seen.add(n);added.append(n)
 return original+added

def expected_cases(divisor):
 return b''.join(struct.pack('<QQ',n,n//divisor) for n in values(divisor))

def expected_header(divisor,text):
 if divisor not in DIVISORS or type(text)is not bytes or len(text) not in (8,24,28,32,36):raise ValueError("reviewed finite divisor and complete v2 text extent required")
 return (f"#define DIVISOR UINT64_C(0x{divisor:016x})\n#define CASE_COUNT {len(values(divisor))}\nstatic const unsigned char expected_text[]={{"+','.join(f"0x{x:02x}" for x in text)+"};\n").encode()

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
    check(type(expected) is bytes and len(expected) in (8,24,28,32,36),"known complete source text extent")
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
 cases=values(divisor);lines=raw.decode('ascii').splitlines()
 check(len(lines)==len(cases)+3,"complete exact output row count")
 for line,phase in ((lines[0],'before'),(lines[-2],'after')):
  check(line==f"mapping {phase} {len(text)} RX {text.hex()}","complete exact loaded mapping record")
 for i,n in enumerate(cases):
  check(lines[i+1]==f"case {i} {n:016x} {n//divisor:016x} 00000000a0000000 00000000a0000000 ABI","actual row differs from independent quotient or flags")
 check(lines[-1]==f"terminal {divisor} {len(cases)} ABIx18x19x29x30SP_D8D15_NZCV","exact terminal ABI row")
 return {"divisor_u64_decimal":str(divisor),"calls":len(cases),"original_1433_input_prefix":len(original_values()),"extra_boundary_inputs":len(cases)-len(original_values()),"mapping_rows":2,"actual_abi_rows":len(cases),"raw_sha256":hashlib.sha256(raw).hexdigest()}
