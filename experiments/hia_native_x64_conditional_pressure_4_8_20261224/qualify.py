"""Actual new separate native pure conditional pressure-aware 4–8 row x64 stream."""
from pathlib import Path
import ctypes,hashlib,json,sys,struct,random,subprocess,gzip,os,itertools,ast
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
 out=Path(sys.argv[1]).resolve();prior=Path(sys.argv[2]).resolve();old=Path(sys.argv[3]).resolve();prior1786=Path(sys.argv[4]).resolve();out.mkdir()
 req(h(prior/'stream_register.hepta')=='0832325f95ac941dd7dc4682d76863b1444f5b335c134c95c94bfb0fd45096af' and h(prior/'actual.json')=='172bc52bf1f2e657ea2505fcadc29c1744c87eca4e03befef7811eac29746265','exact old register native source receipt')
 req(h(old/'conditional_dependency.hepta')=='4be697006a6a9b5fd3667f1dd71ff490b89ce86d539f99827c0ce83c2ab0ad95' and h(old/'actual.json')=='6def338cb5afe61c8cb452a27b136174721b5df4c38aa6058a653505d135f9a7' and h(old/'planner.so')=='d2ae9232d98ad3725d8431b83cc457d41433b68471c969de5b80566f6fd5e4b0','exact unchanged original conditional dependency profile')
 req(h(prior1786/'report.json')=='56e372954f690207df9cf59d627811c2c1f198ed317bb5b336cc9271d75dd10c','exact #1786 original raw typed target actual report')
 req(h(H/'observer.S')==h(old/'observer.S')=='5f62954ab41afb848ba3370012e822490a3b94d1461e58dc2b4859da69f22506' and h(old/'observer.so')=='3c38d8f83bfe72ab98000a9c2b27824494593585e10b04427d797a76e2be2b5b','exact original full four-u64 observer')
 # Exact prior HIA helper source bodies (from authored prior source itself, excluding header).
 native=(H/'pressure.hepta').read_bytes();p=assemble_program(native);req(p.sha256=='272a1591a911f2b786e5d2264c9adaf492158d141f153a75d4912fa62c71455a','exact separate new HIA planner Core')
 oldcore=assemble_program((prior/'stream_register.hepta').read_bytes()).as_dict();newcore=p.as_dict();oldf={f['name']:f for f in oldcore['functions']};newf={f['name']:f for f in newcore['functions']}
 for name in ('rex','modrm','opbyte','slotreg','lookup','map_valid'):req(oldf[name]==newf[name],'exact reused #1715 HIA encoder/register helper body '+name)
 o=out/'planner.o';so=out/'planner.so';x=build_program_machine(p,o,kind='object');y=build_program_machine(p,so,kind='shared',linker='/usr/bin/ld');req(x['object_sha256']==y['object_sha256']==h(o) and y['artifact_sha256']==h(so),'actual new HIA direct compiled native planner')
 _,fs,_=sealed_load(so.read_bytes(),['row_word','frontier','initial','step','finish']);_,osf,_=sealed_load((old/'planner.so').read_bytes(),['plan_byte']);_,of,_=sealed_load((old/'observer.so').read_bytes(),['check_entry'])
 calls={k:0 for k in fs};calls['prior_plan_byte']=0
 for k,n in [('row_word',7),('frontier',4),('initial',1),('step',5),('finish',5)]:fs[k].argtypes=[ctypes.c_uint64]*n;fs[k].restype=ctypes.c_uint64
 osf['plan_byte'].argtypes=[ctypes.c_uint64]*2;osf['plan_byte'].restype=ctypes.c_uint64
 def ask(k,*args):
  calls[k]+=1;return (osf['plan_byte'] if k=='prior_plan_byte' else fs[k])(*args)
 obs=of['check_entry'];obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
 prior_report=json.loads((prior1786/'report.json').read_bytes());oldcases=[z for z in prior_report['actual_profile_objects'].values() if z['variant']=='optimized'];req(len(oldcases)==35,'exact prior old conditional actual corpus')
 prior_checks=[]
 for z in oldcases:
  desc=z['native_descriptor'];n=len(bytes.fromhex(z['actual_native_code_hex']));req(ask('prior_plan_byte',desc,0)==n,'actual unchanged prior metadata')
  code=bytes(ask('prior_plan_byte',desc,i) for i in range(1,n+1));req(code.hex()==z['actual_native_code_hex'] and ask('prior_plan_byte',desc,n+1)==0xffffffff,'actual prior #1786 machine bytes remain unchanged')
  rows=z['ordinary_ops'];op,a,b,c,d=rows[0];req(ask('row_word',len(rows),1,op,a,b,c,d)==0,'new profile explicitly refuses previous width')
  prior_checks.append({'name':z['name'],'prior_desc':desc,'actual_old_code_sha256':sha(code),'new_width_refusal':0})
 req(ask('prior_plan_byte',0,0)==0xffffffff and ask('prior_plan_byte',0,1)==0xffffffff,'original width0 refusal (4 mod legacy 2-bit field not reinterpreted)')
 # Finite exact ordinary HIA fixtures. Host supplies verified typed row operands to native row pack, not native machine plan.
 rng=random.Random(2026122420);fixtures=[]
 for n in range(4,9):
  for k in range(8):
   rows=[]
   # Dense dependent cases and explicit dead rows/early return mixed with all opcode families.
   for j in range(n):
    op=1+(k+j)%8;a=rng.randrange(j+4);b=rng.randrange(j+4)
    if j>0 and k%2==0:a=j+3
    c,d=(rng.randrange(j+4),rng.randrange(j+4)) if op>=7 else (0,0)
    if j>0 and op>=7 and k%3==0:c=j+3
    rows.append((op,a,b,c,d))
   ret=n+3 if k%3!=0 else rng.randrange(n+4)
   fixtures.append((f'n{n}-mix{k}',rows,ret))
 # Explicit 9-live frontier, budget7 pressure, same graph full9 accepted with no auto fallback.
 for k in range(6):
  rows=[]
  for i in range(5):
   op=1+(k+i)%8
   rows.append((op,i%4,(i+1)%4,(i+2)%4,(i+3)%4) if op>=7 else (op,i%4,(i+1)%4,0,0))
  rows += [(7,4,5,6,7),(8,0,1,8,2),(7+(k%2),9,10,3,0)];fixtures.append((f'pressure{k}',rows,11))
 # Target exact strategy edge cases: true-dead inverse reuse, false-dead reuse, compare operand overwrite (CMP before MOV), dead row pruning.
 fixtures += [
  ('true_inverse_u',[(7,0,1,2,3),(1,4,3,0,0),(1,5,0,0,0),(1,6,1,0,0)],7),
  ('true_inverse_s',[(8,0,1,2,3),(2,4,3,0,0),(3,5,0,0,0),(4,6,1,0,0)],7),
  ('false_reuse',[(7,0,1,2,3),(1,4,2,0,0),(1,5,0,0,0),(1,6,1,0,0)],7),
  ('both_arms_live',[(8,0,1,2,3),(1,4,2,0,0),(1,5,3,0,0),(1,6,1,0,0)],7),
  ('equal_comparison',[(8,0,0,1,2),(7,3,3,4,1),(5,5,0,0,0),(6,6,2,0,0)],7),
  ('select_same_arm',[(7,0,1,2,2),(8,3,0,4,4),(2,5,1,0,0),(1,6,3,0,0)],7),
  ('returns_param',[(8,0,1,2,3),(7,4,2,1,3),(3,5,1,0,0),(6,6,2,0,0)],0),
  ('signedness_u_ab',[(7,0,1,2,3),(1,0,1,0,0),(3,2,3,0,0),(6,5,6,0,0)],4),
  ('signedness_s_ab',[(8,0,1,2,3),(1,0,1,0,0),(3,2,3,0,0),(6,5,6,0,0)],4),
  ('signedness_u_ba',[(7,1,0,2,3),(1,0,1,0,0),(3,2,3,0,0),(6,5,6,0,0)],4),
  ('signedness_s_ba',[(8,1,0,2,3),(1,0,1,0,0),(3,2,3,0,0),(6,5,6,0,0)],4),
  ('cmp_dead_overwrite_u',[(1,0,2,0,0),(2,1,3,0,0),(6,2,3,0,0),(7,0,1,4,5),(7,4,5,6,2),(8,8,7,3,5),(1,9,7,0,0)],10),
  ('cmp_dead_overwrite_s',[(1,0,2,0,0),(2,1,3,0,0),(6,2,3,0,0),(8,0,1,4,5),(7,4,5,6,2),(8,8,7,3,5),(1,9,7,0,0)],10),
 ]
 edges=(0,1,2,1<<63,(1<<63)-1,MASK);inputs=[]
 for a,b in itertools.combinations(range(4),2):
  for x,y in itertools.product(edges,repeat=2):
   v=[1,0x123456789abcdef0,MASK-1,(1<<63)+1];v[a]=x;v[b]=y;inputs.append(tuple(v))
 inputs += [tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(512-len(inputs))];req(len(inputs)==512 and all(len(v)==4 for v in inputs),"exact actual four-u64 ABI corpus shape")
 vs=z3.BitVecs('a b c d',64)
 def fields(m):return [(m>>(6*i))&63 for i in range(9)]
 def logical_values(ops):
  v=list(vs)
  for op,a,b,c,d in ops:v.append(calc(op,v[a],v[b]) if op<=6 else z3.If(z3.ULT(v[a],v[b]) if op==7 else v[a]<v[b],v[c],v[d]))
  return v
 def same_expr(a,b):
  if z3.eq(a,b):return 'identical'
  s=z3.Solver();s.set(timeout=10000);s.add(a!=b);req(s.check()==z3.unsat,'actual per-step live register expression equivalence');return 'unsat'
 sources={};objects={};refusals=[];invalid=[];abirows={};strategy_counts={};mutants=[];step_checks={'identical':0,'unsat':0}
 for name,ops,ret in fixtures:
  n=len(ops);c=core(name.replace('-','_'),ops,ret);raw=render_assembly(c.as_dict()).encode();validated=assemble_program(raw);req(validated.sha256==c.sha256,'exact ordinary full typed fixture/source validation')
  host_rows,decodedrows,decret=ordinary_descriptor(validated);req(decodedrows==ops and decret==ret,'independent ordinary fixture graph')
  rows=[ask('row_word',n,i+1,*x) for i,x in enumerate(ops)];req(rows==host_rows and all(rows),'actual HIA native 20-bit row packing matches independent ordinary graph')
  (out/(name+'.hepta')).write_bytes(raw);(out/(name+'.core.json')).write_bytes(validated.canonical_bytes)
  # Native backward frontier using exact row words. Independent set oracle verifies every actual transition.
  afters={};needed={ret};live_mask=1<<ret;bt=[]
  for slot in range(n,0,-1):
   afters[slot]=live_mask;row=rows[slot-1];outslot=slot+3
   if outslot in needed:
    needed.remove(outslot);op,a,b,c,d=ops[slot-1];needed.update((a,b));needed.update((c,d) if op>=7 else ())
   actual=ask('frontier',n,slot,row,live_mask);req(actual==sum(1<<v for v in needed),'actual native conditional backward live set')
   bt.append({'slot':slot,'row':row,'after':live_mask,'before':actual});live_mask=actual
  sources[name]={'core_sha256':validated.sha256,'source_sha256':sha(raw),'ordinary_ops':ops,'ordinary_return':ret,'native_rows':rows,'actual_backward_trace':bt,'frontier_peak':max([live_mask.bit_count()]+[x.bit_count() for x in afters.values()]),'host_source_fixture_fields_to_native_row_pack':True}
  vals=logical_values(ops)
  for budget in (7,9):
   key=f'{name}-budget{budget}';m=ask('initial',budget);req(fields(m)==[63,3,2,1,0,63,63,63,63],'explicit native SysV four-arg initial map');trace=[];code=bytearray();regs=dict(zip((7,6,2,1),vs));refusal=None
   for slot in range(1,n+1):
    row=rows[slot-1];after=afters[slot];ctrl=n|(slot<<4)|(budget<<8);size=ask('step',ctrl,row,m,after,0);nm=ask('step',ctrl,row,m,after,256);strat=ask('step',ctrl,row,m,after,257)
    oldmap=fields(m);op,a,b,yes,no=ops[slot-1];dst=slot+3
    if size==MASK:
     req(nm==strat==MASK and (after>>dst)&1,'actual explicit pressure refusal all selectors')
     before=next(x['before'] for x in bt if x['slot']==slot);req(all(v in oldmap for v in range(slot+3) if (before>>v)&1),'valid actual input live values all held')
     # Independently enumerate all legal reusable destinations under explicit policy.
     cand=[]
     for j,v in enumerate(oldmap[:budget]):
      if v!=63 and (after>>v)&1:continue
      if op<=6:
       if v==b and op==2 and a!=b:continue
      cand.append(j)
     req(not cand,'native pressure refusal with no available legal destination')
     refusal={'source':name,'budget':budget,'slot':slot,'row':row,'after_live':after,'before_map':oldmap,'partial_hex':code.hex(),'partial_not_executed':True,'actual_refusal':MASK,'independent_legal_destinations':cand};break
    req(nm!=MASK and 0<=size<=10 and 0<=strat<=6 and (strat==0)==(size==0),'actual native plan row metadata/state/strategy')
    bs=bytes(ask('step',ctrl,row,m,after,q) for q in range(1,size+1));req(ask('step',ctrl,row,m,after,size+1)==MASK,'actual native row segment bound')
    regs,decoded,ended=decode_part(bs,regs);req(not ended,'no premature target return');newmap=fields(nm);req(all(v==63 for v in newmap[budget:]) and len([v for v in newmap if v!=63])==len(set(v for v in newmap if v!=63)),'actual explicit budget map unique and forbidden slots unchanged')
    for v in range(slot+4):
     if (after>>v)&1:
      req(v in newmap,'all actual live source slots retained');phy=REGS[newmap.index(v)];req(phy in regs,'actual decoder live register initialized');step_checks[same_expr(regs[phy],vals[v])]+=1
    req(strat!=5 or any(isinstance(x[0],int) and x[0] in (67,77) for x in decoded),'actual inverse conditional reuse emits correct inverse code')
    trace.append({'slot':slot,'row':row,'after_live':after,'before_map':oldmap,'after_map':newmap,'native_strategy':strat,'machine_hex':bs.hex(),'decoded':decoded});strategy_counts[str(strat)]=strategy_counts.get(str(strat),0)+1;code.extend(bs);m=nm
   if refusal is not None:
    refusals.append(refusal);req(budget==7,'full 9-register domain must accept all selected finite inputs');continue
   size=ask('finish',n,ret,budget,m,0);req(size in (1,4),'native exact return metadata');tail=bytes(ask('finish',n,ret,budget,m,q) for q in range(1,size+1));req(ask('finish',n,ret,budget,m,size+1)==MASK,'actual native return bound');code.extend(tail)
   regs,_,done=decode_part(tail,regs,True);req(done and 0 in regs,'actual native return code')
   whole,decoded,done=decode_part(bytes(code),dict(zip((7,6,2,1),vs)),True);req(done,'whole independent actual native decoded code');req(same_expr(whole[0],regs[0]) in ('identical','unsat'),'whole versus per-step exact')
   solver=z3.Solver();solver.set(timeout=10000);solver.add(whole[0]!=expected(ops,ret,vs));status=solver.check();proof=solver.to_smt2().encode();(out/(key+'.smt2')).write_bytes(proof);req(status==z3.unsat,'original direct whole actual machine all-input SMT '+key)
   # Exact code bytes wrapped only into ordinary ELF; symbol name from ordinary verified source fixture.
   symbol=validated.as_dict()['exports'][0];obj=write_elf_object(bytes(code),[{'name':symbol,'offset':0,'size':len(code),'global':True}],[],text_alignment=16);binding=verify_object(obj,bytes(code),symbol);(out/(key+'.o')).write_bytes(obj)
   sofile=out/(key+'.so');pr=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(out/(key+'.o')),'-o',str(sofile)],capture_output=True,check=True,timeout=15);req(not pr.stdout and not pr.stderr,'pure ELF-only link')
   fd,ff,identity=sealed_load(sofile.read_bytes(),[symbol]);ptr=ctypes.cast(ff[symbol],ctypes.c_void_p).value;off=identity['symbols'][symbol]['file_offset'];req(ctypes.string_at(ptr,len(code))==bytes(code) and os.pread(fd,len(code),off)==bytes(code),'actual sealed full loaded machine bytes pre-ABI')
   ar=[]
   for v in inputs:
    got=ctypes.c_uint64(0xa5a5a5a5a5a5a5a5);want=expected(ops,ret,v);req(obs(ptr,*v,ctypes.byref(got))==1 and got.value==want,'actual full four-arg RAX/cal-save/RSP ABI '+key);ar.append((*v,want,got.value))
   req(verify_loaded_symbols(fd,ff)==identity and ctypes.string_at(ptr,len(code))==bytes(code) and os.pread(fd,len(code),off)==bytes(code),'actual full sealed post-ABI machine bytes')
   abirows[key]=ar;objects[key]={'name':name,'variant':f'budget{budget}','budget':budget,'raw_source_sha256':sha(raw),'actual_core_sha256':validated.sha256,'native_descriptor':rows,'ordinary_ops':ops,'ordinary_return_slot':ret,'actual_public_symbol':symbol,'actual_native_code_hex':code.hex(),'native_code_sha256':sha(bytes(code)),'actual_native_plan_trace':trace,'tail_hex':tail.hex(),'decoded_instructions':decoded,'direct_proof':'unsat','proof_sha256':sha(proof),'object_sha256':sha(obj),'linked_sha256':h(sofile),'object_binding':binding,'sealed_mapping_identity':stable_identity(identity),'actual_abi_calls':len(ar),'actual_abi_rows_sha256':sha(wire(ar))}
  # Independent malformed native row controls across both explicitly budgeted domains.
  row=rows[0];mask=afters[1]
  for badrow in (row&~15,row|(1<<20),row|(15<<4)):
   req(ask('frontier',n,1,badrow,mask)==MASK,'native malformed 20-bit row backwards refusal')
   for budget in (7,9):
    init=ask('initial',budget);ctrl=n|(1<<4)|(budget<<8)
    req(ask('step',ctrl,badrow,init,mask,0)==ask('step',ctrl,badrow,init,mask,256)==ask('step',ctrl,badrow,init,mask,257)==MASK,'actual malformed row refuses all native forward selectors')
   invalid.append({'source':name,'row':badrow,'actual_refusal':MASK,'not_executed':True})
 req(len(refusals)>=6 and all(x['budget']==7 for x in refusals) and all(f'pressure{k}-budget9' in objects for k in range(6)) and set(strategy_counts)==set(map(str,range(7))),'actual pressure cases and all seven native strategies covered')
 cmp_alias=[]
 for name in ('cmp_dead_overwrite_u','cmp_dead_overwrite_s'):
  for budget in (7,9):
   key=f'{name}-budget{budget}';rec=objects[key];step=rec['actual_native_plan_trace'][3];op,a,b,c,d=rec['ordinary_ops'][3];dst=step['after_map'].index(7);oldval=step['before_map'][dst];req(step['native_strategy']==6 and oldval in (a,b) and step['decoded'][0][0]=='cmp','actual dead comparison alias overwrite only after captured flags')
   cmp_alias.append({'key':key,'slot':4,'old_comparison_value':oldval,'physical_register':REGS[dst],'actual_decoded':step['decoded'],'actual_exact_alias_proof':True})

 explicit=[]
 init=ask('initial',7);row=ask('row_word',4,1,7,0,1,2,3)
 for k,args in [('initial',(6,)),('initial',(8,)),('row_word',(3,1,1,0,1,0,0)),('row_word',(9,1,1,0,1,0,0)),('row_word',(4,1,9,0,1,0,0)),('row_word',(4,1,1,0,4,0,0)),('row_word',(4,1,1,0,1,1,0)),('frontier',(4,0,row,16)),('frontier',(4,1,row,32)),('step',(4|(1<<4)|(7<<8)|(1<<12),row,init,16,0)),('step',(4|(1<<4)|(7<<8),row,init&~(63<<42),16,0)),('step',(4|(1<<4)|(7<<8),row,init&~63,16,0)),('step',(4|(1<<4)|(7<<8),row,init|(1<<63),16,0)),('step',(4|(1<<4)|(7<<8),row,init,16,258)),('finish',(4,8,7,init,0)),('finish',(4,0,8,init,0))]:
  v=ask(k,*args);req(v==(0 if k=='row_word' else MASK),'actual malformed control exact refusal '+str((k,args,v)));explicit.append({'query':k,'args':args,'actual_refusal':v,'not_executed':True})
 # Explicit sign-mode/inverse CMOV and bad-opcode controls from actual native machine bytes; never executed.
 for key,z in objects.items():
  code=bytes.fromhex(z['actual_native_code_hex'])
  for i in range(len(code)-1):
   if code[i]!=15 or code[i+1] not in (66,67,76,77):continue
   alt=bytearray(code);alt[i+1]={66:76,67:77,76:66,77:67}[code[i+1]]
   try:rr,_,done=decode_part(bytes(alt),dict(zip((7,6,2,1),vs)),True)
   except (AssertionError,KeyError,IndexError):continue
   req(done,'mutant full decoder');s=z3.Solver();s.set(timeout=10000);s.add(rr[0]!=expected(z['ordinary_ops'],z['ordinary_return_slot'],vs));status=s.check();req(status in (z3.sat,z3.unsat,z3.unknown),'actual incidental sign mutation bounded status')
   data=s.to_smt2().encode();nm=f'mutant-{len(mutants)}';(out/(nm+'.smt2')).write_bytes(data);record={'name':nm,'label':key,'mutant_hex':alt.hex(),'proof_sha256':sha(data),'result':str(status),'not_executed':True}
   if status==z3.sat:record['counterexample']=[s.model().eval(v,model_completion=True).as_long() for v in vs]
   if status==z3.unknown:record['reason_unknown']=s.reason_unknown();record['not_a_proof']=True
   mutants.append(record);break
 req(sum(x['result']=='sat' and x['label'].startswith('signedness_') for x in mutants)==8,'eight explicitly constructed sign-boundary semantic counterexamples; all incidental outcomes preserved')
 for label in ('true_inverse_u-budget9','true_inverse_s-budget9'):
  code=bytes.fromhex(objects[label]['actual_native_code_hex'])
  for name,bad in [('truncated_ret',code[:-1]),('unreviewed_opcode',bytes([0xcc])+code[1:])]:
   try:decode_part(bad,dict(zip((7,6,2,1),vs)),True)
   except (AssertionError,KeyError,IndexError):mutants.append({'name':name+'-'+label,'mutant_hex':bad.hex(),'actual_decoder_refusal':True,'not_executed':True})
   else:raise ValueError('malformed machine accepted')
 for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);req(os.pread(fd,len(raw)+1,0)==raw,'all sealed actual planner and target bytes re-read')
 abi=wire(abirows);(out/'abi.json.gz').write_bytes(gzip.compress(abi,mtime=0,compresslevel=9))
 report={'status':'ACTUAL_NATIVE_HIA_4_8_CONDITIONAL_PRESSURE_STREAM_X64','native_source_sha256':sha(native),'native_core_sha256':p.sha256,'native_object_sha256':h(o),'native_linked_sha256':h(so),'decoder_sha256':h(H/'decoder.py'),'oracle_sha256':h(H/'oracle.py'),'observer_sha256':h(old/'observer.so'),'prior_1786_report_sha256':h(prior1786/'report.json'),'actual_prior_1786_machine_replay':prior_checks,'actual_sources':sources,'actual_native_queries':calls,'actual_strategy_counts':strategy_counts,'actual_compare_before_overwrite_alias_controls':cmp_alias,'per_step_live_check_counts':step_checks,'actual_machine_objects':len(objects),'actual_direct_unsat':len(objects),'actual_profile_objects':objects,'actual_pressure_refusals':refusals,'actual_abi_calls':sum(len(x) for x in abirows.values()),'abi_raw_sha256':sha(abi),'abi_gzip_sha256':h(out/'abi.json.gz'),'malformed_profile_controls':invalid,'explicit_malformed_controls':explicit,'mutants_not_executed':mutants,'incidental_mutation_unknown_is_unproved_and_never_executed':True,'host_verified_ordinary_fixture_descriptor_fields':True,'native_row20_pack_and_machine_plan':True,'no_host_machine_operation_selection':True,'no_automatic_fallback':True,'ordinary_validation_required':True,'native_B3':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(report));print('actual sources',len(sources),'accepted',len(objects),'pressure',len(refusals),'native queries',sum(calls.values()),'direct UNSAT',len(objects),'ABI',report['actual_abi_calls'],'strategy',strategy_counts,'report',h(out/'report.json'))
if __name__=='__main__':main()
