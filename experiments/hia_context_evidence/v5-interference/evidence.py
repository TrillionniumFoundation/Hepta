"""Replay exact v5 bytes without modifying the earlier experiment."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PRIOR = {"artifacts.json":"9d6f7265249a2bc5c86366f4c9b014b7963b9112aaa9424d00139e0eb82fd0ff",
         "proof.json":"fe7f9032465742ec280031da2a6b40a032217952e8ad2adef1a1a3aa67151148",
         "model.py":"ee1f42dde9a615d1576e348625ad20e98b0734fe04e51b1f0e387bc9000cd509",
         "elf_bytes.py":"0f84f0c1d479388587637fcf680244f2bdaf4df0fefe5d8567be9dfc49b8c0fd",
         "profile_v5.py":"71abf21b1007881481c3c0cf7fc55f6b2f3cacb99f942ab6fa6b3a110f1ff488",
         "prove.py":"4f3fcb20cba0ebac16b7f7a601ff6937b7089bfee6c1606f0f2bc463b0ea0c6e"}


def require(x,label):
    if not x:
        raise ValueError(label)


def digest(b):
    return sha256(b).hexdigest()


def copy_checked(base,folder,name,pin):
    file = base/name
    require(file.is_file() and not file.is_symlink() and file.stat().st_size<=2**20,name)
    data = file.read_bytes()
    require(digest(data)==pin,name)
    (folder/name).write_bytes(data)


def run(prior,solver,folder):
    for name,pin in PRIOR.items():
        copy_checked(prior,folder,name,pin)
    artifact = json.loads((folder/"artifacts.json").read_bytes())
    for name,pin in artifact["sources"].items():
        copy_checked(prior,folder,name+".hepta",pin)
    sys.path[:0] = [str(folder),str(HERE)]
    from profile_v5 import bundle
    from prove import run as reverify
    from elf_bytes import compare,code
    # Includes actual GNU disassembly, .text decoding, relocation comparison and
    # prior all-input queries with the original scripts, names and time budgets.
    old = reverify(solver)
    require(bundle(old)==(folder/"proof.json").read_bytes(),"exact single-call replay")
    import pair_model as m
    rows,terms = [],{}
    for item,proof in zip(artifact["records"],old["records"],strict=True):
        name,variant = item["name"],item["variant"]
        official = item["official"]
        body,meta = compare(name,bytes.fromhex(item["obj_hex"]),bytes.fromhex(item["final_hex"]))
        require(official["status"]=="smt_validated" and official["no_producer_reemission"] and
                [x["result"] for x in official["checks"]]==["sat"]+["unsat"]*4 and
                official["binding"]["final_image_sha256"]==meta["linked_sha256"] and
                proof["text_sha256"]==meta["linked_text_sha256"]==digest(body),"official binding")
        ops = code(meta,body,item["listing"])
        key = name+"."+variant
        env = m.Scope()
        actor = m.Actor(env,"local",name,meta,ops)
        m.summarize(env,actor)
        events = actor.events
        require(events==proof["caller_operations"],"caller addresses")
        listing = {pc:(h,asm) for pc,h,asm in item["listing"]}
        rows.append(dict(key=key,entry=meta["entry"],text_sha256=digest(body),core_sha256=item["identity"]["core_sha256"],
                         object_sha256=meta["object_sha256"],linked_sha256=meta["linked_sha256"],
                         extent=actor.extent,operations=[dict(pc=pc,kind=k,width=size,encoding=listing[pc][0],
                         instruction=listing[pc][1]) for pc,k,size in actor.events],
                         address=actor.address.sexpr() if events else None,queries=env.report))
        terms[key]=(name,meta,ops)
        print("bound",key,file=sys.stderr,flush=True)
    pairs = []
    for variant,other in (("base","explicit"),("explicit","base")):
        for name in ("length","lookup","read_byte","word_access","update_byte"):
            left,right = "update_byte."+variant,name+"."+other
            result = m.pair(left,right,terms)
            pairs.append(result)
            print(left,right,len(result["schedules"]),file=sys.stderr,flush=True)
    pairs.append(m.pair("lookup.explicit","word_access.base",terms))
    tests = [q for row in rows+pairs for q in row["queries"]]
    return dict(schema="hia.external.v5.single-borrow-interference.v1",checkout=artifact["checkout"]["head"],
                prior=PRIOR,solver=old["solver"],replayed_single_call_obligations=sum(len(r["queries"]) for r in old["records"]),
                scripts={name:digest((HERE/name).read_bytes()) for name in ("evidence.py","pair_model.py")},
                actors=rows,pairs=pairs,totals=dict(queries=dict(Counter(q["result"] for q in tests)),
                pairs=len(pairs),actors=len(rows),schedules=sum(len(p["schedules"]) for p in pairs)),
                loaded=False,invoked=False,production_authority=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--prior",type=Path,default=HERE.parent/"v5-borrow-proof")
    cli.add_argument("--solver-dir",type=Path,required=True)
    args = cli.parse_args()
    require(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,"use -I -B -S")
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        result = run(args.prior.resolve(strict=True),args.solver_dir.resolve(strict=True),Path(scratch))
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
