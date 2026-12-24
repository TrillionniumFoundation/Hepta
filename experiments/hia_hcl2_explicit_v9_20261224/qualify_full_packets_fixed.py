"""Run exact independently authored full response packets through the HCL2 producer.
A refusal is retained; no fallback, lowering rewrite or raised cap."""
from pathlib import Path
import ctypes,hashlib,json,struct,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);PRODUCER=Path(sys.argv[2]).resolve(strict=True);PACKETS=Path(sys.argv[3]).resolve(strict=True)
OUT=Path(sys.argv[4]).resolve();OUT.mkdir(exist_ok=False)
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_native_byte_abi import PROFILE
from hepta.hia_core_loan_module_object_native import LIMIT
from tests.test_hia_core_loan_module_object_native import object_rows
def sha(b):return hashlib.sha256(b).hexdigest()
m=json.loads((PACKETS/"manifest.json").read_bytes()); e=json.loads((PRODUCER/"report.json").read_bytes()); d=json.loads((HERE/"derivation.json").read_bytes()); layout=json.loads((HERE/"layout-derivation.json").read_bytes())
assert m["expected_magic"]=="HIACOLN2" and m["expected_packet_version"]==2 and m["expected_typed_namespace"]==".hia_core_loan_v2." and m["authority"]=="DENY_ALL"
linked=(PRODUCER/"layout-fixed-producer.so").read_bytes()
assert sha(linked)==e["new"]["linked"] and sha((HERE/"core_loan_module_v9_object_layout_fixed.hepta").read_bytes())==layout["new_hcl2_source_sha256"] and layout["new_core_sha256"]==e["new"]["core"]
sig={"f0":{"params":["readbuf","mutbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":LIMIT}}
rows=[]
with _sealed_native_functions(linked,sig) as fs:
 for item in m["modules"]:
  mod=item["module"];raw=(PACKETS/(mod+".hcl2.packet")).read_bytes();source=(PACKETS/(mod+".hepta")).read_bytes()
  assert sha(raw)==item["packet_sha256"] and sha(source)==item["source_sha256"] and raw[-len(source):]==source
  magic,version,nm,ni,ne,ns,z1,z2=struct.unpack_from("<8Q",raw)
  assert magic==d["new_frame_magic"] and version==2 and (z1,z2)==(0,0) and ns==len(source) and raw[64:64+nm].decode()==mod
  assert len(raw)<=LIMIT and ni==len(item["typed_imports"]) and ne==len(item["typed_exports"])
  guard=b"\x98"*32;values=[raw,b"\xa5"*LIMIT,bytes(LIMIT)]
  buffers=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in values]
  args=[v for b,x in zip(buffers,values) for v in (ctypes.addressof(b)+32,len(x))]
  packed=int(fs["f0"](*args));assert packed>>32==0
  for b in buffers:assert b.raw[:32]==guard and b.raw[-32:]==guard
  assert buffers[0].raw[32:-32]==raw
  output=buffers[1].raw[32:-32];scratch=buffers[2].raw[32:-32]
  status=packed&0xffffffff
  cursor=struct.unpack_from("<Q",scratch,0)[0];reason=struct.unpack_from("<Q",scratch,40)[0]
  row={"module":mod,"packet_sha256":sha(raw),"source_sha256":sha(source),"input_unchanged":True,"status":status,
       "reason":reason,"cursor":cursor,"scratch_sha256":sha(scratch),"budget":item["budgets"]}
  if status in (0xffffffff,0xfffffffe):
   assert output==values[1];row["output_unchanged"]=True
   offset=cursor-(len(raw)-len(source))
   if 0<=offset<=len(source):row["source_line_at_cursor"]=source[:offset].count(b"\n")+1
  else:
   assert 64<=status<=LIMIT and output[status:]==values[1][status:]
   obj=output[:status];assert struct.unpack_from("<I",obj,48)[0]==d["new_elf_flags"]
   _,syms,relas=object_rows(obj)
   assert sorted(s["name"].decode() for s in syms if s["info"]==18 and s["section"]==1)==sorted(item["typed_exports"])
   assert sorted(s["name"].decode() for s in syms if s["info"]==18 and s["section"]==0)==sorted(item["typed_imports"])
   row.update(object_sha256=sha(obj),object_bytes=len(obj),relocations=len(relas),output_tail_unchanged=True)
   (OUT/(mod+".o")).write_bytes(obj)
  rows.append(row);print(json.dumps(row,sort_keys=True),flush=True)
  (OUT/(mod+".scratch.bin")).write_bytes(scratch)
summary={"schema":"hepta.audit.experimental.hcl2-v9-layout-fixed-full-response-packet-observation.v1","core_sha256":m["core_sha256"],"packet_manifest_sha256":sha((PACKETS/"manifest.json").read_bytes()),"producer_identity":e["new"],"observations":rows,
         "actual_producer_calls":len(rows),"complete_objects":sum("object_sha256" in x for x in rows),"native_linker_executed":False,"target_executed":False,"production_activated":False}
(OUT/"report.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
print(json.dumps(summary,sort_keys=True))
