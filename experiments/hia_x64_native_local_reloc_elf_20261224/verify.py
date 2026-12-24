"""Native x64 ELF local/public symbols and explicit internal PLT32 relocation relay."""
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
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs,dll
p=assemble_program((D/'reloc_container.hepta').read_bytes());assert p.sha256=='320dc6e9513a7049554da8efbba26fe0fa774c10ff478ac3f39e1837e14a65df';assert emit_program_machine(p).object_bytes==(D/'container.o').read_bytes()
arity={'container_byte':4,'offset_step':3,'str_step':3,'symbol_byte':6,'name_emit':3,'lex_next':3,'lex_finish':1,'rank_step':4,'rank_mask':3,'symbol_rank':4,'call_check':5,'patch_byte':6,'rela_byte':5}
f,_=load(D/'container.so',list(arity))
for n,a in arity.items():f[n].argtypes=[ctypes.c_uint64]*a;f[n].restype=ctypes.c_uint64
counts={}
def ask(name,*a):counts[name]=counts.get(name,0)+1;return f[name](*a)
def compare(a,b):
 state=0
 for i in range(max(len(a),len(b))+1):
  state=ask('lex_next',state,a[i] if i<len(a) else 256,b[i] if i<len(b) else 256);assert state!=MASK
 result=ask('lex_finish',state);assert result==(0 if a==b else 1 if a<b else 2);return result
def inspect(raw,text,symbols,relocs):
 assert raw[:16]==b'\x7fELF\x02\x01\x01'+b'\0'*9
 h=struct.unpack_from('<HHIQQQIHHHHHH',raw,16);typ,machine,version,entry,ph,sh,flags,eh,phe,phn,she,shn,shstr=h
 assert (typ,machine,version,entry,ph,flags,eh,phe,phn,she,shn,shstr)==(1,62,1,0,0,0,64,0,0,64,7,5) and sh+448==len(raw)
 hs=[struct.unpack_from('<IIQQQQIIQQ',raw,sh+i*64) for i in range(7)];assert hs[0]==(0,)*10
 strs=raw[hs[5][4]:hs[5][4]+hs[5][5]];assert [strs[h[0]:strs.index(0,h[0])].decode() for h in hs]==['','.text','.rela.text','.symtab','.strtab','.shstrtab','.note.GNU-stack']
 assert raw[hs[1][4]:hs[1][4]+hs[1][5]]==text and hs[1][1:4]==(1,6,0)
 assert hs[2][1]==4 and hs[2][5]==24*len(relocs) and hs[2][6:]==(3,1,8,24)
 st=raw[hs[4][4]:hs[4][4]+hs[4][5]];ls=sorted([x for x in symbols if not x['global']],key=lambda x:x['name']);gs=sorted([x for x in symbols if x['global']],key=lambda x:x['name']);ss=ls+gs
 assert hs[3][1]==2 and hs[3][5]==24*(len(symbols)+2) and hs[3][6:]==(4,2+len(ls),8,24)
 assert raw[hs[3][4]:hs[3][4]+24]==b'\0'*24 and struct.unpack_from('<IBBHQQ',raw,hs[3][4]+24)==(0,3,0,1,0,0)
 indexes={}
 for i,x in enumerate(ss):
  no,info,vis,sec,off,size=struct.unpack_from('<IBBHQQ',raw,hs[3][4]+24*(i+2));name=st[no:st.index(0,no)].decode();assert (name,info,vis,sec,off,size)==(x['name'],18 if x['global'] else 2,0 if x['global'] else 2,1,x['offset'],x['size']);indexes[name]=i+2
 for i,x in enumerate(relocs):
  off,info,add=struct.unpack_from('<QQq',raw,hs[2][4]+24*i);assert (off,info,add)==(x['offset'],(indexes[x['symbol']]<<32)|4,-4)
 return {'headers':hs,'symbol_indexes':indexes,'text_sha256':sha(text),'rela_bytes':hs[2][5]}
