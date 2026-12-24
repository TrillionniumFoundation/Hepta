"""Actual bounded raw HIA -> descriptor -> x64 code, and stock Core/ABI cross-check."""
from pathlib import Path
import ast,ctypes,hashlib,itertools,json,random,struct,sys
import z3
CORE,D,P,OLD=map(Path,sys.argv[1:5])
sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
M=(1<<64)-1
sha=lambda b:hashlib.sha256(b).hexdigest()
# Reuse the independent decoder and numeric oracle from prior CFG packet, not its execution.
tree=ast.parse((P/'qualify.py').read_text())
functions={'calc','expected','decode_arm','decode'}
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in functions],type_ignores=[]),'oracle','exec'))
p=assemble_program((D/'fused.hepta').read_bytes())
assert emit_program_machine(p).object_bytes==(D/'fused.o').read_bytes()
prior=assemble_program((P/'loop.hepta').read_bytes())
assert emit_program_machine(prior).object_bytes==(P/'planner.o').read_bytes()
def load(file,name,n):
 f=getattr(ctypes.CDLL(str(file.resolve())),name);f.argtypes=[ctypes.c_uint64]*n;f.restype=ctypes.c_uint64;return f
step=load(D/'fused.so','raw_step',2)
old_step=load(OLD/'parser.so','raw_step',2)
finish=load(D/'fused.so','raw_finish',1)
old_finish=load(OLD/'parser.so','raw_finish',1)
byte=load(D/'fused.so','raw_compile_byte',3)
queries={'step':0,'finish':0,'byte':0}
def raw_parse(raw,keep_state=False):
 state=0
 for b in raw:
  queries['step']+=1;prior_state=state;state=step(state,b)
  assert state==old_step(prior_state,b)
  if state==M:
   assert byte(state,1,0)==0xffffffff
   return M
 queries['finish']+=1;desc=finish(state);assert desc==old_finish(state)
 if desc==M:assert byte(state,1,0)==0xffffffff
 return (desc,state) if keep_state else desc
sources=json.loads((P/'FIXTURES.json').read_text())
old=json.loads((P/'REPORT.json').read_text())
rows={abi:{r['source']:r for r in old['actual_cases'][str(abi)]} for abi in (1,2)}
oracle=[z3.BitVec('a'+str(i),64) for i in range(3)]
phase,tok,row,col=z3.BitVecs('phase tok row col',64);eq=z3.Solver();eq.add(z3.ULE(phase,1023),z3.ULE(row,1023),z3.ULE(tok,255),z3.ULE(col,255),z3.Xor(z3.And(phase==row,tok==col),phase*256+tok==row*256+col));assert eq.check()==z3.unsat
actual=[];mutants=[];controls=[]
for name,z in sources.items():
 raw=bytes.fromhex(z['source_hex'])
 assert sha(raw)==z['source_sha256']
 assert assemble_program(raw).sha256==z['core_sha256']
 desc,state=raw_parse(raw,True)
 assert desc==((rows[1][name]['case'][0]<<3)|rows[1][name]['case'][1])!=M
 num=name.encode().split(b'_')[1]
 for tag,other in [
 ('function-name-mismatch',raw.replace(b'fn '+name.encode()+b'(',b'fn loop_'+str((int(num)+1)%256).encode()+b'(')),
 ('leading-zero',raw.replace(name.encode(),b'loop_0'+num)),
 ('name-overflow',raw.replace(name.encode(),b'loop_256')),
 ('branch-target',raw.replace(b'branch done exit(',b'branch done loop(')),
 ('branch-argument-order',raw.replace(b'loop(count,b,c)',b'loop(count,c,b)')),
 ('invalid-mask',raw.replace(b'mask:u64 = const() {',b'mask:u64 = const()  {')),
 ('counter-step',raw.replace(b'nextc:u64 = int.sub.wrap(',b'nextc:u64 = int.add.wrap(')),
 ('extra-lf',raw+b'\n'),
 ('truncated-eof',raw[:-1]),
 ('changed-module',raw.replace(b'bounded_pure_loop',b'other_module'))]:
  assert other!=raw and raw_parse(other)==M,(name,tag)
  mutants.append([name,tag,sha(other)])
 # The profile deliberately rejects other ordinary names/canonical whitespace.
 if len(controls)<12:
  other=raw.replace(name.encode(),b'other_name')
  assert assemble_program(other) and raw_parse(other)==M
  controls.append([name,sha(other)])
 for abi in (1,2):
  row=rows[abi][name]
  n=byte(state,abi,0);queries['byte']+=1
  code=bytes(byte(state,abi,q) for q in range(1,n+1));queries['byte']+=n
  assert byte(state,abi,n+1)==0xffffffff;queries['byte']+=1
  assert code.hex()==row['actual_code_hex']
  got,mask,op,delta=decode(code,oracle,abi);assert mask==row['actual_loop_mask'] and op==desc>>3 and delta==row['actual_backedge_delta']
  solver=z3.Solver();solver.set(timeout=10000);solver.add(got!=expected(row['case'],oracle));assert solver.check()==z3.unsat
  actual.append(dict(source=name,abi=abi,descriptor=desc,source_sha256=z['source_sha256'],core_sha256=z['core_sha256'],machine_hex=code.hex(),fresh_proof_sha256=sha(solver.to_smt2().encode())))
