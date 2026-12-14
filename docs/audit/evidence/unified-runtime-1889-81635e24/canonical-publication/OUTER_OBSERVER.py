from pathlib import Path
import hashlib,json,os,sys,time,traceback
os.umask(0o022)
run=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1")
out=run/"canonical-attempt-v1"
expected=json.loads("{\"canonical-preparation-v1/produce-canonical-publication.py\":{\"bytes\":13173,\"sha256\":\"ad3118cb431e0f0278a1c1f3b2564cf84a27ba2f07bc85079feecdb31ffca7c0\"},\"canonical-preparation-v1/PLAN.json\":{\"bytes\":2244,\"sha256\":\"cc589167e11f26adad122e6342df28706c3a7b6999e5e7d9cdc93311daec469b\"},\"public-native-chain-owner/RESULT.json\":{\"bytes\":11540,\"sha256\":\"21a1ab33e9a657bd80a815e2ceb0a5ea89952e5ddfb58ae61b0c597a5220d7d3\"},\"chain/qualification.json\":{\"bytes\":66978,\"sha256\":\"01fae7a860c21fb8a087f45774e489f3850b2d34db03eb2a71bc5f70799eaa2c\"}}")
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def enc(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
retained={n:(run/n).read_bytes() for n in expected}
assert all(pin(retained[n])==expected[n] for n in expected)
assert not out.exists()
out.mkdir(mode=0o700)
program=retained["canonical-preparation-v1/produce-canonical-publication.py"]
(out/"EXECUTED_OBSERVER.py").write_bytes(program)
r={"schema":"hepta.audit.unified-1889-canonical-outer.v1","passed":False,"outer_seconds":5400,"prior_pins":expected,"executed_observer":pin(program),"new_cold_executed":False,"whole_native_delivery_qualified":False,"default_public_both_profiles_qualified":False,"ledger_image_qualified":False,"production_activated":False}
def save():
 p=out/"RESULT.pending.json";p.write_bytes(enc(r));p.replace(out/"RESULT.json")
save();t=time.monotonic_ns();rc=1
try:
 exec(compile(program,str(run/"canonical-preparation-v1/produce-canonical-publication.py"),"exec"),{"__name__":"__main__"})
 rc=0
except SystemExit as e:rc=e.code if isinstance(e.code,int) else 1
except BaseException:r["error"]=traceback.format_exc()
finally:
 r["returncode"]=rc;r["elapsed_ns"]=time.monotonic_ns()-t
 r["prior_inputs_unchanged"]=all((run/n).read_bytes()==b for n,b in retained.items())
 r["executed_observer_unchanged"]=(out/"EXECUTED_OBSERVER.py").read_bytes()==program
 owner=run/"canonical-publication-v1/OWNER.json"
 if owner.exists():
  b=owner.read_bytes();q=json.loads(b);r["owner"]={"path":str(owner),**pin(b)}
  r["passed"]=rc==0 and q.get("passed") is True and q.get("published_members")==13 and q.get("native_product_count")==10
 r["passed"]=r["passed"] and r["prior_inputs_unchanged"] and r["executed_observer_unchanged"]
 save();print("CANONICAL_OUTER_RESULT",json.dumps(r,sort_keys=True),flush=True)
raise SystemExit(0 if r["passed"] else 1)
