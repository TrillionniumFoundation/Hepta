"""Independent negative signed quotient and MIN/-1 isolated trap observations."""
from __future__ import annotations
import hashlib,struct
from experiments.hia_arm64_signed_constant_division_20261224.qualify import base_values
MIN=-(1<<63);MAX=(1<<63)-1;MASK=(1<<64)-1
# Explicit reviewed negative signed denominator choices. -1 has its own checked overflow branch.
SPECS=((-1,'checked_negate_minus_one',None,None,None),(-2,'negated_power_bias_shift',None,1,63),(-4,'negated_power_bias_shift',None,2,62),
 (-32,'negated_power_bias_shift',None,5,59),(-(1<<62),'negated_power_bias_shift',None,62,2),(MIN,'negated_power_bias_shift',None,63,1),
 (-3,'negated_abs_mulhi_shift',12297829382473034411,1,None),(-5,'negated_abs_mulhi_shift',14757395258967641293,2,None),(-10,'negated_abs_mulhi_shift',14757395258967641293,3,None),
 (-7,'negated_abs_mulhi_add_shift',2635249153387078803,2,None),(-19,'negated_abs_mulhi_add_shift',12621456471485482685,4,None),
 (-63,'negated_abs_mulhi_add_shift',292805461487453201,5,None),(-65535,'negated_abs_mulhi_add_shift',281479271743490,15,None),
 (-9223372036854775807,'negated_abs_mulhi_add_shift',3,62,None),(-100000000000000003,'negated_abs_mulhi_add_shift',8137815841988765045,56,None))
DIVISORS=tuple(s[0] for s in SPECS)

def oracle(n,d):
 if not MIN<=n<=MAX or not MIN<=d<=-1:raise ValueError('negative signed profile only')
 if n==MIN and d==-1:raise OverflowError('original checked signed MIN / -1 overflow')
 q=abs(n)//abs(d);return q if n<0 else -q

def values(d):
 if d not in DIVISORS:raise ValueError('reviewed finite negative signed divisor')
 original=[n for n in base_values() if not (n==MIN and d==-1)];seen=set(original);added=[];a=-d
 for bound in (a,-a,2*a,-2*a,3*a,-3*a,(MAX//a)*a,-(((-MIN)//a)*a)):
  for delta in (-2,-1,0,1,2):
   n=bound+delta
   if MIN<=n<=MAX and n not in seen and not(n==MIN and d==-1):seen.add(n);added.append(n)
 return original+added

def expected_cases(d):return b''.join(struct.pack('<qq',n,oracle(n,d)) for n in values(d))

def expected_header(d,text):
 if d not in DIVISORS or type(text)is not bytes or len(text) not in (24,40,44,48,52,56,60):raise ValueError('reviewed negative divisor and text extent')
 return (f"#define DIVISOR_BITS UINT64_C(0x{d&MASK:016x})\n#define CASE_COUNT {len(values(d))}\n#define EXPECT_OVERFLOW_TRAP {1 if d==-1 else 0}\nstatic const unsigned char expected_text[]={{"+','.join(f"0x{x:02x}" for x in text)+"};\n").encode()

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
    check(type(expected) is bytes and len(expected) in (24,40,44,48,52,56,60),"known complete source text extent")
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
 ns=values(d);lines=raw.decode('ascii').splitlines();trap=1 if d==-1 else 0
 check(len(lines)==len(ns)+3+trap,'complete actual normal and trap row count')
 for line,phase in ((lines[0],'before'),(lines[-2],'after')):check(line==f"mapping {phase} {len(text)} RX {text.hex()}",'exact whole code loaded RX')
 for i,n in enumerate(ns):check(lines[i+1]==f"case {i} {n&MASK:016x} {oracle(n,d)&MASK:016x} 00000000a0000000 00000000a0000000 ABI",'exact signed negative denominator original quotient and actual ABI')
 if trap:check(lines[len(ns)+1]=='trap 8000000000000000 SIGTRAP WAITPID_REAPED ECHILD CORE_ZERO','one actual isolated MIN/-1 architecture trap child reaped')
 check(lines[-1]==f"terminal {d&MASK:016x} {len(ns)} {trap} ABIx18x19x29x30SP_D8D15_NZCV",'exact normal/trap terminal scope')
 return {'divisor_i64_decimal':str(d),'normal_calls':len(ns),'trap_calls':trap,'negative_inputs':sum(n<0 for n in ns),'minimum_i64_normal_inputs':sum(n==MIN for n in ns),
  'negative_nonmultiple_inputs':sum(n<0 and n%abs(d)!=0 for n in ns),'actual_abi_rows':len(ns),'mapping_rows':2,'trap_signal':'SIGTRAP' if trap else None,'trap_child_reaped':bool(trap),'raw_sha256':hashlib.sha256(raw).hexdigest()}
