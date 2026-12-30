"""Compare pinned offline HIA modules, VM first, then direct x86-64."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from base64 import b64encode
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from samples import ABI, ALL, HEAPS, IDS, OUT, WORK, exercise, need

BASE = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
PRIOR = '11475e96b5fb716031cd65f00e278d962b3c94022b129f5750e65dfdc2eb50fb'


def digest(data):
    return sha256(data).hexdigest()


def read(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path.name)
    return [json.loads(line) for line in data.splitlines()]


def fixed(ledger, prior):
    sources = read(ledger, LEDGER)
    gap = read(prior, PRIOR)
    paths = {r['index']: r['path'] for r in gap}
    need(len(sources) == 791 and len(paths) == len(gap) == 399, 'inventory')
    for i in IDS:
        r = sources[i]
        need(paths[i] == r['path'] and not r['elf'] and r['route'] == 'plain', i)
        need(all(other in paths for other, src in enumerate(sources)
                 if src['source'] == r['source']), ('source previously credited', i))
    return sources


MAPS = '9c7c85767159d4601b1f5e3c95eb46d295bfc4951dc4106b605c401cec065925'


class Driver:
    def __init__(self, adapter, maps, ledger):
        self.adapter = adapter
        self.maps = maps
        self.objects = {}
        for i in ALL:
            a, b = (adapter.prepare(i, {'abi': ABI}) for _ in range(2))
            need(a.body == b.body and a.image == b.image == ledger[i]['output']
                 and a.program.canonical_bytes == b.program.canonical_bytes, ('build', i))
            if i in HEAPS:
                need(a.linked == b.linked, ('linked', i))
            self.objects[i] = a

    def __call__(self, i, label, raw, number, role):
        t = self.objects[i]
        if i in HEAPS and not t.checks:
            self.maps.bound(t, raw, HEAPS[i])
        n, out, _, c = self.adapter.pair(t, label, raw, OUT, WORK[i])
        need(n == number, ('result', i, label, n, number))
        c.update(role=role, denied=role == 'reject', packet=digest(raw),
                 frame=b64encode(bytes(out).rstrip(b'\0')).decode('ascii'))
        if i in HEAPS:
            c.update(heap_limit=HEAPS[i], vm_resources=t.facts)
        return bytes(out)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base', 'prior'):
        cli.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    sources = fixed(args.ledger, args.prior)
    need(digest((args.base/'business.py').read_bytes()) == BASE, 'adapter')
    sys.path.insert(0, str(args.base))
    need(digest((args.base/'maps.py').read_bytes()) == MAPS, 'map harness')
    import business as biz
    import maps

    with biz.setup(args):
        driver = Driver(biz.base, maps, sources)
        exercise(driver)
        for i in ALL:
            row = dict(driver.objects[i].report(), assemblies=2)
            t = driver.objects[i]
            if i in HEAPS:
                row.update(format='elf-object', linked=t.linked)
                if i in (238, 242):
                    row.update(baseline=t.blocked)
            print(json.dumps(row, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
