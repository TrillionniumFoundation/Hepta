"""Independent full extended 9–32 native pressure target re-read; exact original target proof and bounded incidental mutant outcomes."""
from pathlib import Path
import json,hashlib,gzip,sys,base64,z3
from hepta.hia_agent_assembly import assemble_program
from qualify import verify_object
from oracle import ordinary_descriptor
from decoder import calc,expected,decode_part,REGS
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
def req(x,m):
 if not x:raise ValueError(m)
previous_dir=Path(sys.argv[1]).resolve();rawprior_dir=Path(sys.argv[2]).resolve()
previous=json.loads((previous_dir/'report.json').read_bytes());rawprior=json.loads((rawprior_dir/'report.json').read_bytes())
req(h(previous_dir/'report.json')=='09a4ff65f5b2232b134369482a67679f47124853ea73ffa4e89be5ba09ac7e0d' and h(rawprior_dir/'report.json')=='9eddeb848027ce899674ad8651ff622498503f270f686b5ff3dd1ce12ab9ec05','exact old #1804 and #1825 historical receipts')
checks=rows=live_eq=live_id=0;result=[];vs=z3.BitVecs('a b c d',64);mutation_outcomes=[];original_q=0;rebuilt_q=0;equiv=0
def same(a,b):
 global live_eq,live_id
 if z3.eq(a,b):live_id+=1;return
 s=z3.Solver();s.set(timeout=10000);s.add(a!=b);req(s.check()==z3.unsat,'actual independently re-decoded live register expression equivalence');live_eq+=1
def vals_for(ops):
 vals=list(vs)
 for op,a,b,c,d in ops:vals.append(calc(op,vals[a],vals[b]) if op<=6 else z3.If(z3.ULT(vals[a],vals[b]) if op==7 else vals[a]<vals[b],vals[c],vals[d]))
 return vals
