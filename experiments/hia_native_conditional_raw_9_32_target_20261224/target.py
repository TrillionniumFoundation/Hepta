"""Actual raw-source-derived 9–32 conditional row28 stream to exact unchanged #1841 native pressure planner."""
from pathlib import Path
import ctypes,hashlib,json,sys,struct,random,subprocess,gzip,os,itertools,ast,shutil
import z3
from hepta.hia_agent_assembly import assemble_program_with_map
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from decoder import calc,expected,decode_part,REGS
from oracle import ordinary_descriptor,core
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import build_program_machine
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
def req(x,m):
 if not x:raise ValueError(m)
def verify_object(obj,code,name):
 req(obj[:6]==b'\x7fELF\x02\x01','ELF64 little-endian');header=struct.unpack_from('<16sHHIQQQIHHHHHH',obj)
 req(header[1]==1 and header[2]==62 and header[11]==64,'ET_REL x64 section header extent')
 shoff=header[6];num=header[12];strid=header[13];req(0<strid<num and shoff+64*num<=len(obj),'exact ELF section inventory extent')
 sec=[struct.unpack_from('<IIQQQQIIQQ',obj,shoff+64*i) for i in range(num)]
 def contents(s):req(s[4]+s[5]<=len(obj),'exact section file extent');return obj[s[4]:s[4]+s[5]]
 names=contents(sec[strid])
 def string(buf,a):req(a<len(buf) and b'\0' in buf[a:],'exact ELF string');return buf[a:buf.index(b'\0',a)].decode('ascii')
 ss={string(names,s[0]):(i,s) for i,s in enumerate(sec)};idx,t=ss['.text'];req(t[1]==1 and t[2]&7==6 and contents(t)==code and all(s[1] not in (4,9) or s[5]==0 for s in sec),'complete actual machine text exact no relocation')
 req(all(not(s[2]&4) or i==idx for i,s in enumerate(sec)),'sole executable .text')
 _,sym=ss['.symtab'];buf=contents(sym);strings=contents(sec[sym[6]]);req(sym[9]==24 and len(buf)%24==0,'exact symtab shape');func=[]
 for pos in range(0,len(buf),24):
  nm,info,other,sh,value,size=struct.unpack_from('<IBBHQQ',buf,pos)
  if info&15==2:func.append((string(strings,nm),info>>4,other,sh,value,size))
 req(func==[(name,1,0,idx,0,len(code))],'sole actual public named STT_FUNC')
 return {'text_offset':t[4],'text_bytes':len(code),'public_function':name,'relocations':0,'sections':list(ss)}
live=[]
def sealed_load(raw,names):
 fd,_=_sealed_executable(raw);req(os.pread(fd,len(raw)+1,0)==raw,'exact sealed native artifact bytes')
 dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};identity=verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fd,fs,identity
