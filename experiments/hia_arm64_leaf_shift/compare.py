# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare the original object ledger and check register operations with arbitrary inputs."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import z3 as z


def compare(base,extended,target):
    sys.path[:0] = [str(extended)]
    from check import install,run,plans,inspect,need,TARGETS
    from values import result
    prior = json.loads((base/"results.json").read_bytes())
    master = list(plans())
    ledgers = {}
    with TemporaryDirectory() as name:
        tool = Path(name)/"tool"
        install(target,tool)
        for idx,triple in enumerate(TARGETS):
            before = prior["profiles"][idx]
            need(before["target"]==triple and before["objects"]==76,"profile")
            ledger = sha256()
            for text in master[:76]:
                wire = (triple+"\n"+text).encode()
                raw = run("qemu-aarch64",tool,wire=wire)
                inspect(raw,idx,text)
                ledger.update(sha256(wire).digest()+sha256(raw).digest())
            need(ledger.hexdigest()==before["pairs_sha256"],"prior outputs")
            ledgers[triple] = dict(identical=76,sha256=ledger.hexdigest())

        x,y = z.BitVecs("x y",32)
        checks = {}
        totals = 0
        for i,op in enumerate(("bic","orn","eon","lslv","lsrv","asrv","rorv")):
            text = master[76+9*i]
            raw = run("qemu-aarch64",tool,wire=(TARGETS[0]+"\n"+text).encode())
            _,_,_,body,ops = inspect(raw,0,text)
            need(len(ops)==1 and ops[0][0]==op,"spelling")
            model = result(ops,[x,y],z)
            controls = 32 if i>=3 else 1
            for k in range(controls):
                if i<3:
                    ref = (~(~x|y),~(~x&y),~(x^y))[i]
                elif k==0:
                    ref = x
                elif i==3:
                    ref = z.Concat(z.Extract(31-k,0,x),z.BitVecVal(0,k))
                elif i==4:
                    ref = z.ZeroExt(k,z.Extract(31,k,x))
                elif i==5:
                    ref = z.SignExt(k,z.Extract(31,k,x))
                else:
                    ref = z.Concat(z.Extract(k-1,0,x),z.Extract(31,k,x))
                q = z.SolverFor("QF_BV")
                q.set(timeout=4000)
                if i>=3:
                    q.add(z.Extract(4,0,y)==k)
                q.add(ref!=model)
                need(q.check()==z.unsat,(op,k))
                totals += 1
            checks[op] = dict(bytes=body.hex(),proved=controls)
    return dict(previous=ledgers,isolated_operations=checks,unsat=totals,z3=z.get_version_string())


if __name__=="__main__":
    print(json.dumps(compare(*(Path(a).resolve(strict=True) for a in sys.argv[1:])),sort_keys=True,indent=2))
