import json,sys
from pathlib import Path
from hepta.hia_x64_acyclic_branch_validation import validate_x64_acyclic_branch_object
from hepta.hia_x64_scaled_affine_validation import validate_x64_scaled_affine_object
from hepta.hia_x64_scalar_leaf_module_validation import validate_x64_leaf_module_object
p=Path(sys.argv[1]);rows=[]
for label in ('factor17-forward','factor17-backward','factor128-forward','factor128-backward'):
 c=(p/(label+'.core.json')).read_bytes();o=(p/(label+'.o')).read_bytes()
 for f in (validate_x64_acyclic_branch_object,validate_x64_scaled_affine_object,validate_x64_leaf_module_object):
  r=f(c,o);assert not r.get('ok');rows.append({'case':label,'api':f.__name__,'ok':r.get('ok'),'status':r.get('status'),'error':r.get('error')})
(p/'old-checker-refusals.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
# Preexisting actual tag3 HIA encoder remains untouched and refuses new tail op/tag.
import ctypes,hashlib
old=Path(sys.argv[2]).resolve();meta=json.loads((old/'generate.json').read_bytes());f=old/'encoder.so';digest=hashlib.sha256(f.read_bytes()).hexdigest();assert digest==meta['encoder_linked_sha256'];fn=ctypes.CDLL(str(f)).encode_call;fn.argtypes=[ctypes.c_uint64]*6;fn.restype=ctypes.c_uint64
raw=[]
for packet in ((3,8,0,0,10,30),(4,8,0,0,10,15),(3,7,0,0,10,15),(4,7,0,0,10,30)):
 r=fn(*packet);assert r==0;raw.append({'old_native_tag3_packet':packet,'actual_result':r,'refused':True})
(p/'old-native-tag3-refusals.json').write_text(json.dumps({'old_encoder_linked_sha256':digest,'observations':raw},sort_keys=True,indent=2)+'\n')
