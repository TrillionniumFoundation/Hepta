from pathlib import Path
import ctypes,json,hashlib,struct,subprocess,sys
import z3
CORE,D,OLD,ALIAS=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'elf_alias.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'container.o').read_bytes()
lib=ctypes.CDLL(str((D/'container.so').resolve()));f={}
for name,n in [('container_byte',5),('offset_step',3),('str_step',3),('symbol_byte',6),('name_emit',3)]:
 fun=getattr(lib,name);fun.argtypes=[ctypes.c_uint64]*n;fun.restype=ctypes.c_uint64;f[name]=fun
queries={n:0 for n in f}
def ask(name,*args):queries[name]+=1;return f[name](*args)
old=json.loads((OLD/'SIMPLIFY.json').read_bytes());alias=json.loads((ALIAS/'COMBINED.json').read_bytes());assert alias['input_simplified_sha256']==sha((OLD/'SIMPLIFY.json').read_bytes())
codes=[bytes.fromhex(r['actual_code']) for r in old['cases']];rows=alias['cases'];assert len(rows)==len(codes)==373
text=bytearray();offsets={};records=[]
for i,(row,b) in enumerate(zip(rows,codes)):
 j=row['representative'];assert j<=i and codes[j]==b and row['code_sha256']==sha(b)
 if i==j:
  offsets[j]=len(text);end=ask('offset_step',16384,len(text),len(b));text+=b;assert end==len(text)
 offset=offsets[j];assert text[offset:offset+len(b)]==b;records.append((row['name'],offset,len(b),j))
assert len(text)==1263 and len(offsets)==123;records.sort(key=lambda r:r[0].encode())
limit=1+sum(len(r[0])+1 for r in records);strings=bytearray(1);nameoffs=[]
for name,_,_,_ in records:
 nm=name.encode();nameoffs.append(len(strings));end=ask('str_step',limit,len(strings),len(nm))
 for k,b in enumerate(nm):strings.append(ask('name_emit',len(nm),k,b))
 strings.append(ask('name_emit',len(nm),len(nm),256));assert end==len(strings)
assert len(strings)==limit
N=len(records);T=len(text);L=len(strings);length=ask('container_byte',T,N,L,16,0);output=bytearray()
for pos in range(1,length+1):
 v=ask('container_byte',T,N,L,16,pos);tag=v>>32
 if tag==0:b=v
 elif tag==1:b=text[v&0xffffffff]
 elif tag==2:
  i=(v>>16)&65535;q=v&65535;n,off,size,_=records[i];ctrl=N|(i<<10)|(L<<20);b=ask('symbol_byte',ctrl,T,off,size,nameoffs[i],q)
 elif tag==3:b=strings[v&0xffffffff]
 else:raise AssertionError(tag)
 assert b<=255;output.append(b)
