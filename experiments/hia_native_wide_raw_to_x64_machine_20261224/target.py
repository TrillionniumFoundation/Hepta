"""Actual #1744 native raw descriptors to unchanged #1705 native wide x64 emission, exact Core proof and ABI."""
from pathlib import Path
import ctypes,hashlib,json,sys,struct,random,subprocess,gzip,os,itertools
import z3
from hepta.hia_agent_assembly import assemble_program_with_map
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from decoder import decode,calc,expected,canonical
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
 ret=names.index(b['term']['values'][0]);n=len(ops);req(1<=n<=8,'ordinary bounded n')
 descriptor=[n|(ret<<4)|sum((op|(a<<3)|(b<<7))<<(8+11*i) for i,(op,a,b) in enumerate(ops[:5])),sum((op|(a<<3)|(b<<7))<<(11*i) for i,(op,a,b) in enumerate(ops[5:]))]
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
 out=Path(sys.argv[1]).resolve();source=Path(sys.argv[2]).resolve();profile=Path(sys.argv[3]).resolve();out.mkdir()
 p=json.loads((source/'report.json').read_bytes());req(h(source/'report.json')=='b55e3d9b0bbcca818203bdddb4a4b85c97cd80bf13751b7f1baf65d941624f48' and h(source/'controls.json')==p['controls_sha256'] and h(source/'all-traces.json.gz')==p['raw_trace_gzip_sha256'],'exact #1744 actual source descriptor receipt')
 trraw=gzip.decompress((source/'all-traces.json.gz').read_bytes());req(sha(trraw)==p['raw_trace_sha256']=='fc30b0afbcbe21f3dd3afe6045f3dc3a907f0dbc9a0e8e073f483d02019e1f28','exact actual raw trace');tr=json.loads(trraw);ctrl=json.loads((source/'controls.json').read_bytes())
 req(h(profile/'actual.json')=='dbfa7234d28885f2966170927d6aa9cca8b8913e28e8b026a361ab98d4ac9ba7' and h(profile/'planner.so')=='115158aee6e7756bedc870a19f98034808d83bea585b04b75326a8008cd5096d' and h(profile/'verify.py')=='17d9b4dab9e3bcd7291c33e163528a9556ba8adc07ee9a835c9d5909ff6c4faa','exact original #1705 native planner and independent decoder source')
 req(h(H/'observer.S')==h(profile/'observer.S')=='94b4f27bf17cc2e5de7296a24e1ce9134d8cb92ca5bd9a0932941746b1027852' and h(profile/'observer.so')=='35679ac878e9dcc9bd15363c6679eeda807ed70b15e1b0e8daff7a172f92dcf8','exact original full native ABI observer')
 old=profile.joinpath('verify.py').read_text();helpers='"""Exact independent #1705 decoder/evaluator/canonical helpers."""\nimport z3\n'+old[old.index('def calc('):old.index('rng=random.Random(202612241834)')]+old[old.index('COMM='):old.index('lemma=[]')]+old[old.index('def canonical('):old.index('direct_unknown=[]')];req((H/'decoder.py').read_text()==helpers,'exact unchanged root #1705 independent decoder/evaluator/normal-form source')
 pfd,pfs,pid=sealed_load((profile/'planner.so').read_bytes(),['plan_byte']);plan=pfs['plan_byte'];plan.argtypes=[ctypes.c_uint64]*3;plan.restype=ctypes.c_uint64;calls=0
 def ask(d,i):
  nonlocal calls;calls+=1;return plan(d[0],d[1],i)
 ofd,ofs,oid=sealed_load((profile/'observer.so').read_bytes(),['check_entry']);obs=ofs['check_entry'];obs.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
 a,b=z3.BitVecs('a b',64);lemma=[]
 for op in (1,3,4,5,6):
  q=z3.Solver();q.add(calc(op,a,b)!=calc(op,b,a));req(q.check()==z3.unsat,'exact binary commutative independent lemma');data=q.to_smt2().encode();(out/f'lemma-{op}.smt2').write_bytes(data);lemma.append({'op':op,'proof_sha256':sha(data),'result':'unsat'})
 q=z3.Solver();q.add((a^a)!=z3.BitVecVal(0,64));req(q.check()==z3.unsat,'exact xor-self independent lemma');data=q.to_smt2().encode();(out/'lemma-xor-self.smt2').write_bytes(data);lemma.append({'op':'xor-self','proof_sha256':sha(data),'result':'unsat'})
 rng=random.Random(20261224);inputs=list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(487)];req(len(inputs)==512,'actual fixed full ABI corpus')
 rows={};abirows={};unknown=[];mutants=[];invalid=[]
 for z in ctrl['sources']:
  name=z['name'];desc=z['native_descriptor']['actual_words'];raw=(source/(name+'.hepta')).read_bytes();r=tr['raw'][z['raw_id']];req(bytes.fromhex(r['raw_hex'])==raw and sha(raw)==z['source_sha256'] and r['actual_rows']==z['native_descriptor']['actual_row_count'],'exact actual source native descriptor custody')
  n=ask(desc,0);req(n==z['original_profile_metadata_only'] and 1<=n<=60,'actual original planner metadata');code=bytes(ask(desc,i) for i in range(1,n+1));req(ask(desc,n+1)==0xffffffff,'exact native bytes and end refusal')
  # Independent exact ordinary Core proof AFTER native target code exists. Actual raw Core names kept.
  c,mp=assemble_program_with_map(raw);req(c.sha256==z['core_sha256'] and c.canonical_bytes==(source/(name+'.core.json')).read_bytes() and mp==z['ordinary_source_map'],'exact actual raw ordinary Core and source map');symbol,ops,ret,oracle=ordinary_graph(c);req(oracle==desc,'independent ordinary graph matches actual native descriptor, no host serializer input')
  actual_name=r['name_events']['3'];req(raw[actual_name['start']:actual_name['end']].decode()==symbol,'actual public identifier from native raw event')
  obj=write_elf_object(code,[{'name':symbol,'offset':0,'size':len(code),'global':True}],[],text_alignment=16);binding=verify_object(obj,code,symbol);(out/(name+'.o')).write_bytes(obj);(out/(name+'.hepta')).write_bytes(raw);(out/(name+'.core.json')).write_bytes(c.canonical_bytes)
  got,decoded=decode(code,a,b);want=expected(ops,ret,a,b);ng=canonical(got);nw=canonical(want);req(ng==nw,'exact independent structural width/operator normal form')
  sol=z3.Solver();sol.set(timeout=1500);sol.add(got!=want);status=sol.check();query=sol.to_smt2().encode();(out/(name+'.smt2')).write_bytes(query);req(status in (z3.unsat,z3.unknown),'direct machine refinement counterexample')
  if status==z3.unknown:unknown.append({'name':name,'reason':sol.reason_unknown(),'query_sha256':sha(query),'exact_independent_structural_equivalence':True})
  # Native instruction decoder proves no stack/calls/general memory; exact independent binary commutative/xor-self structural equality before any execution.
  so=out/(name+'.so');proc=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(out/(name+'.o')),'-o',str(so)],capture_output=True,check=True,timeout=15);req(not proc.stdout and not proc.stderr,'actual pure ELF-only link')
  fd,fs,identity=sealed_load(so.read_bytes(),[symbol]);fun=fs[symbol];ptr=ctypes.cast(fun,ctypes.c_void_p).value;offset=identity['symbols'][symbol]['file_offset'];req(ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),offset)==code,'actual complete loaded bytes exact sealed file and native code')
  vals=[]
  for x,y in inputs:
   retvalue=ctypes.c_uint64();wantnum=expected(ops,ret,x,y)&MASK;req(obs(ptr,x,y,0x123456789abcdef0,ctypes.byref(retvalue))==1 and retvalue.value==wantnum,'actual full ABI proof-accepted native target execution');vals.append((x,y,wantnum,retvalue.value))
  after=verify_loaded_symbols(fd,fs);req(after==identity and ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),offset)==code,'actual sealed identity and full loaded bytes unchanged after native execution')
  abirows[name]=vals;rows[name]={'raw_source_sha256':sha(raw),'actual_core_sha256':c.sha256,'native_descriptor':desc,'native_raw_source_id':z['raw_id'],'actual_native_code_hex':code.hex(),'native_code_sha256':sha(code),'object_sha256':sha(obj),'linked_sha256':h(so),'actual_public_symbol':symbol,'ordinary_ops':ops,'ordinary_return_slot':ret,'object_binding':binding,'decoded_instructions':decoded,'direct_proof':str(status),'proof_sha256':sha(query),'independent_exact_normal_form_sha256':sha(repr(ng).encode()),'structural_equivalence':True,'sealed_mapping_identity':stable_identity(identity),'actual_abi_calls':len(vals),'actual_abi_rows_sha256':sha(wire(vals))}
 # Fresh malformed descriptor refusal from exact actual source descriptors (metadata and first byte only).
 for name,z in list(rows.items())[:8]:
  d=z['native_descriptor'];n=len(z['ordinary_ops']);lo,hi=d
  for label,bad in [('wrong_opcode',[lo&~(7<<8),hi]),('future_arg',[(lo&~(15<<11))|(15<<11),hi]),('bad_return',[(lo&~(15<<4))|(15<<4),hi]),('unused_row',[lo|(1<<(8+11*n)),hi] if n<=5 else [lo,hi|(1<<(11*(n-5)))])]:
   req(ask(bad,0)==ask(bad,1)==0xffffffff,'actual unchanged profile refuses malformed input');invalid.append({'source':name,'case':label,'descriptor':bad,'actual_refusal':0xffffffff,'not_executed':True})
 # Fresh actual machine semantic mutation + malformed truncated/unsupported byte, not executed.
 for name,z in rows.items():
  code=bytearray.fromhex(z['actual_native_code_hex']);ops=z['ordinary_ops'];ret=z['ordinary_return_slot']
  if len(mutants)>=6:break
  for i in range(1,len(code)-1):
   if code[i] not in (1,41,33,9,49):continue
   mutant=bytearray(code);mutant[i]=1 if code[i]==49 else 49
   try:got,_=decode(bytes(mutant),a,b)
   except (AssertionError,KeyError):continue
   sol=z3.Solver();sol.set(timeout=1500);sol.add(got!=expected(ops,ret,a,b));status=sol.check()
   if status==z3.sat:
    query=sol.to_smt2().encode();label=f'mutant-{len(mutants)}';(out/(label+'.smt2')).write_bytes(query);model=sol.model();mutants.append({'name':name,'label':label,'actual_mutant_hex':mutant.hex(),'query_sha256':sha(query),'result':'sat','a':model.eval(a,model_completion=True).as_long(),'b':model.eval(b,model_completion=True).as_long(),'not_executed':True});break
 req(len(mutants)>=4,'actual fresh SAT semantic machine mutants')
 ref=bytes.fromhex(rows['n1-op6']['actual_native_code_hex'])
 for label,code in [('truncated_ret',ref[:-1]),('unreviewed_opcode',bytes([0xcc])+ref[1:])]:
  try:decode(code,a,b)
  except (AssertionError,KeyError) as e:mutants.append({'case':label,'actual_mutant_hex':code.hex(),'actual_refusal':str(e),'not_executed':True})
  else:raise ValueError('malformed machine accepted')
 for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);req(os.pread(fd,len(raw)+1,0)==raw,'actual full sealed artifact readback')
 rawabi=wire(abirows);(out/'abi.json.gz').write_bytes(gzip.compress(rawabi,mtime=0,compresslevel=9))
 report={'status':'ACTUAL_NATIVE_WIDE_RAW_V1_V2_TO_X64_COMPLETE_FINITE_PROOF_ABI','source_receipt_sha256':h(source/'report.json'),'source_raw_trace_sha256':sha(trraw),'original_wide_planner_receipt_sha256':h(profile/'actual.json'),'original_wide_planner_linked_sha256':h(profile/'planner.so'),'decoder_sha256':h(H/'decoder.py'),'observer_linked_sha256':h(profile/'observer.so'),'actual_native_queries':calls,'actual_machine_objects':len(rows),'direct_unsat':len(rows)-len(unknown),'direct_unknown':unknown,'structural_exact':len(rows),'proof_lemmas':lemma,'actual_abi_calls':sum(len(x) for x in abirows.values()),'abi_raw_sha256':sha(rawabi),'abi_gzip_sha256':h(out/'abi.json.gz'),'invalid_descriptor_controls':invalid,'mutants_not_executed':mutants,'actual_objects':rows,'ordinary_validation_required':True,'no_machine_op_selection_by_host':True,'native_B3':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(report));print('actual native objects',len(rows),'queries',calls,'direct UNSAT',len(rows)-len(unknown),'unknown',len(unknown),'ABI',report['actual_abi_calls'],'report',h(out/'report.json'))
if __name__=='__main__':main()
