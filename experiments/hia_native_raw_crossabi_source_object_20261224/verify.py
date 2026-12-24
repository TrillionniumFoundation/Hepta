"""Exact corrected native raw source receipts -> explicit native Linux/MS machine+object profiles."""
from pathlib import Path
import ctypes,hashlib,json,gzip,os,random,struct,subprocess,sys,itertools
import z3
CORE,D,F,T=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import _reference_write_elf_object,write_elf_object
from hepta.hia_windows_x64_scalar import _coff
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest();MASK=(1<<64)-1;root=Path.cwd();live=[];counts={}
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
def component(folder,source,obj,so,arities,core_sha):
 p=assemble_program((root/folder/source).read_bytes());assert p.sha256==core_sha and emit_program_machine(p).object_bytes==(root/folder/obj).read_bytes();f=load(root/folder/so,list(arities))
 for name,n in arities.items():f[name].argtypes=[ctypes.c_uint64]*n;f[name].restype=ctypes.c_uint64
 return f
S=component('hia-native-x64-stream-dag-prep','stream_dag.hepta','planner.o','planner.so',{'back_step':5,'emit_part':6},'8c8ab3512d38a4692d2ce9cbfd7e20f2f066c85e0fddeb910d4bbe8fadd3f4c7')
R=component('hia-native-x64-stream-register-prep','stream_register.hepta','planner.o','planner.so',{'frontier':4,'initial':0,'step':5,'finish':4},'a604297709f85608b3d5937aecdc4f1a65f48a1c05e8dc9f4c596885cb4a2fa3')
WS=component('hia-native-win64-stream-stack-prep','win64_stream_stack.hepta','planner.o','planner.so',{'back_step':5,'emit_part':6},'3cc5ad27fabd37c385825808b6c8a0f242812fc9e4908ab364b936afcaf37cc2')
WR=component('hia-native-win64-stream-register-prep','win64_stream_register.hepta','planner.o','planner.so',{'frontier':4,'initial':0,'step':5,'finish':4},'98aeabd4992fbe4108ceedbb9b388187758cf3d82a2bc181e493586e74c4ebc6')
E=component('hia-native-x64-elf-arbitrary-names-prep','named_container.hepta','container.o','container.so',{'container_byte':5,'offset_step':3,'str_step':3,'symbol_byte':6,'name_emit':3,'lex_next':3,'lex_finish':1,'rank_mask':3},'64422a21056ba41b1ff2703051fa8d64d59e075bb6a0a3a3b3f5a9edbcdd2a3c')
C=component('hia-native-win64-coff-container-prep','coff_container.hepta','container.o','container.so',{'coff_byte':3,'name_emit':3},'81070c9effa9646499aa7696c3b152959ffb313de5eba32c580275f6a36207c4')
W=component('hia-native-win64-coff-frame-unwind-prep','frame_coff.hepta','container.o','container.so',{'frame_coff_byte':4,'name_emit':3,'frame_check':4},'1f2235887b8066c0470414178db287c3300c581d9f93d43fbbce201b22b632b3')
def ask(profile,f,name,*args):key=profile+':'+name;counts[key]=counts.get(key,0)+1;return f[name](*args)
def stack(profile,f,n,ret,rows):
 mask=1<<ret
 for i in range(n,0,-1):mask=ask(profile,f,'back_step',n,ret,i,rows[i-1],mask);assert mask!=MASK
 out=bytearray()
 for i in range(n+2):
  row=0 if i in (0,n+1) else rows[i-1];size=ask(profile,f,'emit_part',n,ret,i,row,mask,0);assert size<=28;out.extend(ask(profile,f,'emit_part',n,ret,i,row,mask,j) for j in range(1,size+1))
 return bytes(out),None
