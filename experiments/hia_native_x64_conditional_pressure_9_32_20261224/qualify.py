"""Actual independent native 9–32 conditional pressure-aware row28 x64 stream."""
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
 out=Path(sys.argv[1]).resolve();previous_dir=Path(sys.argv[2]).resolve();rawprior_dir=Path(sys.argv[3]).resolve();observer_dir=Path(sys.argv[4]).resolve()
 req(shutil.disk_usage(H).free>=int(3.5*1024**3)+24*1024**2,'disk floor plus bounded artifact allowance before new pure native suite');out.mkdir()
 req(h(previous_dir/'report.json')=='09a4ff65f5b2232b134369482a67679f47124853ea73ffa4e89be5ba09ac7e0d' and h(previous_dir/'planner.so')=='0ce656692b759fdc4f6f6c16cf41ab4c93eaa9b006e87c65a6bfbb3a8238b829' and h(previous_dir.parent/'pressure.hepta')=='8bf2509405f521afad1784addb752d62f7ce7adcd34d3806f4e005de26762ef3','exact immutable #1804 original native pressure source/planner/report')
 req(h(rawprior_dir/'report.json')=='9eddeb848027ce899674ad8651ff622498503f270f686b5ff3dd1ce12ab9ec05','exact immutable #1825 original raw pressure target report')
 req(h(H/'decoder.py')==h(previous_dir.parent/'decoder.py')=='aa62b9f07f392fb8c7ef8e65f34a085f268cf7336d357986dc833e6331936900','exact original independent full conditional decoder body')
 req(h(H/'observer.S')==h(observer_dir/'observer.S')=='5f62954ab41afb848ba3370012e822490a3b94d1461e58dc2b4859da69f22506' and h(observer_dir/'observer.so')=='3c38d8f83bfe72ab98000a9c2b27824494593585e10b04427d797a76e2be2b5b','exact original four-u64 full ABI observer')
 previous=json.loads((previous_dir/'report.json').read_bytes());priorraw=json.loads((rawprior_dir/'report.json').read_bytes())
 priorabi_bytes=gzip.decompress((previous_dir/'abi.json.gz').read_bytes());req(sha(priorabi_bytes)==previous['abi_raw_sha256']=='3786849f6599910c24d9137334c7c790f37e13514188c7cf355bbf1131003fa0','exact prior common ABI input corpus');priorabi=json.loads(priorabi_bytes);inputs=[tuple(v[:4]) for v in next(iter(priorabi.values()))];req(len(inputs)==512 and all(len(v)==4 for v in inputs) and all([tuple(x[:4]) for x in v]==inputs for v in priorabi.values()),'exact four-u64 shared actual prior test vectors only')
 native=(H/'pressure.hepta').read_bytes();p=assemble_program(native);req(p.sha256=='d9bb666d588d93341828227741f3df039717826bcc879b27f206d3655171e99b','exact explicit new native row28 planner Core')
 oldcore=assemble_program((previous_dir.parent/'pressure.hepta').read_bytes()).as_dict();newcore=p.as_dict();oldf={f['name']:f for f in oldcore['functions']};newf={f['name']:f for f in newcore['functions']}
 unchanged=('rex','modrm','opbyte','slotreg','lookup','map_valid','budget_ok','initial','budget_map_valid','condbyte')
 for name in unchanged:req(oldf[name]==newf[name],'exact original #1804 native helper body '+name)
 objpath=out/'planner.o';sopath=out/'planner.so';x=build_program_machine(p,objpath,kind='object');y=build_program_machine(p,sopath,kind='shared',linker='/usr/bin/ld');req(x['object_sha256']==y['object_sha256']==h(objpath) and y['artifact_sha256']==h(sopath),'actual separate new direct HIA native planner object')
 _,fs,_=sealed_load(sopath.read_bytes(),['row_word','frontier','initial','step','finish']);_,oldfs,_=sealed_load((previous_dir/'planner.so').read_bytes(),['row_word','frontier','initial','step','finish']);_,of,_=sealed_load((observer_dir/'observer.so').read_bytes(),['check_entry'])
 counts={k:0 for k in fs};counts.update({'prior_'+k:0 for k in oldfs})
 for d in (fs,oldfs):
  for k,n in [('row_word',7),('frontier',4),('initial',1),('step',5),('finish',5)]:d[k].argtypes=[ctypes.c_uint64]*n;d[k].restype=ctypes.c_uint64
 def ask(k,*args):
  counts[k]+=1;return (oldfs[k[6:]] if k.startswith('prior_') else fs[k])(*args)
 obs=of['check_entry'];obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
 def fields(m):return [(m>>(6*i))&63 for i in range(9)]
 # Fresh original #1825 selected two v2 raw source prior targets replay only actual old planner; new width refuses them.
 oldreplays=[]
 for source in ('v2_all_signed_long8','v2_explicit_ret_name6'):
  z=priorraw['actual_sources'][source];rs=z['native_rows'];n=len(rs);ret=z['ordinary_return'];op,a,b,c,d=z['ordinary_ops'][0];req(ask('row_word',n,1,op,a,b,c,d)==0,'new width refuses original 4–8 native row request')
  aft={};mask=1<<ret;back=[]
  for slot in range(n,0,-1):
   aft[slot]=mask;before=ask('prior_frontier',n,slot,rs[slot-1],mask);back.append({'slot':slot,'row':rs[slot-1],'after':mask,'before':before});mask=before
  req(back==z['actual_backward_trace'],'exact actual prior raw-native source row backward replay')
  for budget in (7,9):
   rec=priorraw['actual_profile_objects'][source+f'-budget{budget}'];m=ask('prior_initial',budget);code=bytearray()
   for slot in range(1,n+1):
    ctrl=n|(slot<<4)|(budget<<8);row=rs[slot-1];after=aft[slot];size=ask('prior_step',ctrl,row,m,after,0);nm=ask('prior_step',ctrl,row,m,after,256);req(size!=MASK and nm!=MASK,'old original selected native metadata accepts')
    code.extend(bytes(ask('prior_step',ctrl,row,m,after,q) for q in range(1,size+1)));req(ask('prior_step',ctrl,row,m,after,size+1)==MASK,'old original segment bound');m=nm
   size=ask('prior_finish',n,ret,budget,m,0);code.extend(bytes(ask('prior_finish',n,ret,budget,m,q) for q in range(1,size+1)));req(ask('prior_finish',n,ret,budget,m,size+1)==MASK and code.hex()==rec['actual_native_code_hex'],'exact old raw-native #1825 code remains unchanged')
   oldreplays.append({'name':source,'budget':budget,'old_actual_machine_sha256':sha(bytes(code)),'new_width_refused':True})
 req(ask('prior_row_word',9,1,1,0,1,0,0)==0,'original #1804 wide width explicitly refuses; no old widening')
 # Explicit finite ordinary-verified pure source fixtures. Host fixture fields feed native row28 pack only.
 def prefix_dead(ops,ret,k):
  pre=[(1+i%6,0,1,0,0) for i in range(k)]
  remap=lambda v:v+k if v>=4 else v
  for op,a,b,c,d in ops:pre.append((op,remap(a),remap(b),remap(c) if op>=7 else 0,remap(d) if op>=7 else 0))
  return pre,remap(ret)
 fixtures=[]
 for n in range(9,33):
  rows=[]
  for j in range(n):
   op=1+j%8;prev=j+3 if j else 0
   rows.append((op,prev,(j+1)%4,0,0) if op<=6 else (op,(j+1)%4,(j+2)%4,prev,(j+3)%4))
  fixtures.append((f'chain{n}',rows,n+3))
 # Deep but dead-tail source cases, all original operations present yet no fabricated live pressure.
 for n in (9,12,16,24,32):
  rows=[(7,0,1,2,3)]+[(1+j%8,0,1,0,0) if 1+j%8<=6 else (1+j%8,0,1,2,3) for j in range(1,n)]
  fixtures.append((f'dead_tail{n}',rows,4))
 # Exact four-ary dependency geometry can genuinely exceed the full9 domain: 6 independent results plus4 params simultaneously live.
 full_pressure=[(1,0,1,0,0),(2,1,2,0,0),(3,2,3,0,0),(4,3,0,0,0),(7,0,1,2,3),(8,1,2,3,0),(7,4,5,6,7),(8,8,9,0,1),(7,10,11,2,3)]
 seven_pressure=previous['actual_sources']['pressure0']['ordinary_ops']
 for n in (9,12,16,24,32):
  rows,ret=prefix_dead(full_pressure,12,n-9);fixtures.append((f'pressure9_{n}',rows,ret))
  rows,ret=prefix_dead(seven_pressure,11,n-8);fixtures.append((f'pressure7_{n}',rows,ret))
 # Exact alias exercises at later source row ordinals; raw field width6 is necessary at n32.
 for n in (9,16,32):
  for label in ('cmp_dead_overwrite_u','cmp_dead_overwrite_s'):
   orig=previous['actual_sources'][label];rows,ret=prefix_dead(orig['ordinary_ops'],orig['ordinary_return'],n-7);fixtures.append((f'{label}_{n}',rows,ret))
 # Explicit sign-sensitive independent row controls at extended widths: dead prefix places comparison at high slot.
 for n in (9,32):
  for code in (7,8):
   for flip in (0,1):
    rows=[(code,flip,1-flip,2,3)];rows,ret=prefix_dead(rows,4,n-1);fixtures.append((f'signedness_{n}_{code}_{flip}',rows,ret))
 for n in (9,32):
  rows,ret=prefix_dead([(1,0,1,0,0),(1,4,0,0,0)],5,n-2);fixtures.append((f'right_reuse_{n}',rows,ret))
 vs=z3.BitVecs('a b c d',64)
 def values_for(ops):
  v=list(vs)
  for op,a,b,c,d in ops:v.append(calc(op,v[a],v[b]) if op<=6 else z3.If(z3.ULT(v[a],v[b]) if op==7 else v[a]<v[b],v[c],v[d]))
  return v
 def same_expr(a,b):
  if z3.eq(a,b):return 'identical',None
  s=z3.Solver();s.set(timeout=10000);s.add(a!=b);status=s.check()
  if status==z3.unknown:return 'unknown',{'reason':s.reason_unknown(),'query':s.to_smt2()}
  req(status==z3.unsat,'actual per-step live register expression counterexample')
  return 'unsat',None
 sources={};objects={};refusals=[];unproved=[];invalid=[];abirows={};mutants=[];strategy_counts={};aliases=[];step_checks={'identical':0,'unsat':0,'unknown':0}
 for name,ops,ret in fixtures:
  n=len(ops);subject=core(name,ops,ret);raw=render_assembly(subject.as_dict()).encode();validated=assemble_program(raw);req(validated.sha256==subject.sha256,'exact ordinary pure conditional fixture source')
  hostrows,orows,oret=ordinary_descriptor(validated);req(wire(orows)==wire(ops) and oret==ret,'exact independently ordinary verified extended semantic graph')
  rows=[ask('row_word',n,i+1,*x) for i,x in enumerate(ops)];req(rows==hostrows and all(rows),'actual native row28 packing, independently compared')
  (out/(name+'.hepta')).write_bytes(raw);(out/(name+'.core.json')).write_bytes(validated.canonical_bytes)
  afters={};needed={ret};live_mask=1<<ret;back=[]
  for slot in range(n,0,-1):
   row=rows[slot-1];afters[slot]=live_mask;outslot=slot+3
   if outslot in needed:
    needed.remove(outslot);op,a,b,c,d=ops[slot-1];needed.update((a,b));needed.update((c,d) if op>=7 else ())
   actual=ask('frontier',n,slot,row,live_mask);req(actual==sum(1<<v for v in needed),'actual native conditional backwards extended live set')
   back.append({'slot':slot,'row':row,'after':live_mask,'before':actual});live_mask=actual
  sources[name]={'core_sha256':validated.sha256,'source_sha256':sha(raw),'ordinary_ops':ops,'ordinary_return':ret,'native_rows':rows,'actual_backward_trace':back,'frontier_peak':max([live_mask.bit_count()]+[v.bit_count() for v in afters.values()]),'host_source_fixture_fields_to_native_row_pack':True}
  vals=values_for(ops)
  for budget in (7,9):
   key=f'{name}-budget{budget}';m=ask('initial',budget);req(fields(m)==[63,3,2,1,0,63,63,63,63],'actual native explicit initial map');trace=[];code=bytearray();regs=dict(zip((7,6,2,1),vs));refusal=None;unknown_steps=[]
   for slot in range(1,n+1):
    row=rows[slot-1];after=afters[slot];control=n|(slot<<6)|(budget<<12);size=ask('step',control,row,m,after,0);nm=ask('step',control,row,m,after,256);strat=ask('step',control,row,m,after,257)
    oldmap=fields(m);op,a,b,yes,no=ops[slot-1];dst=slot+3
    if size==MASK:
     req(nm==strat==MASK and (after>>dst)&1,'actual pure pressure refusal all selectors')
     before=next(x['before'] for x in back if x['slot']==slot);req(all(v in oldmap for v in range(slot+3) if (before>>v)&1),'actual valid map contains all required prior live values')
     cand=[]
     for j,v in enumerate(oldmap[:budget]):
      if v!=63 and (after>>v)&1:continue
      if op<=6 and v==b and op==2 and a!=b:continue
      cand.append(j)
     req(not cand,'actual independent no legal register on selected budget')
     refusal={'source':name,'budget':budget,'slot':slot,'row':row,'after_live':after,'before_map':oldmap,'partial_hex':code.hex(),'partial_not_executed':True,'actual_refusal':MASK,'independent_legal_destinations':cand};break
    req(nm!=MASK and 0<=size<=10 and 0<=strat<=6 and (strat==0)==(size==0),'actual native forward segment and state metadata')
    bs=bytes(ask('step',control,row,m,after,q) for q in range(1,size+1));req(ask('step',control,row,m,after,size+1)==MASK,'actual native segment exact end refusal')
    regs,decoded,ended=decode_part(bs,regs);req(not ended,'no early target return');newmap=fields(nm);req(all(v==63 for v in newmap[budget:]) and len([v for v in newmap if v!=63])==len(set(v for v in newmap if v!=63)),'native budget map unique and forbidden slots empty')
    for v in range(slot+4):
     if (after>>v)&1:
      req(v in newmap,'actual all live source values mapped');phy=REGS[newmap.index(v)];req(phy in regs,'actual live physical register defined');status,detail=same_expr(regs[phy],vals[v]);step_checks[status]+=1
      if status=='unknown':
       nmq=f'{key}-step{slot}-live{v}';data=detail['query'].encode();(out/(nmq+'.smt2')).write_bytes(data);unknown_steps.append({'query_name':nmq,'slot':slot,'value':v,'reason':detail['reason'],'query_sha256':sha(data),'not_a_proof':True})
    req(strat!=5 or any(isinstance(x[0],int) and x[0] in (67,77) for x in decoded),'actual original inverse conditional CMOV emitted')
    trace.append({'slot':slot,'row':row,'after_live':after,'before_map':oldmap,'after_map':newmap,'native_strategy':strat,'machine_hex':bs.hex(),'decoded':decoded});strategy_counts[str(strat)]=strategy_counts.get(str(strat),0)+1;code.extend(bs);m=nm
   if refusal:
    refusal['partial_live_unknowns']=unknown_steps;refusals.append(refusal);continue
   size=ask('finish',n,ret,budget,m,0);req(size in (1,4),'native actual return length metadata');tail=bytes(ask('finish',n,ret,budget,m,q) for q in range(1,size+1));req(ask('finish',n,ret,budget,m,size+1)==MASK,'native return end refusal');code.extend(tail)
   regs,_,done=decode_part(tail,regs,True);req(done,'actual native return decode');whole,decoded,done=decode_part(bytes(code),dict(zip((7,6,2,1),vs)),True);req(done,'actual independently decoded complete target')
   solver=z3.Solver();solver.set(timeout=10000);solver.add(whole[0]!=expected(ops,ret,vs));status=solver.check();proof=solver.to_smt2().encode();(out/(key+'.smt2')).write_bytes(proof)
   req(status in (z3.unsat,z3.unknown),'actual full native machine correctness counterexample')
   if status==z3.unknown or unknown_steps:
    unproved.append({'label':key,'native_code_hex':code.hex(),'whole_status':str(status),'whole_reason':solver.reason_unknown() if status==z3.unknown else None,'proof_sha256':sha(proof),'partial_live_unknowns':unknown_steps,'not_executed':True});continue
   # Emit/execute only after complete actual native proof; no unknown is counted.
   symbol=validated.as_dict()['exports'][0];obj=write_elf_object(bytes(code),[{'name':symbol,'offset':0,'size':len(code),'global':True}],[],text_alignment=16);binding=verify_object(obj,bytes(code),symbol);(out/(key+'.o')).write_bytes(obj)
   sofile=out/(key+'.so');pr=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(out/(key+'.o')),'-o',str(sofile)],capture_output=True,check=True,timeout=15);req(not pr.stdout and not pr.stderr,'pure ELF-only link')
   fd,ff,identity=sealed_load(sofile.read_bytes(),[symbol]);ptr=ctypes.cast(ff[symbol],ctypes.c_void_p).value;off=identity['symbols'][symbol]['file_offset'];req(ctypes.string_at(ptr,len(code))==bytes(code) and os.pread(fd,len(code),off)==bytes(code),'actual exact sealed complete native target pre-call')
   ar=[]
   for v in inputs:
    got=ctypes.c_uint64(0xa5a5a5a5a5a5a5a5);want=expected(ops,ret,v);req(obs(ptr,*v,ctypes.byref(got))==1 and got.value==want,'actual complete native four-u64 full ABI '+key);ar.append((*v,want,got.value))
   req(verify_loaded_symbols(fd,ff)==identity and ctypes.string_at(ptr,len(code))==bytes(code) and os.pread(fd,len(code),off)==bytes(code),'actual full sealed machine after ABI')
   abirows[key]=ar;objects[key]={'name':name,'variant':f'budget{budget}','budget':budget,'raw_source_sha256':sha(raw),'actual_core_sha256':validated.sha256,'native_descriptor':rows,'ordinary_ops':ops,'ordinary_return_slot':ret,'actual_public_symbol':symbol,'actual_native_code_hex':code.hex(),'native_code_sha256':sha(bytes(code)),'actual_native_plan_trace':trace,'tail_hex':tail.hex(),'decoded_instructions':decoded,'direct_proof':'unsat','proof_sha256':sha(proof),'object_sha256':sha(obj),'linked_sha256':h(sofile),'object_binding':binding,'sealed_mapping_identity':stable_identity(identity),'actual_abi_calls':len(ar),'actual_abi_rows_sha256':sha(wire(ar))}
   if name.startswith('cmp_dead_overwrite_'):
    step=trace[n-4];req(step['slot']==n-3,'actual shifted alias row position');op,a,b,c,d=ops[step['slot']-1];dest=step['after_map'].index(step['slot']+3);oldval=step['before_map'][dest]
    req(step['native_strategy']==6 and oldval in (a,b) and step['decoded'][0][0]=='cmp','actual CMP-before-overwrite of dead comparison register at extended ordinal')
    aliases.append({'key':key,'slot':step['slot'],'old_comparison_value':oldval,'physical_register':REGS[dest],'actual_decoded':step['decoded'],'actual_exact_alias_proof':True})
  # Actual malformed source row controls, both explicit budget paths, no target execution.
  row=rows[0];mask=afters[1]
  for badrow in (row&~15,row|(1<<28),row|(63<<4)):
   req(ask('frontier',n,1,badrow,mask)==MASK,'native malformed row28 backwards refusal')
   for budget in (7,9):
    init=ask('initial',budget);ctrlword=n|(1<<6)|(budget<<12);req(ask('step',ctrlword,badrow,init,mask,0)==ask('step',ctrlword,badrow,init,mask,256)==ask('step',ctrlword,badrow,init,mask,257)==MASK,'actual malformed row28 forward all selectors refuse')
   invalid.append({'source':name,'row':badrow,'actual_refusal':MASK,'not_executed':True})
 # Exact real pressure regimes at each selected width; no missing live values disguised as pressure.
 for n in (9,12,16,24,32):
  for budget in (7,9):req(any(x['source']==f'pressure9_{n}' and x['budget']==budget for x in refusals),'real extended pressure9 valid graph refuses selected no-spill domain')
  req(any(x['source']==f'pressure7_{n}' and x['budget']==7 for x in refusals) and (f'pressure7_{n}-budget9' in objects or any(x['label']==f'pressure7_{n}-budget9' for x in unproved)),'genuine restricted pressure with separate9 actual plan, no fallback')
 req(max(max(max(r[1:]) for r in z['ordinary_ops']) for z in sources.values())>=34,'actual high six-bit prior SSA operand beyond old 4-bit bound')
 right_controls=[]
 for n in (9,32):
  for budget in (7,9):
   key=f'right_reuse_{n}-budget{budget}';z=objects[key];st=z['actual_native_plan_trace'][n-2];req(st['slot']==n-1 and st['native_strategy']==2 and st['before_map'][st['after_map'].index(st['slot']+3)]==1,'actual high-ordinal commutative right-dead register reuse')
   right_controls.append({'key':key,'slot':st['slot'],'actual_decoded':st['decoded'],'actual_strategy':2})
 req(set(strategy_counts)==set(map(str,range(7))),'all seven explicit native allocation strategies observed in extended profile')

 explicit=[];init=ask('initial',7);row=ask('row_word',9,1,7,0,1,2,3)
 for kind,args in [('initial',(6,)),('initial',(8,)),('row_word',(8,1,1,0,1,0,0)),('row_word',(33,1,1,0,1,0,0)),('row_word',(9,1,9,0,1,0,0)),('row_word',(9,1,1,0,4,0,0)),('row_word',(9,1,1,0,1,1,0)),('row_word',(32,32,1,35,0,0,0)),('frontier',(9,0,row,16)),('frontier',(9,1,row,32)),('step',(9|(1<<6)|(7<<12)|(1<<16),row,init,16,0)),('step',(9|(1<<6)|(7<<12),row,init&~(63<<42),16,0)),('step',(9|(1<<6)|(7<<12),row,init&~63,16,0)),('step',(9|(1<<6)|(7<<12),row,init|(1<<63),16,0)),('step',(9|(1<<6)|(7<<12),row,init,16,258)),('finish',(9,13,7,init,0)),('finish',(9,0,8,init,0))]:
  v=ask(kind,*args);req(v==(0 if kind=='row_word' else MASK),'actual original-shaped extended malformed control refusal');explicit.append({'query':kind,'args':args,'actual_refusal':v,'not_executed':True})
 # Actual isolated fresh sign-mode mutation queries on explicit sign-sensitive high-ordinal accepted source controls.
 for key,z in objects.items():
  if not z['name'].startswith('signedness_'):continue
  code=bytes.fromhex(z['actual_native_code_hex']);idx=next((i for i in range(len(code)-1) if code[i]==15 and code[i+1] in (66,67,76,77)),None);req(idx is not None,'actual explicit high-ordinal compare CMOV')
  bad=bytearray(code);bad[idx+1]={66:76,67:77,76:66,77:67}[bad[idx+1]];rr,_,done=decode_part(bytes(bad),dict(zip((7,6,2,1),vs)),True);req(done,'fresh machine mutation complete decoder');s=z3.Solver();s.set(timeout=10000);s.add(rr[0]!=expected(z['ordinary_ops'],z['ordinary_return_slot'],vs));status=s.check();data=s.to_smt2().encode();nm=f'mutant-{len(mutants)}';(out/(nm+'.smt2')).write_bytes(data);req(status==z3.sat,'actual explicitly constructed sign-sensitive concrete mutation witness')
  mutants.append({'name':nm,'label':key,'mutant_hex':bad.hex(),'proof_sha256':sha(data),'result':'sat','counterexample':[s.model().eval(v,model_completion=True).as_long() for v in vs],'not_executed':True})
 for key in ('chain9-budget9','chain32-budget9'):
  if key not in objects:continue
  code=bytes.fromhex(objects[key]['actual_native_code_hex'])
  for k,bad in [('truncated_ret',code[:-1]),('unreviewed_opcode',bytes([0xcc])+code[1:])]:
   try:decode_part(bad,dict(zip((7,6,2,1),vs)),True)
   except (AssertionError,KeyError,IndexError):mutants.append({'name':k+'-'+key,'mutant_hex':bad.hex(),'actual_decoder_refusal':True,'not_executed':True})
   else:raise ValueError('actual malformed extended machine decoder accepted')
 previous_unknown=[{'label':x['label'],'proof_sha256':x['proof_sha256'],'reason':x['reason_unknown'],'not_retried':True} for x in previous['mutants_not_executed'] if x.get('result')=='unknown']
 for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);req(os.pread(fd,len(raw)+1,0)==raw,'all sealed planner/observer/actual target bytes post-run')
 abi=wire(abirows);(out/'abi.json.gz').write_bytes(gzip.compress(abi,mtime=0,compresslevel=9));req(shutil.disk_usage(H).free>=int(3.5*1024**3),'original disk floor maintained')
 report={'status':'ACTUAL_NATIVE_HIA_9_32_CONDITIONAL_PRESSURE_ROW28_STREAM_X64','native_source_sha256':sha(native),'native_core_sha256':p.sha256,'native_object_sha256':h(objpath),'native_linked_sha256':h(sopath),'decoder_sha256':h(H/'decoder.py'),'oracle_sha256':h(H/'oracle.py'),'observer_sha256':h(observer_dir/'observer.so'),'prior_1804_report_sha256':h(previous_dir/'report.json'),'prior_1825_report_sha256':h(rawprior_dir/'report.json'),'actual_prior_1825_machine_replay':oldreplays,'actual_sources':sources,'actual_native_queries':counts,'actual_strategy_counts':strategy_counts,'actual_compare_before_overwrite_alias_controls':aliases,'actual_right_dead_reuse_controls':right_controls,'per_step_live_check_counts':step_checks,'actual_machine_objects':len(objects),'actual_direct_unsat':len(objects),'actual_profile_objects':objects,'actual_pressure_refusals':refusals,'actual_target_unproved_not_executed':unproved,'actual_abi_calls':sum(len(x) for x in abirows.values()),'abi_raw_sha256':sha(abi),'abi_gzip_sha256':h(out/'abi.json.gz'),'malformed_profile_controls':invalid,'explicit_malformed_controls':explicit,'mutants_not_executed':mutants,'historical_incidental_unknowns_not_retried':previous_unknown,'host_verified_ordinary_fixture_descriptor_fields':True,'native_row28_pack_and_machine_plan':True,'no_host_machine_operation_selection':True,'no_automatic_fallback':True,'ordinary_validation_required':True,'native_B3':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(report));print('actual sources',len(sources),'accepted',len(objects),'pressure',len(refusals),'unproved not executed',len(unproved),'native queries',sum(counts.values()),'direct UNSAT',len(objects),'ABI',report['actual_abi_calls'],'strategy',strategy_counts,'report',h(out/'report.json'))
if __name__=='__main__':main()
