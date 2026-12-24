"""Independently replay exact raw/Core conditional target proof, complete ABI values and compact lossless evidence."""
from pathlib import Path
import json,hashlib,gzip,sys,base64,z3
from hepta.hia_agent_assembly import assemble_program_with_map
from target import verify_object
from oracle import ordinary_descriptor
import decoder_baseline,decoder_optimized
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def req(x,m):
 if not x:raise ValueError(m)
srcbase=Path(sys.argv[1]).resolve();base=Path(sys.argv[2]).resolve();opt=Path(sys.argv[3]).resolve();checks=rows=identical_serialized=equivalence_checks=0;results=[];vs=z3.BitVecs('a b c d',64);decoders={'baseline':decoder_baseline,'optimized':decoder_optimized}
for d in ('output','output-repeat'):
 o=H/d;src=srcbase/d;q=json.loads((o/'report.json').read_bytes());sources={z['name']:z for z in json.loads((src/'controls.json').read_bytes())['sources']};raw=gzip.decompress((o/'abi.json.gz').read_bytes());abi=json.loads(raw)
 req(q['source_receipt_sha256']==h(src/'report.json') and q['decoder_sha256']=={k:h(H/f'decoder_{k}.py') for k in decoders} and q['oracle_sha256']==h(H/'oracle.py') and q['observer_sha256']==h(base/'observer.so')==h(opt/'observer.so') and q['abi_raw_sha256']==sha(raw) and q['abi_gzip_sha256']==h(o/'abi.json.gz'),'actual exact source/decoder/ABI receipt identities');checks+=6
 req(q['actual_machine_objects']==len(q['actual_profile_objects'])==70 and q['actual_direct_unsat']==70,'exact actual 70 complete native targets original all-input direct UNSAT');checks+=1
 for key,z in q['actual_profile_objects'].items():
  name=z['name'];s=sources[name];rawsrc=(o/(name+'.hepta')).read_bytes();core=(o/(name+'.core.json')).read_bytes();c,mp=assemble_program_with_map(rawsrc);desc,ops,ret=ordinary_descriptor(c);sym=c.as_dict()['functions'][0]['name']
  req(rawsrc==(src/(name+'.hepta')).read_bytes() and sha(rawsrc)==z['raw_source_sha256']==s['source_sha256'] and c.canonical_bytes==core==(src/(name+'.core.json')).read_bytes() and c.sha256==z['actual_core_sha256']==s['core_sha256'] and mp==s['ordinary_source_map'] and desc==z['native_descriptor']==s['native_descriptor']['actual_descriptor'] and sym==z['actual_public_symbol'],'exact ordinary Core raw signed/unsigned graph and native descriptor custody');checks+=1
  obj=(o/(key+'.o')).read_bytes();code=bytes.fromhex(z['actual_native_code_hex']);link=(o/(key+'.so')).read_bytes();identity=z['sealed_mapping_identity'];off=identity['symbols'][sym]['file_offset']
  req(sha(obj)==z['object_sha256'] and sha(code)==z['native_code_sha256'] and verify_object(obj,code,sym)==z['object_binding'] and sha(link)==z['linked_sha256'] and link[off:off+len(code)]==code and identity['symbols'][sym]['permissions']=='r-xp','exact actual ELF and linked full machine byte identity');checks+=1
  dec=decoders[z['variant']];got,decoded=dec.decode(code,vs);want=dec.expected(ops,ret,vs);solver=z3.Solver();solver.set(timeout=10000);solver.add(got!=want);proof=o/(key+'.smt2');req(h(proof)==z['proof_sha256'] and z['direct_proof']=='unsat' and wire(decoded)==wire(z['decoded_instructions']),'exact original conditional proof bytes and independently reconstructed decode trace');identical_serialized+=int(sha(solver.to_smt2().encode())==h(proof))
  solver2=z3.Solver();solver2.set(timeout=10000);solver2.from_file(str(proof));req(solver2.check()==z3.unsat and solver.check()==z3.unsat,'both preserved and independently rebuilt direct SMT proof replay');eq=z3.Solver();eq.set(timeout=10000);eq.add(z3.Xor(z3.And(*solver.assertions()),z3.And(*solver2.assertions())));req(eq.check()==z3.unsat,'exact same proof assertion semantics despite optional solver serialization naming differences');equivalence_checks+=1;checks+=1
  vals=abi[key];req(sha(wire(vals))==z['actual_abi_rows_sha256'] and len(vals)==z['actual_abi_calls']==512,'exact actual complete four-u64 ABI rows');checks+=1
  for a,b,c,d,w,g in vals:req(dec.expected(ops,ret,(a,b,c,d))==decoder_baseline.expected(ops,ret,(a,b,c,d))==w==g,'independent actual signed/unsigned ABI numeric oracle');rows+=1
 req(len(q['malformed_profile_controls'])==140 and all(x['baseline_refusal']==x['optimized_refusal']==0xffffffff and x['not_executed'] for x in q['malformed_profile_controls']),'exact original both profile actual malformed descriptors refused');checks+=1
 for z in q['mutants_not_executed']:
  req(z['not_executed'],'mutation never executed')
  if 'proof_sha256' in z:
   proof=o/(z['name']+'.smt2');req(h(proof)==z['proof_sha256'],'actual exact sign-mode mutated query');solver=z3.Solver();solver.set(timeout=10000);solver.from_file(str(proof));req(str(solver.check())==z['result'],'exact signed/unsigned mutation outcome independently re-executed')
   if z['result']=='sat':req(len(z['counterexample'])==4,'actual signed/unsigned concrete SAT model kept')
  else:req(z['actual_decoder_refusal'],'actual malformed target decoder refused')
  checks+=1
 req(sum(z.get('result')=='sat' for z in q['mutants_not_executed'])==20 and sum(z.get('result')=='unsat' for z in q['mutants_not_executed'])==4 and sum(bool(z.get('actual_decoder_refusal')) for z in q['mutants_not_executed'])==4,'exact actual positive/negative sign-mode mutation outcomes preserved');checks+=1
 results.append({'report_sha256':h(o/'report.json'),'actual_machine_objects':q['actual_machine_objects'],'actual_native_queries':q['actual_native_queries'],'actual_direct_unsat':q['actual_direct_unsat'],'actual_abi_calls':q['actual_abi_calls'],'actual_abi_raw_sha256':sha(raw)})
