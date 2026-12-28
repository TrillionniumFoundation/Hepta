"""Census of locally emitted register plans under the prior Unicorn hooks."""
from argparse import ArgumentParser
from base64 import b64decode
from collections import Counter
import ctypes as ct
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths import HERE,OLD,env,digest,require,body
from decode import decode
from validate import Arm,corpus

module=importlib.util.spec_from_file_location("decimal_trace",OLD/"trace.py")
trace=importlib.util.module_from_spec(module)
module.loader.exec_module(trace)


def audit(tmp,raw):
    env.snapshot(tmp)
    lib=trace.hooks(tmp)
    checks=json.loads((HERE/"results/verified.json").read_bytes())
    require(digest(raw)==checks["objects_sha256"],"fixture drift")
    machines={}
    for key in checks["plans"]:
        item=json.loads(raw)["objects"][key]
        text=body(b64decode(item["elf"],validate=True),key)
        cpu=Arm(text)
        counters=trace.Counters()
        require(lib.attach(cpu.m._uch,ct.byref(counters))==0,"hook installation failed")
        machines[key]=(cpu,counters,text)
    def check(src,indices,out,index):
        for key,(cpu,stats,_) in machines.items():
            cpu.check(src,indices,len(out),out,len(out)//12,False)
            require(lib.verify(ct.byref(stats),indices,len(indices),key=="hia_plan")==0,
                    f"unexpected accesses in {key} on file {index}")
    inventory=corpus(check)
    require(inventory==checks["corpus"],"different corpus")
    profiles={}
    for key,(cpu,stats,text) in machines.items():
        ops=Counter()
        rows=list(decode(text))
        require(not any(stats.at[len(rows):]),"code extent")
        for i,row in enumerate(rows):
            if stats.at[i]:
                ops[row.split()[0]]+=stats.at[i]
        fields={k:getattr(stats,k) for k,_ in trace.Counters._fields_[1:7]}
        expected=inventory["digits"]+(inventory["rows"] if key=="hia_plan" else 0)
        require(fields["entries"]==ops["bl"]==411 and fields["read_src"]==expected and
                fields["read_spans"]==8*inventory["rows"] and fields["write_out"]==12*inventory["rows"],"bad counts")
        profiles[key]=dict(fields,body_sha256=digest(text),instructions=sum(ops.values()),opcodes=ops)
    return {"guests":profiles,"unicorn":trace.unicorn.__version__,"device_run":False,"oracle_sha256":inventory["sha256"]}


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--objects",type=Path,required=True)
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),parser.parse_args().objects.read_bytes()),indent=2,sort_keys=True))
