"""Independent trace audit, no transaction execution."""
import json
from pathlib import Path
from hashlib import sha256

base=Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit("do not use -O")
raw=(base/"evidence.json").read_bytes()
assert sha256(raw).hexdigest()=="5f72a7a3094e909b754bb1cd7e39468f62ff5d0ec4b5099a82bc67579c1f3460"
d=json.loads(raw)
for name in ("owner_store.py","replay.py"):
    assert sha256((base/name).read_bytes()).hexdigest()==d["scripts"][name]
steps=["anonymous_synced","first_committed"]+[
    "anonymous_synced","receipt_synced","grant_synced","stage_synced","replaced","readback"]*8
phase,active="none","P"
for i,(row,point) in enumerate(zip(d["interruptions"],steps,strict=True),1):
    phase={2:"prepared",19:"published",31:"recovering",43:"rolled_back"}.get(i,phase)
    active={13:"C",37:"P"}.get(i,active)
    assert row==[i,point,phase,active,int(point=="stage_synced")]
assert d["stages_removed"]==8 and d["consecutive_orphans"]==[4,3,2,0]
assert all(d["controls"].values()) and d["owner_turnover_preserved"]==1
print("RECEIPT_MATCHED 50 boundaries, 8 registered stages, cleanup 4 -> 3 -> 2 -> 0")
