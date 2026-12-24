"""Native HIA exact closed scalar-body alias-layout plan only, no serializer/loader."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def initial(q:u64)->u64:
    if q==0:
        return 1048575
    return 18446744073709551615

def key(n:u64,w0:u64,w1:u64)->u64:
    if n==1 and w0==0xd65f03c0 and w1==0:
        return 0
    if n!=2 or w1!=0xd65f03c0:
        return 7
    if w0==0xaa0103e0:
        return 1
    if w0==0xaa0203e0:
        return 2
    if w0==0xaa0303e0:
        return 3
    if w0==0xaa1f03e0:
        return 4
    return 7

def span_words(k:u64)->u64:
    if k==0:
        return 1
    return 2

def occupied(state:u64)->u64:
    if (state>>20)!=0:
        return 18446744073709551615
    used=0
    count=0
    i=0
    while i<5:
        off=(state>>(i*4))&15
        if off!=15:
            n=span_words(i)
            if off+n>9:
                return 18446744073709551615
            bits=((1<<n)-1)<<off
            if (used&bits)!=0:
                return 18446744073709551615
            used=used|bits
            count=count+n
        i=i+1
    if used!=(1<<count)-1:
        return 18446744073709551615
    return count

def step(n:u64,w0:u64,w1:u64,state:u64,q:u64)->u64:
    k=key(n,w0,w1)
    count=occupied(state)
    if k==7 or count==18446744073709551615 or q>3:
        return 18446744073709551615
    sh=k*4
    off=(state>>sh)&15
    if off!=15:
        if q==0:
            return state
        if q==1:
            return off*4
        if q==2:
            return 0
        return count*4
    if count+n>9:
        return 18446744073709551615
    if q==0:
        return (state&(18446744073709551615^(15<<sh)))|(count<<sh)
    if q==1:
        return count*4
    if q==2:
        return 1
    return (count+n)*4
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_identical_code_alias_layout','exports':['initial','step'],'functions':fs})
if __name__=='__main__':
    Path(sys.argv[1]).write_text(render_assembly(document()))
