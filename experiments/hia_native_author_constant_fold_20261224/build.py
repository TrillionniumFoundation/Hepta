"""Historical #1953 B3 development build of new author fold helper, no current admission."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import hashlib,json,sys
from pathlib import Path
R,D,S,COLD,B3=map(lambda x:Path(x).resolve(),sys.argv[1:6]);sys.path.insert(0,str(R))
from tools.qualify_hia_selfhost import compile_stage
from tools.hia_selfhost_contract import validate_contract
from hepta.hia_agent_assembly import assemble_program
sha=lambda b:hashlib.sha256(b).hexdigest()
cb=B3.read_bytes();cr=COLD.read_bytes();r=json.loads(cr)
assert sha(cr)=="2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b" and sha(cb)=="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
assert r["status"]=="COLD_SELFHOST_REPLAY_PASS" and r["returncode"]==0 and r["generation_sha256"]==[sha(cb)]*3 and all(v is True for v in r["checks"].values())
contract=validate_contract(R);root_hash=sha((R/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
src=S.read_bytes();core=assemble_program(src);assert sha(src) not in r["source_manifest"].values()
assert not D.exists();D.mkdir();first,a=compile_stage(D,"first",B3,src);repeat,b=compile_stage(D,"repeat",B3,src)
assert first.read_bytes()==repeat.read_bytes() and sha(first.read_bytes())==a["produced_sha256"]==b["produced_sha256"]
assert validate_contract(R)==contract and B3.read_bytes()==cb and COLD.read_bytes()==cr and S.read_bytes()==src
out={"historical_1953_head":"ab331cc2189cd0e0a201eeab8cc0508f0ffe2586","historical_cold_sha256":sha(cr),"historical_B3_sha256":sha(cb),"new_source_absent_historical_cold":True,"current_1980_head":"0a1c8234d24ab340d51db2eaf8ea43da21a56c1e","current_1980_tree":"327c81632daa9a07bed1ef6a1fca444dd4ec2c20","current_support_sha256":root_hash,"current_support_files":len(contract["source_identity"]["files"]),"matching_current_cold":False,"development_only":True,"source_sha256":sha(src),"core_sha256":core.sha256,"actual_image_sha256":sha(first.read_bytes()),"actual_image_bytes":len(first.read_bytes()),"first_receipt":{k:v for k,v in a.items() if k!="produced_image"},"repeat_receipt":{k:v for k,v in b.items() if k!="produced_image"}}
(D/"BUILD.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps({k:v for k,v in out.items() if "receipt" not in k},sort_keys=True))
