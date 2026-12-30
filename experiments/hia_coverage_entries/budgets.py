"""Supplemental diagnostics, excluded from paired execution counts."""
from pathlib import Path
import sys
import argparse
import platform
import os
import json

sys.path.insert(0,str(Path(__file__).resolve().parent))
from coverage import setup,pinned,BASELINE


def check(d):
    from drive import BOOT,MIB,Driver,digest,component,source,record,q,need
    from wordframe import COMPILER,S,fixed_production
    programs=['core_workspace_json','core_admission','core_json_frontend','selfhost']
    chunks=[component(BOOT+n+'.hepta') for n in programs]
    payload=b''.join(map(record,chunks))
    lengths=list(map(len,chunks))
    expected=b'HIAWCP02'+q(*lengths,1)+b''.join(chunks)
    need(lengths==[358526,516444,225392,628108] and len(expected)==1728518,'workspace frame')
    builder=BOOT+'workspace_build.hepta'
    rejected=[]
    for path,data,out,work in ((COMPILER,source(S+'rowid.hepta'),MIB,MIB),(builder,payload,2*MIB,MIB)):
        image=Driver(path)
        image.loan_events=[]
        try:
            d.machine.vm(image,data,bytes(out),bytes(work))
        except Exception as exc:
            if 'E_HIA_BUDGET_STEPS' not in str(exc):
                raise
            rejected.append(dict(path=path,packet=digest(data),input_bytes=len(data),capacity=[out,work],
                                 error='E_HIA_BUDGET_STEPS',budget=3_000_000))
        else:
            raise ValueError('VM now finishes within the original budget. Repeat the paired trial.')
    # The fixed workspace builder is already in the admitted set. Check its complete
    # native image against independent framing, without assigning paired coverage.
    raw,n,meta=fixed_production(builder,'36e16cf8b5a8242eb0a294c15e0c534b9e8fb5fbd01dffe0749f3ea6ec603770',
                                payload,2*MIB,MIB)
    need(n==len(expected) and raw==expected.ljust(2*MIB,b'\0') and meta['work']==digest(bytes(MIB)),
         ('native workspace frame',n))
    return dict(vm_refusals=rejected,counted_as_paired=False,
                workspace_build=dict(components=dict(zip(programs,map(digest,chunks),strict=True)),size=n,
                                     frame=digest(raw[:n]),**meta))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for option in ('root','ledger','entries','allocator','previous','protocol','driver','tests','compiler','scratch'):
        parser.add_argument('--'+option,type=lambda p:Path(p).resolve(strict=True),required=True)
    args=parser.parse_args()
    d,loan_observer=setup(args.protocol,args.driver)
    d.need(sys.platform=='linux' and platform.machine()=='x86_64' and os.sysconf('SC_PAGESIZE')==4096,'Linux x86-64')
    prior=pinned(args.protocol/'remaining.jsonl',BASELINE)
    gaps={r['path'] for r in map(json.loads,prior.splitlines())}
    d.need(len(gaps)==76,'baseline')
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
        print(json.dumps(check(d),sort_keys=True,indent=2))


if __name__=='__main__':
    main()
