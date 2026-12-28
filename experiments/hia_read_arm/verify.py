"""Check original objects in Unicorn, the independent lexical oracle and native C++ peers."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import ctypes
from pathlib import Path
import json
import struct
import subprocess
import sys
import tempfile
from time import perf_counter_ns
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import generate
from generate import ANDROID,ROOT,source,snapshot
from images import require,body,digest,load
import pack
from decode import decode


def audit(tmp,use_cpp):
    snapshot(tmp)
    from hepta.hia_agent_assembly import assemble_program
    from lower import compile_leaf,CORE
    from emulate import Machine,U
    sys.path.insert(0,str(HERE.parent/"hia_read_leaf_length"))
    from native_trials import tail_controls
    from model import T,trial
    p=source()
    manifest=json.loads((ANDROID/"objects.json").read_bytes())
    peers={}
    images={}
    programs=load()
    for k,raw in programs.items():
        text=body(raw,k)
        if k.startswith("hia"):
            actual,obj,plan=compile_leaf(p,k[4:])
            require(actual==text and raw==obj and plan==manifest["objects"][k]["plan"],"incorrect regeneration")
        decoded=list(decode(text))
        require(not any("x18," in s or "w18," in s for s in decoded),"platform register")
        peer=Machine(text)
        peers[k]=peer
        images[k]={"object":digest(raw),"text":digest(text),"bytes":len(text),"guards":peer.guards(),
                   "opcodes":dict(Counter(s.split()[0] for s in decoded))}
    cpp={}
    if use_cpp:
        code=ANDROID/"controls.cc"
        dll=tmp/"controls.so"
        subprocess.run(["g++","-O3","-std=c++17","-march=x86-64","-mtune=generic","-fPIC","-shared",code,"-o",dll],check=True)
        handle=ctypes.CDLL(dll)
        for key in ("cpp_neon","cpp_scalar"):
            fn=getattr(handle,key)
            fn.argtypes=[ctypes.c_char_p,ctypes.c_uint64]
            fn.restype=ctypes.c_uint64
            cpp[key]=fn
    altered=(HERE.parent/"hia_read_leaf_length/masked.hepta").read_text().replace('{"value":16}','{"value":15}',1)
    modified=assemble_program(altered)
    controls=0
    for prog,mode in ((modified,"scalar"),(modified,"neon"),(p,"unknown")):
        try:
            compile_leaf(prog,mode)
        except ValueError:
            controls+=1
        else:
            raise ValueError("negative profile accepted")
    results={}
    def check(group,records):
        inputs=sha256()
        outputs=sha256()
        total=invalid=size=0
        for i,(data,n) in enumerate(records):
            inputs.update(struct.pack("<II",len(data),n)+data)
            for k,peer in peers.items():
                got=peer.call(data,i%2)
                require(got==n,f"{group} {k} row {i}, size {len(data)}, got {got} expected {n}")
                if i%2048==0:
                    peer.preserved()
                if group=="historical":
                    require(peer.call(data,1-i%2)==n,"changed alignment")
            for key,fn in cpp.items():
                got=fn(data,len(data))
                require(got==n,f"{group} {key} row {i}, size {len(data)}, got {got} expected {n}")
            outputs.update(struct.pack("<I",n))
            if n==pack.INVALID:
                invalid+=1
            else:
                total+=n
            size+=len(data)
        for machine in peers.values():
            machine.preserved()
        results[group]={"cases":i+1,"bytes":size,"valid_tokens":total,"rejected":invalid,
                        "inputs":inputs.hexdigest(),"outputs":outputs.hexdigest()}
        print(group,results[group],file=sys.stderr,flush=True)
    cases,data=pack.materialize(ROOT)
    check("historical",cases)
    check("prior",((b,pack.count(b)) for b in (*T.controls(),*trial.lane.cases())))
    check("tail",((b,pack.count(b)) for b in tail_controls()))
    return {"unicorn":U.__version__,"core_sha256":CORE,"stream_sha256":digest(data),
            "cpp_host_peers":sorted(cpp),"images":images,"changed_requests_rejected":controls,"groups":results}


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--no-cpp",action="store_true")
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        print(json.dumps(audit(Path(work),not args.no_cpp),sort_keys=True,indent=2))
