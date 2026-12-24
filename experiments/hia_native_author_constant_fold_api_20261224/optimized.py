"""Actual runtime safety guards must remain active under optimized Python."""
import sys,json,hashlib
from pathlib import Path
D=Path(sys.argv[1]);sys.path.insert(0,str(D/'overlay'))
if __debug__:raise SystemExit('expected optimized Python for this control')
from hepta.hia_author_constant_fold_frame import frame,apply
from hepta.hia_author_constant_fold_native import _admit
refused=[]
for label,call in [('frame_params17',lambda:frame({'params':[{}]*17,'ops':[]})),('result_extent',lambda:apply({'params':[],'ops':[]},[],[],b'')),('manifest_invalid_digest',lambda:_admit(D/'selection/manifest.json','x'*64)),('manifest_self_redigested_numeric_cold',lambda:_admit(D/'selection/bad-matching_current_cold.json',hashlib.sha256((D/'selection/bad-matching_current_cold.json').read_bytes()).hexdigest()))]:
 try:call()
 except ValueError as e:refused.append({'label':label,'message':str(e)})
 else:raise SystemExit('unexpected acceptance '+label)
print(json.dumps({'optimized_python':not __debug__,'refusals':refused},sort_keys=True))
