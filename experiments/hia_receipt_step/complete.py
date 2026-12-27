"""Differential replay with native controller, Core checks and receipt. Fixed inputs only."""
import sys
import json
import tempfile
from pathlib import Path
from hashlib import sha256

assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
assert len(sys.argv)==6, "complete.py CHECKOUT KIND MANIFEST MANIFEST_PIN ROUNDS"
kind = sys.argv[2]
assert kind in ("general","control")
receipt_folder = Path(__file__).resolve().parent
base = receipt_folder.parent/"hia_context_evidence"
image = base/"native-resume-image"
assert sha256((image/"SHA256SUMS").read_bytes()).hexdigest()=="0d9340677de5cf003c2a1d5127a1b51e6bbdfb88d4505474930035536cddd708"
for line in (image/"SHA256SUMS").read_text().splitlines():
    digest,name=line.split("  ")
    assert sha256((image/name).read_bytes()).hexdigest()==digest
sys.path.insert(0,str(image))
import pin, emit, oracle, replay
args = pin.parser().parse_args(["--checkout",sys.argv[1],"--evidence-root",str(base)])
_,original,ctrl,source = pin.setup(args)
import abi_audit,combine,compose,elfcheck
tools = elfcheck.identity()
assert tools == {"ld":"0dcc0b9181fe2263dc83173d516728c3894eab796e32c498539dcb778ecfe6ad",
                 "objdump":"3df41b6f5929f1f3ae1d932ef6bffbde1333451808263bdccf2d6c43a14d5bd5"},tools
old = json.loads((image/"image.json").read_bytes())
assert old["tools"]==emit.TOOLS
obj,pieces,frames,emission=emit.object_pair(original,ctrl)
assert emission==old["emit"] or json.loads(json.dumps(emission))==old["emit"]
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    elfcheck.publish_inputs(d,{"program.o":obj,"visible.list":b"{ global: resume_pages; local: *; };\n"})
    command=elfcheck.FLAGS+["program.o","-lc","-o","resume.so"]
    assert command==old["ld"]
    elfcheck.tool(d,"ld",command)
    linked=(d/"resume.so").read_bytes()
    link,layout,resolved=elfcheck.check(linked,combine,pieces,pin.ENTRY,set())
    groups=emit.decode(d,"resume.so",pieces)
    text=combine.sections(linked,3)[".text"][1]
    physical=abi_audit.run(groups,text,link["start"],layout,resolved,pieces,frames,ctrl.as_dict()["functions"])
    rejected=emit.controls(d,groups,pieces,linked,layout,resolved,frames,ctrl.as_dict()["functions"])
    assert (d/"program.o").read_bytes()==obj and (d/"resume.so").read_bytes()==linked
assert elfcheck.identity()==tools
pin.verify()

from importlib.util import spec_from_file_location, module_from_spec
from unittest.mock import patch
from hepta.hia_core_admission_native import CoreAdmissionSelection
import relay, bridge
pins = {
    "native-resume-run/run.py": "af76062ec0ab59ba9451325f1447da0590a6afba191ebaee6ecc66c585b5b742",
    "native-resume-run/child.py": "4af674c8c565059363cc5ad0f393088b3e731cbcb29c063834a4957caac1fd6a",
    "receipt/run.py": "4d99939718e43c2e6615c2e23b4cbe5c8b063b9a9cd53167b8500011243fe25b",
    "receipt/issue.hepta": "16f9a42acdea6e13226afd57dcf830b03c5cc042e4d45f44212d80a3d1529c3c"
}
runner_folder = base/"native-resume-run"
for f,tag in pins.items():
    path = (receipt_folder/Path(f).name if f.startswith("receipt/") else base/f)
    assert pin.sha(path.read_bytes())==tag
sys.path.insert(0,str(runner_folder))


