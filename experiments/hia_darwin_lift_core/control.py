# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise explicit input selection and registered JSON families. Never execute output."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

BASE = "77133f8e74e44b17813767af6484d6bba796f22a01d547227f100408b434f18f"
CROSS = "0b38dc1964a26861a437e8f0cc9992bf8285ce41d9722ef0c356217abb05c177"
LEDGER = "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12"


def check(host,base,kit,cold_dir,bulk,ledger,bundle):
    sys.path[:0] = [str(kit),str(cold_dir)]
    from cold import digest,read,need,SIGNED,invoke
    import replay
    for f,stamp in ((host,SIGNED),(base,BASE)):
        read(f,stamp)
        subprocess.run(["/usr/bin/codesign","--verify","--strict",f],check=True,timeout=30)
    need(digest(invoke(host,bundle.read_bytes())) == CROSS,"cross")
    records = list(map(json.loads,read(ledger,LEDGER).splitlines()))
    hepta = replay.corpus(bulk,replay.BULK)
    pairs = [(r,s) for r,s in zip(records,hepta) if r["group"] == "tree" and s.startswith(b"{")]
    need(len(records) == len(hepta) == 604 and len(pairs) == 56,"input inventory")
    marker = b"lift-v1\n"
    raw = min((x for _,x in pairs if json.loads(x)["schema"] == "hepta.hia.program.v8"),key=len)
    canonical = invoke(host,marker+raw)
    core = invoke(host,b"to-core\n"+canonical)
    need(invoke(host,b"to-text\n"+core) == canonical and json.loads(raw) == json.loads(core),
         "primitive structure")
    cases = [marker,marker+b"\n"+raw,b"lift-v2\n"+raw,b"lift-v1 "+raw,b"lift-v1\r\n"+raw,
             marker+canonical,marker+b"{}",marker+raw[:-8],marker+b"[]",marker+marker+raw,
             marker+raw.replace(b"hepta.hia.program.v8",b"hepta.hia.program.v0"),
             (marker+raw).ljust(1048577,b" ")]
    for data in cases:
        invoke(host,data,75)
    rows = []
    for rec,src in pairs:
        invoke(base,marker+src,75)
        invoke(host,b"to-text\n"+src,75)
        text = invoke(host,marker+src)
        core = invoke(host,b"to-core\n"+text)
        schema = json.loads(src)["schema"]
        rows.append([rec["path"],schema,digest(src),digest(core),digest(text)])
    return dict(inputs=len(pairs),schemas=dict(Counter(r[1] for r in rows)),previous_refused=len(rows),
                strict_text_refused=len(rows),controls_refused=len(cases),host=SIGNED,cross=CROSS,
                ordered=digest(json.dumps(rows,separators=(",",":")).encode()),application_executions=0)


if __name__ == "__main__":
    print(json.dumps(check(*(Path(s).resolve(strict=True) for s in sys.argv[1:])),indent=2,sort_keys=True))