def register(profile,f,n,ret,rows):
 mask=1<<ret;after={}
 for i in range(n,0,-1):after[i]=mask;mask=ask(profile,f,'frontier',n,i,rows[i-1],mask);assert mask!=MASK
 m=ask(profile,f,'initial');out=bytearray()
 for i in range(1,n+1):
  c=n|(i<<6);row=rows[i-1];size=ask(profile,f,'step',c,row,m,after[i],0);nm=ask(profile,f,'step',c,row,m,after[i],256)
  if size==MASK:assert nm==MASK;return None,{'slot':i,'actual_refusal':size,'partial_never_executed_bytes':len(out)}
  assert size<=7 and nm!=MASK;out.extend(ask(profile,f,'step',c,row,m,after[i],t) for t in range(1,size+1));m=nm
 size=ask(profile,f,'finish',n,ret,m,0);assert size in (1,4);out.extend(ask(profile,f,'finish',n,ret,m,t) for t in range(1,size+1))
 return bytes(out),None
def elf(code,name):
 raw=name.encode();n=len(raw);st=bytearray(b'\0');off=ask('elf',E,'offset_step',16384,0,len(code));assert off==len(code);assert ask('elf',E,'rank_mask',1,0,0)==1
 for i,b in enumerate(raw):st.append(ask('elf',E,'name_emit',n,i,b))
 st.append(ask('elf',E,'name_emit',n,n,256));strsize=ask('elf',E,'str_step',2065,1,n);assert strsize==len(st)
 out=bytearray();L=ask('elf',E,'container_byte',off,1,strsize,16,0)
 for pos in range(1,L+1):
  v=ask('elf',E,'container_byte',off,1,strsize,16,pos);tag=v>>32
  if tag==0:b=v
  elif tag==1:b=code[v&0xffffffff]
  elif tag==2:b=ask('elf',E,'symbol_byte',1|(strsize<<16),off,0,off,1,v&65535)
  elif tag==3:b=st[v&0xffffffff]
  else:raise AssertionError(tag)
  assert b<=255;out.append(b)
 raw=bytes(out);assert raw==_reference_write_elf_object(code,[{'name':name,'offset':0,'size':len(code),'global':True}],[]);return raw
