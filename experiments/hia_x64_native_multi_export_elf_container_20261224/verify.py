"""Native HIA x64 ELF serialization, actual prior pure register words, independent full object and ABI."""
from pathlib import Path
import ctypes,hashlib,json,os,struct,subprocess,sys,random,itertools
import z3
CORE,D,R=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import _reference_write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest();MASK=(1<<64)-1
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
p=assemble_program((D/'container.hepta').read_bytes());assert p.sha256=='3b02076e3602ffc9f2962f277ac72418117fd760cd617c1a0b90f8040df9a9a1';assert emit_program_machine(p).object_bytes==(D/'container.o').read_bytes()
q=assemble_program((R/'stream_register.hepta').read_bytes());assert q.sha256=='a604297709f85608b3d5937aecdc4f1a65f48a1c05e8dc9f4c596885cb4a2fa3';assert emit_program_machine(q).object_bytes==(R/'planner.o').read_bytes()
f=load(D/'container.so',['container_byte','offset_step','symbol_byte','name_byte']);g=load(R/'planner.so',['frontier','initial','step','finish'])
for name,n in [('container_byte',5),('offset_step',3),('symbol_byte',5),('name_byte',3)]:f[name].argtypes=[ctypes.c_uint64]*n;f[name].restype=ctypes.c_uint64
for name,n in [('frontier',4),('initial',0),('step',5),('finish',4)]:g[name].argtypes=[ctypes.c_uint64]*n;g[name].restype=ctypes.c_uint64
counts={}
def ask(name,*a):
 counts[name]=counts.get(name,0)+1;return (f[name] if name in f else g[name])(*a)
def compile_actual(r):
 ops=r['ops'];n=len(ops);ret=r['result'];rows=[op|(a<<3)|(b<<9) for op,a,b in ops];need=1<<ret;after={}
 for i in range(n,0,-1):after[i]=need;need=ask('frontier',n,i,rows[i-1],need)
 m=ask('initial');out=bytearray()
 for i in range(1,n+1):
  c=n|(i<<6);row=rows[i-1];size=ask('step',c,row,m,after[i],0);nm=ask('step',c,row,m,after[i],256);assert size<=7 and nm!=MASK
  out.extend(ask('step',c,row,m,after[i],t) for t in range(1,size+1));m=nm
 size=ask('finish',n,ret,m,0);assert size in (1,4);out.extend(ask('finish',n,ret,m,t) for t in range(1,size+1))
 assert out.hex()==r['machine_hex'];return bytes(out)
def calc(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:
  a,b=v[x],v[y];v.append({1:a+b,2:a-b,3:a*b,4:a&b,5:a|b,6:a^b}[op]&MASK)
 return v[ret]
names=['',' .text',' .rela.text',' .symtab',' .strtab',' .shstrtab',' .note.GNU-stack'];names=[n.strip() for n in names]
def inspect(raw,code,symbols,alignment):
 assert len(raw)>=64 and raw[:16]==b'\x7fELF\x02\x01\x01'+b'\0'*9
 fields=struct.unpack_from('<HHIQQQIHHHHHH',raw,16);typ,machine,version,entry,phoff,shoff,flags,eh,phents,phnum,shents,shnum,shstr=fields
 assert (typ,machine,version,entry,phoff,flags,eh,phents,phnum,shents,shnum,shstr)==(1,62,1,0,0,0,64,0,0,64,7,5) and shoff%8==0 and shoff+7*64==len(raw)
 hs=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+i*64) for i in range(7)];assert hs[0]==(0,)*10
 ss=raw[hs[5][4]:hs[5][4]+hs[5][5]]
 def nt(off):return ss[off:ss.index(0,off)].decode()
 assert [nt(h[0]) for h in hs]==names
 assert hs[1][1:4]==(1,6,0) and hs[1][8]==alignment and raw[hs[1][4]:hs[1][4]+hs[1][5]]==code
 assert hs[2][1]==4 and hs[2][5]==0 and hs[2][6:]==(3,1,8,24)
 assert hs[3][1]==2 and hs[3][5]==24*(len(symbols)+2) and hs[3][6:]==(4,2,8,24)
 assert hs[4][1]==3 and hs[5][1]==3 and hs[6][1]==1 and hs[6][2]==hs[6][5]==0
 st=raw[hs[4][4]:hs[4][4]+hs[4][5]];actual=[]
 assert raw[hs[3][4]:hs[3][4]+24]==b'\0'*24
 assert struct.unpack_from('<IBBHQQ',raw,hs[3][4]+24)==(0,3,0,1,0,0)
 for i,row in enumerate(symbols):
  no,info,vis,sec,off,size=struct.unpack_from('<IBBHQQ',raw,hs[3][4]+24*(i+2));name=st[no:st.index(0,no)].decode()
  assert (name,info,vis,sec,off,size)==(row['name'],18,0,1,row['offset'],row['size']);actual.append((name,off,size,no))
 intervals=sorted((h[4],h[4]+h[5]) for h in hs[1:] if h[5])
 assert intervals[0][0]>=64 and all(x[1]<=y[0] for x,y in zip(intervals,intervals[1:])) and intervals[-1][1]<=shoff
 return {'section_headers':hs,'function_symbols':actual,'text_sha256':sha(code)}