assert ask('container_byte',T,N,L,16,length+1)==M
actual=bytes(output)
# Independent explicit ELF64 struct reference for a detached profile in which
# equal code spans may be shared. Ordinary reference writer remains untouched.
align=lambda n:(n+7)&-8
symoff=align(64+T);symbols=bytearray(24)+struct.pack('<IBBHQQ',0,3,0,1,0,0)
for (name,off,size,_),no in zip(records,nameoffs):symbols+=struct.pack('<IBBHQQ',no,18,0,1,off,size)
stroff=symoff+len(symbols);shstroff=stroff+L;shstr=b'\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0';note=shstroff+len(shstr);shoff=align(note)
ident=b'\x7fELF\x02\x01\x01'+bytes(9);header=ident+struct.pack('<HHIQQQIHHHHHH',1,62,1,0,0,shoff,0,64,0,0,64,7,5)
section=lambda name,ty,flags,off,size,link,info,al,ent:struct.pack('<IIQQQQIIQQ',name,ty,flags,0,off,size,link,info,al,ent)
sections=bytes(64)+section(1,1,6,64,T,0,0,16,0)+section(7,4,0,symoff,0,3,1,8,24)+section(18,2,0,symoff,len(symbols),4,2,8,24)+section(26,3,0,stroff,L,0,0,1,0)+section(34,3,0,shstroff,60,0,0,1,0)+section(44,1,0,note,0,0,0,1,0)
ref=header+text+bytes(symoff-64-T)+symbols+strings+shstr+bytes(shoff-note)+sections;assert actual==ref
(D/'ALIASES.o').write_bytes(actual);readelf=subprocess.check_output(['readelf','-W','-h','-S','-s',str(D/'ALIASES.o')],text=True);assert all(n in readelf for n,_,_,_ in records);(D/'READELF.txt').write_text(readelf)
subprocess.run(['gcc','-shared','-o',str(D/'alias.so'),str(D/'ALIASES.o')],check=True)
dll=ctypes.CDLL(str((D/'alias.so').resolve()));ptrs={}
for n,off,size,j in records:
 ptr=ctypes.cast(getattr(dll,n),ctypes.c_void_p).value;assert ctypes.string_at(ptr,size)==text[off:off+size]
 ptrs[n]=ptr
assert len(set(ptrs.values()))==123
bias=ptrs[records[0][0]]-records[0][1];assert all(ptrs[n]==bias+off for n,off,_,_ in records)
# Field isolation for count/index/strings and geometry, all bounded inputs.
v=[z3.BitVec('f'+str(i),64) for i in range(3)];packed=v[0]|v[1]<<10|v[2]<<20;proof=[]
for i,(start,width) in enumerate([(0,10),(10,10),(20,17)]):
 s=z3.Solver();s.add(*[z3.ULE(x,(1<<w)-1) for x,w in zip(v,(10,10,17))],(z3.LShR(packed,start)&((1<<width)-1))!=v[i]);assert s.check()==z3.unsat;proof.append(sha(s.to_smt2().encode()))
t,n,l=z3.Ints('text count strings');sym=8*((64+t+7)/8);sh=8*((sym+24*(n+2)+l+60+7)/8);end=sh+448;s=z3.Solver();s.add(t>=1,t<=16384,n>=1,n<=512,l>=1+2*n,l<=1+129*n,z3.Or(sym<64+t,sym>=72+t,sh<sym+24*(n+2)+l+60,end>=2**32));assert s.check()==z3.unsat;proof.append(sha(s.to_smt2().encode()))
bad=[('container_byte',(0,N,L,16,0)),('container_byte',(T,513,L,16,0)),('container_byte',(T,N,1+129*N+1,16,0)),('symbol_byte',(N|(N<<10)|(L<<20),T,0,4,1,0)),('symbol_byte',(N|(L<<20),T,T,1,1,0)),('str_step',(66050,1,1)),('name_emit',(13,0,45))]
for name,args in bad:assert ask(name,*args)==M
report={'schema':'hepta.audit.detached-native-elf-contextual-portfolio.v1','actual_native_source_core':p.sha256,'actual_native_container_object_sha256':sha((D/'container.o').read_bytes()),'actual_full_elf_sha256':sha(actual),'elf_bytes':len(actual),'actual_linked_dso_sha256':sha((D/'alias.so').read_bytes()),'actual_unique_spans':len(set(ptrs.values())),'actual_public_symbols':N,'actual_linked_symbol_values':N,'actual_text_bytes':T,'actual_native_queries':queries,'actual_negative_controls':len(bad),'geometry_and_packing_unsat':proof,'scope':'distinct detached 512-symbol ELF geometry, known exact native alias spans, native HIA header and symbol bytes, host lexical order relay, independent full-object reference and loaded byte/address checks; ordinary nonoverlap route unchanged; no general link or Windows runtime','records':[{'name':n,'offset':o,'size':s,'representative':j} for n,o,s,j in records]}
(D/'ELF.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print({k:v for k,v in report.items() if k!='records'})
