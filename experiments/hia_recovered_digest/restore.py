"""Recovery aid, not the original invoker. Only trusted, reviewed source may be used.
Run Python -I -B restore.py --checkout PINNED_V --evidence-root PRIOR_EXPERIMENTS.
Generates a temporary ELF for hash comparison. Never loads generated code.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import argparse,json,sys

def need(ok,label):
    if not ok:
        raise ValueError(label)

def check(b,h):
    need(sha256(b).hexdigest()==h,"identity "+h)
    return b

here=Path(__file__).resolve().parent
need(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
p=argparse.ArgumentParser()
p.add_argument("--checkout",type=Path,required=True)
p.add_argument("--evidence-root",type=Path,required=True)
args=p.parse_args()
m=json.loads((here/"record.json").read_bytes())
d=args.evidence_root.resolve(strict=True)/"native-resume-image"
for line in check((d/"SHA256SUMS").read_bytes(),m["inventory"]["image"]).decode().splitlines():
    h,n=line.split("  ")
    f=d/n
    need(f.resolve()==f and f.parent==d,"flat")
    check(f.read_bytes(),h)
sys.path.insert(0,str(d))
import pin,emit
pin.setup(args)
import elfcheck
OTHER_TOOLS={"ld":"0dcc0b9181fe2263dc83173d516728c3894eab796e32c498539dcb778ecfe6ad","objdump":"3df41b6f5929f1f3ae1d932ef6bffbde1333451808263bdccf2d6c43a14d5bd5"}
original_tools=elfcheck.identity()
need(original_tools in (emit.TOOLS, OTHER_TOOLS), "approved toolset")
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
lib=check((args.checkout/"examples/hia_bootstrap/sha256.hepta").read_bytes(),m["library"])
service=check((here/"service.hepta").read_bytes(),m["service"])
prefix=b"hia-asm.v2 hepta.hia.program.v9 digest_batches\n"+lib.split(b"\n",1)[1]+service
need(elfcheck.identity()==original_tools,"link tools")
sys.path.append(str(here))
import author,window
prev=None
for k,source in [("digest",author.build()),("slices",window.build())]:
    t=m[k]
    ctrl=assemble_program(prefix+check(source,t["batch"]))
    need(verify_program(ctrl.canonical_bytes).sha256==ctrl.sha256==t["core"],"Core")
    obj=emit_program_machine(ctrl,foreign_buffer_exports=(("respond",1048576),))
    need(obj.core_sha256==obj.input_sha256==t["core"] and obj.machine_plan_sha256 is None,"binding")
    if prev is not None:
        need(prev[0]==ctrl.as_dict()["functions"][:7],"definitions")
        need(prev[1]==obj.text_bytes[:37038],"text prefix")
    prev=(ctrl.as_dict()["functions"][:7],obj.text_bytes[:37038])
    with TemporaryDirectory() as temp:
        f=Path(temp)
        elfcheck.publish_inputs(f,{"program.o":check(obj.object_bytes,t["object"]),"visible.list":b"{ global: respond; local: *; };\n"})
        elfcheck.tool(f,"ld",elfcheck.FLAGS+["program.o","-lc","-o","digest.so"])
        check((f/"digest.so").read_bytes(),t["image"])
    print(k,"static check",ctrl.sha256,t["image"])
pin.verify()
need(elfcheck.identity()==original_tools,"stable tools")
