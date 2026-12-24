"""Actual native source transition enumeration, direct HIA table leaf, bounded read proof."""
from pathlib import Path
import sys,json,hashlib,ctypes,struct,subprocess,random
import z3
core,root,container,orig_d,orig_l=map(Path,sys.argv[1:6]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import _reference_write_elf_object
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
def load(path,name,n):
 f=getattr(ctypes.CDLL(str(path.resolve())),name);f.argtypes=[ctypes.c_uint64]*n;f.restype=ctypes.c_uint64;return f
def prove(expr):
 s=z3.Solver();s.set(timeout=10000);s.add(expr);r=s.check();assert r==z3.unsat,(r,s.reason_unknown());return sha(s.to_smt2().encode())
ec=assemble_program((container/'elf_alias.hepta').read_bytes());assert emit_program_machine(ec).object_bytes==(container/'container.o').read_bytes()
cb=load(container/'container.so','container_byte',5);sb=load(container/'container.so','symbol_byte',6)
for name,count,multi,orig in [('diamond',634,20,orig_d),('loop',695,6,orig_l)]:
 d=root/name;old=assemble_program((orig/f'raw_{name}.hepta').read_bytes());src=assemble_program((d/'source_transition.hepta').read_bytes())
 a=json.loads(old.canonical_bytes);b=json.loads(src.canonical_bytes);assert a['functions']==b['functions'] and b['exports']==['transition']
 assert emit_program_machine(src).object_bytes==(d/'source_transition.o').read_bytes()
 transition=load(d/'source_transition.so','transition',2)
 # Generate immutable data only from actual native source transition output, complete legal input domain.
 rows=[];multi_data=bytearray();source_matrix=[];accepted=[]
 for phase in range(1024):
  vals=[transition(phase,k) for k in range(256)];source_matrix.append(vals)
  edges=[(k,v) for k,v in enumerate(vals) if v!=M]
  assert all(v<1<<31 for k,v in edges)
  if phase>=count:assert not edges;continue
  accepted.extend((phase,k,v) for k,v in edges)
  if len(edges)==0:rows.append((256,0xffffffff))
  elif len(edges)==1:rows.append(edges[0])
  else:
   assert 2<=len(edges)<=4
   off=count*8+len(multi_data);rows.append((257,off))
   for key,v in edges:multi_data+=struct.pack('<II',key,v)
   for i in range(4-len(edges)):multi_data+=struct.pack('<II',256,0xffffffff)
 table=b''.join(struct.pack('<II',*r) for r in rows)+multi_data
 assert len(rows)==count and len(multi_data)==multi*32 and len(table)==count*8+multi*32
 # Independent complete reconstruction of immutable table for all originally admitted keys.
 def model(phase,byte):
  if phase>=count or byte>255:return M
  tag,value=struct.unpack_from('<II',table,phase*8)
  if tag!=257:return value if tag==byte else M
  assert count*8<=value<=len(table)-32 and (value-count*8)%32==0
  for j in range(4):
   key,v=struct.unpack_from('<II',table,value+j*8)
   if key==byte:return v
  return M
 assert all(model(i,j)==source_matrix[i][j] for i in range(1024) for j in range(256))
 # Actual machine-byte output from HIA explicit instruction plan.
 p=assemble_program((d/'table_plan.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(d/'plan.o').read_bytes()
 plan=load(d/'plan.so','plan_byte',1);length=plan(0);assert length==104;code=bytes(plan(i) for i in range(1,length+1));assert plan(length+1)==0xffffffff
 reference=(d/'reference.bin').read_bytes();assert reference[:length]==code and len(reference)==length+len(table) and not any(reference[length:])
 # Independent structural decode of all address-bearing instructions and branch targets (no writes).
 assert code[:3]==bytes.fromhex('4881ff') and struct.unpack_from('<I',code,3)[0]==count
 assert code[9:16]==bytes.fromhex('4881feff000000')
 branches={7:0x4b,16:0x4b,35:0x31,39:0x4b,58:0x53,63:0x58,68:0x5d,73:0x62}
 for i,t in branches.items():assert code[i] in (0x73,0x77,0x74,0x75) and i+2+struct.unpack('b',code[i+1:i+2])[0]==t
 assert code[18:21]==bytes.fromhex('488d05') and 25+struct.unpack_from('<i',code,21)[0]==104
 assert code[25:29]==bytes.fromhex('488b14f8')
 assert code[29:35]==bytes.fromhex('81fa01010000')
 assert code[37:39]==bytes.fromhex('39f2')
 assert code[41:49]==bytes.fromhex('48c1fa204889d0c3')
 assert code[49:56]==bytes.fromhex('48c1ea204801c2')
 assert code[56:58]==bytes.fromhex('3932')
 for i,offset in [(60,8),(65,16),(70,24)]:assert code[i:i+3]==bytes([0x39,0x72,offset])
 assert code[75:83]==bytes.fromhex('48c7c0ffffffffc3')
 for i,offset in [(83,4),(88,12),(93,20),(98,28)]:assert code[i:i+5]==bytes([0x48,0x63,0x42,offset,0xc3])
 assert code[103]==0x90
 # Exact arithmetic read extent and finite domain coverage. No writes or stack body changes.
 phase,byte,offset=z3.BitVecs('phase byte offset',64)
 range_ok=z3.And(z3.ULT(phase,count),z3.ULE(byte,255))
 proofs={'row_extent_unsat':prove(z3.And(range_ok,z3.UGE(phase*8+7,count*8))),
         'outside_guard_unsat':prove(z3.And(range_ok,z3.Or(z3.UGE(phase,count),z3.UGT(byte,255)))),
         'multi_extent_unsat':prove(z3.And(z3.UGE(offset,count*8),z3.ULE(offset,len(table)-32),z3.UGE(offset+31,len(table))))}
 base=z3.BitVec('loaded_text_base',64);limit=104+len(table)
 base_ok=z3.ULE(base,M-limit);addr=base+104+phase*8
 proofs['mapped_row_read_extent_unsat']=prove(z3.And(base_ok,range_ok,z3.Or(z3.ULT(addr,base+104),z3.UGE(addr+7,base+104+count*8))))
 addr2=base+104+offset
 proofs['mapped_multi_read_extent_unsat']=prove(z3.And(base_ok,z3.UGE(offset,count*8),z3.ULE(offset,len(table)-32),z3.Or(z3.ULT(addr2,base+104+count*8),z3.UGE(addr2+31,base+limit))))
 tag,value=z3.BitVecs('record_tag record_value',32);row=z3.Concat(value,tag);bv=z3.Extract(31,0,byte)
 actual_single=z3.If(z3.Extract(31,0,row)==bv,row>>32,z3.BitVecVal(M,64))
 spec_single=z3.If(tag==bv,z3.SignExt(32,value),z3.BitVecVal(M,64))
 proofs['decoded_signextend_single_unsat']=prove(actual_single!=spec_single)
 keys=z3.BitVecs('key0 key1 key2 key3',32);vals=z3.BitVecs('value0 value1 value2 value3',32)
 result=z3.BitVecVal(M,64)
 for k,v in reversed(list(zip(keys,vals))):result=z3.If(k==bv,z3.SignExt(32,v),result)
 valid=z3.And(z3.ULE(byte,255),*[z3.ULE(k,256) for k in keys],*[z3.Or(keys[i]==256,keys[j]==256,keys[i]!=keys[j]) for i in range(4) for j in range(i)])
 obligations=[z3.Implies(keys[i]==bv,result==z3.SignExt(32,vals[i])) for i in range(4)]
 obligations.append(z3.Implies(z3.And(*[k!=bv for k in keys]),result==z3.BitVecVal(M,64)))
 proofs['decoded_multi_unique_selection_unsat']=prove(z3.And(valid,z3.Not(z3.And(*obligations))))
 # The actual table records guarantee each multi pointer has the proved range.
 for i,(tag,off) in enumerate(rows):
  if tag==257:assert count*8<=off<=len(table)-32 and (off-count*8)%32==0
 # Actual native ELF container exact compare. Function symbol excludes padding and immutable data.
 text=code+table;T=len(text);N=1;nb=b'transition';strings=b'\0'+nb+b'\0';L=len(strings);size=cb(T,N,L,16,0);assert size>0
 out=bytearray()
 for pos in range(1,size+1):
  v=cb(T,N,L,16,pos);tag=v>>32
  if tag==0:x=v
  elif tag==1:x=text[v&0xffffffff]
  elif tag==2:
   i=(v>>16)&65535;j=v&65535;assert i==0;x=sb(N|(i<<10)|(L<<20),T,0,103,1,j)
  elif tag==3:x=strings[v&0xffffffff]
  else:raise ValueError(tag)
  assert x<=255;out.append(x)
 sym=[{'name':'transition','offset':0,'size':103,'global':True}]
 assert bytes(out)==_reference_write_elf_object(text,sym,[],text_alignment=16)
 (d/'table.bin').write_bytes(table);(d/'table_leaf.o').write_bytes(out)
 subprocess.run(['cc','-shared','-o',str(d/'table_leaf.so'),str(d/'table_leaf.o')],check=True)
 lib=ctypes.CDLL(str((d/'table_leaf.so').resolve()));f=lib.transition;f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64
 ptr=ctypes.cast(f,ctypes.c_void_p).value;assert ctypes.string_at(ptr,len(text))==text
 checks=0
 for i in range(1024):
  for j in range(256):assert f(i,j)==source_matrix[i][j];checks+=1
 invalid=[(1024,0),(M,0),(0,256),(2,M),(M,M)]
 for x,y in invalid:assert f(x,y)==M
 assert ctypes.string_at(ptr,len(text))==text
 rng=random.Random(202612242200);fixtures=[]
 for i in range(20000):
  if i%2==0:phase,byte,want=rng.choice(accepted)
  else:
   phase=rng.randrange(1024);byte=rng.randrange(256);want=source_matrix[phase][byte]
  fixtures.append((phase,byte,want))
 (d/'benchmark-input.bin').write_bytes(b''.join(struct.pack('<3Q',*x) for x in fixtures))
 report={'schema':'hepta.audit.native-readonly-dfa-lookup.v1','profile':name,'source_core_sha256':src.sha256,'plan_core_sha256':p.sha256,'source_transition_actual_complete_calls':1024*256,'actual_lookup_complete_calls':checks,'actual_invalid_argument_controls':len(invalid),'valid_native_edges':len(accepted),'multi_rows':multi,'actual_machine_code_bytes':len(code),'actual_immutable_table_bytes':len(table),'native_text_and_data_sha256':sha(text),'native_target_object_sha256':sha(out),'native_machine_code_sha256':sha(code),'native_table_sha256':sha(table),'proofs':proofs,'benchmark_input_sha256':sha((d/'benchmark-input.bin').read_bytes()),'scope':'detached checked finite phase/byte transition only, actual source native enumeration and actual finite lookup, immutable table bounds proof, no ordinary parser integration or arbitrary-state authority'}
 (d/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report,flush=True)
