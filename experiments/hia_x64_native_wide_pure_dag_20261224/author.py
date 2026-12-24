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

def row(lo:u64,hi:u64,i:u64) -> u64:
    if i<5:
        return (lo>>(8+11*i))&2047
    return (hi>>(11*(i-5)))&2047

def needed(lo:u64,hi:u64,n:u64,ret:u64,live:u64,at:u64,v:u64) -> u64:
    if v==ret:
        return 1
    j=at
    while j<n:
        if ((live>>(j+2))&1)!=0:
            r=row(lo,hi,j)
            a=(r>>3)&15
            b=(r>>7)&15
            if a==v or b==v:
                return 1
        j=j+1
    return 0

def plan_byte(lo:u64,hi:u64,q:u64) -> u64:
    n=lo&15
    ret=(lo>>4)&15
    if n==0 or n>8 or ret>n+1:
        return 4294967295
    if n<=5:
        if (lo>>(8+11*n))!=0 or hi!=0:
            return 4294967295
    else:
        if (lo>>63)!=0 or (hi>>(11*(n-5)))!=0:
            return 4294967295
    k=0
    while k<n:
        r=row(lo,hi,k)
        op=r&7
        a=(r>>3)&15
        b=(r>>7)&15
        if op==0 or op>6 or a>=k+2 or b>=k+2:
            return 4294967295
        k=k+1
    live=1<<ret
    k=n
    while k>0:
        k=k-1
        if ((live>>(k+2))&1)!=0:
            r=row(lo,hi,k)
            live=live|(1<<((r>>3)&15))|(1<<((r>>7)&15))
    regmap=103
    total=0
    selected=4294967295
    at=0
    while at<n:
        if ((live>>(at+2))&1)!=0:
            r=row(lo,hi,at)
            op=r&7
            a=(r>>3)&15
            b=(r>>7)&15
            left=(regmap>>(4*a))&15
            right=(regmap>>(4*b))&15
            dst=15
            if needed(lo,hi,n,ret,live,at+1,a)==0:
                dst=left
            else:
                if op!=2 and needed(lo,hi,n,ret,live,at+1,b)==0:
                    dst=right
                    tmp=right
                    right=left
                    left=tmp
            if dst==15:
                occupied=0
                v=0
                while v<at+2:
                    if needed(lo,hi,n,ret,live,at,v)!=0:
                        occupied=occupied|(1<<((regmap>>(4*v))&15))
                    v=v+1
                i=0
                while i<9:
                    reg=slotreg(i)
                    if ((occupied>>reg)&1)==0 and dst==15:
                        dst=reg
                    i=i+1
            if dst==15:
                return 4294967295
            skip=0
            if dst==left:
                skip=3
            size=6-skip
            if op==3:
                size=7-skip
            if q>total and q<=total+size:
                selected=opbyte(op,left,right,dst,q-total-1+skip)
            total=total+size
            regmap=regmap|(dst<<(4*(at+2)))
        at=at+1
    rr=(regmap>>(4*ret))&15
    if rr!=0:
        if q==total+1:
            selected=rex(rr,0)
        if q==total+2:
            selected=137
        if q==total+3:
            selected=modrm(rr,0)
        total=total+3
    if q==total+1:
        selected=195
    total=total+1
    if q==0:
        return total
    if q>total:
        return 4294967295
    return selected

'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_x64_wide_dag_planner','exports':['plan_byte'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
