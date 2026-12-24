"""Independent saved-object/PE readback; no target rerun."""
from pathlib import Path
import hashlib,json,struct,sys
D=Path(sys.argv[1]);report=json.loads((D/'ACTUAL.json').read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest();rows=[]
for r in report['actual_objects']:
 stem=r['source']+'-'+r['profile'];win=r['profile'].startswith('win');obj=(D/(stem+('.obj' if win else '.o'))).read_bytes();assert sha(obj)==r['native_object_sha256']
 so=(D/(stem+'.so')).read_bytes();assert sha(so)==r['linked_diagnostic_sha256']
 if win:
  machine,nsec,*_=struct.unpack_from('<HHIIIHH',obj,0);assert machine==0x8664;sec=struct.unpack_from('<8sIIIIIIHHI',obj,20);assert sec[0]==b'.text\0\0\0';code=obj[sec[4]:sec[4]+sec[3]]
  pe=(D/(stem+'.exe')).read_bytes();assert sha(pe)==r['actual_static_pe']['sha256'];off=struct.unpack_from('<I',pe,0x3c)[0];assert pe[:2]==b'MZ' and pe[off:off+4]==b'PE\0\0';hdr=struct.unpack_from('<HHIIIHH',pe,off+4);assert hdr[0]==0x8664;opt=off+24;assert struct.unpack_from('<H',pe,opt)[0]==0x20b;entry=struct.unpack_from('<I',pe,opt+16)[0]
  secs={}
  for i in range(hdr[1]):
   x=struct.unpack_from('<8sIIIIIIHHI',pe,opt+hdr[-2]+40*i);secs[x[0].rstrip(bytes(1)).decode()]=x
  t=secs['.text'];assert entry==t[2] and pe[t[4]:t[4]+len(code)]==code
  if r['profile']=='win_stack':
   p=secs['.pdata'];x=secs['.xdata'];pd=struct.unpack_from('<III',pe,p[4]);assert pd==(t[2],t[2]+len(code),x[2]) and list(pd)==r['actual_static_pe']['pdata'] and pe[x[4]:x[4]+8].hex()==r['actual_static_pe']['xdata_hex']
  result={'static_pe_sha256':sha(pe),'machine':hdr[0],'entry':entry,'exact_code':True}
 else:
  assert obj[:4]==b'\x7fELF';sh=struct.unpack_from('<Q',obj,40)[0];sec=struct.unpack_from('<IIQQQQIIQQ',obj,sh+64);assert sec[1]==1 and sec[2]==6;code=obj[sec[4]:sec[4]+sec[5]];result=None
 assert sha(code)==r['code_sha256'];rows.append({'source':r['source'],'profile':r['profile'],'object_sha256':sha(obj),'linked_sha256':sha(so),'code_sha256':sha(code),'static_pe_readback':result})
out={'schema':'hepta.audit.native-raw-crossabi-object-readback.v1','actual_saved_object_checks':len(rows),'actual_static_pe_checks':sum(x['static_pe_readback'] is not None for x in rows),'actual_static_leaf_pe_checks':sum(x['profile']=='win_register' for x in rows),'actual_static_frame_pe_checks':sum(x['profile']=='win_stack' for x in rows),'actual_rows':rows,'target_rerun':False}
(D/'READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print({k:v for k,v in out.items() if k!='actual_rows'})
