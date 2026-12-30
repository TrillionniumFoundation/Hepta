# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run fixed synthetic chains on the VM and native flat bodies. No external actions."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from observe import OUTPUT, STATE, Observe, digest, need, prior


class Test:
    def __init__(self, a, sources, model, compiler):
        self.a, self.m = a, model
        self.objects = {}
        self.carry = {}
        need(model.OUT == OUTPUT and model.SIZE[640] == STATE,"model")
        for i in model.TESTED:
            first,second = (a.prepare(i,{"abi":model.ABI}) for _ in range(2))
            need(first.image == sources[i]["output"] and first.body == second.body
                 and first.program.canonical_bytes == second.program.canonical_bytes, ("rebuild",i))
            self.objects[i] = first
        self.inspect = Observe(a,compiler)

    def control(self):
        m = self.m
        raw = m.packet(m.INFO,[1,0,1,41,5,6],b"title/title")
        expected = m.result(b"HINFR001",4,0,0,9442160)
        n,reply,_,c = self.a.pair(self.objects[640],"capacity",raw,1024,65536)
        need(n == 64 and reply == expected.ljust(1024,b"\0"),"capacity")
        c.update(role="control",packet=digest(raw),payload=digest(expected))

    def __call__(self,i,label,raw,answer,role="positive",stream=None,start=False):
        key = i,stream
        t = self.objects[i]
        if stream is None:
            need(i in (638,643),"stateless")
            n,out,_,c = self.a.pair(t,label,raw,OUTPUT,self.m.SIZE[i])
        else:
            need(start == (key not in self.carry),("state",key))
            before = bytes(self.m.SIZE[i]) if start else self.carry[key]
            if i == 640:
                n,out,w,c = self.inspect.window(t,label,raw,before)
            else:
                n,out,w,c = self.a.prior_state(t,label,raw,bytes(OUTPUT),before)
            c.update(stream=stream,start=start)
            if role == "handoff":
                self.carry[key] = bytes(w)
            else:
                self.carry.pop(key,None)
        need(n == (64 if stream is not None else len(answer))
             and out == answer.ljust(OUTPUT,b"\0"),("answer",i,label,n))
        c.update(role=role if i == 640 else "dependency",packet=digest(raw),payload=digest(answer))
        return bytes(out[:len(answer)])


def main():
    cli = ArgumentParser(description=__doc__)
    for arg in ("root","runtime","ledger","compiler","dispatch","scratch","first","second","base","model"):
        cli.add_argument("--"+arg,type=lambda p: Path(p).resolve(strict=True),required=True)
    args = cli.parse_args()
    args.part,args.of = 0,1
    m = prior(args.model)
    from compare import LEDGER, read
    sources = read(args.ledger,LEDGER)
    need(digest((args.base/"business.py").read_bytes()) == m.BASE,"base")
    sys.path.insert(0,str(args.base))
    import business as biz

    with biz.setup(args):
        test = Test(biz.base,sources,m,args.compiler)
        test.control()
        cases = [m.chain(test,j,*sample) for j,sample in enumerate(m.SAMPLES)]
        need(cases == json.loads((args.model/"vm_only.json").read_bytes())["cases"],"prior VM")
        for i in m.TESTED:
            rec = dict(test.objects[i].report(),assemblies=2)
            print(json.dumps(rec,sort_keys=True,separators=(",",":")))


if __name__ == "__main__":
    main()
