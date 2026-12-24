"""Native HIA exact A64 bit-reverse word plan, source VM/static only."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def reverse_word(width:u64,q:u64)->u64:
    if width!=8 and width!=16 and width!=32 and width!=64:
        return 18446744073709551615
    n=2
    if width<32:
        n=3
    if q==0:
        return n
    if q>n:
        return 18446744073709551615
    if q==n:
        return 0xd65f03c0
    if q==1:
        if width==64:
            return 0xdac00000
        return 0x5ac00000
    return 0x53007c00|((32-width)<<16)
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_bit_reverse_plan','exports':['reverse_word'],'functions':fs})
if __name__=='__main__':
    Path(sys.argv[1]).write_text(render_assembly(document()))
