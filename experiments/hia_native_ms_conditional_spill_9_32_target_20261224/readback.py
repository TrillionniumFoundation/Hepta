"""Independent actual target byte, frame, home and full-source SMT/ABI readback."""
from pathlib import Path
import json,hashlib,gzip,sys,z3,collections,base64,struct
from coff_reference import inspect_coff,inspect_pe,reference
from hepta.hia_agent_assembly import assemble_program
from oracle import ordinary_descriptor
from decoder import calc,expected
from machine_decode import Machine,decode_whole,REGS
from artifact import verify_object
H=Path(__file__).resolve().parent;meta,src,prior,stack,sysv=map(Path,sys.argv[1:6]);sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def req(x,m):
 if not x:raise ValueError(m)
old=json.loads((prior/'REPORT.json').read_bytes());oldabi=json.loads(gzip.decompress((sysv/'abi.json.gz').read_bytes()));st={z['source']:z for z in json.loads((stack/'REPORT.json').read_bytes())['actual_cases']};metadata=json.loads((meta/'report.json').read_bytes());rct={x['name']:x for x in json.loads((src/'controls.json').read_bytes())['sources']};vs=z3.BitVecs('a b c d',64)
checks=0;abicalls=0;direct=0;rebuilt=0;equiv=0;homechecks=0;result=[];loads=stores=0;mutproofs=baddec=0
def same(a,b):
 global homechecks
 if not z3.eq(a,b):
  s=z3.Solver();s.set(timeout=10000);s.add(a!=b);req(s.check()==z3.unsat,'actual independently reconstructed symbolic live/home proof')
 homechecks+=1
