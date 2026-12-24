"""Genuine original Rust and actual HCL2 NDU advisory for the same training-only portfolios."""
from pathlib import Path
from fractions import Fraction
import ctypes,hashlib,json,statistics,subprocess,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);G=Path(sys.argv[2]).resolve(strict=True);TARGET=Path(sys.argv[3]).resolve(strict=True)
ORACLE=Path(sys.argv[4]).resolve(strict=True);IDENTITY=Path(sys.argv[5]).resolve(strict=True);ORACLE_SCRIPT=Path(sys.argv[6]).resolve(strict=True)
OUT=Path(sys.argv[7]).resolve();OUT.mkdir(exist_ok=False)
sys.path.insert(0,str(ROOT))
from hepta.hia_json_preflight_native import NativeHiaJsonImage
Q=1<<32;DOMAIN=b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"
def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def dig(x):return sha(canon(x))
def q(x):return round(x*Q)
report=json.loads((G/"report.json").read_bytes());inventory=json.loads((G/"candidate-inventory.json").read_bytes());assert report["actual_proved_complete_portfolios"]==len(inventory)==64
assert sha((G/"candidate-inventory.json").read_bytes())==report["candidate_inventory_sha256"]
train=report["training"];tc=dig({"training":train,"core":report["core_sha256"],"candidate_inventory_sha256":report["candidate_inventory_sha256"]})
baseline=Fraction(train["median"]["ordinary"]);assert baseline>0
cases=[];objective_docs=[]
for mode in ("point_estimate","bounded_dispersion"):
 objective={"scope":"finite training-only 64 proof-gated portfolio choices; CPU benefit vs ordinary six-leaf workload",
            "training_receipt":tc,"candidate_inventory":report["candidate_inventory_sha256"],
            "utility":"1 - candidate median thread CPU / baseline ordinary median, single event",
            "uncertainty":"zero point estimate only" if mode=="point_estimate" else "max absolute training deviation divided by (ordinary median+deviation), modeled bounded empirical dispersion, not a probability",
            "risk":"zero modeled risk, no global safety claim","resource":"zero resource difference for controlled local CPU comparison"}
 od=dig(objective);sd=dig({"objective":od,"training":tc,"profile":mode})
 def cand(cid,instant,unc,verified,support):
  return {"id":cid,"verification_digest":dig({"candidate":cid,"scope":"exact finite proof and training fixture","verified":verified,"support":support}),
          "support_digest":dig({"candidate":cid,"support":support,"training":tc}),"verified":verified,"terminal_q32":0,
          "resource_cost_q32":0,"risk_q32":0,"uncertainty_q32":unc,"events":[{"discount_q32":Q,"instant_q32":instant,
          "event_digest":dig({"candidate":cid,"value":instant,"objective":od}),"preference_digest":od}]}
 cs=[cand("abstain",0,0,True,tc)]
 for name,info in sorted(inventory.items()):
  assert info["proof_ok"]
  median=Fraction(train["median"][name]);v=q(1-median/baseline)
  dev=max(abs(Fraction(x)-median) for x in train["cpu_ns"][name]);u=0 if mode=="point_estimate" else q(dev/(baseline+dev))
  cs.append(cand(name,v,u,True,info["proof_sha256"]))
 cs.append(cand("unverified_shortcut",100*Q,0,False,tc))
 req={"schema":"hepta.hia.ndu.request.v1","objective_digest":od,"snapshot_digest":sd,"generation":1,"utility_unit":"q32","resource_unit":"modeled-work","risk_unit":"probability","resource_budget_q32":Q,"risk_ceiling_q32":Q//4,"candidates":cs}
 raw=canon(req);assert len(raw)<=128*1024
 cases.append({"id":mode,"profile":"owned_wire_128k","wire_hex":raw.hex(),"expected":"accepted"});objective_docs.append({"mode":mode,"bytes":len(raw),"sha256":sha(raw),"objective":objective})
(OUT/"cases.json").write_text(json.dumps(cases,indent=2,sort_keys=True)+"\n")
(OUT/"objectives.json").write_text(json.dumps(objective_docs,indent=2,sort_keys=True)+"\n")
subprocess.run([sys.executable,"-B",str(ORACLE_SCRIPT),"--oracle-hepta-root",str(ORACLE),"--identity",str(IDENTITY),
                "--cases",str(OUT/"cases.json"),"--output",str(OUT/"original.json")],check=True,timeout=60)
original=json.loads((OUT/"original.json").read_bytes())
assert original["binary_sha256"]=="c497498d2e3743d0074a5cf0b3c31fe9b4e2823d87e88bbdf6c5061827925cf6"
selection=(TARGET/"final_response_owner_128k-selection.json").read_bytes();m=json.loads(selection)
assert sha(selection)=="1cf5786d2dae0e3934d28970ff25d2c87193750a7046db92ccb58424c461a782"
payload=(TARGET/"final_response_owner_128k.linked").read_bytes();image=payload[:-256]
assert sha(payload)==m["linked_payload_sha256"] and sha(image)==m["linked_image_sha256"]
binding=bytes.fromhex(m["core_sha256"])+bytes.fromhex(m["ordered_object_set_sha256"])+bytes.fromhex(m["linked_image_sha256"])
import struct
d=struct.unpack("<32Q",payload[-256:]);assert d[1]==2 and d[2]==len(image) and d[8]==5
owner=NativeHiaJsonImage(image,sha(image));assert ctypes.string_at(owner._image_address,len(image))==image
f=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p)(owner._image_address+d[4])
obs=[]
for c,z in zip(cases,original["rows"],strict=True):
 assert c["id"]==z["id"] and z["status"]=="returned",(c["id"],z.get("error"))
 response=z["response"];ident={"authority":"DENY_ALL","profile":"hia-direct-q32-owned-advisory-v1","provider_binding_digest":sha(DOMAIN+binding),"safety_certificate":False,"schema":"hepta.hia.experimental.ndu-native-identity.v1"}
 expected=canon({**response,"schema":"hepta.hia.experimental.ndu-response.v1","identity":ident})
 raw=bytes.fromhex(c["wire_hex"]);init=b"\xa5"*440960;guard=b"\xcc"*32
 bufs=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in (raw,init,binding)]
 args=[x for a,v in zip(bufs,(raw,init,binding)) for x in (ctypes.addressof(a)+32,len(v))]
 slots=(ctypes.c_uint64*10)(*args,720960,0,600000,0);ret=(ctypes.c_uint64*2)(0xdeadbeef,0x1212)
 st=f(slots,ret);assert st==0 and ret[0]==len(expected) and ret[1]==0x1212 and list(slots)==args+[720960,0,600000,0]
 assert bufs[0].raw==guard+raw+guard and bufs[2].raw==guard+binding+guard and bufs[1].raw==guard+expected+init[len(expected):]+guard
 r={"mode":c["id"],"native_exact":True,"response_sha256":sha(expected),"output_bytes":len(expected),"disposition":response["disposition"],"advisory_candidate_id":response["advisory_candidate_id"],"pareto_candidate_ids":response["pareto_candidate_ids"],"rejected":response["rejected"]}
 assert "unverified_shortcut" not in response["pareto_candidate_ids"] and response["advisory_candidate_id"]!="unverified_shortcut"
 if c["id"]=="point_estimate":assert response["advisory_candidate_id"]==report["selected"],r
 obs.append(r)
assert ctypes.string_at(owner._image_address,len(image))==image;owner._mapping.close()
j={"schema":"hepta.audit.experimental.ndu-measured-global-portfolio-observation.v1","training_receipt_sha256":tc,"original_binary_sha256":original["binary_sha256"],"original_receipt_sha256":original["build_receipt_sha256"],
   "actual_hcl2_selection_sha256":sha(selection),"actual_native_response_calls":len(obs),"observations":obs,"train_only":True,
   "heldout_not_used_for_request":True,"production_activated":False,"scope":"finite actual measured portfolio advisory, not adoption or universal optimization"}
(OUT/"report.json").write_text(json.dumps(j,indent=2,sort_keys=True)+"\n");print(json.dumps(j,sort_keys=True))
