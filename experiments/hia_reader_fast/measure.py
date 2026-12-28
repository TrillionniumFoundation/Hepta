"""Pair four readers with the original workspace harness and identical non-reader tools."""
import argparse
import csv
import json
import os
from pathlib import Path
import random
import runpy
import signal
import subprocess
import sys
from types import FunctionType

HERE = Path(__file__).resolve().parent
FLOW = HERE.parent/"hia_records_flow"
COMPARE = HERE.parent/"hia_record_compare"
AUTHOR = runpy.run_path(str(HERE/"candidate.py"))
CHECK = runpy.run_path(str(HERE/"controls.py"))
F = runpy.run_path(str(FLOW/"flow.py"))
need, digest, pin = (F[k] for k in ("need", "digest", "pin"))
BUILD = "38dbb65764793849bc1f855ee0a66d30f6cad9027cfbd6ae2b22e4fdecc343b3"
STUDY = "097e14fc9400ee45e3ad9e4cb61263560d4a152574d3cc2eddf69f3425a85512"
PINS = {
    "full": ("3ad78cb817bcdc3acf7cafc18ac8db5bb44ac7d7ebebfc6c59e179a9c84dcf3f",
             "8bf39ef25056601c89e2c250be6a74b7a37744fe5b1478e82fbe131ff561e5d4"),
    "lists": ("3f758d12b6549e601192111762999318840ffb0bca915e17cc22f37cbaf2f373",
              "34ac0e78461a1b54f2698b19c6a51213dc728174d9c39157a49a40a0e9b25938"),
    "scalar": ("7d5dcb4feaf9994a17695478aa78d621ed191db44b13163536293342ecfda191",
               "eaadd6f24b833d7cfbb9ac672d44f15b01540c9c31d7a181cf00ec81ea9ccf34"),
    "combined": ("d8f1ec0321d2cf870a0212ca578f94d6d57a86a833656ae9f53608088b21bdb5",
                 "472166f86198a922d75e91400fc55f5ce12bacd14d88f090566a651ee693dc86"),
}
ROUTES = {k: ("plan_fused", k, "lanes_short", "writer_opt") for k in PINS}
REQUIRED = (*F["ROUTES"]["stock"], "plan_fused", "lanes_short", "writer_opt")


def schedule(index):
    rng = random.Random(98745 + index)
    names = tuple(ROUTES)
    for turn in range(12):
        order = list(range(62))
        rng.shuffle(order)
        for rank in order:
            # One four-row Williams square repeated three times per input.
            yield turn, rank, [names[(index + turn + rank + j) % 4] for j in (0, 1, 3, 2)]


def bind(func, **values):
    return FunctionType(func.__code__, dict(func.__globals__, **values))


def sources():
    return {name:digest((HERE/name).read_bytes()) for name in ("measure.py", "candidate.py", "controls.py")}


def topology(pair):
    siblings = [Path(f"/sys/devices/system/cpu/cpu{k}/topology/thread_siblings_list")
                for k in sorted(pair)]
    if all(path.is_file() for path in siblings):
        return "sysfs", [path.read_text().strip() for path in siblings]
    # Guest environments may only expose logical core IDs. Record that
    # distinction rather than assuming host-level physical isolation.
    rows = [dict((a.strip(), b.strip()) for a,b in (line.split(":", 1)
                 for line in record.splitlines() if ":" in line))
            for record in Path("/proc/cpuinfo").read_text().split("\n\n")]
    cores = {int(r["processor"]): (r["physical id"], r["core id"]) for r in rows if "processor" in r}
    return "proc-cpuinfo", [",".join(str(i) for i in sorted(cores) if cores[i] == cores[k])
                           for k in sorted(pair)]


