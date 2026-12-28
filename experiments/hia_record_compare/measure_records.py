"""Time complete function-record canonicalization, one fresh executable per batch."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
from itertools import permutations
import json
import os
from pathlib import Path
import platform
import runpy
import signal
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEAD_ID = "d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9"
TREE = "0d12ea4ccf46c7c3034001ca0c506814333580db"
RESULTS = "886545e581e276974b43d3d5130baf9a75bc9bfc7072e6ae250de14c408b9695"
TRANSCRIPT = "8e28d62c4cea6c8f4a8aa3d9f97fe5ecf58da1655465a22d5e05a7b9a2c718a6"
HEAD = b'{"schema":"hepta.hia.program.v9","module":"test_records","functions":['
END = b']}'


def wire(data):
    return json.dumps(data, separators=(",", ":"), sort_keys=True).encode()


def sample(body, head=HEAD):
    return head + body + END


def expected(raw):
    rows = [wire(row) for row in json.loads(raw)["functions"]]
    return b"".join(struct.pack("<Q", len(row)) + row for row in rows)


def controls():
    # Shared fixtures from hia_workspace_frontend/controls.py, including private frame limits.
    normal = b'{"name":"f0","op":"call","out":[],"attrs":{"function":"f1"}}'
    positive = [sample(normal), sample(normal, HEAD.replace(b".v9", b".v8")),
                sample(b",".join([normal]*256)), sample(b'{"b":false,"a":[true,{},[],0,471]}'),
                sample(b'{"z":0,"aa":1,"a":2,"A":3,"B":4,"b":5,"k":6,"c":7}'),
                sample(b'{"v":'+b'['*31+b'0'+b']'*31+b'}')]
    fields = normal[1:-1].split(b",")
    positive += [sample(b"{"+b",".join(group)+b"}") for group in permutations(fields)]
    limit = b'{"q":"' + b"v"*(900000-len(sample(b'{"q":""}'))) + b'"}'
    positive.append(sample(limit))
    bad = [b"", HEAD, sample(b""), sample(normal)+b" ", sample(normal)[:-1], sample(limit+b" "),
           sample(normal, HEAD.replace(b".v9", b".v7")),
           sample(normal, HEAD.replace(b"test_records", b"")),
           sample(normal, HEAD.replace(b"test_records", b"BadName")),
           sample(normal, HEAD.replace(b"test_records", b"x"*65)),
           sample(b",".join([normal]*257)), sample(b'{"v":'+b'['*32+b'0'+b']'*32+b'}'),
           sample(b'{"a":1,"a":2}'), sample(b'{"k":1,"a":0,"k":2}'),
           sample(b'{"x":{"a":1,"a":2}}'), sample(wire({str(i):i for i in range(9)})),
           sample(wire({"a"*33:0})), sample(b'{"k":"a\\tb"}'), sample(b'{"k":"bad space"}'),
           sample(b'{"k":00}'), sample(b'{"k":-1}'), sample(b'{"k":truee}'), sample(b'{"k":false,}'),
           sample(b'{"k":[1,]}'), sample(b'{"k":1]'), sample(b'{"k":{]}}'), sample(b'{"k"0}'),
           sample(b'{"x":null}'), sample(b'[]'), sample(normal+b","), sample(normal+b",1")]
    bad += [sample(normal)[:i] for i in (1, 42, 58, 64, 70, 79, 81, 87, 91, 105, 118, 123, 125)]
    return [(raw, expected(raw)) for raw in positive] + [(raw, None) for raw in bad]


def sha(raw):
    return sha256(raw).hexdigest()


def require(test, msg):
    if not test:
        raise ValueError(msg)


def local():
    return {name: sha((HERE / name).read_bytes()) for name in
            ("measure_records.py", "records.rs", "records.cpp")}


def validate(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=root, text=True).splitlines()
    require(git("rev-parse", "HEAD", "HEAD^{tree}") == [HEAD_ID, TREE] and
            not git("status", "--porcelain"), "different or modified source checkout")


def compile_all(root, compiler, out, m, f):
    exp = root / "experiments"
    src = (root / "examples/hia_bootstrap/assembly_core_frontend.hepta").read_bytes()
    line, split, rest = src.partition(b"\n")
    shifted = line.removesuffix(b"assembly_core_frontend")+b"selfhost_exec"+split+rest
    require(sha(compiler.read_bytes()) == m["SEED"], "unexpected compiler")
    for name, source, identity in (
            ("reader", shifted, f["READER"]),
            ("planner", (exp / "hia_native_partition/partition.hepta").read_bytes(), f["PLANNER"]),
            ("hia", (exp / "hia_workspace_frontend/batch.hepta").read_bytes(), f["BATCH"])):
        p = subprocess.run([compiler], input=source, capture_output=True, env=m["ENV"], cwd=out,
                           check=True, timeout=25)
        require(not p.stderr and sha(p.stdout) == identity, name)
        (out / name).write_bytes(p.stdout)
        (out / name).chmod(0o500)
    versions = {}
    for name, cc, ext in (("rust", "rustc", "rs"), ("cpp", "g++", "cpp")):
        versions[name] = subprocess.check_output([cc, "--version"], timeout=15, text=True).splitlines()[0]
        subprocess.run([cc, *m["FLAGS"][name], HERE / ("records."+ext), "-o", out/name],
                       timeout=120, cwd=out, check=True)
        (out/name).chmod(0o500)
    return versions


def corpus(root, out, f):
    results = (root / "experiments/hia_workspace_frontend/results.json").read_bytes()
    require(sha(results) == RESULTS, "different reference")
    frames, manifest = [], []
    for name, info in json.loads(results)["rows"].items():
        src = (root / "examples/hia_bootstrap" / (name+".hepta")).read_bytes()
        plan = f["command"](out/"planner", f["PLANNER"], b"\x04"+src)
        group = []
        for lo, hi, source in f["slices"](src, plan):
            raw = f["command"](out/"reader", f["READER"], source)
            ref = expected(raw)
            row = [lo, hi, sha(source), sha(raw), sha(ref), len(ref)]
            group.append(row)
            frames.append((raw, ref))
            manifest.append([name, len(raw), *row])
        require(sha(wire(group)) == info["batch_sha256"] and hi == info["functions"], name)
    require(len(frames) == 71 and sum(len(r) for _, r in frames) == 20427125, "coverage")
    return frames, manifest


def now():
    return datetime.now(timezone.utc).isoformat()


def run(root, compiler, output, cpus):
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
            and platform.machine() == "x86_64", "isolated Linux x86-64 Python required")
    require(all(p.resolve() == p for p in (root, compiler, output)) and
            not output.is_relative_to(root) and not output.is_relative_to(HERE), "paths")
    os.umask(0o077)
    validate(root)
    output.mkdir(mode=0o700)
    exp = root / "experiments"
    m = runpy.run_path(str(exp / "hia_partition_compare/measure.py"))
    f = runpy.run_path(str(exp / "hia_workspace_frontend/producer.py"))
    signal.signal(signal.SIGALRM, m["time_limit"])
    orig, bound = os.sched_getaffinity(0), set(cpus)
    require(len(bound) == 2 and bound <= orig, "CPU pair")
    pairs = [Path(f"/sys/devices/system/cpu/cpu{i}/topology/thread_siblings_list").read_text().strip()
             for i in sorted(bound)]
    require(pairs[0] != pairs[1], "distinct physical cores")
    receipt = dict(schema="hia.records.process.v1", source=HEAD_ID, tree=TREE, files=local(),
                   compiler=m["SEED"], flags=m["FLAGS"], reference=RESULTS, controls=TRANSCRIPT,
                   cpu=next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                            if s.startswith("model name")), linux=platform.release(),
                   python=platform.python_version(), blocks=[])
    samples = output/"samples.csv"
    with samples.open("x", newline="") as fd:
        w = csv.writer(fd, lineterminator="\n")
        w.writerow(m["COLUMNS"])
        for block, affinity in enumerate((orig, bound)):
            out = output / str(block)
            out.mkdir()
            versions = compile_all(root, compiler, out, m, f)
            def images():
                return {k:m["binary_info"](out/k) for k in (*m["TOOLS"], "planner", "reader")}
            binaries = images()
            frames, inventory = corpus(root, out, f)
            require(receipt.setdefault("binaries", binaries) == binaries and
                    receipt.setdefault("versions", versions) == versions and
                    receipt.setdefault("inventory", inventory) == inventory, "changed build")
            os.sched_setaffinity(0, affinity)
            try:
                require(os.sched_getaffinity(0) == affinity, "affinity mismatch")
                for name in m["TOOLS"]:
                    transcript = sha256()
                    for raw, ref in controls():
                        m["invoke"](out/name, raw, ref)
                        transcript.update(sha256(raw).digest()+sha256(ref or b"").digest()+
                                          bytes([0 if ref else 2]))
                    require(transcript.hexdigest() == TRANSCRIPT, "control mismatch")
                for i, frame in enumerate(frames):
                    for name in m["ORDERS"][i % 6]:
                        m["invoke"](out/name, *frame)
                print("Validated controls and 71 warmup batches", block, flush=True)
                start, pressure = now(), os.getloadavg()
                for turn, rank, order in m["schedule"](block, len(frames)):
                    for pos, name in enumerate(order):
                        values = m["invoke"](out/name, *frames[rank])
                        w.writerow((block, turn, rank, pos, name, *values))
                fd.flush()
                require(os.sched_getaffinity(0) == affinity and binaries == images(), "block drift")
                receipt["blocks"].append(dict(start=start, end=now(), logical_cpus=sorted(affinity),
                                              pressure_before=pressure, pressure_after=os.getloadavg()))
            finally:
                os.sched_setaffinity(0, orig)
    validate(root)
    require(local() == receipt["files"] and sha(compiler.read_bytes()) == m["SEED"], "input drift")
    receipt["samples"] = sha(samples.read_bytes())
    (output/"receipt.json").write_text(json.dumps(receipt, separators=(",", ":"), sort_keys=True)+"\n")
    print("RECORDS_PASS", receipt["samples"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("root", "compiler", "output"):
        p.add_argument("--"+k, type=Path, required=True)
    p.add_argument("--cpus", type=int, nargs=2, required=True)
    run(**vars(p.parse_args()))
