"""Actual untouched old semantic verifier entry points refuse the new source/target."""
import json,sys
from pathlib import Path
from hepta.hia_x64_acyclic_branch_validation import validate_x64_acyclic_branch_object
from hepta.hia_x64_scaled_affine_validation import validate_x64_scaled_affine_object
from hepta.hia_x64_scalar_leaf_module_validation import validate_x64_leaf_module_object
p=Path(sys.argv[1]);raw=(p/'parity.core.json').read_bytes();obj=(p/'parity.o').read_bytes();rows=[]
for f in (validate_x64_acyclic_branch_object,validate_x64_scaled_affine_object,validate_x64_leaf_module_object):
 r=f(raw,obj);assert not r.get('ok');rows.append({'api':f.__name__,'status':r.get('status'),'error':r.get('error'),'ok':r.get('ok')})
(p/'old-checker-refusals.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
