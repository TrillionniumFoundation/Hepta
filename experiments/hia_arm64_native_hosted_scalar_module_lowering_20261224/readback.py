"""Separate persisted evidence recheck against stock whole module and independent binder."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,json,hashlib,sys,struct
from pathlib import Path
from custody import source_guard
R,D=map(Path,sys.argv[1:3]);ident=source_guard(R)
from hepta.hia_program import verify_program
from hepta.hia_arm64_scalar_module import emit_arm64_scalar_module_object
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=gzip.decompress((D/'REPORT.json.gz').read_bytes());r=json.loads(raw);assert r['source_identity']==ident
TYPES={'u8':8,'u32':32,'u64':64,'usize':65};OPS={'const':1,'int.add.wrap':2,'int.sub.wrap':3,'int.mul.wrap':4,'int.cast':5}
nrows=0
for row in r['actual_native_modules']:
 c=verify_program(bytes.fromhex(row['core_hex']));assert c.sha256==row['core_sha256'];fs=c.as_dict()['functions'];b=bytes.fromhex(row['packet_hex']);assert sha(b)==row['packet_sha256']
 h=struct.unpack_from('<8Q',b);assert h==(int.from_bytes(b'HIAMODL1','little'),len(fs),0,0,0,0,0,0)
 pos=64;text=bytes.fromhex(row['text_hex']);assert sha(text)==row['text_sha256'];prefix=bytes.fromhex(row['output_prefix_hex']);assert prefix[256:]==text and struct.unpack_from('<2Q',prefix)==(len(fs),len(text))
 offset=0
 for i,fun in enumerate(fs):
  blk=fun['blocks'][0];pn=len(blk['params']);on=len(blk['ops'])
  p,o,rt,nl,rn,x,y,z=struct.unpack_from('<8Q',b,pos);assert (p,o,rt,x,y,z)==(pn,on,TYPES[fun['returns'][0]],0,0,0)
  def name(outer,size):
   n=b[outer:outer+size];assert b[outer+size:outer+128]==bytes(128-size);return n.decode()
  assert name(pos+64,nl)==fun['name'] and name(pos+192,rn)==blk['term']['values'][0]
  pos+=320
  for j in range(pn+on):
   k,t,v,dn,an,bn=struct.unpack_from('<6Q',b,pos);d,a,bb=name(pos+48,dn),name(pos+176,an),name(pos+304,bn)
   if j<pn:
    pp=blk['params'][j];assert (k,t,v,d,a,bb)==(0,TYPES[pp['type']],0,pp['name'],'','')
   else:
    op=blk['ops'][j-pn];out=op['out'][0];args=op['args']+['']*(2-len(op['args']));assert (k,t,v,d,a,bb)==(OPS[op['op']],TYPES[out['type']],op['attrs']['value'] if op['op']=='const' else 0,out['name'],*args)
   pos+=432;nrows+=1
  off,z,frame=struct.unpack_from('<3Q',prefix,16+24*i);assert off==offset and frame==(8*(pn+on)+15)&-16
  assert row['symbols'][i]=={'name':fun['name'],'offset':off,'size':z,'global':True} and row['frames'][fun['name']]==frame;offset+=z
 assert offset==len(text) and pos==len(b) and prefix[16+24*len(fs):256]==b'\xa5'*(240-24*len(fs))
 for o in row['stock_exact_objects']:
  x=bytes.fromhex(o['object_hex']);assert sha(x)==o['sha256'] and len(x)==o['bytes']
  stock,rc=emit_arm64_scalar_module_object(c,target=o['target']);assert stock==x and rc['frame_bytes_by_export']==row['frames']
  actual,bound=bind_arm64_scalar_module_object(x,tuple(f['name'] for f in fs),o['target']);assert actual==text and bound==o['binding']==rc['object_binding']
for q in r['actual_refusals']:
 assert q['expected']==q['actual_status']==0xfffffffd and q['input_unchanged'] and q['output_sha256']==sha(b'\xa5'*q['output_bytes']) and q['workspace_sha256']==sha(b'\x5a'*q['workspace_bytes'])
assert source_guard(R)==ident
print(json.dumps({'whole_modules':len(r['actual_native_modules']),'marshaled_raw_rows':nrows,'stock_objects':r['actual_stock_exact_objects'],'no_write_refusals':len(r['actual_refusals']),'report_sha256':sha(raw),'target_execution':False},sort_keys=True))
