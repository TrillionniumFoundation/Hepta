"""Pinned source/call topology of the existing actual self-host compiler."""
from pathlib import Path
from collections import Counter
import ast,hashlib,json,subprocess,sys
ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]);sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools.generate_hia_selfhost import function_names,document
sha=lambda b:hashlib.sha256(b).hexdigest()
def git(*a):return subprocess.check_output(['git','-C',str(ROOT),*a]).decode().strip()
assert not git('status','--porcelain')
source='examples/hia_bootstrap/selfhost.hepta';raw=(ROOT/source).read_bytes()
assert raw==subprocess.check_output(['git','-C',str(ROOT),'show','HEAD:'+source])
p=assemble_program(raw);d=p.as_dict();mapping=function_names();names={v:k for k,v in mapping.items()}
assert len(names)==len(d['functions'])==126
functions={f['name']:f for f in d['functions']}
assert set(names)==set(functions)
edges=Counter((f['name'],op['attrs']['function']) for f in d['functions'] for b in f['blocks'] for op in b['ops'] if op['op']=='call')
assert all(a in names and b in names for a,b in edges)
def closure(start,edges):
 seen=set(start);pending=list(start)
 while pending:
  q=pending.pop()
  for a,b in edges:
   if a==q and b not in seen:seen.add(b);pending.append(b)
 return seen
reach=closure({'f0'},edges)
# Direct writer functions are current x86-specific output-byte sink names.
# This is call topology, not a proof that every reachable caller must change.
sink_names=['emit8','emit4','emit','write4','emit_bytes']
sinks={mapping[n] for n in sink_names}
direct={a for a,b in edges if b in sinks}
affects=closure(sinks,[(b,a) for a,b in edges])
rows=[]
for f in d['functions']:
 n=f['name'];rows.append({'core_name':n,'author_name':names[n],
  'blocks':len(f['blocks']),'operations':sum(len(b['ops']) for b in f['blocks']),
  'operation_families':dict(sorted(Counter(o['op'] for b in f['blocks'] for o in b['ops']).items())),
  'call_sites':sum(c for (a,b),c in edges.items() if a==n),
  'callee_names':{names[b]:c for (a,b),c in edges.items() if a==n},
  'reachable_from_compile':n in reach,'direct_output_byte_sink_call':n in direct,
  'reaches_output_byte_sink':n in affects})
# Independently regenerate checked HIA source via existing development author.
regenerated,m2=document();assert m2==mapping
rendered=render_assembly(regenerated)
if isinstance(rendered,str):rendered=rendered.encode()
assert rendered==raw
paths=['tools/generate_hia_selfhost.py','tools/qualify_hia_selfhost.py','tools/replay_hia_selfhost_cold.py',
       'tools/hia_selfhost_child.py','hepta/hia_agent_assembly.py','hepta/hia_program_native.py',
       'hepta/hia_program_aarch64_direct.py','hepta/hia_machine_aarch64_elf.py']
deps=[]
for path in paths:
 b=(ROOT/path).read_bytes();tree=ast.parse(b,filename=path)
 imports=[]
 for n in ast.walk(tree):
  if isinstance(n,ast.Import):imports.extend(a.name for a in n.names)
  if isinstance(n,ast.ImportFrom):imports.append('.'*n.level+(n.module or ''))
 deps.append({'path':path,'sha256':sha(b),'source_bytes':len(b),'source_lines':len(b.splitlines()),
              'function_definitions':sum(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) for n in ast.walk(tree)),
              'unique_imports':sorted(set(imports))})
support=json.loads((ROOT/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())
report={'schema':'hepta.audit.fixed-selfhost-source-topology.v1','source_commit':git('rev-parse','HEAD'),'source_tree':git('rev-parse','HEAD^{tree}'),
'actual_author_regeneration_byte_equal':True,'source_bytes':len(raw),'source_sha256':sha(raw),'core_sha256':p.sha256,
'functions':len(rows),'blocks':sum(r['blocks'] for r in rows),'operations':sum(r['operations'] for r in rows),
'call_sites':sum(edges.values()),'distinct_call_edges':len(edges),'reachable_functions':len(reach),
'output_byte_sink_names':sink_names,'direct_sink_callers':len(direct),'transitive_sink_reachable_functions':len(affects),
'function_inventory':rows,'trusted_source_inventory':deps,'support_source_members':len(support['source_identity']['files']),
'qualification_scope':'read-only source inspection and actual development author regeneration only; no new native build/exec or target proof',
'graph_scope':'source-level calls to named byte sinks; does not prove architectural dependence, safety, migration completion or full bootstrapping',
 'production_activated':False}
assert not git('status','--porcelain')
OUT.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print({k:report[k] for k in ('source_bytes','source_sha256','core_sha256','functions','blocks','operations','call_sites','distinct_call_edges','reachable_functions','direct_sink_callers','transitive_sink_reachable_functions','support_source_members')})
print('direct output sink callers:',', '.join(r['author_name'] for r in rows if r['direct_output_byte_sink_call']))
