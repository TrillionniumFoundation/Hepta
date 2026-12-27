"""Reference Core VM examples over every admitted length. No native calls."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from profile_v5 import CASES,HEAD,HERE,bundle,digest,read,require,scripts,setup,source

HIGH = (1<<64)-1


def corpus(name):
    raw = bytes(range(256))*16
    for n in range(CASES[name][0]+1):
        data = raw[:n]
        if name=="length":
            yield data,[]
        elif name=="update_byte":
            yield data,[max(0,n-1),137,True]
        else:
            for i in sorted({0,max(0,n-1),n,HIGH}):
                if name=="word_access":
                    yield data,[i,0]
                else:
                    yield data,[i]
            if name=="word_access" and n>=8:
                for i in sorted({0,1,n-8}):
                    word = int.from_bytes(data[i:i+8],"little")
                    yield data,[i,word]
                    yield data,[i,word^1]
    if name=="update_byte":
        for x in range(256):
            raw = bytes((76,x,82))
            for args in ([1,137,True],[1,137,False],[3,1,True],[HIGH,255,True]):
                yield raw,args
    if name in ("read_byte","lookup"):
        for x in range(256):
            yield bytes([x]),[0]


def expected(name,data,args):
    n = len(data)
    if name=="length":
        return n,data
    i = args[0]
    if name=="lookup":
        return (data[i] if i<n else 256),data
    if name=="read_byte":
        return (data[i] if i<n else None),data
    if name=="word_access":
        return (int(int.from_bytes(data[i:i+8],"little")==args[1]) if i+8<=n else None),data
    require(name=="update_byte","function")
    if args[2] and i<n:
        value = (data[i]+args[1])%256
        return value,data[:i]+bytes([value])+data[i+1:]
    return 0,data


def summarize(name,observe=None):
    lengths,stats,chain = set(),Counter(),sha256()
    for data,args in corpus(name):
        n = len(data)
        lengths.add(n)
        value,out = expected(name,data,args)
        status = "trapped" if value is None else "returned"
        if observe:
            actual = observe(data,args)
            b, = actual["buffers"]
            require(actual["status"]==status and b["sha256"]==digest(out) and b["byte_length"]==n
                    and (actual.get("values")==[value] if value is not None else actual.get("trap_code")=="bounds"),
                    "Core VM or caller byte mismatch")
        stats.update([status])
        stats.update(changed=int(data!=out))
        chain.update(bundle([digest(data),args,status,value,digest(out)]))
    require(lengths==set(range(CASES[name][0]+1)),"dynamic lengths")
    return dict(name=name,counts=dict(stats),lengths=len(lengths),transcript_sha256=chain.hexdigest())


def run(args):
    tool,guard = setup(args)
    from hepta.hia_agent_buffers import reference_observation
    from hepta.hia_agent_store import AgentRejected
    rows = []
    for name,(extent,_,_) in CASES.items():
        p = tool.assemble_program(source(name))
        def observe(data,arguments):
            return reference_observation(p,dict(function=name,arguments=[dict(bytes_hex=data.hex()),*arguments]),
                                         ((name,extent),),steps=200,heap=0)
        r = summarize(name,observe)
        try:
            observe(bytes(extent+1),next(corpus(name))[1])
        except AgentRejected as error:
            require(error.code=="E_HIA_BUFFER_EXTENT","snapshot extent")
        else:
            raise ValueError("VM snapshot limit not enforced")
        rows.append(dict(**r,core_sha256=p.sha256,oversize_snapshot="E_HIA_BUFFER_EXTENT"))
    guard()
    return dict(schema="hia.external.v5.borrow.vm.v1",records=rows,checkout=HEAD,
                scripts=scripts("profile_v5.py","examples.py"),loaded=False,invoked=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    args = cli.parse_args()
    args.solver_dir = HERE
    sys.stdout.buffer.write(bundle(run(args)))
