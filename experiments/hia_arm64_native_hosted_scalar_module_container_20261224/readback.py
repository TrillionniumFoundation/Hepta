"""Independent persisted exact prior actual text/native output/container readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,json,hashlib,struct,sys
from pathlib import Path
from custody import source_guard
R,D,P=map(Path,sys.argv[1:4]);ident=source_guard(R)
from hepta.hia_program import verify_program
from hepta.hia_arm64_scalar_module import emit_arm64_scalar_module_object
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
sha=lambda b:hashlib.sha256(b).hexdigest()
prior_raw=gzip.decompress(P.read_bytes());assert sha(prior_raw)=='a40440f54ac48176fd246b00821a425a211948b040f769b12846c067144ded08';p=json.loads(prior_raw);old={x['name']:x for x in p['actual_native_modules']}
raw=gzip.decompress((D/'REPORT.json.gz').read_bytes());r=json.loads(raw);assert r['source_identity']==ident and r['prior_report_sha256']==sha(prior_raw)
assert len(r['objects'])==34 and len(old)==17;seen=set();exports=0
for x in r['objects']:
 key=(x['name'],x['target']);assert key not in seen;seen.add(key)
 o=old[x['name']];b=bytes.fromhex(x['input_hex']);assert sha(b)==x['input_sha256'];h=struct.unpack_from('<8Q',b);magic,cmd,n,align,tl,names,z,q=h
 assert (magic,cmd,n,align,z,q)==(int.from_bytes(b'HIAMODO1','little'),{'aarch64-linux-android':1,'arm64-apple-macos13':2}[x['target']],len(o['symbols']),16,0,0)
 origin=bytes.fromhex(o['output_prefix_hex']);assert origin[256:]==bytes.fromhex(o['text_hex']);assert tl==len(origin)-256 and sha(origin[256:])==x['prior_actual_text_sha256']==o['text_sha256']
 pos=64+24*n;cursor=0
 for i,sym in enumerate(o['symbols']):
  k,size,off=struct.unpack_from('<3Q',b,64+24*i);assert b[pos:pos+k].decode()==sym['name'] and size==sym['size'] and off==cursor==sym['offset'];pos+=k;cursor+=size
  assert struct.unpack_from('<3Q',origin,16+24*i)==(off,size,o['frames'][sym['name']])
 assert pos==64+24*n+names and b[pos:]==origin[256:] and cursor==tl
 val=bytes.fromhex(x['actual_object_hex']);assert sha(val)==x['actual_object_sha256'] and len(val)==x['actual_object_bytes']
 original=next(v for v in o['stock_exact_objects'] if v['target']==x['target']);assert val==bytes.fromhex(original['object_hex'])
 c=verify_program(bytes.fromhex(o['core_hex']));assert c.sha256==x['prior_core_sha256'];stock,receipt=emit_arm64_scalar_module_object(c,target=x['target']);assert stock==val and receipt['frame_bytes_by_export']==o['frames']
 text,binding=bind_arm64_scalar_module_object(val,tuple(s['name'] for s in o['symbols']),x['target']);assert text==origin[256:] and binding==original['binding']==x['independent_binding']
 exports+=n
for q in r['refusals']:
 assert q['actual_status']==0xfffffffd and q['input_unchanged'] and q['output_sha256']==sha(b'\xa5'*q['output_bytes']) and q['workspace_sha256']==sha(b'\x5a'*q['workspace_bytes'])
assert source_guard(R)==ident
print(json.dumps({'native_container_objects':len(seen),'actual_symbol_rows_rechecked':exports,'transactional_refusals':len(r['refusals']),'report_sha256':sha(raw),'prior_report_sha256':sha(prior_raw),'target_execution':False},sort_keys=True))
