"""Author explicit pure bounded two-param SSA DAG byte planner in HIA."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def reg(v:u64) -> u64:
    if v == 0:
        return 7
    if v == 1:
        return 6
    if v == 2:
        return 0
    if v == 3:
        return 1
    if v == 4:
        return 2
    return 8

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

def value_at(i:u64,v0:u64,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> u64:
    if i == 0:
        return v0
    if i == 1:
        return v1
    if i == 2:
        return v2
    if i == 3:
        return v3
    if i == 4:
        return v4
    return v5

def fold(op:u64,a:u64,b:u64) -> u64:
    if op == 1:
        return a+b
    if op == 2:
        return a-b
    if op == 3:
        return a*b
    if op == 4:
        return a&b
    if op == 5:
        return a|b
    return a^b

def imm_len(dst:u64,v:u64) -> u64:
    if v==0:
        return 2+(dst>>3)
    if v<=4294967295:
        return 5+(dst>>3)
    if v>=18446744071562067968:
        return 7
    return 10

def immediate(dst:u64,v:u64,i:u64) -> u64:
    high=dst>>3
    if v==0:
        if high!=0:
            if i==0:
                return 69
            i=i-1
        if i==0:
            return 49
        return modrm(dst,dst)
    if v<=4294967295:
        if high!=0:
            if i==0:
                return 65
            i=i-1
        if i==0:
            return 184+(dst&7)
        return (v>>((i-1)*8))&255
    if v>=18446744071562067968:
        if i==0:
            return 72+high
        if i==1:
            return 199
        if i==2:
            return modrm(0,dst)
        return (v>>((i-3)*8))&255
    if i==0:
        return 72+high
    if i==1:
        return 184+(dst&7)
    return (v >> ((i-2)*8)) & 255

def plan_byte(desc:u64,mode:u64,lit_a:u64,lit_b:u64,q:u64) -> u64:
    count=desc&7
    result=(desc>>3)&7
    if count==0 or count>4 or result>count+1 or mode>3:
        return 4294967295
    if ((mode&1)==0 and lit_a!=0) or ((mode&2)==0 and lit_b!=0):
        return 4294967295
    if (desc>>(6+count*9))!=0:
        return 4294967295
    known=mode
    v0=lit_a
    v1=lit_b
    v2=0
    v3=0
    v4=0
    v5=0
    at=0
    while at<count:
        row=(desc>>(6+at*9))&511
        op=row&7
        a=(row>>3)&7
        b=(row>>6)&7
        if op==0 or op>6 or a>=at+2 or b>=at+2:
            return 4294967295
        if ((known>>a)&1)!=0 and ((known>>b)&1)!=0:
            x=value_at(a,v0,v1,v2,v3,v4,v5)
            y=value_at(b,v0,v1,v2,v3,v4,v5)
            r=fold(op,x,y)
            known=known | (1<<(at+2))
            if at==0:
                v2=r
            if at==1:
                v3=r
            if at==2:
                v4=r
            if at==3:
                v5=r
        at=at+1
    live=1<<result
    j=count
    while j>0:
        idx=j-1
        if ((live>>(idx+2))&1)!=0 and ((known>>(idx+2))&1)==0:
            row2=(desc>>(6+idx*9))&511
            xa=(row2>>3)&7
            xb=(row2>>6)&7
            live=live | (1<<xa) | (1<<xb)
        j=j-1
    total=0
    selected=4294967295
    at=0
    while at<count+2:
        if ((live>>at)&1)!=0:
            if ((known>>at)&1)!=0:
                value=value_at(at,v0,v1,v2,v3,v4,v5)
                dst=reg(at)
                if at==result:
                    dst=0
                ilen=imm_len(dst,value)
                if q>total and q<=total+ilen:
                    selected=immediate(dst,value,q-total-1)
                total=total+ilen
            else:
                if at>=2:
                    row3=(desc>>(6+(at-2)*9))&511
                    op3=row3&7
                    a3=(row3>>3)&7
                    b3=(row3>>6)&7
                    size=6
                    if op3==3:
                        size=7
                    if q>total and q<=total+size:
                        selected=opbyte(op3,reg(a3),reg(b3),reg(at),q-total-1)
                    total=total+size
        at=at+1
    retreg=reg(result)
    if ((known>>result)&1)!=0:
        retreg=0
    if retreg!=0:
        if q==total+1:
            selected=rex(retreg,0)
        if q==total+2:
            selected=137
        if q==total+3:
            selected=modrm(retreg,0)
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
doc={'schema':'hepta.hia.program.v8','module':'pure_x64_bounded_dag_compact_constant_planner','exports':['plan_byte'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
