"""Distinct detached native ELF alias layout; original non-overlap route unchanged."""
from pathlib import Path
import ast,sys
CORE,OLD,OUT=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
src=next(ast.literal_eval(n.value) for n in ast.parse(OLD.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in n.targets))
assert src.count('n>16 or strsize')==1 and src.count('2065')==1 and src.count('n=ctrl&255')==1
src=src.replace('n>16 or strsize','n>512 or strsize').replace('2065','66049').replace('n=ctrl&255','n=ctrl&1023').replace('index=(ctrl>>8)&255','index=(ctrl>>10)&1023').replace('strsize=(ctrl>>16)&65535','strsize=(ctrl>>20)&131071').replace('(ctrl>>32)!=0','(ctrl>>37)!=0')
nodes=ast.parse(src).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_x64_elf_exact_alias_container','exports':['container_byte','offset_step','str_step','symbol_byte','name_emit'],'functions':functions}
(OUT/'elf_alias.hepta').write_text(render_assembly(doc));p=assemble_program((OUT/'elf_alias.hepta').read_bytes());(OUT/'container.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