def get_module(name,path):
    spec = spec_from_file_location(name,path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


driver = get_module("controller_runner",runner_folder/"run.py")
provider = get_module("receipt_provider",receipt_folder/"run.py")
import child
assert driver.bind()==image and provider.STATIC==image
assert Path(child.__file__).resolve()==runner_folder/"child.py"
assert pin.sha(linked)==emit.IMAGE==child.IMAGE
assert child.CORE==pin.CORE and child.TARGET==pin.ENTRY
assert old["emit"]==json.loads(json.dumps(emission))
assert all(json.loads(json.dumps(value))==old[key] for key,value in
           (("link",link),("physical",physical),("static_controls",rejected)))
provider.read_static()
core,issue_obj,identity=provider.build()
assert issue_obj.sha256=="d37c64425f1837043b3c5e4256b0621168b59e0e789ee085fbbc9f3bfad75a4e"
manifest=Path(sys.argv[3]).resolve(strict=True)
owner=CoreAdmissionSelection(str(manifest),sys.argv[4])
ledger=json.loads((image/(kind+".json")).read_bytes())
service,=[s for s in ledger["services"] if s["code"]==3]
row,=[x for x in ledger["ledger"] if x[0]==service["ordinal"]]
digest_folder = base.parent/"hia_recovered_digest"
sys.path.insert(0,str(digest_folder))
import digest_bridge
assert Path(digest_bridge.__file__).resolve()==digest_folder/"digest_bridge.py"
ready,digest_meta=digest_bridge.prepare(args.checkout.resolve(strict=True))
digest_observations=[]
original=relay.answer
seen=[]
events=[]


def answer(code,state,a,b,raw):
    if code!=3:
        if code==2:
            assert not digest_observations and not b
            ordinal=relay.q(state,8)
            reply,observations=digest_bridge.batches(ready,digest_meta,kind,a,ordinal,int(sys.argv[5]))
            digest_observations.append(observations)
            events.append({"step":ordinal,"digest":"native-slices"})
            return ordinal,relay.q(state,24),2,reply,relay.FIXED,relay.FIXED
        return original(code,state,a,b,raw)
    assert not seen and row[1]==3 and pin.sha(raw)==ledger["source"]
    assert pin.sha(state)==row[7] and relay.q(state,8)==service["ordinal"]
    assert [len(a),len(b)]==service["sizes"] and [pin.sha(a),pin.sha(b)]==service["payloads"]
    approved, calls=provider.approve((a,b),owner)
    ids=tuple(bytes.fromhex(p.sha256) for p in approved)
    ticket=sha256(state).digest()+b"".join(ids)
    result,tests=provider.experiment(core,issue_obj,state,ticket,service,True)
    assert pin.sha(result)==service["reply"]
    assert sum(bool(t["native"]) for t in tests)==13 and len(tests)==14
    seen.append(dict(native_admissions=calls,tests=tests,receipt=pin.sha(result),size=len(result)))
    events.append(dict(step=service["ordinal"],core="native",receipt="native"))
    return relay.q(state,8),relay.q(state,24),3,result,*ids


with (patch.object(relay,"answer",answer),
      patch.object(relay,"digest_service",side_effect=AssertionError("host digest called")),
      patch.object(bridge,"receipt",side_effect=AssertionError("host receipt called"))):
    observation=driver.measure(base,ctrl,kind,args.checkout.resolve(strict=True),linked,False)
assert len(seen)==1 and len(events)==2 and len(digest_observations)==1
pin.verify()
owner.check()
provider.read_static()
driver.bind()
print(json.dumps(dict(schema="hia.receipt-session.v2",kind=kind,compiler=pin.COMPILER,
                      tools=tools,controller=pin.CORE,object=pin.sha(obj),image=pin.sha(linked),
                      registration=identity,manifest=sys.argv[4],services=events,
                      issue=seen[0],result=observation,host_receipt=False,host_digest=False,
                      digest=digest_observations[0],
                      controller_vm_compared=True,input_target_executed=False,whole_program=False),
                 separators=(",",":"),sort_keys=True))
