"""Independent finite signed quotient corpus and actual linked/loaded object observation.
Exact previous ARM64 linked-image parser reused with signed export name/text extents.
"""
from __future__ import annotations
import hashlib,random,struct
MIN=-(1<<63);MAX=(1<<63)-1;MASK=(1<<64)-1
# Explicit reviewed variants, not an optimizer search or automatic plan generation.
SPECS=((1,'identity',None,None,None),(2,'power_bias_shift',None,1,63),(4,'power_bias_shift',None,2,62),
 (32,'power_bias_shift',None,5,59),(1<<62,'power_bias_shift',None,62,2),
 (3,'abs_mulhi_shift',12297829382473034411,1,None),(5,'abs_mulhi_shift',14757395258967641293,2,None),(10,'abs_mulhi_shift',14757395258967641293,3,None),
 (7,'abs_mulhi_add_shift',2635249153387078803,2,None),(19,'abs_mulhi_add_shift',12621456471485482685,4,None),
 (63,'abs_mulhi_add_shift',292805461487453201,5,None),(65535,'abs_mulhi_add_shift',281479271743490,15,None),
 (9223372036854775807,'abs_mulhi_add_shift',3,62,None),(100000000000000003,'abs_mulhi_add_shift',8137815841988765045,56,None))
DIVISORS=tuple(s[0] for s in SPECS)

def signed(x):return x-(1<<64) if x>MAX else x

def oracle(n,d):
 if not MIN<=n<=MAX or not 1<=d<=MAX:raise ValueError('signed positive-denominator profile only')
 return -(abs(n)//d) if n<0 else n//d

def base_values():
 rng=random.Random(1453)
 return [MIN,MIN+1,MIN+2,MIN+3,-(1<<62),-65536,-32769,-65,-64,-63,-33,-32,-31,-11,-10,-9,-8,-7,-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6,7,8,9,10,11,31,32,33,63,64,65,65535,65536,1<<62,MAX-3,MAX-2,MAX-1,MAX]+[signed(rng.getrandbits(64)) for _ in range(4096)]

def values(d):
 if d not in DIVISORS:raise ValueError('reviewed finite signed divisor')
 original=base_values();seen=set(original);added=[]
 for bound in (d,-d,2*d,-2*d,3*d,-3*d,(MAX//d)*d,-(((-MIN)//d)*d)):
  for delta in (-2,-1,0,1,2):
   n=bound+delta
   if MIN<=n<=MAX and n not in seen:seen.add(n);added.append(n)
 return original+added

def expected_cases(d):return b''.join(struct.pack('<qq',n,oracle(n,d)) for n in values(d))

def expected_header(d,text):
 if d not in DIVISORS or type(text)is not bytes or len(text) not in (4,20,36,40,44,48,52,56):raise ValueError('reviewed signed divisor and complete text extent')
 return (f"#define DIVISOR UINT64_C(0x{d:016x})\n#define CASE_COUNT {len(values(d))}\nstatic const unsigned char expected_text[]={{"+','.join(f"0x{x:02x}" for x in text)+"};\n").encode()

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
    check(type(expected) is bytes and len(expected) in (4,20,36,40,44,48,52,56),"known complete source text extent")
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
            if string_at(strings,name)==b'_signed_divide':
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
                if string_at(strings2,name)==b'signed_divide':
                    check(info==0x12 and idx<len(sec) and size==len(expected),"exact exported STT_FUNC extent")
                    row=sec[idx];check(string_at(strings,row[0])==b'.text' and row[2]&7==6,"actual nonwritable executable text section")
                    check(address>=row[3] and address-row[3]<=row[5]-size,"complete symbol inside text")
                    rows.append((address,row[4]+address-row[3],size,".text"))
    else:raise ValueError("explicit target")
    check(len(rows)==1,"exact unique linked symbol")
    address,offset,size,section=rows[0];check(offset+size<=len(data) and data[offset:offset+size]==expected,"linked text differs")
    return {"symbol":"signed_divide","size":size,"section":section,"text_sha256":hashlib.sha256(expected).hexdigest(),"whole_linked_extent_equal":True,"linked_sha256":hashlib.sha256(data).hexdigest()}

def verify_raw(raw,d,text):
 ns=values(d);lines=raw.decode('ascii').splitlines();check(len(lines)==len(ns)+3,'complete actual signed corpus output')
 for line,phase in ((lines[0],'before'),(lines[-2],'after')):check(line==f"mapping {phase} {len(text)} RX {text.hex()}",'complete actual loaded code')
 for i,n in enumerate(ns):check(lines[i+1]==f"case {i} {n&MASK:016x} {oracle(n,d)&MASK:016x} 00000000a0000000 00000000a0000000 ABI",'exact original signed quotient and actual ABI')
 check(lines[-1]==f"terminal {d} {len(ns)} ABIx18x19x29x30SP_D8D15_NZCV",'actual signed terminal scope')
 return {'divisor_i64_decimal':str(d),'calls':len(ns),'negative_inputs':sum(n<0 for n in ns),'minimum_i64_inputs':sum(n==MIN for n in ns),'nonmultiple_negative_inputs':sum(n<0 and n % d != 0 for n in ns),'base_inputs':len(base_values()),'extra_boundary_inputs':len(ns)-len(base_values()),'actual_abi_rows':len(ns),'mapping_rows':2,'raw_sha256':hashlib.sha256(raw).hexdigest()}
