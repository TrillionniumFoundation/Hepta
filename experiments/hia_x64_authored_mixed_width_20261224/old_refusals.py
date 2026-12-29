from pathlib import Path
import json,sys
from hepta.hia_x64_acyclic_branch_validation import validate_x64_acyclic_branch_object
from hepta.hia_x64_scaled_affine_validation import validate_x64_scaled_affine_object
from hepta.hia_x64_scalar_leaf_module_validation import validate_x64_leaf_module_object
p=Path(sys.argv[1]);rs=[]
for label in ('lt','ge'):
 c=(p/(label+'.core.json')).read_bytes();o=(p/(label+'.o')).read_bytes()
 for f in (validate_x64_acyclic_branch_object,validate_x64_scaled_affine_object,validate_x64_leaf_module_object):
  r=f(c,o);assert not r.get('ok');rs.append({'case':label,'api':f.__name__,'status':r.get('status'),'error':r.get('error'),'ok':r.get('ok')})
(p/'old-checker-refusals.json').write_text(json.dumps(rs,sort_keys=True,indent=2)+'\n')
