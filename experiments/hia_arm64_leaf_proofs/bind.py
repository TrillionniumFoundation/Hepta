# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bind kernel-checked word lists to five object formats for the two measured schedules."""
from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LEDGERS = (
    "84796e1573090d9ddfefea42853a2094753d60925ee6fc43ae7690c1ee07aefa",
    "7def962c6813a425272ac57dd2da394701164fe7fee60947fdadab7de9767533",
    "176f64c92da81fca386471ed155bc5a2b00c947c2f02eb7350eee78e2a770b8d",
    "57acc81ef5dd030aa99f4e63ced5d0a44bc7682dc80e22dcf9ccb7cd541295ab",
    "465b4524f32d9782dcf5aae818427d1742eb436eff9e7d52c9dc999ee2e22190",
    "ada2169f07c2a7b7d3c0097782f7ec1ac07a408d4da2c86ae4229a132433518e",
    "79a8d769dedb05d75ee25ee7f8afa481315657988c3336de71a751ddecbaf92d",
    "b059716742cd6343e30fad4628478a3a303450641c1fd0f63df77a7ee4304657",
    "89ec52b9688ba3c4dbbe7fd7ea3dc8f22c89b3e0b001403e96be2e7ea475f057",
    "96b79b973407730229890f03ca5f075d17cc3c9228bff15416a76f6246e85a39",
)
RATES = [(3,5),(0,11),(255,32),(1,1),(17,32),(4294967295,2147483648),
         (7,2147483655),(9,100),(19,6),(4,0)]
FORMULAE = {("pair" if not i else f"both{i}"): f"adjust (get s 0) (get s 1) {k} {b}"
            for i,(k,b) in enumerate(RATES)}
FORMULAE.update({f"bitcase{i}_{k}":f"conditional (get s 0) (get s 1) {k}"
                 for i in (0,1) for k in (1,31,4294967295)})


def require(cond):
    if not cond:
        raise ValueError("word list or proof contract changed")


def digest(raw):
    return sha256(raw).hexdigest()


def pin(path,key):
    raw = path.read_bytes()
    require(not path.is_symlink() and digest(raw)==key)
    return raw


def check(runtime,kit,lean):
    log = pin(HERE/"Leaves.lean","0cef12dbdc9a9503290ac2ed058f23e3544e4a1307c7ec7a9938fcbe1cfddf10")
    text = log.decode()
    out = subprocess.run([lean,HERE/"Leaves.lean"],capture_output=True,check=True,timeout=120)
    require(not out.stderr and digest(out.stdout)=="d0a22da6bb3d282e3185383221b895aba3b3f133f8ac615b238b49f391db2e0f")
    require(len(out.stdout.splitlines())==34)
    for line in out.stdout.decode().splitlines():
        require(line.split(" depends on axioms: ")[1] in ("[propext, Quot.sound]","[propext, Classical.choice, Quot.sound]"))
    ctx = json.loads(pin(kit/"contexts.json","9a6ba857fc0f96aa3d4e5f2ae0411510145f84d5a1fa26b53cb37c32a5e67a32"))
    pin(kit/"leaf.py","5fd7faad554355d19873288c98b9fa0f0f2d26c210eadb51c2e8c41df5a7db2f")
    assembler = kit/"hia-leaf"
    pin(assembler,"44bcfc9d2f71e64486380cfc5f2c03bea7c0e49381adc240a0488f8dc27c9b49")
    sys.path.insert(0,str(kit))
    import leaf
    require(len(leaf.TARGETS)==5 and set(ctx["cases"])==set(FORMULAE))
    results = {}
    bodies = set()
    objects = set()
    count = 0
    for j,(mode,folder) in enumerate((("prior","hia_arm64_leaf_mcp"),("new","hia_arm64_shift_mcp"))):
        for i,target in enumerate(leaf.TARGETS):
            p = runtime/"experiments"/folder/f"leaf{i}.json"
            records = json.loads(pin(p,LEDGERS[j*5+i]))
            require(records["target"]==target and set(records["cases"])==set(FORMULAE))
            for symbol,formula in FORMULAE.items():
                row = records["cases"][symbol]
                case = ctx["cases"][symbol]
                src = row["plan"].encode("ascii")
                require(digest(src)==case["plan_text" if j else "prior_text"])
                wire = target.encode()+b"\n"+src
                proc = subprocess.run(["/usr/bin/qemu-aarch64",assembler],input=wire,
                                      capture_output=True,timeout=20,check=True)
                require(not proc.stderr)
                obj = proc.stdout
                name,arity,offset,body,_ = leaf.inspect(obj,i,row["plan"])
                require((name,arity)==(symbol,2) and body==obj[offset:offset+len(body)])
                require(row["instruction_bytes"]==len(body) and row["leaf"]==digest(obj))
                require(row["proof"]["status"]=="proved" and row["proof"]["export"]==symbol)
                if i==2:
                    require(row["before"]==case["original"] and digest(obj)==case["alternative" if j else "prior"])
                words = [hex(w) for w, in iter_unpack("<I",body)]
                ident = mode+"_"+symbol
                declaration = (f"theorem {ident} (s : CPU) :\n    run [{','.join(words)}] s =\n"
                               f"    some (widen ({formula}),s.r 30) := by\n")
                require(text.count(declaration)==1)
                require(out.stdout.count(f"'PairedLeaves.{ident}' depends on axioms: ".encode())==1)
                block = results.setdefault(ident,dict(spec=formula,words=words,source=case["source"],
                                                       schedule=digest(src),targets={}))
                require(block["words"]==words)
                block["targets"][target] = dict(object=digest(obj),text_offset=offset,
                                                 original=row["before"],z3_request=row["proof"]["request_id"])
                count += 1
                bodies.add(body)
                objects.add(obj)
    require(count==160 and len(results)==32 and all(len(r["targets"])==5 for r in results.values()))
    return dict(assembler=leaf.IMAGE,proof=digest(log),kernel_report=digest(out.stdout),general=2,
                schedules=len(results),words=sum(len(r["words"]) for r in results.values()),
                objects=count,distinct_objects=len(objects),distinct_bodies=len(bodies),bindings=results)


if __name__=="__main__":
    print(json.dumps(check(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
