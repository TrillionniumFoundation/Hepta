"""Author explicit pure bounded two-param SSA DAG byte planner in HIA."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def rex(r:u64, b:u64) -> u64:
    return 72 + ((r >> 3) * 4) + (b >> 3)

def modrm(r:u64, b:u64) -> u64:
    return 192 + ((r & 7) * 8) + (b & 7)

def opbyte(op:u64, left:u64, right:u64, dst:u64, i:u64) -> u64:
    if i == 0:
        return rex(left,dst)
    if i == 1:
        return 137
    if i == 2:
        return modrm(left,dst)
    if op == 3:
        if i == 3:
            return rex(dst,right)
        if i == 4:
            return 15
        if i == 5:
            return 175
        return modrm(dst,right)
    if i == 3:
        return rex(right,dst)
    if i == 5:
        return modrm(right,dst)
    if op == 1:
        return 1
    if op == 2:
        return 41
    if op == 4:
        return 33
    if op == 5:
        return 9
    return 49



def slotreg(i:u64) -> u64:
    if i==0:
        return 0
    if i==1:
        return 1
    if i==2:
        return 2
    if i==3:
        return 6
    if i==4:
        return 7
    if i==5:
        return 8
    if i==6:
        return 9
    if i==7:
        return 10
    return 11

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
        if i==4:
            v=0
        if i==3:
            v=1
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
    left=slotreg(ia)
    right=slotreg(ib)
    dest=15
    if ((after>>a)&1)==0:
        dest=ia
    else:
        if op!=2 and ((after>>b)&1)==0:
            dest=ib
            tmp=left
            left=right
            right=tmp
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
    dst=slotreg(dest)
    skip=0
    if dst==left:
        skip=3
    size=6-skip
    if op==3:
        size=7-skip
    if q==0:
        return size
    if q==256:
        mask=(63<<(6*dest))
        return (m&(18446744073709551615^mask))|(out<<(6*dest))
    if q>size:
        return 18446744073709551615
    return opbyte(op,left,right,dst,q-1+skip)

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
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_x64_stream_register_planner','exports':['frontier','initial','step','finish'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
