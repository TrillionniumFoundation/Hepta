"""Native HIA x64 ELF serialization, actual prior pure register words, independent full object and ABI."""
from pathlib import Path
import ctypes,hashlib,json,os,struct,subprocess,sys,random,itertools
import z3
CORE,D,R=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import _reference_write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest();MASK=(1<<64)-1
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
p=assemble_program((D/'named_container.hepta').read_bytes());assert p.sha256=='64422a21056ba41b1ff2703051fa8d64d59e075bb6a0a3a3b3f5a9edbcdd2a3c';assert emit_program_machine(p).object_bytes==(D/'container.o').read_bytes()
q=assemble_program((R/'stream_register.hepta').read_bytes());assert q.sha256=='a604297709f85608b3d5937aecdc4f1a65f48a1c05e8dc9f4c596885cb4a2fa3';assert emit_program_machine(q).object_bytes==(R/'planner.o').read_bytes()
f=load(D/'container.so',['container_byte','offset_step','str_step','symbol_byte','name_emit','lex_next','lex_finish','rank_step','rank_mask']);g=load(R/'planner.so',['frontier','initial','step','finish'])
for name,n in [('container_byte',5),('offset_step',3),('str_step',3),('symbol_byte',6),('name_emit',3),('lex_next',3),('lex_finish',1),('rank_step',4),('rank_mask',3)]:f[name].argtypes=[ctypes.c_uint64]*n;f[name].restype=ctypes.c_uint64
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
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))];opnames={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':opnames[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})
def compare(a,b):
 state=0
 for i in range(max(len(a),len(b))+1):
  x=a[i] if i<len(a) else 256;y=b[i] if i<len(b) else 256
  state=ask('lex_next',state,x,y);assert state!=MASK
 order=ask('lex_finish',state);assert order==(0 if a==b else 1 if a<b else 2);return order
letters=b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_';pairs=0
for a in letters:
 for b in letters:compare(bytes([a]),bytes([b]));pairs+=1
rng=random.Random(202612241930)
for n in range(1,129):
 a=b'a'+b'0'*(n-1);b=a+b'z' if n<128 else a[:-1]+b'1'
 compare(a,b);compare(b,a);compare(a,a);pairs+=3
for _ in range(200):
 a=bytes([rng.choice(letters)])+bytes(rng.choice(letters+b'0123456789') for _ in range(rng.randrange(128)))
 b=bytes([rng.choice(letters)])+bytes(rng.choice(letters+b'0123456789') for _ in range(rng.randrange(128)))
 compare(a,b);pairs+=1
prior=json.loads((R/'actual.json').read_bytes());rr=[r for r in prior['actual_cases'] if r['name'].startswith('dag_')];groups=[];abi=0;mutants=0;actual_pair_queries=0
obs=load(D/'observer.so',['check_entry'])['check_entry'];obs.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
fixed=['a','A','_','a0','aA','aa','a_','_a','A0','A_','Z','z','a'+'0'*127,'a'+'0'*126+'1','_'+'z'*127,'leaf_9']
for group in range(5):
 for n in (1,2,4,8,16):
  selected=rng.sample(rr,n)
  newnames=rng.sample(fixed,n) if group in (0,1) else []
  while len(newnames)<n:
   name=chr(rng.choice(letters))+''.join(chr(rng.choice(letters+b'0123456789')) for _ in range(rng.randrange(128)))
   if name not in newnames:newnames.append(name)
  rng.shuffle(newnames);nbytes=[x.encode() for x in newnames]
  for al in (16,32,64):
   code=bytearray();sym=[];nativeoff=0;renamed=[]
   for name,r in zip(newnames,selected):
    old=core_source(r['name'],r['ops'],r['result']);assert old.sha256==r['core_sha256']
    fresh=core_source(name,r['ops'],r['result']);assert fresh.sha256!=old.sha256
    alpha=json.loads(fresh.canonical_bytes);alpha['exports']=[r['name']];alpha['functions'][0]['name']=r['name'];assert verify_program(alpha).canonical_bytes==old.canonical_bytes
    b=compile_actual(r);assert nativeoff==len(code);sym.append({'name':name,'offset':nativeoff,'size':len(b),'global':True});nativeoff=ask('offset_step',16384,nativeoff,len(b));assert nativeoff!=MASK;code.extend(b);renamed.append({'source':r['core_sha256'],'renamed_core':fresh.sha256,'name':name})
   ranks=[0]*n
   for i in range(n):
    for j in range(i+1,n):
     order=compare(nbytes[i],nbytes[j]);actual_pair_queries+=1;assert order!=0
     ranks[i]=ask('rank_step',n,ranks[i],order,0);ranks[j]=ask('rank_step',n,ranks[j],order,1);assert ranks[i]!=MASK and ranks[j]!=MASK
   rankmask=0
   for rank in ranks:rankmask=ask('rank_mask',n,rankmask,rank);assert rankmask!=MASK
   assert rankmask==(1<<n)-1;permutation=[ranks.index(i) for i in range(n)]
   sorted_syms=[sym[i] for i in permutation];assert [row['name'] for row in sorted_syms]==sorted(newnames)
   stroff=1;namesbuf=bytearray(b'\0');nameoffs=[]
   for i in permutation:
    raw=nbytes[i];nameoffs.append(stroff);assert len(namesbuf)==stroff
    for j,c in enumerate(raw):namesbuf.append(ask('name_emit',len(raw),j,c))
    namesbuf.append(ask('name_emit',len(raw),len(raw),256));stroff=ask('str_step',2065,stroff,len(raw));assert stroff!=MASK
   assert stroff==len(namesbuf)
   total=nativeoff;length=ask('container_byte',total,n,stroff,al,0);assert 512<length<22000;output=bytearray();req=[0,0,0,0]
   for pos in range(1,length+1):
    v=ask('container_byte',total,n,stroff,al,pos);tag=v>>32
    if tag==0:assert v<=255;value=v
    elif tag==1:value=code[v&0xffffffff]
    elif tag==2:
     index=(v>>16)&65535;i=v&65535;row=sorted_syms[index];ctrl=n|(index<<8)|(stroff<<16);value=ask('symbol_byte',ctrl,total,row['offset'],row['size'],nameoffs[index],i)
    elif tag==3:value=namesbuf[v&0xffffffff]
    else:raise AssertionError(tag)
    assert value<=255;output.append(value);req[tag]+=1
   assert ask('container_byte',total,n,stroff,al,length+1)==MASK
   raw=bytes(output);ref=_reference_write_elf_object(bytes(code),sym,[],text_alignment=al);assert raw==ref;geom=inspect(raw,bytes(code),sorted_syms,al)
   if n==1 and al==16:
    for pos in (4,18,40,60):
     bad=bytearray(raw);bad[pos]^=1
     try:inspect(bytes(bad),bytes(code),sorted_syms,al)
     except (AssertionError,IndexError,UnicodeError,struct.error,ValueError):mutants+=1
     else:raise AssertionError('tampered accepted')
   stem=f'g{group}_n{n}_a{al}';op=D/(stem+'.o');so=D/(stem+'.so');op.write_bytes(raw);subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(op)],check=True,timeout=20);fs=load(so,[x['name'] for x in sym])
   for r,row in zip(selected,sym):
    ptr=ctypes.cast(fs[row['name']],ctypes.c_void_p);expected=bytes.fromhex(r['machine_hex']);assert ctypes.string_at(ptr,len(expected))==expected
    for a,b in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
     got=ctypes.c_uint64();assert obs(ptr,a,b,0x123456789abcdef0,ctypes.byref(got))==1 and got.value==calc(r['ops'],r['result'],a,b);abi+=1
    assert ctypes.string_at(ptr,len(expected))==expected
   groups.append({'group':stem,'renamed_source_identities':renamed,'actual_native_ranks':ranks,'actual_symbol_input_order':sym,'actual_symbol_lexical_order':sorted_syms,'actual_reference_full_object_equal':True,'object_sha256':sha(raw),'object_bytes':len(raw),'linked_sha256':sha(so.read_bytes()),'actual_requests_by_tag':req,'geometry':geom})
