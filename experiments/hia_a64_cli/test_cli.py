"""Untrusted observation changes must not be accepted as a qualifying trial."""
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_cli as v


def refuse(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return 1
    raise AssertionError("unexpected acceptance "+fn.__name__)


def change(x):
    return x+1 if type(x) is int else "0"*64


def run():
    tasks,subjects,refs,trials = v.retained()
    count = 0
    for i,row in enumerate(tasks):
        for j in range(1,len(row)):
            bad = tasks.copy()
            bad[i] = row.copy()
            bad[i][j] = change(row[j])
            count += refuse(v.table,bad,subjects)
    for k,row in subjects.items():
        for j in range(len(row)):
            bad = subjects.copy()
            bad[k] = row.copy()
            bad[k][j] = change(row[j])
            count += refuse(v.table,tasks,bad)
    for phone,linux in trials:
        def deny(d):
            return refuse(v.verify,d,tasks,refs,subjects)

        for i,(ns,flag) in enumerate(phone["samples"]):
            for pair in ([int(ns==0),flag],[ns,flag^1]):
                altered = phone["samples"].copy()
                altered[i] = pair
                count += deny(dict(phone,samples=altered))
        for group,items in (("device",("cleanup_confirmed","pin_rechecked","stdout_bytes","api")),
                            ("suite",("stream_bytes","controls","elapsed_ns")),
                            ("plan",("objects","roles","driver","uploads","tasks","subjects")),
                            ("exports",tuple(phone["exports"]))):
            for key in items:
                bad = deepcopy(phone)
                bad[group][key] = 0
                count += deny(bad)
        for i in range(3):
            for k in ("product","observed","elapsed_ns","before","after"):
                bad = deepcopy(phone)
                bad["generations"][i][k] = 0
                count += deny(bad)
        for i in range(len(linux["samples"])):
            altered = linux["samples"].copy()
            altered[i] = 0
            count += refuse(v.verify_cross,dict(linux,samples=altered),phone)
        for key in linux["executables"]:
            for field,value in (("sha256","0"*64),("dynamic_loader",True),("program_headers",[])):
                bad = deepcopy(linux)
                bad["executables"][key][field] = value
                count += refuse(v.verify_cross,bad,phone)
        count += refuse(v.fresh,phone,phone)
    for i in range(2):
        count += refuse(v.verify_cross,trials[i][1],trials[1-i][0])
    print("PASS",count,"negative schedule, ABI, digest and execution controls")


if __name__=="__main__":
    run()
