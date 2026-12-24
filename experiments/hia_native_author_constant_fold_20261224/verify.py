"""Actual native fold owner on full author graph and synthetic original semantics."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import ctypes,gzip,hashlib,json,struct,sys
from pathlib import Path
from copy import deepcopy
R,D,LIVEMANIFEST=map(lambda x:Path(x).resolve(),sys.argv[1:4]);sys.path.insert(0,str(R))
from tools.generate_hia_selfhost import document,compact_authoring_cfg,fold_authoring_constants
from tools.hia_selfhost_contract import validate_contract
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from relay import frame,apply
from fixtures import controls
sha=lambda b:hashlib.sha256(b).hexdigest()
build=json.loads((D/"built/BUILD.json").read_bytes());assert build["current_support_sha256"]==sha((R/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()) and not build["matching_current_cold"]
contract=validate_contract(R);src=(D/"fold.hepta").read_bytes();image=(D/"built/first.image.bin").read_bytes();assert sha(src)==build["source_sha256"] and sha(image)==build["actual_image_sha256"] and image==(D/"built/repeat.image.bin").read_bytes()
owner=NativeHiaJsonImage(image,build["actual_image_sha256"]);owner._bind_manifest_source(build["source_sha256"])
guard=bytes(range(32));rows=[];refused=[];stats={"keep":0,"literal":0,"duplicate":0,"dead_literal":0};max_slots=0;max_rows=0;max_refs=0
def call(packet,cap,ws,want):
 initial=(packet,b"\xa5"*cap,b"\x6b"*ws)
 bs=[ctypes.create_string_buffer(guard+v+guard) for v in initial];addresses=[ctypes.addressof(b)+len(guard) for b in bs]
 assert ctypes.string_at(owner._image_address,len(image))==image
 status=int(owner._entry(addresses[0],len(packet),addresses[1],cap,addresses[2],ws))
 assert ctypes.string_at(owner._image_address,len(image))==image
 actual=[bytes(b.raw[:-1]) for b in bs];assert all(x[:32]==guard and x[-32:]==guard for x in actual)
 a,o,w=(x[32:-32] for x in actual);assert a==packet and status==want
 if want==0xfffffffd:assert o==initial[1] and w==initial[2]
 return o,w
def fold(doc,label):
 global max_slots,max_rows,max_refs
 verify_program(doc);out=deepcopy(doc)
 for f in out["functions"]:
  for i,b in enumerate(f["blocks"]):
   packet,names,records=frame(b);p,nrows,n,refs,term=struct.unpack_from("<5Q",packet,8)
   assert nrows==len(records) and n==len(names)
   max_slots=max(max_slots,n);max_rows=max(max_rows,nrows);max_refs=max(max_refs,refs)
   size=32+16*nrows+8*(n+1);work=32*(n+1);o,w=call(packet,size+17,work+24,size)
   assert o[size:]==b"\xa5"*17 and w[work:]==b"\x6b"*24
   assert struct.unpack_from("<Q",o,24)[0]==term
   result,counts=apply(b,names,records,o[:size]);f["blocks"][i]=result
   for k,v in counts.items():stats[k]+=v
   rows.append({"label":label,"function":f["name"],"block":b["id"],"frame_sha256":sha(packet),"actual_output_hex":o[:size].hex(),"actual_output_sha256":sha(o[:size]),"actual_workspace_sha256":sha(w),"actual_return":size,"counts":counts})
 verify_program(out);return out
raw,names=document(compact=False);assert len(raw["functions"])==126
host_compact=compact_authoring_cfg(raw)
live_receipts=[]
native_compact=compact_authoring_cfg(raw,liveness_manifest=str(LIVEMANIFEST),liveness_manifest_sha256=sha(LIVEMANIFEST.read_bytes()),_liveness_receipts=live_receipts)
assert host_compact==native_compact and len(live_receipts)==126
native=fold(native_compact,"author")
original=fold_authoring_constants(host_compact)
assert native==original
actual=render_assembly(native).encode();stock=(R/"examples/hia_bootstrap/selfhost.hepta").read_bytes();assert actual==stock
synthetic=controls();actual_synthetic=fold(synthetic,"controls");assert actual_synthetic==fold_authoring_constants(synthetic)
# Negative raw input controls from valid signed-width fixture; no output/work mutation.
packet,names,records=frame(synthetic["functions"][0]["blocks"][0]);p,nrows,n,refs,term=struct.unpack_from("<5Q",packet,8);base=64+8*n;rb=base+56*nrows;sz=32+16*nrows+8*(n+1);ws=32*(n+1)
def bad(label,b,cap=sz+17,work=ws+24):
 o,w=call(b,cap,work,0xfffffffd);refused.append({"name":label,"packet_hex":b.hex(),"actual_status":0xfffffffd,"output_bytes":cap,"workspace_bytes":work,"actual_output_sha256":sha(o),"actual_workspace_sha256":sha(w),"input_and_guards_unchanged":True})
def mutate(label,at,v):
 b=bytearray(packet);struct.pack_into("<Q",b,at,v);bad(label,bytes(b))
for label,at,v in [("magic",0,0),("params17",8,17),("rows1025",16,1025),("slots1025",24,1025),("refs8193",32,8193),("term65",40,65),("reserved",48,1),("invalid_type_table",64,11),("invalid_kind",base,6),("type_disagrees",base+8,3),("wrong_output_first",base+16,2),("multi_literal",base+24,2),("non_normal_literal",base+32,256),("wrong_ref_offset",base+40,1),("bad_ref_count",base+48,17),("zero_operand",rb,0),("forward_operand",rb,n)]:mutate(label,at,v)
bad("truncated",packet[:-1]);bad("trailing",packet+b"\0");bad("short_output",packet,sz-1,ws+24);bad("short_workspace",packet,sz+17,ws-1)
mutate("later_row_invalid_kind",base+56,99);mutate("later_row_duplicate_output_slot",base+56+16,1)
mutate("late_const_wrong_operand_count",base+56+48,1)
mutate("late_type_table_invalid",64+8*(n-1),99)
# Signed source constant must be canonical sign-extended in wire, not a
# narrowed unsigned representation. Native rejects before any writes.
signed=next(f for f in synthetic["functions"] if f["name"]=="width_i8_u8")
sp,sn,sr=frame(signed["blocks"][0]);slots=len(sn);base2=64+8*slots
q=bytearray(sp);struct.pack_into("<Q",q,base2+32,128)
bad("signed_literal_not_sign_extended",bytes(q),32+16*len(sr)+8*(slots+1)+17,32*(slots+1)+24)
assert ctypes.string_at(owner._image_address,len(image))==image;owner._mapping.close()
assert validate_contract(R)==contract
report={"build":build,"actual_author_functions":126,"actual_native_liveness_receipts":len(live_receipts),"native_liveness_manifest_sha256":sha(LIVEMANIFEST.read_bytes()),"compact_graph_exact":True,"actual_final_author_bytes":len(actual),"actual_final_author_sha256":sha(actual),"actual_author_blocks":sum(x["label"]=="author" for x in rows),"actual_synthetic_blocks":sum(x["label"]=="controls" for x in rows),"synthetic_functions":len(synthetic["functions"]),"actual_fold_calls":len(rows)+len(refused),"actual_refusals":refused,"actual_decisions":rows,"decision_counts":stats,"maximum_slots":max_slots,"maximum_rows":max_rows,"maximum_refs":max_refs,"matching_current_cold":False,"default_changed":False,"target_execution":False,"production":False}
(D/"REPORT.json.gz").write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(",",":")).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ("build","actual_refusals","actual_decisions")},sort_keys=True))
