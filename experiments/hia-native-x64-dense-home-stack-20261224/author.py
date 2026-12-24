"""Detached dense private stack homes + disp8 selection, explicit SysV/MS target."""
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
def mask_ok(n:u64,mask:u64)->u64:
    if n<9 or n>32 or mask==0 or (mask>>(n+4))!=0:
        return 0
    return 1

def add_need(n:u64,mask:u64,before:u64,after:u64)->u64:
    if mask_ok(n,mask)==0 or (before>>(n+4))!=0 or (after>>(n+4))!=0:
        return 18446744073709551615
    return mask|before|after

def rank(mask:u64,slot:u64)->u64:
    i=0
    count=0
    while i<slot:
        count=count+((mask>>i)&1)
        i=i+1
    return count

def dense_frame(n:u64,mask:u64)->u64:
    if mask_ok(n,mask)==0:
        return 0
    size=((rank(mask,n+4)+1)>>1)*16
    if size<32:
        return 32
    return size

def access_size(off:u64)->u64:
    if off<128:
        return 5
    return 8

def access(reg:u64,store:u64,off:u64,i:u64)->u64:
    if i==0:
        if reg>=8:
            return 76
        return 72
    if i==1:
        if store==1:
            return 137
        return 139
    if i==2:
        if off<128:
            return 68|((reg&7)<<3)
        return 132|((reg&7)<<3)
    if i==3:
        return 36
    return dispbyte(off,i-4)

def paramreg(abi:u64,i:u64)->u64:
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

def emit_frame(n:u64,mask:u64,sub:u64,q:u64)->u64:
    frame=dense_frame(n,mask)
    if frame==0 or sub>1 or q>7:
        return 4294967295
    if q==0:
        return 7
    return frame_byte(sub,frame,q-1)

def emit_param(n:u64,mask:u64,abi:u64,slot:u64,q:u64)->u64:
    if mask_ok(n,mask)==0 or (abi!=1 and abi!=2) or slot>3:
        return 4294967295
    if ((mask>>slot)&1)==0:
        if q==0:
            return 0
        return 4294967295
    off=rank(mask,slot)*8
    size=access_size(off)
    if q==0:
        return size
    if q>size:
        return 4294967295
    return access(paramreg(abi,slot),1,off,q-1)

def emit_return(n:u64,mask:u64,ret:u64,q:u64)->u64:
    frame=dense_frame(n,mask)
    if frame==0 or ret>=n+4 or ((mask>>ret)&1)==0:
        return 4294967295
    off=rank(mask,ret)*8
    size=access_size(off)
    if q==0:
        return size+8
    if q>size+8:
        return 4294967295
    if q<=size:
        return access(0,0,off,q-1)
    if q<=size+7:
        return frame_byte(0,frame,q-1-size)
    return 195

def emit_row(n:u64,slot:u64,row:u64,after:u64,mask:u64,q:u64)->u64:
    before=frontier(n,slot,row,after)
    if mask_ok(n,mask)==0 or before==18446744073709551615 or ((before|after)&mask)!=(before|after):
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
    ao=rank(mask,a)*8
    bo=rank(mask,b)*8
    co=rank(mask,c)*8
    doff=rank(mask,d)*8
    oo=rank(mask,slot+3)*8
    sa=access_size(ao)
    sb=access_size(bo)
    sc=access_size(co)
    sd=access_size(doff)
    so=access_size(oo)
    if op>=7:
        size=sa+sb+3+sc+sd+4+so
        if q==0:
            return size
        if q>size:
            return 4294967295
        if q<=sa:
            return access(0,0,ao,q-1)
        j=q-sa
        if j<=sb:
            return access(1,0,bo,j-1)
        j=j-sb
        if j==1:
            return 72
        if j==2:
            return 57
        if j==3:
            return 200
        j=j-3
        if j<=sc:
            return access(2,0,co,j-1)
        j=j-sc
        if j<=sd:
            return access(0,0,doff,j-1)
        j=j-sd
        if j==1:
            return 72
        if j==2:
            return 15
        if j==3:
            if op==7:
                return 66
            return 76
        if j==4:
            return 194
        return access(0,1,oo,j-5)
    m=3
    if op==3:
        m=4
    total=sa+sb+m+so
    if q==0:
        return total
    if q>total:
        return 4294967295
    if q<=sa:
        return access(0,0,ao,q-1)
    j=q-sa
    if j<=sb:
        return access(1,0,bo,j-1)
    j=j-sb
    if j<=m:
        return calc_byte(op,j-1)
    return access(0,1,oo,j-1-m)
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_x64_conditional_dense_private_homes','exports':['row_word','frontier','add_need','dense_frame','emit_frame','emit_param','emit_return','emit_row'],'functions':functions}
(D/'dense_stack.hepta').write_text(render_assembly(doc));p=assemble_program((D/'dense_stack.hepta').read_bytes());(D/'planner.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
