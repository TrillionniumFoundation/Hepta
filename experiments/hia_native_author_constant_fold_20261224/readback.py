"""Independent persisted original-author fold output readback."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,struct,sys
from pathlib import Path
from copy import deepcopy
R,D=map(lambda x:Path(x).resolve(),sys.argv[1:3]);sys.path.insert(0,str(R))
from tools.generate_hia_selfhost import document,compact_authoring_cfg,fold_authoring_constants
from tools.hia_selfhost_contract import validate_contract
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from relay import frame,apply
from fixtures import controls
sha=lambda b:hashlib.sha256(b).hexdigest();raw=gzip.decompress((D/"REPORT.json.gz").read_bytes());r=json.loads(raw)
assert sha((R/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())==r["build"]["current_support_sha256"];contract=validate_contract(R)
assert sha((D/"built/first.image.bin").read_bytes())==r["build"]["actual_image_sha256"] and (D/"built/first.image.bin").read_bytes()==(D/"built/repeat.image.bin").read_bytes()
it=iter(r["actual_decisions"]);counts={"keep":0,"literal":0,"duplicate":0,"dead_literal":0}
def check(doc,label):
 verify_program(doc);out=deepcopy(doc)
 for f in out["functions"]:
  for i,b in enumerate(f["blocks"]):
   x=next(it);assert (x["label"],x["function"],x["block"])==(label,f["name"],b["id"])
   packet,names,records=frame(b);assert sha(packet)==x["frame_sha256"]
   actual=bytes.fromhex(x["actual_output_hex"]);assert sha(actual)==x["actual_output_sha256"] and len(actual)==x["actual_return"]
   assert struct.unpack_from("<Q",actual,24)[0]==struct.unpack_from("<Q",packet,40)[0]
   result,c=apply(b,names,records,actual);assert c==x["counts"];f["blocks"][i]=result
   for k,v in c.items():counts[k]+=v
 verify_program(out);assert out==fold_authoring_constants(doc);return out
rawdoc,_=document(compact=False);compact=compact_authoring_cfg(rawdoc);out=check(compact,"author");actual=render_assembly(out).encode()
assert actual==(R/"examples/hia_bootstrap/selfhost.hepta").read_bytes() and sha(actual)==r["actual_final_author_sha256"]
check(controls(),"controls");assert next(it,None) is None and counts==r["decision_counts"]
for n in r["actual_refusals"]:
 assert n["actual_status"]==0xfffffffd and n["input_and_guards_unchanged"] and n["actual_output_sha256"]==sha(b"\xa5"*n["output_bytes"]) and n["actual_workspace_sha256"]==sha(b"\x6b"*n["workspace_bytes"])
assert validate_contract(R)==contract
print(json.dumps({"report_sha256":sha(raw),"all_native_blocks_rechecked":len(r["actual_decisions"]),"actual_author_functions":r["actual_author_functions"],"actual_final_author_sha256":sha(actual),"actual_malformed_refusals":len(r["actual_refusals"]),"decision_counts":counts,"hosted_reference_only":True,"matching_current_cold":False},sort_keys=True))
