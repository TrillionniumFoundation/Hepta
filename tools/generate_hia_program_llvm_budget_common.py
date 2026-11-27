"""Shared fixed layout for native Core resource graph and payload policies."""
from pathlib import Path
import ast
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_program_llvm_common as llvm
ROOT=Path(__file__).resolve().parents[1]
C=dict(WORK=128<<20,CTRL=24<<20,NONE=(1<<64)-1,MAX_NODES=262144,ARG_HEADER=64,
 ERROR=(24<<20),ERR_FN=(24<<20)+8,ERR_BLOCK=(24<<20)+16,ERR_ITEM=(24<<20)+24,
 VERSION=(24<<20)+32,FC=(24<<20)+40,BC=(24<<20)+48,FI=(24<<20)+56,BI=(24<<20)+64,
 WIDTH=(24<<20)+72,METRIC=(24<<20)+80,FM=(24<<20)+88,BM=(24<<20)+96,
 F_SORT=(24<<20)+4096,F_ORDER=(24<<20)+12288,F_DEG=(24<<20)+20480,F_QUEUE=(24<<20)+28672,
 B_SORT=(24<<20)+65536,B_ORDER=(24<<20)+98304,B_DEG=(24<<20)+131072,B_QUEUE=(24<<20)+163840,
 BROWS=(24<<20)+196608,FROWS=25<<20,META=26<<20,STATES=42<<20,HASH=74<<20,
 FMETRICS=80<<20,F_ADJ=112<<20,B_ADJ=113<<20,TMP=116<<20,
 GRAPH_MAGIC=int.from_bytes(b'HIABGQ01','little'),GRAPH_REPLY=int.from_bytes(b'HIABGR01','little'),
 GRAPH_DONE=int.from_bytes(b'HIABGD01','little'),DONE=(24<<20)+104)
REUSE={'get','put','word','kind','count','first','next','nth','text_equal','same','is_text','field','key_id','typecode','opcode','hash_text'}
COMMON=r'''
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

def fail(w:mutbuf,code:u64) -> u64:
    if get(w,ERROR)==0:
        put(w,ERROR,code)
    return 0

def fail_function(w:mutbuf,code:u64,fn:u64) -> u64:
    if get(w,ERROR)==0:
        put(w,ERR_FN,fn)
        put(w,ERROR,code)
    return 0

def text_less(w:mutbuf,a:u64,b:u64) -> u64:
    an=count(w,a)
    bn=count(w,b)
    ap=get(w,64+a*56+24)
    bp=get(w,64+b*56+24)
    i=0
    while i<an and i<bn:
        av=byte(w,ap+i)
        bv=byte(w,bp+i)
        if av!=bv:
            return choose(av<bv,1,0)
        i=i+1
    return choose(an<bn,1,0)

def rows_sorted(w:mutbuf,rows:u64,stride:u64,n:u64,sorted:u64) -> u64:
    i=0
    while i<n:
        j=i
        name=get(w,rows+i*stride+8)
        while j>0:
            previous=get(w,sorted+(j-1)*8)
            if text_less(w,name,get(w,rows+previous*stride+8))==0:
                put(w,sorted+j*8,i)
                j=0
            else:
                put(w,sorted+j*8,previous)
                j=j-1
                if j==0:
                    put(w,sorted,i)
        if i==0:
            put(w,sorted,i)
        i=i+1
    return 0

def locate(w:mutbuf,rows:u64,stride:u64,n:u64,sorted:u64,name:u64) -> u64:
    low=0
    high=n
    while low<high:
        mid=low+(high-low)//2
        index=get(w,sorted+mid*8)
        other=get(w,rows+index*stride+8)
        if text_equal(w,name,other)==1:
            return index
        if text_less(w,name,other)==1:
            high=mid
        else:
            low=mid+1
    return NONE

def edge(w:mutbuf,matrix:u64,n:u64,a:u64,b:u64) -> u64:
    bit=a*n+b
    return (byte(w,matrix+bit//8)>>(bit%8))&1

def add_edge(w:mutbuf,matrix:u64,n:u64,a:u64,b:u64) -> u64:
    bit=a*n+b
    p=matrix+bit//8
    store(w,p,byte(w,p)|(1<<(bit%8)))
    return 0

def topological(w:mutbuf,n:u64,sorted:u64,matrix:u64,degree:u64,queue:u64,order:u64) -> u64:
    zero(w,degree,n*8)
    i=0
    while i<n:
        j=0
        while j<n:
            if edge(w,matrix,n,i,j)!=0:
                put(w,degree+j*8,get(w,degree+j*8)+1)
            j=j+1
        i=i+1
    head=0
    tail=0
    i=0
    while i<n:
        index=get(w,sorted+i*8)
        if get(w,degree+index*8)==0:
            put(w,queue+tail*8,index)
            tail=tail+1
        i=i+1
    while head<tail:
        item=get(w,queue+head*8)
        put(w,order+head*8,item)
        head=head+1
        j=0
        while j<n:
            child=get(w,sorted+j*8)
            if edge(w,matrix,n,item,child)!=0:
                d=get(w,degree+child*8)-1
                put(w,degree+child*8,d)
                if d==0:
                    put(w,queue+tail*8,child)
                    tail=tail+1
            j=j+1
    return choose(tail==n,0,1)

def big_add_small(w:mutbuf,p:u64,value:u64,width:u64) -> u64:
    i=0
    carry=value
    while i<width and carry!=0:
        x=byte(w,p+i)+(carry&255)
        store(w,p+i,x&255)
        carry=(carry>>8)+(x>>8)
        i=i+1
    return carry

def big_add(w:mutbuf,d:u64,a:u64,width:u64) -> u64:
    i=0
    carry=0
    while i<width:
        x=byte(w,d+i)+byte(w,a+i)+carry
        store(w,d+i,x&255)
        carry=x>>8
        i=i+1
    return carry

def big_compare(w:mutbuf,a:u64,b:u64,width:u64) -> u64:
    i=width
    while i>0:
        i=i-1
        av=byte(w,a+i)
        bv=byte(w,b+i)
        if av!=bv:
            return choose(av<bv,0,2)
    return 1

def big_larger_small(w:mutbuf,a:u64,b:u64,width:u64) -> u64:
    i=width
    while i>8:
        i=i-1
        if byte(w,a+i)!=0:
            return 1
    return choose(get(w,a)>b,1,0)

def big_larger_input(s:readbuf,w:mutbuf,a:u64,p:u64,n:u64,width:u64) -> u64:
    while n>width:
        if byte(s,p+n-1)!=0:
            return 0
        n=n-1
    i=width
    while i>0:
        i=i-1
        av=byte(w,a+i)
        bv=0
        if i<n:
            bv=byte(s,p+i)
        if av!=bv:
            return choose(av>bv,1,0)
    return 0
'''
def source_helpers():
    nodes=ast.parse(llvm.helper_source()).body
    selected=[n for n in nodes if n.name in REUSE]
    assert {n.name for n in selected}==REUSE
    return ast.unparse(ast.Module(body=selected,type_ignores=[]))+'\n'+COMMON
