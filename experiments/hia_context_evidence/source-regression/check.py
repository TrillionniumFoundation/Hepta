"""Verify row ordering, counts, failures and unaltered launch summaries."""
import json, hashlib, sys
from pathlib import Path
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
D=Path(__file__).resolve().parent
src=json.loads((D/"local.json").read_bytes())
assert len(src)==52 and sum(r["tests"] or 0 for r in src)==1905
assert [i for i,r in enumerate(src) if r["code"]]==[37]
assert src[37]["tests"]==26 and src[46]["tests"]==890
for n,expected in ((2,[38,46,51]),(3,[46]),(4,[46]),(6,[])):
    d=json.loads((D/f"strict-{n}.json").read_bytes())
    rows=d["rows"]
    assert d["trial"]==n and len(rows)==52
    assert hashlib.sha256(json.dumps(rows).encode()).hexdigest()==d["sha256"]
    assert d["checkout"]==("7e09c66e6487a3f5052c2eaf01d6f25d282584a2" if n==6 else "9628db1b819d5b7c1d2ea5fdb2836c347795802a")
    for i,(a,b) in enumerate(zip(rows,src,strict=True)):
        assert (a[0],a[1],a[3])==(i,b["step"],b["tests"]) and a[4]==0
        assert len(bytes.fromhex(a[-1]))==32
    failed=[a[0] for a in rows if a[2]]
    assert failed==expected
    print(n,52-len(failed),sum(a[3] or 0 for a in rows if a[2]==0))
