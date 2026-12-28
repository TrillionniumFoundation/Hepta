"""Reject unproved accesses and exhibit a separate arithmetic error that passes bounds alone."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from location import require,env,body,digest
from validate import Arm,PAIR,ROW,oracle
from cursor import source


def check(tmp,repo):
    env.snapshot(tmp)
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    from schedule import ScheduledPlan
    raw=source(repo)
    def altered(a,b):
        require(raw.count(a)==1,"stale target")
        return verify_program(assemble_program(raw.replace(a,b)))
    negative={}
    for key,before,after in (
        ("index",b"call(ri,rp)",b"call(ri,ro)"),
        ("stride",b"int.add.wrap(wp,stride)",b"int.add.wrap(wp,step)"),
        ("capacity",b'header:usize = const() {"value":4}',b'header:usize = const() {"value":5}'),
        ("offset",b'done:usize = const() {"value":1}',b'done:usize = const() {"value":2}'),
        ("reversed",b"compare.le(end,length)",b"compare.gt(end,length)"),
        ("codec",b'radix:usize = const() {"value":256}',b'radix:usize = const() {"value":255}')):
        p=altered(before,after)
        plan=ScheduledPlan(p,"decimal_batch")
        try:
            plan.build("subject")
        except ValueError as e:
            require(str(e).startswith(("unproved ","unsupported helper")) and not plan.c.data,
                    "unexpected rejection or speculative emission")
            negative[key]={"core":p.sha256,"reason":str(e).split(":")[0]}
        else:
            raise ValueError("unproved access admitted")
    # Bounds certificates alone must not be described as arithmetic proofs.
    p=altered(b'1844674407370955161',b'1844674407370955160')
    obj,_=ScheduledPlan(p,"decimal_batch").build("witness")
    peer=Arm(body(obj,"witness"))
    digits=b"18446744073709551615"
    expected=oracle(digits,0,20)
    bad=ROW.pack(0,0)
    require(expected!=bad,"wrong control")
    peer.check(digits,PAIR.pack(0,20),12,bad,1,True)
    return dict(rejected_before_emission=negative,arithmetic_only=dict(core=p.sha256,certificate="accepted",
                value=digits.decode(),oracle=ROW.unpack(expected),actual=ROW.unpack(bad),differential="refuted"))


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--hepta",type=Path,default=env.HERE.parents[1])
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(check(Path(tmp),p.parse_args().hepta),indent=2,sort_keys=True))
