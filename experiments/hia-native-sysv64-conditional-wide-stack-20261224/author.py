from pathlib import Path
import ast,sys
CORE,COND,STACK,D=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
cond=next(n.value.right.value for n in ast.parse(COND.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in n.targets))
stack=next(ast.literal_eval(n.value) for n in ast.parse(STACK.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in n.targets))
def extract(s,key):return ast.get_source_segment(s,next(n for n in ast.parse(s).body if n.name==key))
SOURCE='\n\n'.join(extract(cond,k) for k in ('valid_width','row_word','row_valid','frontier'))+'\n\n'+'\n\n'.join(extract(stack,k) for k in ('dispbyte','frame_byte','calc_byte'))+'''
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

def emit_part(n:u64,ret:u64,slot:u64,row:u64,after:u64,q:u64)->u64:
    frame=frame_size(n)
    if frame==0 or ret>=n+4 or slot>n+1:
        return 4294967295
    if slot==0:
        if row!=0 or q>39:
            return 4294967295
        if q==0:
            return 39
        if q<=7:
            return frame_byte(1,frame,q-1)
        if q<=15:
            return access_r(7,1,0,q-8)
        if q<=23:
            return access_r(6,1,8,q-16)
        if q<=31:
            return access_r(2,1,16,q-24)
        return access_r(1,1,24,q-32)
    if slot==n+1:
        if row!=0 or q>16:
            return 4294967295
        if q==0:
            return 16
        if q<=8:
            return access_r(0,0,ret*8,q-1)
        if q<=15:
            return frame_byte(0,frame,q-9)
        return 195
    if frontier(n,slot,row,after)==18446744073709551615:
        return 4294967295
    if ((after>>(slot+3))&1)==0:
        if q==0:
            return 0
        return 4294967295
    op=row&15
    a=(row>>4)&63
    b=(row>>10)&63
    c=(row>>16)&63
    d=(row>>22)&63
    if op>=7:
        if q==0:
            return 47
        if q>47:
            return 4294967295
        if q<=8:
            return access_r(0,0,a*8,q-1)
        if q<=16:
            return access_r(1,0,b*8,q-9)
        if q==17:
            return 72
        if q==18:
            return 57
        if q==19:
            return 200
        if q<=27:
            return access_r(2,0,c*8,q-20)
        if q<=35:
            return access_r(0,0,d*8,q-28)
        if q==36:
            return 72
        if q==37:
            return 15
        if q==38:
            if op==7:
                return 66
            return 76
        if q==39:
            return 194
        return access_r(0,1,(slot+3)*8,q-40)
    m=3
    if op==3:
        m=4
    size=24+m
    if q>size:
        return 4294967295
    if q==0:
        return size
    if q<=8:
        return access_r(0,0,a*8,q-1)
    if q<=16:
        return access_r(1,0,b*8,q-9)
    if q<=16+m:
        return calc_byte(op,q-17)
    return access_r(0,1,(slot+3)*8,q-17-m)
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_sysv_x64_conditional_stack_9_32','exports':['row_word','frontier','frame_size','emit_part'],'functions':functions}
(D/'sysv_wide_stack.hepta').write_text(render_assembly(doc));p=assemble_program((D/'sysv_wide_stack.hepta').read_bytes());(D/'planner.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
