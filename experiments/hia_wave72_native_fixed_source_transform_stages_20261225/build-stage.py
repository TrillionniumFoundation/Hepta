"""Historical #2017 B3 development build of new original author fixed original source transform topology, no current admission."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import hashlib,json,sys
from pathlib import Path
assert sys.version_info[:3]==(3,12,16)
R,D,S,COLD,B3=map(lambda x:Path(x).resolve(),sys.argv[1:6]);sys.path.insert(0,str(R))
from tools.qualify_hia_selfhost import compile_stage
from tools.hia_selfhost_contract import validate_contract
from tools import build_hia_json_preflight as original_cold_owner
from hepta.hia_agent_assembly import assemble_program
sha=lambda b:hashlib.sha256(b).hexdigest()
cb=B3.read_bytes();cr=COLD.read_bytes();r=json.loads(cr)
assert sha(cr)=="17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f" and sha(cb)=="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
assert r["status"]=="COLD_SELFHOST_REPLAY_PASS" and r["returncode"]==0 and r["generation_sha256"]==[sha(cb)]*3 and all(v is True for v in r["checks"].values())
assert Path(original_cold_owner.__file__).resolve()==R/"tools/build_hia_json_preflight.py"
assert Path(sys.modules[compile_stage.__module__].__file__).resolve()==R/"tools/qualify_hia_selfhost.py"
assert Path(sys.modules[validate_contract.__module__].__file__).resolve()==R/"tools/hia_selfhost_contract.py"
assert Path(sys.modules[assemble_program.__module__].__file__).resolve().is_relative_to(R/"hepta")
contract=validate_contract(R);root_hash=sha((R/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
source_map=original_cold_owner.admit_cold_build(cb,cr)
# The build root is historical; separately bind the actual contemporary comparison root.
Q=Path(sys.argv[6]).resolve();comparison_support=Q/'docs/HIA_SELFHOST_CORE_SUPPORT.json'
comparison_raw=comparison_support.read_bytes();comparison=json.loads(comparison_raw)
assert sha(comparison_raw)=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380' and len(comparison['source_identity']['files'])==5557
assert type(source_map) is dict and len(source_map)==5418 and source_map==r["source_manifest"]
source_map_sha=sha(json.dumps(source_map,sort_keys=True,separators=(",",":")).encode("ascii"))
assert source_map_sha=="e975fbaab3644b71fd55c66c50aa93b61e484532fc1c4f710b6cac16ee2fb05c"
assert sha(Path(original_cold_owner.__file__).read_bytes())=="e91b2279dd55d56afc7d870d5de9b186a4f0d3e7c4ec7eaee49f632f749a2b27"
src=S.read_bytes();core=assemble_program(src);assert sha(src) not in r["source_manifest"].values()
assert not D.exists();D.mkdir();first,a=compile_stage(D,"first",B3,src);repeat,b=compile_stage(D,"repeat",B3,src)
assert first.read_bytes()==repeat.read_bytes() and sha(first.read_bytes())==a["produced_sha256"]==b["produced_sha256"]
assert validate_contract(R)==contract and B3.read_bytes()==cb and COLD.read_bytes()==cr and S.read_bytes()==src
assert original_cold_owner.admit_cold_build(B3.read_bytes(),COLD.read_bytes())==source_map
assert comparison_support.read_bytes()==comparison_raw
out={"historical_2017_head":"ce21ea3563628dc4388d56e6217e59b0d09ebbd9","historical_cold_sha256":sha(cr),"historical_B3_sha256":sha(cb),"original_full_historical_admit_cold_build_before_after":True,"historical_full_source_map_count":len(source_map),"historical_full_source_map_sha256":source_map_sha,"historical_original_admission_source_sha256":sha(Path(original_cold_owner.__file__).read_bytes()),"new_source_absent_historical_cold":True,"comparison_source_role":"exact W57 bounded comparison source contract, distinct from admitted historical development compiler root","current_support_sha256":root_hash,"current_support_files":len(contract["source_identity"]["files"]),"comparison_support_sha256":sha(comparison_raw),"comparison_support_files":len(comparison["source_identity"]["files"]),"matching_current_cold":False,"development_only":True,"source_sha256":sha(src),"core_sha256":core.sha256,"actual_image_sha256":sha(first.read_bytes()),"actual_image_bytes":len(first.read_bytes()),"first_receipt":{k:v for k,v in a.items() if k!="produced_image"},"repeat_receipt":{k:v for k,v in b.items() if k!="produced_image"}}
(D/"BUILD.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps({k:v for k,v in out.items() if "receipt" not in k},sort_keys=True))
