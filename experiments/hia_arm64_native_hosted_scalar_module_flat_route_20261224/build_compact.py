"""Fresh corrected distinct container source; original refused source never retried."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import json,hashlib,sys,subprocess
from pathlib import Path
R,D,OLD,S,COLD,B3=map(lambda x:Path(x).resolve(),sys.argv[1:7]);sys.path.insert(0,str(R))
from tools.qualify_hia_selfhost import compile_stage
from hepta.hia_agent_assembly import assemble_program
sha=lambda b:hashlib.sha256(b).hexdigest()
cb=B3.read_bytes();cr=COLD.read_bytes();cold=json.loads(cr)
assert sha(cb)=="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96" and sha(cr)=="87f573ad4108ca7c56090000127ce237b409dca1b69b53688b141626b6ff6643" and cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and cold["generation_sha256"]==[sha(cb)]*3 and all(v is True for v in cold["checks"].values())
old_raw=(OLD/"container/first.input.bin").read_bytes();old_receipt=json.loads((OLD/"container/first.receipt.json").read_bytes())
assert sha(old_raw)=="a1430f25a2f88d686b74da21cf67349413ed551b387d8e86e273713352e61ec7" and old_receipt["core_u32"]==4294967295 and old_receipt["workspace_header"]["40"]==15 and old_receipt["workspace_header"]["24"]==17767 and old_receipt["output_unchanged"] and old_receipt["source_unchanged"]
line=old_raw.splitlines()[374];assert line.startswith(b"  jump b6(") and line.count(b",")==16
old_core=assemble_program(old_raw);wide=[(f["name"],b["id"],len(b["params"])) for f in old_core.as_dict()["functions"] for b in f["blocks"] if len(b["params"])>16];assert len(wide)==11
new=S.read_bytes();new_core=assemble_program(new);assert sha(new)=="c95dc910568844e3759c37f9c7cc078f2fb9417ced56dd5e8c09cb6e6699d7b7" and new_core.sha256=="a17b6f135db8bf1e24656ffa7e8a60456f197e92cc21081cb70a711f3865a0ad"
maxparams=max(len(b["params"]) for f in new_core.as_dict()["functions"] for b in f["blocks"]);assert maxparams<=16
tools={x:sha((R/x).read_bytes()) for x in ("tools/qualify_hia_selfhost.py","tools/hia_selfhost_child.py")}
assert not D.exists();D.mkdir(mode=0o700)
# Preserve two already successful lowering builds; no retry, exact existing bytes copied only.
l=D/"lowering";l.mkdir();L=OLD/"lowering";source=(L/"source.hepta").read_bytes();first=(L/"first.image.bin").read_bytes();repeat=(L/"repeat.image.bin").read_bytes()
assert sha(source)=="e2f2c8fd7b39d713c23bd83b2a101e0ce925aad0574873c7e9ae38fa5100b1f7" and first==repeat and sha(first)=="58f192f6d974de02bc6641c82c0df7c6eb15c755a8389ceb66a90956ba83c7a2"
(l/"source.hepta").write_bytes(source);(l/"first.image.bin").write_bytes(first)
c=D/"container";c.mkdir();out,rec=compile_stage(c,"first",B3,new);other,rr=compile_stage(c,"repeat",B3,new);assert out.read_bytes()==other.read_bytes() and sha(out.read_bytes())==rec["produced_sha256"]==rr["produced_sha256"]
(c/"source.hepta").write_bytes(new)
def norm(r):return {k:v for k,v in r.items() if k!="produced_image"}
helpers={"lowering":{"source_path":"lowering/source.hepta","image_path":"lowering/first.image.bin","source_sha256":sha(source),"core_sha256":"f8d87cc2beb84891b46961e97b8f0c3ff3937baf9219a0255915be9d23ef4cb4","image_sha256":sha(first)},"container":{"source_path":"container/source.hepta","image_path":"container/first.image.bin","source_sha256":sha(new),"core_sha256":new_core.sha256,"image_sha256":sha(out.read_bytes())}}
assert B3.read_bytes()==cb and COLD.read_bytes()==cr and all(sha((R/k).read_bytes())==v for k,v in tools.items()) and (OLD/"container/first.input.bin").read_bytes()==old_raw
report={"historical_head":"85436eefdde44fa54220a1235ea49734c423e8c4","historical_cold_sha256":sha(cr),"compiler_sha256":sha(cb),"helper_source_head":"93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede","matching_current_cold":False,"development_only":True,"current_tool_hashes":tools,"helpers":helpers,"original_container_refusal":old_receipt,"original_container_wide_blocks":wide,"corrected_max_block_parameters":maxparams,"builds":{"lowering":{"first":norm(json.loads((L/"first.receipt.json").read_bytes())),"repeat":norm(json.loads((L/"repeat.receipt.json").read_bytes()))},"container":{"first":norm(rec),"repeat":norm(rr)}}}
(D/"BUILD.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps(helpers,sort_keys=True))