prior=json.loads((R/'actual.json').read_bytes());rr={int(r['name'].split('_')[1]):r for r in prior['actual_cases'] if r['name'].startswith('dag_')};rng=random.Random(202612241915);groups=[];abi=0;mutants=0
obs=load(D/'observer.so',['check_entry'])['check_entry'];obs.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
for d in (1,2,3,4):
 ids=[x for x in sorted(rr) if len(str(x))==d]
 for n in (1,2,4,8,16):
  if n>len(ids):continue
  selected=sorted(rng.sample(ids,n));rrows=[rr[x] for x in selected]
  for al in (16,32,64):
   code=bytearray();sym=[];nativeoff=0
   for x,r in zip(selected,rrows):
    b=compile_actual(r);assert nativeoff==len(code);sym.append({'name':r['name'],'offset':nativeoff,'size':len(b),'global':True});nativeoff=ask('offset_step',16384,nativeoff,len(b));assert nativeoff!=MASK;code.extend(b)
   total=nativeoff;assert total==len(code);length=ask('container_byte',total,n,d,al,0);assert 512<length<20000
   output=bytearray();requests=[0,0,0,0]
   for pos in range(1,length+1):
    v=ask('container_byte',total,n,d,al,pos);tag=v>>32
    if tag==0:assert v<=255;value=v
    elif tag==1:
     j=v&0xffffffff;assert j<total;value=code[j]
    elif tag in (2,3):
     index=(v>>16)&65535;i=v&65535;assert index<n
     if tag==2:
      row=sym[index];ctrl=n|(d<<8)|(index<<16);value=ask('symbol_byte',ctrl,total,row['offset'],row['size'],i)
     else:value=ask('name_byte',selected[index],d,i)
    else:raise AssertionError((tag,v))
    assert value<=255;requests[tag]+=1;output.append(value)
   assert ask('container_byte',total,n,d,al,length+1)==MASK
   raw=bytes(output);reference=_reference_write_elf_object(bytes(code),sym,[],text_alignment=al);assert raw==reference
   geometry=inspect(raw,bytes(code),sym,al)
   if n==1 and al==16:
    for pos in (4,18,40,60):
     bad=bytearray(raw);bad[pos]^=1
     try:inspect(bytes(bad),bytes(code),sym,al)
     except (AssertionError,IndexError,UnicodeError,struct.error,ValueError):mutants+=1
     else:raise AssertionError('tampered object accepted')
   stem=f'd{d}_n{n}_a{al}';op=D/(stem+'.o');so=D/(stem+'.so');op.write_bytes(raw);subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(op)],check=True,timeout=20);fs=load(so,[s['name'] for s in sym])
   for r,s in zip(rrows,sym):
    ptr=ctypes.cast(fs[s['name']],ctypes.c_void_p);expected=bytes.fromhex(r['machine_hex']);assert ctypes.string_at(ptr,len(expected))==expected
    for a,b in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
     got=ctypes.c_uint64();assert obs(ptr,a,b,0x123456789abcdef0,ctypes.byref(got))==1 and got.value==calc(r['ops'],r['result'],a,b);abi+=1
    assert ctypes.string_at(ptr,len(expected))==expected
   groups.append({'group':stem,'actual_symbols':sym,'actual_object_sha256':sha(raw),'actual_reference_object_sha256':sha(reference),'actual_linked_sha256':sha(so.read_bytes()),'actual_object_bytes':len(raw),'actual_requests_by_tag':requests,'independent_geometry':geometry})
bad=[('container_byte',(0,1,1,16,0)),('container_byte',(16385,1,1,16,0)),('container_byte',(1,0,1,16,0)),('container_byte',(1,17,1,16,0)),('container_byte',(1,1,0,16,0)),('container_byte',(1,1,5,16,0)),('container_byte',(1,1,1,8,0)),('offset_step',(64,64,1)),('offset_step',(64,0,0)),('offset_step',(64,60,5)),('symbol_byte',(1|(1<<8)|(1<<16),64,0,1,0)),('symbol_byte',(1|(1<<8),64,64,1,0)),('symbol_byte',(1|(1<<8),64,0,1,24)),('name_byte',(10,1,0)),('name_byte',(9,2,0)),('name_byte',(1,1,6))]
for k,args in bad:assert ask(k,*args)==MASK
# independent bounded complete region arithmetic obligations (integer positions).
L,N,DD=z3.Ints('L N D');sy=((L+64+7)/8)*8;st=sy+24*(N+2);sh=st+1+N*(5+DD);note=sh+60;end=((note+7)/8)*8+448
hyp=[L>=1,L<=16384,N>=1,N<=16,DD>=1,DD<=4];proofs=[]
for label,bad_expr in [('text_sym_disjoint',sy<64+L),('sym_str_disjoint',st<=sy),('str_shstr_disjoint',sh<=st),('shstr_header_disjoint',end-448<note),('object_bounded',end>=20000),('alignment',z3.Or(sy%8!=0,(end-448)%8!=0))]:
 solver=z3.Solver();solver.add(*hyp,bad_expr);assert solver.check()==z3.unsat,label;proofs.append({'name':label,'sha256':sha(solver.to_smt2().encode())})
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.native-x64-multi-export-elf-container.v1','actual_container_core_sha256':p.sha256,'actual_container_object_sha256':sha((D/'container.o').read_bytes()),'actual_prior_planner_core_sha256':q.sha256,'actual_native_queries':counts,'actual_complete_native_serialized_objects':len(groups),'actual_stock_reference_full_object_byte_equal':len(groups),'actual_export_occurrences':sum(len(g['actual_symbols']) for g in groups),'actual_target_abi_calls':abi,'actual_invalid_control_calls':len(bad),'actual_nonexecuted_structural_mutants_refused':mutants,'actual_independent_layout_lemmas':proofs,'actual_groups':groups,'scope':'detached exact x64 ELF64 ET_REL zero relocation, 1..16 global contiguous exported dag_ decimal same-width names; native prior machine bytes, native layout/symbol/name/header byte functions. Independent stock compare/parse and actual linked ABI. No arbitrary names, local symbols, relocations, object publication authority/default/production.'}
(D/'ACTUAL.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='actual_groups'},sort_keys=True))
