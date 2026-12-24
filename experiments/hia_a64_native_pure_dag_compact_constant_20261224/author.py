"""Same exact bounded pure SSA descriptor, separate HIA-native AArch64 word planner."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def reg(v:u64) -> u64:
    if v < 2:
        return v
    return 7 + v

def encode_op(op:u64, a:u64, b:u64, dst:u64) -> u64:
    raw = 0
    if op == 1:
        raw = 2332033024
    if op == 2:
        raw = 3405774848
    if op == 3:
        raw = 2600500224
    if op == 4:
        raw = 2315255808
    if op == 5:
        raw = 2852126720
    if op == 6:
        raw = 3388997632
    return raw | (b << 16) | (a << 5) | dst

def value_at(i:u64,v0:u64,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> u64:
    if i == 0:
        return v0
    if i == 1:
        return v1
    if i == 2:
        return v2
    if i == 3:
        return v3
    if i == 4:
        return v4
    return v5

def fold(op:u64,a:u64,b:u64) -> u64:
    if op == 1:
        return a+b
    if op == 2:
        return a-b
    if op == 3:
        return a*b
    if op == 4:
        return a&b
    if op == 5:
        return a|b
    return a^b

def imm_ones(v:u64) -> u64:
    k=0
    n=0
    while k<4:
        part=(v>>(k*16))&65535
        if part!=65535:
            n=n+1
        k=k+1
    return n

def imm_zeros(v:u64) -> u64:
    k=0
    n=0
    while k<4:
        part=(v>>(k*16))&65535
        if part!=0:
            n=n+1
        k=k+1
    return n

def imm_count(v:u64) -> u64:
    z=imm_zeros(v)
    o=imm_ones(v)
    n=z
    if o<z:
        n=o
    if n==0:
        return 1
    return n

def imm_word(dst:u64,v:u64,i:u64) -> u64:
    z=imm_zeros(v)
    o=imm_ones(v)
    complement=0
    if o<z:
        complement=1
    if z==0:
        return 3531603968 | dst
    if o==0:
        return 2457862144 | dst
    k=0
    n=0
    while k<4:
        part=(v>>(k*16))&65535
        needed=0
        if complement==0:
            if part!=0:
                needed=1
        else:
            if part!=65535:
                needed=1
        if needed==1:
            if i==n:
                raw=4068474880
                emit_part=part
                if n==0:
                    if complement==1:
                        raw=2457862144
                        emit_part=65535^part
                    else:
                        raw=3531603968
                return raw | (k<<21) | (emit_part<<5) | dst
            n=n+1
        k=k+1
    return 4294967295

def plan_word(desc:u64,mode:u64,lit_a:u64,lit_b:u64,q:u64) -> u64:
    count=desc&7
    result=(desc>>3)&7
    if count==0 or count>4 or result>count+1 or mode>3:
        return 4294967295
    if ((mode&1)==0 and lit_a!=0) or ((mode&2)==0 and lit_b!=0):
        return 4294967295
    if (desc>>(6+count*9))!=0:
        return 4294967295
    known=mode
    v0=lit_a
    v1=lit_b
    v2=0
    v3=0
    v4=0
    v5=0
    at=0
    while at<count:
        row=(desc>>(6+at*9))&511
        op=row&7
        a=(row>>3)&7
        b=(row>>6)&7
        if op==0 or op>6 or a>=at+2 or b>=at+2:
            return 4294967295
        if ((known>>a)&1)!=0 and ((known>>b)&1)!=0:
            x=value_at(a,v0,v1,v2,v3,v4,v5)
            y=value_at(b,v0,v1,v2,v3,v4,v5)
            r=fold(op,x,y)
            known=known | (1<<(at+2))
            if at==0:
                v2=r
            if at==1:
                v3=r
            if at==2:
                v4=r
            if at==3:
                v5=r
        at=at+1
    live=1<<result
    j=count
    while j>0:
        idx=j-1
        if ((live>>(idx+2))&1)!=0 and ((known>>(idx+2))&1)==0:
            row2=(desc>>(6+idx*9))&511
            xa=(row2>>3)&7
            xb=(row2>>6)&7
            live=live | (1<<xa) | (1<<xb)
        j=j-1
    total=0
    selected=4294967295
    at=0
    while at<count+2:
        if ((live>>at)&1)!=0:
            if ((known>>at)&1)!=0:
                value=value_at(at,v0,v1,v2,v3,v4,v5)
                dst=reg(at)
                if at==result:
                    dst=0
                size=imm_count(value)
                if q>total and q<=total+size:
                    selected=imm_word(dst,value,q-total-1)
                total=total+size
            else:
                if at>=2:
                    row3=(desc>>(6+(at-2)*9))&511
                    op3=row3&7
                    a3=(row3>>3)&7
                    b3=(row3>>6)&7
                    dst3=reg(at)
                    if at==result:
                        dst3=0
                    if q==total+1:
                        selected=encode_op(op3,reg(a3),reg(b3),dst3)
                    total=total+1
        at=at+1
    if result==1 and ((known>>result)&1)==0:
        if q==total+1:
            selected=2852127712 | (1<<16)
        total=total+1
    if q==total+1:
        selected=3596551104
    total=total+1
    if q==0:
        return total
    if q>total:
        return 4294967295
    return selected
'''
# Independent literal review by exact ordinary ISA opcode constants, no host runtime per-op output.
assert [int(x) for x in ['2332033024','3405774848','2600500224','2315255808','2852126720','3388997632','2852127712','3596551104']]==[0x8b000000,0xcb000000,0x9b007c00,0x8a000000,0xaa000000,0xca000000,0xaa0003e0,0xd65f03c0]
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_a64_bounded_dag_compact_constant_planner','exports':['plan_word'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
