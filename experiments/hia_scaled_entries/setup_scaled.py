"""Read fixed sources and bootstrap the existing verified adapters in a private temporary directory."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import platform
import resource
import sys

PINS={'remaining.jsonl':'ad447448bd56d672fd119dd364b2bd81c83fdc6e41f73c124994b92f2aed7c0e',
      'budgets.json':'2bc1c2604cc474894e6498f9a4a0302760bf4c9d958ae62c9b5918124b334cdd',
      'boundaries.jsonl':'d70c97cd4cb8c2e6ab66fe15f21c28107552dd230d1140642d72180c023105f2',
      'drive.py':'653439c9fcada891b5339dd2f277bcfcc8f5567ddcb68f8436255c4b14d1a30d'}


def pinned(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError('identity '+path.name)
    return data


def previous(base):
    bounds={r['path']:r for r in map(json.loads,pinned(base/'boundaries.jsonl',PINS['boundaries.jsonl']).splitlines())}
    rows={r['path']:r for r in map(json.loads,pinned(base/'remaining.jsonl',PINS['remaining.jsonl']).splitlines())}
    if len(rows)!=29 or rows.keys()!=bounds.keys() or any(r['source']!=rows[p]['source'] for p,r in bounds.items()):
        raise ValueError('previous ledger')
    return bounds,json.loads(pinned(base/'budgets.json',PINS['budgets.json']))


@contextmanager
def stage():
    parser=argparse.ArgumentParser(description=__doc__)
    for option in ('root','ledger','entries','allocator','previous','coverage','driver','tests','compiler','scratch'):
        parser.add_argument('--'+option,type=lambda p:Path(p).resolve(strict=True),required=True)
    args=parser.parse_args()
    if sys.platform!='linux' or platform.machine()!='x86_64' or os.sysconf('SC_PAGESIZE')!=4096:
        raise ValueError('Linux x86-64, 4 KiB pages required')
    for key,target in [(resource.RLIMIT_CORE,0),(resource.RLIMIT_CPU,1200),(resource.RLIMIT_AS,2048<<20)]:
        cur,hard=resource.getrlimit(key)
        n=min(x for x in (target,cur,hard) if x>=0)
        resource.setrlimit(key,(n,n))
    gaps,history=previous(args.coverage)
    pinned(args.driver/'drive.py',PINS['drive.py'])
    sys.path.insert(0,str(args.driver))
    import drive as d
    for name,sha in d.PIN.items():
        pinned(args.previous/name,sha)
    sys.path.insert(0,str(args.previous))
    import replay_states
    import machine_chain
    d.rs=replay_states
    d.machine=machine_chain
    with d.rs.setup(args) as d.inventory:
        d.machine.adapter()
        for path,record in gaps.items():
            d.need(d.digest(d.source(path))==record['source'],'source '+path)
        yield d,gaps,history
