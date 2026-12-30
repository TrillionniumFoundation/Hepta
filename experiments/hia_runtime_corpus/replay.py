# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check every HIA path in a fixed runtime tree. Only the assembler binaries run."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import sys

HERE = Path(__file__).resolve().parent


def require(yes, message):
    if not yes:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def init(hepta, runtime, build):
    global ROOT, OLD, NEW, SHORT
    ROOT = runtime
    exp = hepta/"experiments"
    sys.path[:0] = [str(hepta),str(exp/"hia_x64_allocator")]
    core = exp/"hia_complete_nominal/batch.py"
    require(digest(core.read_bytes()) ==
            "d1221d938e052f1f4a4839f2b892c7889fd50fd2f1333008236ea5351cb83b72", "driver")
    helper = runpy.run_path(str(core))
    helper["pinned"](exp/"hia_x64_allocator/limits.py", helper["LIMITS"])
    SHORT = helper["load_shorten"](exp/"hia_v2_corpus/replay.py")
    OLD = build/"nominal/g3/hia-complete"
    NEW = build/"hia-linux-x86_64/hia-self"
    helper["pinned"](OLD,helper["APP"])
    helper["pinned"](NEW,"e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9")


def examine(spec):
    from limits import limited
    from hepta.hia_agent_assembly import assemble_program
    path, expected, route = spec
    raw = (ROOT/path).read_bytes()
    require(digest(raw)==expected, path)
    status = dict(path=path, source=expected, size=len(raw), route=route)
    if route in ("fragment","research"):
        try:
            assemble_program(raw)
        except ValueError as e:
            code = str(e).split(":")[0]
            require(code == ("E_HIA_CALL" if route == "fragment" else "E_HIA_ASSEMBLY"), path)
            status["host"] = code
        else:
            raise ValueError("expected special case " + path)
        if route == "fragment":
            full, = (ROOT/path).parent.glob("source_map*.hepta")
            require(full.read_bytes().startswith(raw), path)
            status["containing_path"] = full.relative_to(ROOT).as_posix()
        child = limited(NEW,raw,build=True,mib=128)
        require(child.returncode == 2 and not child.stdout and not child.stderr, path)
        return status
    host = assemble_program(raw).canonical_bytes
    status["core"] = digest(host)
    prefix = b""
    if route.startswith("exports("):
        prefix = b"HBE1" + struct.pack("<I",65535) + route.encode("ascii") + b"\n"
    elif route == "bounded":
        prefix = b"HBR1"
    else:
        require(route in ("plain","outside"),route)

    if route == "outside":
        child = limited(NEW,raw,build=True,mib=128)
        require(child.returncode == 2 and not child.stdout and not child.stderr, path)
        return status
    if path == "qualification/ndu_paired_mean_eprocess_20261217_77ebb/ndu_eprocess.hepta":
        # Measure the earlier tool's actual boundary, then use a second,
        # explicitly labelled comparator. NEW always receives the original.
        require(raw.endswith(b"end\n\n"),path)
        old = limited(OLD,prefix+raw,build=True,mib=128)
        require(old.returncode == 2 and not old.stdout and not old.stderr, path)
        require(assemble_program(raw[:-1]).canonical_bytes == host, path)
        status["previous_minus_final_blank"] = digest(raw[:-1])
        requests = [(OLD,raw[:-1]),(NEW,raw)]
    else:
        requests = [(OLD,raw),(NEW,raw)]
    if raw.startswith(b"hia-asm.v1 "):
        short = SHORT(raw)[0]
        require(assemble_program(short).canonical_bytes == host, path)
        status["short"] = digest(short)
        requests.append((NEW,short))
    out = None
    for tool,payload in requests:
        child = limited(tool,prefix+payload,build=True,mib=128)
        require(child.returncode == 0 and child.stdout and not child.stderr,
                (path,tool.name,child.returncode,len(payload)))
        if out is None:
            out = child.stdout
        require(child.stdout == out,path)
    status.update(output=digest(out),bytes=len(out),elf=out[:4]==b"\x7fELF")
    return status


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("hepta","runtime","build"):
        p.add_argument(k,type=lambda s:Path(s).resolve(strict=True))
    p.add_argument("--ledger",type=Path,required=True)
    p.add_argument("--jobs",type=int,choices=(1,2,3,4),default=3)
    args = p.parse_args()
    manifest = (HERE/"sources.jsonl").read_bytes()
    specs = [json.loads(line) for line in manifest.splitlines()]
    inventory = sorted(q.relative_to(args.runtime).as_posix() for q in args.runtime.rglob("*.hepta"))
    require(len(specs) == 791 and inventory == [s[0] for s in specs], "runtime inventory")
    require(len({s[1] for s in specs}) == 636, "unique sources")
    rows = []
    opts = (args.hepta,args.runtime,args.build)
    with ProcessPoolExecutor(max_workers=args.jobs, initializer=init,initargs=opts) as pool:
        with args.ledger.open("xb") as ledger:
            for row in pool.map(examine,specs):
                ledger.write((json.dumps(row,sort_keys=True,separators=(",",":"))+"\n").encode())
                rows.append(row)
                if len(rows)%100==0:
                    print(len(rows),file=sys.stderr,flush=True)
    passed = {r["path"] for r in rows if "output" in r}
    for row in rows:
        if "containing_path" in row:
            require(row["containing_path"] in passed,row)
    routes = Counter(r["route"].split("(")[0] for r in rows)
    by_source = {}
    for r in rows:
        if r["path"] in passed:
            key = (r["source"],r["route"])
            require(by_source.setdefault(key,r["output"]) == r["output"],r)
    print(json.dumps(dict(sources=digest(manifest), ledger=digest(args.ledger.read_bytes()),
        originals=len(rows),distinct_sources=len({r["source"] for r in rows}),
        source_bytes=sum(r["size"] for r in rows), routes=routes, direct=len(passed),
        unique_direct=len({r["source"] for r in rows if r["path"] in passed}),
        original_outputs=sum(r.get("bytes",0) for r in rows), elf=sum(r.get("elf",False) for r in rows),
        host_accepted=sum("core" in r for r in rows), short=sum("short" in r for r in rows),
        rejected=[r["path"] for r in rows if r["path"] not in passed],
        output_execution=False),sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
