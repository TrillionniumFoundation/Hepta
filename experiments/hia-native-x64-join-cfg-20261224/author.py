from pathlib import Path
import ast,sys
CORE,COMMON,D=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
raw=next(ast.literal_eval(n.value) for n in ast.parse(COMMON.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in n.targets))
SOURCE='\n\n'.join(ast.get_source_segment(raw,next(n for n in ast.parse(raw).body if n.name==k)) for k in ('rex','modrm'))+'''
def reg(abi:u64,i:u64)->u64:
    if abi==1:
        if i==0:
            return 7
        if i==1:
            return 6
        if i==2:
            return 2
        return 1
    if i==0:
        return 1
    if i==1:
        return 2
    if i==2:
        return 8
    return 9

def arm_size(op:u64)->u64:
    if op==0:
        return 4
    if op==3:
        return 8
    return 7

def arm_byte(abi:u64,op:u64,a:u64,b:u64,i:u64)->u64:
    ar=reg(abi,a)
    br=reg(abi,b)
    size=arm_size(op)
    if i==size-1:
        return 195
    if i==0:
        return rex(ar,0)
    if i==1:
        return 137
    if i==2:
        return modrm(ar,0)
    if op==3:
        if i==3:
            return rex(0,br)
        if i==4:
            return 15
        if i==5:
            return 175
        return modrm(0,br)
    if i==3:
        return rex(br,0)
    if i==4:
        if op==1:
            return 1
        if op==2:
            return 41
        if op==4:
            return 33
        if op==5:
            return 9
        return 49
    return modrm(br,0)

def join_byte(abi:u64,desc:u64,q:u64)->u64:
    if (abi!=1 and abi!=2) or (desc>>25)!=0:
        return 4294967295
    kind=desc&3
    ca=(desc>>2)&3
    cb=(desc>>4)&3
    top=(desc>>6)&7
    ta=(desc>>9)&3
    tb=(desc>>11)&3
    fop=(desc>>13)&7
    fa=(desc>>16)&3
    fb=(desc>>18)&3
    jop=(desc>>20)&7
    ja=(desc>>23)&3
    if kind==3 or top>6 or fop>6 or jop>6 or (top==0 and tb!=0) or (fop==0 and fb!=0) or (jop==0 and ja!=0):
        return 4294967295
    ts=arm_size(top)-1
    fs=arm_size(fop)-1
    js=arm_size(jop)-3
    size=5+ts+2+fs+js
    if q==0:
        return size
    if q>size:
        return 4294967295
    a=reg(abi,ca)
    b=reg(abi,cb)
    if q==1:
        return rex(b,a)
    if q==2:
        return 57
    if q==3:
        return modrm(b,a)
    if q==4:
        if kind==0:
            return 117
        if kind==1:
            return 115
        return 125
    if q==5:
        return ts+2
    if q<=5+ts:
        return arm_byte(abi,top,ta,tb,q-6)
    if q==6+ts:
        return 235
    if q==7+ts:
        return fs
    if q<=7+ts+fs:
        return arm_byte(abi,fop,fa,fb,q-8-ts)
    return arm_byte(abi,jop,0,ja,q-8-ts-fs+3)
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_x64_pure_join_cfg','exports':['join_byte'],'functions':functions}
(D/'join.hepta').write_text(render_assembly(doc));p=assemble_program((D/'join.hepta').read_bytes());(D/'planner.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