bad=[('lex_next',(0,256,97)),('lex_next',(0,48,97)),('lex_next',(0,97,300)),('lex_next',(1<<20,97,98)),('lex_finish',(0,)),('name_emit',(0,0,97)),('name_emit',(129,0,97)),('name_emit',(1,1,97)),('name_emit',(1,0,48)),('str_step',(2065,0,1)),('str_step',(2065,2064,1)),('rank_step',(2,0,0,0)),('rank_mask',(2,1,0)),('rank_mask',(2,0,2)),('container_byte',(1,2,2,16,0)),('symbol_byte',(2|(1<<8)|(5<<16),1,0,1,5,0))]
for k,args in bad:assert ask(k,*args)==MASK
assert compare(b'abc',b'abc')==0 and ask('rank_step',2,0,0,1)==MASK
x,y=z3.BitVecs('x y',9);order=z3.BitVec('order',2);raw_lt=z3.Or(x==256,z3.And(y!=256,z3.ULT(x,y)));new=z3.If(z3.And(order==0,x!=y),z3.If(raw_lt,z3.BitVecVal(1,2),z3.BitVecVal(2,2)),order)
rankx=z3.If(x==256,z3.BitVecVal(0,10),z3.ZeroExt(1,x)+1);ranky=z3.If(y==256,z3.BitVecVal(0,10),z3.ZeroExt(1,y)+1)
solver=z3.Solver();solver.add(z3.ULE(x,256),z3.ULE(y,256),z3.ULE(order,2),new!=z3.If(order!=0,order,z3.If(rankx==ranky,z3.BitVecVal(0,2),z3.If(z3.ULT(rankx,ranky),z3.BitVecVal(1,2),z3.BitVecVal(2,2)))));assert solver.check()==z3.unsat
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.native-x64-named-multi-export-elf.v1','actual_container_core_sha256':p.sha256,'actual_container_object_sha256':sha((D/'container.o').read_bytes()),'native_queries':counts,'actual_lexical_pair_controls':pairs,'actual_sorting_pairs':actual_pair_queries,'actual_named_object_count':len(groups),'actual_export_occurrences':sum(len(x['actual_symbol_input_order']) for x in groups),'actual_stock_byte_equal_objects':len(groups),'actual_target_abi_calls':abi,'actual_invalid_controls':len(bad)+1,'actual_structural_mutants_not_executed':mutants,'actual_abstract_lex_order_step_unsat_sha256':sha(solver.to_smt2().encode()),'actual_groups':groups,'scope':'native lexical pair byte state, native rank permutation and string offsets, arbitrary ordinary ASCII 1..128 names, 1..16 all-global pure independent exports, native ELF serialized exact stock full object; zero relocations/no local symbols/default/production. Actual ordinary alpha identities independently verified.'}
(D/'ACTUAL.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='actual_groups'},sort_keys=True))
