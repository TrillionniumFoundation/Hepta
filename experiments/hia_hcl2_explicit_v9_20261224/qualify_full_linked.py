"""Actual full split HCL2 object set -> native link -> selected callable differential."""
from pathlib import Path
from contextlib import contextmanager
import ctypes,_ctypes,hashlib,json,os,struct,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);OBJ=Path(sys.argv[2]).resolve(strict=True);PACK=Path(sys.argv[3]).resolve(strict=True)
LINK=Path(sys.argv[4]).resolve(strict=True);ORIGINAL=Path(sys.argv[5]).resolve(strict=True);OUT=Path(sys.argv[6]).resolve();OUT.mkdir(exist_ok=False)
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tests.test_hia_core_loan_module_object_native import object_rows
def sha(x):return hashlib.sha256(x).hexdigest()
def canonical(j):return json.dumps(j,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
ld=json.loads((HERE/"linker-derivation.json").read_bytes());lr=json.loads((LINK/"report.json").read_bytes());pr=json.loads((OBJ/"report.json").read_bytes());mp=(PACK/"manifest.json").read_bytes();m=json.loads(mp)
assert sha(mp)==pr["packet_manifest_sha256"] and m["core_sha256"]==pr["core_sha256"] and pr["complete_objects"]==4
linked=(LINK/"new-linker.so").read_bytes();assert sha(linked)==lr["new"]["linked_sha256"] and lr["new"]["source"]==ld["new_source_sha256"]
objects=[(OBJ/(r["module"]+".o")).read_bytes() for r in pr["observations"]]
assert all(sha(o)==r["object_sha256"] for o,r in zip(objects,pr["observations"],strict=True))
obj_manifest=[{"ordinal":i,"module":row["module"],"bytes":len(o),"sha256":sha(o)} for i,(row,o) in enumerate(zip(pr["observations"],objects,strict=True))]
object_set=sha(canonical(obj_manifest))
LIMIT=8<<20;WORK=16<<20
@contextmanager
def actual_linker(data):
 fd,seals=_sealed_executable(data)
 try:
  assert os.pread(fd,len(data)+1,0)==data
  lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
  try:
   f=getattr(lib,"__hia_native_fn_0");f.argtypes=[ctypes.c_void_p,ctypes.c_void_p];f.restype=None
   verify_loaded_symbols(fd,{"__hia_native_fn_0":f});yield f
  finally:_ctypes.dlclose(lib._handle)
 finally:os.close(fd)
def packet(obs,entry):
 entry=entry.encode("ascii")
 return struct.pack("<4Q",ld["new_callable_magic"],len(obs),len(entry),2)+entry+b"".join(struct.pack("<Q",len(o))+o for o in obs)
def invoke_link(f,wire):
 guard=b"\xd3"*32;inputs=[wire,b"\xa5"*LIMIT,bytes(WORK)]
 b=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in inputs]
 slots=(ctypes.c_uint64*6)(*[x for a,v in zip(b,inputs) for x in (ctypes.addressof(a)+32,len(v))])
 ret=(ctypes.c_uint64*2)(0xdeadbeef,0x123456);f(slots,ret);assert ret[1]==0x123456
 for a in b:assert a.raw[:32]==guard and a.raw[-32:]==guard
 assert b[0].raw[32:-32]==wire
 out=b[1].raw[32:-32];n=ret[0]
 if n in (0xffffffff,0xfffffffe):
  assert out==inputs[1];return n,None
 assert 512<=n<=LIMIT and out[n:]==inputs[1][n:]
 return n,out[:n]
