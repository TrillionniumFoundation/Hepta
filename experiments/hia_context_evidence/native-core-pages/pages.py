"""Replay fixed controller VM transcripts using a preselected HIA Core checker."""
from pathlib import Path
import ctypes
from hashlib import sha256
import json
import os
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__
assert len(sys.argv)==5, "use pages.py HEPTA EVIDENCE_ROOT CORE_MANIFEST EXPECTED_SHA256"
checkout, base, manifest = (Path(x).resolve(strict=True) for x in sys.argv[1:4])
expected_sha = sys.argv[4]
image = base/"native-resume-image"
for line in (image/"SHA256SUMS").read_text().splitlines():
    tag, name = line.split("  ")
    assert Path(name).name==name
    assert sha256((image/name).read_bytes()).hexdigest()==tag
sys.path.insert(0,str(image))
import pin, oracle
args = pin.parser().parse_args(["--checkout",str(checkout),"--evidence-root",str(base)])
root,_,controller,_ = pin.setup(args)
from hepta.hia_core_admission_native import CoreAdmissionSelection, SELECTOR, installed_core_admission
import hepta.hia_program as hp

owner = CoreAdmissionSelection(str(manifest),expected_sha)
identity = {k:v for k,v in owner.identity if not k.endswith("_path")}
assert identity["manifest_sha256"]==expected_sha
assert installed_core_admission(str(manifest)) is owner.admission
entry = owner.admission._entry
seen = []
wires = []


def observe(data,n,state,slen,arena,alen):
    owner.check()
    raw = ctypes.string_at(data,n)
    code = entry(data,n,state,slen,arena,alen)
    assert ctypes.string_at(data,n)==raw
    owner.check()
    seen.append((n,pin.sha(raw),code))
    wires.append(raw)
    return code


def no_host(*args,**kwargs):
    raise AssertionError("reference primitive or function checker was called")


def test_cases():
    trials = {}
    for kind in ("general","control"):
        seen.clear()
        wires.clear()
        result = oracle.run(root,controller,kind,"vm")
        frozen = json.loads((image/("oracle-"+kind+".json")).read_bytes())
        ledger = json.loads((image/(kind+".json")).read_bytes())
        assert result==frozen
        service, = [s for s in ledger["services"] if s["code"]==3]
        assert seen==[(n,h,0) for n,h in zip(service["sizes"],service["payloads"],strict=True)]
        trials[kind] = dict(vm=result,step=service["ordinal"],pages=list(seen),
                            functions=[len(json.loads(w)["functions"]) for w in wires],
                            reply=service["reply"])
    return trials


with (patch.object(owner.admission,"_entry",observe), patch.dict(os.environ,{SELECTOR:str(manifest)}),
      patch.object(hp,"_primitive_structure",no_host), patch.object(hp,"_verify_function",no_host)):
    trials = test_cases()
owner.check()
pin.verify()
report = dict(build=pin.COMPILER,controller=pin.CORE,native_core=identity,results=trials,
              controller_mode="vm",host_primitive_fallback=False,target_execution=False,
              combined_program_admitted=False)
print(json.dumps(report,sort_keys=True,indent=2))
