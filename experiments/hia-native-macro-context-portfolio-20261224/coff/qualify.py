from pathlib import Path
import ctypes,json,hashlib,struct,subprocess,sys,random
import z3
CORE,D,OLD,ALIAS=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'coff_alias.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'container.o').read_bytes()
lib=ctypes.CDLL(str((D/'container.so').resolve()));f={}
for name,n in [('coff_byte',4),('offset_step',3),('str_step',2),('symbol_byte',6),('name_emit',3)]:
 fun=getattr(lib,name);fun.argtypes=[ctypes.c_uint64]*n;fun.restype=ctypes.c_uint64;f[name]=fun
queries={n:0 for n in f}
def ask(name,*args):queries[name]+=1;return f[name](*args)
old=json.loads((OLD/'SIMPLIFY.json').read_bytes());alias=json.loads((ALIAS/'COMBINED.json').read_bytes());assert alias['input_simplified_sha256']==sha((OLD/'SIMPLIFY.json').read_bytes())
codes=[bytes.fromhex(r['actual_code']) for r in old['cases']];rows=alias['cases'];assert len(rows)==len(codes)==373
text=bytearray();offsets={};records=[];strings=bytearray(bytes(4));nameoffs=[]
for i,(row,b) in enumerate(zip(rows,codes)):
 j=row['representative'];assert j<=i and codes[j]==b and row['code_sha256']==sha(b)
 if i==j:
  offsets[j]=len(text);end=ask('offset_step',16384,len(text),len(b));text+=b;assert end==len(text)
 offset=offsets[j];assert text[offset:offset+len(b)]==b;records.append((row['name'],offset,len(b),j))
 nm=row['name'].encode();nameoffs.append(0 if len(nm)<=8 else len(strings));end=ask('str_step',len(strings),len(nm))
 if len(nm)>8:
  for k,byte in enumerate(nm):strings.append(ask('name_emit',len(nm),k,byte))
  strings.append(ask('name_emit',len(nm),len(nm),256))
 assert end==len(strings)
assert len(text)==1263 and len(offsets)==123
def emit(text,records,strings,nameoffs):
 total=len(text);N=len(records);S=len(strings);length=ask('coff_byte',total,N,S,0);out=bytearray()
 for pos in range(1,length+1):
  v=ask('coff_byte',total,N,S,pos);tag=v>>32
  if tag==0:b=v
  elif tag==1:b=text[v&0xffffffff]
  elif tag==2:
   idx=(v>>16)&65535;q=v&65535;name,off,_,_=records[idx];nm=name.encode();b=ask('symbol_byte',total,off,len(nm),nameoffs[idx],S,q)
   if b>>32==4:b=ask('name_emit',len(nm),b&0xffffffff,nm[b&0xffffffff])
  elif tag==3:b=strings[v&0xffffffff]
  else:raise AssertionError(tag)
  assert b<=255;out.append(b)
 assert ask('coff_byte',total,N,S,length+1)==M
 return bytes(out)
actual=emit(text,records,strings,nameoffs)
# Independent generalized COFF struct reference, no native byte oracle.
st=bytearray(bytes(4));syms=bytearray()
for name,off,_,_ in records:
 nm=name.encode();field=nm.ljust(8,b'\0') if len(nm)<=8 else struct.pack('<II',0,len(st))
 if len(nm)>8:st+=nm+b'\0'
 syms+=struct.pack('<8sIhHBB',field,off,1,0x20,2,0)
struct.pack_into('<I',st,0,len(st));at=(60+len(text)+3)&-4
reference=struct.pack('<HHIIIHH',0x8664,1,0,at,len(records),0,0)+struct.pack('<8sIIIIIIHHI',b'.text\0\0\0',0,0,len(text),60,0,0,0,0,0x60500020)+text+bytes(at-60-len(text))+syms+st;assert actual==reference
(D/'ALIASES.obj').write_bytes(actual);objdump=subprocess.check_output(['objdump','-h','-t',str(D/'ALIASES.obj')],text=True);assert 'pe-x86-64' in objdump and all(n in objdump for n,_,_,_ in records);(D/'OBJDUMP.txt').write_text(objdump)
subprocess.run(['ld','-mi386pep','--entry=conditional_0','--subsystem','console','-o',str(D/'ALIASES.exe'),str(D/'ALIASES.obj')],check=True)
pe=(D/'ALIASES.exe').read_bytes();off=struct.unpack_from('<I',pe,0x3c)[0];assert pe[off:off+4]==b'PE\0\0';machine,N,_,_,_,opt,_=struct.unpack_from('<HHIIIHH',pe,off+4);assert machine==0x8664;oh=off+24;assert struct.unpack_from('<H',pe,oh)[0]==0x20b
entry=struct.unpack_from('<I',pe,oh+16)[0];sect=oh+opt;found=[]
for i in range(N):
 ns,vs,va,rs,ptr,*_=struct.unpack_from('<8sIIIIIIHHI',pe,sect+i*40)
 if ns.rstrip(b'\0')==b'.text':found.append((va,ptr,rs,vs))
assert len(found)==1;va,ptr,rs,vs=found[0];assert pe[ptr:ptr+len(text)]==text and entry==va+records[0][1]
nm=subprocess.check_output(['nm','-n',str(D/'ALIASES.exe')],text=True);actualsyms={v[-1]:int(v[0],16) for line in nm.splitlines() if len(v:=line.split())==3 and v[-1].startswith('conditional_')}
assert len(actualsyms)==373
bias=actualsyms[records[0][0]]-records[0][1]
assert all(actualsyms[n]==bias+offset for n,offset,_,_ in records)
# Abstract widened profile geometry, independent integer formula.
t,n,s=z3.Ints('text count strings');start=4*((60+t+3)/4);end=start+18*n+s
solver=z3.Solver();solver.add(t>=1,t<=16384,n>=1,n<=512,s>=4,s<=4+129*n,z3.Or(start<60+t,start>=64+t,end<=start,end>=2**32));assert solver.check()==z3.unsat
proof=sha(solver.to_smt2().encode())
controls=[('coff_byte',(0,373,len(strings),0)),('coff_byte',(1263,513,len(strings),0)),('coff_byte',(1263,373,4+129*373+1,0)),('symbol_byte',(1263,1263,13,4,len(strings),0)),('str_step',(66052,128)),('name_emit',(13,0,45))]
for name,args in controls:assert ask(name,*args)==M
report={'schema':'hepta.audit.detached-native-coff-contextual-portfolio.v1','actual_source_core':p.sha256,'actual_native_container_object_sha256':sha((D/'container.o').read_bytes()),'actual_full_coff_sha256':sha(actual),'coff_bytes':len(actual),'actual_static_pe_sha256':sha(pe),'actual_static_pe_text_bytes':len(text),'actual_unique_spans':len(offsets),'actual_public_symbols':len(records),'actual_linked_symbol_addresses':len(actualsyms),'actual_native_queries':queries,'actual_negative_controls':len(controls),'geometry_unsat_sha256':proof,'actual_windows_execution':False,'scope':'distinct detached COFF 512-symbol geometry, exact known pure machine-code alias spans, native HIA header and symbol bytes; independent full object and static PE linked text/symbol checks; no real Windows OS or ordinary/default gate change','records':[{'name':name,'offset':off,'size':size,'representative':rep} for name,off,size,rep in records]}
(D/'REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print({k:v for k,v in report.items() if k!='records'})
