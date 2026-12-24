"""Detached native Microsoft x64 conditional 4–8 typed-row true-leaf planner."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,sys,hashlib,json
from pathlib import Path
from custody import source_guard,owner_guard
CORE,OUT=map(Path,sys.argv[1:3]);identity=source_guard(CORE)
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def physical(i:u64)->u64:
    if i==0:
        return 1
    if i==1:
        return 2
    if i==2:
        return 8
    if i==3:
        return 9
    if i==4:
        return 0
    if i==5:
        return 10
    return 11

def rex(r:u64,b:u64) -> u64:
    return 72+((r>>3)*4)+(b>>3)

def modrm(r:u64,b:u64) -> u64:
    return 192+((r&7)*8)+(b&7)

def binary(op:u64,left:u64,right:u64,dst:u64,i:u64) -> u64:
    if i==0:
        return rex(left,dst)
    if i==1:
        return 137
    if i==2:
        return modrm(left,dst)
    if op==3:
        if i==3:
            return rex(dst,right)
        if i==4:
            return 15
        if i==5:
            return 175
        return modrm(dst,right)
    if i==3:
        return rex(right,dst)
    if i==5:
        return modrm(right,dst)
    if op==1:
        return 1
    if op==2:
        return 41
    if op==4:
        return 33
    if op==5:
        return 9
    return 49

def row_word(slot:u64,op:u64,a:u64,b:u64,c:u64,d:u64)->u64:
    if slot<1 or slot>8 or op<1 or op>8:
        return 18446744073709551615
    if a>=slot+3 or b>=slot+3:
        return 18446744073709551615
    if op<7:
        if c!=0 or d!=0:
            return 18446744073709551615
    else:
        if c>=slot+3 or d>=slot+3:
            return 18446744073709551615
    return op|(a<<4)|(b<<8)|(c<<12)|(d<<16)

def row_valid(slot:u64,row:u64)->u64:
    if row>>20!=0:
        return 0
    if row_word(slot,row&15,(row>>4)&15,(row>>8)&15,(row>>12)&15,(row>>16)&15)!=row:
        return 0
    return 1

def frontier(n:u64,slot:u64,row:u64,after:u64)->u64:
    if n<4 or n>8 or slot<1 or slot>n:
        return 18446744073709551615
    if row_valid(slot,row)==0 or after>>(slot+4)!=0:
        return 18446744073709551615
    out=slot+3
    if ((after>>out)&1)==0:
        return after
    result=after^(1<<out)
    op=row&15
    result=result|(1<<((row>>4)&15))|(1<<((row>>8)&15))
    if op>=7:
        result=result|(1<<((row>>12)&15))|(1<<((row>>16)&15))
    return result

def budget_valid(b:u64)->u64:
    if b==7:
        return 1
    return 0

def map_valid(m:u64,b:u64,upper:u64)->u64:
    if budget_valid(b)==0:
        return 0
    if m>>(4*b)!=0:
        return 0
    seen=0
    i=0
    while i<b:
        v=(m>>(4*i))&15
        if v!=15:
            if v>=upper or ((seen>>v)&1)!=0:
                return 0
            seen=seen|(1<<v)
        i=i+1
    return 1

def lookup(m:u64,b:u64,v:u64)->u64:
    i=0
    while i<b:
        if ((m>>(4*i))&15)==v:
            return i
        i=i+1
    return 15

def initial(b:u64)->u64:
    if budget_valid(b)==0:
        return 18446744073709551615
    m=0
    i=0
    while i<b:
        v=15
        if i<4:
            v=i
        m=m|(v<<(4*i))
        i=i+1
    return m

def condbyte(op:u64,a:u64,b:u64,init:u64,src:u64,dst:u64,invert:u64,i:u64)->u64:
    if i==0:
        return rex(b,a)
    if i==1:
        return 57
    if i==2:
        return modrm(b,a)
    j=i-3
    if dst!=init:
        if j==0:
            return rex(init,dst)
        if j==1:
            return 137
        if j==2:
            return modrm(init,dst)
        j=j-3
    if j==0:
        return rex(dst,src)
    if j==1:
        return 15
    if j==2:
        if op==7:
            return 66+invert
        return 76+invert
    return modrm(dst,src)

def step(ctrl:u64,row:u64,m:u64,after:u64,q:u64)->u64:
    if ctrl>>12!=0:
        return 18446744073709551615
    n=ctrl&15
    slot=(ctrl>>4)&15
    budget=(ctrl>>8)&15
    before=frontier(n,slot,row,after)
    if before==18446744073709551615 or map_valid(m,budget,slot+3)==0:
        return 18446744073709551615
    v=0
    while v<slot+3:
        if ((before>>v)&1)!=0 and lookup(m,budget,v)==15:
            return 18446744073709551615
        v=v+1
    out=slot+3
    if ((after>>out)&1)==0:
        if q==0 or q==257:
            return 0
        if q==256:
            return m
        return 18446744073709551615
    op=row&15
    a=(row>>4)&15
    b=(row>>8)&15
    ia=lookup(m,budget,a)
    ib=lookup(m,budget,b)
    if ia==15 or ib==15:
        return 18446744073709551615
    left=physical(ia)
    right=physical(ib)
    dst=15
    strat=0
    init=0
    src=0
    invert=0
    if op<=6:
        if ((after>>a)&1)==0:
            dst=ia
            strat=1
        else:
            if op!=2 and ((after>>b)&1)==0:
                dst=ib
                tmp=left
                left=right
                right=tmp
                strat=2
        if dst==15:
            i=0
            while i<budget:
                v=(m>>(4*i))&15
                if dst==15 and i!=ia and i!=ib:
                    if v==15 or ((after>>v)&1)==0:
                        dst=i
                        strat=3
                i=i+1
    else:
        c=(row>>12)&15
        d=(row>>16)&15
        ic=lookup(m,budget,c)
        id=lookup(m,budget,d)
        if ic==15 or id==15:
            return 18446744073709551615
        init=physical(id)
        src=physical(ic)
        if ((after>>d)&1)==0:
            dst=id
            strat=4
        else:
            if ((after>>c)&1)==0:
                dst=ic
                init=physical(ic)
                src=physical(id)
                invert=1
                strat=5
        if dst==15:
            i=0
            while i<budget:
                v=(m>>(4*i))&15
                if dst==15 and i!=ic and i!=id:
                    if v==15 or ((after>>v)&1)==0:
                        dst=i
                        strat=6
                i=i+1
    if dst==15:
        return 18446744073709551615
    reg=physical(dst)
    if q==256:
        mask=15<<(4*dst)
        return (m&(18446744073709551615^mask))|(out<<(4*dst))
    if q==257:
        return strat
    if op<=6:
        skip=0
        if reg==left:
            skip=3
        size=6-skip
        if op==3:
            size=7-skip
        if q==0:
            return size
        if q>size:
            return 18446744073709551615
        return binary(op,left,right,reg,q-1+skip)
    size=7
    if reg!=init:
        size=10
    if q==0:
        return size
    if q>size:
        return 18446744073709551615
    return condbyte(op,left,right,init,src,reg,invert,q-1)

def finish(n:u64,ret:u64,budget:u64,m:u64,q:u64)->u64:
    if n<4 or n>8 or ret>=n+4 or map_valid(m,budget,n+4)==0:
        return 18446744073709551615
    i=lookup(m,budget,ret)
    if i==15:
        return 18446744073709551615
    reg=physical(i)
    if reg==0:
        if q==0:
            return 1
        if q==1:
            return 195
        return 18446744073709551615
    if q==0:
        return 4
    if q==1:
        return rex(reg,0)
    if q==2:
        return 137
    if q==3:
        return modrm(reg,0)
    if q==4:
        return 195
    return 18446744073709551615
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes}
types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_win64_pressure_conditional_4_8','exports':['row_word','frontier','initial','step','finish'],'functions':functions}
assert not OUT.exists();raw=render_assembly(doc).encode();OUT.write_bytes(raw);p=assemble_program(raw)
owner_guard();assert source_guard(CORE)==identity
print(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':p.sha256,'source_identity':identity},sort_keys=True))
