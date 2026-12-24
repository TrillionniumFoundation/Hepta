from pathlib import Path
import ast,sys,json
CORE,D=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
SOURCE='''def equal_words(a:u64,b:u64,c:u64,x:u64,y:u64,z:u64)->u64:
    if a==x and b==y and c==z:
        return 1
    return 0

def first_rep(current:u64,candidate:u64,matched:u64)->u64:
    if matched==1 and candidate<current:
        return candidate
    return current
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_exact_machine_byte_alias','exports':['equal_words','first_rep'],'functions':functions}
(D/'alias.hepta').write_text(render_assembly(doc));p=assemble_program((D/'alias.hepta').read_bytes());(D/'planner.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
