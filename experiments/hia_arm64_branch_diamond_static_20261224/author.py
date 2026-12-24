"""Explicit pure SSA two-return diamond A64 source word planner."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def head(ctrl:u64,nfalse:u64,retfalse:u64,ntrue:u64,rettrue:u64,q:u64)->u64:
    if (ctrl>>8)!=0 or q>3 or nfalse>3 or ntrue>3 or retfalse>=nfalse+4 or rettrue>=ntrue+4:
        return 18446744073709551615
    kind=ctrl&15
    a=(ctrl>>4)&3
    b=(ctrl>>6)&3
    if kind<1 or kind>3:
        return 18446744073709551615
    countfalse=nfalse+1
    if retfalse!=0:
        countfalse=countfalse+1
    counttrue=ntrue+1
    if rettrue!=0:
        counttrue=counttrue+1
    if q==0:
        return 0xeb00001f|(b<<16)|(a<<5)
    if q==1:
        cond=0
        if kind==1:
            cond=3
        if kind==2:
            cond=11
        return 0x54000000|((countfalse+1)<<5)|cond
    if q==2:
        return 2+countfalse+counttrue
    return 2+countfalse

def arm_word(n:u64,slot:u64,row:u64)->u64:
    if n<1 or n>3 or slot>=n or (row>>12)!=0:
        return 18446744073709551615
    k=row&15
    a=(row>>4)&15
    b=(row>>8)&15
    if a>=slot+4 or b>=slot+4:
        return 18446744073709551615
    op=0
    if k==1:
        op=0x8b000000
    elif k==2:
        op=0xcb000000
    elif k==4:
        op=0x8a000000
    elif k==5:
        op=0xaa000000
    elif k==6:
        op=0xca000000
    else:
        return 18446744073709551615
    return op|(b<<16)|(a<<5)|(slot+4)

def arm_tail(n:u64,ret:u64,q:u64)->u64:
    if n>3 or ret>=n+4 or q>2:
        return 18446744073709551615
    if ret==0:
        if q==0:
            return 1
        if q==1:
            return 0xd65f03c0
        return 18446744073709551615
    if q==0:
        return 2
    if q==1:
        return 0xaa0003e0|(ret<<16)
    return 0xd65f03c0
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_two_return_diamond','exports':['head','arm_word','arm_tail'],'functions':fs})
if __name__=='__main__':
    Path(sys.argv[1]).write_text(render_assembly(document()))
