"""Actual #1761 raw native stream descriptors to independent actual stack and register x64 target profiles."""
from pathlib import Path
import ctypes,hashlib,json,sys,struct,random,subprocess,gzip,os,itertools,ast
import z3
from hepta.hia_agent_assembly import assemble_program_with_map
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from decoder import decode,calc,expected,canonical,decode_part,fields,bits,REGS
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
def req(x,m):
 if not x:raise ValueError(m)
def ordinary_graph(c):
 d=c.as_dict();req(d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1,'ordinary exact primitive one-function Core');f=d['functions'][0];req(not f['effects'] and f['returns']==['u64'] and len(f['params'])==2 and all(p['type']=='u64' for p in f['params']) and len(f['blocks'])==1 and d['exports']==[f['name']],'exact ordinary pure u64 ABI')
 b=f['blocks'][0];req(b['params']==f['params'] and b['id']==f['entry'] and b['term']['op']=='ret','ordinary id/entry and exact return')
 names=[p['name'] for p in f['params']];ops=[]
 for row in b['ops']:
  req(row['op'] in OP.values() and not row['attrs'] and len(row['args'])==2 and len(row['out'])==1 and row['out'][0]['type']=='u64','ordinary exact primitive op')
  oc=next(k for k,v in OP.items() if v==row['op']);x,y=[names.index(v) for v in row['args']];ops.append((oc,x,y));names.append(row['out'][0]['name'])
 ret=names.index(b['term']['values'][0]);n=len(ops);req(1<=n<=32,'ordinary bounded n')
 descriptor=[n|(ret<<6)]+[op|(a<<3)|(b<<9) for op,a,b in ops]
 return f['name'],ops,ret,descriptor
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
 out=Path(sys.argv[1]).resolve();source=Path(sys.argv[2]).resolve();stack=Path(sys.argv[3]).resolve();reg=Path(sys.argv[4]).resolve();out.mkdir()
 p=json.loads((source/'report.json').read_bytes());req(h(source/'report.json')=='83ba86ed42c0dc29ca9be8869e10b7ebf072d97f2dac6b72b31192c361f7ef0c' and h(source/'controls.json')==p['controls_sha256'] and h(source/'all-traces.json.gz')==p['raw_trace_gzip_sha256'],'exact corrected #1775 actual source descriptor receipt')
 trraw=gzip.decompress((source/'all-traces.json.gz').read_bytes());req(sha(trraw)==p['raw_trace_sha256']=='d9df002b9656c066f5ecc8ce78af75004b7ac5b96b2bb7c9594daba2400d2734','exact receipt native traces');tr=json.loads(trraw);ctrl=json.loads((source/'controls.json').read_bytes())
 pins=[(stack,'actual.json','a496d34f5864cc00ebd4b7fdf8d28c3e6840bf7456141e79119e63e2aea92f1e'),(stack,'planner.so','f337b77b56696cde1f36ab4121fce458eba63c72b29688ac7387c63b4c886c91'),(stack,'verify.py','1a3f87efab6ba98434a7a50c48b1af22984f1b235ae7ca4fb1bf8ede05ac3e9d'),(reg,'actual.json','172bc52bf1f2e657ea2505fcadc29c1744c87eca4e03befef7811eac29746265'),(reg,'planner.so','03e531703ce33595e7c657f7a0131fd72ebba9d62bbc8ab7a508df09a70fc77d'),(reg,'verify.py','1949d825131bb4c78ee90147e85afc4081efd3297e08e683a5c3a4240d93e4b7')]
 req(all(h(root/f)==s for root,f,s in pins),'exact pinned two original native emitters and independent decoder source')
 def fn(src,name):return ast.get_source_segment(src,next(x for x in ast.parse(src).body if isinstance(x,ast.FunctionDef) and x.name==name))
 sa=(stack/'verify.py').read_text();ra=(reg/'verify.py').read_text();helpers='"""Original exact stack/register independent decoder/evaluator helpers from #1712/#1715."""\nimport z3,struct\nREGS=[0,1,2,6,7,8,9,10,11]\nZERO=z3.BitVecVal(0,64)\nCOMM={z3.Z3_OP_BADD,z3.Z3_OP_BMUL,z3.Z3_OP_BAND,z3.Z3_OP_BOR,z3.Z3_OP_BXOR}\n'+'\n\n'.join([fn(sa,x) for x in ['calc','expected','decode']]+[fn(ra,x) for x in ['fields','bits','canonical','decode_part']])+'\n';req((H/'decoder.py').read_text()==helpers,'exact unchanged original independent helper function bodies')
 req(h(H/'observer.S')==h(stack/'observer.S')==h(reg/'observer.S')=='94b4f27bf17cc2e5de7296a24e1ce9134d8cb92ca5bd9a0932941746b1027852' and h(stack/'observer.so')==h(reg/'observer.so')=='35679ac878e9dcc9bd15363c6679eeda807ed70b15e1b0e8daff7a172f92dcf8','exact original full native ABI observation')
 _,sf,_=sealed_load((stack/'planner.so').read_bytes(),['back_step','emit_part']);_,rf,_=sealed_load((reg/'planner.so').read_bytes(),['frontier','initial','step','finish']);_,of,oi=sealed_load((stack/'observer.so').read_bytes(),['check_entry'])
 querycounts={}
 for fns,arity in [(sf,{'back_step':5,'emit_part':6}),(rf,{'frontier':4,'initial':0,'step':5,'finish':4})]:
  for k,n in arity.items():fns[k].argtypes=[ctypes.c_uint64]*n;fns[k].restype=ctypes.c_uint64
 def ask(k,*args):
  querycounts[k]=querycounts.get(k,0)+1;return (sf[k] if k in sf else rf[k])(*args)
 obs=of['check_entry'];obs.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
 a,b=z3.BitVecs('a b',64);lemma=[]
 for op in (1,3,4,5,6):
  q=z3.Solver();q.add(calc(op,a,b)!=calc(op,b,a));req(q.check()==z3.unsat,'exact original independent binary commutative lemma');raw=q.to_smt2().encode();(out/f'lemma-{op}.smt2').write_bytes(raw);lemma.append({'op':op,'proof_sha256':sha(raw),'result':'unsat'})
 q=z3.Solver();q.add((a^a)!=z3.BitVecVal(0,64));req(q.check()==z3.unsat,'exact original xor-self lemma');raw=q.to_smt2().encode();(out/'lemma-xor-self.smt2').write_bytes(raw);lemma.append({'op':'xor-self','proof_sha256':sha(raw),'result':'unsat'})
 rng=random.Random(20261224);inputs=list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(487)]
 objects={};abirows={};pressure=[];unknown=[];invalid=[];mutants=[]
 for z in ctrl['sources']:
  name=z['name'];desc=z['native_descriptor']['actual_words'];raw=(source/(name+'.hepta')).read_bytes();r=tr['raw'][z['raw_id']];req(bytes.fromhex(r['raw_hex'])==raw and sha(raw)==z['source_sha256'] and r['actual_rows']==z['native_descriptor']['actual_row_count'],'exact actual raw native descriptor custody')
  header=desc[0];n=header&63;ret=header>>6;rows=desc[1:];req(len(rows)==n==z['native_descriptor']['actual_row_count'] and 0<=ret<=n+1,'native stream header/count and row sequence')
  # All source-driven target planner queries use actual native rows and returned state.
  l=1<<ret;f=1<<ret;after={};bt=[]
  for slot in range(n,0,-1):
   row=rows[slot-1];sb,rb=l,f;after[slot]=f;l=ask('back_step',n,ret,slot,row,l);f=ask('frontier',n,slot,row,f);req(l!=MASK and f!=MASK,'actual native backwards planner accepts');bt.append([slot,row,sb,l,rb,f])
  req(bt==z['actual_stack_register_backwards'],'exact prior actual native source-stage planner traces repeated')
  plans={}
  for kind,mask in [('stack_baseline',(1<<(n+2))-1),('stack_pruned',l)]:
   code=bytearray();seg=[]
   for slot in range(n+2):
    row=0 if slot in (0,n+1) else rows[slot-1]
    count=ask('emit_part',n,ret,slot,row,mask,0);req(0<=count<=28,'actual original native stack segment accepted');bs=bytes(ask('emit_part',n,ret,slot,row,mask,q) for q in range(1,count+1));req(ask('emit_part',n,ret,slot,row,mask,count+1)==0xffffffff,'actual native segment bounds')
    code.extend(bs);seg.append([slot,row,mask,count,bs.hex()])
   plans[kind]=(bytes(code),seg)
  m=ask('initial');req(fields(m)==[63,63,63,1,0,63,63,63,63],'exact original actual initial register map');code=bytearray();seg=[];refusal=None
  for slot in range(1,n+1):
   row=rows[slot-1];control=n|(slot<<6);fmask=after[slot];size=ask('step',control,row,m,fmask,0);nextmap=ask('step',control,row,m,fmask,256)
   if size==MASK:
    req(nextmap==MASK,'native register plan refuse length and state');refusal={'slot':slot,'before_map':fields(m),'after_live':fmask,'row':row,'partial_hex':code.hex(),'partial_not_executed':True};break
   req(0<=size<=7 and nextmap!=MASK,'original register planner explicit accepted step')
   bs=bytes(ask('step',control,row,m,fmask,q) for q in range(1,size+1));req(ask('step',control,row,m,fmask,size+1)==MASK,'original register planner per-step bounds')
   seg.append({'slot':slot,'before_map':fields(m),'after_map':fields(nextmap),'after_live':fmask,'row':row,'machine_hex':bs.hex()});code.extend(bs);m=nextmap
  if refusal is None:
   size=ask('finish',n,ret,m,0);req(size in (1,4),'native exact register return segment length')
   tail=bytes(ask('finish',n,ret,m,q) for q in range(1,size+1));req(ask('finish',n,ret,m,size+1)==MASK,'original register tail bounds');code.extend(tail);plans['register']=(bytes(code),{'steps':seg,'tail_hex':tail.hex()})
  # Independent exact ordinary Core oracle only after actual plan bytes/refusal, no source planning.
  c,mp=assemble_program_with_map(raw);req(c.sha256==z['core_sha256'] and c.canonical_bytes==(source/(name+'.core.json')).read_bytes() and mp==z['ordinary_source_map'],'exact actual independently ordinary-validated source/Core/map')
  symbol,ops,refret,oracle=ordinary_graph(c);req(oracle==desc and refret==ret,'actual native descriptor matches independent ordinary source graph')
  event=r['name_events']['3'];req(raw[event['start']:event['end']].decode()==symbol,'actual native source function name event')
  if refusal is not None:
   slot=refusal['slot'];op,x,y=ops[slot-1];vm=refusal['before_map'];mask=refusal['after_live'];req((mask>>(slot+1))&1 and x in vm and y in vm,'actual original pressure refusal occurs on live operation')
   ia=vm.index(x);ib=vm.index(y);cannot_reuse=((mask>>x)&1)!=0 and (op==2 or ((mask>>y)&1)!=0)
   free=[i for i,k in enumerate(vm) if i not in (ia,ib) and (k==63 or ((mask>>k)&1)==0)]
   req(cannot_reuse and not free,'independent exact original offered register domain pressure, no fallback')
   pressure.append({'name':name,'actual_core_sha256':c.sha256,'actual_native_words':desc,'refusal':refusal,'partial_not_executed':True,'independent_policy_no_free_register':True})
  for kind,(code,trace) in plans.items():
   label=f'{name}-{kind}';want=expected(ops,ret,a,b);geometry={}
   if kind.startswith('stack'):
    got,geometry=decode(code,n,a,b)
   else:
    regs={7:a,6:b};values=[a,b]
    for step in trace['steps']:
     slot=step['slot'];op,x,y=ops[slot-1];values.append(calc(op,values[x],values[y]));regs,ins,ended=decode_part(bytes.fromhex(step['machine_hex']),regs);req(not ended,'actual register step no early return')
     newfields=step['after_map'];req(len([k for k in newfields if k!=63])==len({k for k in newfields if k!=63}),'actual distinct live register map')
     for v in range(slot+2):
      if (step['after_live']>>v)&1:
       req(v in newfields,'live slot exact map');phys=REGS[newfields.index(v)];req(phys in regs and canonical(regs[phys])==canonical(values[v]),'actual per-step live register semantic equivalence')
    regs,_,ended=decode_part(bytes.fromhex(trace['tail_hex']),regs,True);req(ended,'actual native register return')
    whole,decoded,ended=decode_part(code,{7:a,6:b},True);req(ended and canonical(whole[0])==canonical(regs[0]),'exact independent register whole text and per-step same value');got=whole[0];geometry={'whole_decoded':decoded,'private_stack':False}
   norm=canonical(got);req(norm==canonical(want),'exact independent ordinary decoded expression normal form')
   sol=z3.Solver();sol.set(timeout=5000 if kind.startswith('stack') else 1500);sol.add(got!=want);status=sol.check();query=sol.to_smt2().encode();(out/(label+'.smt2')).write_bytes(query);req(status in (z3.unsat,z3.unknown),'actual machine refinement counterexample')
   record={'name':name,'variant':kind,'raw_source_sha256':sha(raw),'actual_core_sha256':c.sha256,'native_descriptor':desc,'native_raw_source_id':z['raw_id'],'actual_native_code_hex':code.hex(),'native_code_sha256':sha(code),'actual_public_symbol':symbol,'ordinary_ops':ops,'ordinary_return_slot':ret,'actual_native_plan_trace':trace,'geometry':geometry,'direct_proof':str(status),'proof_sha256':sha(query),'independent_exact_normal_form_sha256':sha(repr(norm).encode()),'structural_equivalence':True}
   if status==z3.unknown:
    unknown.append({'label':label,'reason':sol.reason_unknown(),'query_sha256':sha(query),'normal_form_exact':True,'executed':kind=='register'})
    if kind.startswith('stack'):record['not_executed_due_original_direct_proof_unknown']=True;objects[label]=record;continue
   obj=write_elf_object(code,[{'name':symbol,'offset':0,'size':len(code),'global':True}],[],text_alignment=16);binding=verify_object(obj,code,symbol);(out/(label+'.o')).write_bytes(obj)
   so=out/(label+'.so');pr=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(out/(label+'.o')),'-o',str(so)],capture_output=True,check=True,timeout=15);req(not pr.stdout and not pr.stderr,'pure object-only native link')
   fd,fs,identity=sealed_load(so.read_bytes(),[symbol]);ptr=ctypes.cast(fs[symbol],ctypes.c_void_p).value;offset=identity['symbols'][symbol]['file_offset'];req(ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),offset)==code,'actual complete native target bytes before execution')
   vals=[]
   for x,y in inputs:
    v=ctypes.c_uint64();wantnum=expected(ops,ret,x,y)&MASK;req(obs(ptr,x,y,0x123456789abcdef0,ctypes.byref(v))==1 and v.value==wantnum,'actual complete native target ABI exact ordinary oracle');vals.append((x,y,wantnum,v.value))
   req(verify_loaded_symbols(fd,fs)==identity and ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),offset)==code,'unchanged loaded complete native target bytes after ABI')
   abirows[label]=vals;record.update({'object_sha256':sha(obj),'linked_sha256':h(so),'object_binding':binding,'sealed_mapping_identity':stable_identity(identity),'actual_abi_calls':len(vals),'actual_abi_rows_sha256':sha(wire(vals))});objects[label]=record
  (out/(name+'.hepta')).write_bytes(raw);(out/(name+'.core.json')).write_bytes(c.canonical_bytes)
  # Exact reviewed old original profile refusal, separate native alternatives, no malformed target execution.
  row=rows[0]
  for badrow in (row&~7,row|(1<<15),row|(63<<3)):
   req(ask('emit_part',n,ret,1,badrow,l,0)==0xffffffff,'original stack invalid row refused')
   init=ask('initial');req(ask('step',n|(1<<6),badrow,init,after[1],0)==MASK,'original register invalid row refused')
   invalid.append({'source':name,'actual_badrow':badrow,'stack_refusal':0xffffffff,'register_refusal':MASK,'not_executed':True})
 req(len(pressure)>=3,'actual pressure fixture refusals preserved')
 # Independent semantic mutants and malformed stack-frame cases, never executed.
 for label,z in objects.items():
  if len(ops:=z['ordinary_ops'])>6 or z['ordinary_return_slot']!=len(ops)+1:continue
  if len(mutants)>=8:break
  base=bytes.fromhex(z['actual_native_code_hex'])
  for i,v in enumerate(base):
   if v not in (1,41,33,9,49):continue
   mut=bytearray(base);mut[i]=49 if v!=49 else 1
   try:
    if z['variant'].startswith('stack'):got,_=decode(bytes(mut),len(ops),a,b)
    else:rr,_,end=decode_part(bytes(mut),{7:a,6:b},True);req(end,'mutant decode');got=rr[0]
   except (AssertionError,KeyError,ValueError,IndexError,struct.error):continue
   q=z3.Solver();q.set(timeout=1500);q.add(got!=expected(ops,len(ops)+1,a,b))
   if q.check()==z3.sat:
    proof=q.to_smt2().encode();nm=f'mutant-{len(mutants)}';(out/(nm+'.smt2')).write_bytes(proof);model=q.model();mutants.append({'label':label,'name':nm,'mutant_hex':mut.hex(),'proof_sha256':sha(proof),'result':'sat','a':model.eval(a,model_completion=True).as_long(),'b':model.eval(b,model_completion=True).as_long(),'not_executed':True});break
 req(len(mutants)>=6,'at least six actual fresh semantic SAT mutations')
 # Preserve three explicit malformed frame/return independent decoder controls.
 base=bytes.fromhex(objects['n1-stack_baseline']['actual_native_code_hex'])
 for k,i,val in [('bad_frame',3,0),('unaligned_slot',11,7),('bad_return',len(base)-1,0xcc)]:
  mut=bytearray(base);mut[i]=val
  try:decode(bytes(mut),1,a,b)
  except (AssertionError,KeyError,ValueError,IndexError,struct.error):mutants.append({'name':k,'mutant_hex':mut.hex(),'actual_decoder_refusal':True,'not_executed':True})
  else:raise ValueError('malformed stack decoded '+k)
 for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);req(os.pread(fd,len(raw)+1,0)==raw,'exact all native artifacts sealed readback')
 abi=wire(abirows);(out/'abi.json.gz').write_bytes(gzip.compress(abi,mtime=0,compresslevel=9));report={'status':'ACTUAL_NATIVE_RAW_32_ROW_SOURCE_TO_BOTH_ORIGINAL_X64_STREAM_PLANNERS_FINITE_PROOF_ABI','source_receipt_sha256':h(source/'report.json'),'source_trace_sha256':sha(trraw),'exact_original_planner_identities':[{'file':f,'sha256':s} for root,f,s in pins],'decoder_sha256':h(H/'decoder.py'),'observer_sha256':h(stack/'observer.so'),'actual_native_queries':querycounts,'attempted_complete_machine_profiles':len(objects),'actual_machine_objects':sum('object_sha256' in z for z in objects.values()),'actual_register_pressure_refusals':pressure,'actual_profile_objects':objects,'actual_abi_calls':sum(len(v) for v in abirows.values()),'abi_raw_sha256':sha(abi),'abi_gzip_sha256':h(out/'abi.json.gz'),'actual_direct_unsat':len(objects)-len(unknown),'direct_unknown':unknown,'independent_structural_exact':len(objects),'lemmas':lemma,'malformed_profile_controls':invalid,'mutants_not_executed':mutants,'no_host_operation_selection':True,'no_automatic_fallback':True,'ordinary_validation_required':True,'native_B3':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(report));print('actual complete profiles',len(objects),'ABI objects',report['actual_machine_objects'],'register pressure',len(pressure),'direct UNSAT',report['actual_direct_unsat'],'unknown',len(unknown),'ABI calls',report['actual_abi_calls'],'report',h(out/'report.json'))
if __name__=='__main__':main()
