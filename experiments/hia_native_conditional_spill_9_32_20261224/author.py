"""Author explicit native pure 9–32 conditional scratch/register-home spill planner."""
from pathlib import Path
import ast,sys
CORE,COND,STACK,REG,OUT=map(Path,sys.argv[1:6]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
def text(path):
 n=next(x.value for x in ast.parse(path.read_text()).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in x.targets))
 return ast.literal_eval(n.right if isinstance(n,ast.BinOp) else n)
def pick(s,key):return ast.get_source_segment(s,next(x for x in ast.parse(s).body if x.name==key))
cond=text(COND);stack=text(STACK);reg=text(REG)
SOURCE='\n\n'.join(pick(cond,k) for k in ('valid_width','row_word','row_valid','frontier'))+'\n\n'+'\n\n'.join(pick(stack,k) for k in ('dispbyte','frame_byte'))+'\n\n'+'\n\n'.join(pick(reg,k) for k in ('rex','modrm','opbyte'))+'''
def frame_size(n:u64)->u64:
    if n<9 or n>32:
        return 0
    return ((n+5)>>1)*16

def access_r(reg:u64,store:u64,off:u64,i:u64)->u64:
    if i==0:
        if reg>=8:
            return 76
        return 72
    if i==1:
        if store==1:
            return 137
        return 139
    if i==2:
        return 132|((reg&7)<<3)
    if i==3:
        return 36
    return dispbyte(off,i-4)

def move(src:u64,dst:u64,i:u64)->u64:
    if i==0:
        return rex(src,dst)
    if i==1:
        return 137
    return modrm(src,dst)

def preg(i:u64)->u64:
    if i==0:
        return 7
    if i==1:
        return 6
    return i+6

def initial(n:u64,q:u64)->u64:
    if frame_size(n)==0:
        return 18446744073709551615
    if q==0:
        return 0|(1<<6)|(2<<12)|(3<<18)|(63<<24)|(63<<30)
    if q==1:
        return 0
    return 18446744073709551615

def begin(n:u64,q:u64)->u64:
    frame=frame_size(n)
    if frame==0 or q>13:
        return 18446744073709551615
    if q==0:
        return 13
    if q<=7:
        return frame_byte(1,frame,q-1)
    if q<=10:
        return move(2,8,q-8)
    return move(1,9,q-11)

def look(m:u64,v:u64)->u64:
    i=0
    while i<6:
        if ((m>>(6*i))&63)==v:
            return i
        i=i+1
    return 15

def state_valid(m:u64,home:u64,upper:u64)->u64:
    if upper>36 or m>>36!=0 or home>>upper!=0:
        return 0
    seen=0
    i=0
    while i<6:
        v=(m>>(6*i))&63
        if v!=63:
            if v>=upper or ((seen>>v)&1)!=0:
                return 0
            seen=seen|(1<<v)
        i=i+1
    return 1

def cover(m:u64,home:u64,need:u64,upper:u64)->u64:
    if state_valid(m,home,upper)==0 or need>>upper!=0:
        return 0
    i=0
    while i<upper:
        if ((need>>i)&1)!=0:
            if look(m,i)==15 and ((home>>i)&1)==0:
                return 0
        i=i+1
    return 1

def choose_victim(m:u64,home:u64,after:u64)->u64:
    i=0
    while i<6:
        v=(m>>(6*i))&63
        if v==63 or ((after>>v)&1)==0:
            return i
        i=i+1
    i=0
    while i<6:
        v=(m>>(6*i))&63
        if ((home>>v)&1)!=0:
            return i
        i=i+1
    return 0

def isspill(m:u64,v:u64)->u64:
    if look(m,v)==15:
        return 1
    return 0

def argreg(m:u64,v:u64,scratch:u64)->u64:
    i=look(m,v)
    if i==15:
        return scratch
    return preg(i)

def copylen(m:u64,v:u64)->u64:
    if look(m,v)==15:
        return 8
    return 3

def copybyte(m:u64,v:u64,dst:u64,i:u64)->u64:
    a=look(m,v)
    if a==15:
        return access_r(dst,0,v*8,i)
    return move(preg(a),dst,i)

def cmpbyte(a:u64,b:u64,i:u64)->u64:
    if i==0:
        return rex(b,a)
    if i==1:
        return 57
    return modrm(b,a)

def cmovbyte(op:u64,src:u64,i:u64)->u64:
    if i==0:
        return rex(0,src)
    if i==1:
        return 15
    if i==2:
        if op==7:
            return 66
        return 76
    return modrm(0,src)

def arithlen(op:u64,m:u64,a:u64,b:u64)->u64:
    k=3
    if op==3:
        k=4
    return copylen(m,a)+8*isspill(m,b)+k

def arithbyte(op:u64,m:u64,a:u64,b:u64,i:u64)->u64:
    la=copylen(m,a)
    if i<la:
        return copybyte(m,a,0,i)
    j=i-la
    lb=8*isspill(m,b)
    if j<lb:
        return access_r(1,0,b*8,j)
    return opbyte(op,0,argreg(m,b,1),0,j-lb+3)

def condlen(m:u64,a:u64,b:u64,c:u64,d:u64)->u64:
    return 8*isspill(m,a)+8*isspill(m,b)+3+copylen(m,d)+8*isspill(m,c)+4

def condpart(op:u64,m:u64,a:u64,b:u64,c:u64,d:u64,i:u64)->u64:
    la=8*isspill(m,a)
    if i<la:
        return access_r(1,0,a*8,i)
    j=i-la
    lb=8*isspill(m,b)
    if j<lb:
        return access_r(2,0,b*8,j)
    k=j-lb
    if k<3:
        return cmpbyte(argreg(m,a,1),argreg(m,b,2),k)
    l=k-3
    ld=copylen(m,d)
    if l<ld:
        return copybyte(m,d,0,l)
    u=l-ld
    lc=8*isspill(m,c)
    if u<lc:
        return access_r(1,0,c*8,u)
    return cmovbyte(op,argreg(m,c,1),u-lc)

def step(ctrl:u64,row:u64,m:u64,home:u64,after:u64,q:u64)->u64:
    if ctrl>>12!=0:
        return 18446744073709551615
    n=ctrl&63
    slot=(ctrl>>6)&63
    before=frontier(n,slot,row,after)
    if before==18446744073709551615 or cover(m,home,before,slot+3)==0:
        return 18446744073709551615
    out=slot+3
    if ((after>>out)&1)==0:
        if q==0 or q==258 or q==259:
            return 0
        if q==256:
            return m
        if q==257:
            return home
        return 18446744073709551615
    dest=choose_victim(m,home,after)
    victim=(m>>(6*dest))&63
    spill=0
    if victim!=63 and ((after>>victim)&1)!=0 and ((home>>victim)&1)==0:
        spill=1
    nh=home
    if spill==1:
        nh=home|(1<<victim)
    nm=(m&(18446744073709551615^(63<<(6*dest))))|(out<<(6*dest))
    if cover(nm,nh,after,slot+4)==0:
        return 18446744073709551615
    if q==256:
        return nm
    if q==257:
        return nh
    if q==258:
        return 1+dest+8*spill
    op=row&15
    a=(row>>4)&63
    b=(row>>10)&63
    c=(row>>16)&63
    d=(row>>22)&63
    k=0
    mem=0
    if op<=6:
        k=arithlen(op,m,a,b)
        mem=isspill(m,a)+isspill(m,b)+spill
    else:
        k=condlen(m,a,b,c,d)
        mem=isspill(m,a)+isspill(m,b)+isspill(m,c)+isspill(m,d)+spill
    if q==259:
        return mem
    size=k+8*spill+3
    if q==0:
        return size
    if q>size:
        return 18446744073709551615
    i=q-1
    if i<k:
        if op<=6:
            return arithbyte(op,m,a,b,i)
        return condpart(op,m,a,b,c,d,i)
    j=i-k
    if j<8*spill:
        return access_r(preg(dest),1,victim*8,j)
    return move(0,preg(dest),j-8*spill)

def finish(n:u64,ret:u64,m:u64,home:u64,q:u64)->u64:
    frame=frame_size(n)
    if frame==0 or ret>=n+4 or cover(m,home,1<<ret,n+4)==0:
        return 18446744073709551615
    k=copylen(m,ret)
    size=k+8
    if q==0:
        return size
    if q==259:
        return isspill(m,ret)
    if q>size:
        return 18446744073709551615
    if q<=k:
        return copybyte(m,ret,0,q-1)
    if q<=k+7:
        return frame_byte(0,frame,q-k-1)
    return 195
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'explicit_sysv_x64_conditional_spill_9_32','exports':['row_word','frontier','frame_size','initial','begin','step','finish'],'functions':functions}
OUT.write_text(render_assembly(doc));print(assemble_program(OUT.read_bytes()).sha256)
