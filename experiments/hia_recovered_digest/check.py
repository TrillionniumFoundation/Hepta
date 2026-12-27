"""Recheck application, custody and timing records. Does not execute native code."""
from hashlib import sha256
from pathlib import Path
from statistics import median, quantiles
from struct import pack
import json
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent/"hia_receipt_step"
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
sys.path.insert(0,str(HERE))
import digest_bridge

def sha(b):
    return sha256(b).hexdigest()

def read(path):
    return json.loads(path.read_bytes())

def dist(values):
    q = quantiles(values,n=100,method="inclusive")
    return [round(t,6) for t in (q[24],median(values),q[74],q[94])]

def verify():
    manifest=read(HERE/"inventory.json")
    for p,h in manifest.items():
        assert sha((HERE/p).read_bytes())==h
    meta = read(HERE/"record.json")
    samples=[]
    for kind in ("general","control"):
        ref=read(PREVIOUS/("combined-"+kind+".json"))
        actual=read(HERE/(kind+".json"))
        for key in ("compiler","controller","image","object","issue","manifest","registration","tools","result"):
            assert actual[key]==ref[key],key
        assert actual["controller_vm_compared"] and not any(actual[k] for k in
                   ("host_digest","host_receipt","whole_program","input_target_executed"))
        d=actual["digest"]
        m=meta["records"][kind]
        assert d["builds"]==digest_bridge.BUILDS
        assert actual["services"]==[dict(digest="native-slices",step=m["code2"]),
                                     dict(receipt="native",core="native",step=m["code3"])]
        assert d["payload"]==m["service"][0]["payloads"][0] and d["reply"]==m["service"][0]["reply"]
        assert d["rounds"]==4 and d["items"]==m["items"] and d["body"]==m["body"]
        assert [(t["case"],t["status"]) for t in d["negative"]]==[
            ("truncated",91),("non_boundary",85),("nonempty_future",89),("invalid_count",84),("ordinal",87)]
        baseline={}
        for cycle in range(4):
            rows=read(HERE/(kind+"-"+str(cycle)+".json"))
            assert len(rows)==2*d["batches"]==2*m["batches"]
            prior=sha(bytes(16+40*m["items"]))
            start=0
            for j in range(0,len(rows),2):
                pair=rows[j:j+2]
                assert [t["order"] for t in pair]==[0,1]
                if (cycle+j//2)&1:
                    pair=pair[::-1]
                a,b=pair
                first=16*j
                stop=min(first+32,m["items"])
                for row,mode in zip(pair,("digest","slices"),strict=True):
                    assert (row["mode"],row["cycle"],row["first"],row["stop"])==(mode,cycle,first,stop)
                    assert row["status"]==int(stop<m["items"])
                    assert row["all_arguments_bytes"]==2*row["input_bytes"]
                    assert min(row[k] for k in ("build_ns","elapsed_ns","invocation_ns"))>0
                    assert row["elapsed_ns"]>=row["build_ns"]+row["invocation_ns"]
                    pinned=[row[k] for k in ("source","prior","result","runner","input_bytes")]
                    assert baseline.setdefault((first,mode),pinned)==pinned
                assert a["source"]==d["payload"] and a["prior"]==prior
                prior=a["result"]
                assert a["input_bytes"]==m["framed"]+2*(16+40*m["items"])
                n=16+40*(stop-first)
                header=pack("<5Q",start,first,start,m["framed"],m["items"])+bytes(n-40)
                assert sha(header)==b["prior"]
                size=b["input_bytes"]-2*n
                assert 0<size<=1048576
                start+=size
                samples.append((a,b))
            assert start==m["framed"]
    assert len(samples)==136
    report=dict(pairs=len(samples),decoded_argument_bytes=[
        sum(pair[i]["all_arguments_bytes"] for pair in samples) for i in (0,1)])
    for field in ("elapsed_ns","build_ns","invocation_ns"):
        a,b=([row[i][field] for row in samples] for i in (0,1))
        report[field]=dict(full_ms=dist([t/1e6 for t in a]),slices_ms=dist([t/1e6 for t in b]),
                           ratio=dist([y/x for x,y in zip(a,b)]),wins=sum(x>y for x,y in zip(a,b)))
    expected=read(HERE/"metrics.json")
    for key,value in report.items():
        if type(value) is dict:
            for k,v in value.items():
                assert expected[key][k]==v,(key,k)
        else:
            assert expected[key]==value
    print(json.dumps(report,sort_keys=True))

if __name__=="__main__":
    verify()
