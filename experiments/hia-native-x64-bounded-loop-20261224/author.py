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
        return 2
    if i==0:
        return 1
    if i==1:
        return 2
    return 8

def calc_byte(op:u64,src:u64,i:u64)->u64:
    if op==3:
        if i==0:
            return rex(0,src)
        if i==1:
            return 15
        if i==2:
            return 175
        return modrm(0,src)
    if i==0:
        return rex(src,0)
    if i==1:
        if op==1:
            return 1
        if op==2:
            return 41
        if op==4:
            return 33
        if op==5:
            return 9
        return 49
    return modrm(src,0)

def loop_byte(abi:u64,op:u64,exponent:u64,q:u64)->u64:
    if (abi!=1 and abi!=2) or op==0 or op>6 or exponent>5:
        return 4294967295
    m=3
    if op==3:
        m=4
    size=22+m
    if q==0:
        return size
    if q>size:
        return 4294967295
    a=reg(abi,0)
    b=reg(abi,1)
    c=reg(abi,2)
    if q==1:
        return rex(a,10)
    if q==2:
        return 137
    if q==3:
        return modrm(a,10)
    if q==4:
        return 73
    if q==5:
        return 131
    if q==6:
        return 226
    if q==7:
        return (1<<exponent)-1
    if q==8:
        return rex(b,0)
    if q==9:
        return 137
    if q==10:
        return modrm(b,0)
    if q==11:
        return 77
    if q==12:
        return 133
    if q==13:
        return 210
    if q==14:
        return 116
    if q==15:
        return m+6
    if q<=15+m:
        return calc_byte(op,c,q-16)
    j=q-15-m
    if j==1:
        return 73
    if j==2:
        return 131
    if j==3:
        return 234
    if j==4:
        return 1
    if j==5:
        return 117
    if j==6:
        return 256-(m+6)
    return 195
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_x64_bounded_pure_loop','exports':['loop_byte'],'functions':functions}
(D/'loop.hepta').write_text(render_assembly(doc));p=assemble_program((D/'loop.hepta').read_bytes());(D/'planner.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
