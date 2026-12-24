"""Bound exact authored A64 helper source to stock A64-host object admission."""
from pathlib import Path
from collections import Counter
import hashlib,json,subprocess,sys
ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]);OUT.mkdir(exist_ok=False)
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_program_native import emit_program_machine
sha=lambda b:hashlib.sha256(b).hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args]).decode().strip()
assert not git('status','--porcelain')
paths=['arm64_encoding','arm64_object_container','arm64_scalar_lowering','arm64_scalar_packet']
rows=[]
for name in paths:
 path='examples/hia_bootstrap/'+name+'.hepta';raw=(ROOT/path).read_bytes()
 assert raw==subprocess.check_output(['git','-C',str(ROOT),'show','HEAD:'+path])
 p=assemble_program(raw);doc=p.as_dict();funcs=doc['functions']
 f0=next(f for f in funcs if f['name']=='f0');assert [x['type'] for x in f0['params']]==['readbuf','mutbuf','mutbuf'] and f0['returns']==['u32']
 ops=Counter(o['op'] for f in funcs for b in f['blocks'] for o in b['ops'])
 a=emit_program_aarch64_direct(p,foreign_buffer_exports=(('f0',1<<20),))
 x=emit_program_machine(p,foreign_buffer_exports=(('f0',1<<20),))
 for target,im,machine in (('aarch64',a,183),('x86_64',x,62)):
  blob=im.object_bytes;assert blob[:6]==b'\x7fELF\x02\x01' and int.from_bytes(blob[18:20],'little')==machine
  (OUT/(name+'.'+target+'.o')).write_bytes(blob)
 rows.append({'name':name,'source_path':path,'source_bytes':len(raw),'source_sha256':sha(raw),'core_sha256':p.sha256,
 'functions':len(funcs),'blocks':sum(len(f['blocks']) for f in funcs),'operations':sum(ops.values()),'op_families':dict(sorted(ops.items())),
 'aarch64_host_object_bytes':len(a.object_bytes),'aarch64_host_object_sha256':sha(a.object_bytes),
 'x86_64_host_object_bytes':len(x.object_bytes),'x86_64_host_object_sha256':sha(x.object_bytes),
 'foreign_export':[['f0',1<<20]],'actual_native_execution':False})
 print(name,rows[-1]['functions'],rows[-1]['operations'],rows[-1]['aarch64_host_object_bytes'],flush=True)
assert not git('status','--porcelain')
report={'schema':'hepta.audit.arm64-authored-helper-host-object-inventory.v1','source_commit':git('rev-parse','HEAD'),
'source_tree':git('rev-parse','HEAD^{tree}'),'rows':rows,'scope':'stock direct Linux x86_64 and AArch64 object construction only; not target execution, linked loader, complete compiler, or selfhost',
'actual_host_objects':2*len(rows),'production_activated':False}
(OUT/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
