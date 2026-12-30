# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read back native loop artifacts. Modified source is compiled only, never run."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
BUNDLE = "8811ab5bf0c85d50a481885db7f6229defdf44612040db0bb3386b06049f75d8"
CROSS = "0b38dc1964a26861a437e8f0cc9992bf8285ce41d9722ef0c356217abb05c177"
WIDE = "77133f8e74e44b17813767af6484d6bba796f22a01d547227f100408b434f18f"


def check(exe,kit,host,bundle,timing=None):
    sys.path.insert(0,str(kit))
    import cold
    from cold import digest,read,need,invoke,split,STREAM,SIGNED,IMAGE
    for command,stamp in ((host,WIDE),(exe,SIGNED)):
        read(command,stamp)
        subprocess.run(["/usr/bin/codesign","--verify","--strict",command],check=True,timeout=30)
    original = read(kit/"round.stream",STREAM)
    data = read(bundle,BUNDLE)
    parts = split(original)
    raw = parts[0]
    core = invoke(exe,b"to-core\n"+raw)
    forms = [raw.replace(b"hia-asm.v1",b"hia-asm.v2",1),
             raw.replace(b"\nfn f0",b"\n\nfn f0",1),raw.replace(b"fn f0",b"fn  f0",1)]
    for other in forms:
        need(other != raw and invoke(exe,b"to-core\n"+other) == core,"same Core")
        need(invoke(exe,b"to-text\n"+core) == raw,"canonical source")
        invoke(exe,other+b"".join(parts[1:]),75)
    invoke(exe,data.replace(b"hia-asm.v1",b"hia-asm.v2",1),75)
    # Independent instruction-level expectations for a single arithmetic edit.
    before,bodies = cold.seed_build(kit,original)
    need(invoke(exe,original) == before and digest(before) == IMAGE,"host")
    mutation = raw.replace(b'{"value":2}',b'{"value":3}',1)
    need(mutation != raw,"source mutation")
    import bootstrap
    seed = bootstrap.load(kit)
    code = bootstrap.safe_host_code(seed.encode(seed.parse(mutation)))
    need(len(code) == len(bodies[0]) and code != bodies[0],"same-size edit")
    want = before[:cold.FIRST]+code+before[cold.FIRST+len(code):]
    observed = invoke(exe,mutation+b"".join(parts[1:]))
    need(observed == want,"changed final artifact")
    rounds = []
    for i in range(4 if timing else 1):
        row = {}
        pair = [("wide",host),("loop",exe)]
        for name,command in (reversed(pair) if i%2 else pair):
            start = monotonic_ns()
            out = invoke(command,data)
            row[name] = monotonic_ns()-start
            need(digest(out) == CROSS,"paired target")
        rounds.append(row)
    if timing:
        performance = {name:median(row[name] for row in rounds) for name in ("wide","loop")}
        with Path(timing).open("x") as f:
            json.dump(dict(median_ns=performance,rounds_ns=rounds,ratio=performance["loop"]/
                           performance["wide"],unit="one complete 17-part build including stdio"),f,indent=2)
            f.write("\n")
    return dict(unsigned=IMAGE,cross=CROSS,first=digest(raw),edited=digest(mutation),
                candidate=digest(observed),different_bytes=sum(x != y for x,y in zip(before,observed)),
                noncanonical_rejected=4,candidate_executions=0)


if __name__ == "__main__":
    print(json.dumps(check(*(Path(a).absolute() for a in sys.argv[1:])),sort_keys=True,indent=2))
