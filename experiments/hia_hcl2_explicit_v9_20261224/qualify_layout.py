"""Actual old vs fixed HCL2 literal-cache overlap controls, exact producer output."""
from pathlib import Path
import ctypes,hashlib,json,struct,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);PRIOR=Path(sys.argv[2]).resolve(strict=True);OUT=Path(sys.argv[3]).resolve();OUT.mkdir(exist_ok=False)
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_native_byte_abi import PROFILE
from hepta.hia_core_loan_module_object_native import module_packet,typed_symbol,LIMIT
from tests.test_hia_core_loan_module_object_native import object_rows
def sha(x):return hashlib.sha256(x).hexdigest()
old=json.loads((HERE/"producer-observation.json").read_bytes());layout=json.loads((HERE/"layout-derivation.json").read_bytes());der=json.loads((HERE/"derivation.json").read_bytes())
new_source=(HERE/"core_loan_module_v9_object_layout_fixed.hepta").read_bytes()
assert sha(new_source)==layout["new_hcl2_source_sha256"]
p=assemble_program(new_source);assert p.sha256==layout["new_core_sha256"]
img=emit_program_machine(p,foreign_buffer_exports=(("f0",LIMIT),));(OUT/"layout-fixed-producer.o").write_bytes(img.object_bytes)
lib=OUT/"layout-fixed-producer.so";compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld")
data=lib.read_bytes();prior=(PRIOR/"new-hcl2-producer.so").read_bytes();old_v8=(PRIOR/"old-hcl1-producer.so").read_bytes()
assert sha(prior)==old["new"]["linked"] and sha(old_v8)==old["old"]["linked"]
sig={"f0":{"params":["readbuf","mutbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":LIMIT}}
def packet(name,source,imports,exports,v):
 p=module_packet(name,source,imports,exports)
 return struct.pack("<QQ",der["new_frame_magic"],2)+p[16:] if v==2 else p
def call(f,wire):
 guard=b"\x8d"*32;values=[wire,b"\xa5"*LIMIT,bytes(LIMIT)]
 buffers=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in values]
 args=[v for b,x in zip(buffers,values) for v in (ctypes.addressof(b)+32,len(x))]
 raw=int(f(*args));assert raw>>32==0
 for b in buffers:assert b.raw[:32]==guard and b.raw[-32:]==guard
 assert buffers[0].raw[32:-32]==wire
 out=buffers[1].raw[32:-32];scratch=buffers[2].raw[32:-32]
 reason=struct.unpack_from("<Q",scratch,40)[0];status=raw&0xffffffff
 res={"status":status,"reason":reason,"scratch_sha256":sha(scratch),"input_unchanged":True,
      "old_import_word":struct.unpack_from("<Q",scratch,layout["old_map"]["IMPORTS"])[0],
      "old_export_word":struct.unpack_from("<Q",scratch,layout["old_map"]["EXPORTS"])[0],
      "new_import_word":struct.unpack_from("<Q",scratch,layout["new_map"]["IMPORTS"])[0],
      "new_export_word":struct.unpack_from("<Q",scratch,layout["new_map"]["EXPORTS"])[0]}
 if status in (0xffffffff,0xfffffffe):
  assert out==values[1];res["output_unchanged"]=True;return res,None
 assert 64<=status<=LIMIT and out[status:]==values[1][status:]
 obj=out[:status];res.update(object_sha256=sha(obj),output_tail_unchanged=True)
 return res,obj
def src(name,body,v=9):
 return (f"hia-asm.v1 hepta.hia.program.v{v} {name}\n"+body).encode()
def slot_body(slot,value):
 # Actual parser assigns slots in first textual occurrence order, regardless
 # of numeric-looking names. Reach target index using prior real definitions.
 lines=[]
 if slot:
  lines.append('  v0:u64 = const() {"value":1}')
  for i in range(1,slot):lines.append(f"  v{i}:u64 = int.add.wrap(v0,v0)")
 lines.append(f'  v{slot}:u64 = const() {{"value":{value}}}')
 return "\n".join(lines)+"\n"
def literal(slot,value,v=9):
 return src("literal_fixture","fn run() -> (u64) effects() entry(b0)\nblock b0()\n"+slot_body(slot,value)+f"  ret(v{slot})\nend\n",v)
def imported(slot,value):
 return src("caller","fn run() -> (u64) effects() entry(b0)\nblock b0()\n"+slot_body(slot,value)+f'  v200:u64 = call(v{slot}) {{"function":"remote"}}\n  ret(v200)\nend\n')
rows=[];old_objects={};new_objects={}
cases=[("slot0",literal(0,42),[],[("run","run")],"literal_fixture",False),
       ("export-literal-slot130",literal(130,42),[],[("run","run")],"literal_fixture",True),
       ("export-literal-slot134",literal(134,42),[],[("run","run")],"literal_fixture",False),
       ("import-literal-slot2",imported(2,42),[("remote","other","echo",[1],1,0)],[("run","run")],"caller",True)]
