"""Construct prospective deterministic heldout ordinary pure source corpora."""
import ast,json,random,sys,hashlib,struct
from pathlib import Path
core,root,diamond,loop=map(Path,sys.argv[1:5]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import verify_program
sha=lambda b:hashlib.sha256(b).hexdigest()
protocol=json.load(open(root/'HELDOUT_PROTOCOL.json'))
seed=protocol['seed'];rng=random.Random(seed)
tree=ast.parse((diamond/'qualify.py').read_text())
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
namespace=dict(verify_program=verify_program,render_assembly=render_assembly,assemble_program=assemble_program,OP=OP)
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in {'source','pack'}],type_ignores=[]),'independent-diamond-fixture','exec'),namespace)
old=json.load(open(diamond/'REPORT.json'))['actual_cases']['1']; prior={tuple(r['case']) for r in old}
cases=[]
while len(cases)<120:
 k=rng.randrange(3);a,b=rng.randrange(4),rng.randrange(4)
 t,f=rng.randrange(7),rng.randrange(7);ta,fa=rng.randrange(4),rng.randrange(4)
 tb=rng.randrange(4) if t else 0;fb=rng.randrange(4) if f else 0
 c=(k,a,b,t,ta,tb,f,fa,fb)
 if c not in prior and c not in cases:cases.append(c)
assert len(cases)==120 and not (set(cases)&prior)
def write(name,rows):
 out=bytearray(struct.pack('<I',len(rows)))
 receipt=[]
 for tag,c,doc,raw,desc in rows:
  assert assemble_program(raw).sha256==doc.sha256
  out+=struct.pack('<I',len(raw))+raw+struct.pack('<Q',desc)
  receipt.append({'name':tag,'case':c,'descriptor':desc,'source_sha256':sha(raw),'source_hex':raw.hex(),'core_sha256':doc.sha256})
 (root/name/'heldout-input.bin').write_bytes(out)
 (root/name/'HELDOUT_FIXTURES.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
 print(name,len(rows),sha(out))
rows=[]
for i,c in enumerate(cases):
 tag=f'cfg_{136+i}';doc,raw=namespace['source'](tag,c);rows.append((tag,c,doc,raw,namespace['pack'](c)))
write('diamond',rows)
loop_namespace=dict(verify_program=verify_program,render_assembly=render_assembly,assemble_program=assemble_program)
exec(compile(ast.parse((loop/'source.py').read_text()),'independent-loop-fixture','exec'),loop_namespace)
rows=[]
for op in range(1,7):
 for e in range(6):
  tag=f'loop_{200+len(rows)}';doc,raw=loop_namespace['source'](tag,op,e);rows.append((tag,(op,e),doc,raw,(op<<3)|e))
write('loop',rows)