req(results[0]==results[1],'exact two repeated full native target reports')
D=H/'compact';m=json.loads((D/'manifest.json').read_bytes());o=H/'output';q=json.loads((o/'report.json').read_bytes())
def unpack(x):
 global checks
 f=D/x['path'];r=gzip.decompress(f.read_bytes());req(h(f)==x['gzip_sha256'] and sha(r)==x['raw_sha256'] and len(r)==x['raw_bytes'] and f.stat().st_size==x['gzip_bytes'],'exact compact lossless identity');checks+=1;return r
req(unpack(m['report'])==(o/'report.json').read_bytes(),'exact compact actual report')
objects=json.loads(unpack(m['objects']));queries=json.loads(unpack(m['queries']));ab={}
for x in m['abi_groups']:
 d=json.loads(unpack(x));req(not set(d)&set(ab),'exact unique ABI group');ab.update(d)
for k,v in objects.items():req(sha(bytes.fromhex(v))==k,'compact actual ELF identity');checks+=1
for k,v in queries.items():req(sha(base64.b64decode(v))==k,'compact actual SMT identity');checks+=1
for k,v in ab.items():req(sha(wire(v))==k,'compact actual ABI identity');checks+=1
restored={}
for key,z in q['actual_profile_objects'].items():
 req(bytes.fromhex(objects[z['object_sha256']])==(o/(key+'.o')).read_bytes() and base64.b64decode(queries[z['proof_sha256']])==(o/(key+'.smt2')).read_bytes(),'exact compact actual object and proof restoration');restored[key]=ab[z['actual_abi_rows_sha256']];checks+=1
req(wire(restored)==gzip.decompress((o/'abi.json.gz').read_bytes()) and sha(wire(restored))==m['original_abi_raw_sha256'],'exact complete original ABI raw bytes restored');checks+=1
print(json.dumps({'status':'INDEPENDENT_CONDITIONAL_RAW_NATIVE_X64_BOTH_PROFILE_REPEAT_READBACK_PASS','identity_checks':checks,'independently_rechecked_actual_abi_rows':rows,'direct_SMT_reexecution':140,'independent_rebuilt_SMT_reexecution':140,'reconstructed_original_assertion_equivalence_UNSAT':equivalence_checks,'reconstructed_smt_serialized_byte_equal':identical_serialized,'signed_unsigned_mutant_SMT_reexecution':48,'runs':results,'whole_ISA_proved':False,'native_B3':False,'production':False},indent=2,sort_keys=True))