gen=json.loads((R/'output/generate.json').read_bytes());qual=json.loads((R/'output/qualification.json').read_bytes());assert qual['generate_sha256']==sha((R/'output/generate.json').read_bytes())
results=[];abi=0;mutants=0;rng=random.Random(202612241955)
obs,_=load(D/'observer.so',['check_entry']);abi3=obs['check_entry'];abi3.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];abi3.restype=ctypes.c_int
for name,source in sorted(gen['source_objects'].items()):
 old=(R/'output'/f'{name}.o').read_bytes();text=bytes.fromhex(source['actual_native_text_hex']);assert sha(old)==source['object_sha256'] and sha(text)==source['text_sha256']
 verified=qual['actual_native_objects'][name]['proof'];assert verified['core_sha256']==source['actual_renamed_core_sha256'] and verified['binding']['spans']==source['binding']['spans']
 sym=[{'name':k,'offset':v['offset'],'size':v['size'],'global':v['visibility']=='public'} for k,v in source['binding']['spans'].items()];assert len(sym)==2
 # Deliberately relay input spans in physical order, not lexical/symbol order.
 sym.sort(key=lambda x:x['offset']);raw_names=[x['name'].encode() for x in sym];order=compare(*raw_names);assert order!=0;ranks=[ask('rank_step',2,0,order,i) for i in (0,1)];rankmask=0
 for v in ranks:rankmask=ask('rank_mask',2,rankmask,v);assert rankmask!=MASK
 assert rankmask==3;permutation=[ranks.index(i) for i in range(2)];lex=[sym[i] for i in permutation]
 flags=sum((1<<i) for i,row in enumerate(lex) if row['global']);locals=ask('symbol_rank',2,flags,0,1);assert locals==1
 table=[None]*2
 for i,row in enumerate(lex):
  idx=ask('symbol_rank',2,flags,i,0);assert idx<2 and table[idx] is None;table[idx]=row
 assert [row['name'] for row in table]==['helper','outer']
 namebuf=bytearray(b'\0');nameoffs={};stroff=1
 for row in lex:
  nm=row['name'].encode();nameoffs[row['name']]=stroff
  for i,b in enumerate(nm):namebuf.append(ask('name_emit',len(nm),i,b))
  namebuf.append(ask('name_emit',len(nm),len(nm),256));stroff=ask('str_step',2065,stroff,len(nm));assert stroff!=MASK
 assert stroff==len(namebuf)
 offset=0
 for row in sym:
  assert row['offset']==offset;offset=ask('offset_step',16384,offset,row['size']);assert offset!=MASK
 total=offset;assert total==len(text)
 # Only the previously proved actual internal CALL instructions become PLT32.
 # Tail JMP forms retain exact original no-relocation object; no unsupported jmp mutation.
 pcs=sorted(int(k) for k,v in verified['decoded'].items() if v[1][0]=='call')
 call_variant=len(pcs)==2;assert len(pcs) in (1,2)
 modes=[False,True] if call_variant else [False]
 for rel in modes:
  nr=2 if rel else 0;pc0,pc1=pcs if rel else (0,0);relocs=[]
  if rel:
   for pc in pcs:
    assert verified['decoded'][str(pc)][1][1]==source['binding']['spans']['helper']['offset']
    word=struct.unpack_from('<I',text,pc+1)[0];assert ask('call_check',total,pc,word,text[pc],source['binding']['spans']['helper']['offset'])==1
    relocs.append({'offset':pc+1,'symbol':'helper','type':4,'addend':-4})
  patch=bytes(ask('patch_byte',total,i,b,pc0,pc1,nr) for i,b in enumerate(text))
  if rel:
   for pc in pcs:assert patch[pc:pc+5]==b'\xe8\0\0\0\0'
  else:assert patch==text
  ctrl=2|(locals<<8)|(nr<<16)|(16<<24);length=ask('container_byte',total,stroff,ctrl,0);assert 512<length<4096
  ob=bytearray();req=[0]*5
  for pos in range(1,length+1):
   v=ask('container_byte',total,stroff,ctrl,pos);tag=v>>32
   if tag==0:value=v
   elif tag==1:value=patch[v&0xffffffff]
   elif tag==2:
    idx=(v>>16)&65535;i=v&65535;row=table[idx];sc=2|(idx<<8)|(stroff<<16)|(int(row['global'])<<32)
    value=ask('symbol_byte',sc,total,row['offset'],row['size'],nameoffs[row['name']],i)
   elif tag==3:value=namebuf[v&0xffffffff]
   elif tag==4:
    idx=(v>>16)&65535;i=v&65535;row=relocs[idx]
    value=ask('rela_byte',2,total,row['offset'],2+table.index(next(z for z in table if z['name']==row['symbol'])),i)
   else:raise AssertionError(tag)
   assert value<=255;ob.append(value);req[tag]+=1
  assert ask('container_byte',total,stroff,ctrl,length+1)==MASK
  obj=bytes(ob);reference=_reference_write_elf_object(patch,sym,relocs);assert obj==reference;geometry=inspect(obj,patch,sym,relocs)
  if not rel:assert obj==old
  # Reloc metadata corruption never loaded.
  if rel and len(results)<20:
   off=geometry['headers'][2][4]
   for pos in (off,off+8,off+16):
    bad=bytearray(obj);bad[pos]^=1
    try:inspect(bytes(bad),patch,sym,relocs)
    except (AssertionError,ValueError,IndexError,struct.error):mutants+=1
    else:raise AssertionError('relocation mutant accepted')
  stem=name+('-rela' if rel else '-resolved');op=D/(stem+'.o');so=D/(stem+'.so');op.write_bytes(obj);subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(op)],check=True,timeout=20)
  fs,lib=load(so,['outer']);fn=fs['outer'];ptr=ctypes.cast(fn,ctypes.c_void_p);base=ptr.value-source['binding']['spans']['outer']['offset'];assert ctypes.string_at(base,total)==text
  try:getattr(lib,'helper')
  except AttributeError:pass
  else:raise AssertionError('helper publicly visible')
  factor=source['factor']
  for a,b,c in itertools.chain(itertools.product((0,1,1<<63,MASK),repeat=3),((rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(64))):
   got=ctypes.c_uint64();assert abi3(ptr,a,b,c,ctypes.byref(got))==1 and got.value==((a*factor+b)*factor+c)&MASK;abi+=1
  assert ctypes.string_at(base,total)==text
  results.append({'source_case':name,'source_core_sha256':source['actual_renamed_core_sha256'],'relocation_variant':rel,'original_machine_text_sha256':sha(text),'native_patched_text_sha256':sha(patch),'actual_native_object_sha256':sha(obj),'stock_reference_sha256':sha(reference),'original_object_exact_if_resolved':not rel,'linked_object_sha256':sha(so.read_bytes()),'loaded_full_text_after_link_sha256':sha(ctypes.string_at(base,total)),'actual_native_request_tags':req,'actual_elf_geometry':geometry})
bad=[('call_check',(30,4,0,232,22),0),('call_check',(30,4,13,233,22),0),('call_check',(30,27,0,232,22),0),('patch_byte',(30,4,232,4,7,2),MASK),('patch_byte',(30,4,232,4,0,3),MASK),('rela_byte',(2,30,0,2,0),MASK),('rela_byte',(2,30,5,4,0),MASK),('rela_byte',(2,30,28,2,0),MASK),('container_byte',(30,14,2|(3<<8)|(16<<24),0),MASK),('symbol_rank',(2,4,0,0),MASK)]
for fn,args,want in bad:assert ask(fn,*args)==want
# Internal linker equation for bounded offsets, independent mathematical scope.
B,pc,t=z3.BitVecs('B pc target',64);link=(B+t)-4-(B+pc+1);direct=t-pc-5;proofs=[]
for tag,formula in [('plt32_modulo_exact',z3.Extract(31,0,link)!=z3.Extract(31,0,direct)),('sign_extended_rel32_exact',z3.SignExt(32,z3.Extract(31,0,direct))!=direct)]:
 solver=z3.Solver();solver.add(z3.ULE(pc,16379),z3.ULE(t,16383),formula);assert solver.check()==z3.unsat;proofs.append({'name':tag,'sha256':sha(solver.to_smt2().encode())})
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
report={'schema':'hepta.audit.native-x64-local-relocation-elf.v1','actual_container_core_sha256':p.sha256,'actual_container_object_sha256':sha((D/'container.o').read_bytes()),'exact_prior_raw_source_machine_commit':'16fe115dffc3d32fa51964b5e355ae5660e8b4f6','prior_generate_sha256':sha((R/'output/generate.json').read_bytes()),'prior_qualification_sha256':sha((R/'output/qualification.json').read_bytes()),'actual_native_queries':counts,'actual_native_objects':len(results),'actual_native_resolved_original_exact':sum(not r['relocation_variant'] for r in results),'actual_native_relocation_objects':sum(r['relocation_variant'] for r in results),'actual_linked_full_original_machine_text_equal':len(results),'actual_target_abi_calls':abi,'actual_invalid_controls':len(bad),'actual_relocation_mutants_refused_without_execution':mutants,'actual_abstract_relocation_equation_proofs':proofs,'actual_results':results,'scope':'native local/public symbol rank and explicit internal 0/2 x64 PLT32 E8 relocation serializer over previously proved actual pure source machine code. Full stock object and linked original text equality, actual ABI. No external symbols, arbitrary relocations, tail JMP relocation, ordinary admission/default/production.'}
(D/'ACTUAL.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='actual_results'},sort_keys=True))
