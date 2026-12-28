"""Pair the new HIA route with all four commands of one native implementation."""
import argparse
import csv
import json
import os
from pathlib import Path
import random
import runpy
import signal
import sys

HERE = Path(__file__).resolve().parent
X = runpy.run_path(str(HERE/"cross.py"))
M, F, pin, need, digest = (X[n] for n in ("M","F","pin","need","digest"))


def schedule(language):
    rng = random.Random(98746)
    for turn in range(12):
        order = list(range(62))
        rng.shuffle(order)
        for rank in order:
            names = ["combined",language]
            yield turn, rank, names if (rank + turn) % 2 else names[::-1]


def run(root, observation, language, output):
    os.umask(0o077)
    output.mkdir(mode=0o700)
    tools = output/"bin"
    tools.mkdir()
    cross = X["run"](root, observation, language, tools)
    images = cross["images"]
    routes = cross["routes"]
    trace = M["bind"](F["trace"], roles=M["bind"](F["roles"], ROUTES=routes))
    original = json.loads(pin(M["FLOW"]/"build.json", M["BUILD"]))
    stock = json.loads(pin(M["FLOW"]/"flow.json", M["STUDY"]))
    producer = runpy.run_path(str(root/"experiments/hia_workspace_frontend/producer.py"))
    comp = runpy.run_path(str(M["COMPARE"]/"measure_records.py"))
    m = runpy.run_path(str(root/"experiments/hia_partition_compare/measure.py"))
    signal.signal(signal.SIGALRM, m["time_limit"])
    reference, inventory = F["reference"](root, observation/"bin", producer, m, comp, original["images"])
    need(inventory==stock["inventory"], "input and output digests")
    affinity = os.sched_getaffinity(0)
    for item in reference:
        for key in routes:
            trace(key,producer,tools,images,item,m["ENV"])
    path = output/"times.csv"
    before, start = os.getloadavg(), F["stamp"]()
    with path.open("x",newline="") as fp:
        writer=csv.writer(fp,lineterminator="\n")
        writer.writerow(F["COLUMNS"])
        for turn, rank, names in schedule(language):
            for pos, name in enumerate(names):
                for row in trace(name,producer,tools,images,reference[rank],m["ENV"]):
                    writer.writerow((0,turn,rank,pos,name,*row))
    finish, after = F["stamp"](), os.getloadavg()
    need(affinity==os.sched_getaffinity(0) and all(m["binary_info"](tools/k)==v for k,v in images.items()),
         "affinity or binaries changed")
    result = dict(schema="hia.workspace.compact-lists-pair.v1", cross=cross, code=digest(Path(__file__).read_bytes()),
                  cpus=sorted(affinity), start=start, finish=finish, before=before, after=after,
                  sha256=digest(path.read_bytes()))
    (output/"pair.json").write_text(json.dumps(result, sort_keys=True, indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("observation",type=Path)
    parser.add_argument("language",choices=("cpp","rust"))
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    run(args.root.resolve(), args.observation.resolve(), args.language, args.output.resolve())
