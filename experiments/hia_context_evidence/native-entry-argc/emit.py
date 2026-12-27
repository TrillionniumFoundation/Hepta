"""Run the checked HIA builder using the original Core VM. No executable is loaded."""
from argparse import ArgumentParser
from pathlib import Path
import re
from struct import unpack_from
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contract import (CAP,CHECKOUT,COMPOSED,CORE,HEAP,HERE,PAGE,PAIR,PREVIOUS,PREV_CORE,SOURCE,START,STEPS,
                      bundle,checkout,corpus,digest,layout,read,require,setup,subjects)
from build_start import PARTS,PAIR_SRC,program as predecessor
from replay import vm


def program(root):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    src = read(HERE/"argc.hepta",SOURCE)+read(START/"start.hepta",PREVIOUS["start.hepta"]).split(b"\n",1)[1]
    src += read(PAIR/"pair.hepta",PAIR_SRC).split(b"\n",1)[1]
    for name,(pin,_,prefix) in PARTS.items():
        raw = read(root/"examples"/"hia_bootstrap"/name,pin)
        src += re.sub(rb"\bf[0-9]+\b",lambda m:prefix.encode()+m[0],raw.split(b"\n",1)[1])
    require(digest(src)==COMPOSED,"controller source")
    checked = verify_program(assemble_program(src))
    old = predecessor(root)
    f = checked.as_dict()["functions"]
    require(checked.sha256==CORE and old.sha256==PREV_CORE and len(f)==118 and f[5:]==old.as_dict()["functions"]
            and [k["name"] for k in f[:5]]==["argc","typed_entry","install","put_word","launch_code"],
            "checked Core composition")
    return checked


def build(p,c,subject):
    args = c["args"]
    status,after,steps = vm(p,args)
    require(status==c["status"] and after[:3]==args[:3] and 0<steps<=STEPS,"VM "+c["name"]+str(status))
    output = after[3]
    require((output==args[3])==bool(status),"publication")
    row = dict(name=c["name"],core_status=status,steps=steps,inputs_sha256=list(map(digest,args)),
               output_sha256=digest(output),output_unchanged=bool(status))
    if not status:
        n,size = unpack_from("<QQ",output)
        packet = output[16:16+n]
        image = output[16+n:16+n+size]
        require(size==PAGE and packet==subject[4] and len(output)==CAP
                and output[16+n+size:]==args[3][16+n+size:],"pair outputs")
        row.update(metadata=layout(c,subject,image),image_hex=image.hex())
    return row


def run(root,verbose):
    artifacts = subjects()
    p = program(root)
    rows = []
    for c in corpus():
        row = build(p,c,artifacts[c["module"]])
        rows.append(row)
        if verbose:
            print(c["name"],row["core_status"],row["steps"],file=sys.stderr,flush=True)
    checkout(root)
    return dict(schema="hia.external.argc.vm.v1",core_sha256=CORE,composition_sha256=COMPOSED,
                checkout=CHECKOUT,source_sha256=SOURCE,predecessor=PREVIOUS,predecessor_core_sha256=PREV_CORE,
                functions=118,unchanged_functions=113,vm_limits=dict(steps=STEPS,heap=HEAP),records=rows,
                native_controller_invoked=False,target_invoked=False,argv_decoded=False,default_enabled=False,
                scripts={k:digest(read(HERE/k)) for k in ("contract.py","emit.py")})


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--verbose",action="store_true")
    args = cli.parse_args()
    sys.stdout.buffer.write(bundle(run(setup(args),args.verbose)))
