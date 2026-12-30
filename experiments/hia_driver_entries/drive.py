"""Closed fixture driver. Never dispatch the requests returned by the HIA policies."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import platform
import struct
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
PRIOR='479cba135bf3ed2a62d88061e6902f7383e78da88dc5e4067f7da9db70010f8a'
PIN={
    'replay_states.py':'20dcdeb6ff794f191ae0d44e2bbe1c1a7a54d467a3e8575126dae62785dedee2',
    'machine_chain.py':'e89e04eda12765775508fffd8eb0b7d071f8ab861fadc1617f59acdf95ad0b9c',
    'author_pair.py':'b855ac147ac47351520de67eb64598ba22b9b2c9a429bce7b46d98a4c0546d95',
    'remaining.jsonl':PRIOR,
}
BOOT='examples/hia_bootstrap/'
MIB=1<<20
MASK=(1<<64)-1


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def q(*words):
    return struct.pack('<'+'Q'*len(words),*(w&MASK for w in words))


def word(data,at=0):
    return struct.unpack_from('<Q',data,at)[0]


def record(data):
    return q(len(data))+data


def source(path):
    return rs.pin(rs.root/path,inventory[0][path]['v1_sha256'])


@lru_cache(maxsize=16)
def component(path):
    row=inventory[0][path]
    need(row['command']==['flat'],path)
    image=rs.e.build(rs.e.COMPILER_PATH,source(path))
    need(len(image)==row['bytes'] and digest(image)==row['sha256'],path)
    return image


class Driver:
    def __init__(self,path):
        ledger,ordinary,_=inventory
        self.path=path
        self.pair=ledger[path]
        self.original=ordinary[path]
        self.name=f'fixture-{list(ledger).index(path)}'
        self.frames={}
        self.checks=[]
        self.targets={}
        self.handles={}
        self.elf=None
        self.prior=None

    def __call__(self,label,payload,*,out=128,work=4096,initial=b'',saved=b'',resume=False,patch=(),
                 denied=False,cap=None):
        if resume:
            need(self.prior is not None and not initial and not saved,'no previous frame')
            saved,initial=self.prior
            need(len(initial)==work and len(saved)==out,'resume size')
        need((payload or self.path.startswith(BOOT+'mcp_') or self.path in (
            BOOT+'controller_probe.hepta',BOOT+'continuation_policy.hepta')) and len(payload)<=8*MIB and len(initial)<=work<=16*MIB and len(saved)<=out<=8*MIB,
             (self.path,label,'extent'))
        ram=bytearray(initial)
        for at,raw in patch:
            need(0<=at and at+len(raw)<=work,'bad fixture observation')
            if len(ram)<at+len(raw):
                ram.extend(bytes(at+len(raw)-len(ram)))
            ram[at:at+len(raw)]=raw
        if cap is None:
            need(out+work+len(payload)<=8*MIB and out+work+4<=8*MIB,'pair capacity')
            ram=bytes(ram).ljust(work,b'\0')
            output=saved.ljust(out,b'\0')
            reference,ticks=machine.vm(self,payload,output,ram)
            if (out,work) not in self.targets:
                self.targets[out,work]=machine.Paired.prepare(self,out,work)
            child=rs.e.limited_entry(self.targets[out,work],output+ram+payload,False)
            need(child.returncode==0 and not child.stderr and child.stdout==reference,
                 (self.path,label,'native readback'))
            actual=child.stdout[:out]
            state=child.stdout[out:-4]
            status=struct.unpack_from('<I',child.stdout,out+work)[0]
            adapter=self.frames[f'{out}/{work}']
            self.prior=(actual,state)
        else:
            from samples import Case
            need(not resume and not saved,'prefix capture requires fresh output')
            a,b=cap
            test=Case(label,'driver',payload,out,work,bytes(ram),a,b)
            wide=self.pair['command']==['exec-wide']
            if self.elf is None:
                data=source(self.path)
                self.ref=rs.e.admit(data,wide)
                self.elf,self.body=rs.e.package(self.pair,data,wide)
                need(digest(self.elf)==self.original,'old executable')
            vm=rs.replay.vm(self.ref,test)
            status,actual,state,ticks=vm
            observed=rs.replay.observe(self.body,test,vm,self.elf,wide)
            adapter=observed['adapter']
            output=b''
            self.prior=None
        self.checks.append(dict(case=label,denied=denied,bytes=len(payload),packet=digest(payload),
                                capacity=[out,work],capture=[len(actual),len(state)],initial=digest(ram),
                                initial_output=digest(output),resume=resume,overlays=[[at,len(v)] for at,v in patch],
                                status=status,output=digest(actual),state=digest(state),steps=ticks,adapter=adapter))
        return status,actual,state

    def facts(self,**kwargs):
        self.checks[-1]['facts']=kwargs

    def expect(self,label,payload,expected,*,code=None,**kwargs):
        status,output,state=self(label,payload,**kwargs)
        expected_code=len(expected) if code is None else code
        need(status==expected_code and output.startswith(expected),(label,status,expected_code,output[:80],expected[:80]))
        self.facts(expected_prefix=len(expected))
        return state

    def policy(self,label,payload,work,phase,op,args=(),*,mask=0,**kwargs):
        code,out,state=self(label,payload,work=work,**kwargs)
        if phase is None:
            need(code==0,(label,'expected refusal',code))
        else:
            expected=q(op,*args).ljust(56,b'\0')+q(mask)
            need(code==1 and word(state)==phase and out[:64]==expected,
                 (label,code,word(state),struct.unpack_from('<8Q',out)))
        self.facts(phase=phase,request=op,arguments=args,pointer_mask=mask)
        return state

    def report(self):
        need(any(not row['denied'] for row in self.checks) and
             len({c['case'] for c in self.checks})==len(self.checks),'no successful trial or duplicate')
        return dict(path=self.path,object=self.pair['sha256'],elf=self.original,checks=self.checks)


def registry():
    import controls,bridges,packets,emitters,modules,filters,transitions
    cases={}
    for module in (controls,bridges,packets,emitters,modules,filters,transitions):
        data=module.tests()
        need(not cases.keys()&data.keys(),'duplicate protocol')
        cases.update(data)
    return cases


def main():
    global rs,machine,inventory
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('entries','ledger','compiler','root','tests','allocator','scratch','previous'):
        p.add_argument('--'+flag,type=lambda n:Path(n).resolve(strict=True),required=True)
    args=p.parse_args()
    need(sys.platform=='linux' and platform.machine()=='x86_64' and os.sysconf('SC_PAGESIZE')==4096,'Linux x86-64')
    for name,sha in PIN.items():
        need(digest((args.previous/name).read_bytes())==sha,'previous '+name)
    gaps={r['path'] for r in map(json.loads,(args.previous/'remaining.jsonl').read_bytes().splitlines())}
    tests=registry()
    sys.path.insert(0,str(args.previous))
    import replay_states as rs
    import machine_chain as machine
    with rs.setup(args) as inventory:
        machine.adapter()
        errors=[]
        for path,case in tests.items():
            need(path in gaps,'unknown fixture '+path)
            fixture=Driver(path)
            try:
                case(fixture)
                row=fixture.report()
            except Exception as err:
                row=dict(path=path,error=repr(err)[:480],done=len(fixture.checks))
                errors.append(path)
            print(json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)
        need(not errors,errors)


if __name__=='__main__':
    sys.modules['drive']=sys.modules[__name__]
    main()
