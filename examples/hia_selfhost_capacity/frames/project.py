"""Project a private function in a v4 program. No linking, execution or deployment."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parent))
import specialize as gate
from specialize import FIRST,UPDATED,PLAN,PLAN_CORE,EDITOR,digest,need,invoke,verify_program


def project(compiler,raw,helper,emit):
    need(0<len(raw)<=1048576,"source budget")
    original = verify_program(raw)
    need(json.loads(raw)["schema"]=="hepta.hia.composite.v4","v4 required")
    need(digest(compiler.read_bytes())==UPDATED,"reviewed compiler")
    rc,wire = invoke(compiler,FIRST+raw)
    need(rc==0 and json.loads(wire)==original.as_dict(),"frontend agreement")
    definition,tags,calls = gate.eligible(json.loads(wire),helper)
    with TemporaryDirectory() as tmp:
        editor = Path(tmp)/"projection"
        gate.build(compiler,editor)
        target,candidate,packet = gate.transform(editor,wire,helper)
    receipt = dict(schema="hepta.hia.private-loan-offer.v1",helper=helper,source=digest(raw),
                   source_core=original.sha256,wire=digest(wire),candidate=target.sha256,
                   exports=original.as_dict()["exports"],unchanged_parameter=definition["params"][-1],
                   removed_per_call=len(tags)-1,calls=len(calls),packet=digest(packet),plan=PLAN,
                   plan_core=PLAN_CORE,editor=EDITOR,assembler=UPDATED,object_emitted=emit,
                   published=False,executed=False,production_changed=False)
    if emit:
        rc,image = invoke(compiler,candidate)
        need(not rc,"object emission not supported for projected program")
        receipt["object_sha256"] = digest(image)
        receipt["object_bytes"] = len(image)
    else:
        image = b""
    need(digest(compiler.read_bytes())==UPDATED,"assembler changed")
    return receipt,candidate,image


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler",type=Path)
    parser.add_argument("--helper",required=True)
    parser.add_argument("--format",choices=("receipt","core","object"),default="receipt")
    args=parser.parse_args()
    try:
        report,core,image=project(args.compiler.resolve(strict=True),
                                  sys.stdin.buffer.read(1048577),args.helper,args.format=="object")
    except (ValueError,KeyError,OSError) as failure:
        print("Projection refused",failure,file=sys.stderr)
        raise SystemExit(2)
    if args.format=="receipt":
        print(json.dumps(report,sort_keys=True,indent=2))
    else:
        sys.stdout.buffer.write(core if args.format=="core" else image)
