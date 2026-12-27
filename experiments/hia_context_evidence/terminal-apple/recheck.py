"""Rebuild every measured record and the byte streams returned by the C harness."""
import collections
from pathlib import Path
import json
import sys
import statistics
import struct
import runpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import inputs
bench = runpy.run_path(str(HERE/"__main__.py"))
sha = bench["sha"]
methods = bench["METHODS"]
plan_pins = ["0d3d17d6205b0ae5a3cce6696b407f878961516904cef2bc49b445558e6e7273",
             "e0f176c90ea96b0443f115d853e05f963736363defcd689361f488f0ad882b88"]


def dist(values):
    assert len(values)==112
    quartiles = statistics.quantiles(values, n=4, method="inclusive")
    return [round(x,5) for x in quartiles]


def check(host, workload):
    read = lambda name:json.loads((HERE/(host+"-"+name+".json")).read_bytes())
    report = read("build")
    for name, expected in report["hashes"].items():
        if name in ("old.o","short.o"):
            k = "arm" if name=="old.o" else "csinc"
            evidence = json.loads((HERE.parent/"terminal-plan/recovered.json").read_bytes())
            assert evidence["static_arm_recheck"][k]["hashes"]["arm64-apple-macos13"]==expected
        else:
            assert sha((workload if name=="WORKLOAD.json" else HERE/name).read_bytes())==expected
    streams = [inputs.encode(i,workload) for i in range(2)]
    assert [sha(d) for d,meta in streams]==bench["STREAMS"]
    builds = {}
    baseline = {}
    for b in report["builds"]:
        v,l = b["variant"],b["layout"]
        code = [bytes.fromhex(b["code"][k]) for k in methods]
        assert list(map(len,code))==[[72,64][v],88,72,88,68]
        assert sha(code[0])==plan_pins[v]
        for k,raw in zip(methods[1:],code[1:]):
            assert baseline.setdefault(k,raw)==raw
        offset = [b["offsets"][k] for k in methods]
        assert sorted(offset,reverse=bool(l))==offset and len(set(offset))==5
        assert not any(addr%16 for addr in offset)
        words = struct.iter_unpack("<I",bytes.fromhex(b["dispatch"]))
        assert sum((w&0xfffffc1f)==0xd63f0000 for w, in words)==1
        assert (v,l) not in builds
        builds[v,l] = b"".join(code)
    assert len(builds)==4
    records = {}
    calls = 0
    for v in range(2):
        observed = read(str(v))
        assert len(observed)==4
        for t in observed:
            assert t["variant"]==v
            l,s = t["layout"],t["seed"]
            assert s in (0,1) and l in (0,1)
            plan = bench["schedule"](v,l,s)
            assert sha(bytes(x for row in plan for x in row))==t["schedule_sha256"]
            raw = bytearray(builds[v,l])
            assert len(t["measurements"])==len(plan)==700
            for i,((task,method),(wall,cpu)) in enumerate(zip(plan,t["measurements"])):
                assert wall>0 and cpu>0
                key = v,l,s,i//25,task,method
                assert key not in records
                records[key] = wall,cpu
                info = streams[s][1][task]
                raw.extend(struct.pack("<4Q",wall,cpu,info["calls"],info["total"]))
                calls += info["calls"]
            raw.extend(builds[v,l])
            assert sha(raw)==t["raw_sha256"]
    assert len(records)==5600
    stats = {}
    for v in range(2):
        for task,name in enumerate(inputs.TASKS):
            points = [(l,s,i,task) for l in range(2) for s in range(2) for i in range(28)]
            for clock,label in enumerate(["wall","cpu"]):
                row = stats[f"{v}-{name}-{label}"] = {}
                for ref in range(1,5):
                    values = [records[(v,*p,0)][clock]/records[(v,*p,ref)][clock] for p in points]
                    row[methods[ref]] = dict(iqr=dist(values),layout_median=[
                        round(statistics.median(x),5) for x in (values[:56],values[56:])])
                # Across separate executables, pair by layout, stream and round only.
                if v==1:
                    row["short_over_original"] = dict(iqr=dist([
                        records[(1,*p,0)][clock]/records[(0,*p,0)][clock] for p in points]))
    return dict(calls=calls,blocks=len(records),stats=stats),report


if __name__=="__main__":
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    workload = Path(sys.argv[1])
    result = {}
    first = None
    for h in ("a","b"):
        result[h], report = check(h,workload)
        if first is not None:
            assert first["hashes"]==report["hashes"] and first["builds"]==report["builds"]
        first = report
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
