"""Independently re-read exact source, actual objects, ordinary machine expression/ABI and compact reconstruction."""
from pathlib import Path
import json,hashlib,gzip,sys,base64,z3
from hepta.hia_agent_assembly import assemble_program_with_map
from target import ordinary_graph,verify_object
from decoder import expected,decode,decode_part,canonical
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
def req(x,m):
 if not x:raise ValueError(m)
srcbase=Path(sys.argv[1]).resolve();stack=Path(sys.argv[2]).resolve();reg=Path(sys.argv[3]).resolve();checks=rows=0;results=[];a,b=z3.BitVecs('a b',64)
for d in ('output','output-repeat'):
 o=H/d;src=srcbase/d;q=json.loads((o/'report.json').read_bytes());sources={z['name']:z for z in json.loads((src/'controls.json').read_bytes())['sources']};raw=gzip.decompress((o/'abi.json.gz').read_bytes());abi=json.loads(raw)
 req(q['source_receipt_sha256']==h(src/'report.json') and q['decoder_sha256']==h(H/'decoder.py') and q['observer_sha256']==h(stack/'observer.so')==h(reg/'observer.so') and q['abi_raw_sha256']==sha(raw) and q['abi_gzip_sha256']==h(o/'abi.json.gz'),'exact actual source/planner-proof/observer/ABI identities');checks+=5
 req(q['actual_machine_objects']==len(q['actual_profile_objects'])==120 and q['actual_direct_unsat']==120 and not q['direct_unknown'] and q['independent_structural_exact']==120,'exact actual all-input 120 direct UNSAT and structural, no unknown');checks+=1
 for label,z in q['actual_profile_objects'].items():
  name=z['name'];s=sources[name];rawsrc=(o/(name+'.hepta')).read_bytes();core=(o/(name+'.core.json')).read_bytes();c,mp=assemble_program_with_map(rawsrc);sym,ops,ret,desc=ordinary_graph(c)
  req(rawsrc==(src/(name+'.hepta')).read_bytes() and sha(rawsrc)==z['raw_source_sha256']==s['source_sha256'] and c.canonical_bytes==core==(src/(name+'.core.json')).read_bytes() and c.sha256==z['actual_core_sha256']==s['core_sha256'] and mp==s['ordinary_source_map'] and desc==z['native_descriptor']==s['native_descriptor']['actual_words'] and sym==z['actual_public_symbol'],'exact prior actual native descriptor and independent ordinary Core/map proof input');checks+=1
  obj=(o/(label+'.o')).read_bytes();code=bytes.fromhex(z['actual_native_code_hex']);link=(o/(label+'.so')).read_bytes();identity=z['sealed_mapping_identity'];off=identity['symbols'][sym]['file_offset']
  req(sha(obj)==z['object_sha256'] and sha(code)==z['native_code_sha256'] and verify_object(obj,code,sym)==z['object_binding'] and sha(link)==z['linked_sha256'] and link[off:off+len(code)]==code and identity['symbols'][sym]['permissions']=='r-xp','exact actual ELF and linked sealed full machine bytes');checks+=1
  if z['variant'].startswith('stack'):got,_=decode(code,len(ops),a,b);assembled=bytes.fromhex(''.join(r[4] for r in z['actual_native_plan_trace']))
  else:
   x,_,done=decode_part(code,{7:a,6:b},True);req(done,'independent whole register machine return');got=x[0];trace=z['actual_native_plan_trace'];assembled=bytes.fromhex(''.join(r['machine_hex'] for r in trace['steps'])+trace['tail_hex'])
  want=expected(ops,ret,a,b);req(assembled==code and canonical(got)==canonical(want) and sha(repr(canonical(got)).encode())==z['independent_exact_normal_form_sha256'],'independent re-decode full machine text and exact native segment sequence');checks+=1
  proof=o/(label+'.smt2');req(h(proof)==z['proof_sha256'] and z['direct_proof']=='unsat','actual preserved complete query');solver=z3.Solver();solver.set(timeout=5000 if z['variant'].startswith('stack') else 1500);solver.from_file(str(proof));req(solver.check()==z3.unsat,'independent preserved exact SMT query re-execution');checks+=1
  vals=abi[label];req(sha(wire(vals))==z['actual_abi_rows_sha256'] and len(vals)==z['actual_abi_calls']==512,'actual complete ABI rows identity');checks+=1
  for x,y,w,g in vals:req((expected(ops,ret,x,y)&MASK)==w==g,'independent actual full ABI numeric result');rows+=1
 for z in q['lemmas']:
  proof=o/(f'lemma-{z["op"]}.smt2');req(z['result']=='unsat' and h(proof)==z['proof_sha256'],'fresh exact independent normal form lemma');s=z3.Solver();s.from_file(str(proof));req(s.check()==z3.unsat,'fresh lemma recheck');checks+=1
 req(len(q['actual_register_pressure_refusals'])==3 and all(x['partial_not_executed'] and x['independent_policy_no_free_register'] and x['name']+'-register' not in q['actual_profile_objects'] and not (o/(x['name']+'-register.o')).exists() for x in q['actual_register_pressure_refusals']),'three actual native pressure refusals no alternative execution');checks+=1
 req(len(q['malformed_profile_controls'])==123 and all(x['stack_refusal']==0xffffffff and x['register_refusal']==MASK and x['not_executed'] for x in q['malformed_profile_controls']),'exact actual both profile malformed descriptor controls');checks+=1
 for z in q['mutants_not_executed']:
  req(z['not_executed'],'actual mutant never executed')
  if 'proof_sha256' in z:
   proof=o/(z['name']+'.smt2');req(z['result']=='sat' and h(proof)==z['proof_sha256'],'actual independent semantic mutant SAT query');s=z3.Solver();s.from_file(str(proof));req(s.check()==z3.sat,'preserved explicit SAT mutation recheck')
  else:req(z['actual_decoder_refusal'],'actual malformed target refused')
  checks+=1
 results.append({'report_sha256':h(o/'report.json'),'actual_machine_objects':q['actual_machine_objects'],'actual_native_queries':q['actual_native_queries'],'actual_direct_unsat':q['actual_direct_unsat'],'actual_abi_calls':q['actual_abi_calls'],'actual_abi_raw_sha256':sha(raw)})
