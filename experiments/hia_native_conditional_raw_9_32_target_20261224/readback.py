"""Independent full raw-native pressure target readback; original code/ABI replay and precise fresh target proof."""
from pathlib import Path
import json,hashlib,gzip,sys,base64,z3
from collections import Counter
from hepta.hia_agent_assembly import assemble_program
from target import verify_object
from oracle import ordinary_descriptor
from decoder import calc,expected,decode_part,REGS
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
def req(x,m):
 if not x:raise ValueError(m)
sourcebase=Path(sys.argv[1]).resolve();planner_dir=Path(sys.argv[2]).resolve();observer_dir=Path(sys.argv[3]).resolve();prior=json.loads((planner_dir/'report.json').read_bytes());req(h(planner_dir/'report.json')=='218cc2724e64e5d10e3aeca99f97114087d9e8308195082aa8d56c721dc139d6','exact original #1841 prior target report')
rawprior=gzip.decompress((planner_dir/'abi.json.gz').read_bytes());req(sha(rawprior)==prior['abi_raw_sha256'],'actual exact old common ABI input/output corpus');priorabi=json.loads(rawprior)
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
 o=H/path;src=sourcebase/path;q=json.loads((o/'report.json').read_bytes());source_report=json.loads((src/'report.json').read_bytes());source_controls={x['name']:x for x in json.loads((src/'controls.json').read_bytes())['sources']};raw=gzip.decompress((o/'abi.json.gz').read_bytes());abi=json.loads(raw)
 req(q['source_receipt_sha256']==h(src/'report.json') and q['source_trace_sha256']==source_report['raw_trace_sha256'] and q['unchanged_1841_planner_report_sha256']==h(planner_dir/'report.json') and q['unchanged_1841_planner_sha256']==h(planner_dir/'planner.so') and q['native_planner_core_sha256']==prior['native_core_sha256'] and q['oracle_sha256']==h(H/'oracle.py') and q['decoder_sha256']==h(H/'decoder.py') and q['observer_sha256']==h(observer_dir/'observer.so') and q['abi_raw_sha256']==sha(raw) and q['abi_gzip_sha256']==h(o/'abi.json.gz'),'exact source-stage, unchanged planner, decoder and actual ABI receipt identities');checks+=10
 req(q['actual_machine_objects']==len(q['actual_profile_objects'])==99 and q['actual_direct_unsat']==99 and not q['actual_target_unproved_not_executed'] and q['actual_historical_target_matches']==95,'exact all current target objects original whole-code proof complete plus95 historical matches');checks+=1
 for name,z in q['actual_sources'].items():
  rawsrc=(o/(name+'.hepta')).read_bytes();c=assemble_program(rawsrc);native_rows,ops,ret=ordinary_descriptor(c)
  original=source_controls[name];req(rawsrc==(src/(name+'.hepta')).read_bytes() and sha(rawsrc)==z['source_sha256']==original['source_sha256'] and c.sha256==z['core_sha256']==h(o/(name+'.core.json'))==h(src/(name+'.core.json')) and native_rows==z['native_rows']==original['native_descriptor']['native_rows'] and wire(ops)==wire(z['ordinary_ops']) and ret==z['ordinary_return'] and z['native_header']==original['native_descriptor']['actual_header']==len(ops)|(ret<<6),'actual raw source-derived row28 semantics and exact new 9–32 raw source/Core/header');checks+=1
  live={ret};btrace=z['actual_backward_trace'];req(len(btrace)==len(ops),'exact actual backward trace complete')
  for ix,step in enumerate(btrace):
   slot=len(ops)-ix;out=slot+3;op,a,b,yes,no=ops[slot-1];req(step['slot']==slot and step['row']==native_rows[slot-1] and step['after']==sum(1<<v for v in live),'actual backwards input source row/state')
   if out in live:live.remove(out);live.update((a,b));live.update((yes,no) if op>=7 else ())
   req(step['before']==sum(1<<v for v in live),'independent exact four-ary predecessor frontier');checks+=1
 for key,z in q['actual_profile_objects'].items():
  name=z['name'];s=q['actual_sources'][name];ops=s['ordinary_ops'];ret=s['ordinary_return'];b=s['actual_backward_trace'];after={x['slot']:x['after'] for x in b};values=vals_for(ops);budget=z['budget'];req(z['native_descriptor']==s['native_rows'] and z['native_header']==s['native_header'] and z['raw_source_sha256']==s['source_sha256'] and z['actual_core_sha256']==s['core_sha256'],'exact actual raw source and native descriptor identity');checks+=1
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
  if z['historical_target_exact']:
   hit=prior['actual_profile_objects'][key];req(code.hex()==hit['actual_native_code_hex'] and wire(z['actual_native_plan_trace'])==wire(hit['actual_native_plan_trace']) and z['tail_hex']==hit['tail_hex'] and z['object_sha256']==hit['object_sha256'] and z['linked_sha256']==hit['linked_sha256'] and wire(ar)==wire(priorabi[key]),'fresh actual historical target bytes, trace, ELF/link and ABI exact agreement');checks+=1
 for x in q['actual_pressure_refusals']:
  name=x['source'];z=q['actual_sources'][name];slot=x['slot'];oldmap=x['before_map'];after=x['after_live'];op,a,b,c,d=z['ordinary_ops'][slot-1];allowed=[]
  for j,v in enumerate(oldmap[:x['budget']]):
   if v!=63 and (after>>v)&1:continue
   if op<=6 and v==b and op==2 and a!=b:continue
   allowed.append(j)
  req(x['budget'] in (7,9) and x['actual_refusal']==MASK and x['partial_not_executed'] and not allowed and not (o/(name+'-budget'+str(x['budget'])+'.o')).exists() and not x['partial_live_unknowns'] and x==next(y for y in prior['actual_pressure_refusals'] if y['source']==name and y['budget']==x['budget']),'independent genuine restricted-budget pressure refusal, no auto fallback');checks+=1
 req(len(q['actual_compare_alias_controls'])==12,'actual four signed/unsigned pressure alias controls')
 for alias in q['actual_compare_alias_controls']:
  z=q['actual_profile_objects'][alias['key']];slot=alias['slot'];step=z['actual_native_plan_trace'][slot-1];op,a,b,yes,no=z['ordinary_ops'][slot-1];dest=step['after_map'].index(slot+3);old=step['before_map'][dest];req(step['native_strategy']==6 and old in (a,b) and alias['old_comparison_value']==old and alias['physical_register']==REGS[dest] and step['decoded'][0][0]=='cmp' and wire(alias['actual_decoded'])==wire(step['decoded']),'actual captured flags before compare operand overwrite');checks+=1
 req(len(q['actual_right_reuse_controls'])==4 and q['actual_right_reuse_controls']==prior['actual_right_dead_reuse_controls'],'actual four exact prior right-dead reuse controls')
 for x in q['actual_right_reuse_controls']:
  z=q['actual_profile_objects'][x['key']];st=z['actual_native_plan_trace'][x['slot']-1];req(st['native_strategy']==2 and wire(st['decoded'])==wire(x['actual_decoded']),'actual high-ordinal commutative right reuse proof');checks+=1
 req(len(q['actual_pressure_refusals'])==15 and sum(x['budget']==9 for x in q['actual_pressure_refusals'])==5,'actual full9 pressure controls unexecuted')
 req(q['actual_original_explicit_malformed_controls']==prior['explicit_malformed_controls'] and len(q['actual_original_explicit_malformed_controls'])==17,'all exact original explicit bad pressure transport controls freshly refused');checks+=1
 req(len(q['malformed_profile_controls'])==171 and all(x['actual_refusal']==MASK and x['not_executed'] for x in q['malformed_profile_controls']),'all actual source-derived malformed rows refuse both budgets');checks+=1
 req(q['historical_incidental_unknowns_not_retried']==prior['historical_incidental_unknowns_not_retried'],'exact prior incidental UNKNOWN mutation query IDs historical only not retried');checks+=1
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
 req(muttot['sat']==16 and muttot['sat_model_verified']==16 and muttot['malformed']==4 and muttot['unknown']==0,'fresh specified targeted SAT/malformed mutation outcomes only');mutation_outcomes.append(muttot);result.append({'report_sha256':h(o/'report.json'),'actual_machine_objects':q['actual_machine_objects'],'actual_direct_unsat':q['actual_direct_unsat'],'actual_abi_calls':q['actual_abi_calls'],'actual_abi_raw_sha256':sha(raw),'actual_native_queries':q['actual_native_queries'],'actual_pressure_refusals':len(q['actual_pressure_refusals']),'accepted_strategy_counts_from_exact_traces':dict(Counter(str(st['native_strategy']) for z in q['actual_profile_objects'].values() for st in z['actual_native_plan_trace'])),'mutation_outcomes':muttot})
 # Exact whole target report fields must repeat; independently record incidental solver variation without reclassifying.
 if path=='output':first=q
 else:
  a=dict(first);b=dict(q);ma=a.pop('mutants_not_executed');mb=b.pop('mutants_not_executed');req(a==b and ma==mb,'all complete actual source-derived target report including fresh mutation results repeat exactly')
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
print(json.dumps({'status':'INDEPENDENT_RAW_CONDITIONAL_PRESSURE_NATIVE_TARGET_REPEAT_READBACK_PASS','identity_checks':checks,'independently_rechecked_actual_abi_rows':rows,'direct_SMT_reexecution':original_q,'rebuilt_direct_SMT':rebuilt_q,'original_rebuilt_formula_equivalence':equiv,'independent_live_identical_checks':live_id,'independent_live_unsat_checks':live_eq,'runs':result,'whole_ISA_proved':False,'native_B3':False,'production':False},sort_keys=True,indent=2))
