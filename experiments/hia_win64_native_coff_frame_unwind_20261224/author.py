"""Author explicit pure bounded two-param SSA DAG byte planner in HIA."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''

def u64byte(v:u64,i:u64) -> u64:
    return (v>>(8*i))&255

def align4(v:u64) -> u64:
    return (v+3)&18446744073709551612

def valid(total:u64,len:u64,frame:u64) -> u64:
    if total<15 or total>16384 or len==0 or len>128 or frame<32 or frame>272 or (frame&15)!=0:
        return 0
    return 1

def frame_check(total:u64,frame:u64,head:u64,tail:u64) -> u64:
    if valid(total,1,frame)==0:
        return 0
    if head!=(15499592|(frame<<24)) or tail!=(14051230837408825672|(frame<<24)):
        return 0
    return 1

def uwbyte(frame:u64,i:u64) -> u64:
    if i==0:
        return 1
    if i==1 or i==4:
        return 7
    if i==2:
        if frame<=128:
            return 1
        return 2
    if i==3:
        return 0
    if frame<=128:
        if i==5:
            return (((frame>>3)-1)<<4)|2
        return 0
    if i==5:
        return 1
    return u64byte(frame>>3,i-6)

def section_name(s:u64,i:u64) -> u64:
    if i==0:
        return 46
    if s==0:
        if i==1 or i==4:
            return 116
        if i==2:
            return 101
        if i==3:
            return 120
        return 0
    if i==1:
        if s==1:
            return 120
        return 112
    if i==2:
        return 100
    if i==3 or i==5:
        return 97
    if i==4:
        return 116
    return 0

def section_byte(total:u64,s:u64,i:u64) -> u64:
    x=align4(140+total)
    p=x+8
    rel=p+12
    size=total
    off=140
    reloc=0
    nr=0
    flags=1615855648
    if s==1:
        size=8
        off=x
        flags=1076887616
    if s==2:
        size=12
        off=p
        reloc=rel
        nr=3
        flags=1076887616
    if i<8:
        return section_name(s,i)
    if i<16:
        return 0
    if i<20:
        return u64byte(size,i-16)
    if i<24:
        return u64byte(off,i-20)
    if i<28:
        return u64byte(reloc,i-24)
    if i<32:
        return 0
    if i<34:
        return u64byte(nr,i-32)
    if i<36:
        return 0
    return u64byte(flags,i-36)

def sym_byte(i:u64,total:u64,len:u64,isym:u64) -> u64:
    endoff=4
    if len>8:
        endoff=5+len
    unwoff=endoff+14
    if isym==0:
        if i<8:
            if len<=8:
                if i<len:
                    return (2<<32)|i
                return 0
            if i==4:
                return 4
            return 0
        if i==12:
            return 1
        if i==14:
            return 32
        if i==16:
            return 2
        return 0
    if i<4:
        return 0
    if i<8:
        if isym==1:
            return u64byte(endoff,i-4)
        return u64byte(unwoff,i-4)
    if i<12:
        if isym==1:
            return u64byte(total,i-8)
        return 0
    if i==12:
        if isym==1:
            return 1
        return 2
    if i==16:
        return 3
    return 0

def endchar(i:u64) -> u64:
    w=i>>3
    v=0
    if w==0:
        v=7599647768195915615
    if w==1:
        v=431348866926
    return u64byte(v,i&7)

def unwchar(i:u64) -> u64:
    w=i>>3
    v=0
    if w==0:
        v=7599647768195915615
    if w==1:
        v=7236837612906176366
    if w==2:
        v=0
    return u64byte(v,i&7)


def frame_coff_byte(total:u64,len:u64,frame:u64,q:u64) -> u64:
    if valid(total,len,frame)==0:
        return 18446744073709551615
    x=align4(140+total)
    p=x+8
    rel=p+12
    sym=align4(rel+30)
    st=sym+54
    endoff=4
    if len>8:
        endoff=5+len
    unwoff=endoff+14
    strsize=unwoff+17
    length=st+strsize
    if q==0:
        return length
    if q>length:
        return 18446744073709551615
    i=q-1
    if i==0:
        return 100
    if i==1:
        return 134
    if i==2 or i==12:
        return 3
    if i>=8 and i<12:
        return u64byte(sym,i-8)
    if i>=20 and i<140:
        rem=i-20
        s=0
        while rem>=40:
            rem=rem-40
            s=s+1
        return section_byte(total,s,rem)
    if i>=140 and i<140+total:
        return (1<<32)|(i-140)
    if i>=x and i<p:
        return uwbyte(frame,i-x)
    if i>=p and i<rel:
        return 0
    if i>=rel and i<rel+30:
        rem=i-rel
        s=0
        while rem>=10:
            rem=rem-10
            s=s+1
        if rem<4:
            return u64byte(4*s,rem)
        if rem<8:
            return u64byte(s,rem-4)
        if rem==8:
            return 3
        return 0
    if i>=sym and i<st:
        rem=i-sym
        s=0
        while rem>=18:
            rem=rem-18
            s=s+1
        return sym_byte(rem,total,len,s)
    if i>=st:
        j=i-st
        if j<4:
            return u64byte(strsize,j)
        if j<endoff:
            if j==4+len:
                return 0
            return (2<<32)|(j-4)
        if j<unwoff:
            return endchar(j-endoff)
        return unwchar(j-unwoff)
    return 0

def letter(c:u64) -> u64:
    if (c>=65 and c<=90) or (c>=97 and c<=122) or c==95:
        return 1
    return 0

def namechar(c:u64,index:u64) -> u64:
    if letter(c)==1:
        return 1
    if index!=0 and c>=48 and c<=57:
        return 1
    return 0

def name_emit(len:u64,index:u64,raw:u64) -> u64:
    if len==0 or len>128 or index>len:
        return 18446744073709551615
    if index==len:
        if raw==256:
            return 0
        return 18446744073709551615
    if namechar(raw,index)==0:
        return 18446744073709551615
    return raw


'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'native_win64_coff_frame_unwind_container','exports':['frame_coff_byte','name_emit','frame_check'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
