"""Exact two metadata receipts independently re-read source, liveness and deterministic homes."""
from pathlib import Path
import sys,json,hashlib,z3,collections
from hepta.hia_agent_assembly import assemble_program
from oracle import ordinary_descriptor
H=Path(__file__).resolve().parent;src,prior,stack=map(Path,sys.argv[1:4]);sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes())
def req(x,m):
 if not x:raise ValueError(m)
actual_raw=json.loads((src/'controls.json').read_bytes());old=json.loads((prior/'report.json').read_bytes());allstack={x['source']:x for x in json.loads((stack/'REPORT.json').read_bytes())['actual_cases']};olds={x['source'] for x in old['actual_pressure_refusals'] if x['budget']==9};checks=0;rows=0;stores=0;loads=0
results=[];mask=lambda xs:sum(1<<x for x in xs)
for out in (H/'output',H/'output-repeat'):
 r=json.loads((out/'report.json').read_bytes());req(h(H/'spill.hepta')==r['native_source_sha256'] and h(out/'planner.o')==r['native_object_sha256'] and h(out/'planner.so')==r['native_linked_sha256'] and h(src/'report.json')==r['exact_raw_receipt_sha256'] and h(prior/'report.json')==r['exact_no_spill_receipt_sha256'] and h(stack/'REPORT.json')==r['exact_full_stack_report_sha256'],'exact actual identity')
 checks+=6
 for z in actual_raw['sources']:
  name=z['name'];a=r['actual_source_scope'][name];raw=(src/(name+'.hepta')).read_bytes();c=assemble_program(raw);words,ops,ret=ordinary_descriptor(c);n=len(ops);req(a['native_rows']==z['native_descriptor']['native_rows']==words and a['native_header']==z['native_descriptor']['actual_header']==n|(ret<<6) and sha(raw)==z['source_sha256']==a['source_sha256'] and c.sha256==a['ordinary_core_sha256'],'actual native source and independent ordinary Core')
  req(a['actual_backward_trace']==z['actual_native_planner_backward'],'exact old actual native frontier');checks+=2
  m=[0,1,2,3,63,63];homes=set();length=13;stcount=ldcount=0;frame=16*((n+5)//2);req(a['frame']==frame and frame>=8*(n+4) and frame<=288,'original exact frame size')
  for i,x in enumerate(a['actual_native_metadata'],1):
   op,p,q,t,f=ops[i-1];outslot=i+3;after=x['after'];active={v for v in range(n+4) if after>>v&1};req(x['before_map']==m and x['before_homes']==mask(homes) and x['row']==words[i-1],'exact native state continuity and source stream')
   b=next(b for b in a['actual_backward_trace'] if b['slot']==i);req(b['after']==after and {v for v in range(n+4) if b['before']>>v&1}<=set(m)|homes,'all actual live sites covered prior to step')
   if outslot not in active:
    req(x['after_map']==m and x['after_homes']==mask(homes) and x['length']==x['strategy']==x['stack_accesses']==0 and not x['loads'] and x['store'] is None,'dead operation no emitted code or state change')
   else:
    # Independent policy: lexicographic eviction cost group then register ordinal.
    cost=lambda j:(0 if m[j]==63 or m[j] not in active else 1 if m[j] in homes else 2,j)
    dest=min(range(6),key=cost);v=m[dest];spill=cost(dest)[0]==2;ls=[k for k in ([p,q] if op<=6 else [p,q,f,t]) if k not in m]
    req(set(ls)<=homes and all(0<=8*k and 8*k+8<=frame for k in ls),'only defined prior home reads within exact frame')
    if spill:req(v not in homes and v in active and 8*v+8<=frame,'only live and not already backed victim store');homes.add(v)
    want=(8 if p in ls else 3)+(8 if q in ls else 0)+(4 if op==3 else 3) if op<=6 else 8*(p not in m)+8*(q not in m)+3+(8 if f not in m else 3)+8*(t not in m)+4
    m[dest]=outslot;want+=8*spill+3
    req(x['after_map']==m and x['after_homes']==mask(homes) and x['strategy']==1+dest+8*spill and x['length']==want and x['stack_accesses']==len(ls)+spill and x['loads']==ls and x['store']==(v if spill else None),'actual no-fallback native transition exact')
    req(active<=set(m)|homes and len(set(y for y in m if y!=63))==len([y for y in m if y!=63]),'live coverage and map uniqueness');stcount+=spill;ldcount+=len(ls)
   length+=x['length'];rows+=1;checks+=1
  fm=int(ret not in m);req(not fm or ret in homes,'return reads defined home only');length+=16 if fm else 11;ldcount+=fm
  req((length,stcount,ldcount)==(a['native_text_length'],a['native_stack_stores'],a['native_stack_loads']) and a['finish_home_read']==fm and a['old_full9_refusal_preserved']==(name in olds),'complete source metadata aggregate')
  if name in allstack:req(a['all_stack_prior_text_length']==len(bytes.fromhex(allstack[name]['actual_code_hex'])) and a['all_stack_prior_accesses']==allstack[name]['actual_stack_accesses'],'same exact prior all-stack source')
  checks+=1;stores+=stcount;loads+=ldcount
 req(len(r['malformed_controls'])==18 and all(x['actual'] in (0,(1<<64)-1) for x in r['malformed_controls']),'exact malformed metadata refusal roster');checks+=1
 results.append({'report_sha256':h(out/'report.json'),'native_queries':sum(r['actual_queries'].values()),'source_descriptors':r['actual_source_descriptors'],'same55_new_text':r['same55_new_native_text_metadata'],'same55_new_accesses':r['same55_new_native_stack_access_metadata']})
req(results[0]==results[1],'byte-identical actual run receipts')
lm=json.loads((H/'lemma/lemma.json').read_bytes());lemmas=collections.Counter()
for name,x in lm['queries'].items():
 p=H/'lemma'/(name+'.smt2');req(h(p)==x['query_sha256'],'exact preserved lemma query');s=z3.Solver();s.set(timeout=10000);s.from_file(str(p));got=str(s.check());req(got==x['result'],'actual preserved bounded symbolic lemma replay');lemmas[got]+=1;checks+=1
print(json.dumps({'status':'INDEPENDENT_SPILL_METADATA_REPEAT_READBACK_PASS','runs':results,'independent_row_transitions':rows,'verified_stack_stores':stores,'verified_stack_loads':loads,'identity_checks':checks,'lemmas':lemmas,'no_target_bytes_queried':True,'ordinary_validation_required':True,'production':False},sort_keys=True,indent=2))
