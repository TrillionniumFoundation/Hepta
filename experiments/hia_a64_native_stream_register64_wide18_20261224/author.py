"""Author separate 33–64-op A64 streaming two-word frontier and eighteen-slot map in native HIA."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
import ast,sys,hashlib,json
from custody import source_guard,owner_guard
CORE,OUT=map(Path,sys.argv[1:3]);identity=source_guard(CORE)
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def slotreg(i:u64) -> u64:
    return i

def encode_op(op:u64,a:u64,b:u64,dst:u64) -> u64:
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
    return raw|(b<<16)|(a<<5)|dst

def has(lo:u64,hi:u64,v:u64) -> u64:
    if v<64:
        return (lo>>v)&1
    return (hi>>(v-64))&1

def mask_valid(lo:u64,hi:u64,upper:u64) -> u64:
    if upper<64:
        if hi!=0 or (lo>>upper)!=0:
            return 0
    else:
        if (hi>>(upper-64))!=0:
            return 0
    return 1

def valid_row(slot:u64,row:u64) -> u64:
    if (row>>17)!=0:
        return 0
    op=row&7
    a=(row>>3)&127
    b=(row>>10)&127
    if op==0 or op>6 or a>=slot+1 or b>=slot+1:
        return 0
    return 1

def frontier(n:u64,slot:u64,row:u64,lo:u64,hi:u64,q:u64) -> u64:
    if n<33 or n>64 or slot==0 or slot>n or q>2:
        return 18446744073709551615
    if mask_valid(lo,hi,slot+2)==0 or valid_row(slot,row)==0:
        return 18446744073709551615
    if q==0:
        return 0
    out=slot+1
    if has(lo,hi,out)==0:
        if q==1:
            return lo
        return hi
    a=(row>>3)&127
    b=(row>>10)&127
    if out<64:
        lo=lo^(1<<out)
    else:
        hi=hi^(1<<(out-64))
    if a<64:
        lo=lo|(1<<a)
    else:
        hi=hi|(1<<(a-64))
    if b<64:
        lo=lo|(1<<b)
    else:
        hi=hi|(1<<(b-64))
    if q==1:
        return lo
    return hi

def initial(q:u64) -> u64:
    if q>1:
        return 18446744073709551615
    m=0
    i=0
    while i<9:
        v=127
        if q==0 and i<2:
            v=i
        m=m|(v<<(7*i))
        i=i+1
    return m

def map_at(mlo:u64,mhi:u64,i:u64) -> u64:
    if i<9:
        return (mlo>>(7*i))&127
    return (mhi>>(7*(i-9)))&127

def lookup(mlo:u64,mhi:u64,v:u64) -> u64:
    i=0
    while i<18:
        if map_at(mlo,mhi,i)==v:
            return i
        i=i+1
    return 31

def map_valid(mlo:u64,mhi:u64,upper:u64) -> u64:
    if (mlo>>63)!=0 or (mhi>>63)!=0:
        return 0
    seenlo=0
    seenhi=0
    i=0
    while i<18:
        v=map_at(mlo,mhi,i)
        if v!=127:
            if v>=upper:
                return 0
            if has(seenlo,seenhi,v)!=0:
                return 0
            if v<64:
                seenlo=seenlo|(1<<v)
            else:
                seenhi=seenhi|(1<<(v-64))
        i=i+1
    return 1

def step(ctrl:u64,row:u64,mlo:u64,mhi:u64,lo:u64,hi:u64) -> u64:
    if (ctrl>>23)!=0:
        return 18446744073709551615
    n=ctrl&127
    slot=(ctrl>>7)&127
    q=ctrl>>14
    if q!=0 and q!=1 and q!=256 and q!=257:
        return 18446744073709551615
    if frontier(n,slot,row,lo,hi,0)!=0 or map_valid(mlo,mhi,slot+1)==0:
        return 18446744073709551615
    beforelo=frontier(n,slot,row,lo,hi,1)
    beforehi=frontier(n,slot,row,lo,hi,2)
    v=0
    while v<slot+1:
        if has(beforelo,beforehi,v)!=0 and lookup(mlo,mhi,v)==31:
            return 18446744073709551615
        v=v+1
    out=slot+1
    if has(lo,hi,out)==0:
        if q==0:
            return 0
        if q==256:
            return mlo
        if q==257:
            return mhi
        return 18446744073709551615
    op=row&7
    a=(row>>3)&127
    b=(row>>10)&127
    ia=lookup(mlo,mhi,a)
    ib=lookup(mlo,mhi,b)
    if ia==31 or ib==31:
        return 18446744073709551615
    dest=31
    if has(lo,hi,a)==0:
        dest=ia
    else:
        if has(lo,hi,b)==0:
            dest=ib
    if dest==31:
        i=0
        while i<18:
            v=map_at(mlo,mhi,i)
            if dest==31 and i!=ia and i!=ib:
                if v==127:
                    dest=i
                else:
                    if has(lo,hi,v)==0:
                        dest=i
            i=i+1
    if dest==31:
        return 18446744073709551615
    if q==0:
        return 1
    if q==256:
        if dest>=9:
            return mlo
        mask=127<<(7*dest)
        return (mlo&(18446744073709551615^mask))|(out<<(7*dest))
    if q==257:
        if dest<9:
            return mhi
        mask=127<<(7*(dest-9))
        return (mhi&(18446744073709551615^mask))|(out<<(7*(dest-9)))
    return encode_op(op,slotreg(ia),slotreg(ib),slotreg(dest))

def finish(n:u64,ret:u64,mlo:u64,mhi:u64,q:u64) -> u64:
    if n<33 or n>64 or ret>n+1 or map_valid(mlo,mhi,n+2)==0:
        return 18446744073709551615
    slot=lookup(mlo,mhi,ret)
    if slot==31:
        return 18446744073709551615
    reg=slotreg(slot)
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
    b=Builder(n,names,types,total);b.statements(n.body)
    functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_a64_long_stream_register18_planner','exports':['frontier','initial','step','finish'],'functions':functions}
raw=render_assembly(doc).encode();assert not OUT.exists();OUT.write_bytes(raw);p=assemble_program(raw)
owner_guard();assert source_guard(CORE)==identity
print(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':p.sha256,'selected_source_identity':identity},sort_keys=True))
