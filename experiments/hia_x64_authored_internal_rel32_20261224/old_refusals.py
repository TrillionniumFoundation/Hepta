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
