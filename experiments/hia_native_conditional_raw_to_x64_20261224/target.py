"""Actual #1783 native typed conditional descriptor to original baseline/dependency x64 machine emitters."""
from pathlib import Path
import ctypes,hashlib,json,sys,struct,random,subprocess,gzip,os,itertools,ast
import z3
from hepta.hia_agent_assembly import assemble_program_with_map
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
import decoder_baseline,decoder_optimized
from oracle import ordinary_descriptor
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
 out=Path(sys.argv[1]).resolve();source=Path(sys.argv[2]).resolve();base=Path(sys.argv[3]).resolve();opt=Path(sys.argv[4]).resolve();out.mkdir()
 p=json.loads((source/'report.json').read_bytes());req(h(source/'report.json')=='03027d10b3ffa2ae87027ad75804d293155bff684802c7663daabf8ba9a02889' and h(source/'controls.json')==p['controls_sha256'] and h(source/'all-traces.json.gz')==p['raw_trace_gzip_sha256'] and h(source.parent/'qualify.py')=='85eb6f723e4872198c1fca9ad130a227fe1e113375efab440b71780f36a09952','exact #1783 source descriptor receipt and ordinary oracle')
 trraw=gzip.decompress((source/'all-traces.json.gz').read_bytes());req(sha(trraw)==p['raw_trace_sha256']=='d20499ef4bdd26f7e92752f0167f4128abaa15018f4ebd2a19a331400f0abcba','exact raw native conditional trace');tr=json.loads(trraw);ctrl=json.loads((source/'controls.json').read_bytes())
 pins=[(base,'actual.json','1d4581a455ef33737c797db7a99eff27cc3701a7540b4f07b88ec86fb66c7070'),(base,'planner.so','daf983ae88f68a31ffd742c0862ef43b5a44a8791aee68d5c1ca1e9c04263003'),(base,'verify.py','a029fd45cd59fcdc08a2aaaeb45161bcefdc90c04b87eed67034f5993169c80d'),(opt,'actual.json','6def338cb5afe61c8cb452a27b136174721b5df4c38aa6058a653505d135f9a7'),(opt,'planner.so','d2ae9232d98ad3725d8431b83cc457d41433b68471c969de5b80566f6fd5e4b0'),(opt,'verify.py','f9122c518f2a30a120331cc486419340ed4bea09e559058ca9f693699a2430bd')]
 req(all(h(d/f)==v for d,f,v in pins),'exact original two conditional native planners and independent decoder sources')
 def fn(s,n):return ast.get_source_segment(s,next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name==n))
 for label,d in [('baseline',base),('optimized',opt)]:
  s=(d/'verify.py').read_text();want='"""Exact original independent conditional machine decoder and evaluator."""\nimport z3\nMASK=(1<<64)-1\n'+'\n\n'.join(fn(s,n) for n in ('calc','expected','decode'))+'\n';req((H/f'decoder_{label}.py').read_text()==want,'exact original independent decoder source '+label)
 s=(source.parent/'qualify.py').read_text();want='"""Exact independent ordinary raw conditional Core oracle from source stage."""\nOP={1:"int.add.wrap",2:"int.sub.wrap",3:"int.mul.wrap",4:"bit.and",5:"bit.or",6:"bit.xor"}\n'+fn(s,'req')+'\n'+fn(s,'ordinary_descriptor')+'\n';req((H/'oracle.py').read_text()==want,'exact previous ordinary graph oracle function bodies')
 req(h(H/'observer.S')==h(base/'observer.S')==h(opt/'observer.S')=='5f62954ab41afb848ba3370012e822490a3b94d1461e58dc2b4859da69f22506' and h(base/'observer.so')==h(opt/'observer.so')=='3c38d8f83bfe72ab98000a9c2b27824494593585e10b04427d797a76e2be2b5b','exact original full four-u64 native ABI observer')
 planners={};counts={}
 for label,d in [('baseline',base),('optimized',opt)]:
  _,fs,_=sealed_load((d/'planner.so').read_bytes(),['plan_byte']);f=fs['plan_byte'];f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64;planners[label]=f;counts[label]=0
 def ask(label,d,q):
  counts[label]+=1;return planners[label](d,q)
 _,ofs,_=sealed_load((base/'observer.so').read_bytes(),['check_entry']);obs=ofs['check_entry'];obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
 symvars=z3.BitVecs('a b c d',64);decoders={'baseline':decoder_baseline,'optimized':decoder_optimized};rng=random.Random(20261224)
 edges=(0,1,2,1<<63,(1<<63)-1,MASK);inputs=[]
 for a,b in itertools.combinations(range(4),2):
  for x,y in itertools.product(edges,repeat=2):
   v=[1,0x123456789abcdef0,MASK-1,(1<<63)+1];v[a]=x;v[b]=y;inputs.append(tuple(v))
 inputs += [tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(512-len(inputs))];req(len(inputs)==512,'same fixed full four-u64 ABI corpus per variant')
 objects={};abirows={};invalid=[];mutants=[]
 for z in ctrl['sources']:
  name=z['name'];desc=z['native_descriptor']['actual_descriptor'];raw=(source/(name+'.hepta')).read_bytes();r=tr['raw'][z['raw_id']];req(bytes.fromhex(r['raw_hex'])==raw and sha(raw)==z['source_sha256'] and r['actual_rows']==z['native_descriptor']['actual_row_count'],'exact actual raw native typed descriptor custody')
  # Actual native target code produced only from original source stage descriptor.
  native={}
  for label in ('baseline','optimized'):
   size=ask(label,desc,0);req(size==z[label+'_metadata_only'] and 1<=size<=34,'exact original actual planner descriptor metadata')
   code=bytes(ask(label,desc,q) for q in range(1,size+1));req(ask(label,desc,size+1)==0xffffffff,'native original end refusal');native[label]=code
  # Independent ordinary source and full decoded proof use actual exact source/Core/map, not host-selected plan.
  c,mp=assemble_program_with_map(raw);req(c.sha256==z['core_sha256'] and c.canonical_bytes==(source/(name+'.core.json')).read_bytes() and mp==z['ordinary_source_map'],'exact prior actual conditional source ordinary validation and map')
  expected_desc,rows,ret=ordinary_descriptor(c);req(expected_desc==desc,'exact independently ordinary typed signed/unsigned conditional graph')
  symbol=c.as_dict()['functions'][0]['name'];ev=r['name_events']['3'];req(raw[ev['start']:ev['end']].decode()==symbol,'actual native raw function name event')
  for label,code in native.items():
   decoder=decoders[label];key=f'{name}-{label}';got,decoded=decoder.decode(code,symvars);want=decoder.expected(rows,ret,symvars)
   solver=z3.Solver();solver.set(timeout=10000);solver.add(got!=want);status=solver.check();query=solver.to_smt2().encode();(out/(key+'.smt2')).write_bytes(query);req(status==z3.unsat,'exact original direct all-input four-u64 SMT at same 10000ms '+key)
   obj=write_elf_object(code,[{'name':symbol,'offset':0,'size':len(code),'global':True}],[],text_alignment=16);binding=verify_object(obj,code,symbol);(out/(key+'.o')).write_bytes(obj)
   so=out/(key+'.so');pr=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(out/(key+'.o')),'-o',str(so)],capture_output=True,check=True,timeout=15);req(not pr.stdout and not pr.stderr,'pure object-only link')
   fd,fs,identity=sealed_load(so.read_bytes(),[symbol]);ptr=ctypes.cast(fs[symbol],ctypes.c_void_p).value;off=identity['symbols'][symbol]['file_offset'];req(ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),off)==code,'exact actual sealed linked machine text before ABI')
   vals=[]
   for v in inputs:
    outval=ctypes.c_uint64(0xa5a5a5a5a5a5a5a5);num=decoder.expected(rows,ret,v);req(obs(ptr,*v,ctypes.byref(outval))==1 and outval.value==num,'actual exact full four-u64 ABI output '+key);vals.append((*v,num,outval.value))
   req(verify_loaded_symbols(fd,fs)==identity and ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),off)==code,'exact same sealed full machine bytes after native execution')
   abirows[key]=vals;objects[key]={'name':name,'variant':label,'raw_source_sha256':sha(raw),'actual_core_sha256':c.sha256,'native_descriptor':desc,'native_raw_source_id':z['raw_id'],'actual_native_code_hex':code.hex(),'native_code_sha256':sha(code),'actual_public_symbol':symbol,'ordinary_ops':rows,'ordinary_return_slot':ret,'decoded_instructions':decoded,'direct_proof':'unsat','proof_sha256':sha(query),'object_sha256':sha(obj),'linked_sha256':h(so),'object_binding':binding,'sealed_mapping_identity':stable_identity(identity),'actual_abi_calls':len(vals),'actual_abi_rows_sha256':sha(wire(vals))}
   # Actual signed/unsigned CMOV mutation of a complete one-row compare+select.
   if len(rows)==1 and rows[0][0]>=7 and ret==4:
    mut=bytearray(code);i=code.find(b'\x0f\x42');i=i if i>=0 else code.find(b'\x0f\x4c');req(i>=0,'actual signed/unsigned CMOV present in original finite comparison')
    mut[i+1]=76 if mut[i+1]==66 else 66;mutvalue,_=decoder.decode(bytes(mut),symvars);s=z3.Solver();s.set(timeout=10000);s.add(mutvalue!=want);status=s.check();req(status in (z3.sat,z3.unsat),'mutation exact proof status')
    data=s.to_smt2().encode();nm=f'mutant-{len(mutants)}';(out/(nm+'.smt2')).write_bytes(data);record={'label':key,'name':nm,'actual_mutant_hex':mut.hex(),'result':str(status),'proof_sha256':sha(data),'not_executed':True}
    if status==z3.sat:record['counterexample']=[s.model().eval(v,model_completion=True).as_long() for v in symvars]
    mutants.append(record)
  (out/(name+'.hepta')).write_bytes(raw);(out/(name+'.core.json')).write_bytes(c.canonical_bytes)
  # Every native descriptor separately receives original bounded invalid controls at both selectors.
  n=len(rows);bad=[desc|(1<<(5+16*n)),(desc&~(15<<5))|(15<<5),(desc&~(7<<9))|(7<<9)]
  bad.append(desc|(1<<15) if rows[0][0]<=6 else (desc&~(7<<15))|(7<<15))
  for bd in bad:
   for label in ('baseline','optimized'):req(ask(label,bd,0)==ask(label,bd,1)==0xffffffff,'original exact invalid conditional descriptor refuses both selectors')
   invalid.append({'source':name,'descriptor':bd,'baseline_refusal':0xffffffff,'optimized_refusal':0xffffffff,'not_executed':True})
 req(sum(x['result']=='sat' for x in mutants)>=8,'fresh signed/unsigned actual semantic mutants distinguish sign-boundary values')
 for label in ('baseline','optimized'):
  ex=bytes.fromhex(objects['cmp8-01-'+label]['actual_native_code_hex'])
  for k,mut in [('truncated_ret',ex[:-1]),('unreviewed_opcode',bytes([0xcc])+ex[1:])]:
   try:decoders[label].decode(mut,symvars)
   except (AssertionError,KeyError,IndexError):mutants.append({'name':k+'-'+label,'actual_mutant_hex':mut.hex(),'actual_decoder_refusal':True,'not_executed':True})
   else:raise ValueError('malformed target decoded')
 for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);req(os.pread(fd,len(raw)+1,0)==raw,'exact all sealed original planners and actual targets readback')
 abi=wire(abirows);(out/'abi.json.gz').write_bytes(gzip.compress(abi,mtime=0,compresslevel=9))
 report={'status':'ACTUAL_NATIVE_RAW_CONDITIONAL_SOURCE_BOTH_ORIGINAL_X64_TARGETS_PROOF_ABI','source_receipt_sha256':h(source/'report.json'),'source_trace_sha256':sha(trraw),'exact_original_planner_identities':[{'file':f,'sha256':v} for d,f,v in pins],'decoder_sha256':{label:h(H/f'decoder_{label}.py') for label in ('baseline','optimized')},'oracle_sha256':h(H/'oracle.py'),'observer_sha256':h(base/'observer.so'),'actual_native_queries':counts,'actual_machine_objects':len(objects),'actual_direct_unsat':len(objects),'actual_profile_objects':objects,'actual_abi_calls':sum(len(v) for v in abirows.values()),'abi_raw_sha256':sha(abi),'abi_gzip_sha256':h(out/'abi.json.gz'),'malformed_profile_controls':invalid,'mutants_not_executed':mutants,'no_host_operation_selection':True,'ordinary_validation_required':True,'native_B3':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(report));print('actual native conditional objects',len(objects),'direct UNSAT',len(objects),'ABI',report['actual_abi_calls'],'actual SAT mutations',sum(x.get('result')=='sat' for x in mutants),'report',h(out/'report.json'))
if __name__=='__main__':main()
