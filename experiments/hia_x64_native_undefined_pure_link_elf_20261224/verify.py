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
p=assemble_program((D/'undefined_container.hepta').read_bytes());assert p.sha256=='764ecd631cf049cabe8dfc2076b3d16b522ab066e4f2a526cdba081c2aceec74';assert emit_program_machine(p).object_bytes==(D/'container.o').read_bytes()
arity={'container_byte':4,'offset_step':3,'str_step':3,'symbol_byte':6,'name_emit':3,'lex_next':3,'lex_finish':1,'rank_step':4,'rank_mask':3,'symbol_rank':4,'call_check':5,'patch_byte':6,'rela_byte':5,'symbol_rank3':5,'undefined_byte':4}
f,_=load(D/'container.so',list(arity))
for n,a in arity.items():f[n].argtypes=[ctypes.c_uint64]*a;f[n].restype=ctypes.c_uint64
counts={}
def ask(name,*a):counts[name]=counts.get(name,0)+1;return f[name](*a)
def compare(a,b):
 state=0
 for i in range(max(len(a),len(b))+1):
  state=ask('lex_next',state,a[i] if i<len(a) else 256,b[i] if i<len(b) else 256);assert state!=MASK
 result=ask('lex_finish',state);assert result==(0 if a==b else 1 if a<b else 2);return result
def serialize(text,defs,undefined,relocs):
 n=len(defs);nu=len(undefined);alln=n+nu;total=len(text);rows=defs+[{'name':name,'undefined':True} for name in undefined];names=[row['name'].encode() for row in rows];ranks=[0]*alln
 for i in range(alln):
  for j in range(i+1,alln):
   o=compare(names[i],names[j]);assert o!=0;ranks[i]=ask('rank_step',alln,ranks[i],o,0);ranks[j]=ask('rank_step',alln,ranks[j],o,1)
 mask=0
 for k in ranks:mask=ask('rank_mask',alln,mask,k);assert mask!=MASK
 assert mask==(1<<alln)-1;lex=[rows[ranks.index(i)] for i in range(alln)];assert [x['name'] for x in lex]==sorted(x['name'] for x in rows)
 lm=sum(1<<i for i,x in enumerate(lex) if not x.get('undefined') and not x['global']);um=sum(1<<i for i,x in enumerate(lex) if x.get('undefined'));locals=ask('symbol_rank3',alln,lm,um,0,1);assert ask('symbol_rank3',alln,lm,um,0,2)==nu
 tbl=[None]*alln
 for i,x in enumerate(lex):
  idx=ask('symbol_rank3',alln,lm,um,i,0);assert idx<alln and tbl[idx] is None;tbl[idx]=x
 symnames=[x['name'] for x in tbl];assert symnames==sorted(x['name'] for x in defs if not x['global'])+sorted(x['name'] for x in defs if x['global'])+sorted(undefined)
 st=bytearray(b'\0');stroff=1;nameoffs={}
 for x in lex:
  raw=x['name'].encode();nameoffs[x['name']]=stroff
  for i,b in enumerate(raw):st.append(ask('name_emit',len(raw),i,b))
  st.append(ask('name_emit',len(raw),len(raw),256));stroff=ask('str_step',2065,stroff,len(raw));assert stroff!=MASK
 assert len(st)==stroff
 off=0
 for x in sorted(defs,key=lambda x:x['offset']):
  assert x['offset']==off;off=ask('offset_step',16384,off,x['size'])
 assert off==total
 ctrl=n|(locals<<8)|(len(relocs)<<16)|(16<<24)|(nu<<32);L=ask('container_byte',total,stroff,ctrl,0);assert 512<L<4096
 obj=bytearray();req=[0]*5
 for pos in range(1,L+1):
  v=ask('container_byte',total,stroff,ctrl,pos);tag=v>>32
  if tag==0:value=v
  elif tag==1:value=text[v&0xffffffff]
  elif tag==2:
   idx=(v>>16)&65535;i=v&65535;row=tbl[idx];c=alln|(idx<<8)|(stroff<<16)
   if row.get('undefined'):value=ask('undefined_byte',c,total,nameoffs[row['name']],i)
   else:
    c|=int(row['global'])<<32;value=ask('symbol_byte',c,total,row['offset'],row['size'],nameoffs[row['name']],i)
  elif tag==3:value=st[v&0xffffffff]
  elif tag==4:
   idx=(v>>16)&65535;i=v&65535;rr=relocs[idx];value=ask('rela_byte',alln,total,rr['offset'],2+symnames.index(rr['symbol']),i)
  else:raise AssertionError(tag)
  assert value<=255;obj.append(value);req[tag]+=1
 assert ask('container_byte',total,stroff,ctrl,L+1)==MASK
 actual=bytes(obj);ref=_reference_write_elf_object(text,defs,relocs);assert actual==ref
 # Separate exact complete ELF symbol/relocation parser on actual object.
 fields=struct.unpack_from('<HHIQQQIHHHHHH',actual,16);sh=fields[5];assert fields[0:3]==(1,62,1) and sh+7*64==len(actual)
 hs=[struct.unpack_from('<IIQQQQIIQQ',actual,sh+i*64) for i in range(7)];assert hs[3][5]==24*(alln+2) and hs[3][7]==2+locals and hs[2][5]==24*len(relocs)
 assert actual[hs[1][4]:hs[1][4]+hs[1][5]]==text
 string=actual[hs[4][4]:hs[4][4]+hs[4][5]];idxs={}
 for i,row in enumerate(tbl):
  no,inf,vis,sec,offset,size=struct.unpack_from('<IBBHQQ',actual,hs[3][4]+24*(i+2));assert string[no:string.index(0,no)].decode()==row['name']
  if row.get('undefined'):assert (inf,vis,sec,offset,size)==(16,0,0,0,0)
  else:assert (inf,vis,sec,offset,size)==(18 if row['global'] else 2,0 if row['global'] else 2,1,row['offset'],row['size'])
  idxs[row['name']]=i+2
 for i,rel in enumerate(relocs):
  assert struct.unpack_from('<QQq',actual,hs[2][4]+i*24)==(rel['offset'],(idxs[rel['symbol']]<<32)|4,-4)
 return actual,{'stock_exact':True,'native_tag_requests':req,'actual_symbols':tbl,'actual_indexes':idxs,'actual_section_headers':hs}