for path in ('output','output-repeat'):
 o=H/path;q=json.loads((o/'report.json').read_bytes());raw=gzip.decompress((o/'abi.json.gz').read_bytes());abi=json.loads(raw)
 req(q['native_source_sha256']==h(H/'pressure.hepta') and q['native_core_sha256']==assemble_program((H/'pressure.hepta').read_bytes()).sha256 and q['native_object_sha256']==h(o/'planner.o') and q['native_linked_sha256']==h(o/'planner.so') and q['oracle_sha256']==h(H/'oracle.py') and q['decoder_sha256']==h(H/'decoder.py') and q['abi_raw_sha256']==sha(raw) and q['abi_gzip_sha256']==h(o/'abi.json.gz'),'exact actual planner/source/decoder/ABI identity');checks+=8
 req(q['prior_1804_report_sha256']==h(previous_dir/'report.json') and q['prior_1825_report_sha256']==h(rawprior_dir/'report.json') and q['decoder_sha256']==h(previous_dir.parent/'decoder.py'),'exact immutable historical inputs and decoder');checks+=1
 req(set(len(z['ordinary_ops']) for z in q['actual_sources'].values())==set(range(9,33)) and len(q['actual_sources'])==55,'actual all widths9 through32 covered independently')
 req(q['actual_machine_objects']==len(q['actual_profile_objects'])==95 and q['actual_direct_unsat']==95 and len(q['actual_pressure_refusals'])==15 and not q['actual_target_unproved_not_executed'],'exact actual complete 95 accepted proof variants and genuine15 pressure refusals, no target unknown');checks+=1
 for name,z in q['actual_sources'].items():
  rawsrc=(o/(name+'.hepta')).read_bytes();c=assemble_program(rawsrc);native_rows,ops,ret=ordinary_descriptor(c)
  req(sha(rawsrc)==z['source_sha256'] and c.sha256==z['core_sha256']==h(o/(name+'.core.json')) and native_rows==z['native_rows'] and wire(ops)==wire(z['ordinary_ops']) and ret==z['ordinary_return'],'actual ordinary pure fixture exact source and independently verified row28 semantics');checks+=1
  live={ret};btrace=z['actual_backward_trace'];req(len(btrace)==len(ops),'exact actual backward trace complete')
  for ix,step in enumerate(btrace):
   slot=len(ops)-ix;out=slot+3;op,a,b,yes,no=ops[slot-1];req(step['slot']==slot and step['row']==native_rows[slot-1] and step['after']==sum(1<<v for v in live),'actual backwards input source row/state')
   if out in live:live.remove(out);live.update((a,b));live.update((yes,no) if op>=7 else ())
   req(step['before']==sum(1<<v for v in live),'independent exact four-ary predecessor frontier');checks+=1
 for key,z in q['actual_profile_objects'].items():
  name=z['name'];s=q['actual_sources'][name];ops=s['ordinary_ops'];ret=s['ordinary_return'];b=s['actual_backward_trace'];after={x['slot']:x['after'] for x in b};values=vals_for(ops);budget=z['budget'];req(z['native_descriptor']==s['native_rows'] and z['raw_source_sha256']==s['source_sha256'] and z['actual_core_sha256']==s['core_sha256'],'exact actual source and native descriptor identity');checks+=1
  regs=dict(zip((7,6,2,1),vs));assembled=bytearray();oldmap=[63,3,2,1,0,63,63,63,63]
  for step in z['actual_native_plan_trace']:
   slot=step['slot'];op,a,b,c,d=ops[slot-1];live=after[slot];out=slot+3;newmap=step['after_map'];seg=bytes.fromhex(step['machine_hex']);strat=step['native_strategy'];req(oldmap==step['before_map'] and step['after_live']==live and step['row']==s['native_rows'][slot-1],'actual forward state continuity and exact native row');regs,decoded,done=decode_part(seg,regs);req(not done and wire(decoded)==wire(step['decoded']),'actual independent exact decoded segment')
   req(all(v==63 for v in newmap[budget:]) and len([v for v in newmap if v!=63])==len(set(v for v in newmap if v!=63)),'actual budget physical uniqueness')
   if strat==0:req(not seg and not ((live>>out)&1) and newmap==oldmap,'dead forward row exact refusal to emit')
   else:
    dest=newmap.index(out);old=oldmap[dest];req(old==63 or not ((live>>old)&1),'native strategy only reuses dead or free register')
    if strat==1:req(op<=6 and old==a,'arithmetic left reuse')
    elif strat==2:req(op<=6 and op!=2 and old==b,'commutative right reuse')
    elif strat==3:req(op<=6 and dest not in (oldmap.index(a),oldmap.index(b)),'arithmetic separate available dest')
    elif strat==4:req(op>=7 and old==d and decoded[0][0]=='cmp','select false-arm reuse')
    elif strat==5:req(op>=7 and old==c and decoded[0][0]=='cmp' and any(isinstance(x[0],int) and x[0] in (67,77) for x in decoded),'select true-arm inverse reuse')
    elif strat==6:req(op>=7 and dest not in (oldmap.index(c),oldmap.index(d)) and decoded[0][0]=='cmp','compare before available non-arm overwrite')
    else:raise ValueError('unknown strategy')
   for v in range(slot+4):
    if (live>>v)&1:req(v in newmap,'live SSA slot mapped');phy=REGS[newmap.index(v)];req(phy in regs,'live physical register defined');same(regs[phy],values[v])
   oldmap=newmap;assembled.extend(seg);checks+=1
  tail=bytes.fromhex(z['tail_hex']);assembled.extend(tail);code=bytes.fromhex(z['actual_native_code_hex']);req(bytes(assembled)==code,'actual native full row segments and return exact')
  whole,decoded,done=decode_part(code,dict(zip((7,6,2,1),vs)),True);req(done and wire(decoded)==wire(z['decoded_instructions']),'whole independent exact decoded machine')
  solver=z3.Solver();solver.set(timeout=10000);solver.add(whole[0]!=expected(ops,ret,vs));proof=o/(key+'.smt2');req(h(proof)==z['proof_sha256'] and z['direct_proof']=='unsat','actual original direct proof query bytes');orig=z3.Solver();orig.set(timeout=10000);orig.from_file(str(proof));req(orig.check()==z3.unsat and solver.check()==z3.unsat,'actual exact preserved and independently rebuilt direct SMT UNSAT');original_q+=1;rebuilt_q+=1
  eq=z3.Solver();eq.set(timeout=10000);eq.add(z3.Xor(z3.And(*orig.assertions()),z3.And(*solver.assertions())));req(eq.check()==z3.unsat,'actual original/rebuilt assertion equivalence');equiv+=1;checks+=1
  obj=(o/(key+'.o')).read_bytes();linked=(o/(key+'.so')).read_bytes();sym=z['actual_public_symbol'];identity=z['sealed_mapping_identity'];off=identity['symbols'][sym]['file_offset'];req(sha(obj)==z['object_sha256'] and sha(code)==z['native_code_sha256'] and verify_object(obj,code,sym)==z['object_binding'] and sha(linked)==z['linked_sha256'] and linked[off:off+len(code)]==code and identity['symbols'][sym]['permissions']=='r-xp','exact complete actual ELF and linked native byte identity');checks+=1
  ar=abi[key];req(sha(wire(ar))==z['actual_abi_rows_sha256'] and len(ar)==z['actual_abi_calls']==512,'exact raw full four-arg ABI rows');checks+=1
  for a,b,c,d,w,g in ar:req(expected(ops,ret,(a,b,c,d))==w==g,'independently recomputed actual ABI numeric result');rows+=1
 for x in q['actual_pressure_refusals']:
  name=x['source'];z=q['actual_sources'][name];slot=x['slot'];oldmap=x['before_map'];after=x['after_live'];op,a,b,c,d=z['ordinary_ops'][slot-1];allowed=[]
  for j,v in enumerate(oldmap[:x['budget']]):
   if v!=63 and (after>>v)&1:continue
   if op<=6 and v==b and op==2 and a!=b:continue
   allowed.append(j)
  req(x['actual_refusal']==MASK and x['partial_not_executed'] and not allowed and not (o/(name+f'-budget{x["budget"]}.o')).exists(),'independent genuine extended pressure refusal, never execute partial')
  if name.startswith('pressure9_'):
   req(z['frontier_peak']==10 and all(name+f'-budget{budget}' not in q['actual_profile_objects'] for budget in (7,9)),'actual valid 10-live graph refuses both 7 and full9')
  else:req(name.startswith('pressure7_') and x['budget']==7 and z['frontier_peak']==9 and name+'-budget9' in q['actual_profile_objects'],'actual valid9-live graph separate9 accepted, restricted7 refused')
  req(not x.get('partial_live_unknowns'),'no hidden unproved partial checks');checks+=1
 req(len(q['actual_compare_before_overwrite_alias_controls'])==12,'all actual shifted extended signed/unsigned pressure alias controls')
 for x in q['actual_compare_before_overwrite_alias_controls']:
  z=q['actual_profile_objects'][x['key']];st=z['actual_native_plan_trace'][x['slot']-1];op,a,b,yes,no=z['ordinary_ops'][x['slot']-1];dest=st['after_map'].index(x['slot']+3);old=st['before_map'][dest];req(st['native_strategy']==6 and old in (a,b) and x['old_comparison_value']==old and x['physical_register']==REGS[dest] and st['decoded'][0][0]=='cmp' and wire(x['actual_decoded'])==wire(st['decoded']),'independent actual CMP captures relation before dead comparison register overwrite at extended ordinal');checks+=1
 req(len(q['actual_right_dead_reuse_controls'])==4,'actual shifted high-ordinal commutative right-dead controls')
 for x in q['actual_right_dead_reuse_controls']:
  z=q['actual_profile_objects'][x['key']];st=z['actual_native_plan_trace'][x['slot']-1];req(st['native_strategy']==x['actual_strategy']==2 and st['before_map'][st['after_map'].index(st['slot']+3)]==1 and wire(st['decoded'])==wire(x['actual_decoded']),'actual native right-dead reuse at high ordinal');checks+=1
 req(len(q['actual_prior_1825_machine_replay'])==4 and all(x['new_width_refused'] and x['old_actual_machine_sha256']==rawprior['actual_profile_objects'][x['name']+f'-budget{x["budget"]}']['native_code_sha256'] for x in q['actual_prior_1825_machine_replay']),'actual exact old #1825 native code replay and new width old refusal');checks+=1
 req(q['historical_incidental_unknowns_not_retried']==[{'label':x['label'],'proof_sha256':x['proof_sha256'],'reason':x['reason_unknown'],'not_retried':True} for x in previous['mutants_not_executed'] if x.get('result')=='unknown'],'exact historical #1804 incidental unknown proof references only not retried');checks+=1
 req(len(q['malformed_profile_controls'])==165 and len(q['explicit_malformed_controls'])==17 and all(x['actual_refusal']==MASK and x['not_executed'] for x in q['malformed_profile_controls']) and all(x['not_executed'] for x in q['explicit_malformed_controls']),'all actual malformed forward/back transport refusals');checks+=1
 muttot={'sat':0,'unsat':0,'unknown':0,'malformed':0,'sat_model_verified':0,'unsat_replayed':0,'unknown_not_retried':0}
 for x in q['mutants_not_executed']:
  req(x['not_executed'],'no mutated bytes executed')
  if 'proof_sha256' not in x:req(x['actual_decoder_refusal'],'actual malformed decode refusal');muttot['malformed']+=1;checks+=1;continue
  proof=o/(x['name']+'.smt2');req(h(proof)==x['proof_sha256'],'exact actual mutated query preserved');outcome=x['result'];muttot[outcome]+=1
  if outcome=='unknown':req(x['not_a_proof'] and bool(x['reason_unknown']),'actual bounded incidental unknown never reclassified');muttot['unknown_not_retried']+=1;checks+=1;continue
  z=q['actual_profile_objects'][x['label']];rr,_,done=decode_part(bytes.fromhex(x['mutant_hex']),dict(zip((7,6,2,1),vs)),True);req(done,'actual mutant decode');expr=rr[0]!=expected(z['ordinary_ops'],z['ordinary_return_slot'],vs)
  if outcome=='sat':
   concrete=z3.simplify(z3.substitute(expr,*[(v,z3.BitVecVal(k,64)) for v,k in zip(vs,x['counterexample'])]));req(z3.is_true(concrete),'actual preserved mutation SAT witness independently verified');muttot['sat_model_verified']+=1
  else:
   sol=z3.Solver();sol.set(timeout=10000);sol.from_file(str(proof));req(sol.check()==z3.unsat,'actual incidental UNSAT mutation exact replay');muttot['unsat_replayed']+=1
  checks+=1
 req(muttot['sat']==16 and muttot['sat_model_verified']==16 and muttot['malformed']==4 and muttot['unknown']==0,'actual new targeted sign-sensitive mutants all SAT and malformed controls unexecuted');mutation_outcomes.append(muttot);result.append({'report_sha256':h(o/'report.json'),'actual_machine_objects':q['actual_machine_objects'],'actual_direct_unsat':q['actual_direct_unsat'],'actual_abi_calls':q['actual_abi_calls'],'actual_abi_raw_sha256':sha(raw),'actual_native_queries':q['actual_native_queries'],'actual_pressure_refusals':len(q['actual_pressure_refusals']),'actual_strategy_counts':q['actual_strategy_counts'],'mutation_outcomes':muttot})
 # Exact whole target report fields must repeat; independently record incidental solver variation without reclassifying.
 if path=='output':first=q
 else:
  a=dict(first);b=dict(q);ma=a.pop('mutants_not_executed');mb=b.pop('mutants_not_executed');req(a==b and ma==mb,'all complete actual extended target, source, planner traces, ABI, mutations and refusal results repeat exactly')
  req([(x['name'],x.get('label'),x.get('mutant_hex')) for x in ma]==[(x['name'],x.get('label'),x.get('mutant_hex')) for x in mb],'exact repeated incidental mutation input roster unchanged')
