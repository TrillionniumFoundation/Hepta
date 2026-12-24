"""Detached minimal move-wide literal streaming A64 planner; static source qualification only."""
from pathlib import Path
import ast,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def valid_row(slot:u64,row:u64) -> u64:
    if (row>>15)!=0:
        return 0
    op=row&7
    a=(row>>3)&63
    b=(row>>9)&63
    if op==7:
        if a==0 and b==0:
            return 1
        return 0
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
    if (row&7)==7:
        return after^(1<<out)
    a=(row>>3)&63
    b=(row>>9)&63
    return (after^(1<<out))|(1<<a)|(1<<b)

def initial(q:u64) -> u64:
    if q==0:
        return 18014398509477952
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

def background_count(imm:u64,bg:u64)->u64:
    count=0
    i=0
    while i<4:
        if ((imm>>(16*i))&65535)!=bg:
            count=count+1
        i=i+1
    if count==0:
        return 1
    return count

def use_movn(imm:u64)->u64:
    if background_count(imm,65535)<background_count(imm,0):
        return 1
    return 0

def const_count(imm:u64)->u64:
    if use_movn(imm)==1:
        return background_count(imm,65535)
    return background_count(imm,0)

def const_word(imm:u64,dst:u64,q:u64)->u64:
    if dst>=18 or q>=const_count(imm):
        return 18446744073709551615
    mode=use_movn(imm)
    bg=0
    if mode==1:
        bg=65535
    if imm==0:
        return 0xd2800000|dst
    if imm==18446744073709551615:
        return 0x92800000|dst
    i=0
    count=0
    while i<4:
        lane=(imm>>(16*i))&65535
        if lane!=bg:
            if count==q:
                base=0xd2800000
                if count!=0:
                    base=0xf2800000
                elif mode==1:
                    base=0x92800000
                    lane=lane^65535
                return base|(i<<21)|(lane<<5)|dst
            count=count+1
        i=i+1
    return 18446744073709551615

def step(ctrl:u64,row:u64,imm:u64,lo:u64,hi:u64,after:u64,q:u64)->u64:
    if (ctrl>>12)!=0 or q>6:
        return 18446744073709551615
    op=row&7
    if op!=7 and imm!=0:
        return 18446744073709551615
    n=ctrl&63
    slot=(ctrl>>6)&63
    before=frontier(n,slot,row,after)
    if before==18446744073709551615:
        return 18446744073709551615
    seen=map_values(lo,hi,slot+1)
    if seen==18446744073709551615 or (before&(18446744073709551615^seen))!=0:
        return 18446744073709551615
    out=slot+1
    if ((after>>out)&1)==0:
        if q==0:
            return 0
        if q==1:
            return lo
        if q==2:
            return hi
        return 18446744073709551615
    ia=31
    ib=31
    dest=31
    if op!=7:
        aa=(row>>3)&63
        bb=(row>>9)&63
        ia=lookup(lo,hi,aa)
        ib=lookup(lo,hi,bb)
        if ia==31 or ib==31:
            return 18446744073709551615
        if ((after>>aa)&1)==0:
            dest=ia
        elif ((after>>bb)&1)==0:
            dest=ib
    if dest==31:
        i=0
        while i<18:
            v=get(lo,hi,i)
            if dest==31 and i!=ia and i!=ib:
                if v==63 or ((after>>v)&1)==0:
                    dest=i
            i=i+1
    if dest==31:
        return 18446744073709551615
    if q==0:
        if op==7:
            return const_count(imm)
        return 1
    if q>=3:
        if op==7:
            return const_word(imm,dest,q-3)
        if q==3:
            return encode_op(op,ia,ib,dest)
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
    if n==0 or n>32 or ret>n+1 or map_values(lo,hi,n+2)==18446744073709551615:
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
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_stream_literal_minimal_planner','exports':['frontier','initial','step','finish','const_count','const_word'],'functions':functions})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
