"""Separate native bounded pure four-arg conditional DAG x64 byte planner."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def reg(v:u64) -> u64:
    if v==0:
        return 7
    if v==1:
        return 6
    if v==2:
        return 2
    if v==3:
        return 1
    if v==4:
        return 0
    if v==5:
        return 8
    return 9

def rex(r:u64,b:u64) -> u64:
    return 72+((r>>3)*4)+(b>>3)

def modrm(r:u64,b:u64) -> u64:
    return 192+((r&7)*8)+(b&7)

def binary(op:u64,left:u64,right:u64,dst:u64,i:u64) -> u64:
    if i==0:
        return rex(left,dst)
    if i==1:
        return 137
    if i==2:
        return modrm(left,dst)
    if op==3:
        if i==3:
            return rex(dst,right)
        if i==4:
            return 15
        if i==5:
            return 175
        return modrm(dst,right)
    if i==3:
        return rex(right,dst)
    if i==5:
        return modrm(right,dst)
    if op==1:
        return 1
    if op==2:
        return 41
    if op==4:
        return 33
    if op==5:
        return 9
    return 49

def conditional(op:u64,a:u64,b:u64,c:u64,d:u64,dst:u64,i:u64) -> u64:
    if i==0:
        return rex(d,dst)
    if i==1:
        return 137
    if i==2:
        return modrm(d,dst)
    if i==3:
        return rex(b,a)
    if i==4:
        return 57
    if i==5:
        return modrm(b,a)
    if i==6:
        return rex(dst,c)
    if i==7:
        return 15
    if i==8:
        if op==7:
            return 66
        return 76
    return modrm(dst,c)

def plan_byte(desc:u64,q:u64) -> u64:
    count=desc&3
    result=(desc>>2)&7
    if count==0 or result>count+3:
        return 4294967295
    if (desc>>(5+count*16))!=0:
        return 4294967295
    at=0
    total=0
    selected=4294967295
    while at<count:
        row=(desc>>(5+at*16))&65535
        op=row&15
        a=(row>>4)&7
        b=(row>>7)&7
        c=(row>>10)&7
        d=(row>>13)&7
        if op==0 or op>8 or a>=at+4 or b>=at+4:
            return 4294967295
        size=6
        if op<=6:
            if c!=0 or d!=0:
                return 4294967295
            if op==3:
                size=7
            if q>total and q<=total+size:
                selected=binary(op,reg(a),reg(b),reg(at+4),q-total-1)
        else:
            if c>=at+4 or d>=at+4:
                return 4294967295
            size=10
            if q>total and q<=total+size:
                selected=conditional(op,reg(a),reg(b),reg(c),reg(d),reg(at+4),q-total-1)
        total=total+size
        at=at+1
    retreg=reg(result)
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
doc={'schema':'hepta.hia.program.v8','module':'pure_x64_bounded_conditional_dag_planner','exports':['plan_byte'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
