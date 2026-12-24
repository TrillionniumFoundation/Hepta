"""Native HIA exact two-module align16 static CALL26 placement."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def module_place(caller_words:u64,callee_words:u64,local_site:u64,order:u64,q:u64)->u64:
    if (caller_words!=4 and caller_words!=6) or callee_words!=2 or local_site!=4 or order>1 or q>4:
        return 18446744073709551615
    caller_bytes=caller_words*4
    callee_bytes=callee_words*4
    caller=0
    callee=(caller_bytes+15)&18446744073709551600
    total=callee+callee_bytes
    if order==1:
        callee=0
        caller=(callee_bytes+15)&18446744073709551600
        total=caller+caller_bytes
    pc=caller+local_site
    if q==0:
        return caller
    if q==1:
        return callee
    if q==2:
        return total
    if q==3:
        return pc
    return 0x94000000|(((callee>>2)-(pc>>2))&0x3ffffff)
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_cross_module_pair_static_layout','exports':['module_place'],'functions':fs})
if __name__=='__main__':
    Path(sys.argv[1]).write_text(render_assembly(document()))
