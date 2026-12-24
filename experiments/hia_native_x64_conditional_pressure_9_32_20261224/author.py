"""Separate explicit 9–32 row four-u64 pure conditional register stream native HIA planner."""
from pathlib import Path
import ast,sys,hashlib
CORE=Path(sys.argv[1]).resolve();PRIOR=Path(sys.argv[2]).resolve();OUT=Path(sys.argv[3]);sys.path.insert(0,str(CORE))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
# Reuse original #1715 explicit HIA author scalar helpers, exact function bodies.
prior=PRIOR.read_text();module=ast.parse(prior);text=next(x.value.value for x in module.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in x.targets))
prior_nodes=ast.parse(text).body;names_required=('rex','modrm','opbyte','slotreg','lookup','map_valid');common='\n\n'.join(ast.get_source_segment(text,next(x for x in prior_nodes if x.name==name)) for name in names_required)
SOURCE=common+'''

def valid_width(n:u64,slot:u64)->u64:
    if n<9 or n>32 or slot==0 or slot>n:
        return 0
    return 1

def row_word(n:u64,slot:u64,op:u64,a:u64,b:u64,c:u64,d:u64)->u64:
    if valid_width(n,slot)==0 or op==0 or op>8 or a>=slot+3 or b>=slot+3:
        return 0
    if op<=6:
        if c!=0 or d!=0:
            return 0
    else:
        if c>=slot+3 or d>=slot+3:
            return 0
    return op|(a<<4)|(b<<10)|(c<<16)|(d<<22)

def row_valid(n:u64,slot:u64,row:u64)->u64:
    if row==0 or row>>28!=0:
        return 0
    op=row&15
    a=(row>>4)&63
    b=(row>>10)&63
    c=(row>>16)&63
    d=(row>>22)&63
    if row_word(n,slot,op,a,b,c,d)!=row:
        return 0
    return 1

def frontier(n:u64,slot:u64,row:u64,after:u64)->u64:
    if valid_width(n,slot)==0 or row_valid(n,slot,row)==0:
        return 18446744073709551615
    if (after>>(slot+4))!=0:
        return 18446744073709551615
    out=slot+3
    if ((after>>out)&1)==0:
        return after
    op=row&15
    a=(row>>4)&63
    b=(row>>10)&63
    m=(after^(1<<out))|(1<<a)|(1<<b)
    if op>=7:
        c=(row>>16)&63
        d=(row>>22)&63
        m=m|(1<<c)|(1<<d)
    return m

def budget_ok(budget:u64)->u64:
    if budget==7 or budget==9:
        return 1
    return 0

def initial(budget:u64)->u64:
    if budget_ok(budget)==0:
        return 18446744073709551615
    m=0
    i=0
    while i<9:
        v=63
        if i==4:
            v=0
        if i==3:
            v=1
        if i==2:
            v=2
        if i==1:
            v=3
        m=m|(v<<(6*i))
        i=i+1
    return m

def budget_map_valid(m:u64,upper:u64,budget:u64)->u64:
    if budget_ok(budget)==0 or map_valid(m,upper)==0:
        return 0
    if budget==7 and (((m>>42)&63)!=63 or ((m>>48)&63)!=63):
        return 0
    return 1

def condbyte(op:u64,a:u64,b:u64,init:u64,src:u64,dst:u64,invert:u64,i:u64)->u64:
    if i==0:
        return rex(b,a)
    if i==1:
        return 57
    if i==2:
        return modrm(b,a)
    j=i-3
    if dst!=init:
        if j==0:
            return rex(init,dst)
        if j==1:
            return 137
        if j==2:
            return modrm(init,dst)
        j=j-3
    if j==0:
        return rex(dst,src)
    if j==1:
        return 15
    if j==2:
        if op==7:
            return 66+invert
        return 76+invert
    return modrm(dst,src)

def step(ctrl:u64,row:u64,m:u64,after:u64,q:u64)->u64:
    if (ctrl>>16)!=0:
        return 18446744073709551615
    n=ctrl&63
    slot=(ctrl>>6)&63
    budget=(ctrl>>12)&15
    before=frontier(n,slot,row,after)
    if before==18446744073709551615 or budget_map_valid(m,slot+3,budget)==0:
        return 18446744073709551615
    v=0
    while v<slot+3:
        if ((before>>v)&1)!=0 and lookup(m,v)==15:
            return 18446744073709551615
        v=v+1
    out=slot+3
    if ((after>>out)&1)==0:
        if q==0 or q==257:
            return 0
        if q==256:
            return m
        return 18446744073709551615
    op=row&15
    a=(row>>4)&63
    b=(row>>10)&63
    ia=lookup(m,a)
    ib=lookup(m,b)
    if ia==15 or ib==15:
        return 18446744073709551615
    left=slotreg(ia)
    right=slotreg(ib)
    dest=15
    strat=0
    init=0
    src=0
    invert=0
    if op<=6:
        if ((after>>a)&1)==0:
            dest=ia
            strat=1
        else:
            if op!=2 and ((after>>b)&1)==0:
                dest=ib
                tmp=left
                left=right
                right=tmp
                strat=2
        if dest==15:
            i=0
            while i<budget:
                v=(m>>(6*i))&63
                if dest==15 and i!=ia and i!=ib:
                    if v==63 or ((after>>v)&1)==0:
                        dest=i
                        strat=3
                i=i+1
    else:
        c=(row>>16)&63
        d=(row>>22)&63
        ic=lookup(m,c)
        id=lookup(m,d)
        if ic==15 or id==15:
            return 18446744073709551615
        init=slotreg(id)
        src=slotreg(ic)
        if ((after>>d)&1)==0:
            dest=id
            strat=4
        else:
            if ((after>>c)&1)==0:
                dest=ic
                init=slotreg(ic)
                src=slotreg(id)
                invert=1
                strat=5
        if dest==15:
            i=0
            while i<budget:
                v=(m>>(6*i))&63
                if dest==15 and i!=ic and i!=id:
                    if v==63 or ((after>>v)&1)==0:
                        dest=i
                        strat=6
                i=i+1
    if dest==15:
        return 18446744073709551615
    dst=slotreg(dest)
    if q==256:
        mask=63<<(6*dest)
        return (m&(18446744073709551615^mask))|(out<<(6*dest))
    if q==257:
        return strat
    if op<=6:
        skip=0
        if dst==left:
            skip=3
        size=6-skip
        if op==3:
            size=7-skip
        if q==0:
            return size
        if q>size:
            return 18446744073709551615
        return opbyte(op,left,right,dst,q-1+skip)
    size=7
    if dst!=init:
        size=10
    if q==0:
        return size
    if q>size:
        return 18446744073709551615
    return condbyte(op,left,right,init,src,dst,invert,q-1)

def finish(n:u64,ret:u64,budget:u64,m:u64,q:u64)->u64:
    if n<9 or n>32 or ret>n+3 or budget_map_valid(m,n+4,budget)==0:
        return 18446744073709551615
    slot=lookup(m,ret)
    if slot==15 or slot>=budget:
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
doc={'schema':'hepta.hia.program.v8','module':'pure_x64_conditional_pressure_9_32_planner','exports':['row_word','frontier','initial','step','finish'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256, 'source',hashlib.sha256(OUT.read_bytes()).hexdigest())
