"""Actual raw-source-derived native spill-aware x64 bytes and independent verification."""
from pathlib import Path
import ctypes,hashlib,json,sys,struct,subprocess,gzip,os,collections,shutil
import z3
from coff_reference import reference,inspect_coff,inspect_pe
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_elf import write_elf_object
from hepta.native_mapping_identity import verify_loaded_symbols
from decoder import calc,expected
from oracle import ordinary_descriptor
from machine_decode import Machine,decode_whole,REGS
from artifact import verify_object,sealed_load,stable_identity,live
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
def req(x,m):
 if not x:raise ValueError(m)
def fields(m):return [(m>>(6*i))&63 for i in range(4)]
def bits(m):return [i for i in range(36) if m>>i&1]
def values_for(ops,vs):
 a=list(vs)
 for op,p,q,c,d in ops:a.append(calc(op,a[p],a[q]) if op<=6 else z3.If(z3.ULT(a[p],a[q]) if op==7 else a[p]<a[q],a[c],a[d]))
 return a
def main():
 out,meta,src,prior,stack,observer,coff,sysv=map(Path,sys.argv[1:9]);out=out.resolve();req(shutil.disk_usage(H).free>=int(3.5*1024**3)+16*1024**2,'original disk floor');out.mkdir()
 old=json.loads((meta/'report.json').read_bytes());p=json.loads((prior/'REPORT.json').read_bytes());raw_report=json.loads((src/'report.json').read_bytes());st=json.loads((stack/'REPORT.json').read_bytes())
 req(h(meta/'report.json')=='a43a5126ca1ca0a2209f325736571930bf957411b3a5bf4faf3197ca2a3c0406' and h(meta/'planner.so')==old['native_linked_sha256'] and h(meta/'planner.o')==old['native_object_sha256'] and h(meta.parent/'spill.hepta')==old['native_source_sha256'],'exact #MS metadata actual native spill metadata/planner')
 req(h(src/'report.json')==old['exact_raw_receipt_sha256'] and h(src/'controls.json')==raw_report['controls_sha256'] and h(prior/'REPORT.json')==old['exact_no_spill_receipt_sha256'] and h(stack/'REPORT.json')==old['exact_full_stack_report_sha256'],'exact original actual source/no-spill/full-stack receipts')
 sr=json.loads((sysv/'report.json').read_bytes());req(h(sysv/'report.json')=='ad19338131784dd6c53ab6cb0c64bfb5177e803bccedc8155134ea9bdbfda230','exact #1880 same-source actual SysV receipt')
 rawabi=gzip.decompress((sysv/'abi.json.gz').read_bytes());req(sha(rawabi)==sr['actual_abi_raw_sha256'],'exact prior input corpus only, fresh actual Microsoft ABI')
 oldabi=json.loads(rawabi);inputs=[tuple(v[:4]) for v in next(iter(oldabi.values()))];req(len(inputs)==512 and all([tuple(x[:4]) for x in y]==inputs for y in oldabi.values()),'same all same-source prior actual inputs')
 req(h(observer/'observer.so')=='a29427c67adfa1d64d67aed8ea0df394b3cbd42b4b9c0bac267d9d94cfb983d1' and h(H/'observer.S')=='ef86bb9a587920b86a2fab2d7c1e2c92e4a758559540978a80ee1574d1ef6067','exact earlier Microsoft ABI observer')
 req(h(coff/'frame_coff.hepta')=='50f8c1efa51f7d54e4e6ede77cdbfc3cb7031d47c9de38cbd93930179dd1100b' and h(coff/'container.o')=='b7096d929551e49b74737f071eb7fd25c47d4d4419478ddb05913ef36f6e4bd0' and h(coff/'container.so')=='cfcdaaf9fb673088fd5094acf0fd459a5a308de90e24cf0d409c9ba0a5ed2a8d' and h(H/'coff_reference.py')=='7a9cabc8f7410b4594eb9cdf8a640428974ec14fd90712ad71e69284e4b739cc','exact original native framed COFF container and independent checker')
 _,pf,_=sealed_load((meta/'planner.so').read_bytes(),['row_word','frontier','frame_size','initial','begin','step','finish']);_,of,_=sealed_load((observer/'observer.so').read_bytes(),['observe_ms'])
 _,cf,_=sealed_load((coff/'container.so').read_bytes(),['frame_coff_byte','frame_check','name_emit'])
 pf={**pf,**cf}
 counts=collections.Counter()
 for n,num in [('row_word',7),('frontier',4),('frame_size',1),('initial',2),('begin',2),('step',6),('finish',5),('frame_coff_byte',4),('frame_check',4),('name_emit',3)]:pf[n].argtypes=[ctypes.c_uint64]*num;pf[n].restype=ctypes.c_uint64
 def ask(n,*args):counts[n]+=1;return pf[n](*args)
 class Context(ctypes.Structure):
  _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
 obs=of['observe_ms'];obs.argtypes=[ctypes.POINTER(Context)];obs.restype=None
 gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16))
 req(ctypes.sizeof(Context)==352,'exact original Microsoft observer layout')
 vs=z3.BitVecs('a b c d',64);livechecks=collections.Counter()
 def same(a,b):
  if z3.eq(a,b):livechecks['identical']+=1;return
  s=z3.Solver();s.set(timeout=10000);s.add(a!=b);res=s.check();req(res==z3.unsat,'actual per-segment live/home expression proof '+str(res));livechecks['unsat']+=1
 sources=json.loads((src/'controls.json').read_bytes())['sources'];require_old={x['source'] for x in p['actual_pressure_refusals'] if not x['executed']};baseline={x['source']:x for x in st['actual_cases']}
 objects={};abi={};unproved=[];controls=[];mutants=[]
 for z in sources:
  name=z['name'];mdata=old['actual_source_scope'][name];desc=z['native_descriptor'];head=desc['actual_header'];n=head&63;ret=head>>6;rows=desc['native_rows'];req(mdata['native_rows']==rows and mdata['native_header']==head,'exact actual raw-native descriptor only')
  # Native machine outputs strictly selected from previously observed native source descriptor words.
  aft={};lv=1<<ret;back=[]
  for slot in range(n,0,-1):
   aft[slot]=lv;v=ask('frontier',n,slot,rows[slot-1],lv);req(v!=MASK,'actual native spill frontier');back.append({'slot':slot,'row':rows[slot-1],'after':lv,'before':v});lv=v
  req(back==mdata['actual_backward_trace']==z['actual_native_planner_backward'],'exact prior actual native frontier')
  frame=ask('frame_size',n);req(frame==mdata['frame']==((n+5)//2)*16 and frame>=8*(n+4) and frame<=288,'original exact fixed frame')
  mp=ask('initial',n,0);home=ask('initial',n,1);req(fields(mp)==[2,3,0,1] and home==0,'native initial register and home state')
  size=ask('begin',n,0);req(size==mdata['begin_length'],'exact native begin metadata');start=bytes(ask('begin',n,q) for q in range(1,size+1));req(ask('begin',n,size+1)==MASK,'actual native begin exact end')
  code=bytearray(start);segments=[len(start)];steps=[]
  for i,x in enumerate(mdata['actual_native_metadata'],1):
   ctrl=n|(i<<6);row=rows[i-1];after=aft[i]
   size=ask('step',ctrl,row,mp,home,after,0);nm=ask('step',ctrl,row,mp,home,after,256);nh=ask('step',ctrl,row,mp,home,after,257);strategy=ask('step',ctrl,row,mp,home,after,258);mem=ask('step',ctrl,row,mp,home,after,259)
   req((fields(mp),home,fields(nm),nh,strategy,mem,size)==(x['before_map'],x['before_homes'],x['after_map'],x['after_homes'],x['strategy'],x['stack_accesses'],x['length']),'actual unmodified native spill metadata repeated')
   b=bytes(ask('step',ctrl,row,mp,home,after,q) for q in range(1,size+1));req(ask('step',ctrl,row,mp,home,after,size+1)==MASK,'actual native exact segment boundary')
   steps.append({**x,'actual_machine_hex':b.hex()});segments.append(size);code.extend(b);mp,home=nm,nh
  k=ask('finish',n,ret,mp,home,0);hm=ask('finish',n,ret,mp,home,259);req(k==mdata['finish_length'] and hm==mdata['finish_home_read'],'exact native finish metadata')
  tail=bytes(ask('finish',n,ret,mp,home,q) for q in range(1,k+1));req(ask('finish',n,ret,mp,home,k+1)==MASK,'actual native finish end');code.extend(tail);segments.append(k);code=bytes(code)
  req(len(code)==mdata['native_text_length'],'exact actual newly emitted text length')
  # Independent ordinary source/Core after native machine output; no host instruction selection.
  raw=(src/(name+'.hepta')).read_bytes();c=assemble_program(raw);orows,ops,oret=ordinary_descriptor(c);req(orows==rows and ret==oret and c.sha256==mdata['ordinary_core_sha256'] and sha(raw)==mdata['source_sha256'],'actual raw-source/Core semantic oracle')
  vals=values_for(ops,vs);machine=Machine(vs,frame);ds,ss=machine.decode(start,'begin');req(not ss and machine.memory=={},'actual prologue no initialized homes')
  for i,v in enumerate([2,3,0,1]):same(machine.reg[REGS[i]],vals[v])
  actual_decode=list(ds);actual_access=[]
  for x in steps:
   b=bytes.fromhex(x['actual_machine_hex']);d,a=machine.decode(b,'row');x['decoded']=d;x['actual_accesses']=a
   req([z[1] for z in a if z[0]=='load']==x['loads'] and [z[1] for z in a if z[0]=='store']==([] if x['store'] is None else [x['store']]) and len(a)==x['stack_accesses'],'actual decoder exact spill/reload addresses and sequence')
   req(set(machine.memory)=={v*8 for v in bits(x['after_homes'])},'actual decoder exact defined immutable home set')
   for j,v in enumerate(x['after_map']):
    if v!=63:same(machine.reg[REGS[j]],vals[v])
   for v in bits(x['after_homes']):same(machine.memory[v*8],vals[v])
   # CMP operands may be overwritten by MOV, but exact decoder keeps flags; actual all live values rechecked.
   for v in bits(x['after']):req(v in x['after_map'] or v*8 in machine.memory,'actual live slot available')
   actual_decode.extend(d);actual_access.extend(a)
  d,a=machine.decode(tail,'finish');req(len(a)==hm and ([z[1] for z in a] if hm else [])==([ret] if hm else []) and machine.done and not machine.active,'actual bounded frame restore and return home')
  actual_decode.extend(d);actual_access.extend(a);same(machine.reg[0],vals[ret])
  x,whole,acc=decode_whole(code,segments,vs,frame);req(wire(whole)==wire(actual_decode) and wire(acc)==wire(actual_access),'actual independent whole instruction stream/stack geometry')
  sl=z3.Solver();sl.set(timeout=10000);sl.add(x!=expected(ops,ret,vs));res=sl.check();proof=sl.to_smt2().encode();(out/(name+'.smt2')).write_bytes(proof)
  if res==z3.unknown:unproved.append({'source':name,'reason':sl.reason_unknown(),'proof_sha256':sha(proof),'native_code_hex':code.hex(),'not_executed':True});continue
  req(res==z3.unsat,'actual direct all-input spill target proof '+name)
  sym=c.as_dict()['exports'][0];nm=sym.encode();req(ask('frame_check',len(code),frame,int.from_bytes(code[:7],'little'),int.from_bytes(code[-8:],'little'))==1,'actual original native frame checker')
  length=ask('frame_coff_byte',len(code),len(nm),frame,0);req(length!=MASK,'actual original native PE/COFF envelope')
  coffout=bytearray()
  for pos in range(1,length+1):
   v=ask('frame_coff_byte',len(code),len(nm),frame,pos);tag=v>>32
   if tag==0:byte=v
   elif tag==1:byte=code[v&0xffffffff]
   elif tag==2:
    j=v&0xffffffff;byte=ask('name_emit',len(nm),j,nm[j])
   else:raise ValueError('native COFF byte tag')
   req(byte<=255,'actual native COFF byte');coffout.append(byte)
  req(ask('frame_coff_byte',len(code),len(nm),frame,length+1)==MASK,'actual COFF byte bounds')
  coffraw=bytes(coffout);req(coffraw==reference(code,sym,frame),'actual native COFF exact independent reference');coff_structure=inspect_coff(coffraw,code,sym,frame)
  objpath=out/(name+'.obj');pepath=out/(name+'.exe');objpath.write_bytes(coffraw)
  pr=subprocess.run(['/usr/bin/ld','-mi386pep','--no-insert-timestamp','--entry='+sym,'--subsystem','console','-o',str(pepath),str(objpath)],capture_output=True,check=True,timeout=15);req(not pr.stdout and not pr.stderr,'actual static PE link')
  pe=pepath.read_bytes();pe_structure=inspect_pe(pe,code,frame)
  # Linux diagnostic ELF exact same native Microsoft-ABI code only; no Windows executable run.
  obj=write_elf_object(code,[{'name':sym,'offset':0,'size':len(code),'global':True}],[],text_alignment=16);binding=verify_object(obj,code,sym);(out/(name+'.o')).write_bytes(obj)
  so=out/(name+'.so');pr=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(out/(name+'.o')),'-o',str(so)],capture_output=True,check=True,timeout=15);req(not pr.stdout and not pr.stderr,'actual diagnostic ELF exact linker')
  fd,fs,identity=sealed_load(so.read_bytes(),[sym]);ptr=ctypes.cast(fs[sym],ctypes.c_void_p).value;off=identity['symbols'][sym]['file_offset'];req(ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),off)==code,'actual exact native mapped Microsoft code before diagnostic')
  valsout=[]
  for v in inputs:
   want=expected(ops,ret,v);ctx=Context();ctx.fn=ptr;aux=[(v[j]^((j+1)*0x13579bdf2468ace))&MASK for j in range(4)];ctx.args[:]=list(v)+aux;obs(ctypes.byref(ctx))
   req(ctx.result==want and ctx.sp0==ctx.sp1 and ctx.sp0%16==0 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1,'actual full Microsoft GPR/XMM/SP/shadow/FP/DF ABI '+name)
   valsout.append([*v,want,ctx.result,aux,ctx.sp0==ctx.sp1,ctx.sp0%16,list(ctx.gpr),bytes(ctx.xmm).hex(),ctx.mx0,ctx.mx1,ctx.fp0,ctx.fp1,int(bool(ctx.flags&(1<<10))),ctx.guard])
  req(verify_loaded_symbols(fd,fs)==identity and ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),off)==code,'actual same native mapped Microsoft code after ABI')
  req([x[:6] for x in valsout]==oldabi[name],'same actual same-source input/return as independent SysV previously qualified output')
  oldkeys=[x['source'] for x in p['actual_cases'] if x['source']==name]
  if oldkeys:
   priorrow=next(x for x in p['actual_cases'] if x['source']==name);req(priorrow['actual_ordinary_core']==c.sha256 and priorrow['rows']==[list(x) for x in ops] and priorrow['ret']==ret,'same previously qualified no-spill Microsoft Core semantics')
  else:req(name in require_old,'actual formerly Microsoft 7-register-refused source')
  stack_load=sum(x[0]=='load' for x in actual_access);stack_store=sum(x[0]=='store' for x in actual_access);req((stack_load,stack_store)==(mdata['native_stack_loads'],mdata['native_stack_stores']),'actual decoder stack count exactly matches native metadata')
  oldbase=baseline.get(name);abi[name]=valsout;objects[name]={'source_sha256':sha(raw),'ordinary_core_sha256':c.sha256,'native_header':head,'native_rows':rows,'ordinary_ops':ops,'ordinary_return':ret,'frame':frame,'segments':segments,'begin_hex':start.hex(),'finish_hex':tail.hex(),'actual_steps':steps,'actual_decoded':actual_decode,'actual_stack_accesses':actual_access,'actual_stack_loads':stack_load,'actual_stack_stores':stack_store,'actual_native_code_hex':code.hex(),'native_code_sha256':sha(code),'actual_public_symbol':sym,'object_sha256':sha(obj),'linked_sha256':h(so),'object_binding':binding,'sealed_mapping_identity':stable_identity(identity),'direct_proof':'unsat','proof_sha256':sha(proof),'actual_abi_calls':len(valsout),'actual_abi_rows_sha256':sha(wire(valsout)),'prior_ms_no_spill_source':oldkeys,'actual_native_coff_sha256':sha(coffraw),'actual_static_pe_sha256':sha(pe),'actual_coff_structure':coff_structure,'actual_static_pe_structure':pe_structure,'prior_ms7_refusal_preserved':name in require_old,'same_all_stack_text':len(bytes.fromhex(oldbase['actual_code_hex'])) if oldbase else None,'same_all_stack_accesses':oldbase['actual_stack_accesses'] if oldbase else None}
  (out/(name+'.hepta')).write_bytes(raw);(out/(name+'.core.json')).write_bytes(c.canonical_bytes)
 # Actual malformed profile q controls replay exact metadata.
 for x in old['malformed_controls']:
  got=ask(x['name'],*x['args']);req(got==x['actual'],'actual original malformed spill control refused');controls.append(x)
 for nn,args,want in [('frame_coff_byte',(16385,1,32,0),MASK),('frame_coff_byte',(32,129,32,0),MASK),('frame_coff_byte',(32,1,304,0),MASK),('frame_coff_byte',(32,1,33,0),MASK),('frame_check',(32,32,0,0),0),('name_emit',(0,0,65),MASK),('name_emit',(129,0,65),MASK),('name_emit',(1,0,48),MASK),('name_emit',(1,1,0),MASK)]:
  got=ask(nn,*args);req(got==want,'actual unchanged native framed COFF malformed profile control');controls.append({'name':nn,'args':args,'actual':got})
 # Source-sign sensitivity: actual mutation with known first cmov code. Never execute mutation.
 for name,z in objects.items():
  if not name.startswith('signedness_'):continue
  code=bytes.fromhex(z['actual_native_code_hex']);idx=next((i for i in range(len(code)-1) if code[i]==15 and code[i+1] in (66,76)),None);req(idx is not None,'actual sign-sensitive code')
  b=bytearray(code);b[idx+1]=76 if b[idx+1]==66 else 66
  got,_,_=decode_whole(bytes(b),z['segments'],vs,z['frame']);s=z3.Solver();s.set(timeout=10000);s.add(got!=expected(z['ordinary_ops'],z['ordinary_return'],vs));r=s.check();proof=s.to_smt2().encode();label='mutant-'+str(len(mutants));(out/(label+'.smt2')).write_bytes(proof);req(r==z3.sat,'actual sign mutation SAT concrete counterexample')
  mutants.append({'name':label,'source':name,'result':'sat','mutant_hex':b.hex(),'proof_sha256':sha(proof),'counterexample':[s.model().eval(v,model_completion=True).as_long() for v in vs],'not_executed':True})
 # Actual malformed code mutation: frame, stack write out of bounds, undefined home, duplicate home, wrong RET.
 target=next(z for z in objects.values() if z['prior_ms7_refusal_preserved'] and z['actual_stack_stores'] and z['actual_stack_loads'])
 code=bytes.fromhex(target['actual_native_code_hex']);frame=target['frame'];offs=[];pos=0
 for seg in target['segments']:
  part=code[pos:pos+seg]
  for i in range(len(part)-7):
   if part[i] in (72,76) and part[i+1] in (137,139) and part[i+2]&0xc7==0x84 and part[i+3]==36:offs.append((pos+i,part[i+1],struct.unpack_from('<I',part,i+4)[0]))
  pos+=seg
 store=next(x for x in offs if x[1]==137);ld=next(x for x in offs if x[1]==139)
 b=bytearray(code);struct.pack_into('<I',b,store[0]+4,frame);mut=[('store_frame_outside',bytes(b))]
 b=bytearray(code);struct.pack_into('<I',b,ld[0]+4,frame);mut.append(('load_frame_outside',bytes(b)))
 b=bytearray(code);struct.pack_into('<I',b,store[0]+4,store[2]+1);mut.append(('unaligned_store',bytes(b)))
 b=bytearray(code);struct.pack_into('<I',b,3,frame-16);mut.append(('smaller_frame',bytes(b)))
 b=bytearray(code);b[-1]=0x90;mut.append(('missing_ret',bytes(b)))
 # Replace first *store* with same-length load of still-undefined home.
 b=bytearray(code);b[store[0]+1]=139;mut.append(('uninitialized_home',bytes(b)))
 for label,b in mut:
  try:decode_whole(b,target['segments'],vs,frame)
  except (AssertionError,KeyError,IndexError,struct.error):mutants.append({'name':label,'source_sha256':target['source_sha256'],'actual_decoder_refusal':True,'mutant_hex':b.hex(),'not_executed':True})
  else:raise ValueError('actual malformed spill machine accepted '+label)
 req(len([x for x in mutants if x.get('result')=='sat'])==8,'complete actual sign mutation roster')
 for fd,lib,fs,raw in live:verify_loaded_symbols(fd,fs);req(os.pread(fd,len(raw)+1,0)==raw,'actual complete sealed artifact bytes after target')
 raw=wire(abi);(out/'abi.json.gz').write_bytes(gzip.compress(raw,mtime=0,compresslevel=9));common=[x for x in objects.values() if x['same_all_stack_text'] is not None]
 report={'status':'ACTUAL_NATIVE_RAW_9_32_CONDITIONAL_MS_SPILL_X64','exact_metadata_receipt_sha256':h(meta/'report.json'),'exact_native_planner_sha256':h(meta/'planner.so'),'exact_raw_source_receipt_sha256':h(src/'report.json'),'exact_prior_no_spill_receipt_sha256':h(prior/'REPORT.json'),'exact_prior_full_stack_report_sha256':h(stack/'REPORT.json'),'decoder_sha256':h(H/'machine_decode.py'),'observer_sha256':h(observer/'observer.so'),'actual_native_queries':dict(counts),'actual_objects':objects,'actual_direct_unsat':len(objects),'actual_target_unproved_not_executed':unproved,'actual_complete_abi_calls':sum(len(x) for x in abi.values()),'actual_abi_raw_sha256':sha(raw),'actual_abi_gzip_sha256':h(out/'abi.json.gz'),'actual_live_home_expr_checks':dict(livechecks),'prior_ms7_refusal_graphs_actual_pass':sum(x['prior_ms7_refusal_preserved'] for x in objects.values()),'same57_actual_source_count':len(common),'same57_actual_text_bytes':sum(len(bytes.fromhex(x['actual_native_code_hex'])) for x in common),'same57_prior_all_stack_text_bytes':sum(x['same_all_stack_text'] for x in common),'same57_actual_stack_accesses':sum(len(x['actual_stack_accesses']) for x in common),'same57_prior_all_stack_accesses':sum(x['same_all_stack_accesses'] for x in common),'actual_malformed_profile_controls':controls,'actual_mutants_not_executed':mutants,'historical_incidental_unknowns_not_retried':sr['historical_incidental_unknowns_not_retried'],'exact_prior_sysv_receipt_sha256':h(sysv/'report.json'),'exact_native_coff_container_sha256':h(coff/'container.so'),'actual_windows_execution':False,'actual_static_pe_links':len(objects),'actual_native_coff_objects':len(objects),'host_elf_container_only':True,'no_host_machine_instruction_selection':True,'no_automatic_fallback':True,'ordinary_default_changed':False,'whole_ISA_proved':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps({k:v for k,v in report.items() if k not in ('actual_objects','actual_mutants_not_executed','actual_malformed_profile_controls')},sort_keys=True))
if __name__=='__main__':main()
