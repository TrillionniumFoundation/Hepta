"""Author explicit pure bounded two-param SSA DAG byte planner in HIA."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''

def lane(lo:u64,hi:u64,i:u64) -> u64:
    if i<4:
        return (lo>>(16*i))&65535
    return (hi>>(16*(i-4)))&65535

def choose(clo:u64,chi:u64,blo:u64,bhi:u64,slack:u64,allowed:u64) -> u64:
    if slack>524280 or allowed>255:
        return 18446744073709551615
    best=256
    best_cost=0
    best_benefit=0
    mask=0
    while mask<256:
        if (mask&allowed)==mask:
            cost=0
            benefit=0
            i=0
            while i<8:
                if ((mask>>i)&1)!=0:
                    cost=cost+lane(clo,chi,i)
                    benefit=benefit+lane(blo,bhi,i)
                else:
                    cost=cost+32768
                    benefit=benefit+32768
                i=i+1
            if cost<=slack:
                if best==256 or benefit>best_benefit or (benefit==best_benefit and cost<best_cost):
                    best=mask
                    best_cost=cost
                    best_benefit=benefit
        mask=mask+1
    if best==256:
        return 18446744073709551615
    return best|(best_benefit<<8)|(best_cost<<28)

'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'finite_native_macro_compile_portfolio','exports':['choose'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
