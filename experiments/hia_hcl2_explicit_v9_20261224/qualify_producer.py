"""Exercise actual old/new HIA object producers in separate explicit Direct fixtures."""
from pathlib import Path
import ctypes, hashlib,json,struct,sys,tempfile
ROOT=Path(sys.argv[1]).resolve(strict=True)
OUT=Path(sys.argv[2]).resolve();OUT.mkdir(exist_ok=False)
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_native_byte_abi import PROFILE
from hepta.hia_core_loan_module_object_native import module_packet,typed_symbol,LIMIT,ELF_FLAGS
from tests.test_hia_core_loan_module_object_native import object_rows
def sha(x):return hashlib.sha256(x).hexdigest()
der=json.loads((HERE/"derivation.json").read_bytes())
old_source=(ROOT/"examples/hia_bootstrap/core_loan_module_object.hepta").read_bytes()
new_source=(HERE/"core_loan_module_v9_object.hepta").read_bytes()
assert sha(old_source)==der["original_source_sha256"] and sha(new_source)==der["new_source_sha256"]
def build(raw,name):
 p=assemble_program(raw); m=(("f0",LIMIT),); img=emit_program_machine(p,foreign_buffer_exports=m)
 assert img.foreign_buffer_exports==m
 obj=OUT/(name+".o");obj.write_bytes(img.object_bytes)
 lib=OUT/(name+".so");compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld")
 data=lib.read_bytes()
 sig={"f0":{"params":["readbuf","mutbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":LIMIT}}
 return data,sig,{"source":sha(raw),"core":p.sha256,"object":sha(obj.read_bytes()),"linked":sha(data)}
def invoke(fn,wire,capacity=LIMIT,workspace=LIMIT):
 guard=b"\x63"*32; sentinel=b"\xa5"*capacity;initial=b"\xc9"*workspace
 inputs=[wire,sentinel,initial]
 buffers=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in inputs]
 args=[v for b,x in zip(buffers,inputs) for v in (ctypes.addressof(b)+32,len(x))]
 result=int(fn(*args)); assert result>>32==0,hex(result)
 for b in buffers:assert b.raw[:32]==guard and b.raw[-32:]==guard
 assert buffers[0].raw[32:-32]==wire
 out=buffers[1].raw[32:-32]; scratch=buffers[2].raw[32:-32]
 status=result&0xffffffff; reason=struct.unpack_from("<Q",scratch,40)[0] if len(scratch)>=48 else None
 if status in (0xffffffff,0xfffffffe):
  assert out==sentinel
  return {"status":status,"reason":reason,"output_unchanged":True},None
 assert 64<=status<=capacity and out[status:]==sentinel[status:]
 return {"status":status,"reason":reason,"object_sha256":sha(out[:status]),"output_tail_unchanged":True},out[:status]
def src(name,text,v=9):
 return (f"hia-asm.v1 hepta.hia.program.v{v} {name}\n"+text).encode()
identity=src("signed","fn identity(x:i64) -> (i64) effects() entry(start)\nblock start(x:i64)\n  ret(x)\nend\n")
word=src("word","""fn copy(src:readbuf,dst:mutbuf,idx:usize) -> (u64) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,idx:usize)
  value:u64 = buffer.load.u64.le(src,idx)
  _ = buffer.store.u64.be(dst,idx,value)
  ret(value)
end
""")
optional=src("alloc","""fn choose(size:usize) -> (u32) effects(alloc,trap) entry(start)
block start(size:usize)
  owner:buffer,ok:bool = buffer.try_new(size)
  _ = owner.drop(owner)
  x:u32 = const() {"value":1}
  y:u32 = const() {"value":0}
  result:u32 = select(ok,x,y)
  ret(result)
end
""")
remote=src("consumer","""fn run(src:readbuf,dst:mutbuf,idx:usize) -> (u64) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,idx:usize)
  result:u64 = call(src,dst,idx) {"function":"remote"}
  ret(result)
end
""")
old_identity=identity.replace(b"hepta.hia.program.v9",b"hepta.hia.program.v8")
for s in (identity,word,optional,old_identity):assemble_program(s)
def packet(name,source,imports,exports,version):
 p=module_packet(name,source,imports,exports)
 return struct.pack("<QQ",der["new_frame_magic"],2)+p[16:] if version==2 else p