for label,source,im,ex,m,collision in cases:
 if not im:assemble_program(source)
 # A full module import is typed by the packet and later linked; no target
 # computation is implied by object admission alone.
 if label=="import-literal-slot2":
  abort_log=Path(sys.argv[6]).resolve(strict=True).read_bytes()
  assert Path(sys.argv[7]).resolve(strict=True).read_text().strip()=="134"
  before=json.loads(abort_log);assert before["about_to_enter"] and before["packet_sha256"]==sha(packet(m,source,im,ex,2))
  ro={"process_exit":134,"return_observed":False,"prior_process_log_sha256":sha(abort_log),"packet_sha256":before["packet_sha256"]};oo=None
  rows.append({"label":"old-hcl2-"+label,**ro})
 else:
  with _sealed_native_functions(prior,sig) as fs:
   ro,oo=call(fs["f0"],packet(m,source,im,ex,2));rows.append({"label":"old-hcl2-"+label,**ro})
   if oo:old_objects[label]=oo
 with _sealed_native_functions(data,sig) as fs:
  rn,on=call(fs["f0"],packet(m,source,im,ex,2));rows.append({"label":"fixed-hcl2-"+label,**rn})
  assert on is not None,(label,rn)
  new_objects[label]=on
  text,syms,relas=object_rows(on)
  expected=typed_symbol(m,"run",[],1,0).replace(b".hia_core_loan_v1.",b".hia_core_loan_v2.")
  assert expected in [s["name"] for s in syms if s["section"]==1 and s["info"]==18]
  if im:
   assert [s["name"] for s in syms if s["section"]==0 and s["info"]==18]==[typed_symbol("other","echo",[1],1,0).replace(b".hia_core_loan_v1.",b".hia_core_loan_v2.")]
   assert len(relas)==1 and text[relas[0][0]-1]==232
  else:assert not relas
  print(json.dumps({"label":label,"old":ro,"fixed":rn},sort_keys=True),flush=True)
  if collision:
   if label=="import-literal-slot2":assert rn["old_import_word"]==42 and rn["new_import_word"]!=42 and ro["process_exit"]==134
   else:assert ro["old_export_word"]==42 and oo is None and ro["reason"]==68
  if label=="slot0":assert oo==on
  (OUT/(label+".o")).write_bytes(on)
# In the first paired run the old HCL2 valid max-u64 literal input
# terminated the disposable producer process with exit134 before any return.
# Preserve that real failure (no output/canary readback can be assumed).
old_max_log=Path(sys.argv[4]).resolve(strict=True).read_bytes()
assert Path(sys.argv[5]).resolve(strict=True).read_text().strip()=="134"
max_source=literal(130,(1<<64)-1);assemble_program(max_source)
old_max_before=json.loads(old_max_log);assert old_max_before["about_to_enter"] and old_max_before["packet_sha256"]==sha(packet("literal_fixture",max_source,[],[("run","run")],2))
rows.append({"label":"old-hcl2-export-literal-slot130-max","process_exit":134,
             "return_observed":False,"prior_process_log_sha256":sha(old_max_log),"packet_sha256":old_max_before["packet_sha256"]})
with _sealed_native_functions(data,sig) as fs:
 rn,on=call(fs["f0"],packet("literal_fixture",max_source,[],[("run","run")],2))
 assert on is not None and rn["old_export_word"]==(1<<64)-1 and rn["new_export_word"]==79
 text,syms,relas=object_rows(on)
 assert typed_symbol("literal_fixture","run",[],1,0).replace(b".hia_core_loan_v1.",b".hia_core_loan_v2.") in [s["name"] for s in syms if s["section"]==1 and s["info"]==18]
 assert not relas
 rows.append({"label":"fixed-hcl2-export-literal-slot130-max",**rn});new_objects["export-literal-slot130-max"]=on
 (OUT/"export-literal-slot130-max.o").write_bytes(on)
# Actual original HCL1 v8 also exhibits the same export slot collision. It is
# preserved unchanged and not selected or repaired by this new experiment.
with _sealed_native_functions(old_v8,sig) as fs:
 for slot in (0,130):
  s=literal(slot,42,v=8);assemble_program(s)
  ro,oo=call(fs["f0"],packet("literal_fixture",s,[],[("run","run")],1))
  assert (oo is not None)==(slot==0)
  if slot==130:assert ro["reason"]==68 and ro["old_export_word"]==42
  rows.append({"label":"original-hcl1-v8-slot"+str(slot),**ro})
report={"schema":"hepta.audit.experimental.hcl2-v9-layout-observation.v1","new":{"source":sha(new_source),"core":p.sha256,"object":sha(img.object_bytes),"linked":sha(data)},
        "old":old["new"],"original_hcl1":old["old"],"observations":rows,"actual_returned_producer_calls":sum("status" in x for x in rows),"prior_process_abort_cases":2,
        "new_complete_objects":len(new_objects),"native_target_entries":0,"production_activated":False}
(OUT/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True))
