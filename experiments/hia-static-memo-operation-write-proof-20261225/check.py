"""Independent exact Core CFG mutation audit of existing pure HIAOPR01 writer."""
from pathlib import Path
import collections,hashlib,json,sys
W=Path(__file__).resolve().parent;ROOT=W.parent;sys.path.insert(0,str(ROOT/'hia-wave29-header-statement-live-joint/source'))
from hepta.hia_agent_assembly import assemble_program
file=ROOT/'hia-author-memo-operation-materializer-prep/memo-operation.hepta';raw=file.read_bytes();h=lambda b:hashlib.sha256(b).hexdigest();assert h(raw)=='6a6f6a87eaeb95e1eb3bd975034d6bdd69200a1b1816feb7988c442aa9a743df';v=assemble_program(raw);fs={f['name']:f for f in v.as_dict()['functions']};BUF={'readbuf','mutbuf'};pure={'bit.and','bool.and','bool.or','buffer.len','buffer.load.u64.le','compare.eq','compare.ge','compare.gt','compare.le','compare.lt','compare.ne','const','int.add.wrap','int.cast','int.mul.wrap','int.shr.checked','int.sub.wrap','select'}
def edges(t):
 if t['op']=='branch':return [t['then'],t['else']]
 if t['op']=='jump':return [t]
 assert t['op']=='ret';return []
P={};C={};calls=[];stores=[]
for name,f in fs.items():
 B={b['id']:b for b in f['blocks']};orig={p['name']:{i} for i,p in enumerate(f['params']) if p['type'] in BUF};types={p['name']:p['type'] for p in f['params']};const={}
 for b in B.values():
  for p in b['params']:
   types[p['name']]=p['type']
   if p['type'] in BUF:orig.setdefault(p['name'],set())
  for op in b['ops']:
   assert op['op'] in pure|{'buffer.store.u64.le','call'},op['op']
   for p in op['out']:types[p['name']]=p['type'];assert p['type'] not in BUF
   if op['op']=='const':const[op['out'][0]['name']]=op['attrs']['value']
   if op['op']=='int.cast' and op['args'][0] in const:const[op['out'][0]['name']]=const[op['args'][0]]
 change=True
 while change:
  change=False
  for b in B.values():
   for edge in edges(b['term']):
    for p,a in zip(B[edge['target']]['params'],edge['args'],strict=True):
     if p['type'] in BUF:
      before=orig[p['name']].copy();orig[p['name']].update(orig[a]);change|=before!=orig[p['name']]
 assert all(orig[n] for n in orig);P[name]=orig;C[name]=const
 for b in B.values():
  for i,o in enumerate(b['ops']):
   if o['op']=='buffer.store.u64.le':
    assert types[o['args'][0]]=='mutbuf';offset=const.get(o['args'][1]);assert (offset is None and name=='f5') or (isinstance(offset,int) and 0<=offset<=96)
    stores.append({'function':name,'block':b['id'],'index':i,'formal_origin':sorted(orig[o['args'][0]]),'offset_ssa':o['args'][1],'constant_offset':offset})
   if o['op']=='call':calls.append({'caller':name,'block':b['id'],'callee':o['attrs']['function'],'args':o['args']})
writes={f:set() for f in fs}
for s in stores:writes[s['function']].update(s['formal_origin'])
change=True
while change:
 change=False
 for c in calls:
  before=writes[c['caller']].copy()
  for j in writes[c['callee']]:writes[c['caller']].update(P[c['caller']][c['args'][j]])
  change|=before!=writes[c['caller']]
assert writes['f0']=={1} and all(writes[n]==set() for n in ('f1','f2')) and writes['f3']=={0} and writes['f4']==writes['f5']=={1}
B={b['id']:b for b in fs['f0']['blocks']};m={s['block'] for s in stores if s['function']=='f0'}|{c['block'] for c in calls if c['caller']=='f0' and writes[c['callee']]};assert m=={'b44','b45','b46'}
seen=set();q=collections.deque([('b0',False,False)]);returns=[]
while q:
 bid,prior,seencommit=q.popleft()
 if (bid,prior,seencommit) in seen:continue
 seen.add((bid,prior,seencommit));commit=seencommit or bid=='b44';written=prior or bid in m;b=B[bid];assert bid not in m or commit
 if b['term']['op']=='ret':
  rv=b['term']['values'][0];c=C['f0'].get(rv);assert c in (4294967295,4294967294) if not written else c is None;assert written==commit
  returns.append({'block':bid,'constant_return':c,'return_ssa':rv,'prior_mutation':written,'commit_seen':commit})
 else:
  for e in edges(b['term']):q.append((e['target'],written,commit))
assert {r['block'] for r in returns}=={b['id'] for b in B.values() if b['term']['op']=='ret'}
# Exact guard and dynamic loop geometry from the independently verified Core.
G=B['b42'];assert G['term']['op']=='branch' and G['term']['then']['target']=='b43' and G['term']['else']['target']=='b44';assert [(o['op'],o['attrs'].get('value')) for o in G['ops']]==[('buffer.len',None),('int.cast',None),('const',104),('const',16),('int.mul.wrap',None),('int.add.wrap',None),('compare.lt',None)]
F={b['id']:b for b in fs['f5']['blocks']};assert F['b0']['ops'][0]['attrs']['value']==0 and F['b0']['term']['target']=='b1';assert F['b1']['ops'][0]['op']=='compare.lt' and F['b1']['term']['then']['target']=='b2' and F['b1']['term']['else']['target']=='b3';body=F['b2']['ops'];assert [(o['op'],o['attrs'].get('value')) for o in body]==[('const',112),('const',8),('int.mul.wrap',None),('int.add.wrap',None),('int.cast',None),('buffer.load.u64.le',None),('const',104),('const',16),('int.mul.wrap',None),('int.add.wrap',None),('int.shr.checked',None),('int.cast',None),('buffer.store.u64.le',None),('int.add.wrap',None),('const',255),('bit.and',None),('int.cast',None),('buffer.store.u64.le',None),('const',1),('int.add.wrap',None)];assert F['b2']['term']['target']=='b1' and F['b2']['term']['args'][-1]==body[-1]['out'][0]['name']
# Bounded arithmetic lemma conditional on validated arg count; not a proof of all validation or post-commit trap-freedom.
cases=0
for n in range(17):
 cap=104+16*n;assert 104<=cap<=360
 for i in range(n):
  assert 104+16*i+8<=cap and 112+16*i+8<=cap and 112+8*i+8<=400 and i+1<=n;cases+=1
assert cases==136
report={'status':'PASS_EXACT_HIAOPR01_STATIC_CORE_EXPLICIT_REFUSAL_AND_OUTPUT_ORIGIN','source_sha256':h(raw),'core_sha256':v.sha256,'functions':len(fs),'all_direct_store_sites':stores,'all_entry_transitive_mutable_formal_indices':sorted(writes['f0']),'entry_commit_blocks':sorted(m),'all_explicit_return_paths':returns,'all_explicit_rejections_no_prior_mutation':True,'dynamic_loop_geometry_exact':True,'bounded_arithmetic_cases':cases,'arithmetic_lemma_conditions':'original validated argument count 0..16 and output extent guard; explicit source Core structure checked, not a complete semantic proof of all validation paths','post_commit_trap_freedom_claimed':False,'machine_code_proof_claimed':False,'default_changed':False,'matching_current_cold':False};(W/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print('PASS',h((W/'REPORT.json').read_bytes()),len(stores),len(returns),cases)
