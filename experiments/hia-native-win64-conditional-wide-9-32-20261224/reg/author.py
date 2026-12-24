"""Detached Microsoft x64 four-arg pressure profile, exact original algorithm."""
from pathlib import Path
import ast,sys
CORE,OLD,COMMON,D=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
old=ast.parse(OLD.read_text());part=next(n.value.right.value for n in old.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in n.targets))
raw=next(ast.literal_eval(n.value) for n in ast.parse(COMMON.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in n.targets))
nodes=ast.parse(raw).body;needed=('rex','modrm','opbyte','slotreg','lookup','map_valid');prefix='\n\n'.join(ast.get_source_segment(raw,next(n for n in nodes if n.name==name)) for name in needed)
source=prefix+'\n\n'+part
repl={'slotreg':'''def slotreg(i:u64) -> u64:
    if i==0:
        return 0
    if i==1:
        return 1
    if i==2:
        return 2
    if i==3:
        return 8
    if i==4:
        return 9
    if i==5:
        return 10
    if i==6:
        return 11
    return 15''','budget_ok':'''def budget_ok(budget:u64)->u64:
    if budget==7:
        return 1
    return 0''','initial':'''def initial(budget:u64)->u64:
    if budget_ok(budget)==0:
        return 18446744073709551615
    m=0
    i=0
    while i<9:
        v=63
        if i==1:
            v=0
        if i==2:
            v=1
        if i==3:
            v=2
        if i==4:
            v=3
        m=m|(v<<(6*i))
        i=i+1
    return m'''}
# Replace on original parsed segments, using each exact old segment once.
orig=parse=ast.parse(prefix+'\n\n'+part).body
for n in orig:
 if n.name in repl:
  seg=ast.get_source_segment(prefix+'\n\n'+part,n);assert source.count(seg)==1;source=source.replace(seg,repl[n.name],1)
nodes=ast.parse(source).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_ms_x64_conditional_pressure_9_32','exports':['row_word','frontier','initial','step','finish'],'functions':functions}
(D/'win64_wide_pressure.hepta').write_text(render_assembly(doc));p=assemble_program((D/'win64_wide_pressure.hepta').read_bytes());(D/'planner.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
