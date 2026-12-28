# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Rebuild x86-64 directly from the same sources and compare against the Android record."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ROOT = BASE.parents[1]
sys.path[:0] = [str(HERE),str(BASE/"byte_machine"),str(BASE/"byte_graphs"),str(ROOT)]
import check_device
import rebuild as a
from machine import decode, check
from mirror import cross_check
from link import need, digest


def paired(seed_path):
    g = a.g
    q, model, n, legacy = g.setup(ROOT)
    old, v, previous = n.setup(ROOT)
    need(seed_path == seed_path.resolve(strict=True), "canonical seed")
    seed = a._read(seed_path, 1 << 20)
    old.validate_seed(seed.raw,ROOT)
    materials = g.sources(ROOT, q, n, v)
    wrapper = materials[0]["loop.hepta.inc"]
    observed = json.loads((HERE/"device.json").read_text())
    roster = json.loads(g.checked_file(HERE/"rebuild.json",
        "f16d4829b756b2e3bd4df84ae3fe671daf03670d283e46ce2dc753fdea820ea9"))["cases"]
    check_device.verify_record(observed, roster)
    cases = a.examples(q)
    need(cases.keys()==roster.keys(), "coverage")
    rows = {}
    with tempfile.TemporaryDirectory(prefix="hia-dual-") as work:
        def call(*args, **kwargs):
            return n.call(work,*args,**kwargs)
        programs, chain = g.build(work,call,q,n,seed.raw,old,v,previous,materials,False)
        need(chain["components_sha256"]==legacy["bootstrap"]["components_sha256"], "bootstrap")
        corpus = {}
        for name, source in sorted(cases.items()):
            rec = roster[name]
            row, image, graph, limits, ticks, values = g.compile_one(call,q,model,programs,wrapper,source)
            need((row[0],row[1],ticks,digest(values)) == (rec["source"],rec["core"],rec["ticks"],rec["outputs"]),
                 "source, Core or output discrepancy "+name)
            functions = decode(image)
            frames = {}
            # Forward-only call graph. A non-recursive maximum over every call
            # site also bounds branches that never execute on an actual byte.
            for pc, (size, _, code) in reversed(functions.items()):
                frames[pc] = size+16+max((frames[dest] for op,dest,_,_ in code.values()
                                          if op=="call"),default=0)
            span = frames[min(frames)]
            answer, metrics = check(functions,values,cross_check(image,stack_bound=span))
            need(metrics["maxima"]["stack"]<=span, "stack use")
            need(answer==values and metrics["functions"]==limits["functions"]
                 and metrics["maxima"]["calls"]<=limits["max_invocations"]
                 and metrics["maxima"]["depth"]<=limits["max_call_depth"], "resource discrepancy")
            corpus[name] = image, values
            rows[name] = dict(source=row[0],core=row[1],wrapper=row[3],x86_image=row[4],x86_bytes=row[5],
                              x86_stack_bound=span,a64_image=rec["image"],a64_bytes=rec["bytes"],outputs=rec["outputs"],x86=metrics)
        domain = bytes(range(256))
        for name, (image, values) in corpus.items():
            for i, data in enumerate((domain, domain[::-1])):
                out = call(image, rows[name]["x86_image"], data)
                canonical = out if i==0 else out[::-1]
                need(canonical==values and digest(canonical)==observed["cases"][name]["outputs"][i],
                     "x86/Android discrepancy")
            for invalid in (domain[:-1],domain+b"\x00"):
                call(image,rows[name]["x86_image"],invalid,refusal=True)
    need(seed==a._read(seed_path,1 << 20), "seed changed")
    return dict(schema="hia.direct-byte.paired.v1",cases=rows,seed=old.SEED,x86_compiler=g.COMPILER,
                x86_image_bytes=sum(r["x86_bytes"] for r in rows.values()),
                a64_image_bytes=sum(r["a64_bytes"] for r in rows.values()),
                x86_native_runs=len(rows)*2,x86_refusals=len(rows)*2,
                program_inputs=256*len(rows),android_record_replayed=True,
                android_rerun=False,identical_process_abi=False,release_authority=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=Path,required=True)
    p.add_argument("--approve-native-test",required=True,action="store_true")
    args=p.parse_args()
    print(json.dumps(paired(args.seed),indent=2,sort_keys=True))