def stable_identity(v):return {'file_bytes':v['file_bytes'],'seals':v['seals'],'symbols':v['symbols'],'serialized_evidence_is_authority':False}
def main():
 out=Path(sys.argv[1]).resolve();source_dir=Path(sys.argv[2]).resolve();planner_dir=Path(sys.argv[3]).resolve();observer_dir=Path(sys.argv[4]).resolve()
 # Bounded separate experiment, no cleanup or resource gate changes.
 req(shutil.disk_usage(H).free>=int(3.5*1024**3)+16*1024**2,'original disk floor plus bounded 16MiB artifact headroom');out.mkdir()
 sr=json.loads((source_dir/'report.json').read_bytes());req(h(source_dir/'report.json')=='6e6215bd9576684dcd7f3e91497c7d3092ba08e5e52855a1e1698ff2dfb9a509' and h(source_dir/'controls.json')==sr['controls_sha256'] and h(source_dir/'all-traces.json.gz')==sr['raw_trace_gzip_sha256'],'exact new raw9–32 source stage actual report and raw/typed receipt hashes')
 rawtrace=gzip.decompress((source_dir/'all-traces.json.gz').read_bytes());req(sha(rawtrace)==sr['raw_trace_sha256']=='4b33f3d2ed810164761b833f0943bb68b1d772dfc1a19fe9c83ab7b88e12a214','exact actual raw/typed source trace');tr=json.loads(rawtrace);ctrl=json.loads((source_dir/'controls.json').read_bytes())
 req(h(planner_dir/'report.json')=='218cc2724e64e5d10e3aeca99f97114087d9e8308195082aa8d56c721dc139d6' and h(planner_dir/'planner.so')=='5d262b8feb2f2761e520b29ec6b23cf79c641d66f52de3a4bbbcc3d7437bd1cc' and h(planner_dir/'planner.o')=='2e7ede08ac5c9fb309ec98e8f337b2ccfba13f359fb72ad68fd03781c8eaa03e' and h(planner_dir.parent/'pressure.hepta')=='5fe3e5dd004a677fba29fa121c551e85d55ce080014666ae6f4dc49d41e6fe35','exact unchanged original actual #1841 native planner artifacts')
 old=json.loads((planner_dir/'report.json').read_bytes());req(assemble_program((planner_dir.parent/'pressure.hepta').read_bytes()).sha256==old['native_core_sha256'],'exact original native pressure planner source Core')
 req(h(H/'decoder.py')==h(planner_dir.parent/'decoder.py')==old['decoder_sha256']=='aa62b9f07f392fb8c7ef8e65f34a085f268cf7336d357986dc833e6331936900' and h(H/'oracle.py')==h(planner_dir.parent/'oracle.py')==old['oracle_sha256']=='804ad2b68d083082596be6d52de89b41f7d3059fc3d262ee131e78a1c835232c','exact original independent machine decoder and ordinary graph oracle')
 req(h(H/'observer.S')==h(observer_dir/'observer.S')=='5f62954ab41afb848ba3370012e822490a3b94d1461e58dc2b4859da69f22506' and h(observer_dir/'observer.so')==old['observer_sha256']=='3c38d8f83bfe72ab98000a9c2b27824494593585e10b04427d797a76e2be2b5b','exact original full public four-u64 ABI observer')
 rawprior=gzip.decompress((planner_dir/'abi.json.gz').read_bytes());req(sha(rawprior)==old['abi_raw_sha256']=='ca1c7959b00069a9c3ffc937f88001c330c336771ac7b5aed0653c4368eb57cb','exact original common ABI corpus only; fresh target execution required');priorabi=json.loads(rawprior);inputs=[tuple(z[:4]) for z in next(iter(priorabi.values()))]
 req(len(inputs)==512 and all(len(v)==4 for v in inputs) and all([tuple(x[:4]) for x in v]==inputs for v in priorabi.values()),'exact prior common four-u64 ABI input values, all95 old variants')
 _,pf,_=sealed_load((planner_dir/'planner.so').read_bytes(),['row_word','frontier','initial','step','finish']);_,of,_=sealed_load((observer_dir/'observer.so').read_bytes(),['check_entry'])
 qcounts={k:0 for k in pf}
 for k,n in [('row_word',7),('frontier',4),('initial',1),('step',5),('finish',5)]:pf[k].argtypes=[ctypes.c_uint64]*n;pf[k].restype=ctypes.c_uint64
 def ask(k,*args):qcounts[k]+=1;return pf[k](*args)
 observe=of['check_entry'];observe.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];observe.restype=ctypes.c_uint32
 vs=z3.BitVecs('a b c d',64)
 def fields(m):return [(m>>(6*i))&63 for i in range(9)]
 def values_for(ops):
  v=list(vs)
  for op,a,b,c,d in ops:v.append(calc(op,v[a],v[b]) if op<=6 else z3.If(z3.ULT(v[a],v[b]) if op==7 else v[a]<v[b],v[c],v[d]))
  return v
 def same_expr(a,b):
  if z3.eq(a,b):return 'identical'
  s=z3.Solver();s.set(timeout=10000);s.add(a!=b);req(s.check()==z3.unsat,'actual independently decoded live slot equivalence at original proof budget');return 'unsat'
 sources={};objects={};abirows={};refusals=[];target_unproved=[];invalid=[];stepchecks={'identical':0,'unsat':0};mutants=[];alias=[]
 for z in ctrl['sources']:
  name=z['name'];desc=z['native_descriptor'];header=desc['actual_header'];n=header&63;ret=header>>6;rows=desc['native_rows'];req(9<=n<=32 and len(rows)==n==desc['actual_row_count'] and ret<=n+3,'actual native raw header and row28 count')
  raw=(source_dir/(name+'.hepta')).read_bytes();r=tr['raw'][z['raw_id']];req(sha(raw)==z['source_sha256'] and bytes.fromhex(r['raw_hex'])==raw and r['actual_rows']==n,'exact actual native raw source and descriptor custody')
  # Only actual source stage native row/header words feed native target planner. No hosted source row reconstruction.
  afters={};live_mask=1<<ret;back=[]
  for slot in range(n,0,-1):
   row=rows[slot-1];afters[slot]=live_mask;before=ask('frontier',n,slot,row,live_mask);req(before!=MASK,'actual unchanged native backward stream');back.append({'slot':slot,'row':row,'after':live_mask,'before':before});live_mask=before
  req(back==z['actual_native_planner_backward'],'actual native source-stage backward trace exactly repeated')
  plans={}
  for choice in z['actual_native_planner_metadata_choices']:
   budget=choice['budget'];m=ask('initial',budget);req(fields(m)==[63,3,2,1,0,63,63,63,63],'native exact explicit four-u64 map');code=bytearray();steps=[];refusal=None
   for slot in range(1,n+1):
    row=rows[slot-1];ctrlword=n|(slot<<6)|(budget<<12);after=afters[slot];size=ask('step',ctrlword,row,m,after,0);nm=ask('step',ctrlword,row,m,after,256);strategy=ask('step',ctrlword,row,m,after,257)
    if size==MASK:
     req(nm==strategy==MASK and choice['actual_refusal'] is not None and len(steps)==slot-1,'actual native original pressure refusal metadata exact');oldr=choice['actual_refusal'];req(oldr['slot']==slot and oldr['row']==row and oldr['before_map']==fields(m) and oldr['after_live']==after,'exact source-stage metadata refusal')
     refusal={'source':name,'budget':budget,'slot':slot,'row':row,'after_live':after,'before_map':fields(m),'actual_refusal':MASK,'partial_hex':code.hex(),'partial_not_executed':True};break
    req(nm!=MASK and 0<=size<=10 and 0<=strategy<=6,'actual native planner state and segment length')
    expect=choice['actual_steps'][slot-1];req(expect=={'slot':slot,'row':row,'after_live':after,'before_map':fields(m),'after_map':fields(nm),'native_strategy':strategy,'native_length_metadata':size},'actual exact unchanged native metadata choice repeated')
    bs=bytes(ask('step',ctrlword,row,m,after,q) for q in range(1,size+1));req(ask('step',ctrlword,row,m,after,size+1)==MASK,'actual native exact machine segment end refusal')
    steps.append({'slot':slot,'row':row,'after_live':after,'before_map':fields(m),'after_map':fields(nm),'native_strategy':strategy,'machine_hex':bs.hex()});m=nm;code.extend(bs)
   tail=b''
   if refusal is None:
    size=ask('finish',n,ret,budget,m,0);req(size==choice['return_metadata'] and size in (1,4),'actual exact native return metadata')
    tail=bytes(ask('finish',n,ret,budget,m,q) for q in range(1,size+1));req(ask('finish',n,ret,budget,m,size+1)==MASK,'actual native return bounds');code.extend(tail)
   plans[budget]={'code':bytes(code),'steps':steps,'tail':tail,'refusal':refusal}
  # Independent ordinary source/Core/map only AFTER both actual native target bytes/refusals.
  c,mp=assemble_program_with_map(raw);req(c.sha256==z['core_sha256'] and c.canonical_bytes==(source_dir/(name+'.core.json')).read_bytes() and mp==z['ordinary_source_map'],'exact source-stage actual ordinary Core/map')
  oracle_rows,ops,oracle_ret=ordinary_descriptor(c);req(rows==oracle_rows and ret==oracle_ret and [header]+rows==z['ordinary_descriptor_oracle'],'exact native raw row28/header independently ordinary source graph')
  symbol=c.as_dict()['exports'][0];event=r['name_events']['3'];req(raw[event['start']:event['end']].decode()==symbol,'actual native raw public name event')
  historical=z['historical_1841_exact'];sources[name]={'core_sha256':c.sha256,'source_sha256':sha(raw),'ordinary_ops':ops,'ordinary_return':ret,'native_rows':rows,'native_header':header,'native_raw_source_id':z['raw_id'],'actual_backward_trace':back,'historical_1841_exact':historical,'native_source_descriptor_only':True}
  values=values_for(ops)
  for budget,plan in plans.items():
   key=f'{name}-budget{budget}';code=plan['code'];steps=plan['steps'];tail=plan['tail'];rr=plan['refusal'];regs=dict(zip((7,6,2,1),vs))
   for st in steps:
    slot=st['slot'];newmap=st['after_map'];after=st['after_live'];seg=bytes.fromhex(st['machine_hex']);regs,decoded,done=decode_part(seg,regs);req(not done,'no premature native return');st['decoded']=decoded
    req(all(v==63 for v in newmap[budget:]) and len([v for v in newmap if v!=63])==len(set(v for v in newmap if v!=63)),'actual native budget unique register mappings')
    for v in range(slot+4):
     if (after>>v)&1:
      req(v in newmap,'actual live native SSA slot present');phy=REGS[newmap.index(v)];req(phy in regs,'actual decoded live register defined');stepchecks[same_expr(regs[phy],values[v])]+=1
   if rr is not None:
    slot=rr['slot'];op,a,b,cslot,dslot=ops[slot-1];mask=rr['after_live'];before=rr['before_map'];available=[]
    for j,v in enumerate(before[:budget]):
     if v!=63 and (mask>>v)&1:continue
     if op<=6 and v==b and op==2 and a!=b:continue
     available.append(j)
    req(budget in (7,9) and not available,'actual restricted pressure refusal independently no legal destination')
    rr['independent_legal_destinations']=available;rr['partial_live_unknowns']=[]
    if historical:
     ref=next(x for x in old['actual_pressure_refusals'] if x['source']==name and x['budget']==budget);req(rr==ref,'actual pressure refusal partial native bytes exactly same historical #1841')
    refusals.append(rr);continue
   req(same_expr(decode_part(tail,regs,True)[0][0],values[ret]) in ('identical','unsat'),'independently decoded actual return value')
   whole,decoded,done=decode_part(code,dict(zip((7,6,2,1),vs)),True);req(done,'actual whole independent native machine code decoded')
   solver=z3.Solver();solver.set(timeout=10000);solver.add(whole[0]!=expected(ops,ret,vs));status=solver.check();proof=solver.to_smt2().encode();(out/(key+'.smt2')).write_bytes(proof)
   if status==z3.unknown:
    target_unproved.append({'label':key,'reason':solver.reason_unknown(),'proof_sha256':sha(proof),'native_code_hex':code.hex(),'not_executed':True});continue
   req(status==z3.unsat,'actual full original direct all-input SMT proof, no counterexample '+key)
   if historical:
    hit=old['actual_profile_objects'][key];req(code.hex()==hit['actual_native_code_hex'] and wire(steps)==wire(hit['actual_native_plan_trace']) and tail.hex()==hit['tail_hex'] and wire(decoded)==wire(hit['decoded_instructions']),'actual machine bytes, strategy/map/decoded trace exact historical #1841')
   obj=write_elf_object(code,[{'name':symbol,'offset':0,'size':len(code),'global':True}],[],text_alignment=16);binding=verify_object(obj,code,symbol);(out/(key+'.o')).write_bytes(obj)
   so=out/(key+'.so');pr=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(out/(key+'.o')),'-o',str(so)],capture_output=True,check=True,timeout=15);req(not pr.stdout and not pr.stderr,'actual ELF-only native link')
   fd,fs,identity=sealed_load(so.read_bytes(),[symbol]);ptr=ctypes.cast(fs[symbol],ctypes.c_void_p).value;off=identity['symbols'][symbol]['file_offset'];req(ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),off)==code,'exact actual sealed full native target before ABI')
   vals=[]
   for v in inputs:
    outval=ctypes.c_uint64(0xa5a5a5a5a5a5a5a5);want=expected(ops,ret,v);req(observe(ptr,*v,ctypes.byref(outval))==1 and outval.value==want,'actual complete four-u64 RAX/cal-save/RSP ABI '+key);vals.append((*v,want,outval.value))
   req(verify_loaded_symbols(fd,fs)==identity and ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),off)==code,'exact complete sealed native bytes after ABI')
   if historical:req(sha(obj)==hit['object_sha256'] and h(so)==hit['linked_sha256'] and wire(vals)==wire(priorabi[key]),'fresh actual ELF/link and full ABI rows exactly historical original source graph')
   abirows[key]=vals;objects[key]={'name':name,'variant':f'budget{budget}','budget':budget,'raw_source_sha256':sha(raw),'actual_core_sha256':c.sha256,'native_descriptor':rows,'native_header':header,'native_raw_source_id':z['raw_id'],'ordinary_ops':ops,'ordinary_return_slot':ret,'actual_public_symbol':symbol,'actual_native_code_hex':code.hex(),'native_code_sha256':sha(code),'actual_native_plan_trace':steps,'tail_hex':tail.hex(),'decoded_instructions':decoded,'direct_proof':'unsat','proof_sha256':sha(proof),'object_sha256':sha(obj),'linked_sha256':h(so),'object_binding':binding,'sealed_mapping_identity':stable_identity(identity),'actual_abi_calls':len(vals),'actual_abi_rows_sha256':sha(wire(vals)),'historical_target_exact':historical}
  (out/(name+'.hepta')).write_bytes(raw);(out/(name+'.core.json')).write_bytes(c.canonical_bytes)
  # Original malformed row controls derived only from actual native source row, both explicit domains.
  row=rows[0];after=afters[1]
  for badrow in (row&~15,row|(1<<28),row|(63<<4)):
   req(ask('frontier',n,1,badrow,after)==MASK,'actual original backwards invalid row refusal')
   for budget in (7,9):
    m=ask('initial',budget);ctrlword=n|(1<<6)|(budget<<12);req(ask('step',ctrlword,badrow,m,after,0)==ask('step',ctrlword,badrow,m,after,256)==ask('step',ctrlword,badrow,m,after,257)==MASK,'actual original malformed forward row refused all selectors')
   invalid.append({'source':name,'row':badrow,'actual_refusal':MASK,'not_executed':True})
 # Replay all 16 original explicit malformed pressure-profile transport controls; row_word is invoked only in this negative lane.
 explicit=[]
 for x in old['explicit_malformed_controls']:
  got=ask(x['query'],*x['args']);req(got==x['actual_refusal'],'exact original explicit malformed pressure transport refusal');explicit.append(x)
 # Explicit original historical alias controls retained, actual code/trace freshly decoded.
 for x in old['actual_compare_before_overwrite_alias_controls']:
  if x['key'] not in objects:continue
  z=objects[x['key']];st=z['actual_native_plan_trace'][x['slot']-1];req(wire(st['decoded'])==wire(x['actual_decoded']) and st['native_strategy']==6 and st['decoded'][0][0]=='cmp','actual exact historical compare-before-overwrite alias target');alias.append(x)
 # Keep historical unproved queries unchanged; no retry or accepted execution.
 historical_unknown=old['historical_incidental_unknowns_not_retried']
 right=[]
 for x in old['actual_right_dead_reuse_controls']:
  if x['key'] not in objects:continue
  z=objects[x['key']];st=z['actual_native_plan_trace'][x['slot']-1];req(st['native_strategy']==2 and wire(st['decoded'])==wire(x['actual_decoded']),'actual unchanged native high-ordinal right alias control');right.append(x)
 for key,z in objects.items():
  if not z['name'].startswith('signedness_'):continue
  code=bytes.fromhex(z['actual_native_code_hex']);idx=next((k for k in range(len(code)-1) if code[k]==15 and code[k+1] in (66,67,76,77)),None);req(idx is not None,'actual fresh sign-sensitive native CMOV bytes')
  bad=bytearray(code);bad[idx+1]={66:76,67:77,76:66,77:67}[bad[idx+1]];rr,_,done=decode_part(bytes(bad),dict(zip((7,6,2,1),vs)),True);req(done,'fresh mutation whole decoder')
  s=z3.Solver();s.set(timeout=10000);s.add(rr[0]!=expected(z['ordinary_ops'],z['ordinary_return_slot'],vs));status=s.check();data=s.to_smt2().encode();nm=f'mutant-{len(mutants)}';(out/(nm+'.smt2')).write_bytes(data);req(status==z3.sat,'explicit sign-boundary semantic mutation concrete witness at original timeout')
  mutants.append({'name':nm,'label':key,'mutant_hex':bad.hex(),'proof_sha256':sha(data),'result':'sat','counterexample':[s.model().eval(v,model_completion=True).as_long() for v in vs],'not_executed':True})
 req(len(mutants)==16,'all sixteen explicit sign-sensitive fresh source mutations actual SAT')
 for key in ('v2_all_signed_long32-budget9','v2_explicit_ret_name9-budget9'):
  if key not in objects:continue
  code=bytes.fromhex(objects[key]['actual_native_code_hex'])
  for name,bad in [('truncated_ret',code[:-1]),('unreviewed_opcode',bytes([0xcc])+code[1:])]:
   try:decode_part(bad,dict(zip((7,6,2,1),vs)),True)
   except (AssertionError,KeyError,IndexError):mutants.append({'name':name+'-'+key,'mutant_hex':bad.hex(),'actual_decoder_refusal':True,'not_executed':True})
   else:raise ValueError('actual malformed new-source machine accepted')
 req(len(refusals)==15 and sum(x['budget']==9 for x in refusals)==5,'actual source-derived pressure refusals no auto fallback')
 for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);req(os.pread(fd,len(raw)+1,0)==raw,'actual unchanged all sealed planner/observer/target artifact bytes')
 abi=wire(abirows);(out/'abi.json.gz').write_bytes(gzip.compress(abi,mtime=0,compresslevel=9));req(shutil.disk_usage(H).free>=int(3.5*1024**3),'original disk floor maintained')
 report={'status':'ACTUAL_NATIVE_RAW_9_32_CONDITIONAL_PRESSURE_X64_TARGET','source_receipt_sha256':h(source_dir/'report.json'),'source_trace_sha256':sha(rawtrace),'unchanged_1841_planner_report_sha256':h(planner_dir/'report.json'),'unchanged_1841_planner_sha256':h(planner_dir/'planner.so'),'native_planner_core_sha256':old['native_core_sha256'],'decoder_sha256':h(H/'decoder.py'),'oracle_sha256':h(H/'oracle.py'),'observer_sha256':h(observer_dir/'observer.so'),'actual_native_queries':qcounts,'actual_sources':sources,'actual_machine_objects':len(objects),'actual_direct_unsat':len(objects),'actual_target_unproved_not_executed':target_unproved,'actual_profile_objects':objects,'actual_pressure_refusals':refusals,'actual_compare_alias_controls':alias,'actual_right_reuse_controls':right,'actual_historical_target_matches':sum(x['historical_target_exact'] for x in objects.values()),'per_step_live_check_counts':stepchecks,'actual_abi_calls':sum(len(x) for x in abirows.values()),'abi_raw_sha256':sha(abi),'abi_gzip_sha256':h(out/'abi.json.gz'),'historical_1841_abi_input_source_sha256':sha(rawprior),'malformed_profile_controls':invalid,'actual_original_explicit_malformed_controls':explicit,'mutants_not_executed':mutants,'historical_incidental_unknowns_not_retried':historical_unknown,'source_native_descriptor_only_inputs':True,'no_host_machine_operation_selection':True,'no_automatic_fallback':True,'ordinary_validation_required':True,'native_B3':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(report));print('actual raw source machine objects',len(objects),'hist match',report['actual_historical_target_matches'],'pressure',len(refusals),'native queries',sum(qcounts.values()),'direct UNSAT',len(objects),'unproved not executed',len(target_unproved),'ABI',report['actual_abi_calls'],'report',h(out/'report.json'))
if __name__=='__main__':main()
