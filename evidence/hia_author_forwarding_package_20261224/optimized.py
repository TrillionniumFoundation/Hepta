"""Actual package runtime guard controls under optimized Python."""
import hashlib,json,sys,tempfile
from pathlib import Path
D,PKG=map(Path,sys.argv[1:3]);sys.path.insert(0,str(PKG));assertion_mode=sys.flags.optimize
if assertion_mode==0:raise SystemExit('expected actual optimized Python')
from hepta.hia_author_forwarding_frame import frame,apply
from hepta.hia_author_forwarding_native import _admit
manifest=D/'selection/manifest.json';r=[]
with tempfile.TemporaryDirectory() as t:
 bad=Path(t)/'manifest.json';value=json.loads(manifest.read_bytes());value['matching_current_cold']=0;bad.write_text(json.dumps(value));digest=hashlib.sha256(bad.read_bytes()).hexdigest()
 for label,action in [('frame_blocks257',lambda:frame({'blocks':[{}]*257})),('result_extent',lambda:apply({'blocks':[]},[],[],[],b'')),('invalid_digest',lambda:_admit(manifest,'x'*64)),('numeric_cold_self_redigested',lambda:_admit(bad,digest))]:
  try:action()
  except ValueError as e:r.append({'name':label,'message':str(e)})
  else:raise SystemExit('unexpected acceptance '+label)
print(json.dumps({'optimized_python':True,'refusals':r},sort_keys=True))