def audit_targets(payload,entry):
 d=struct.unpack("<32Q",payload[-256:]);img=payload[:-256]
 assert (d[0],d[1],d[2],d[3],d[5],d[6])==(ld["new_callable_descriptor"],2,len(img),232,13,256)
 assert d[6]<=d[4]<=d[7]-13 and d[7]<=len(img) and (d[8],d[9],d[10],d[11])==(5,16,3,15)
 assert list(d[12:17])==[6,7,6,1,1] and not any(d[17:28]) and d[28]==ld["new_elf_flags"]
 assert struct.unpack_from("<I",img,48)[0]==ld["new_elf_flags"] and img[232:234]==b"\x0f\x0b"
 next_at=256;spans=[];globals={}
 for i,o in enumerate(objects):
  t,s,rs=object_rows(o)
  h=struct.unpack_from("<Q",o,40)[0];align=struct.unpack_from("<Q",o,h+64+48)[0]
  assert align==16
  start=(next_at+align-1)&-align
  assert img[next_at:start]==bytes(start-next_at)
  for r in s:
   if r["info"]==18 and r["section"]==1:
    assert r["name"] not in globals;globals[r["name"]]=start+r["value"]
  spans.append((start,t,s,rs));next_at=start+len(t)
 assert next_at==d[7] and globals[entry.encode()]==d[4]
 nrel=0;total=0
 for start,text,syms,rs in spans:
  observed=bytearray(img[start:start+len(text)]);expected=bytearray(text)
  for at,info,addend in rs:
   assert info&0xffffffff==4 and addend==-4 and expected[at-1]==observed[at-1]==232
   sym=syms[info>>32];target=globals[sym["name"]]
   assert start+at+4+struct.unpack_from("<i",observed,at)[0]==target
   observed[at:at+4]=bytes(4);expected[at:at+4]=bytes(4);nrel+=1
  assert observed==expected;total+=len(text)
 return img,{"entry_offset":d[4],"image_bytes":len(img),"exact_text_bytes":total,"external_relocations_audited":nrel,"typed_definitions":len(globals),"rx_end":d[7],"descriptor_sha256":sha(payload[-256:])}
entries=m["public_link_entries"];target_data={};link_records=[]
with actual_linker(linked) as f:
 for name,entry in entries.items():
  status,payload=invoke_link(f,packet(objects,entry))
  print(json.dumps({"link_entry":name,"status":status},sort_keys=True),flush=True)
  if payload is None:raise RuntimeError("full native link refused")
  image,audit=audit_targets(payload,entry);assert audit["external_relocations_audited"]==256
  (OUT/(name+".linked")).write_bytes(payload)
  manifest={"schema":"hepta.audit.experimental.hcl2-v9-full-response-selection.v1","authority":"DENY_ALL","profile":"experimental-hcl2-callable-slot-v2",
            "core_sha256":m["core_sha256"],"ordered_object_set_sha256":object_set,"objects":obj_manifest,
            "linked_image_sha256":sha(image),"linked_payload_sha256":sha(payload),"entry":entry,"producer_core_sha256":pr["producer_identity"]["core"],
            "linker_core_sha256":lr["new"]["core"],"packet_manifest_sha256":sha(mp),"source_sha256":m["source_sha256"]}
  raw=canonical(manifest);(OUT/(name+"-selection.json")).write_bytes(raw)
  binding=bytes.fromhex(m["core_sha256"])+bytes.fromhex(object_set)+bytes.fromhex(sha(image))
  target_data[name]=(image,audit,binding)
  link_records.append({"entry":name,"payload_sha256":sha(payload),"selection_manifest_sha256":sha(raw),"object_set_sha256":object_set,"linked_image_sha256":sha(image),**audit})
 # Real missing one required object and duplicate object refuse atomically.
 for label,obs in [("missing-part0",objects[1:]),("duplicate-part0",[objects[0],*objects])]:
  status,payload=invoke_link(f,packet(obs,next(iter(entries.values()))));assert payload is None and status==0xffffffff
  link_records.append({"label":label,"status":status,"output_unchanged":True})
cases_raw=(ORIGINAL/"original-raw-cases.json").read_bytes();responses_raw=(ORIGINAL/"original-raw-responses.json").read_bytes()
assert sha(cases_raw)=="236476254b0113e6450669e87dc4a34503485db471429cd8d5783b9eeecc3050" and sha(responses_raw)=="e5b3e1f877d6481f9f20358cf20a1f9875eec2c203fe38d28ea71e7a85e0f513"
cases=json.loads(cases_raw);responses=json.loads(responses_raw);old=json.loads((ORIGINAL/"report.json").read_bytes())
old_rows={r["id"]:r for r in old["observations"]}
DOMAIN=b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"
OUTLEN=440960;STAGE=600000
def invoke_target(f,wire,initial,binding,decode,budget):
 guard=b"\xaf"*32
 b=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in (wire,initial,binding)]
 args=[x for a,v in zip(b,(wire,initial,binding)) for x in (ctypes.addressof(a)+32,len(v))]
 # Internal slot ABI reserves two words per logical scalar or borrowed param.
 slots=(ctypes.c_uint64*10)(*args,decode,0,budget,0)
 ret=(ctypes.c_uint64*2)(0xdeadbeef,0x98765)
 status=int(f(slots,ret));assert status==0 and ret[1]==0x98765 and list(slots)==args+[decode,0,budget,0]
 assert b[0].raw==guard+wire+guard and b[2].raw==guard+binding+guard
 assert b[1].raw[:32]==guard and b[1].raw[-32:]==guard
 return ret[0],b[1].raw[32:-32]