def coff(code,name,frame=None):
 raw=name.encode();n=len(raw);f=C if frame is None else W;prof='coff_leaf' if frame is None else 'coff_frame';fn='coff_byte' if frame is None else 'frame_coff_byte'
 args=(len(code),n) if frame is None else (len(code),n,frame)
 if frame is not None:assert ask(prof,f,'frame_check',len(code),frame,int.from_bytes(code[:7],'little'),int.from_bytes(code[-8:],'little'))==1
 L=ask(prof,f,fn,*args,0);out=bytearray()
 for i in range(1,L+1):
  v=ask(prof,f,fn,*args,i);tag=v>>32
  if tag==0:b=v
  elif tag==1:b=code[v&0xffffffff]
  elif tag==2:
   j=v&0xffffffff;assert j<n;b=ask(prof,f,'name_emit',n,j,raw[j])
  else:raise AssertionError(tag)
  assert b<=255;out.append(b)
 data=bytes(out)
 if frame is None:assert data==_coff(code,name)
 else:
  # independent actual frame COFF parser for this exact pure profile.
  h=struct.unpack_from('<HHIIIHH',data,0);assert h[:3]==(0x8664,3,0) and h[4:]==(3,0,0)
  hs=[struct.unpack_from('<8sIIIIIIHHI',data,20+40*i) for i in range(3)];assert [x[0].rstrip(bytes(1)) for x in hs]==[b'.text',b'.xdata',b'.pdata']
  assert data[hs[0][4]:hs[0][4]+hs[0][3]]==code;uw=bytes([1,7,1,0,7,((frame//8-1)<<4)|2,0,0]) if frame<=128 else bytes([1,7,2,0,7,1])+struct.pack('<H',frame//8)
  assert data[hs[1][4]:hs[1][4]+8]==uw and data[hs[2][4]:hs[2][4]+12]==bytes(12)
  assert [struct.unpack_from('<IIH',data,hs[2][5]+10*i) for i in range(3)]==[(4*i,i,3) for i in range(3)]
 return data
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:v.append(calc(op,v[x],v[y]))
 return v[ret]
A,B=z3.BitVecs('a b',64);ZERO=z3.BitVecVal(0,64);COMM={z3.Z3_OP_BADD,z3.Z3_OP_BMUL,z3.Z3_OP_BAND,z3.Z3_OP_BOR,z3.Z3_OP_BXOR}
def canon(e):
 if z3.is_const(e):return ('leaf',e.sexpr())
 k=e.decl().kind();assert k in COMM|{z3.Z3_OP_BSUB} and e.num_args()==2;ch=[canon(x) for x in e.children()]
 if k in COMM:ch.sort(key=repr)
 if k==z3.Z3_OP_BXOR and ch[0]==ch[1]:return ('leaf',ZERO.sexpr())
 return (k,*ch)
def decode(code,n,win,is_stack):
 if is_stack:
  frame=((n+3)//2)*16;assert code[:3]==bytes.fromhex('4881ec') and struct.unpack_from('<I',code,3)[0]==frame;i=7;stack={}
  regs={1:A,2:B} if win else {7:A,6:B}
  while i<len(code):
   if code[i:i+3]==bytes.fromhex('4881c4'):
    assert struct.unpack_from('<I',code,i+3)[0]==frame and code[i+7:]==b'\xc3';return regs[0]
   if code[i:i+2] in (b'\x48\x8b',b'\x48\x89'):
    assert i+8<=len(code) and code[i+3]==0x24 and code[i+2]&0xc7==0x84;reg=(code[i+2]>>3)&7;off=struct.unpack_from('<I',code,i+4)[0];assert off%8==0 and off+8<=frame and off//8<n+2
    if code[i+1]==0x89:assert reg in regs and off not in stack;stack[off]=regs[reg]
    else:assert off in stack and reg in (0,1);regs[reg]=stack[off]
    i+=8;continue
   if code[i:i+4]==bytes.fromhex('480fafc1'):op=3;step=4
   else:assert code[i]==0x48 and code[i+2]==0xc8;op={1:1,41:2,33:4,9:5,49:6}[code[i+1]];step=3
   regs[0]=calc(op,regs[0],regs[1]);i+=step
  raise AssertionError('missing epilogue')
 regs={1:A,2:B} if win else {7:A,6:B};allowed={0,1,2,8,9,10,11} if win else {0,1,2,6,7,8,9,10,11};i=0
 while i<len(code):
  if code[i]==195:assert i==len(code)-1;return regs[0]
  rex=code[i];assert rex&0xf8==0x48 and rex&2==0;opcode=code[i+1];mul=opcode==15
  if mul:assert code[i+2]==175
  m=code[i+3 if mul else i+2];assert m>>6==3;a=((m>>3)&7)+(8 if rex&4 else 0);b=(m&7)+(8 if rex&1 else 0);assert a in allowed and b in allowed
  if mul:regs[a]=regs[a]*regs[b];i+=4;continue
  if opcode==49 and a==b:regs[b]=ZERO;i+=3;continue
  if opcode==137:regs[b]=regs[a]
  else:regs[b]=calc({1:1,41:2,33:4,9:5,49:6}[opcode],regs[b],regs[a])
  i+=3
 raise AssertionError('missing ret')
def pe_frame(raw,code,frame):
 off=struct.unpack_from('<I',raw,0x3c)[0];assert raw[off:off+4]==b'PE\0\0';machine,n,*rest=struct.unpack_from('<HHIIIHH',raw,off+4);assert machine==0x8664;opt=off+24;entry=struct.unpack_from('<I',raw,opt+16)[0];secs={}
 for i in range(n):
  q=struct.unpack_from('<8sIIIIIIHHI',raw,opt+rest[-2]+40*i);secs[q[0].rstrip(bytes(1)).decode()]=q
 t=secs['.text'];x=secs['.xdata'];p=secs['.pdata'];assert entry==t[2] and raw[t[4]:t[4]+len(code)]==code;assert struct.unpack_from('<III',raw,p[4])==(t[2],t[2]+len(code),x[2])
 expected=bytes([1,7,1,0,7,((frame//8-1)<<4)|2,0,0]) if frame<=128 else bytes([1,7,2,0,7,1])+struct.pack('<H',frame//8);assert raw[x[4]:x[4]+8]==expected
 return {'entry':entry,'pdata':struct.unpack_from('<III',raw,p[4]),'xdata_hex':expected.hex()}
frontend=json.loads((F/'controls.json').read_bytes());trace_raw=gzip.decompress((F/'all-traces.json.gz').read_bytes());trace=json.loads(trace_raw);target=json.loads((T/'report.json').read_bytes());assert sha(trace_raw)=='d9df002b9656c066f5ecc8ce78af75004b7ac5b96b2bb7c9594daba2400d2734';assert sha((T/'report.json').read_bytes())=='dc7ed300fac9092880577477f5f19b4b2a8b3fc164c081ccfe416a5f1cd66866'
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
rows=[];refusals=[];data=[];unknown=[];proofs=[]
for op in (1,3,4,5,6):
 s=z3.Solver();s.add(calc(op,A,B)!=calc(op,B,A));assert s.check()==z3.unsat;proofs.append(sha(s.to_smt2().encode()))
s=z3.Solver();s.add((A^A)!=ZERO);assert s.check()==z3.unsat;proofs.append(sha(s.to_smt2().encode()))
for source in frontend['sources']:
 label=source['name'];raw=(F/(label+'.hepta')).read_bytes();tr=trace['raw'][source['raw_id']];assert bytes.fromhex(tr['raw_hex'])==raw and sha(raw)==source['source_sha256']
 event=tr['name_events']['3'];symbol=raw[event['start']:event['end']].decode();name_event=tr['name_events']['2'];assert raw[name_event['start']:name_event['end']].decode()==symbol
 desc=source['native_descriptor']['actual_words'];n=desc[0]&63;ret=desc[0]>>6;opsrows=desc[1:];assert len(opsrows)==n and 1<=n<=32 and 0<=ret<=n+1
 # Native machine + native object first, then independent ordinary source oracle.
 generated=[]
 for profile,planner,win,is_stack in [('linux_stack',S,False,True),('linux_register',R,False,False),('win_stack',WS,True,True),('win_register',WR,True,False)]:
  code,reason=(stack if is_stack else register)(profile,planner,n,ret,opsrows)
  if reason:refusals.append({'source':label,'profile':profile,'actual_refusal':reason});continue
  frame=((n+3)//2)*16 if win and is_stack else None;obj=coff(code,symbol,frame) if win else elf(code,symbol)
  generated.append((profile,win,is_stack,frame,code,obj))
 checked,mp=assemble_program_with_map(raw);assert checked.sha256==source['core_sha256'] and checked.canonical_bytes==(F/(label+'.core.json')).read_bytes() and mp==source['ordinary_source_map']
 fn=checked.as_dict()['functions'][0];assert fn['name']==symbol;block=fn['blocks'][0];names=[p['name'] for p in fn['params']];ops=[]
 for row in block['ops']:
  opcode=next(k for k,v in OP.items() if v==row['op']);a,b=[names.index(y) for y in row['args']];ops.append((opcode,a,b));names.append(row['out'][0]['name'])
 assert [op|(a<<3)|(b<<9) for op,a,b in ops]==opsrows and names.index(block['term']['values'][0])==ret
 for profile,win,is_stack,frame,code,obj in generated:
  if not win:
   prof='stack_pruned' if is_stack else 'register';old=target['actual_profile_objects'][label+'-'+prof];assert old['actual_native_code_hex']==code.hex() and old['actual_core_sha256']==checked.sha256
  got=decode(code,n,win,is_stack);want=expected(ops,ret,A,B);assert canon(got)==canon(want);s=z3.Solver();s.set(timeout=1500);s.add(got!=want);status=s.check();assert status in (z3.unsat,z3.unknown)
  if status==z3.unknown:unknown.append({'source':label,'profile':profile,'proof_sha256':sha(s.to_smt2().encode()),'reason':s.reason_unknown(),'structural_equal':True})
  stem=label+'-'+profile;op=D/(stem+('.obj' if win else '.o'));op.write_bytes(obj);pe=None
  if win:
   exe=D/(stem+'.exe');subprocess.run(['ld','-mi386pep','-e',symbol,'--subsystem','console','-o',str(exe),str(op)],check=True,capture_output=True,timeout=15)
   rawpe=exe.read_bytes();pe=pe_frame(rawpe,code,frame) if frame is not None else {'static_pe_sha256':sha(rawpe)}
   pe['sha256']=sha(rawpe)
   # Independent Linux diagnostic exact COFF .text, not execution of PE.
   d=D/(stem+'-diagnostic.o');d.write_bytes(write_elf_object(code,[{'name':symbol,'offset':0,'size':len(code),'global':True}],[]));link=d
  else:link=op
  so=D/(stem+'.so');subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(link)],check=True,timeout=20);fs=load(so,[symbol]);ptr=ctypes.cast(fs[symbol],ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
  rows.append({'source':label,'profile':profile,'raw_sha256':sha(raw),'native_name_event':event,'public_symbol':symbol,'actual_core_sha256':checked.sha256,'code_sha256':sha(code),'native_object_sha256':sha(obj),'linked_diagnostic_sha256':sha(so.read_bytes()),'direct_proof':str(status),'direct_proof_sha256':sha(s.to_smt2().encode()),'actual_static_pe':pe})
  data.append((label,profile,win,ptr,code,ops,ret))
# Linux SysV and Linux Microsoft ABI actual exact direct leaf/function text.
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
sysobs=load(root/'hia-native-x64-stream-register-prep/observer.so',['check_entry'])['check_entry'];sysobs.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];sysobs.restype=ctypes.c_uint32
msobs=load(root/'hia-native-win64-stream-register-prep/observer.so',['observe_ms'])['observe_ms'];msobs.argtypes=[ctypes.POINTER(Context)];msobs.restype=None;gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16))
rng=random.Random(202612242100);calls={};digest=hashlib.sha256()
for label,profile,win,ptr,code,ops,ret in data:
 for a,b in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
  want=expected(ops,ret,a,b)&MASK
  if win:
   ctx=Context();ctx.fn=ptr.value;ctx.args[:]=[a,b]+[rng.getrandbits(64) for _ in range(6)];msobs(ctypes.byref(ctx));assert ctx.result==want and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1;actual=ctx.result
  else:
   out=ctypes.c_uint64();assert sysobs(ptr,a,b,0x123456789abcdef0,ctypes.byref(out))==1 and out.value==want;actual=out.value
  calls[profile]=calls.get(profile,0)+1;digest.update(struct.pack('<QQQ',a,b,actual))
 assert ctypes.string_at(ptr,len(code))==code
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.native-raw-crossabi-source-object.v1','exact_corrected_frontend_commit':'3d2f5ae757b59b3dc2d5cc8408801efbae0adb76','exact_corrected_target_commit':'efefeb3159921aea59979079cb3385163d07b776','exact_corrected_trace_sha256':sha(trace_raw),'exact_corrected_target_report_sha256':sha((T/'report.json').read_bytes()),'actual_raw_sources':len(frontend['sources']),'actual_native_queries':counts,'actual_complete_objects':len(rows),'actual_explicit_pressure_refusals':refusals,'actual_direct_unsat':len(rows)-len(unknown),'actual_direct_unknown':unknown,'actual_structural_equal':len(rows),'abstract_lemma_sha256':proofs,'actual_abi_calls_by_profile':calls,'actual_trace_digest':digest.hexdigest(),'actual_objects':rows,'scope':'corrected raw bounded 1–32 pure SSA source actual native descriptor receipts -> explicit unchanged native Linux/MS planners -> actual native ELF/COFF containers; independent ordinary Core only after code/object, same code ABI and static PE checks. Host relays only; no general frontend, actual Windows OS, A64 physical, default or installed production.'}
(D/'ACTUAL.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='actual_objects'},sort_keys=True))
