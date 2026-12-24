"""Actual native container bytes from exact prior #1849 native production receipts."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ctypes,gzip,hashlib,json,os,struct,subprocess,sys
from pathlib import Path
from custody import source_guard,owner_guard
R,D,PRIOR=map(lambda x:Path(x).resolve(),sys.argv[1:4]);ident=source_guard(R)
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_arm64_scalar_module import emit_arm64_scalar_module_object
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
MAGIC=int.from_bytes(b'HIAMODO1','little');ABI=0xfffffffd;OUT=65544
TARGETS={'aarch64-linux-android':1,'arm64-apple-macos13':2}
prior_compressed=PRIOR.read_bytes();prior_raw=gzip.decompress(prior_compressed);assert sha(prior_raw)=='a40440f54ac48176fd246b00821a425a211948b040f769b12846c067144ded08'
p=json.loads(prior_raw);assert p['native_source_sha256']=='e2f2c8fd7b39d713c23bd83b2a101e0ce925aad0574873c7e9ae38fa5100b1f7' and p['native_core_sha256']=='f8d87cc2beb84891b46961e97b8f0c3ff3937baf9219a0255915be9d23ef4cb4' and p['native_object_sha256']=='42ffb9f8fb9116cc0a52d9a8453d74ecf2361e713c7fbc815f2c5e288b0642f7' and p['module_profiles']==17 and p['accepted_functions']==47
src=(D/'container.hepta').read_bytes();program=assemble_program(src);owner_guard()
image=emit_program_machine(program,foreign_buffer_exports=(('f0',1<<20),));assert image.object_bytes==emit_program_machine(program,foreign_buffer_exports=(('f0',1<<20),)).object_bytes
(D/'native.x64.o').write_bytes(image.object_bytes)
subprocess.run(['cc','-shared','-Wl,-z,noexecstack,-z,relro,-z,now','-o',str(D/'native.so'),str(D/'native.x64.o')],check=True,timeout=20)
raw=(D/'native.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw
dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);f=dll.f0;f.argtypes=[ctypes.c_void_p,ctypes.c_uint64]*3;f.restype=ctypes.c_uint64
mapping=verify_loaded_symbols(fd,{'f0':f})
def call(packet,want=0,out=OUT,work=8):
 s=ctypes.create_string_buffer(packet,max(1,len(packet)));o=ctypes.create_string_buffer(b'\xa5'*out,out);w=ctypes.create_string_buffer(b'\x5a'*work,work)
 status=f(s,len(packet),o,out,w,work);assert status==want and s.raw[:len(packet)]==packet
 if want:
  assert o.raw==b'\xa5'*out and w.raw==b'\x5a'*work
  return {'actual_status':status,'output_bytes':out,'workspace_bytes':work,'output_sha256':sha(o.raw),'workspace_sha256':sha(w.raw),'input_unchanged':True}
 n=struct.unpack_from('<Q',o.raw)[0];assert 0<n<=65536 and w.raw==struct.pack('<Q',8+n) and o.raw[8+n:]==b'\xa5'*(out-8-n)
 return o.raw[8:8+n]
def packet(row,target):
 # ONLY exact prior actual native output, including native offsets and sizes;
 # original host text production is never invoked for input construction.
 raw=bytes.fromhex(row['output_prefix_hex']);text=raw[256:]
 assert text==bytes.fromhex(row['text_hex']) and sha(text)==row['text_sha256']
 n,tl=struct.unpack_from('<2Q',raw);assert n==len(row['symbols']) and tl==len(text)
 names=bytearray();records=bytearray();cursor=0
 for i,s in enumerate(row['symbols']):
  off,size,frame=struct.unpack_from('<3Q',raw,16+24*i);assert off==s['offset']==cursor and size==s['size'] and frame==row['frames'][s['name']] and s['global']
  name=s['name'].encode('ascii');names+=name;records+=struct.pack('<3Q',len(name),size,off);cursor+=size
 assert cursor==len(text)
 return struct.pack('<8Q',MAGIC,TARGETS[target],n,16,tl,len(names),0,0)+records+names+text
observed=[];controls=[]
for row in p['actual_native_modules']:
 for old in row['stock_exact_objects']:
  target=old['target'];packet_bytes=packet(row,target);native=call(packet_bytes);again=call(packet_bytes);assert native==again and sha(native)==old['sha256'] and native==bytes.fromhex(old['object_hex'])
  # Independent ordinary original hosted emitter is reference *after* native output.
  c=verify_program(bytes.fromhex(row['core_hex']));assert c.sha256==row['core_sha256']
  stock,receipt=emit_arm64_scalar_module_object(c,target=target);assert native==stock and receipt['frame_bytes_by_export']==row['frames']
  text,bound=bind_arm64_scalar_module_object(native,tuple(s['name'] for s in row['symbols']),target)
  assert text==bytes.fromhex(row['text_hex']) and bound==receipt['object_binding']==old['binding']
  observed.append({'name':row['name'],'target':target,'prior_core_sha256':row['core_sha256'],'prior_actual_text_sha256':row['text_sha256'],'input_hex':packet_bytes.hex(),'input_sha256':sha(packet_bytes),'actual_object_hex':native.hex(),'actual_object_sha256':sha(native),'actual_object_bytes':len(native),'independent_binding':bound,'repeat_identical':True})
# Transactional controls on both formats from the exact actual two-export packet,
# including later named entry, geometry and total length corruptions.
row=p['actual_native_modules'][0];assert row['name']=='stock' and len(row['symbols'])==2
for target in TARGETS:
 b=packet(row,target);nl=struct.unpack_from('<Q',b,64)[0];second=88;name_start=64+48
 def bad(label,q,out=OUT,work=8):
  controls.append({'name':label,'target':target,'packet_hex':q.hex(),**call(q,ABI,out,work)})
 def mutate(label,at,v):
  q=bytearray(b);struct.pack_into('<Q',q,at,v);bad(label,bytes(q))
 for label,at,v in [('magic',0,0),('unknown_target',8,3),('no_symbols',16,0),('nine_symbols',16,9),('non_hosted_alignment',24,32),('zero_text',32,0),('misaligned_text',32,5),('text_over_original_module_bound',32,19716),('namebytes0',40,0),('reserved_header',48,1),('reserved_header2',56,1),('empty_name',64,0),('long_name',64,129),('zero_leaf',72,0),('unaligned_leaf',72,5),('leaf_over_original_bound',72,2468),('first_offset',80,4),('second_offset_overlap',second+16,0),('second_leaf_overflow',second+8,2468),('second_name_overflow',second,129)]:
  mutate(label,at,v)
 q=bytearray(b);q[name_start]=48;bad('invalid_first_name',bytes(q))
 q=bytearray(b);q[name_start+nl]=48;bad('invalid_second_name',bytes(q))
 q=bytearray(b);q[name_start:name_start+2]=b'__';bad('reserved_prefix',bytes(q))
 # Preserve total length while constructing exact duplicate same-name descriptor.
 m=struct.unpack_from('<Q',b,second)[0];q=bytearray(b)
 # Duplicate name with altered length and exact packet extent (all text remains prior actual).
 q[name_start+nl:name_start+nl+m]=q[name_start:name_start+nl]
 struct.pack_into('<Q',q,second,nl);struct.pack_into('<Q',q,40,2*nl);bad('duplicate_second_name',bytes(q))
 bad('truncated',b[:-1]);bad('trailing',b+b'\0');bad('short_output',b,OUT-1);bad('short_workspace',b,OUT,7)
assert verify_loaded_symbols(fd,{'f0':f})==mapping and os.pread(fd,len(raw)+1,0)==raw;owner_guard();assert source_guard(R)==ident
report={'source_identity':ident,'prior_head':'6dde4bf44dc884598948ac33c81c27fad9656f27','prior_report_sha256':sha(prior_raw),'prior_report_gzip_sha256':sha(prior_compressed),'native_source_sha256':sha(src),'native_core_sha256':program.sha256,'native_object_sha256':sha(image.object_bytes),'native_linked_sha256':sha(raw),'modules':17,'functions':47,'actual_native_objects':len(observed),'positive_repeat_calls':2*len(observed),'actual_transactional_refusals':len(controls),'actual_native_calls':2*len(observed)+len(controls),'objects':observed,'refusals':controls,'actual_target_execution':False,'production':False,'default_owner_changed':False}
(D/'REPORT.json.gz').write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('objects','refusals')},sort_keys=True))