load={}
for name,(image,audit,binding) in target_data.items():
 owner=NativeHiaJsonImage(image,sha(image));assert ctypes.string_at(owner._image_address,len(image))==image
 f=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p)(owner._image_address+audit["entry_offset"])
 load[name]=(owner,f,binding)
obs=[];good=refused=outside=private_guard=0
for c,z in zip(cases,responses["rows"],strict=True):
 assert c["id"]==z["id"]
 wire=bytes.fromhex(c["wire_hex"]);profile=c["profile"]
 name="final_response_owner_128k" if profile=="owned_wire_128k" else "final_response_owner_1m"
 decode=720960 if profile=="owned_wire_128k" else 38797432
 owner,f,binding=load[name];init=b"\xa5"*OUTLEN
 prior=old_rows[c["id"]]
 if len(wire)>1<<20:
  assert c["expected"]=="over-foreign-cap" and z["status"]=="refused" and prior["native_abi"]==1
  obs.append({"id":c["id"],"private_host_extent_refusal":True,"native_target_entered":False,"wire_bytes":len(wire)})
  private_guard+=1;continue
 if c["expected"]=="accepted" and z["status"]=="returned":
  identity={"authority":"DENY_ALL","profile":"hia-direct-q32-owned-advisory-v1",
            "provider_binding_digest":sha(DOMAIN+binding),"safety_certificate":False,"schema":"hepta.hia.experimental.ndu-native-identity.v1"}
  expected=canonical({**z["response"],"schema":"hepta.hia.experimental.ndu-response.v1","identity":identity})
  want=len(expected);exp=expected+init[want:]
 else:
  want=prior["actual_return"];exp=init
 print(json.dumps({"enter":c["id"],"profile":name,"expected_return":want},sort_keys=True),flush=True)
 code,out=invoke_target(f,wire,init,binding,decode,STAGE)
 row={"id":c["id"],"profile":name,"actual_return":code,"expected_return":want,"output_sha256":sha(out),"expected_sha256":sha(exp),"exact":code==want and out==exp,"native_target_entered":True}
 print(json.dumps(row,sort_keys=True),flush=True)
 obs.append(row)
 if code!=want or out!=exp:
  (OUT/"partial.json").write_text(json.dumps({"links":link_records,"observations":obs},indent=2,sort_keys=True)+"\n")
  raise RuntimeError(("native semantic difference",c["id"],code,want))
 if c["expected"]=="accepted" and z["status"]=="returned":good+=1
 elif c["expected"]=="outside-profile":outside+=1
 else:refused+=1
for name,(owner,f,binding) in load.items():
 image=target_data[name][0];assert ctypes.string_at(owner._image_address,len(image))==image
 owner._mapping.close()
report={"schema":"hepta.audit.experimental.hcl2-v9-full-linked-response-observation.v1","core_sha256":m["core_sha256"],"ordered_object_set_sha256":object_set,"source_packet_manifest_sha256":sha(mp),
        "genuine_original_cases_sha256":sha(cases_raw),"genuine_original_responses_sha256":sha(responses_raw),"original_binary_sha256":responses["binary_sha256"],
        "links":link_records,"actual_native_linker_calls":len(link_records),"actual_native_response_calls":good+refused+outside,
        "accepted_original_exact":good,"original_refused_exact":refused,"outside_bounded_only":outside,"private_host_extent_refusal":private_guard,
        "observations":obs,"output_native_identity_profile_text_retained_from_exact_core":True,"cold_qualified":False,"installed":False,"production_activated":False}
(OUT/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps({k:v for k,v in report.items() if k!="observations"},sort_keys=True))