req(results[0]==results[1],'exact two repeated complete machine reports')
D=H/'compact';m=json.loads((D/'manifest.json').read_bytes());o=H/'output';q=json.loads((o/'report.json').read_bytes())
def unpack(x):
 global checks
 f=D/x['path'];r=gzip.decompress(f.read_bytes());req(h(f)==x['gzip_sha256'] and sha(r)==x['raw_sha256'] and len(r)==x['raw_bytes'] and f.stat().st_size==x['gzip_bytes'],'exact compact lossless identity');checks+=1;return r
req(unpack(m['report'])==(o/'report.json').read_bytes(),'exact compact original actual report')
objects=json.loads(unpack(m['objects']));queries=json.loads(unpack(m['queries']));ab={}
for x in m['abi_groups']:
 d=json.loads(unpack(x));req(not set(d)&set(ab),'unique exact ABI groups');ab.update(d)
for sha256,v in objects.items():req(sha(bytes.fromhex(v))==sha256,'compact actual ELF identity');checks+=1
for sha256,v in queries.items():req(sha(base64.b64decode(v))==sha256,'compact actual proof identity');checks+=1
for sha256,v in ab.items():req(sha(wire(v))==sha256,'compact actual ABI identity');checks+=1
restored={}
for label,z in q['actual_profile_objects'].items():
 req(bytes.fromhex(objects[z['object_sha256']])==(o/(label+'.o')).read_bytes() and base64.b64decode(queries[z['proof_sha256']])==(o/(label+'.smt2')).read_bytes(),'exact compact actual object/query restoration');restored[label]=ab[z['actual_abi_rows_sha256']];checks+=1
req(wire(restored)==gzip.decompress((o/'abi.json.gz').read_bytes()) and sha(wire(restored))==m['original_abi_raw_sha256'],'exact complete raw ABI reconstructed');checks+=1
print(json.dumps({'status':'INDEPENDENT_STREAM_RAW_NATIVE_X64_BOTH_PROFILE_REPEAT_READBACK_PASS','identity_checks':checks,'independently_rechecked_actual_abi_rows':rows,'runs':results,'direct_SMT_reexecution':240,'whole_ISA_proved':False,'native_B3':False,'production':False},sort_keys=True,indent=2))
