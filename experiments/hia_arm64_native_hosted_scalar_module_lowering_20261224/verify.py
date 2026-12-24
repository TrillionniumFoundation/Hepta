"""Whole native module name resolution, text and geometry; stock container comparison."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ctypes,gzip,hashlib,json,os,struct,subprocess,sys
from pathlib import Path
from custody import source_guard,owner_guard
R,D=map(lambda x:Path(x).resolve(),sys.argv[1:3]);ident=source_guard(R)
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_arm64_scalar_module import _admit,emit_arm64_scalar_module_object,Arm64ScalarModuleRejected
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_machine_aarch64_macho import write_macho_object
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda x:hashlib.sha256(x).hexdigest()
TYPES={'u8':8,'u32':32,'u64':64,'usize':65}
OPS={'const':1,'int.add.wrap':2,'int.sub.wrap':3,'int.mul.wrap':4,'int.cast':5}
TARGETS=('arm64-apple-macos13','aarch64-linux-android')
ABI=0xfffffffd;MAGIC=int.from_bytes(b'HIAMODL1','little');OUT=65792
def slot(s):
 b=s.encode('ascii');assert len(b)<=128;return len(b),b.ljust(128,b'\0')
def pack(program):
 # Verified Core fields only. No name resolution, slots, frame, text length,
 # instruction commands, register or output symbol position computed here.
 checked,functions=_admit(program);packet=bytearray(struct.pack('<8Q',MAGIC,len(functions),0,0,0,0,0,0))
 for f in functions:
  b=f['blocks'][0];pn=len(b['params']);on=len(b['ops']);nl,ns=slot(f['name']);rn,rs=slot(b['term']['values'][0])
  packet+=struct.pack('<8Q',pn,on,TYPES[f['returns'][0]],nl,rn,0,0,0)+ns+rs
  def row(k,typ,v,d,a='',z=''):
   dn,ds=slot(d);an,ass=slot(a);zn,zs=slot(z)
   return struct.pack('<6Q',k,TYPES[typ],v,dn,an,zn)+ds+ass+zs
  for p in b['params']:packet+=row(0,p['type'],0,p['name'])
  for op in b['ops']:
   k=OPS[op['op']];out=op['out'][0];args=op['args'];packet+=row(k,out['type'],op['attrs']['value'] if k==1 else 0,out['name'],*(args))
 return bytes(packet),checked
def synthetic(name,params,ops,ret,typ):
 return {'name':name,'params':params,'returns':[typ],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':ops,'term':{'op':'ret','values':[ret]}}]}
def op(k,t,name,args=(),attrs=None):return {'op':k,'args':list(args),'out':[{'name':name,'type':t}],'attrs':attrs or {}}
def p(name,t):return {'name':name,'type':t}
def module(name,fs):return verify_program({'schema':'hepta.hia.program.v8','module':name,'exports':[f['name'] for f in fs],'functions':fs})
cases={'stock':assemble_program((R/'tests/fixtures/hia_host_region/scalars.hepta').read_bytes())}
from tools.qualify_hia_macos_arm64_scalar import fixtures as old_fixtures
old=old_fixtures();assert len(old)==11
for row in old:cases['legacy_'+row['name']]=verify_program(row['document'])
# Every ordered cast pair, all wrapping arithmetic widths and mixed MOVK halves.
fs=[]
for dest in TYPES:
 for origin in TYPES:
  name='cast_'+origin+'_'+dest
  fs.append(synthetic(name,[p('a',origin)],[op('int.cast',dest,'v',['a'],{'mode':'wrap'})],'v',dest))
for i in range(0,len(fs),8):cases['cast_pairs_'+str(i)]=module('cast_pairs_'+str(i),fs[i:i+8])
fs=[]
for t in TYPES:
 for high in (False,True):
  width=64 if t=='usize' else TYPES[t]
  a=0xf00d0000cafe1234&((1<<width)-1) if high else 0
  ops=[op('const',t,'k',attrs={'value':a}),op('int.add.wrap',t,'x',['a','k']),op('int.sub.wrap',t,'y',['x','b']),op('int.mul.wrap',t,'z',['y','a'])]
  fs.append(synthetic('arith_'+t+str(int(high)),[p('a',t),p('b',t)],ops,'z',t))
cases['arith8']=module('arith8',fs)
# 8 leaves, full six parameters and 64 operations; deliberately reverse names
# and 128-byte lexical identifiers to check original symbol geometry.
fs=[]
for i,t in enumerate(list(TYPES)*2):
 pp=[p('p'+str(j),t) for j in range(6)]
 ops=[];last='p0'
 for j in range(64):
  d='v'+str(j)
  if j%4==0:ops.append(op('const',t,d,attrs={'value':((1<<min(TYPES[t],64))-1)^(j&255)}))
  else:ops.append(op(('int.add.wrap','int.sub.wrap','int.mul.wrap')[j%4-1],t,d,[last,'p'+str(j%6)]))
  last=d
 fs.append(synthetic(('f'+str(7-i)+'_').ljust(128,'A'),pp,ops,last,t))
cases['max8']=module('max8',fs)
cases['edge0']=module('edge0',[synthetic('nullary',[],[op('const','u64','v',attrs={'value':0xffff00000000ffff})],'v','u64'),synthetic('id',[p('A'*128,'u8')],[],'A'*128,'u8')])
src=(D/'module_lower.hepta').read_bytes();pr=assemble_program(src);owner_guard();obj=emit_program_machine(pr,foreign_buffer_exports=(('f0',1<<20),));assert obj.object_bytes==emit_program_machine(pr,foreign_buffer_exports=(('f0',1<<20),)).object_bytes
(D/'native.x64.o').write_bytes(obj.object_bytes);subprocess.run(['cc','-shared','-Wl,-z,noexecstack,-z,relro,-z,now','-o',str(D/'native.so'),str(D/'native.x64.o')],check=True,timeout=20)
raw=(D/'native.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw
dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);f=dll.f0;f.argtypes=[ctypes.c_void_p,ctypes.c_uint64]*3;f.restype=ctypes.c_uint64
mapping=verify_loaded_symbols(fd,{'f0':f})
evidence=[];invalid=[]
def call(packet,expected=0,out=OUT,work=8):
 s=ctypes.create_string_buffer(packet,max(1,len(packet)));o=ctypes.create_string_buffer(b'\xa5'*out,out);w=ctypes.create_string_buffer(b'\x5a'*work,work)
 status=f(s,len(packet),o,out,w,work);assert status==expected and s.raw[:len(packet)]==packet
 if status!=0:
  assert o.raw==b'\xa5'*out and w.raw==b'\x5a'*work
  return {'actual_status':status,'output_sha256':sha(o.raw),'workspace_sha256':sha(w.raw),'input_unchanged':True,'output_bytes':out,'workspace_bytes':work}
 else:return o.raw,w.raw
for name,program in cases.items():
 packet,checked=pack(program);output,w=call(packet);again,ww=call(packet);assert output==again and w==ww
 fs=checked.as_dict()['functions'];n,textlen=struct.unpack_from('<2Q',output);assert n==len(fs) and 0<textlen<=65536 and textlen%4==0 and w==struct.pack('<Q',256+textlen)
 assert output[16+24*n:256]==b'\xa5'*(240-24*n) and output[256+textlen:]==b'\xa5'*(OUT-256-textlen)
 text=output[256:256+textlen];symbols=[];frames={};cursor=0
 for i,fun in enumerate(fs):
  a,z,frame=struct.unpack_from('<3Q',output,16+24*i)
  assert a==cursor and 0<z<=2464 and z%4==0 and 16<=frame<=560 and frame%16==0
  symbols.append({'name':fun['name'],'offset':a,'size':z,'global':True});frames[fun['name']]=frame;cursor+=z
 assert cursor==textlen
 rows=[]
 for target in TARGETS:
  native=write_macho_object(text,symbols,[],platform='macos') if target==TARGETS[0] else write_elf_object(text,symbols,[])
  stock,receipt=emit_arm64_scalar_module_object(checked,target=target)
  assert native==stock and frames==receipt['frame_bytes_by_export'] and textlen==receipt['text_bytes'] and sha(text)==receipt['text_sha256']
  independent,bound=bind_arm64_scalar_module_object(native,tuple(x['name'] for x in symbols),target)
  assert independent==text and bound==receipt['object_binding']
  rows.append({'target':target,'sha256':sha(native),'bytes':len(native),'object_hex':native.hex(),'binding':bound})
 evidence.append({'name':name,'core_hex':checked.canonical_bytes.hex(),'core_sha256':checked.sha256,'packet_hex':packet.hex(),'packet_sha256':sha(packet),'text_hex':text.hex(),'text_sha256':sha(text),'output_prefix_hex':output[:256+textlen].hex(),'frames':frames,'symbols':symbols,'stock_exact_objects':rows,'repeat_identical':True})
# Exhaustive focused malformed transport controls; second function corrupt
# after valid first to prove complete preflight before any output write.
packet,_=pack(cases['stock'])
def mutate(label,at,v):
 q=bytearray(packet);struct.pack_into('<Q',q,at,v);invalid.append({'name':label,'packet_hex':q.hex(),'expected':ABI,**call(bytes(q),ABI)})
for label,at,v in [('magic',0,0),('zero_count',8,0),('nine_count',8,9),('reserved_header',16,1),('parameter7',64,7),('operation65',72,65),('u16',80,16),('namelong',88,129),('return0',96,0),('reserved_fn',104,1),('param_opcode',384,1),('param_type',392,16),('param_value',400,7),('param_padding',384+48+8,1),('arith_opcode',384+864,6),('arith_type',384+864+8,8),('arity_left0',384+864+32,0),('arity_right0',384+864+40,0)]:
 mutate(label,at,v)
p0,n0=struct.unpack_from('<2Q',packet,64);first_size=320+432*(p0+n0);second=64+first_size;assert (p0,n0)==(2,1) and struct.unpack_from('<2Q',packet,second)==(2,3)
for label,at,v in [('second_type',second+16,16),('second_paramcount',second,7),('second_reserved',second+40,1),('second_bad_cast_right',second+320+2*432+40,1)]:
 mutate(label,at,v)
for label,q in [('truncated',packet[:-1]),('trailing',packet+b'\0')]:
 invalid.append({'name':label,'packet_hex':q.hex(),'expected':ABI,**call(q,ABI)})
# Exact duplicate name of first export inserted into second validates whole-module
# preflight. Original source order is taken from the admitted packet, not sorted.
q=bytearray(packet);fnl=struct.unpack_from('<Q',q,64+24)[0];struct.pack_into('<Q',q,second+24,fnl);q[second+64:second+192]=q[64+64:64+192];invalid.append({'name':'duplicate_export_second','packet_hex':q.hex(),'expected':ABI,**call(bytes(q),ABI)})
q=bytearray(packet);q[64+64]=95;q[64+65]=95;invalid.append({'name':'reserved_export_prefix','packet_hex':q.hex(),'expected':ABI,**call(bytes(q),ABI)})
for label,out,work in [('short_output',OUT-1,8),('wrong_workspace',OUT,7)]:
 invalid.append({'name':label,'packet_hex':packet.hex(),'expected':ABI,**call(packet,ABI,out,work)})
# Host semantic admission remains exact and independent.
bad=cases['stock'].as_dict();bad['exports']=[bad['functions'][0]['name']]
try:pack(verify_program(bad))
except Arm64ScalarModuleRejected:pass
else:raise AssertionError('hidden function should refuse')
assert verify_loaded_symbols(fd,{'f0':f})==mapping and os.pread(fd,len(raw)+1,0)==raw;owner_guard();assert source_guard(R)==ident
report={'source_identity':ident,'native_source_sha256':sha(src),'native_core_sha256':pr.sha256,'native_object_sha256':sha(obj.object_bytes),'native_linked_sha256':sha(raw),'actual_module_calls':2*len(evidence)+len(invalid),'module_profiles':len(evidence),'accepted_functions':sum(len(x['symbols']) for x in evidence),'actual_stock_exact_objects':2*len(evidence),'invalid_no_write':len(invalid),'semantic_host_refusal':1,'actual_native_modules':evidence,'actual_refusals':invalid,'hosted_container_only':True,'target_execution':False,'production':False}
(D/'REPORT.json.gz').write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0))
print(json.dumps({k:v for k,v in report.items() if k not in ('actual_native_modules','actual_refusals')},sort_keys=True))
