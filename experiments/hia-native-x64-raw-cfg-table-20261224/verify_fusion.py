"""Independently verify exact function-body join and stock direct object reproduction."""
import hashlib,json,sys
from pathlib import Path
core,root,prior_diamond,prior_loop=map(Path,sys.argv[1:5]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
sha=lambda b:hashlib.sha256(b).hexdigest()
out={}
for name,prior in [('diamond',prior_diamond),('loop',prior_loop)]:
 d=root/name
 def load(path):
  p=assemble_program(path.read_bytes());return p,json.loads(p.canonical_bytes)
 parser,a=load(d/f'raw_{name}.hepta');planner,b=load(prior/f'{name}.hepta');fused,c=load(d/'fused.hepta')
 m={x['name']:x for x in c['functions']}
 old=a['functions']+b['functions'];assert len(m)==len(old)+1
 assert all(m[x['name']]==x for x in old)
 assert set(c['exports'])=={'raw_step','raw_finish','raw_compile_byte'}
 assert emit_program_machine(fused).object_bytes==(d/'fused.o').read_bytes()
 out[name]={'parser_core_sha256':parser.sha256,'planner_core_sha256':planner.sha256,'fused_core_sha256':fused.sha256,'exact_original_function_bodies':len(old),'relay_function':m['raw_compile_byte'],'functions':len(m),'blocks':sum(len(f['blocks']) for f in c['functions']),'ops':sum(len(x['ops']) for f in c['functions'] for x in f['blocks']),'actual_object_sha256':sha((d/'fused.o').read_bytes())}
(root/'FUSION.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print({k:{a:b for a,b in v.items() if a!='relay_function'} for k,v in out.items()})
