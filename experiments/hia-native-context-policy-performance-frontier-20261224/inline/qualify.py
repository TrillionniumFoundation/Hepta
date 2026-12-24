"""Check exact original and inline HIA source equivalence; compare four actual native functions."""
import ast,sys,json,hashlib,ctypes,random
from pathlib import Path
import z3
core,old,new=map(Path,sys.argv[1:4]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
a=assemble_program((old/'profile_policy.hepta').read_bytes());b=assemble_program((new/'profile_policy_inline.hepta').read_bytes())
assert emit_program_machine(a).object_bytes==(old/'policy.o').read_bytes() and emit_program_machine(b).object_bytes==(new/'policy-inline.o').read_bytes()
tree=ast.parse((old/'qualify.py').read_text())
node=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='eval_core'];assert len(node)==1
code=compile(ast.Module(body=node,type_ignores=[]),'independent-scalar-core-model','exec')
def eval_fn(p):
 ns={'z3':z3,'funcs':{x['name']:x for x in json.loads(p.canonical_bytes)['functions']}};exec(code,ns);return ns['eval_core']
v=z3.BitVecs('cap weights p0 p1 p2',64)
lhs=eval_fn(a)('choose_profile',v);rhs=eval_fn(b)('choose_profile',v)
s=z3.Solver();s.set(timeout=10000);s.add(lhs!=rhs);assert s.check()==z3.unsat
sha=lambda b:hashlib.sha256(b).hexdigest()
proof=sha(s.to_smt2().encode())
paths=[old/'policy.so',new/'policy-inline.so',new/'reference-cpp.so',new/'reference-rust.so']
fs=[]
for p in paths:
 f=ctypes.CDLL(str(p.resolve())).choose_profile;f.argtypes=[ctypes.c_uint64]*5;f.restype=ctypes.c_uint64;fs.append(f)
rng=random.Random(202612242142);digest=hashlib.sha256();M=(1<<64)-1;cases=[]
for i in range(20000):
 ps=[rng.getrandbits(64) for _ in range(3)];cap=rng.choice([0,1,M,(1<<32)-1,rng.getrandbits(32),ps[rng.randrange(3)]&0xffffffff]);w=rng.choice([0,1,1<<16,M,rng.getrandbits(64)])
 costs=[((p>>32)*(w&65535)+(p&0xffffffff)*((w>>16)&65535),i) for i,p in enumerate(ps) if (p&0xffffffff)<=cap];want=min(costs)[1] if costs else 3
 args=[cap,w,*ps];assert all(f(*args)==want for f in fs)
 cases.append([*args,want]);digest.update(json.dumps([*args,want]).encode())
import struct
blob=b''.join(struct.pack('<6Q',*row) for row in cases)
(new/'INPUTS.bin').write_bytes(blob)
out={'schema':'hepta.audit.inline-context-policy-equivalence.v1','original_core':a.sha256,'inline_core':b.sha256,'all_input_original_inline_source_unsat':proof,'actual_native_checks_per_arm':len(cases),'actual_arms':['original HIA','inline HIA','GCC C++','Rust'],'actual_total_native_scalar_checks':len(cases)*len(fs),'case_input_sha256':sha(blob),'actual_numeric_digest':digest.hexdigest(),'actual_binary_sizes':[p.stat().st_size for p in paths],'original_hia_object_bytes':len((old/'policy.o').read_bytes()),'inline_hia_object_bytes':len((new/'policy-inline.o').read_bytes()),'scope':'source proof, same native scalar ABI finite exact input matches, no full machine proof or other workload claim'}
(new/'QUALIFY.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out)
