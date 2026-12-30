# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Regenerate HIA, validate proposals and distinguish runtime evidence from this replay."""
import json
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import normalize

SEED = "faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa"
SRC = "02a19bb79a8238f2db6d86475c96aab53d80711004c334fb07772316999136ac"
BINARY = "07b8e7e6054b38e33f2b50ab962e812523cc9bce90bf93fbfadab676c53c470b"


def frame(a,b):
    return pack("<Q",len(a))+a+b


def run(root,region,core,tmp):
    sys.path[:0] = [str(core),str(root)]
    import compile_filters as c
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_optimization import verify_optimization
    _,model,_ = c.layout4.setup(root,region)
    c.pin(region/"g3",SEED)
    src = c.pin(HERE/"align.hepta.inc",SRC)
    c.need(src == normalize.source(root),"tool source")
    binary = c.arm(region/"g3",src)
    c.need(c.digest(binary) == BINARY and model(src)[0] == binary, "tool bytes")
    tool = tmp/"align"
    c.save(tool,binary)
    info = json.loads((HERE/"service.json").read_bytes())

    def program(k,raw):
        a = assemble_program(raw).canonical_bytes
        c.need(info["sources"][k] == {"source":c.digest(raw),"core":c.digest(a)}, k)
        return a

    old,short,want = [(HERE/(name+".hia.inc")).read_bytes() for name in ("original","short","aligned")]
    bad = want.replace(b'"value":10',b'"value":11')
    base = program("base",old)
    results = {}
    for label,raw,expected,claim in [("short",short,"unknown","unknown"),
                                    ("aligned",want,"verified","proved"),
                                    ("control",bad,"rejected","refuted")]:
        proof = verify_optimization(base,program(label,raw))
        c.need(proof["status"] == expected,(label,proof["status"],proof.get("reason")))
        claims = {t["claim"]:t["status"] for t in info["checks"][label]["checks"]}
        c.need(claims == {"core_admission":"proved","behavior_equivalence":claim},"observed claim")
        results[label] = proof["status"]

    c.need(c.arm(tool,frame(old,short)) == want,"concrete")
    c.need(c.arm(tool,frame(old,bad)) == bad,"no arithmetic correction")
    # A name change in either input must not change the expression.
    count = 0
    proofs = 0
    for i in (7,8,9,11,111,1111,12345678):
        left = old.replace(b"v9",f"v{i}".encode())
        if i <= 8:
            # Swap out the pre-existing local before assigning this name.
            left = old.replace(f"v{i}".encode(),b"v80").replace(b".v80 ",b".v8 ").replace(b"v9",f"v{i}".encode())
        ai = assemble_program(left).canonical_bytes
        for j in (7,8,9,10,731,121212,99999999):
            right = short.replace(b"v7",f"v{j}".encode())
            expected = short.replace(b"v7",f"v{i}".encode())
            assemble_program(right)
            normal = c.arm(tool,frame(left,right))
            c.need(normal == expected and c.arm(tool,frame(left,normal)) == normal, (i,j))
            aj = assemble_program(normal).canonical_bytes
            c.need(verify_optimization(ai,aj)["status"] == "verified","solver")
            count += 1
            proofs += 1

    errors = [frame(old, short.replace(b"v3",b"v9")),
              frame(old, short.replace(b"v7",b"v07")),
              frame(old, short.replace(b"v7",b"v123456789")),
              frame(old,short.replace(b"ret(v7)",b"ret(v6)")),
              frame(old,short.replace(b"hia-asm.v1",b"hia-asm.v2")),
              frame(old,short+short),
              frame(old,short[:-1]),
              frame(old,short.replace(b"v7:u32",b"v7:u64")),
              frame(old,short.ljust(65537,b" ")),
              pack("<Q",2**64-1)+old+short]
    for msg in errors:
        c.arm(tool,msg,75)

    values = [((x+y)*3+10)&0xffffffff for row in info["workload"]["cases"] for x,y in [row["arguments"]]]
    for side in ("baseline","candidate"):
        observed = info["runs"][side]
        c.need(values == observed["values"] and len(values)*10 == observed["calls"],"observations")
        c.need(observed["bytes"] == 13712 and observed["codegen"] == "hia-direct","service")
    c.need(info["complete"] and not info["adopted"] and info["outcome"] == "unchanged","decision")
    return dict(tool=BINARY,source=SRC,proofs=results,variants=count,verified=proofs,
                rejected=len(errors),service_values_recomputed=len(values),service_reran=False)


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        print(json.dumps(run(*(Path(x).resolve(strict=True) for x in sys.argv[1:]),Path(folder)),
                         indent=2,sort_keys=True))