for o in (H/'output',H/'output-repeat'):
 p=json.loads((o/'report.json').read_bytes());raw=gzip.decompress((o/'abi.json.gz').read_bytes());abi=json.loads(raw)
 req(p['exact_metadata_receipt_sha256']==h(meta/'report.json') and p['exact_native_planner_sha256']==h(meta/'planner.so') and p['exact_raw_source_receipt_sha256']==h(src/'report.json') and p['exact_prior_no_spill_receipt_sha256']==h(prior/'REPORT.json') and p['exact_prior_full_stack_report_sha256']==h(stack/'REPORT.json') and p['actual_abi_raw_sha256']==sha(raw) and p['actual_abi_gzip_sha256']==h(o/'abi.json.gz') and p['decoder_sha256']==h(H/'machine_decode.py'),'exact actual target/metadata/source/planner/ABI identities');checks+=8
 req(p['actual_direct_unsat']==57 and len(p['actual_objects'])==57 and not p['actual_target_unproved_not_executed'] and p['prior_ms7_refusal_graphs_actual_pass']==10 and p['actual_native_coff_objects']==p['actual_static_pe_links']==57 and not p['actual_windows_execution'],'all finite graphs including actual original full9 refusals proved and executed')
 for name,z in p['actual_objects'].items():
  rawsrc=(o/(name+'.hepta')).read_bytes();c=assemble_program(rawsrc);rows,ops,ret=ordinary_descriptor(c);mdata=metadata['actual_source_scope'][name];x=rct[name]
  req(sha(rawsrc)==z['source_sha256']==mdata['source_sha256']==x['source_sha256'] and rawsrc==(src/(name+'.hepta')).read_bytes() and c.sha256==h(o/(name+'.core.json'))==x['core_sha256']==z['ordinary_core_sha256'] and rows==z['native_rows']==mdata['native_rows']==x['native_descriptor']['native_rows'] and ret==z['ordinary_return'] and z['native_header']==len(rows)|(ret<<6),'actual raw native header/row28 source membership and independently ordinary Core');checks+=1
  n=len(ops);frame=z['frame'];req(frame==mdata['frame']==((n+5)//2)*16 and 8*(n+4)<=frame<=288,'exact original frame bound')
  code=bytes.fromhex(z['actual_native_code_hex']);start=bytes.fromhex(z['begin_hex']);tail=bytes.fromhex(z['finish_hex']);steps=z['actual_steps'];req(code==start+b''.join(bytes.fromhex(t['actual_machine_hex']) for t in steps)+tail and z['segments']==[len(start)]+[len(bytes.fromhex(t['actual_machine_hex'])) for t in steps]+[len(tail)],'actual code exact native segments')
  m=Machine(vs,frame);d,a=m.decode(start,'begin');req(not a and not m.memory,'actual prologue leaves stack homes undefined');vals=list(vs)
  for op,pv,q,t,f in ops:vals.append(calc(op,vals[pv],vals[q]) if op<=6 else z3.If(z3.ULT(vals[pv],vals[q]) if op==7 else vals[pv]<vals[q],vals[t],vals[f]))
  for i,v in enumerate([2,3,0,1]):same(m.reg[REGS[i]],vals[v])
  all_d=list(d);all_a=[]
  for k,(x,meta_x) in enumerate(zip(steps,mdata['actual_native_metadata']),1):
   req({a:b for a,b in x.items() if a not in ('actual_machine_hex','decoded','actual_accesses')}==meta_x,'actual all previous native metadata exact')
   d,a=m.decode(bytes.fromhex(x['actual_machine_hex']),'row');req(wire(d)==wire(x['decoded']) and wire(a)==wire(x['actual_accesses']) and [v[1] for v in a if v[0]=='load']==meta_x['loads'] and [v[1] for v in a if v[0]=='store']==([] if meta_x['store'] is None else [meta_x['store']]),'actual independently decoded exact stack access')
   homes=[v for v in range(36) if x['after_homes']>>v&1];req(set(m.memory)=={v*8 for v in homes},'actual no uninitialized home and no alias')
   for i,v in enumerate(x['after_map']):
    if v!=63:same(m.reg[REGS[i]],vals[v])
   for v in homes:same(m.memory[v*8],vals[v])
   all_d.extend(d);all_a.extend(a);checks+=1
  d,a=m.decode(tail,'finish');all_d.extend(d);all_a.extend(a);same(m.reg[0],vals[ret]);req(m.done and not m.active and wire(all_d)==wire(z['actual_decoded']) and wire(all_a)==wire(z['actual_stack_accesses']),'actual independently decoded complete strict frame return and all access')
  ld=sum(v[0]=='load' for v in all_a);ss=sum(v[0]=='store' for v in all_a);req((ld,ss)==(z['actual_stack_loads'],z['actual_stack_stores'])==(mdata['native_stack_loads'],mdata['native_stack_stores']),'actual code stack access metadata exact');loads+=ld;stores+=ss
  value,decoded,access=decode_whole(code,z['segments'],vs,frame);req(wire(decoded)==wire(all_d) and wire(access)==wire(all_a),'whole actual decode exact')
  q=o/(name+'.smt2');req(h(q)==z['proof_sha256'],'exact preserved actual direct proof query')
  orig=z3.Solver();orig.set(timeout=10000);orig.from_file(str(q));s=z3.Solver();s.set(timeout=10000);s.add(value!=expected(ops,ret,vs));req(orig.check()==z3.unsat and s.check()==z3.unsat,'actual original and independently rebuilt all-input proof');direct+=1;rebuilt+=1
  eq=z3.Solver();eq.set(timeout=10000);eq.add(z3.Xor(z3.And(*orig.assertions()),z3.And(*s.assertions())));req(eq.check()==z3.unsat,'actual direct/rebuilt exact formula equivalence');equiv+=1
  obj=(o/(name+'.o')).read_bytes();linked=(o/(name+'.so')).read_bytes();sym=z['actual_public_symbol'];ident=z['sealed_mapping_identity'];off=ident['symbols'][sym]['file_offset'];req(h(o/(name+'.o'))==z['object_sha256'] and h(o/(name+'.so'))==z['linked_sha256'] and sha(code)==z['native_code_sha256'] and verify_object(obj,code,sym)==z['object_binding'] and linked[off:off+len(code)]==code and ident['symbols'][sym]['permissions']=='r-xp','exact actual full ELF/linked text and RX evidence');checks+=1
  # Actual native COFF and static linked PE exact bytes, known framed unwind and .pdata references.
  coff=(o/(name+'.obj')).read_bytes();pe=(o/(name+'.exe')).read_bytes();req(sha(coff)==z['actual_native_coff_sha256'] and sha(pe)==z['actual_static_pe_sha256'] and coff==reference(code,sym,frame) and wire(inspect_coff(coff,code,sym,frame))==wire(z['actual_coff_structure']) and wire(inspect_pe(pe,code,frame))==wire(z['actual_static_pe_structure']),'actual native exact COFF static PE and unwind metadata');checks+=2
  ar=abi[name];req(len(ar)==z['actual_abi_calls']==512 and sha(wire(ar))==z['actual_abi_rows_sha256'],'actual full Microsoft ABI rows identity')
  gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16)).hex()
  for v in ar:
   a,b,c,d,w,g,aux,sp,align,gpr,xmm,mx0,mx1,fp0,fp1,df,guard=v;req(expected(ops,ret,(a,b,c,d))==w==g and aux==[(x^((j+1)*0x13579bdf2468ace))&((1<<64)-1) for j,x in enumerate((a,b,c,d))] and sp and align==0 and gpr==gpre and xmm==xmme and mx0==mx1 and fp0==fp1 and df==0 and guard==1,'numeric independently rechecked actual Microsoft GPR/XMM/SP/shadow/FP/DF receipt');abicalls+=1
  req([x[:6] for x in ar]==oldabi[name],'actual same-input/reference output prior SysV')
  for key in z['prior_ms_no_spill_source']:
   q=next(x for x in old['actual_cases'] if x['source']==key);req(c is not None and q['actual_ordinary_core']==z['ordinary_core_sha256'],'same prior Microsoft no-spill source/Core');checks+=1
  if z['prior_ms7_refusal_preserved']:req(any(x['source']==name and not x['executed'] for x in old['actual_pressure_refusals']),'actual old Microsoft seven-register pressure preserved')
  if name in st:req(z['same_all_stack_text']==len(bytes.fromhex(st[name]['actual_code_hex'])) and z['same_all_stack_accesses']==st[name]['actual_stack_accesses'] and frame==st[name]['frame'] and [list(x) for x in ops]==st[name]['rows'] and ret==st[name]['ret'],'same exact full-stack source, frame and baseline counts')
  checks+=2
 common=[z for z in p['actual_objects'].values() if z['same_all_stack_text'] is not None];req(len(common)==57 and sum(len(bytes.fromhex(z['actual_native_code_hex'])) for z in common)==p['same57_actual_text_bytes']==11665 and sum(len(z['actual_stack_accesses']) for z in common)==p['same57_actual_stack_accesses']==450 and p['same57_prior_all_stack_text_bytes']==25731 and p['same57_prior_all_stack_accesses']==2740,'actual same57 new and prior text/access aggregates')
 req(p['actual_malformed_profile_controls'][:18]==metadata['malformed_controls'] and len(p['actual_malformed_profile_controls'])==27 and p['historical_incidental_unknowns_not_retried']==json.loads((sysv/'report.json').read_bytes())['historical_incidental_unknowns_not_retried'],'actual malformed profile and historical UNKNOWN immutable')
 for u in p['actual_mutants_not_executed']:
  req(u['not_executed'],'mutated bytes never executed');b=bytes.fromhex(u['mutant_hex'])
  if u.get('result')=='sat':
   z=p['actual_objects'][u['source']];v,_,_=decode_whole(b,z['segments'],vs,z['frame']);expr=v!=expected(z['ordinary_ops'],z['ordinary_return'],vs);w=z3.simplify(z3.substitute(expr,*[(a,z3.BitVecVal(n,64)) for a,n in zip(vs,u['counterexample'])]));req(z3.is_true(w) and h(o/(u['name']+'.smt2'))==u['proof_sha256'],'actual original sign mutant concrete counterexample exact');mutproofs+=1
  else:
   z=next(x for x in p['actual_objects'].values() if x['source_sha256']==u['source_sha256']);req(u['actual_decoder_refusal'],'actual malformed decoder receipt')
   try:decode_whole(b,z['segments'],vs,z['frame'])
   except (AssertionError,IndexError,KeyError):baddec+=1
   else:raise ValueError('actual malformed spill mutant decoded')
  checks+=1
 result.append({'report_sha256':h(o/'report.json'),'actual_abi_raw_sha256':sha(raw),'actual_objects':len(p['actual_objects']),'native_queries':sum(p['actual_native_queries'].values()),'same57_text':p['same57_actual_text_bytes'],'same57_stack_accesses':p['same57_actual_stack_accesses']})
