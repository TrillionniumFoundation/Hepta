"""Independent conservative exact Core CFG mutation/refusal audit, not machine proof."""
from pathlib import Path
import hashlib,json,sys,collections
W=Path(__file__).resolve().parent;ROOT=W.parent;sys.path.insert(0,str(ROOT/'hia-wave22-author-layout-branch-joint/source'))
from hepta.hia_agent_assembly import assemble_program
sha=lambda b:hashlib.sha256(b).hexdigest();BUF={'readbuf','mutbuf'}
PURE={'bit.and','bool.and','bool.or','buffer.len','buffer.load','buffer.load.u64.le','compare.eq','compare.ge','compare.gt','compare.le','compare.lt','compare.ne','const','int.add.wrap','int.cast','int.mul.wrap','int.shl.checked','int.shr.checked','int.sub.wrap','select'};WRITES={'buffer.fill_range','buffer.store.u64.le'}
def edges(term):
 if term['op']=='branch':return [term['then'],term['else']]
 if term['op']=='jump':return [term]
 assert term['op']=='ret';return []
def audit(path,expected,commit,extent):
 raw=path.read_bytes();verified=assemble_program(raw);assert sha(raw)==expected;doc=verified.as_dict();fs={f['name']:f for f in doc['functions']};origin={};all_direct=[];calls=[];symbols={}
 for name,f in fs.items():
  B={b['id']:b for b in f['blocks']};P={p['name']:{idx} for idx,p in enumerate(f['params']) if p['type'] in BUF};types={p['name']:p['type'] for p in f['params']};const={};
  for b in B.values():
   for p in b['params']:
    types[p['name']]=p['type']
    if p['type'] in BUF:P.setdefault(p['name'],set())
   for op in b['ops']:
    for p in op['out']:types[p['name']]=p['type'];assert p['type'] not in BUF,('buffer-producing op',name,op['op'])
    assert op['op'] in PURE|WRITES|{'call'},(name,op['op'])
    if op['op']=='const':const[op['out'][0]['name']]=op['attrs']['value']
    if op['op']=='int.cast' and op['args'][0] in const:const[op['out'][0]['name']]=const[op['args'][0]]
  changed=True
  while changed:
   changed=False
   for b in B.values():
    for edge in edges(b['term']):
     for p,a in zip(B[edge['target']]['params'],edge['args'],strict=True):
      if p['type'] in BUF:
       prev=P[p['name']].copy();P[p['name']].update(P[a]);changed|=P[p['name']]!=prev
  assert all(P[v] for v in P),('unresolved pointer origin',name)
  origin[name]=P;symbols[name]=const
  for b in B.values():
   for i,op in enumerate(b['ops']):
    if op['op'] in WRITES:
     assert types[op['args'][0]]=='mutbuf';offset=const[op['args'][1]];n=8 if op['op']=='buffer.store.u64.le' else const[op['args'][2]];assert isinstance(offset,int) and isinstance(n,int) and 0<=offset<=extent-n
     all_direct.append({'function':name,'block':b['id'],'operation_index':i,'op':op['op'],'formal_buffer_origin':sorted(P[op['args'][0]]),'offset':offset,'extent':n})
    if op['op']=='call':calls.append({'caller':name,'block':b['id'],'operation_index':i,'callee':op['attrs']['function'],'args':op['args']})
 # Transitive conservative formal write origin; no indirect calls or buffer results.
 writes={name:set() for name in fs}
 for d in all_direct:writes[d['function']].update(d['formal_buffer_origin'])
 change=True
 while change:
  change=False
  for c in calls:
   before=writes[c['caller']].copy()
   for j in writes[c['callee']]:writes[c['caller']].update(origin[c['caller']][c['args'][j]])
   change|=writes[c['caller']]!=before
 assert writes['f0']=={1} and all(d['formal_buffer_origin']==[1] and d['function']==commit for d in all_direct)
 F=fs['f0'];B={b['id']:b for b in F['blocks']};mutblocks={d['block'] for d in all_direct if d['function']=='f0'}|{c['block'] for c in calls if c['caller']=='f0' and writes[c['callee']]}
 states=set();queue=collections.deque([(F['entry'],False)]);returns=[]
 while queue:
  bid,already=queue.popleft()
  if (bid,already) in states:continue
  states.add((bid,already));b=B[bid];written=already or bid in mutblocks;term=b['term']
  if term['op']=='ret':
   assert len(term['values'])==1;v=symbols['f0'][term['values'][0]];assert (v==extent)==written,('explicit refusal mutation path',bid,v,written);returns.append({'block':bid,'constant_return':v,'may_write_before_return':written})
  else:
   for e in edges(term):queue.append((e['target'],written))
 assert {x['block'] for x in returns}=={b['id'] for b in B.values() if b['term']['op']=='ret'}
 # Statement emitter must write immediately on every reached entry; residual is a single commit block.
 if commit!='f0':assert any(d['block']==fs[commit]['entry'] for d in all_direct) and len([c for c in calls if c['callee']==commit])==1
 else:assert len(mutblocks)==1
 return {'source':path.relative_to(ROOT).as_posix(),'source_sha256':sha(raw),'core_sha256':verified.sha256,'function_count':len(fs),'core_block_count':sum(len(f['blocks']) for f in fs.values()),'output_extent':extent,'all_direct_mutation_sites':all_direct,'transitive_entry_mutation_formal_index':sorted(writes['f0']),'other_formals_not_mutated':True,'possible_cfg_entry_states':len(states),'entry_mutation_blocks':sorted(mutblocks),'all_explicit_returns':sorted(returns,key=lambda x:x['block']),'all_explicit_refusal_returns_no_prior_mutation':True,'scope':'exact source-level verified Core syntactic call/CFG overapproximation; not proof of trap-free post-commit reads or actual machine-code behavior'}
a=audit(ROOT/'hia-wave27-native-statement-action-prep/statement-action.hepta','ef3caae8944377799261ab5865a9e953293a96932dda362147fac21195637896','f34',128);b=audit(ROOT/'hia-author-residual-expression-classifier-prep/residual-expression-v2.hepta','42d5eb98e2660c2be26f414c2a871d14b4923255e504757f92aac0f83cf7d34e','f0',64);report={'status':'PASS_EXACT_CLASSIFIER_STATIC_CFG_NO_WRITE_ON_EXPLICIT_REFUSAL','statement':a,'residual_expression':b,'machine_code_proof_claimed':False,'default_changed':False,'matching_current_cold':False};raw=json.dumps(report,sort_keys=True,indent=2).encode();(W/'REPORT.json').write_bytes(raw+b'\n');print('PASS',sha(raw),len(a['all_direct_mutation_sites']),len(b['all_direct_mutation_sites']),len(a['all_explicit_returns']),len(b['all_explicit_returns']))
