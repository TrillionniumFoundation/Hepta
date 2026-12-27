"""One fixed HIA reader, VM-only. No target images accepted."""
import argparse,sys,json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

HERE=Path(__file__).resolve().parent
PARTITION="54665fc1d910e1dd11061c8deabea19048b52ccf6d3c6544773f084b78595810"
FIX="c03f4916cfef50aafb00a2aad01ee9c08e003c2e32a47eae6b8e519f7146498c"
PIN="ef8071e3aa7971564d7fffadefaeb3e55bf3f120fa2ecc9a95f2e87559e5c0e5"

def need(test,message):
    if not test:
        raise ValueError(message)

def sha(buf):
    return sha256(buf).hexdigest()

def q(buf,k):
    return unpack_from("<Q",buf,k)[0]

def pretty(obj):
    return (json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

def setup():
    need(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"isolated and -B")
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument("--partition-dir",type=Path,default=HERE.parent/"native-module-partition")
    parser.add_argument("--case",choices=["general","control","both"],default="both")
    opts,rest=parser.parse_known_args()
    folder=opts.partition_dir.resolve(strict=True)
    index=(folder/"SHA256SUMS").read_bytes()
    need(sha(index)==PARTITION,"partition inventory")
    for row in index.decode().splitlines():
        digest,key=row.split("  ")
        p=folder/key
        need(p.resolve()==p and sha(p.read_bytes())==digest,"partition dependency")
    sys.argv[1:]=rest
    sys.path.insert(0,str(folder))
    import bridge
    need(bridge.PREVIOUS==FIX,"new fixups identity")
    args,c,prior,reference,previous=bridge.setup()
    args.kind=opts.case
    original=json.loads((folder/"observed.json").read_bytes())
    return args,c,prior,reference,previous,original

def compile_reader():
    import notation,compose
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    raw=(HERE/"facts.hepta").read_bytes()
    need(raw==notation.build(),"source round trip")
    program=assemble_program(raw)
    need(program.sha256==PIN==verify_program(program.canonical_bytes).sha256,"approved reader")
    return program,dict(core=PIN,source=sha(raw),functions=len(program.as_dict()["functions"]),
                        nodes=compose.size(program.as_dict())[0],core_bytes=len(program.canonical_bytes))

def segment(program,entry,s,h,w):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    need(program.sha256==PIN and entry in {"extract","finalize"},"only metadata")
    vm=_Machine(program,10_000_000,16<<20,None,256)
    roots=[_Owner(-1-i,bytearray(buf)) for i,buf in enumerate((s,h,w))]
    views=[_View(root,i!=0) for i,root in enumerate(roots)]
    values=vm.invoke(vm.functions[entry],views)
    report=vm.report(entry,"returned",values,external_roots=tuple(roots))
    need(roots[0].data==s and not vm.owners and not vm.chains and vm.loans_started==vm.loans_ended==0
         and len(values)==1 and all(v.active and v.parent is roots[i] and v.mutable==(i!=0)
         for i,v in enumerate(views)),"invocation scope")
    return values[0],bytes(roots[1].data),bytes(roots[2].data),report["steps"]

def extract(program,raw,verbose=False):
    h=w=bytes(131072)
    s=raw+bytes(64)
    entry="extract"
    trace=[]
    for step in range(46):
        status,output,state,ticks=segment(program,entry,s,h,w)
        trace.append([status,ticks,q(output,0),q(output,8),q(output,16)])
        if verbose:
            print(entry,*trace[-1],file=sys.stderr,flush=True)
        if status not in (100,101,0):
            return status,None,trace
        if status==0:
            need(entry=="finalize" and q(state,0)==2,"completed")
            return 0,output[:65536+16*q(output,8)],trace
        need(entry=="extract" and q(output,0)>q(h,0) and q(output,16)>q(h,16)
             and q(output,24)==len(raw) and 0<q(output,0)<=320 and q(output,8)<=4096,"monotone progress")
        h,w=output,state
        if status==100:
            entry="finalize"
    raise ValueError("finite reader calls")