req(result[0]==result[1],'exact complete repeated actual target receipts')
D=H/'compact';manifest=json.loads((D/'manifest.json').read_bytes())
def unpack(x):
 global checks
 f=D/x['path'];b=gzip.decompress(f.read_bytes());req(h(f)==x['gzip_sha256'] and sha(b)==x['raw_sha256'] and len(b)==x['raw_bytes'],'exact compact member');checks+=1;return b
req(unpack(manifest['report'])==(H/'output/report.json').read_bytes() and unpack(manifest['repeat_report'])==(H/'output-repeat/report.json').read_bytes(),'exact both actual reports')
objects=json.loads(unpack(manifest['objects']));coffs=json.loads(unpack(manifest['coff_objects']));pes=json.loads(unpack(manifest['static_pes']));queries=json.loads(unpack(manifest['queries']));ab={}
for x in manifest['abi_groups']:ab.update(json.loads(unpack(x)))
fixtures=json.loads(unpack(manifest['fixtures']));req(all(base64.b64decode(v)==(H/'output'/k).read_bytes() for k,v in fixtures.items()) and len(fixtures)==114,'exact compact raw/Core fixtures')
p=json.loads((H/'output/report.json').read_bytes());restore={}
for name,z in p['actual_objects'].items():
 req(bytes.fromhex(objects[z['object_sha256']])==(H/'output'/(name+'.o')).read_bytes() and base64.b64decode(queries[z['proof_sha256']])==(H/'output'/(name+'.smt2')).read_bytes() and bytes.fromhex(coffs[z['actual_native_coff_sha256']])==(H/'output'/(name+'.obj')).read_bytes() and bytes.fromhex(pes[z['actual_static_pe_sha256']])==(H/'output'/(name+'.exe')).read_bytes(),'exact actual compact ELF/SMT query bytes');restore[name]=ab[z['actual_abi_rows_sha256']];checks+=1
req(wire(restore)==gzip.decompress((H/'output/abi.json.gz').read_bytes()) and sha(wire(restore))==manifest['original_abi_raw_sha256'],'exact complete compact numeric ABI receipt')
print(json.dumps({'status':'INDEPENDENT_NATIVE_MS_SPILL_TARGET_REPEAT_READBACK_PASS','runs':result,'independent_identity_checks':checks,'independent_abi_rows':abicalls,'independent_live_home_checks':homechecks,'actual_stack_loads':loads,'actual_stack_stores':stores,'preserved_direct_smt_unsat':direct,'rebuilt_direct_smt_unsat':rebuilt,'assertion_equivalence_unsat':equiv,'fresh_sign_sat_witnesses_checked':mutproofs,'malformed_decodes_refused':baddec,'ordinary_default_changed':False,'native_B3':False,'production':False},sort_keys=True,indent=2))
