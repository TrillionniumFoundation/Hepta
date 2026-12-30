"""Fixed in-memory Runtime examples under the earlier restricted execution profile."""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
SUPPORT='546f100e63946d35bf17d80606dd5736b78817298e5b6692dabf9145f554e69d'
BASE='ee9c314382358de9b4dab3d5bd7412b4e9823e896ff80df9f109151c179a06b0'
MIB=1<<20


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def parse():
    cli=ArgumentParser(description=__doc__)
    for k in ('root','runtime','ledger','compiler','dispatch','scratch','first','second'):
        cli.add_argument('--'+k,type=lambda x:Path(x).resolve(strict=True),required=True)
    cli.add_argument('--part',type=int,default=0)
    cli.add_argument('--of',type=int,default=1)
    return cli.parse_args()


@contextmanager
def setup(args):
    global base,e,q,word,rows,allowed,tests,domains
    need(sha256((args.second/'batch.py').read_bytes()).hexdigest()==SUPPORT,'control support')
    sys.path.insert(0,str(args.second))
    import batch
    base=batch
    with batch.setup(args) as rows:
        e=batch.e
        q=e.q
        word=e.word
        prior=e.pin(args.second/'remaining.jsonl',BASE)
        allowed={r['index'] for r in map(json.loads,prior.splitlines())}
        tests={}
        domains={}
        yield


def trial(i,domain):
    need(i in allowed and i in rows,'scope')
    if i not in tests:
        tests[i]=base.prepare(i,rows[i])
        domains[i]=domain
    need(domains[i]==domain,'domain')
    return tests[i]


def call(i,domain,label,data,o=65536,w=65536,*,deny=False):
    t=trial(i,domain)
    n,a,b,c=base.pair(t,label,data,o,w)
    c['denied']=deny
    return n,a,b,c


def report(t):
    rec=t.report()
    rec.update(category=domains[t.idx])
    if hasattr(t,'linked'):
        rec.update(format='elf-object',linked=t.linked)
    if hasattr(t,'blocked'):
        rec.update(baseline=t.blocked)
    return rec


def run(groups):
    args=parse()
    with setup(args):
        failed=[]
        for k,fn in enumerate(groups):
            if k%args.of!=args.part:
                continue
            try:
                fn()
                for i,t in sorted(tests.items()):
                    print(json.dumps(report(t),sort_keys=True,separators=(',',':')),flush=True)
            except Exception as err:
                import traceback
                traceback.print_exc()
                failed.append(fn.__name__)
            finally:
                tests.clear()
                domains.clear()
        need(not failed,failed)


if __name__=='__main__':
    sys.modules['business']=sys.modules[__name__]
    import maps,records,larger,small
    run([maps.exercise,records.images,records.events,records.errors,records.binary,records.audit,
         records.spans,records.image_template,larger.links,larger.diagnostic,larger.responses,
         larger.configuration,small.numbers,small.formatted,small.tagged,
         larger.config_input,small.state_records])
