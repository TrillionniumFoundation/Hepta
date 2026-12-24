"""Detached four-param conditional row20 A64 stream planner; static source only."""
from pathlib import Path
import ast,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def valid_row(slot:u64,row:u64)->u64:
    if (row>>20)!=0:
        return 0
    op=row&15
    a=(row>>4)&15
    b=(row>>8)&15
    c=(row>>12)&15
    d=(row>>16)&15
    if op<1 or op>8 or a>=slot+3 or b>=slot+3:
        return 0
    if op<=6:
        if c!=0 or d!=0:
            return 0
    elif c>=slot+3 or d>=slot+3:
        return 0
    return 1

def frontier(n:u64,slot:u64,row:u64,after:u64)->u64:
    if n<4 or n>8 or slot==0 or slot>n:
        return 18446744073709551615
    if (after>>(slot+4))!=0 or valid_row(slot,row)==0:
        return 18446744073709551615
    out=slot+3
    if ((after>>out)&1)==0:
        return after
    a=(row>>4)&15
    b=(row>>8)&15
    v=(after^(1<<out))|(1<<a)|(1<<b)
    if (row&15)>=7:
        v=v|(1<<((row>>12)&15))|(1<<((row>>16)&15))
    return v

def initial(q:u64)->u64:
    if q==0:
        return 18014398493499456
    if q==1:
        return 18014398509481983
    return 18446744073709551615

def get(lo:u64,hi:u64,i:u64) -> u64:
    if i<9:
        return (lo>>(6*i))&63
    return (hi>>(6*(i-9)))&63

def lookup(lo:u64,hi:u64,v:u64) -> u64:
    i=0
    while i<18:
        if get(lo,hi,i)==v:
            return i
        i=i+1
    return 31

def map_values(lo:u64,hi:u64,upper:u64) -> u64:
    if (lo>>54)!=0 or (hi>>54)!=0:
        return 18446744073709551615
    seen=0
    i=0
    while i<18:
        v=get(lo,hi,i)
        if v!=63:
            if v>=upper or ((seen>>v)&1)!=0:
                return 18446744073709551615
            seen=seen|(1<<v)
        i=i+1
    return seen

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

def step(ctrl:u64,row:u64,lo:u64,hi:u64,after:u64,q:u64)->u64:
    if (ctrl>>8)!=0 or q>4:
        return 18446744073709551615
    n=ctrl&15
    slot=(ctrl>>4)&15
    before=frontier(n,slot,row,after)
    if before==18446744073709551615:
        return 18446744073709551615
    seen=map_values(lo,hi,slot+3)
    if seen==18446744073709551615 or (before&(18446744073709551615^seen))!=0:
        return 18446744073709551615
    out=slot+3
    if ((after>>out)&1)==0:
        if q==0:
            return 0
        if q==1:
            return lo
        if q==2:
            return hi
        return 18446744073709551615
    op=row&15
    ia=lookup(lo,hi,(row>>4)&15)
    ib=lookup(lo,hi,(row>>8)&15)
    ic=31
    id=31
    if ia==31 or ib==31:
        return 18446744073709551615
    if op>=7:
        ic=lookup(lo,hi,(row>>12)&15)
        id=lookup(lo,hi,(row>>16)&15)
        if ic==31 or id==31:
            return 18446744073709551615
    dest=31
    i=0
    while i<18:
        v=get(lo,hi,i)
        if dest==31 and (v==63 or ((after>>v)&1)==0):
            dest=i
        i=i+1
    if dest==31:
        return 18446744073709551615
    if q==0:
        if op>=7:
            return 2
        return 1
    if q==3:
        if op>=7:
            return 0xeb00001f|(ib<<16)|(ia<<5)
        return encode_op(op,ia,ib,dest)
    if q==4:
        if op==7:
            return 0x9a800000|(id<<16)|(3<<12)|(ic<<5)|dest
        if op==8:
            return 0x9a800000|(id<<16)|(11<<12)|(ic<<5)|dest
        return 18446744073709551615
    if dest<9:
        if q==2:
            return hi
        sh=6*dest
        return (lo&(18446744073709551615^(63<<sh)))|(out<<sh)
    if q==1:
        return lo
    sh=6*(dest-9)
    return (hi&(18446744073709551615^(63<<sh)))|(out<<sh)

def finish(n:u64,ret:u64,lo:u64,hi:u64,q:u64) -> u64:
    if n<4 or n>8 or ret>n+3 or map_values(lo,hi,n+4)==18446744073709551615:
        return 18446744073709551615
    r=lookup(lo,hi,ret)
    if r==31:
        return 18446744073709551615
    if r==0:
        if q==0:
            return 1
        if q==1:
            return 3596551104
        return 18446744073709551615
    if q==0:
        return 2
    if q==1:
        return 2852127712|(r<<16)
    if q==2:
        return 3596551104
    return 18446744073709551615
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_conditional_stream_planner','exports':['frontier','initial','step','finish'],'functions':functions})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
