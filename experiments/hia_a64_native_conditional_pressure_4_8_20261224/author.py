"""Detached native A64 conditional 4–8 typed-row planner, explicit 7/9 registers."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,sys,hashlib,json
from pathlib import Path
from custody import source_guard,owner_guard
CORE,OUT=map(Path,sys.argv[1:3]);identity=source_guard(CORE)
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def physical(i:u64)->u64:
    if i<4:
        return i
    return i+5

def encode_arith(op:u64,a:u64,b:u64,d:u64)->u64:
    raw=0
    if op==1:
        raw=2332033024
    if op==2:
        raw=3405774848
    if op==3:
        raw=2600500224
    if op==4:
        raw=2315255808
    if op==5:
        raw=2852126720
    if op==6:
        raw=3388997632
    return raw|(b<<16)|(a<<5)|d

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
    if b==7 or b==9:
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
        if q==0:
            return 0
        if q==256:
            return m
        return 18446744073709551615
    op=row&15
    a=(row>>4)&15
    b=(row>>8)&15
    c=(row>>12)&15
    d=(row>>16)&15
    ia=lookup(m,budget,a)
    ib=lookup(m,budget,b)
    ic=15
    id=15
    if ia==15 or ib==15:
        return 18446744073709551615
    if op>=7:
        ic=lookup(m,budget,c)
        id=lookup(m,budget,d)
        if ic==15 or id==15:
            return 18446744073709551615
    dst=15
    if ((after>>a)&1)==0:
        dst=ia
    else:
        if ((after>>b)&1)==0:
            dst=ib
    if op>=7 and dst==15:
        if ((after>>c)&1)==0:
            dst=ic
        else:
            if ((after>>d)&1)==0:
                dst=id
    if dst==15:
        i=0
        while i<budget:
            v=(m>>(4*i))&15
            if dst==15:
                if v==15 or ((after>>v)&1)==0:
                    dst=i
            i=i+1
    if dst==15:
        return 18446744073709551615
    if q==0:
        if op<7:
            return 1
        return 2
    if q==256:
        mask=15<<(4*dst)
        return (m&(18446744073709551615^mask))|(out<<(4*dst))
    if op<7:
        if q==1:
            return encode_arith(op,physical(ia),physical(ib),physical(dst))
        return 18446744073709551615
    if q==1:
        return 3942645791|(physical(ib)<<16)|(physical(ia)<<5)
    if q==2:
        cond=3
        if op==8:
            cond=11
        return 2592079872|(physical(id)<<16)|(cond<<12)|(physical(ic)<<5)|physical(dst)
    return 18446744073709551615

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
            return 3596551104
        return 18446744073709551615
    if q==0:
        return 2
    if q==1:
        return 2852127712|(reg<<16)
    if q==2:
        return 3596551104
    return 18446744073709551615
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes}
types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_a64_pressure_conditional_4_8','exports':['row_word','frontier','initial','step','finish'],'functions':functions}
assert not OUT.exists();raw=render_assembly(doc).encode();OUT.write_bytes(raw);p=assemble_program(raw)
owner_guard();assert source_guard(CORE)==identity
print(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':p.sha256,'source_identity':identity},sort_keys=True))
