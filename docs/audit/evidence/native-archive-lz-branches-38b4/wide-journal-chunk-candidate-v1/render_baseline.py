from pathlib import Path
import gzip,hashlib,json,sys,time,zipfile,os
ROOT=Path(__file__).resolve().parent
def pin(b):
 return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def main():
 start=time.monotonic();r=ROOT/"reference"
 p=r/"tools/hia_selfhost_contract.py";b=p.read_bytes()
 if len(b)==445446:
  assert pin(b[:-1])["git_blob"]=="b86c04e0de14589302256d7aeacab49e124e02b1";p.write_bytes(b[:-1])
 raw=Path("/tmp/hepta-native-continuation-38b4-current-cold-original-001/readback/members/observation/SOURCE_BEFORE.json.gz").read_bytes()
 assert pin(raw)["git_blob"]=="179cc357d5134a14c020aa7c30110be522291d20"
 rows=json.loads(gzip.decompress(raw));mp={x["path"]:x for x in rows}
 selected=[x for x in rows if x["path"].endswith(".py") and x["path"].split("/")[0] in ("tools","hepta")]
 for x in selected:assert pin((r/x["path"]).read_bytes())=={k:x[k] for k in ("bytes","git_blob","sha256")},x["path"]
 sys.path.insert(0,str(r))
 from tools import generate_hia_cold_qualification_driver as a
 text=a.policy_source()
 (ROOT/"original-policy.py.txt").open("x").write(text)
 doc=a.document(text,"cold_qualification_driver")
 hia=a.render_assembly(doc).encode()
 m=json.loads(Path("/tmp/hepta-native-continuation-38b4-current-cold-original-001/readback/MANIFEST.json").read_bytes())
 member="chain/cold/source/examples/hia_bootstrap/cold_qualification_driver.hepta";item=next(x for x in m["members"] if x["path"]==member)
 with zipfile.ZipFile("/tmp/hepta-native-continuation-38b4-current-cold-original-001/original.zip") as z:
  baseline=z.read(member);assert pin(baseline)=={k:item[k] for k in ("bytes","git_blob","sha256")}
 assert hia==baseline
 (ROOT/"original.hepta").open("xb").write(hia)
 (ROOT/"original.core.json").open("x").write(json.dumps(doc,sort_keys=True,separators=(",",":"))+"\n")
 dependencies=[]
 for module in list(sys.modules.values()):
  f=getattr(module,"__file__",None)
  if f and str(f).startswith(str(r)+"/") and f.endswith(".py"):
   rel=str(Path(f).relative_to(r));assert pin(Path(f).read_bytes())=={k:mp[rel][k] for k in ("bytes","git_blob","sha256")}
   dependencies.append({k:mp[rel][k] for k in ("path","bytes","git_blob","sha256")})
 result={"schema":"hepta.audit.cold-driver-normal-author-baseline.v1","source_head":"1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0","full_python_reference_files":len(selected),"actual_imported_dependencies":sorted(dependencies,key=lambda x:x["path"]),"old_policy":pin(text.encode()),"hia":pin(hia),"original_full_hia_reproduced":True,"functions":len(doc["functions"]),"blocks":sum(len(f["blocks"]) for f in doc["functions"]),"ops":sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"]),"native_calls":0,"external_assembler_calls":0,"seconds":time.monotonic()-start}
 (ROOT/"BASELINE.json").open("x").write(json.dumps(result,indent=2,sort_keys=True)+"\n")
 print(json.dumps({k:v for k,v in result.items() if k!="actual_imported_dependencies"},sort_keys=True))
if __name__=="__main__":main()
