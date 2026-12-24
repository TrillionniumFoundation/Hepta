"""Historical admitted B3 image, newly submitted exact module sources.
This is development only. The prior cold did NOT include the new sources.
"""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,subprocess,sys
from pathlib import Path
R,D,COLD,B3=map(lambda x:Path(x).resolve(),sys.argv[1:5]);sys.path.insert(0,str(R))
from tools.qualify_hia_selfhost import compile_stage
sha=lambda b:hashlib.sha256(b).hexdigest()
cb=B3.read_bytes();cr=COLD.read_bytes();r=json.loads(cr)
assert sha(cb)=="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96" and sha(cr)=="87f573ad4108ca7c56090000127ce237b409dca1b69b53688b141626b6ff6643"
assert r["status"]=="COLD_SELFHOST_REPLAY_PASS" and r["returncode"]==0 and r["generation_sha256"]==[sha(cb)]*3 and len(r["checks"])==11 and all(x is True for x in r["checks"].values())
head="93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede";tree="4d6578c2aa6a3df253e675e6d3f53898c654e53b"
assert subprocess.check_output(["git","-C",str(R),"rev-parse",head+"^{tree}"]).decode().strip()==tree
paths={"lowering":"experiments/hia_arm64_native_hosted_scalar_module_lowering_20261224/module_lower.hepta","container":"experiments/hia_arm64_native_hosted_scalar_module_container_20261224/container.hepta"}
pins={"lowering":("e2f2c8fd7b39d713c23bd83b2a101e0ce925aad0574873c7e9ae38fa5100b1f7","f8d87cc2beb84891b46961e97b8f0c3ff3937baf9219a0255915be9d23ef4cb4"),"container":("a1430f25a2f88d686b74da21cf67349413ed551b387d8e86e273713352e61ec7","7bdcf6f5162e6638e3d17717abc44221e3e4834e2a7aade54b20294b9d546992")}
tools={x:sha((R/x).read_bytes()) for x in ("tools/qualify_hia_selfhost.py","tools/hia_selfhost_child.py")}
assert not D.exists();D.mkdir(mode=0o700);builds={};ac={}
for role,path in paths.items():
 src=subprocess.check_output(["git","-C",str(R),"show",head+":"+path]);assert sha(src)==pins[role][0] and path not in r["source_manifest"]
 folder=D/role;folder.mkdir()
 p,rec=compile_stage(folder,"first",B3,src);q,repeat=compile_stage(folder,"repeat",B3,src)
 assert p.read_bytes()==q.read_bytes() and sha(p.read_bytes())==rec["produced_sha256"]==repeat["produced_sha256"]
 source=folder/"source.hepta";source.write_bytes(src)
 ac[role]={"source_path":source.relative_to(D).as_posix(),"image_path":p.relative_to(D).as_posix(),"source_sha256":pins[role][0],"core_sha256":pins[role][1],"image_sha256":sha(p.read_bytes())}
 builds[role]={"first":{k:v for k,v in rec.items() if k!="produced_image"},"repeat":{k:v for k,v in repeat.items() if k!="produced_image"},"source_not_in_historical_cold":True}
assert B3.read_bytes()==cb and COLD.read_bytes()==cr and all(sha((R/x).read_bytes())==v for x,v in tools.items())
out={"historical_head":"85436eefdde44fa54220a1235ea49734c423e8c4","historical_cold_sha256":sha(cr),"compiler_sha256":sha(cb),"helper_source_head":head,"helper_source_tree":tree,"matching_current_cold":False,"development_only":True,"current_tool_hashes":tools,"helpers":ac,"builds":builds}
(D/"BUILD.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(ac,sort_keys=True))
