"""Combine exact ordinary parser and planner functions with authored native relay."""
from pathlib import Path
import sys,json,hashlib
CORE,ROOT,DIAMOND,LOOP=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
for profile,prior,planner in [('diamond',DIAMOND,'diamond.hepta'),('loop',LOOP,'loop.hepta')]:
 d=ROOT/profile
 parser=(d/f'raw_{profile}.hepta').read_text().splitlines(keepends=True)
 target=(prior/planner).read_text().splitlines(keepends=True)
 relay='''fn raw_compile_byte(state:u64,abi:u64,pos:u64) -> (u64) effects(trap) entry(entry)
block entry(state:u64,abi:u64,pos:u64)
  desc:u64 = call(state) {"function":"raw_finish"}
  invalid:u64 = const() {"value":18446744073709551615}
  bad:bool = compare.eq(desc,invalid)
  branch bad refuse() emit(desc,abi,pos)
block refuse()
  no:u64 = const() {"value":4294967295}
  ret(no)
block emit(d:u64,a:u64,p:u64)
'''
 if profile=='diamond':relay+='''  out:u64 = call(a,d,p) {"function":"branch_byte"}
  ret(out)
end
'''
 else:relay+='''  three:u64 = const() {"value":3}
  seven:u64 = const() {"value":7}
  op:u64 = int.shr.checked(d,three)
  e:u64 = bit.and(d,seven)
  out:u64 = call(a,op,e,p) {"function":"loop_byte"}
  ret(out)
end
'''
 # The original bodies are copied unchanged. Only explicit exported interface and relay added.
 raw=f'hia-asm.v1 hepta.hia.program.v8 fused_raw_{profile}_native_machine\nexports(raw_step,raw_finish,raw_compile_byte)\n'+''.join(parser[2:])+''.join(target[2:])+relay
 p=assemble_program(raw.encode());data=json.loads(p.canonical_bytes)
 (d/'fused.hepta').write_text(raw)
 (d/'fused.o').write_bytes(emit_program_machine(p).object_bytes)
 print(profile,p.sha256,len(data['functions']),sum(len(x['blocks']) for x in data['functions']),sum(len(b['ops']) for x in data['functions'] for b in x['blocks']),len((d/'fused.o').read_bytes()))
