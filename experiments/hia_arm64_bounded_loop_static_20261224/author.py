"""Explicit bounded pure A64 cyclic CFG machine word plan; source VM/static only."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def recurrence_word(op:u64)->u64:
    base=0
    if op==1:
        base=0x8b000000
    elif op==2:
        base=0xcb000000
    elif op==3:
        base=0x9b007c00
    elif op==4:
        base=0x8a000000
    elif op==5:
        base=0xaa000000
    elif op==6:
        base=0xca000000
    else:
        return 18446744073709551615
    return base|(2<<16)

def loop_word(exp:u64,op1:u64,op2:u64,q:u64)->u64:
    if exp>5 or op1<1 or op1>6 or op2>6:
        return 18446744073709551615
    body=1
    if op2!=0:
        body=2
    loop_start=4
    sub_pc=loop_start+body
    back_pc=sub_pc+1
    ret_pc=back_pc+1
    total=ret_pc+1
    if q==0:
        return total
    if q>total:
        return 18446744073709551615
    pc=q-1
    if pc==0:
        return 0xd2800003|(((1<<exp)-1)<<5)
    if pc==1:
        return 0x8a030003
    if pc==2:
        return 0xaa0103e0
    if pc==3:
        return 0xb4000003|(((ret_pc-pc)&0x7ffff)<<5)
    if pc==loop_start:
        return recurrence_word(op1)
    if body==2 and pc==loop_start+1:
        return recurrence_word(op2)
    if pc==sub_pc:
        return 0xf1000463
    if pc==back_pc:
        return 0x54000001|(((loop_start-pc)&0x7ffff)<<5)
    return 0xd65f03c0
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_bounded_cyclic_word_plan','exports':['loop_word'],'functions':fs})
if __name__=='__main__':
    Path(sys.argv[1]).write_text(render_assembly(document()))