cases=[
 ("signed-i64", "signed", identity, [], [("identity","identity")], [("identity",[11],11,0)]),
 ("word64-le-be","word",word,[],[("copy","copy")],[("copy",[6,7,2],1,14)]),
 ("optional-allocation","alloc",optional,[],[("choose","choose")],[("choose",[2],3,9)]),
 ("typed-import","consumer",remote,[("remote","word","copy",[6,7,2],1,14)],[("run","run")],[("run",[6,7,2],1,14)])
]
def symbol(m,n,p,r,e,ver):
 a=typed_symbol(m,n,p,r,e)
 return a.replace(b".hia_core_loan_v1.",b".hia_core_loan_v2.",1) if ver==2 else a
obs=[]
old_data,old_sig,old_build=build(old_source,"old-hcl1-producer")
new_data,new_sig,new_build=build(new_source,"new-hcl2-producer")
with _sealed_native_functions(old_data,old_sig) as f:
 good=packet("signed",old_identity,[],[("identity","identity")],1)
 row,obj=invoke(f["f0"],good);assert obj and struct.unpack_from("<I",obj,48)[0]==ELF_FLAGS
 obs.append({"label":"old-v8-positive",**row})
 for label,name,source,imports,exports,_ in cases:
  row,obj=invoke(f["f0"],packet(name,source,imports,exports,1))
  assert obj is None
  obs.append({"label":"old-v9-refuses-"+label,**row})
 row,obj=invoke(f["f0"],packet("signed",identity,[],[("identity","identity")],2))
 assert obj is None;obs.append({"label":"old-new-frame-refusal",**row})
with _sealed_native_functions(new_data,new_sig) as f:
 for label,name,source,imports,exports,expected in cases:
  wire=packet(name,source,imports,exports,2)
  row,obj=invoke(f["f0"],wire)
  obs.append({"label":"new-"+label,**row})
  if obj is None:
   print(json.dumps({"partial":obs,"old":old_build,"new":new_build},sort_keys=True),flush=True)
   raise RuntimeError("actual producer refusal "+label+str(row))
  assert struct.unpack_from("<I",obj,48)[0]==der["new_elf_flags"]
  text,syms,relas=object_rows(obj)
  for n,pars,res,effects in expected:
   assert symbol(name,n,pars,res,effects,2) in [s["name"] for s in syms if s["section"]==1 and s["info"]==18]
  if imports:
   assert len(relas)==1
   at,info,addend=relas[0];assert (info&0xffffffff,addend)==(4,-4) and text[at-1]==0xe8
   assert syms[info>>32]["name"]==symbol("word","copy",[6,7,2],1,14,2)
  else:assert not relas
  (OUT/(label+".o")).write_bytes(obj)
  for cap,ws,msg in [(16,LIMIT,"short-output"),(LIMIT,LIMIT-1,"short-workspace")]:
   bad,bo=invoke(f["f0"],wire,cap,ws);assert bo is None and bad["status"]==0xfffffffe
   obs.append({"label":label+"-"+msg,**bad})
 for label,wire in [
  ("new-old-frame-refusal",packet("signed",identity,[],[("identity","identity")],1)),
  ("new-v8-refusal",packet("signed",old_identity,[],[("identity","identity")],2)),
  ("new-wrong-version",struct.pack("<QQ",der["new_frame_magic"],1)+packet("signed",identity,[],[("identity","identity")],2)[16:]),
 ]:
  row,obj=invoke(f["f0"],wire);assert obj is None;obs.append({"label":label,**row})
summary={"schema":"hepta.audit.experimental.hcl2-v9-producer-observation.v1","old":old_build,"new":new_build,"observations":obs,
         "actual_producer_invocations":len(obs),"new_complete_objects":len(cases),"native_target_entries":0,"cold_qualified":False,"production_activated":False}
(OUT/"report.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
print(json.dumps(summary,sort_keys=True))
