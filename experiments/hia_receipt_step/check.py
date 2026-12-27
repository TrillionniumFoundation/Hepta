"""Read-only check of three replay modes on the same two frozen cases."""
from pathlib import Path
from hashlib import sha256
import json
import sys

HERE = Path(__file__).resolve().parent
STATIC = HERE.parent/"hia_context_evidence"/"native-resume-image"
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
digest = lambda p:sha256(p.read_bytes()).hexdigest()
records = json.loads((HERE/"observed.json").read_bytes())
expected = {"general":(35,34,20944),"control":(24,23,14032)}
assert records["script"]==digest(HERE/"run.py")
assert records["source"]==digest(HERE/"issue.hepta")
assert set(records["sessions"])==set(expected)
for kind,(pairs,step,size) in expected.items():
    variants = records["sessions"][kind]
    assert set(variants)=={"vm","compare","no_reference"}
    source = json.loads((STATIC/(kind+".json")).read_bytes())
    oracle = json.loads((STATIC/("oracle-"+kind+".json")).read_bytes())
    service, = [s for s in source["services"] if s["code"]==3]
    assert service["ordinal"]==step
    assert variants["compare"]["observation"]==variants["no_reference"]["observation"]
    assert variants["compare"]["receipt_program"]==variants["vm"]["receipt_program"]==variants["no_reference"]["receipt_program"]
    for mode,v in variants.items():
        assert v["kind"]==kind and not v["controller_native"] and not v["input_program_executed"]
        assert v["receipt_native"]==(mode!="vm")
        assert v["host_reference_compared"]==(mode!="no_reference")
        assert v["admission_manifest"]==records["manifest"]
        assert not v["whole_program_authority"] and v["summary"]==oracle
        assert oracle["pairs"]==pairs and oracle["response_refusals"]==14
        assert v["receipt_program"]["source"]==records["source"]
        assert v["receipt_program"]["object"]==records["object"]
        o = v["observation"]
        assert o["bytes"]==size and o["receipt"]==service["reply"]
        assert o["step"]==step and o["pages"]==service["payloads"]
        assert o["state"]==source["ledger"][step-1][7]
        assert [(a["size"],a["sha256"],a["status"]) for a in o["native_admissions"]]==[
            (n,p,0) for n,p in zip(service["sizes"],service["payloads"],strict=True)]
        tests = o["tests"]
        assert len(tests)==len({x["case"] for x in tests})==14
        assert [t["status"] for t in tests]==[size,1,1,2,2,2,3,2,2,4,4,4,6,7]
        for t,base in zip(tests,variants["vm"]["observation"]["tests"],strict=True):
            assert {**t,"native":None}==base
            active = mode!="vm" and t["case"]!="allocation"
            assert bool(t["native"])==active
            if active:
                assert t["native"]==records["native"]
    print(kind,"PASS",step,size,pairs)
