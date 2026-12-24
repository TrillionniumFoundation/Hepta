"""HIA-authored bounded pure result-alias plan, not general SSA optimizer."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def initial(q:u64)->u64:
    if q==0:
        return 16774792
    return 18446744073709551615

def get(state:u64,slot:u64)->u64:
    return (state>>(slot*3))&7

def valid_state(state:u64,upper:u64)->u64:
    if upper<4 or upper>8 or (state>>24)!=0:
        return 0
    i=0
    while i<8:
        x=get(state,i)
        if i<4:
            if x!=i:
                return 0
        elif i<upper:
            if x>4:
                return 0
        elif x!=7:
            return 0
        i=i+1
    return 1

def step(ctrl:u64,row:u64,state:u64)->u64:
    if (ctrl>>8)!=0 or (row>>20)!=0:
        return 18446744073709551615
    n=ctrl&15
    slot=(ctrl>>4)&15
    if n<1 or n>4 or slot<1 or slot>n:
        return 18446744073709551615
    upper=slot+3
    if valid_state(state,upper)==0:
        return 18446744073709551615
    op=row&15
    a=(row>>4)&15
    b=(row>>8)&15
    c=(row>>12)&15
    d=(row>>16)&15
    if a>=upper or b>=upper:
        return 18446744073709551615
    x=get(state,a)
    y=get(state,b)
    v=7
    if op==7 or op==8:
        if c>=upper or d>=upper:
            return 18446744073709551615
        t=get(state,c)
        f=get(state,d)
        if x==y:
            v=f
        elif t==f:
            v=t
        else:
            return 18446744073709551615
    elif op==2 or op==4 or op==5 or op==6:
        if c!=0 or d!=0 or x!=y:
            return 18446744073709551615
        if op==2 or op==6:
            v=4
        else:
            v=x
    else:
        return 18446744073709551615
    sh=3*upper
    return (state&(18446744073709551615^(7<<sh)))|(v<<sh)

def finish(n:u64,ret:u64,state:u64,q:u64)->u64:
    if n<1 or n>4 or ret>=n+4 or q>2 or valid_state(state,n+4)==0:
        return 18446744073709551615
    v=get(state,ret)
    if v==0:
        if q==0:
            return 1
        if q==1:
            return 3596551104
        return 18446744073709551615
    if q==0:
        return 2
    if q==2:
        return 3596551104
    if v==4:
        return 2854159328
    return 2852127712|(v<<16)
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_semantic_alias_planner','exports':['initial','step','finish'],'functions':fs})
if __name__=='__main__':
    Path(sys.argv[1]).write_text(render_assembly(document()))
