"""Fixed native arithmetic for the public resource analysis."""
from pathlib import Path
import ast
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_program_llvm_common import document, OP_NAMES
ROOT=Path(__file__).resolve().parents[1]
C=dict(NONE=(1<<64)-1, MAGIC=int.from_bytes(b'HIABSK01','little'), REPLY=int.from_bytes(b'HIABSKR1','little'), A=0,B=96,D=192,RANGE=288,RES=384,TEMP=480)
COMMON=r'''
def get(w:mutbuf,p:u64) -> u64:
    return word_load(w,p)

def put(w:mutbuf,p:u64,v:u64) -> u64:
    word_store(w,p,v)
    return 0

def word(s:readbuf,p:u64) -> u64:
    return word_load(s,p)

def zero(w:mutbuf,p:u64,n:u64) -> u64:
    i=0
    while i<n:
        store(w,p+i,0)
        i=i+1
    return 0

def copy(w:mutbuf,d:u64,p:u64,n:u64) -> u64:
    i=0
    while i<n:
        store(w,d+i,byte(w,p+i))
        i=i+1
    return 0

def wide(w:mutbuf,p:u64,sign:u64,lo:u64,hi:u64) -> u64:
    put(w,p,choose(lo==0 and hi==0,0,sign))
    put(w,p+8,lo)
    put(w,p+16,hi)
    return 0

def absolute_compare(w:mutbuf,a:u64,b:u64) -> u64:
    ah=get(w,a+16)
    bh=get(w,b+16)
    al=get(w,a+8)
    bl=get(w,b+8)
    if ah<bh or (ah==bh and al<bl):
        return 0
    if ah==bh and al==bl:
        return 1
    return 2

def compare(w:mutbuf,a:u64,b:u64) -> u64:
    sa=get(w,a)
    sb=get(w,b)
    if sa!=sb:
        return choose(sa==1,0,2)
    c=absolute_compare(w,a,b)
    if sa==1:
        return 2-c
    return c

def negative(w:mutbuf,d:u64,a:u64) -> u64:
    return wide(w,d,1-get(w,a),get(w,a+8),get(w,a+16))

def plus(w:mutbuf,d:u64,a:u64,b:u64) -> u64:
    al=get(w,a+8)
    ah=get(w,a+16)
    bl=get(w,b+8)
    bh=get(w,b+16)
    sa=get(w,a)
    sb=get(w,b)
    if sa==sb:
        lo=al+bl
        return wide(w,d,sa,lo,ah+bh+choose(lo<al,1,0))
    c=absolute_compare(w,a,b)
    if c==1:
        return wide(w,d,0,0,0)
    if c==2:
        return wide(w,d,sa,al-bl,ah-bh-choose(al<bl,1,0))
    return wide(w,d,sb,bl-al,bh-ah-choose(bl<al,1,0))

def minus(w:mutbuf,d:u64,a:u64,b:u64) -> u64:
    negative(w,800,b)
    return plus(w,d,a,800)

def multiply(w:mutbuf,d:u64,a:u64,b:u64) -> u64:
    av=get(w,a+8)
    bv=get(w,b+8)
    a0=av&4294967295
    a1=av>>32
    b0=bv&4294967295
    b1=bv>>32
    x=a0*b0
    mid=(x>>32)+a1*b0
    lowmid=mid&4294967295
    high=mid>>32
    mid=lowmid+a0*b1
    lo=((mid&4294967295)<<32)|(x&4294967295)
    hi=a1*b1+high+(mid>>32)
    return wide(w,d,get(w,a)^get(w,b),lo,hi)

def bits(t:u64) -> u64:
    if t==1 or t==2:
        return 8
    if t==3 or t==4:
        return 16
    if t==5 or t==6:
        return 32
    if t>=7 and t<=10:
        return 64
    return 0

def signed(t:u64) -> u64:
    return choose(t==1 or t==3 or t==5 or t==7 or t==9,1,0)

def type_range(w:mutbuf,t:u64) -> u64:
    n=bits(t)
    if n==0:
        return 0
    put(w,RANGE,1)
    top=NONE
    if n<64:
        top=(1<<n)-1
    wide(w,RANGE+8,0,0,0)
    if signed(t)==1:
        top=(1<<(n-1))-1
        wide(w,RANGE+8,1,top+1,0)
    wide(w,RANGE+32,0,top,0)
    return n

def exact(w:mutbuf,p:u64) -> u64:
    return choose(get(w,p)==1 and compare(w,p+8,p+32)==1,1,0)

def fits(w:mutbuf,p:u64) -> u64:
    return choose(get(w,p)==1 and compare(w,p+8,p+32)!=2 and compare(w,p+8,RANGE+8)!=0 and compare(w,p+32,RANGE+32)!=2,1,0)

def wrap(w:mutbuf,d:u64,p:u64,t:u64) -> u64:
    mask=NONE
    n=bits(t)
    if n<64:
        mask=(1<<n)-1
    v=get(w,p+8)
    if get(w,p)==1:
        v=0-v
    v=v&mask
    if signed(t)==1 and (v>>(n-1))!=0:
        return wide(w,d,1,((~v)&mask)+1,0)
    return wide(w,d,0,v,0)

def set_boolean(w:mutbuf,d:u64,v:u64) -> u64:
    zero(w,d,64)
    put(w,d,2)
    put(w,d+56,v)
    return 0

def span(w:mutbuf,d:u64,lo:u64,hi:u64) -> u64:
    copy(w,d+8,lo,24)
    copy(w,d+32,hi,24)
    put(w,d,1)
    return 0

def exact_span(w:mutbuf,d:u64,p:u64) -> u64:
    return span(w,d,p,p)

def join(w:mutbuf,d:u64,a:u64,b:u64) -> u64:
    if get(w,a)==2 and get(w,b)==2 and get(w,a+56)==get(w,b+56):
        return set_boolean(w,d,get(w,a+56))
    if get(w,a)!=1 or get(w,b)!=1:
        return 0
    low=a+8
    high=a+32
    if compare(w,b+8,low)==0:
        low=b+8
    if compare(w,b+32,high)==2:
        high=b+32
    return span(w,d,low,high)

def endpoints(w:mutbuf) -> u64:
    low=512
    high=512
    i=1
    while i<4:
        p=512+i*32
        if compare(w,p,low)==0:
            low=p
        if compare(w,p,high)==2:
            high=p
        i=i+1
    return span(w,RES,low,high)

def load_record(s:readbuf,w:mutbuf,d:u64,p:u64) -> u64:
    i=0
    while i<64:
        store(w,d+i,byte(s,p+i))
        i=i+1
    k=get(w,d)
    if k>2:
        return 1
    if k==1:
        if get(w,d+8)>1 or get(w,d+32)>1 or get(w,d+24)!=0 or get(w,d+48)!=0:
            return 1
        if (get(w,d+8)==1 and get(w,d+16)==0) or (get(w,d+32)==1 and get(w,d+40)==0):
            return 1
        if compare(w,d+8,d+32)==2:
            return 1
    if k==2 and get(w,d+56)>1:
        return 1
    return 0
'''
def expand(source,entry):
    constants={**C,**{'OP_'+name.replace('.','_'):i for i,name in enumerate(OP_NAMES,1)}}
    tree=ast.parse(source+'\n'+COMMON)
    class E(ast.NodeTransformer):
        def visit_UnaryOp(self,n):
            n=self.generic_visit(n)
            if isinstance(n.op,ast.Invert):
                return ast.copy_location(ast.BinOp(left=n.operand,op=ast.BitXor(),right=ast.Constant((1<<64)-1)),n)
            return n
        def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n) if n.id in constants else n
    tree=ast.fix_missing_locations(E().visit(tree))
    nodes={n.name:n for n in tree.body}
    assert len(nodes)==len(tree.body)
    selected={entry};pending=[entry]
    while pending:
        n=pending.pop()
        for call in ast.walk(nodes[n]):
            if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id in nodes and call.func.id not in selected:
                selected.add(call.func.id);pending.append(call.func.id)
    ordered=[nodes[entry]]+[n for n in tree.body if n.name in selected and n.name!=entry]
    return ast.unparse(ast.Module(body=ordered,type_ignores=[]))
def write_module(module,source,entry='main'):
    doc=document(expand(source,entry),module)
    f=len(doc['functions']);b=sum(len(x['blocks']) for x in doc['functions']);o=sum(len(y['ops']) for x in doc['functions'] for y in x['blocks'])
    assert f<=128 and b<=1536 and o<=8192,(module,f,b,o)
    p=ROOT/'examples/hia_bootstrap'/(module+'.hepta')
    p.write_text(render_assembly(doc));print(module,p.stat().st_size,f,b,o,flush=True)
    return doc
