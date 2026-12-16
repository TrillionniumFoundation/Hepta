"""Read current immutable plan data; no project imports or product executions."""
from pathlib import Path
import hashlib,json,struct,time,zipfile
HERE=Path(__file__).resolve().parent
def pin(b):
 return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def main():
 start=time.monotonic()
 b=(HERE/"../readback/MANIFEST.json").read_bytes()
 assert pin(b)=={"bytes":760388,"git_blob":"e3dacee79405a11a14ac7580feb82e9b21aef29c","sha256":"d69ba05418483e9ce203712e89a76d9299ad0d2011590049bf14768ecfc8f527"}
 manifest=json.loads(b)
 selected=[r for r in manifest["members"] if r["path"].startswith("chain/cold/source/examples/hia_bootstrap/cold_plans/") and r["path"].endswith(".hiacases")]
 assert len(selected)==60 and len({r["path"] for r in selected})==60
 rows=[]
 with zipfile.ZipFile(HERE/"../original.zip") as z:
  for r in sorted(selected,key=lambda r:r["path"]):
   raw=z.read(r["path"]);assert pin(raw)=={k:r[k] for k in ("bytes","git_blob","sha256")}
   assert raw[:8]==b"HIAQPL01" and len(raw)>=32
   _,count,a,b=struct.unpack_from("<4Q",raw);assert a==b==0
   at=32
   for i in range(count):
    assert len(raw)-at>=32
    op,target,argc,size=struct.unpack_from("<4Q",raw,at)
    end=at+32+argc*8+size
    assert 1<=op<=17 and argc<=128 and size<=1048576 and end<=len(raw)
    at=end
   assert at==len(raw)
   rows.append({"path":r["path"],"label":Path(r["path"]).stem,"nodes":count,"pin":pin(raw)})
 assert sum(r["nodes"] for r in rows)==479890
 result={"schema":"hepta.audit.original-cold-complete-plans.v1","run_id":49752910836,"source_head":"1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0","actual_plan_count":60,"actual_plan_nodes":479890,"rows":rows,"product_executed":False,"whole_cold_qualified":False,"passed":True,"seconds":time.monotonic()-start}
 out=(json.dumps(result,indent=2,sort_keys=True)+"\n").encode();(HERE/"ACTUAL_PHASE_PLANS.json").open("xb").write(out)
 print(json.dumps({"result":pin(out),"seconds":result["seconds"],"count":60,"nodes":479890}))
if __name__=="__main__":main()