D=H/'compact';m=json.loads((D/'manifest.json').read_bytes());o=H/'output';q=json.loads((o/'report.json').read_bytes())
def unpack(x):
 global checks
 f=D/x['path'];r=gzip.decompress(f.read_bytes());req(h(f)==x['gzip_sha256'] and sha(r)==x['raw_sha256'] and len(r)==x['raw_bytes'] and f.stat().st_size==x['gzip_bytes'],'exact compact lossless identity');checks+=1;return r
fixtures=json.loads(unpack(m['fixtures']));req(all(base64.b64decode(v)==(o/k).read_bytes() for k,v in fixtures.items()) and len(fixtures)==2*len(q['actual_sources']),'exact compact ordinary source/Core fixture identity');checks+=len(fixtures)
req(unpack(m['report'])==(o/'report.json').read_bytes() and unpack(m['repeat_report'])==(H/'output-repeat/report.json').read_bytes(),'exact both complete actual target reports')
objects=json.loads(unpack(m['objects']));queries=json.loads(unpack(m['queries']));ab={}
for x in m['abi_groups']:
 d=json.loads(unpack(x));req(not set(d)&set(ab),'exact unique ABI groups');ab.update(d)
for k,v in objects.items():req(sha(bytes.fromhex(v))==k,'compact actual object identity');checks+=1
for k,v in queries.items():req(sha(base64.b64decode(v))==k,'compact actual SMT identity');checks+=1
for k,v in ab.items():req(sha(wire(v))==k,'compact actual ABI identity');checks+=1
restored={}
for key,z in q['actual_profile_objects'].items():
 req(bytes.fromhex(objects[z['object_sha256']])==(o/(key+'.o')).read_bytes() and base64.b64decode(queries[z['proof_sha256']])==(o/(key+'.smt2')).read_bytes(),'exact compact actual object/query bytes');restored[key]=ab[z['actual_abi_rows_sha256']];checks+=1
req(wire(restored)==gzip.decompress((o/'abi.json.gz').read_bytes()) and sha(wire(restored))==m['original_abi_raw_sha256'],'exact complete original ABI aggregate restored');checks+=1
lem=json.loads((H/'lemma/lemma.json').read_bytes());forbidden=[]
for name,x in lem['queries'].items():
 f=H/'lemma'/(name+'.smt2');req(h(f)==x['query_sha256'],'exact finite geometry lemma query');sl=z3.Solver();sl.set(timeout=10000);sl.from_file(str(f));req(str(sl.check())==x['result'],'independent finite geometry lemma replay');checks+=1
print(json.dumps({'status':'INDEPENDENT_CONDITIONAL_PRESSURE_9_32_NATIVE_REPEAT_READBACK_PASS','identity_checks':checks,'independently_rechecked_actual_abi_rows':rows,'direct_SMT_reexecution':original_q,'rebuilt_direct_SMT':rebuilt_q,'original_rebuilt_formula_equivalence':equiv,'independent_live_identical_checks':live_id,'independent_live_unsat_checks':live_eq,'runs':result,'whole_ISA_proved':False,'native_B3':False,'production':False},sort_keys=True,indent=2))
