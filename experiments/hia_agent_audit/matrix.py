"""Classify the complete fixed tree by actual native request and artifact.
The two fixed builders are executed. None of their products are executed.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import sys

ROOT = Path.cwd()
HEAD = "47b4604ace857f726c42e679b1e7b8ff871d4439"
NEW = "ffbeca85815b1f1305ca5931e929b90826762a7ad789f96ad112408264104955"
COMPOSITE = "0580cbe2f872fe3bde0ad660356b4e96ae4bbfe4b523cfc9871dbfc7035307e7"
PINS = {
    'delta.json': '935be282e7c148a654a881f79fd835a981ce15e94bdf145349aa312fa4d9ceae',
    'legacy/execution.json': 'ba9eaed512019cb4a2ba90518ba9331ccb2b182f6cfbbd7f9a5198b1dcd3ac47',
    'exports/execution.json': '4dfcc66e58f9d7cd921ab0b66dcc4a71baea668477aead1189ea76fd518a6123',
    'borrowed/plans.json': '8811dd3a3569bb7671799ae5da1333d37b93fd71f13a71148fd08ac074a7a25d',
    'borrowed/coverage.json': '61e7636ba457274c36dbe24dfe2fdeb265437469c1886622e6ef9bd66388d5d0',
    'residual/audit.json': 'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
    'shared/controls.json': 'a715817b944284c4baa4e502d69ba42a31c8d8231adfdfa6fd29568111dd9006',
    'legacy/corpus.py': 'a0b9e476c3559c764e2ce95bbfea79ff45a41d192179972b08f3763f79fadfbc',
    'shared/controls.py': '94b160fb2e18498ba65b786b7495a10793cb5deb95207122e1ecfe9d52dc7144',
    'shared/regress.py': 'ad90a39d74cc906dc3e74cb806f9fde7bd1bb3b8325653750c7fc281dea03814',
}


def digest(raw):
    return sha256(raw).hexdigest()


def record(items):
    return digest(json.dumps(items, separators=(',', ':')).encode())


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, expected):
    raw = path.read_bytes()
    need(digest(raw) == expected, 'input digest ' + path.name)
    return raw


def invoke(tool, raw):
    result = subprocess.run([tool], input=raw, env={'PATH': ''}, capture_output=True, timeout=180)
    need(result.returncode in (0, 2, 3) and not result.stderr and
         bool(result.stdout) == (result.returncode == 0), 'command protocol ' + digest(raw))
    return result.returncode, digest(result.stdout)


def inventory(head=HEAD, count=576):
    def git(*args):
        return subprocess.check_output(['git', *args], env=dict(os.environ, GIT_OPTIONAL_LOCKS='0')).decode()
    need(git('rev-parse', 'HEAD').strip() == head and not git('status', '--porcelain'), 'snapshot')
    names = git('ls-files', '-z', '--', '*.hepta').split('\0')[:-1]
    need(len(names) == len(set(names)) == count, 'snapshot inventory')
    return names



def run(new, composite):
    prior = ROOT/'examples/hia_selfhost_capacity'
    def load(name):
        return json.loads(pinned(prior/name, PINS[name]))

    names = inventory()
    for path, value in PINS.items():
        pinned(prior/path, value)
    source = ROOT/'experiments/hia_wide_direct/native.list'
    manifest = pinned(source, 'f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0')
    tags = {'examples/hia_bootstrap/'+line.split()[0]+'.hepta': line.split()[2:]
            for line in manifest.decode().splitlines() if line.split()[1] == 'HBR1'}
    plans = load('residual/audit.json')
    by_name = {item['name']: item['products'] for item in plans['rows']}
    exported = {item['name']: item for item in load('exports/execution.json')['rows']}
    exported.update({item['name']: item for item in load('legacy/execution.json')['rows']
                     if item['explicit_selection']})
    requests = {row['stem']: row for row in load('borrowed/plans.json')}

    pinned(new,NEW)
    pinned(composite,COMPOSITE)
    def read(rel):
        return {name:rest for name,*rest in (s.split() for s in (prior/rel).read_text().splitlines())}
    hist = read('historical/plans.list')
    multi = read('multi/plans.list')
    need((len(tags),len(hist),len(multi)) == (3,9,5),'profiles')

    def check(name):
        raw = (ROOT/name).read_bytes()
        src = digest(raw)
        kind = 'json' if raw.lstrip().startswith(b'{') else raw.lstrip().split()[0].decode()
        products = []
        status,image = invoke(new,raw)
        def build(prefix,expected,tool=new):
            code,actual = invoke(tool,prefix.encode()+raw)
            need(code == 0 and actual == expected,name+' selected output '+str(code)+' '+actual)
            products.append([prefix,actual])
        if name in hist:
            ref,prefix,_,expected = hist[name]
            need(src==ref and status!=0,'historical source')
            route = 'upgrade-v6'
            build('upgrade-v6\n'+('' if prefix=='-' else prefix+'\n'),expected)
        elif name in multi:
            need(multi[name][0]==src and status!=0,'composite source')
            route = 'composite'
            build('',multi[name][-1],composite)
        elif name in tags:
            need(src==tags[name][0] and status==2,'HBR1 source')
            route = 'HBR1'
            build('F',tags[name][1])
            build('O',tags[name][2])
        elif name in exported:
            route = 'exports'
            plan, = by_name[name]
            build('exports('+','.join(plan['exports'])+')\n',exported[name]['sha256'])
        elif not status:
            route = 'plain'
            products.append(['',image])
        elif name in by_name and all(plan['stem'] in requests for plan in by_name[name]):
            route = 'borrowed'
            for plan in by_name[name]:
                request = requests[plan['stem']]
                build(request['mode']+'('+request['entry']+')\n',request['sha256'])
        else:
            route = 'refused'
        return [name,src,kind,status,route,products]

    with ThreadPoolExecutor(max_workers=2) as workers:
        rows = list(workers.map(check,names))
    need(inventory()==names,'inventory changed')
    return dict(schema='hepta.audit.native-source-matrix.v1',revision=HEAD,versions=NEW,
                composite=COMPOSITE,profiles=Counter(row[4] for row in rows),
                plain_status=Counter(row[3] for row in rows),products=sum(len(row[5]) for row in rows),
                emitted_files=sum(bool(row[5]) for row in rows),outputs_executed=False,
                product_is_semantic_proof=False,columns=['path','source_sha256','syntax','raw_status',
                'route','prefix_and_output_sha256'],records_sha256=record(rows),records=rows)


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('Usage: python3 -IB matrix.py VERSIONS COMPOSITE')
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),
                     sort_keys=True,separators=(',',':')))