def expand(source,entry):
    constants={**C,**{'K_'+name:1<<i for i,name in enumerate(llvm.KEYS)},**{'OP_'+name.replace('.','_'):i for i,name in enumerate(llvm.OP_NAMES,1)}}
    tree=ast.parse(source+'\n'+source_helpers())
    class E(ast.NodeTransformer):
        def visit_UnaryOp(self,n):
            n=self.generic_visit(n)
            if isinstance(n.op,ast.Invert):
                return ast.copy_location(ast.BinOp(left=n.operand,op=ast.BitXor(),right=ast.Constant((1<<64)-1)),n)
            return n
        def visit_Call(self,n):
            n=self.generic_visit(n)
            if isinstance(n.func,ast.Name) and n.func.id=='is_text'and len(n.args)==3:
                n.args=n.args[:2]+[ast.Constant(v)for v in llvm.packed(n.args[2].value)]
            return n
        def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n)if n.id in constants else n
    tree=ast.fix_missing_locations(E().visit(tree));nodes={n.name:n for n in tree.body}
    assert len(nodes)==len(tree.body)
    selected={entry};pending=[entry]
    while pending:
        name=pending.pop()
        for call in ast.walk(nodes[name]):
            if isinstance(call,ast.Call)and isinstance(call.func,ast.Name)and call.func.id in nodes and call.func.id not in selected:
                selected.add(call.func.id);pending.append(call.func.id)
    return ast.unparse(ast.Module(body=[nodes[entry]]+[n for n in tree.body if n.name in selected and n.name!=entry],type_ignores=[]))
def write_module(module,source,entry='main'):
    doc=llvm.document(expand(source,entry),module)
    f=len(doc['functions']);b=sum(len(x['blocks'])for x in doc['functions']);o=sum(len(y['ops'])for x in doc['functions']for y in x['blocks'])
    assert f<=128 and b<=1536 and o<=8192,(module,f,b,o)
    p=ROOT/'examples/hia_bootstrap'/(module+'.hepta');p.write_text(render_assembly(doc));print(module,p.stat().st_size,f,b,o,flush=True)
    return doc
