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
BASELINE='81a37200c192f1dfb7a7d06ddfa71aa7e64fdfb648cc5984a1f12cd05bec7e48'


def pinned(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError('identity '+path.name)
    return data


def registry():
    import bundle,workspace,release,arm,storage,terminals,wordframe
    tests={}
    for module in (bundle,workspace,release,arm,storage,terminals,wordframe):
        more=module.tests()
        if tests.keys()&more.keys():
            raise ValueError('duplicate tests')
        tests.update(more)
    return tests


def setup(protocol,driver):
    pinned(protocol/'protocols.py','cab22009a394367e784651e9688f83e7d17093167692de73da6f8b5f163381b8')
    sys.path.insert(0,str(protocol))
    import protocols
    return protocols.setup(driver),protocols.loan_observer


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for option in ('root','ledger','entries','allocator','previous','protocol','driver','tests','compiler','scratch'):
        parser.add_argument('--'+option,type=lambda p:Path(p).resolve(strict=True),required=True)
    args=parser.parse_args()
    d,loan_observer=setup(args.protocol,args.driver)
    d.need(sys.platform=='linux' and platform.machine()=='x86_64' and os.sysconf('SC_PAGESIZE')==4096,'Linux x86-64')
    prior=pinned(args.protocol/'remaining.jsonl',BASELINE)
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
