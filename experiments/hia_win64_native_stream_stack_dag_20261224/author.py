"""Author explicit pure bounded two-param SSA DAG byte planner in HIA."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''

def valid_shape(n:u64,ret:u64,live:u64) -> u64:
    if n==0 or n>32 or ret>n+1:
        return 0
    if (live>>(n+2))!=0 or ((live>>ret)&1)==0:
        return 0
    return 1

def valid_row(slot:u64,row:u64) -> u64:
    if (row>>15)!=0:
        return 0
    op=row&7
    a=(row>>3)&63
    b=(row>>9)&63
    if op==0 or op>6 or a>=slot+1 or b>=slot+1:
        return 0
    return 1

def back_step(n:u64,ret:u64,slot:u64,row:u64,live:u64) -> u64:
    if valid_shape(n,ret,live)==0 or slot==0 or slot>n:
        return 18446744073709551615
    if valid_row(slot,row)==0:
        return 18446744073709551615
    if ((live>>(slot+1))&1)==0:
        return live
    a=(row>>3)&63
    b=(row>>9)&63
    return live|(1<<a)|(1<<b)

def dispbyte(d:u64,i:u64) -> u64:
    return (d>>(8*i))&255

def access_byte(op:u64,mod:u64,offset:u64,i:u64) -> u64:
    if i==0:
        return 72
    if i==1:
        return op
    if i==2:
        return mod
    if i==3:
        return 36
    return dispbyte(offset,i-4)

def frame_byte(sub:u64,frame:u64,i:u64) -> u64:
    if i==0:
        return 72
    if i==1:
        return 129
    if i==2:
        if sub==1:
            return 236
        return 196
    return dispbyte(frame,i-3)

def calc_byte(op:u64,i:u64) -> u64:
    if i==0:
        return 72
    if op==3:
        if i==1:
            return 15
        if i==2:
            return 175
        return 193
    if i==2:
        return 200
    if op==1:
        return 1
    if op==2:
        return 41
    if op==4:
        return 33
    if op==5:
        return 9
    return 49

def emit_part(n:u64,ret:u64,slot:u64,row:u64,live:u64,q:u64) -> u64:
    if valid_shape(n,ret,live)==0 or slot>n+1:
        return 4294967295
    frame=((n+3)>>1)*16
    if slot==0:
        if row!=0 or q>23:
            return 4294967295
        if q==0:
            return 23
        if q<=7:
            return frame_byte(1,frame,q-1)
        if q<=15:
            return access_byte(137,140,0,q-8)
        return access_byte(137,148,8,q-16)
    if slot==n+1:
        if row!=0 or q>16:
            return 4294967295
        if q==0:
            return 16
        if q<=8:
            return access_byte(139,132,ret*8,q-1)
        if q<=15:
            return frame_byte(0,frame,q-9)
        return 195
    if valid_row(slot,row)==0:
        return 4294967295
    if ((live>>(slot+1))&1)==0:
        if q==0:
            return 0
        return 4294967295
    op=row&7
    a=(row>>3)&63
    b=(row>>9)&63
    if ((live>>a)&1)==0 or ((live>>b)&1)==0:
        return 4294967295
    m=3
    if op==3:
        m=4
    size=24+m
    if q>size:
        return 4294967295
    if q==0:
        return size
    if q<=8:
        return access_byte(139,132,a*8,q-1)
    if q<=16:
        return access_byte(139,140,b*8,q-9)
    if q<=16+m:
        return calc_byte(op,q-17)
    return access_byte(137,132,(slot+1)*8,q-17-m)

'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_win64_stream_stack_planner','exports':['back_step','emit_part'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
