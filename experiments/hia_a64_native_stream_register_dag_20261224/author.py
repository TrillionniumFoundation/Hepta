"""Author explicit pure AArch64 32-op streaming nine-register planner in HIA."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
import ast,sys,os,hashlib,json,subprocess
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
assert subprocess.check_output(["git","-C",str(CORE),"rev-parse","HEAD","HEAD^{tree}"],timeout=10).decode().splitlines()==["5eeb378bf008d70921eef9cae3702146a9a755a6","ac8903994ea8e0fb5646b56dea26416c9cecf88b"]
assert hashlib.sha256((CORE/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()).hexdigest()=="44adb9b08d025712a4a17048790dd91bfde4b32c753c00b89dcd3e6847d555f2"
assert not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ)
from hepta.hia_native_helpers import native_helpers_scope_active
from hepta.hia_producer_scope_state import COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE
assert not native_helpers_scope_active() and all(x.get() is None for x in (COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def slotreg(i:u64) -> u64:
    if i<2:
        return i
    return i+7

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

def valid_row(slot:u64,row:u64) -> u64:
    if (row>>15)!=0:
        return 0
    op=row&7
    a=(row>>3)&63
    b=(row>>9)&63
    if op==0 or op>6 or a>=slot+1 or b>=slot+1:
        return 0
    return 1

def frontier(n:u64,slot:u64,row:u64,after:u64) -> u64:
    if n==0 or n>32 or slot==0 or slot>n:
        return 18446744073709551615
    if (after>>(slot+2))!=0 or valid_row(slot,row)==0:
        return 18446744073709551615
    out=slot+1
    if ((after>>out)&1)==0:
        return after
    a=(row>>3)&63
    b=(row>>9)&63
    return (after^(1<<out))|(1<<a)|(1<<b)

def initial() -> u64:
    m=0
    i=0
    while i<9:
        v=63
        if i<2:
            v=i
        m=m|(v<<(6*i))
        i=i+1
    return m

def lookup(m:u64,v:u64) -> u64:
    i=0
    while i<9:
        if ((m>>(6*i))&63)==v:
            return i
        i=i+1
    return 15

def map_valid(m:u64,upper:u64) -> u64:
    if (m>>54)!=0:
        return 0
    seen=0
    i=0
    while i<9:
        v=(m>>(6*i))&63
        if v!=63:
            if v>=upper or ((seen>>v)&1)!=0:
                return 0
            seen=seen|(1<<v)
        i=i+1
    return 1

def step(ctrl:u64,row:u64,m:u64,after:u64,q:u64) -> u64:
    if (ctrl>>12)!=0:
        return 18446744073709551615
    n=ctrl&63
    slot=(ctrl>>6)&63
    before=frontier(n,slot,row,after)
    if before==18446744073709551615 or map_valid(m,slot+1)==0:
        return 18446744073709551615
    v=0
    while v<slot+1:
        if ((before>>v)&1)!=0 and lookup(m,v)==15:
            return 18446744073709551615
        v=v+1
    out=slot+1
    if ((after>>out)&1)==0:
        if q==0:
            return 0
        if q==256:
            return m
        return 18446744073709551615
    op=row&7
    a=(row>>3)&63
    b=(row>>9)&63
    ia=lookup(m,a)
    ib=lookup(m,b)
    if ia==15 or ib==15:
        return 18446744073709551615
    dest=15
    if ((after>>a)&1)==0:
        dest=ia
    else:
        if ((after>>b)&1)==0:
            dest=ib
    if dest==15:
        i=0
        while i<9:
            v=(m>>(6*i))&63
            if dest==15 and i!=ia and i!=ib:
                if v==63 or ((after>>v)&1)==0:
                    dest=i
            i=i+1
    if dest==15:
        return 18446744073709551615
    if q==0:
        return 1
    if q==256:
        mask=63<<(6*dest)
        return (m&(18446744073709551615^mask))|(out<<(6*dest))
    if q==1:
        return encode_op(op,slotreg(ia),slotreg(ib),slotreg(dest))
    return 18446744073709551615

def finish(n:u64,ret:u64,m:u64,q:u64) -> u64:
    if n==0 or n>32 or ret>n+1 or map_valid(m,n+2)==0:
        return 18446744073709551615
    slot=lookup(m,ret)
    if slot==15:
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
nodes=ast.parse(SOURCE).body
names={n.name:n.name for n in nodes}
types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
total=total_scalar_functions(nodes);functions=[]
for n in nodes:
    b=Builder(n,names,types,total);b.statements(n.body)
    functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_a64_stream_register_planner','exports':['frontier','initial','step','finish'],'functions':functions}
raw=render_assembly(doc).encode();assert not OUT.exists()
OUT.write_bytes(raw);p=assemble_program(raw);print(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':p.sha256},sort_keys=True))
