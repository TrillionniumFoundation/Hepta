"""New detached COFF alias layout using exact old field formulas. Ordinary profile unchanged."""
from pathlib import Path
import ast,sys
CORE,OLD,OUT=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
src=next(ast.literal_eval(n.value) for n in ast.parse(OLD.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in n.targets))
assert src.count('n>16')==1 and src.count('2068')==3
# Explicit different bounded COFF profile, never selected by original profile.
src=src.replace('n>16','n>512').replace('2068','66052')
# Unique spans advance using unchanged verified offset step. Each alias row
# carries a previously native exact-byte-matched representative; report joins
# the exact bytes and independently checks shared span equality.
nodes=ast.parse(src).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_win64_coff_exact_alias_container','exports':['coff_byte','offset_step','str_step','symbol_byte','name_emit'],'functions':functions}
(OUT/'coff_alias.hepta').write_text(render_assembly(doc));p=assemble_program((OUT/'coff_alias.hepta').read_bytes());(OUT/'container.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