gen=json.loads((R/'output/generate.json').read_bytes());qual=json.loads((R/'output/qualification.json').read_bytes());assert qual['generate_sha256']==sha((R/'output/generate.json').read_bytes());rng=random.Random(202612242000);cases=[];calls=0;invalid=0
obs,_=load(D/'observer.so',['check_entry']);abi3=obs['check_entry'];abi3.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];abi3.restype=ctypes.c_int
for name,x in sorted(gen['source_objects'].items()):
 verified=qual['actual_native_objects'][name]['proof'];assert verified['core_sha256']==x['actual_renamed_core_sha256'];pcs=sorted(int(k) for k,v in verified['decoded'].items() if v[1][0]=='call')
 if len(pcs)!=2:continue
 oldtext=bytes.fromhex(x['actual_native_text_hex']);assert sha(oldtext)==x['text_sha256']
 outer=x['binding']['spans']['outer'];helper=x['binding']['spans']['helper'];orig_outer=oldtext[outer['offset']:outer['offset']+outer['size']];helpertext=oldtext[helper['offset']:helper['offset']+helper['size']]
 for pc in pcs:
  word=struct.unpack_from('<I',oldtext,pc+1)[0];assert ask('call_check',len(oldtext),pc,word,oldtext[pc],helper['offset'])==1
  assert verified['decoded'][str(pc)][1][1]==helper['offset']
 pc0,pc1=[pc-outer['offset'] for pc in pcs];patched=bytes(ask('patch_byte',len(orig_outer),i,b,pc0,pc1,2) for i,b in enumerate(orig_outer))
 # Add an independently already-proved unused local function in alternating cases.
 callerdefs=[{'name':'outer','offset':0,'size':len(patched),'global':True}];callertext=patched
 if len(cases)%2==0:
  callerdefs.append({'name':'local_copy','offset':len(patched),'size':len(helpertext),'global':False});callertext+=helpertext
 rel=[{'offset':pc+1,'symbol':'helper','type':4,'addend':-4} for pc in (pc0,pc1)]
 caller,ca=serialize(callertext,callerdefs,['helper'],rel)
 helperobj,ha=serialize(helpertext,[{'name':'helper','offset':0,'size':len(helpertext),'global':True}],[],[])
 cp=D/(name+'-caller.o');hp=D/(name+'-helper.o');so=D/(name+'-joined.so');cp.write_bytes(caller);hp.write_bytes(helperobj)
 subprocess.run(['cc','-shared','-Wl,-z,noexecstack,-Bsymbolic','-o',str(so),str(cp),str(hp)],check=True,timeout=20)
 fs,lib=load(so,['outer','helper']);oa=ctypes.cast(fs['outer'],ctypes.c_void_p).value;haddr=ctypes.cast(fs['helper'],ctypes.c_void_p).value
 linked=ctypes.string_at(oa,len(orig_outer));assert ctypes.string_at(haddr,len(helpertext))==helpertext
 for pc in (pc0,pc1):assert linked[pc]==0xe8 and oa+pc+5+struct.unpack_from('<i',linked,pc+1)[0]==haddr
 assert all(linked[i]==b for i,b in enumerate(orig_outer) if not any(pc<i<=pc+4 for pc in (pc0,pc1)))
 if len(callerdefs)>1:
  try:getattr(lib,'local_copy')
  except AttributeError:pass
  else:raise AssertionError('private local escaped')
 factor=x['factor']
 for a,b,c in itertools.chain(itertools.product((0,1,1<<63,MASK),repeat=3),((rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(64))):
  out=ctypes.c_uint64();assert abi3(oa,a,b,c,ctypes.byref(out))==1 and out.value==((a*factor+b)*factor+c)&MASK
  out=ctypes.c_uint64();assert abi3(haddr,a,b,c,ctypes.byref(out))==1 and out.value==(a*factor+b)&MASK;calls+=2
 assert ctypes.string_at(oa,len(linked))==linked and ctypes.string_at(haddr,len(helpertext))==helpertext
 cases.append({'case':name,'prior_core_sha256':x['actual_renamed_core_sha256'],'caller_sha256':sha(caller),'helper_sha256':sha(helperobj),'joined_sha256':sha(so.read_bytes()),'actual_outer_linked_sha256':sha(linked),'actual_helper_linked_sha256':sha(helpertext),'both_resolved_calls_exact_target':True,'local_copy_included':len(callerdefs)>1,'caller_geometry':ca,'helper_geometry':ha})
for fn,args in [('symbol_rank3',(2,1,1,0,0)),('symbol_rank3',(2,4,0,0,0)),('undefined_byte',(2|(3<<8)|(10<<16),1,1,0)),('undefined_byte',(2|(1<<8)|(10<<16),1,0,0)),('container_byte',(1,3,1|(16<<24)|(5<<32),0)),('rela_byte',(2,10,1,4,0))]:assert ask(fn,*args)==MASK;invalid+=1
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
r={'schema':'hepta.audit.native-x64-undefined-pure-link-elf.v1','actual_container_core_sha256':p.sha256,'actual_container_object_sha256':sha((D/'container.o').read_bytes()),'actual_exact_source_machine_parent':'16fe115dffc3d32fa51964b5e355ae5660e8b4f6','prior_generate_sha256':sha((R/'output/generate.json').read_bytes()),'actual_native_queries':counts,'actual_two_object_link_cases':len(cases),'actual_native_stock_equal_objects':2*len(cases),'actual_resolved_external_pure_calls':2*len(cases),'actual_mixed_local_global_undefined_cases':sum(c['local_copy_included'] for c in cases),'actual_target_abi_calls':calls,'actual_native_invalid_controls':invalid,'actual_cases':cases,'scope':'separate pure function undefined STB_GLOBAL STT_NOTYPE ELF records, explicit PLT32 to separately native-serialized pure user helper object; actual Bsymbolic link and exact destination, no libc/syscall/external service or ordinary default/admission/production.'}
(D/'ACTUAL.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in r.items() if k!='actual_cases'},sort_keys=True))
