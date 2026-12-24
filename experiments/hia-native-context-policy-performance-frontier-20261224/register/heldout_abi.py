import ctypes,struct,json,hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);lib=ctypes.CDLL(str((p/'leaf.so').resolve()));f=lib.choose_profile;ptr=ctypes.cast(f,ctypes.c_void_p).value
obs=ctypes.CDLL(str((p/'observer.so').resolve())).check_entry;obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*5+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
data=(p/'HELDOUT_INPUTS.bin').read_bytes();n=0
for row in struct.iter_unpack('<6Q',data):
 r=ctypes.c_uint64();assert obs(ptr,*row[:5],ctypes.byref(r))==1 and r.value==row[5];n+=1
assert n==20000
out={'actual_heldout_sysv_gpr_sp_df_canary_checks':n,'input_sha256':hashlib.sha256(data).hexdigest(),'scope':'new independent finite corpus, exact same one-function Linux SysV native leaf'}
(p/'HELDOUT_ABI.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out)
