"""Rebuild one fixed memory batch, reproject four workers and check the composition."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
SOURCE="7c27feafea64ab6d38e8460cfd63892ae3d951762df39ebcc51b8b641548b3de"
PINS={
    "v5-borrow-proof/profile_v5.py":"71abf21b1007881481c3c0cf7fc55f6b2f3cacb99f942ab6fa6b3a110f1ff488",
    "v5-borrow-proof/elf_bytes.py":"0f84f0c1d479388587637fcf680244f2bdaf4df0fefe5d8567be9dfc49b8c0fd",
    "v5-borrow-proof/model.py":"ee1f42dde9a615d1576e348625ad20e98b0734fe04e51b1f0e387bc9000cd509",
    "v5-borrow-proof/artifacts.json":"9d6f7265249a2bc5c86366f4c9b014b7963b9112aaa9424d00139e0eb82fd0ff",
    "v5-interference/pair_model.py":"52c48add0aa3189cfb0245979e5d3c8597dcb0c63b0f61ae6f2b3557de3da993",
    "v5-interference/proof.json":"e3a17e1b1eca5d6996001ad14ca7f405010b3d144d406aad1b193bf350683aa9",
    "native-borrow-batch/borrow_batch.hepta":"57cdc967d890b8445264e120c355d60e0ee3283806737e83174d5a22613d3f07",
    "native-borrow-batch/replay.py":"47fa0dd15c9098121ee0edd40144229d877024655f28ef786e29be04c29a17d6",
    "native-borrow-batch/machines.py":"8c8c44e55b2c604d36f46445cc8a73f17dd79e5b739d9b07c4834533742e40ac",
    "native-borrow-batch/evidence.json":"80ed01ba45f85c138bf955f0dcf878fb7731daf8d245abd2a2210e61ec7e1ee7",
    "native-borrow-schedule/spec.py":"78d47daebbe7b0b08d80e875f1101becf099d47b845090c8bd3dc8df252aa9b7",
    "native-borrow-schedule/project.py":"3df4494ac7eaed81f2bf8bf64bf43c9110617a0bfc9de18d1e791faebe8a78ab",
    "native-borrow-schedule/evidence.json":"5b730f2ba53f2a0ab2bd87577762777259ebcf74998ffa653667c06329da55ca",
}


def pinned(path,pin):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>2**20:
        raise ValueError("expected a small regular file")
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError("identity "+path.name)
    return data


def run(args,temp):
    data={}
    for key,pin in PINS.items():
        b=pinned(args.evidence/key,pin)
        if key.endswith(".py"):
            name=Path(key).name
            (temp/("stage.py" if name=="replay.py" else name)).write_bytes(b)
        else:
            data[key]=json.loads(b) if key.endswith(".json") else b
    old=data["native-borrow-batch/evidence.json"]
    pair=data["native-borrow-schedule/evidence.json"]
    sys.path[:0]=[str(temp),str(HERE)]
    from profile_v5 import setup,digest,require,HEAD
    tool,guard=setup(args)
    sys.path.append(str(args.cvc5_dir.resolve(strict=True)))
    files={f.name:digest(f.read_bytes()) for root,pattern in (("cvc5","*.so"),("cvc5.libs","*.so*"))
           for f in (args.cvc5_dir/root).glob(pattern)}
    require(files==old["cvc5"]["files"]==pair["cvc5"]["files"],"cvc5 bindings")
    import stage,machines,cvc5
    require(cvc5.__version__==old["cvc5"]["version"] and
            old["checkout"]==HEAD==pair["checkout"] and old["individual"]["borrow_pair"]["official"]["solver"]
            ==pair["direct"]["solver"],"prior evidence")
    src=pinned(HERE/"memory_batch.hepta",SOURCE)
    previous=data["native-borrow-batch/borrow_batch.hepta"]
    left=previous.split(b"fn borrow_batch(",1)[0].replace(b"borrow_batch_module",b"memory_batch_module")
    require(src.startswith(left+b"fn borrow_batch(") and
            src.endswith(b"  zero:u32 ="+previous.split(b"fn borrow_batch(",1)[1].split(b"  zero:u32 =",1)[1]),
            "same private functions and entire original grouping tail")
    p,obj,final,build=stage.build(tool,temp,src,"memory_batch")
    meta,ops,body,stored=stage.bind(obj,final)
    spans=meta["function_spans"]
    original=old["batch"]
    first=spans["borrow_batch"][0]
    off=original["meta"]["object_text_offset"]
    require(first==original["meta"]["function_spans"]["borrow_batch"][0] and
            body[:first]==bytes.fromhex(original["object_hex"])[off:off+first],
            "unaltered private machine bodies")
    for name in machines.NAMES[:3]:
        a,b=spans[name]
        prior=old["individual"][name]
        require(prior["official"]["status"]=="smt_validated" and digest(body[a:b])==prior["private_sha256"],
                "individual helper bindings")
    from claims import Proof
    import driver
    proof=Proof(args.query)
    traces=driver.prove(proof,p,spans,ops)
    qs=proof.queries
    print("binding",len(ops),len(body),len(qs),file=sys.stderr,flush=True)
    import workers
    actors,effects=workers.lift(proof,data["v5-borrow-proof/artifacts.json"],data["v5-interference/proof.json"])
    print("workers",len(qs),file=sys.stderr,flush=True)
    import bridge
    ctx=bridge.project(proof,p,actors)
    dimensions=bridge.geometry(proof)
    links=bridge.connect(proof,ctx,actors,dimensions)
    print("policy",len(qs),file=sys.stderr,flush=True)
    import interleave
    schedules=interleave.prove(proof,actors,links,ctx["gate"])
    import examples
    samples=examples.run(tool,p,args.evidence/"v5-borrow-proof",effects)
    guard()
    if args.query:
        require(proof.script is not None,"query name")
        return proof.script
    scripts=("replay.py","driver.py","workers.py","bridge.py","claims.py","interleave.py","examples.py")
    return dict(schema="hia.external.four_worker_composition.v1",checkout=HEAD,
                scripts={k:digest((HERE/k).read_bytes()) for k in scripts},pins=PINS,
                controller=dict(**build,**meta,**stored,traces=traces,whole_official_smt=False),
                workers=effects,vm=samples,schedules=schedules,queries=qs,
                solver=dict(z3=pair["direct"]["solver"],cvc5=old["cvc5"]),
                totals=dict(Counter(q["z3"] for q in qs)),loaded=False,invoked=False,production_authority=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--solver-dir",required=True,type=Path)
    cli.add_argument("--cvc5-dir",required=True,type=Path)
    cli.add_argument("--evidence",default=HERE.parent,type=Path)
    cli.add_argument("--query")
    args=cli.parse_args()
    with TemporaryDirectory(dir=HERE) as folder:
        report=run(args,Path(folder))
    print(report if args.query else json.dumps(report,sort_keys=True,indent=2,allow_nan=False),
          end="" if args.query else "\n")
