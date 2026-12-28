"""Confirm address coverage and count executed operations on each Arm body."""
from argparse import ArgumentParser
from base64 import b64decode
from collections import Counter
import ctypes as ct
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from shared import env,HERE,digest,require,body
from decode import decode
from validate import Arm,corpus
from profile import trace


def audit(tmp,raw):
    env.snapshot(tmp)
    lib=trace.hooks(tmp)
    expected=json.loads((HERE/"results/verified.json").read_bytes())
    require(digest(raw)==expected["objects_sha256"],"wrong objects")
    entries={}
    for key in expected["plans"]:
        obj=json.loads(raw)["objects"][key]
        text=body(b64decode(obj["elf"],validate=True),key)
        cpu=Arm(text)
        stats=trace.Counters()
        require(lib.attach(cpu.m._uch,ct.byref(stats))==0,"hook attachment")
        entries[key]=cpu,stats,text
    def check(src,indices,out,index):
        for key,(cpu,stats,_) in entries.items():
            cpu.check(src,indices,len(out),out,len(out)//12,False)
            require(lib.verify(ct.byref(stats),indices,len(indices),key=="hia_word")==0,
                    f"access mismatch in {key}, file {index}")
    result=corpus(check)
    require(result==expected["corpus"],"changed inventory")
    guests={}
    for key,(cpu,stats,text) in entries.items():
        ops=Counter()
        rows=list(decode(text))
        trap=expected["plans"][key]["plan"]["trap"]
        require(not any(stats.at[trap//4:]),"valid corpus took a fallback")
        for i,row in enumerate(rows):
            if stats.at[i]:
                ops[row.split()[0]]+=stats.at[i]
        fields={k:getattr(stats,k) for k,_ in trace.Counters._fields_[1:7]}
        reads=result["digits"]+(result["rows"] if key=="hia_word" else 0)
        require(fields["entries"]==ops["bl"]==411 and fields["read_src"]==reads and
                fields["read_spans"]==8*result["rows"] and fields["write_out"]==12*result["rows"],"bad counts")
        guests[key]=dict(fields,body_sha256=digest(text),instructions=sum(ops.values()),opcodes=ops)
    return {"guests":guests,"unicorn":trace.unicorn.__version__,"device_run":False,"oracle_sha256":result["sha256"]}


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--objects",type=Path,required=True)
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),parser.parse_args().objects.read_bytes()),indent=2,sort_keys=True))
