"""Replay the next bounded protocol fixtures. Do not load any test output."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import platform
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
DRIVER='653439c9fcada891b5339dd2f277bcfcc8f5567ddcb68f8436255c4b14d1a30d'
BASELINE='00acdffce40f41d51dfa4997964c1c1cc22960a83b0b293df0c61162090d336c'


def pinned(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError('identity '+path.name)
    return data


def registry():
    import link_chain,wrappers,sql_cases,tree,audit
    tests={}
    for module in (link_chain,wrappers,sql_cases,tree,audit):
        more=module.tests()
        if tests.keys()&more.keys():
            raise ValueError('duplicate tests')
        tests.update(more)
    return tests


def setup(driver):
    pinned(driver/'drive.py',DRIVER)
    sys.path.insert(0,str(driver))
    import drive
    return drive


def loan_observer(d):
    # The preceding suite had no scoped reborrows. Store's word operations
    # borrow existing views and end the local loan before returning.
    from copy import copy
    from struct import pack
    from hepta.hia_program_runtime import _Owner,_View

    def vm(image,packet,out,work):
        machine=copy(d.rs.decoded(image))
        machine.owners={}
        machine.chains={}
        s=_Owner(-1,bytearray(packet))
        o=_Owner(-2,bytearray(out))
        w=_Owner(-3,bytearray(work))
        result,=machine.invoke(next(iter(machine.functions.values())),[_View(s,False),_View(o,True),_View(w,True)])
        facts=machine.resources()
        loans=facts.pop('loans_started')
        ended=facts.pop('loans_ended')
        d.need(s.data==packet and loans==ended and not any(facts.values()),'resources or readonly packet')
        if loans:
            d.need(hasattr(image,'loan_events'),'untracked helper loan')
            image.loan_events.append([len(image.checks),loans,ended])
        return bytes(o.data)+bytes(w.data)+pack('<I',result),machine.steps
    return vm


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for option in ('root','ledger','entries','allocator','previous','driver','tests','compiler','scratch'):
        parser.add_argument('--'+option,type=lambda p:Path(p).resolve(strict=True),required=True)
    args=parser.parse_args()
    d=setup(args.driver)
    d.need(sys.platform=='linux' and platform.machine()=='x86_64' and os.sysconf('SC_PAGESIZE')==4096,'Linux x86-64')
    prior=pinned(args.driver/'remaining.jsonl',BASELINE)
    gaps={r['path'] for r in map(json.loads,prior.splitlines())}
    tests=registry()
    for name,sha in d.PIN.items():
        pinned(args.previous/name,sha)
    sys.path.insert(0,str(args.previous))
    import replay_states
    import machine_chain
    d.rs=replay_states
    d.machine=machine_chain
    with d.rs.setup(args) as d.inventory:
        from types import SimpleNamespace
        d.machine.adapter()
        d.machine=SimpleNamespace(Paired=machine_chain.Paired,vm=loan_observer(d))
        errors=[]
        for path,test in tests.items():
            d.need(path in gaps,path)
            driver=d.Driver(path)
            driver.helpers=[]
            driver.loan_events=[]
            try:
                replacement=test(driver)
                if replacement is not None:
                    d.need(isinstance(replacement,d.Driver) and replacement.path==path,'handoff identity')
                    driver=replacement
                row=driver.report()
                row['helpers']=driver.helpers
                row['balanced_loans']=driver.loan_events
            except Exception as exc:
                row=dict(path=path,error=repr(exc)[:360],done=len(driver.checks))
                errors.append(path)
            print(json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)
        d.need(not errors,errors)


if __name__=='__main__':
    main()
