"""Actual HIA Microsoft x64 true-leaf planner, COFF bytes, Linux-only MS ABI diagnostic."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import ctypes,gzip,hashlib,itertools,json,os,random,struct,subprocess,sys
from custody import source_guard,owner_guard
C,D=map(lambda x:Path(x).resolve(),sys.argv[1:3]);identity=source_guard(C)
from semantics import load,expected,flags,guard,MASK,SIGN,sha
from win_decode import structural,numeric,parse_coff
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from hepta.hia_windows_x64_scalar import _coff
from hepta.hia_machine_elf import write_elf_object
cases,prior=load(D/'input')
assert sha((D/'input/coff_container.hepta').read_bytes())=='3a28719540861ecec71feb2ad1466950fca7b1685f92b103b50c0b66a548b243'
assert sha((D/'input/observer.S').read_bytes())=='ef86bb9a587920b86a2fab2d7c1e2c92e4a758559540978a80ee1574d1ef6067'
planner_src=(D/'conditional_pressure_win64.hepta').read_bytes();planner=assemble_program(planner_src);container=assemble_program((D/'input/coff_container.hepta').read_bytes());assert container.sha256=='81070c9effa9646499aa7696c3b152959ffb313de5eba32c580275f6a36207c4';owner_guard()
live=[]
def bind(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};m=verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw,m));return fs
def build(p,stem,names):
 o=emit_program_machine(p);assert o.object_bytes==emit_program_machine(p).object_bytes
 obj=D/(stem+'.o');obj.write_bytes(o.object_bytes);so=D/(stem+'.so');subprocess.run(['cc','-shared','-Wl,-z,noexecstack,-z,relro,-z,now','-o',str(so),str(obj)],check=True,timeout=20)
 return bind(so,names)
names=['row_word','frontier','initial','step','finish','coff_byte','name_emit'];planner_fs=build(planner,'planner',names[:5]);container_fs=build(container,'container',names[5:]);fs={**planner_fs,**container_fs};assert sha((D/'container.o').read_bytes())=='67001ce2956af3088715b32f0d023556761d52dcd2b89354da6fff1fcf7d00e1'
arity=[6,4,1,5,5,3,3]
for name,k in zip(names,arity):fs[name].argtypes=[ctypes.c_uint64]*k;fs[name].restype=ctypes.c_uint64
queries=[];counts={k:0 for k in names};neg=0
def ask(name,*args):
 idx=names.index(name);assert len(args)==arity[idx];v=fs[name](*args);counts[name]+=1;queries.append((idx,*args,*([0]*(6-len(args))),v));return v
def bad(name,*args):
 global neg
 assert ask(name,*args)==MASK;neg+=1
def pack(x):return sum(v<<(4*i) for i,v in enumerate(x))
def physical(i):return (1,2,8,9,0,10,11)[i]
def fields(m):assert m>>28==0;return [(m>>(4*i))&15 for i in range(7)]
for n in (0,1,3,9,10):bad('frontier',n,1,1|(1<<8),16)
for b in (0,1,6,8,9,10,15,MASK):bad('initial',b)
for n in (0,9):bad('row_word',n,1,0,1,0,0)
for k in (0,9,15,MASK):bad('row_word',1,k,0,1,0,0)
bad('row_word',1,1,0,4,0,0);bad('row_word',1,1,0,1,1,0);bad('row_word',1,8,0,1,4,3)
init=pack([0,1,2,3,15,15,15]);assert ask('initial',7)==init
row=1|(1<<8);ctl=4|(1<<4)|(7<<8)
bad('step',ctl|(1<<12),row,init,16,0);bad('step',ctl,row,init|(1<<28),16,0)
bad('step',ctl,row,pack([0,1,2,3,0,15,15]),16,0)
bad('step',ctl,row,init,16,258);bad('step',ctl,row,init,1<<12,0);bad('step',4|(1<<4)|(9<<8),row,init,16,0)
bad('finish',4,8,7,init,0);bad('finish',4,4,7,init,0)
accept=[];refused=[];alias=[];strategies={k:0 for k in range(7)};pressure_old={x['source'] for x in prior['actual_pressure_refusals']};wordstream=bytearray();mutants=[];no_witness=[];numeric_count=0
boundary=(0,1,2,SIGN-1,SIGN,SIGN+1,MASK-1,MASK)
for a,b in itertools.product(boundary,repeat=2):assert flags(a,b)==(guard(a,b,7),guard(a,b,8))
rng=random.Random(202612241804);vectors=list(itertools.product((0,1,SIGN-1,SIGN,MASK),repeat=4))+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(128)]
for case in cases:
 n=len(case['ops']);ret=case['ret'];native=[];after={}
 for slot,(k,a,b,c,d) in enumerate(case['ops'],1):
  w=ask('row_word',slot,k,a,b,c,d);assert w==case['original_native_rows'][slot-1];native.append(w)
  bad('row_word',slot,0,a,b,c,d);bad('row_word',slot,k,slot+3,b,c,d);bad('row_word',slot,k,a,slot+3,c,d)
 for t in case['original_backward']:
  slot=t['slot'];w=native[slot-1];af=t['after'];assert ask('frontier',n,slot,w,af)==t['before'];after[slot]=af
  bad('frontier',n,slot,w|(1<<20),af);bad('frontier',n,slot,w,af|(1<<(slot+4)))
 f=list(range(4))+[15]*3;m=ask('initial',7);assert m==pack(f);code=bytearray();trace=[];pressure=None
 for slot,(k,a,b,c,d) in enumerate(case['ops'],1):
  ctl=n|(slot<<4)|(7<<8);af=after[slot];w=native[slot-1];old=fields(m);assert old==f
  ln=ask('step',ctl,w,m,af,0);nm=ask('step',ctl,w,m,af,256);strat=ask('step',ctl,w,m,af,257)
  bad('step',ctl,w|(1<<20),m,af,0);bad('step',ctl,w,m|(1<<28),af,0);bad('step',ctl|(1<<12),w,m,af,0);bad('step',ctl,w,m,af,258)
  out=slot+3;dest=None;expect_strat=0
  if not af>>out&1:
   assert ln==0 and nm==m and strat==0;emitted=b'';bad('step',ctl,w,m,af,1)
  else:
   ia=f.index(a);ib=f.index(b)
   if k<=6:
    if not af>>a&1:dest=ia;expect_strat=1
    elif k!=2 and not af>>b&1:dest=ib;expect_strat=2
    else:
     dest=next((j for j,v in enumerate(f) if j not in (ia,ib) and (v==15 or not af>>v&1)),None);expect_strat=3
   else:
    ic=f.index(c);idd=f.index(d)
    if not af>>d&1:dest=idd;expect_strat=4
    elif not af>>c&1:dest=ic;expect_strat=5
    else:
     dest=next((j for j,v in enumerate(f) if j not in (ic,idd) and (v==15 or not af>>v&1)),None);expect_strat=6
   if dest is None:
    assert ln==nm==strat==MASK;bad('step',ctl,w,m,af,1);pressure={'slot':slot,'before_map':f,'after_live':af,'partial_bytes_not_executed':len(code)};break
   assert strat==expect_strat;f=f[:];f[dest]=out;assert nm==pack(f) and 1<=ln<=10
   emitted=bytes(ask('step',ctl,w,m,af,i) for i in range(1,ln+1));bad('step',ctl,w,m,af,ln+1)
   if k>=7:
    # Actual CMP precedes MOV/CMOV and captures any reused comparison input.
    assert emitted[1]==57 and emitted[-3]==15 and emitted[-2] in (66,67,76,77)
    if dest in (ia,ib):alias.append({'name':case['name'],'slot':slot,'mode':'unsigned' if k==7 else 'signed','physical_reg':physical(dest),'strategy':strat,'actual_bytes':emitted.hex()})
  strategies[strat]+=1;trace.append([slot,af,m,nm,strat,emitted.hex()]);m=nm;code.extend(emitted)
 if pressure is not None:
  refused.append({'name':case['name'],'actual_pressure':pressure});continue
 t=ask('finish',n,ret,7,m,0);assert t in (1,4);code.extend(ask('finish',n,ret,7,m,i) for i in range(1,t+1));bad('finish',n,ret,7,m,t+1);code=bytes(code)
 decoded=structural(case,code)
 for v in vectors:assert numeric(code,v)==expected(case,v);numeric_count+=1
 # Only actual decoded instruction boundaries consider sign-mode mutants.
 pos=0
 while pos<len(code)-1:
  multi=code[pos+1]==15
  if multi and code[pos+2] in (66,67,76,77):
   b=bytearray(code);ext=b[pos+2];b[pos+2]=ext+10 if ext<70 else ext-10;witness=next((v for v in vectors if numeric(bytes(b),v)!=expected(case,v)),None)
   if witness is not None:mutants.append({'name':case['name'],'offset':pos+2,'actual':ext,'mutated':b[pos+2],'witness':witness,'expected':expected(case,witness),'mutant':numeric(bytes(b),witness),'executed':False})
   else:no_witness.append({'name':case['name'],'offset':pos+2,'actual':ext,'mutated':b[pos+2],'unproved':True})
  pos+=4 if multi else 3
 assert pos==len(code)-1
 # Original ordinary export name matches exact source; not an alias substitute.
 name=case['name'].replace('-','_');nb=name.encode();ln=ask('coff_byte',len(code),len(nb),0);obj=bytearray()
 for i in range(1,ln+1):
  q=ask('coff_byte',len(code),len(nb),i);tag=q>>32
  if tag==0:v=q
  elif tag==1:v=code[q&0xffffffff]
  elif tag==2:
   j=q&0xffffffff;assert j<len(nb);v=ask('name_emit',len(nb),j,nb[j])
  else:raise AssertionError('unadmitted COFF request')
  assert 0<=v<=255;obj.append(v)
 bad('coff_byte',len(code),len(nb),ln+1);ob=bytes(obj);assert ob==_coff(code,name);geometry=parse_coff(ob,code,name)
 (D/(case['name']+'.obj')).write_bytes(ob);wordstream.extend(ob[60:60+len(code)])
 accept.append({'name':case['name'],'export':name,'source_core_sha256':case['core_sha256'],'native_rows':native,'actual_code_hex':code.hex(),'actual_coff_hex':ob.hex(),'actual_coff_sha256':sha(ob),'geometry':geometry,'actual_decoded':decoded,'trace_sha256':sha(repr(trace).encode()),'ordered_structural_all_input_allowing_commutative_swaps':True})
assert len(accept)==53 and len(refused)==6 and {q['name'] for q in refused}==pressure_old and all(x['actual_pressure']['slot']==4 for x in refused)
assert all(strategies[k]>0 for k in range(7)) and alias and mutants
for n,args in [('coff_byte',(0,1,0)),('coff_byte',(16385,1,0)),('coff_byte',(1,0,0)),('coff_byte',(1,129,0)),('name_emit',(1,0,48)),('name_emit',(9,9,97)),('name_emit',(129,0,97))]:bad(n,*args)
# Preserve exact COFF bytes; local Linux Microsoft ABI diagnostic uses just
# the exact parsed .text bytes. This is NOT a Windows loader/PE run.
from hepta.hia_machine_elf import write_elf_object
lookup={x['name']:x for x in cases};blob=bytearray();symbols=[]
for r in accept:
 code=bytes.fromhex(r['actual_code_hex']);ob=(D/(r['name']+'.obj')).read_bytes();assert ob.hex()==r['actual_coff_hex'];text=ob[60:60+len(code)];assert text==code
 symbols.append({'name':r['export'],'offset':len(blob),'size':len(text),'global':True});blob.extend(text)
assert blob==wordstream
diag=D/'diagnostic.o';diag.write_bytes(write_elf_object(bytes(blob),symbols,[]));so=D/'diagnostic.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(diag)],check=True,timeout=20)
exports=bind(so,[r['export'] for r in accept])
observer=D/'observer.so';subprocess.run(['cc','-shared','-fPIC','-Wl,-z,noexecstack','-o',str(observer),str(D/'input/observer.S')],check=True,timeout=20);obs=bind(observer,['observe_ms'])['observe_ms']
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
assert ctypes.sizeof(Context)==352;obs.argtypes=[ctypes.POINTER(Context)];obs.restype=None
gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16));abi=[];arng=random.Random(202612241792)
for r in accept:
 case=lookup[r['name']];code=bytes.fromhex(r['actual_code_hex']);ptr=ctypes.cast(exports[r['export']],ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
 vs=[(a,b,0x123456789abcdef0,MASK) for a,b in itertools.product((0,1,2,SIGN,MASK),repeat=2)]+[tuple(arng.getrandbits(64) for _ in range(4)) for _ in range(32)]
 for v in vs:
  ctx=Context();ctx.fn=ptr.value;ctx.args[:]=list(v)+[arng.getrandbits(64) for _ in range(4)];obs(ctypes.byref(ctx))
  assert ctx.result==expected(case,v) and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1
  abi.append({'name':r['name'],'args':v,'result':ctx.result,'sp_equal':ctx.sp0==ctx.sp1,'nonvolatile_gpr':list(ctx.gpr),'nonvolatile_xmm_sha256':sha(bytes(ctx.xmm)),'mx0':ctx.mx0,'mx1':ctx.mx1,'fp0':ctx.fp0,'fp1':ctx.fp1,'direction_clear':not(ctx.flags&(1<<10)),'guard':ctx.guard})
 assert ctypes.string_at(ptr,len(code))==code
for fd,dll,fs,raw,mapped in live:assert verify_loaded_symbols(fd,fs)==mapped and os.pread(fd,len(raw)+1,0)==raw
owner_guard();assert source_guard(C)==identity
rawq=b''.join(struct.pack('<8Q',*q) for q in queries);(D/'native_queries.bin.gz').write_bytes(gzip.compress(rawq,mtime=0));(D/'actual_win64_words.bin').write_bytes(wordstream)
abiraw=json.dumps(abi,sort_keys=True,separators=(',',':')).encode();(D/'actual_ABI.json.gz').write_bytes(gzip.compress(abiraw,mtime=0))
report={'source_identity':identity,'historical_fixture_head':'5f99036af18302016b86a66ccba42814334a98b5','historical_report_sha256':'09a4ff65f5b2232b134369482a67679f47124853ea73ffa4e89be5ba09ac7e0d','source_sha256':sha(planner_src),'core_sha256':planner.sha256,'actual_planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_planner_linked_sha256':sha((D/'planner.so').read_bytes()),'container_source_sha256':sha((D/'input/coff_container.hepta').read_bytes()),'container_core_sha256':container.sha256,'container_object_sha256':sha((D/'container.o').read_bytes()),'observer_source_sha256':sha((D/'input/observer.S').read_bytes()),'observer_DSO_sha256':sha(observer.read_bytes()),'diagnostic_ELF_object_sha256':sha(diag.read_bytes()),'diagnostic_DSO_sha256':sha(so.read_bytes()),'actual_native_queries':len(queries),'actual_native_query_by_export':counts,'actual_invalid_controls':neg,'actual_accepted_profiles':len(accept),'actual_pressure_refusals':refused,'actual_strategy_counts':strategies,'actual_cmp_before_overwrite_aliases':alias,'actual_win64_code_sha256':sha(wordstream),'actual_machine_bytes':len(wordstream),'actual_cases':accept,'independent_numeric_decode_rows_NOT_execution':numeric_count,'sign_mutant_witnesses_NOT_executed':mutants,'sign_mutants_no_finite_witness_NOT_proved':no_witness,'actual_native_coff_objects':len(accept),'actual_linux_MS_ABI_calls':len(abi),'actual_ABI_raw_sha256':sha(abiraw),'native_query_raw_sha256':sha(rawq),'native_query_gzip_sha256':sha((D/'native_queries.bin.gz').read_bytes()),'actual_Windows_execution':False,'A64_or_QEMU_execution':False,'physical_Windows':False,'production':False}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('actual_cases','actual_cmp_before_overwrite_aliases','sign_mutant_witnesses_NOT_executed','sign_mutants_no_finite_witness_NOT_proved')},sort_keys=True))
