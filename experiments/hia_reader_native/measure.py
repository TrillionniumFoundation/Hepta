"""Pair full and compact-list HIA with complete Rust and C++ workspace routes."""
import argparse
import csv
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
B = runpy.run_path(str(HERE/"build.py"))
M, F, A, ROUTES, need, pin, digest = (B[k] for k in ("M", "F", "A", "ROUTES", "need", "pin", "digest"))
schedule = M["bind"](M["schedule"], ROUTES=ROUTES)
trace = M["bind"](F["trace"], roles=M["bind"](F["roles"], ROUTES=ROUTES))
read = M["bind"](A["read"], M=dict(M, schedule=schedule))


def validate(doc):
    fast, inventory, flow, native = B["inputs"]()
    need(doc["schema"]=="hia.reader.native-build.v1" and doc["fast"]==B["FAST_RUN"] and
         doc["flow"]==M["BUILD"] and doc["reference"]==A["NATIVE"] and doc["driver"]==flow["driver"],
         "references")
    pin(HERE/"build.py", doc["code"])
    routes = {k:list(v) for k,v in ROUTES.items()}
    need(doc["routes"]==routes, "commands")
    need(doc["readers"]=={k:fast["controls"][k] for k in ("syntax", "limits", "lists")}, "reader controls")
    images = doc["images"]
    need(len({v["sha256"] for v in images.values()})==len(images)==19 and
         all(v["static_exec"] and v["bytes"]>0 for v in images.values()), "unique static images")
    need(all(images[k]==flow["images"][k] for k in (*M["REQUIRED"], "plan_opt", "reader_opt")) and
         all(images[k]==fast["images"][k] for k in ("full", "combined")), "HIA images")
    controls = native["controls"]
    for lang in B["LANGUAGES"]:
        proof = doc["cross"][lang]
        pin(B["FAST"]/"cross.py", proof["code"])
        need(proof["schema"]=="hia.workspace.compact-lists-native.v1" and proof["language"]==lang and
             proof["native_reference"]==A["NATIVE"] and proof["flags"]==flow["flags"][lang] and
             proof["routes"]=={k:routes[k] for k in ("combined", lang)}, "native build")
        need(proof["compiler"] and proof["transcript"]==B["TRANSCRIPT"] and
             (proof["commands_per_route"], proof["workspaces_per_route"])==(460, 62), "frames")
        need(proof["images"]=={k:images[k] for k in routes["combined"]+routes[lang]}, "native images")
        key = "writer_"+lang
        controls["writer"][key]["writer"] = images[key]["sha256"]
    need(doc["controls"]==controls, "native controls")
    return inventory, flow


def run(root, build, out, cpus):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "Python isolation")
    need(not any(out.is_relative_to(p) for p in (root, build, HERE.parent)), "private output")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    raw = (build/"build.json").read_bytes()
    doc = json.loads(raw)
    inventory, flow = validate(doc)
    tools, images = build/"bin", doc["images"]
    comp, m, producer = B["modules"](root, flow)
    binary = m["binary_info"]
    src = digest(Path(__file__).read_bytes())

    def check():
        need(all(binary(tools/key)==v for key,v in images.items()), "binary drift")
        pin(build/"build.json", digest(raw))
        pin(Path(__file__), src)
        validate(doc)
        comp["validate"](root)

    check()
    items, observed = F["reference"](root, tools, producer, m, comp, images)
    need(observed==inventory, "published reference")
    initial, pair = os.sched_getaffinity(0), set(cpus)
    source, siblings = M["topology"](pair)
    need(len(pair)==2 and pair<initial and source=="sysfs" and len(set(siblings))==2, "CPU pair")
    result = dict(schema="hia.reader.native-pairs.v1", build=digest(raw), code=src,
                  siblings=siblings, blocks=[], cpu=next(x.split(":",1)[1].strip()
                  for x in Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")))
    for block, mask in enumerate((initial, pair)):
        check()
        os.sched_setaffinity(0, mask)
        try:
            for item in items:
                for route in ROUTES:
                    trace(route, producer, tools, images, item, m["ENV"])
            path = out/f"flow-{block}.csv"
            before, start = os.getloadavg(), F["stamp"]()
            print("Begin", block, start, before, flush=True)
            with path.open("x", newline="") as handle:
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow(F["COLUMNS"])
                for turn, rank, names in schedule(block):
                    for pos, name in enumerate(names):
                        for row in trace(name, producer, tools, images, items[rank], m["ENV"]):
                            writer.writerow((block, turn, rank, pos, name, *row))
            finish, after = F["stamp"](), os.getloadavg()
            need(os.sched_getaffinity(0)==mask, "affinity changed")
            result["blocks"].append(dict(block=block, cpus=sorted(mask), start=start, finish=finish,
                                         before=before, after=after, sha256=digest(path.read_bytes())))
            print("Passed", block, finish, after, flush=True)
        finally:
            os.sched_setaffinity(0, initial)
        check()
    (out/"build.json").write_bytes(raw)
    (out/"pairs.json").write_text(json.dumps(result, sort_keys=True, indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("root", "build", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--cpus", type=int, nargs=2, required=True)
    args=parser.parse_args()
    run(args.root.resolve(), args.build.resolve(), args.out.resolve(), args.cpus)
