"""Compare pinned offline HIA modules, VM first, then direct x86-64."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stages import ABI, IDS, OUT, PRIMARY, WORK, exercise, need
from struct import unpack

BASE = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
PRIOR = '574eea192d82c9e2f17a8ca60ea8453234485c0a9cf0aaaeacb1a04840b6a69d'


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
    need(len(sources) == 791 and len(paths) == len(gap) == 507, 'inventory')
    for i in PRIMARY:
        r = sources[i]
        need(paths[i] == r['path'] and not r['elf'] and r['route'] == 'plain', i)
        need(all(other in paths for other, src in enumerate(sources)
                 if src['source'] == r['source']), ('source previously credited', i))
    return sources


class Driver:
    def __init__(self, adapter, ledger):
        self.adapter = adapter
        self.objects = {}
        for i in IDS:
            a, b = (adapter.prepare(i, {'abi': ABI}) for _ in range(2))
            need(a.body == b.body and a.image == ledger[i]['output']
                 and a.program.canonical_bytes == b.program.canonical_bytes, ('build', i))
            self.objects[i] = a

    def __call__(self, i, label, raw, payload, role='positive', status=None, before=None, tail=None):
        key = i, label
        if before is not None:
            need(i in (660, 670) and len(before) == WORK[i], key)
            n, out, work, c = self.adapter.prior_state(
                self.objects[i], label, raw, bytes(OUT), before)
            need(work[-512:] == tail, ('clock state', key, n))
            # Retain sparse non-zero words so the offline audit can re-create
            # the exact scratch bytes delivered to the next invocation.
            values = unpack('<'+'Q'*((WORK[i]-512)//8), work[:-512])
            c['words'] = [[j, x] for j, x in enumerate(values) if x]
        else:
            n, out, work, c = self.adapter.pair(self.objects[i], label, raw, OUT, WORK[i])
            if i in (272, 666) and role == 'positive':
                need(work == payload.ljust(WORK[i], b'\0'), key)
        need(n == (len(payload) if status is None else status)
             and out == payload.ljust(OUT, b'\0'), ('oracle', key, n, bytes(out[:64])))
        c.update(role=role, denied=role == 'reject', packet=digest(raw), payload=digest(payload))
        return bytes(out[:len(payload)]), bytes(work)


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
    import business as biz

    with biz.setup(args):
        driver = Driver(biz.base, sources)
        exercise(driver)
        for i in IDS:
            row = dict(driver.objects[i].report(), assemblies=2)
            print(json.dumps(row, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
