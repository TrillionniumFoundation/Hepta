"""Independent exact normalized effect/operand proof of original f37 inline Core change."""
import hashlib,json,sys
from pathlib import Path
D=Path(__file__).resolve().parent;S=D.parent.parent.parent/'hia-wave21-native-ingress-layout-joint/source';sys.path.insert(0,str(S))
from hepta.hia_agent_assembly import assemble_program
def h(b):return hashlib.sha256(b).hexdigest()
def digest(x):return h(json.dumps(x,sort_keys=True,separators=(',',':')).encode())
def ty(t):return 'u64' if t=='usize' else t
orig=assemble_program((S/'examples/hia_bootstrap/selfhost.hepta').read_bytes()).as_dict();cand=assemble_program((D/'generated/candidate.hepta').read_bytes()).as_dict()
f37=next(f for f in orig['functions'] if f['name']=='f37')
assert f37==next(f for f in cand['functions'] if f['name']=='f37')
b=f37['blocks'];assert len(b)==1 and len(b[0]['ops'])==2
p0,p1=b[0]['params'];c,ld=b[0]['ops'];t=b[0]['term']
assert [p0['type'],p1['type']]==['mutbuf','u64'] and c['op']=='int.cast' and c['attrs']=={'mode':'wrap'} and c['args']==[p1['name']] and c['out'][0]['type']=='usize'
assert ld['op']=='buffer.load.u64.le' and ld['attrs']=={} and ld['args']==[p0['name'],c['out'][0]['name']] and ld['out'][0]['type']=='u64'
assert t['op']=='ret' and t['values']==[ld['out'][0]['name']]
# Only total scalar ops can be represented as pure symbolic terms. All other
# operations (reads, writes, calls, traps, resources, checked arithmetic) stay
# in the exact original evaluation stream, with event order explicit.
TOTAL={'const','int.add.wrap','int.sub.wrap','int.mul.wrap','bit.and','bit.or','bit.xor','bit.not','bool.and','bool.or','bool.not','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','select'}
def blocknorm(b):
 env={v['name']:(ty(v['type']),digest(['parameter',i,ty(v['type'])])) for i,v in enumerate(b['params'])}
 events=[]
 for x in b['ops']:
  name=x['op'];attrs=x['attrs'];args=[env[a] for a in x['args']];outs=x['out'];types=[ty(o['type']) for o in outs]
  if name=='int.cast' and attrs=={'mode':'wrap'}:
   assert len(args)==len(outs)==1
   # unsigned usize and u64 have identical width/sign; wrap to same normalized
   # type is exact identity. All other casts remain explicit symbolic terms.
   v=args[0][1] if args[0][0]==types[0] else digest(['pure',name,attrs,args,types])
   env[outs[0]['name']]=(types[0],v);continue
  if name in TOTAL:
   assert len(outs)==1
   env[outs[0]['name']]=(types[0],digest(['pure',name,attrs,args,types]));continue
  if name=='call' and attrs=={'function':'f37'}:
   assert len(args)==2 and args[0][0]=='mutbuf' and args[1][0]=='u64' and types==['u64']
   # Original callee is exactly one checked word load after identity u64→usize.
   name='buffer.load.u64.le';attrs={}
  ix=len(events);events.append({'op':name,'attrs':attrs,'args':args,'types':types})
  for i,o in enumerate(outs):env[o['name']]=(types[i],digest(['event',ix,i,types[i]]))
 def edge(e):return {'target':e['target'],'args':[env[a] for a in e['args']]}
 t=b['term'];op=t['op']
 if op=='ret':term={'op':op,'values':[env[a] for a in t['values']]}
 elif op=='trap':term=t
 elif op=='jump':term={'op':op,**edge(t)}
 elif op=='branch':term={'op':op,'cond':env[t['cond']],'then':edge(t['then']),'else':edge(t['else'])}
 else:raise AssertionError(t)
 return {'id':b['id'],'param_types':[ty(v['type']) for v in b['params']],'events':events,'term':term}
selected={'f17','f27','f4','f6','f8','f9','f91'};rows=[]
for a,b in zip(orig['functions'],cand['functions']):
 assert a['name']==b['name']
 if a['name'] not in selected:assert a==b;continue
 assert {k:v for k,v in a.items() if k!='blocks'}=={k:v for k,v in b.items() if k!='blocks'}
 an=[blocknorm(x) for x in a['blocks']];bn=[blocknorm(x) for x in b['blocks']]
 if an!=bn:
  for i,(x,y) in enumerate(zip(an,bn)):
   if x!=y:raise AssertionError((a['name'],i,x,y))
  raise AssertionError((a['name'],len(an),len(bn)))
 rows.append({'function':a['name'],'blocks':len(an),'effect_events':sum(len(x['events']) for x in an),'normalized_sha256':digest(an)})
assert len(rows)==7
out={'status':'PASS_INDEPENDENT_CORE_EFFECT_AND_OPERAND_NORMALIZATION','selected_functions':rows,'original_f37_exact_callee_body':f37,'unchanged_nonselected_functions':119,'pure_normalization':'exact immutable operand identities; only total scalar operations normalized, u64 and usize unsigned 64-bit aliases; original f37 call expands to exact same single checked word read; other effects and checked operations remain ordered','no_budget_tick_equivalence_claim':True}
(D/'core-proof.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out['status'],len(rows),sum(x['blocks'] for x in rows),sum(x['effect_events'] for x in rows))
