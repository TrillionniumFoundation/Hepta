"""Author explicit pure bounded two-param SSA DAG byte planner in HIA."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''

def u64byte(v:u64,i:u64) -> u64:
    return (v>>(8*i))&255

def coff_byte(total:u64,namelen:u64,q:u64) -> u64:
    if total==0 or total>16384 or namelen==0 or namelen>128:
        return 18446744073709551615
    sym=(60+total+3)&18446744073709551612
    strings=sym+18
    strsize=4
    if namelen>8:
        strsize=5+namelen
    length=strings+strsize
    if q==0:
        return length
    if q>length:
        return 18446744073709551615
    i=q-1
    if i==0:
        return 100
    if i==1:
        return 134
    if i==2 or i==12:
        return 1
    if i>=8 and i<12:
        return u64byte(sym,i-8)
    if i>=20 and i<25:
        if i==20:
            return 46
        if i==21 or i==24:
            return 116
        if i==22:
            return 101
        return 120
    if i>=36 and i<40:
        return u64byte(total,i-36)
    if i==40:
        return 60
    if i>=56 and i<60:
        return u64byte(1615855648,i-56)
    if i>=60 and i<60+total:
        return (1<<32)|(i-60)
    if i>=sym and i<strings:
        j=i-sym
        if j<8:
            if namelen<=8:
                if j<namelen:
                    return (2<<32)|j
                return 0
            if j==4:
                return 4
            return 0
        if j==12:
            return 1
        if j==14:
            return 32
        if j==16:
            return 2
        return 0
    if i>=strings:
        j=i-strings
        if j<4:
            return u64byte(strsize,j)
        if j<4+namelen:
            return (2<<32)|(j-4)
        return 0
    return 0

def letter(c:u64) -> u64:
    if (c>=65 and c<=90) or (c>=97 and c<=122) or c==95:
        return 1
    return 0

def namechar(c:u64,index:u64) -> u64:
    if letter(c)==1:
        return 1
    if index!=0 and c>=48 and c<=57:
        return 1
    return 0

def name_emit(len:u64,index:u64,raw:u64) -> u64:
    if len==0 or len>128 or index>len:
        return 18446744073709551615
    if index==len:
        if raw==256:
            return 0
        return 18446744073709551615
    if namechar(raw,index)==0:
        return 18446744073709551615
    return raw


'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'native_win64_coff_leaf_container','exports':['coff_byte','name_emit'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