# Execute exact newly generated text using previously qualified matching ELF mappings.
tables={abi:ctypes.CDLL(str((P/f'loop_{abi}.so').resolve())) for abi in (1,2)}
obs=ctypes.CDLL(str((P/'observer_sysv.so').resolve())).check_entry
obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
ms=ctypes.CDLL(str((P/'observer_ms.so').resolve())).observe_ms
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
ms.argtypes=[ctypes.POINTER(Context)];ms.restype=None
gpre=[0x13579bdf24680000+i for i in range(1,9)]
xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16))
rng=random.Random(202612242103);calls={1:0,2:0};digest=hashlib.sha256()
for a in actual:
 abi=a['abi'];row=rows[abi][a['source']];code=bytes.fromhex(a['machine_hex'])
 ptr=ctypes.cast(getattr(tables[abi],row['symbol']),ctypes.c_void_p).value
 assert ctypes.string_at(ptr,len(code))==code
 inputs=[(x,y,0x123456789abcdef0) for x,y in itertools.product((0,1,2,1<<63,M),repeat=2)]+[tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(231)]
 for v in inputs:
  want=expected(row['case'],v)
  if abi==1:
   r=ctypes.c_uint64();assert obs(ptr,*v,0,ctypes.byref(r))==1 and r.value==want
  else:
   ctx=Context();ctx.fn=ptr;ctx.args[:]=list(v)+[rng.getrandbits(64) for _ in range(5)];ms(ctypes.byref(ctx))
   assert ctx.result==want and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1
  digest.update(struct.pack('<5Q',abi,*v,want));calls[abi]+=1
 assert ctypes.string_at(ptr,len(code))==code
report={'schema':'hepta.audit.native-fused-raw-bounded-loop.v1','fused_core_sha256':p.sha256,'fused_object_sha256':sha((D/'fused.o').read_bytes()),'prior_planner_core_sha256':prior.sha256,'actual_valid_sources':len(sources),'actual_rejected_mutations':len(mutants),'stock_valid_outside_profile':len(controls),'actual_fresh_whole_machine_unsat':len(actual),'packed_transition_key_unsat_sha256':sha(eq.to_smt2().encode()),'actual_abi_calls':calls,'actual_abi_digest':digest.hexdigest(),'native_queries':queries,'actual':actual,'mutants':mutants,'outside_profile':controls,'native_internal_descriptor_relay':True,'scope':'fused native single-object finite canonical bounded cyclic three-block source grammar and honest sequential replay only; stock assembler oracle, native descriptor and machine bytes, exact previous ELF mapped text executed; no general syntax or new object container, no default change'}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print({k:v for k,v in report.items() if k not in ('actual','mutants','outside_profile')})
