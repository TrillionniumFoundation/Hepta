"""Independent static control/argument-origin audit of exact generated HIA Core.
Conservative graph reachability; not a proof of arbitrary runtime aliasing or
correct native code generation; no generated program execution.
"""
import collections,hashlib,json,pathlib,sys
P=pathlib.Path;W=P(__file__).resolve().parent;ROOT=W.parent;R=ROOT/'hia-wave17-recovered/wave19-preview/source';sys.path.insert(0,str(R));from hepta.hia_agent_assembly import assemble_program
L=ROOT/'hia-author-layout-planner-prep';s=(L/'author-layout.hepta').read_bytes();sha=lambda b:hashlib.sha256(b).hexdigest();assert sha(s)=='c880231148a462e561ee77a120b1058a83161432d189039a54bbbbebe02dd2f2';p=assemble_program(s.decode());assert p.sha256=='8bfec298fb4c957a5dff6e51185a9448d861adf692fd04ef7cce5ed4844252cb';d=json.loads(p.canonical_bytes);funcs={f['name']:f for f in d['functions']};assert set(funcs)=={'f'+str(i) for i in range(8)}
outputs={'f0':1,'f1':1,'f5':1,'f6':0,'f7':0};resources={'readbuf','mutbuf','buffer','chain'};records={};edges_by={};allops=set();callgraph=collections.defaultdict(set);static_store_count=0
for name,f in funcs.items():
 blocks={b['id']:b for b in f['blocks']};edges=[];types={x['name']:x['type'] for b in f['blocks'] for x in b['params']};origins=collections.defaultdict(set);defs={}
 for idx,x in enumerate(f['params']):
  assert blocks[f['entry']]['params'][idx]==x
  if x['type'] in resources:origins[x['name']].add(idx)
 for b in f['blocks']:
  t=b['term'];edge=[]
  if t['op']=='jump':edge=[t]
  elif t['op']=='branch':edge=[t['then'],t['else']]
  else:assert t['op']=='ret'
  for e in edge:edges.append((b['id'],e['target'],e['args']))
  for op in b['ops']:
   allops.add(op['op'])
   for x in op['out']:types[x['name']]=x['type'];defs[x['name']]=op;assert x['type'] not in resources,(name,op)
   if op['op']=='call':callgraph[name].add(op['attrs']['function'])
 # Propagate only resource block argument origins; no new buffer-producing op.
 changed=True;rounds=0
 while changed:
  changed=False;rounds+=1;assert rounds<100
  for pred,target,args in edges:
   for x,a in zip(blocks[target]['params'],args,strict=True):
    if x['type'] in resources:
     assert types[a]==x['type'];before=len(origins[x['name']]);origins[x['name']].update(origins[a]);changed|=before!=len(origins[x['name']])
 for ident,t in types.items():
  if t in resources:assert len(origins[ident])==1,(name,ident,origins[ident])
 stores=[];effectcalls=[];effect_blocks=set()
 for b in f['blocks']:
  for j,op in enumerate(b['ops']):
   if op['op']=='buffer.store.u64.le':
    assert name in ('f6','f7') and origins[op['args'][0]]=={outputs[name]};stores.append({'block':b['id'],'operation':j,'resource_arg_origin':next(iter(origins[op['args'][0]]))});effect_blocks.add(b['id']);static_store_count+=1
   elif op['op']=='call' and op['attrs']['function'] in outputs:
    target=op['attrs']['function'];at=outputs[target];a=op['args'][at];assert name in outputs and origins[a]=={outputs[name]},(name,target,origins[a]);effectcalls.append({'block':b['id'],'operation':j,'target':target,'resource_arg_origin':next(iter(origins[a]))});effect_blocks.add(b['id'])
 invalid=[];delegated=[];success=[]
 for b in f['blocks']:
  t=b['term'];
  if t['op']!='ret':continue
  assert len(t['values'])==1;op=defs[t['values'][0]]
  if op['op']=='const' and op['attrs']['value'] in (4294967295,4294967294):invalid.append(b['id'])
  elif name=='f0' and op['op']=='call':
   assert op['attrs']['function']=='f1' and b['ops'][-1]==op;delegated.append(b['id'])
  else:success.append(b['id'])
 # Reachability across both branch outcomes, ignoring predicates (overapproximation).
 succ=collections.defaultdict(list)
 for a,b,_ in edges:succ[a].append(b)
 queue=[(f['entry'],False)];seen=set();prewrite=set()
 while queue:
  block,had=queue.pop()
  if (block,had) in seen:continue
  seen.add((block,had));prewrite.add((block,had));after=had or block in effect_blocks
  assert not (block in invalid and after),(name,block,'explicit refusal after potential write')
  if block in delegated:
   # Must return callee status directly, with no prior or other write in block.
   assert not had and len([x for x in effectcalls if x['block']==block])==1 and not any(x['block']==block for x in stores)
  queue.extend((n,after) for n in succ[block])
 assert {b for b,_ in seen}==set(blocks),(name,'unreachable block')
 records[name]={'blocks':len(blocks),'origin_fixed_point_rounds':rounds,'resource_ssa_origins_checked':sum(t in resources for t in types.values()),'direct_stores':stores,'effect_calls':effectcalls,'explicit_refusal_returns':invalid,'delegated_refusal_or_success_return':delegated,'other_return_blocks':success,'conservative_state_count':len(seen),'all_explicit_refusal_returns_no_write_path':True}
assert static_store_count==10 and records['f0']['delegated_refusal_or_success_return']==['b19'] and len(records['f0']['explicit_refusal_returns'])==13 and len(records['f1']['explicit_refusal_returns'])==7
# Every opcode in this exact program: only these may access caller buffers/call.
# All remaining ops are pure primitive scalar computation or CFG terms verified by original assemble_program.
assert {op for op in allops if op.startswith('buffer.')}=={'buffer.len','buffer.load.u64.le','buffer.store.u64.le'}
assert all(not records[n]['direct_stores'] and not records[n]['effect_calls'] for n in ('f2','f3','f4'))
report={'status':'PASS_EXACT_GENERATED_CORE_CONSERVATIVE_EXPLICIT_REFUSAL_AND_OUTPUT_ORIGIN_AUDIT','source_sha256':sha(s),'canonical_core_sha256':p.sha256,'functions':records,'actual_cfg_blocks':sum(x['blocks'] for x in records.values()),'actual_explicit_constant_refusal_returns':sum(len(x['explicit_refusal_returns']) for x in records.values()),'all_resource_origin_singletons':True,'explicit_store_sites':static_store_count,'opcode_roster':sorted(allops),'all_explicit_refusal_paths_free_of_store_or_potential_write_call':True,'delegated_f1_status_path_protected_by_f1_explicit_refusal_check':True,'limitations':['conservative CFG overapproximation of explicit refusal statuses; the success return length arithmetic is a separate abstract SMT obligation','caller-provided input/output/workspace must be disjoint, and actual native translation correctness is not established by this audit','ordinary full Core verification unchanged; no default/Agent or cold admission'],'generated_program_execution':False}
(W/'STATIC-CFG.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='functions'},indent=2))
