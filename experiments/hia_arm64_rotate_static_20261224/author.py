"""Native HIA exact A64 unsigned rotate machine word author, source VM only."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def rotate_word(width:u64,mode:u64,shift:u64,q:u64)->u64:
    if (width!=32 and width!=64) or mode<1 or mode>4:
        return 18446744073709551615
    if (mode<=2 and shift!=0) or (mode>2 and shift>=width):
        return 18446744073709551615
    n=2
    if mode==2:
        n=3
    if q==0:
        return n
    if q>n:
        return 18446744073709551615
    if q==n:
        return 0xd65f03c0
    rorv=0x1ac02c00
    neg=0x4b0103e2
    extr=0x13800000
    if width==64:
        rorv=0x9ac02c00
        neg=0xcb0103e2
        extr=0x93c00000
    if mode==1:
        return rorv|(1<<16)
    if mode==2:
        if q==1:
            return neg
        return rorv|(2<<16)
    actual=shift
    if mode==4:
        actual=(width-shift)&(width-1)
    return extr|(actual<<10)
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_rotate_word_plan','exports':['rotate_word'],'functions':fs})
if __name__=='__main__':
    Path(sys.argv[1]).write_text(render_assembly(document()))
