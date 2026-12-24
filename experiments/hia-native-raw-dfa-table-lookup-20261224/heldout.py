"""Fresh uniform transition corpus, expected values from actual original native source."""
from pathlib import Path
import ctypes,random,struct,hashlib,json,sys
root=Path(sys.argv[1]);rng=random.Random(202612242201)
out={}
for n in ('diamond','loop'):
 p=root/n;lib=ctypes.CDLL(str((p/'source_transition.so').resolve()));f=lib.transition;f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64
 rows=[]
 for _ in range(20000):
  phase,byte=rng.randrange(1024),rng.randrange(256);rows.append((phase,byte,f(phase,byte)))
 blob=b''.join(struct.pack('<3Q',*x) for x in rows);(p/'uniform-input.bin').write_bytes(blob)
 out[n]={'actual_source_native_expected_calls':len(rows),'sha256':hashlib.sha256(blob).hexdigest()}
(root/'UNIFORM_INPUTS.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print(out)
