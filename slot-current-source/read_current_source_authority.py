"""Actual current-root source admission using the unchanged inverse algorithms."""
from pathlib import Path
import argparse, hashlib, json, sys
p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
root=a.root.resolve(strict=True)
sys.path.insert(0,str(root))
from tests import hia_slot_worker_terminal as producer
from tools import read_hia_slot_worker_terminal as reader
from tools.read_hia_slot_mechanical_installed import Captures
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
        "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
authority=producer.SourceAuthority(root)
captured=Captures()
independent=reader.admit_source_authority(captured,root)
assert independent==authority.summary()
assert len(authority.originals)==8
for name,raw in authority.originals.items():
    assert producer.pin(raw)==authority.value["source_successors"][name]["original"]
    assert authority.summary()["current_sources"][name]==producer.pin((root/name).read_bytes())
authority.finish();captured.stable()
a.output.mkdir(exist_ok=False)
for name,raw in authority.originals.items():
    target=a.output/"recovered-originals"/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    assert target.read_bytes()==raw
report={"schema":"hepta.hia.slot-actual-current-source-authority-readback.v1","passed":True,
    "source_root":str(root),"source_subset_only":True,"product_or_native_executed":False,
    "retained_fixture_view_used":False,"producer_and_independent_reader_equal":True,
    "complete_current_sources":{name:pin((root/name).read_bytes()) for name in authority.originals},
    "complete_original_sources":{name:pin(raw) for name,raw in authority.originals.items()},
    "producer_captured":{name:pin(raw) for name,raw in authority.captured.items()},
    "reader_captured":{str(path.relative_to(root)):pin(raw) for path,raw in captured.files.items()},
    "authority":authority.summary(),"current_relation_bytes":pin(producer.CURRENT_RELATIONS_JSON)}
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode();(a.output/"report.json").write_bytes(raw)
print(json.dumps({"passed":True,"complete_current_and_original_sources":8,
    "producer_captured_files":len(authority.captured),"reader_captured_files":len(captured.files),
    "report":pin(raw),"product_or_native_executed":False},sort_keys=True))
