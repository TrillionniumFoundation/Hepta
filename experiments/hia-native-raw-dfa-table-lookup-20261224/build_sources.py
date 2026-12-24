"""Rebuild exact detached HIA source objects, not the ordinary parser default."""
from pathlib import Path
import sys,subprocess
core,root=map(Path,sys.argv[1:3]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
for n in ('diamond','loop'):
 d=root/n
 for source,target in [('source_transition.hepta','source_transition'),('table_plan.hepta','plan')]:
  p=assemble_program((d/source).read_bytes());(d/f'{target}.o').write_bytes(emit_program_machine(p).object_bytes)
  subprocess.run(['cc','-shared','-o',str(d/f'{target}.so'),str(d/f'{target}.o')],check=True)
