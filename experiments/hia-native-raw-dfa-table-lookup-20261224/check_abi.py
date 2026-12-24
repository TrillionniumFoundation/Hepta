"""Independent existing SysV canary observer, detached transition leaf (2 meaningful args)."""
from pathlib import Path
import sys,ctypes,struct,json,hashlib
root,observer=map(Path,sys.argv[1:3]);obs=ctypes.CDLL(str(observer.resolve())).check_entry
obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
out={}
for n in ('diamond','loop'):
 d=root/n;dll=ctypes.CDLL(str((d/'table_leaf.so').resolve()));f=dll.transition;ptr=ctypes.cast(f,ctypes.c_void_p).value
 count=0
 for dataset in ('benchmark','uniform'):
  raw=(d/f'{dataset}-input.bin').read_bytes()
  for phase,byte,want in struct.iter_unpack('<3Q',raw):
   r=ctypes.c_uint64();assert obs(ptr,phase,byte,0,0,ctypes.byref(r))==1 and r.value==want;count+=1
 out[n]={'actual_sysv_callee_saved_and_stack_observations':count,'meaningful_args':2,'extra_unused_abi_args':2}
(root/'ABI.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out)