def run(root, originals, driver, output, cpus):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "isolation")
    need(all(p.resolve()==p for p in (root, originals, driver, output)) and
         not any(output.is_relative_to(p) for p in (root, originals, HERE.parent)), "private paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    tools = output/"bin"
    tools.mkdir()
    original = json.loads(pin(FLOW/"build.json", BUILD))
    study = json.loads(pin(FLOW/"flow.json", STUDY))
    pin(FLOW/"flow.py", study["code"])
    pin(FLOW/"build.py", original["code"])
    pin(driver, original["driver"])
    pin(COMPARE/"measure_records.py", F["BUILD"]["MEASURE"])
    comp = runpy.run_path(str(COMPARE/"measure_records.py"))
    comp["validate"](root)
    m = runpy.run_path(str(root/"experiments/hia_partition_compare/measure.py"))
    prod = root/"experiments/hia_workspace_frontend/producer.py"
    pin(prod, F["PRODUCER"])
    producer = runpy.run_path(str(prod))
    signal.signal(signal.SIGALRM, m["time_limit"])
    images, inputs = {}, {}
    for key in REQUIRED:
        image = original["images"][key]
        (tools/key).write_bytes(pin(originals/key, image["sha256"]))
        (tools/key).chmod(0o500)
        images[key] = image
    for key, (source, image) in PINS.items():
        raw = AUTHOR["generate"](root, key)
        need(digest(raw) == source, "program " + key)
        inputs[key] = raw
        (output/(key+".hepta")).write_bytes(raw)
        p = subprocess.run([driver], input=raw, capture_output=True, cwd=output, env=m["ENV"], timeout=40)
        need(not p.returncode and not p.stderr and digest(p.stdout) == image, "command " + key)
        (tools/key).write_bytes(p.stdout)
        (tools/key).chmod(0o500)
        images[key] = m["binary_info"](tools/key)
    code = sources()

    def validate():
        need(m["source_files"]()==original["planner_sources"] and comp["local"]()==original["record_sources"],
             "comparison sources")
        need(all(m["binary_info"](tools/name)==item for name,item in images.items()), "binary drift")
        need(sources()==code, "source drift")
        pin(driver, original["driver"])
        comp["validate"](root)

    validate()
    saved, inventory = F["reference"](root, tools, producer, m, comp, images)
    need(inventory == study["inventory"], "published input/output inventory")
    print("Complete references", len(inventory), flush=True)
    controls = CHECK["run"](tools, inputs, need)
    print("Controls", controls, flush=True)
    trace = bind(F["trace"], roles=bind(F["roles"], ROUTES=ROUTES))
    initial = os.sched_getaffinity(0)
    pair = set(cpus)
    need(len(pair)==2 and pair < initial, "CPU pair")
    topology_source, siblings = topology(pair)
    need(len(set(siblings))==2, "separate reported cores")
    result = dict(schema="hia.workspace.compact-lists.v1", build=BUILD, study=STUDY, source=original["head"],
                  driver=original["driver"], routes=ROUTES, images=images, pins=PINS, code=code,
                  controls=controls, topology=topology_source, siblings=siblings, blocks=[],
                  cpu=next(x.split(":",1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                           if x.startswith("model name")))
    for block, affinity in enumerate((initial, pair)):
        validate()
        os.sched_setaffinity(0, affinity)
        try:
            for item in saved:
                for key in ROUTES:
                    trace(key, producer, tools, images, item, m["ENV"])
            path = output/f"flow-{block}.csv"
            before, start = os.getloadavg(), F["stamp"]()
            print("Begin", block, start, flush=True)
            with path.open("x", newline="") as out:
                writer = csv.writer(out, lineterminator="\n")
                writer.writerow(F["COLUMNS"])
                for turn, rank, names in schedule(block):
                    for pos, key in enumerate(names):
                        for row in trace(key, producer, tools, images, saved[rank], m["ENV"]):
                            writer.writerow((block,turn,rank,pos,key,*row))
            finish, after = F["stamp"](), os.getloadavg()
            need(os.sched_getaffinity(0)==affinity, "affinity")
            result["blocks"].append(dict(block=block,cpus=sorted(affinity),start=start,finish=finish,
                                         before=before,after=after,sha256=digest(path.read_bytes())))
            print("Passed", block, finish, flush=True)
        finally:
            os.sched_setaffinity(0, initial)
        validate()
    (output/"results.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("root", "originals", "driver", "output"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--cpus", type=int, nargs=2, required=True)
    run(**vars(parser.parse_args()))
