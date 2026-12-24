from pathlib import Path
import ctypes,json,hashlib,sys
import z3
D,OLD=map(Path,sys.argv[1:3]);M=(1<<64)-1
def load(path):
 dll=ctypes.CDLL(str(path.resolve()));f=dll.frame_coff_byte;f.argtypes=[ctypes.c_uint64]*4;f.restype=ctypes.c_uint64;return f
a=load(OLD/'container.so');b=load(D/'container.so');r=json.loads((D/'REPORT.json').read_bytes());matches=0;queries=0;new=[]
for x in r['actual_cases']:
 total=len(bytes.fromhex(x['actual_code_hex']));name=len(x['symbol']);frame=x['frame'];n=b(total,name,frame,0)
 if frame<=272:
  assert a(total,name,frame,0)==n
  for i in range(1,n+2):assert a(total,name,frame,i)==b(total,name,frame,i);queries+=1
  matches+=1
 else:
  assert frame==288 and a(total,name,frame,0)==M and n!=M;new.append(x['source'])
assert matches+len(new)==55 and new
assert b(64,8,304,0)==M and a(64,8,288,0)==M
n=z3.Int('row_count');f=16*((n+5)/2);s=z3.Solver();s.add(n>=9,n<=32,z3.Or(f<8*(n+4),f>288,f%16!=0));assert s.check()==z3.unsat
out={'schema':'hepta.audit.detached-ms-frame288-compatibility.v1','actual_exact_prior_geometry_records':matches,'actual_old_new_native_byte_query_pairs':queries,'actual_new_frame288_prior_refusal_sources':new,'new_frame304_refused':True,'all_input_frame_geometry_unsat_sha256':hashlib.sha256(s.to_smt2().encode()).hexdigest(),'old_original_container_sha256':hashlib.sha256((OLD/'container.o').read_bytes()).hexdigest(),'new_distinct_container_sha256':hashlib.sha256((D/'container.o').read_bytes()).hexdigest()}
(D/'FRAME_COMPATIBILITY.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out)
