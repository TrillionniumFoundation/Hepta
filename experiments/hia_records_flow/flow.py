"""Measure 62 complete assembly-to-workspace jobs across six matched routes."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import random
import resource
import runpy
import signal
import subprocess
import sys
import time
from types import FunctionType


HERE = Path(__file__).resolve().parent
BUILD = runpy.run_path(str(HERE/"build.py"))
need, digest = BUILD["need"], BUILD["digest"]
FRONTEND = "886545e581e276974b43d3d5130baf9a75bc9bfc7072e6ae250de14c408b9695"
WRITER = "9b439c24196da23c26345862f08dfd267b7ec5e0b75da52d232f264569dbee5a"
PRODUCER = "564bcd3a18a7027b6022ac3ac237eaf7c058035304a0e27318c5dc6ee38b8685"
ROUTES = {
    "stock": ("planner","reader","hia","writer"),
    "records": ("planner","reader","lanes_short","writer"),
    "backend": ("plan_opt","reader_opt","lanes_short","writer_opt"),
    "fused": ("plan_fused","reader_opt","lanes_short","writer_opt"),
    "rust": ("plan_rust","reader_opt","rust","writer_opt"),
    "cpp": ("plan_cpp","reader_opt","cpp","writer_opt"),
}
STAGES = ("planner", "reader", "records", "writer")
KEYS = ("PLANNER", "READER", "BATCH", "WRITER")
COLUMNS = ("block", "round", "rank", "slot", "route", "stage", "step", "wall_ns", "user_us", "system_us",
           "voluntary", "involuntary", "minor_faults", "major_faults")
PROFILE = tuple(ROUTES)


def wire(obj):
    return json.dumps(obj,separators=(",", ":")).encode()


def pin(path, expected):
    raw = path.read_bytes()
    need(digest(raw) == expected, "changed " + path.name)
    return raw


def schedule(block):
    rng = random.Random(98745+block)
    for turn in range(12):
        indices = list(range(62))
        rng.shuffle(indices)
        for rank in indices:
            roles = [PROFILE[(block+turn+rank+i)%6] for i in (0,1,5,2,4,3)]
            yield turn, rank, roles if turn < 6 else roles[::-1]


def roles(f, profile, tools, images, command):
    # One independent globals dictionary per instrumentation instance.
    # The checked-in producer and its globals are never changed.
    original = f["produce"]
    names = ROUTES[profile]
    pins = {k:images[v]["sha256"] for k,v in zip(KEYS,names)}
    instance = FunctionType(original.__code__,dict(original.__globals__,command=command,**pins))
    return instance, [tools/name for name in names]


def reference(root, tools, f, m, comp, images):
    exp = root/"experiments"
    reader = json.loads(pin(exp/"hia_workspace_frontend/results.json", FRONTEND))["rows"]
    writer = json.loads(pin(exp/"hia_workspace_writer/results.json", WRITER))["rows"]
    need(all(images[name]["sha256"] == f[k] for name,k in zip(ROUTES["stock"],KEYS)), "stock commands")
    saved, inventory = [], []
    for name, payload, expected, _ in m["REF"]["corpus"](root):
        source = payload[1:]
        records = []
        def record(path, sha, raw):
            output = f["command"](path, sha, raw)
            if path.name == "hia":
                need(output == comp["expected"](raw), "record reference")
            records.append((ROUTES["stock"].index(path.name), raw, output))
            return output
        proc, paths = roles(f,"stock",tools,images,record)
        answer = proc(source,name,*paths)
        out, plan, rows, segments = answer
        r,w = reader[name],writer[name]
        need(expected == plan and digest(plan)==w["plan"] and digest(source)==w["source"],"independent graph")
        need(len(out)==w["size"] and digest(out)==r["workspace"]==w["workspace"] and
             len(segments)==w["segments"] and digest(wire(segments))==r["frames"]==w["stream"],"workspace reference")
        need(digest(wire(rows))==r["batch_sha256"] and rows[-1][1]==r["functions"],"record stream")
        saved.append((name,source,answer,records))
        inventory.append(dict(name=name,source=digest(source),bytes=len(source),final=len(out),workspace=digest(out),
                              functions=r["functions"],requests=[[stage,len(a),len(b),digest(a),digest(b)]
                                                                for stage,a,b in records]))
    need(len(saved)==62 and sum(r["final"] for r in inventory)==20580952 and
         sum(r["functions"] for r in inventory)==2112, "workloads")
    return saved, inventory


def controls(root, tools, comp, m, images):
    sys.path.insert(0,str(root))
    for key in ("planner","plan_opt","plan_fused","plan_rust","plan_cpp"):
        counts = Counter()
        for label, frame, expected in m["REF"]["controls"]():
            m["invoke"](tools/key,frame,expected)
            counts[label] += 1
        need(counts == dict(insufficient=43,cyclic=110,singletons=79,refusal=11), "planner controls")
    for key in ("hia","lanes_short","rust","cpp"):
        trace = sha256()
        for frame, expected in comp["controls"]():
            m["invoke"](tools/key,frame,expected)
            trace.update(sha256(frame).digest()+sha256(expected or b"").digest()+bytes([0 if expected else 2]))
        need(trace.hexdigest()==comp["TRANSCRIPT"], "batch controls")
    for key in ("reader","reader_opt"):
        for frame in (b"",b"x", b"hia-asm.v1 hepta.hia.program.v9 test\nfn f0(\n"):
            m["invoke"](tools/key,frame,None)
    writer = runpy.run_path(str(root/"experiments/hia_workspace_writer/controls.py"))
    reports = {}
    for key in ("writer","writer_opt"):
        # Bind this separate control process to the independently verified ELF.
        globals_ = writer["invoke"].__globals__
        previous = globals_["WRITER"]
        try:
            globals_["WRITER"] = images[key]["sha256"]
            report = io.StringIO()
            with redirect_stdout(report):
                writer["check"](tools/key)
        finally:
            globals_["WRITER"] = previous
        r = json.loads(report.getvalue())
        need(r["cases"]==16 and r["segments"]==646 and r["refusals"]==27 and r["accepted_frame"]==1
             and r["writer"] == images[key]["sha256"], "writer controls")
        reports[key] = r
    return dict(planner=counts,records=comp["TRANSCRIPT"],reader_refusals=3,writer=reports)


def stamp():
    return datetime.now(timezone.utc).isoformat()


def delta(elapsed,a,b):
    return (elapsed,round((b.ru_utime-a.ru_utime)*1e6),round((b.ru_stime-a.ru_stime)*1e6),
            b.ru_nvcsw-a.ru_nvcsw,b.ru_nivcsw-a.ru_nivcsw,b.ru_minflt-a.ru_minflt,b.ru_majflt-a.ru_majflt)


def trace(profile, f, tools, images, item, env):
    name, raw, reference_output, requests = item
    stream = []
    def send(path, sha, data):
        index = len(stream)
        stage, request, expected = requests[index]
        need(path == paths[stage] and sha == images[path.name]["sha256"] and data == request and
             0 < len(data) <= 1048576,"request bytes or identity")
        signal.setitimer(signal.ITIMER_REAL, 15)
        try:
            a = resource.getrusage(resource.RUSAGE_CHILDREN)
            start = time.perf_counter_ns()
            result = subprocess.run([path], input=data, capture_output=True, env=env, cwd=path.parent)
            elapsed = time.perf_counter_ns()-start
            b = resource.getrusage(resource.RUSAGE_CHILDREN)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        need(result.returncode==0 and not result.stderr and result.stdout==expected and
             0 < len(result.stdout) <= 1048576, "response bytes or status")
        stream.append((stage,index,*delta(elapsed,a,b)))
        return result.stdout
    proc, paths = roles(f,profile,tools,images,send)
    a = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.perf_counter_ns()
    result = proc(raw,name,*paths)
    elapsed = time.perf_counter_ns()-start
    b = resource.getrusage(resource.RUSAGE_CHILDREN)
    need(result==reference_output and len(stream)==len(requests), "complete transport")
    stream.append((4,len(stream),*delta(elapsed,a,b)))
    return stream


def run(root, compare, tools, output, cpus):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and sys.platform=="linux", "isolated")
    need(all(p.resolve()==p for p in (root, compare, tools, output))
         and not any(output.is_relative_to(p) for p in (root, compare, tools)), "private output")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    meta = json.loads((tools/"build.json").read_bytes())
    images = meta["images"]
    need(meta["code"]==digest((HERE/"build.py").read_bytes()) and meta["tight"]==BUILD["BASE"] and
         meta["driver"]==BUILD["LANES"] and set(images)=={k for row in ROUTES.values() for k in row}, "build")
    pin(compare/"measure_records.py", BUILD["MEASURE"])
    comp = runpy.run_path(str(compare/"measure_records.py"))
    comp["validate"](root)
    exp = root/"experiments"
    path = exp/"hia_workspace_frontend/producer.py"
    pin(path,PRODUCER)
    f = runpy.run_path(str(path))
    m = runpy.run_path(str(exp/"hia_partition_compare/measure.py"))
    signal.signal(signal.SIGALRM,m["time_limit"])
    initial = os.sched_getaffinity(0)
    pair = set(cpus)
    need(len(pair)==2 and pair < initial, "two cores")
    siblings = [Path(f"/sys/devices/system/cpu/cpu{k}/topology/thread_siblings_list").read_text().strip()
                for k in sorted(pair)]
    need(siblings[0]!=siblings[1], "separate physical cores")
    def validate():
        need(all(m["binary_info"](tools/name)==item for name,item in images.items()), "executable drift")
        need(m["source_files"]()==meta["planner_sources"] and comp["local"]()==meta["record_sources"],"input drift")
        comp["validate"](root)
    validate()
    cases = controls(root, tools, comp, m, images)
    print("Controls passed", stamp(), flush=True)
    saved, inventory = reference(root, tools, f, m, comp, images)
    print("Complete reference",len(saved), stamp(),flush=True)
    result = dict(schema="hia.workspace.flow.v1", code=digest(Path(__file__).read_bytes()),
                  build=digest((tools/"build.json").read_bytes()), frontend=FRONTEND, writer=WRITER,
                  producer=PRODUCER, routes=ROUTES, controls=cases, inventory=inventory,
                  siblings=siblings, blocks=[], cpu=next(x.split(":",1)[1].strip() for x in
                  Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")))
    for block, affinity in enumerate((initial,pair)):
        validate()
        os.sched_setaffinity(0,affinity)
        try:
            for item in saved:
                for name in PROFILE:
                    trace(name,f,tools,images,item,m["ENV"])
            path = output/f"flow-{block}.csv"
            before, start = os.getloadavg(), stamp()
            print("Begin", block, start, flush=True)
            with path.open("x",newline="") as fp:
                writer = csv.writer(fp,lineterminator="\n")
                writer.writerow(COLUMNS)
                for turn, rank, names in schedule(block):
                    for pos, name in enumerate(names):
                        for row in trace(name,f,tools,images,saved[rank],m["ENV"]):
                            writer.writerow((block,turn,rank,pos,name,*row))
            finish, after = stamp(), os.getloadavg()
            need(os.sched_getaffinity(0)==affinity, "affinity changed")
            result["blocks"].append(dict(block=block,cpus=sorted(affinity),start=start,finish=finish,
                                         before=before,after=after,sha256=digest(path.read_bytes())))
            print("Passed", block, finish,flush=True)
        finally:
            os.sched_setaffinity(0,initial)
        validate()
    (output/"flow.json").write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("root","compare","tools","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    run(**vars(p.parse_args()))
