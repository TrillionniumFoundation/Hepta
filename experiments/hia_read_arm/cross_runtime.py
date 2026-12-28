"""Check the fixed runtime counterpart, retaining the prior overlap decisions."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import ctypes
import json
import struct
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from generate import snapshot,ANDROID
from images import load,body,digest,require
from pack import count,LIMIT


def audit(tmp,runtime):
    snapshot(tmp)
    from emulate import Machine
    sys.path.insert(0,str(HERE.parent/"hia_token_transfer"))
    from transfer import runtime_files,RUNTIME
    path=HERE.parent/"hia_token_transfer/results/runtime.jsonl"
    rows=list(map(json.loads,path.read_bytes().splitlines()))
    machines={key:Machine(body(raw,key)) for key,raw in load().items()}
    for peer in machines.values():
        peer.guards()
    dll=tmp/"peers.so"
    subprocess.run(["g++","-std=c++17","-O3","-march=x86-64","-fPIC","-shared",ANDROID/"controls.cc","-o",dll],check=True)
    handle=ctypes.CDLL(dll)
    controls=[handle.cpp_scalar,handle.cpp_neon]
    for fn in controls:
        fn.argtypes=[ctypes.c_char_p,ctypes.c_uint64]
        fn.restype=ctypes.c_uint64
    cohorts=defaultdict(Counter)
    inputs=sha256()
    output=sha256()
    for i,((path_name,src),row) in enumerate(zip(runtime_files(runtime),rows,strict=True)):
        require(path_name==row["path"] and digest(src)==row["sha256"] and len(src)==row["bytes"]<=LIMIT,
                "unexpected source")
        n=count(src)
        require(n==row["tokens"] and n<=len(src),"unmatched lexical oracle")
        values=[m.call(src,right) for m in machines.values() for right in (True,False)]
        require(values==[n]*8 and all(f(src,len(src))==n for f in controls),"counter disagreement")
        for m in machines.values():
            m.preserved()
        inputs.update(struct.pack("<I",len(src))+src)
        output.update(struct.pack("<I",n))
        for key in ("all",row["decision"]):
            cohorts[key].update(cases=1,bytes=len(src),tokens=n)
    return dict(revision=RUNTIME,manifest_sha256=digest(path.read_bytes()),cohorts=cohorts,
                input_sha256=inputs.hexdigest(),outputs_sha256=output.hexdigest())


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--runtime",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        print(json.dumps(audit(Path(work),args.runtime),sort_keys=True,indent=2))
