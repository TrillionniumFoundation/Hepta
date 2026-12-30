"""Compare pinned offline HIA modules, VM first, then direct x86-64."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from contract import ABI, IDS, OUT, PRIMARY, WORK, digest, exercise, load_reference, need

BASE = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
PRIOR = '19d186387d312e3e876b8f9ec75200b7c1c6334d70a9655b4950288d9846bd97'


def read(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path.name)
    return [json.loads(line) for line in data.splitlines()]


def fixed(ledger, prior):
    sources = read(ledger, LEDGER)
    gap = read(prior, PRIOR)
    paths = {r['index']: r['path'] for r in gap}
    need(len(sources) == 791 and len(paths) == len(gap) == 498, 'inventory')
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

    def __call__(self, i, label, raw, payload, role, status=None, before=None):
        key = i, label
        if before is not None:
            need(i in (659, 669) and len(before) == WORK[i], key)
            n, out, work, c = self.adapter.prior_state(
                self.objects[i], label, raw, bytes(OUT), before)
        else:
            n, out, work, c = self.adapter.pair(self.objects[i], label, raw, OUT, WORK[i])
        need(n == (len(payload) if status is None else status)
             and out == payload.ljust(OUT, b'\0'), ('oracle', key, n, bytes(out[:64])))
        c.update(role=role, denied=role == 'reject', packet=digest(raw), payload=digest(payload))
        return bytes(out[:len(payload)]), bytes(work)

    def turn(self, i, seq, cursor, size):
        c = self.objects[i].checks[-1]
        need(c['role'] == 'handoff', 'stage')
        c.update(write=[seq, cursor, size])


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base', 'prior', 'vectors'):
        cli.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    reference = load_reference(args.vectors)
    sources = fixed(args.ledger, args.prior)
    need(digest((args.base/'business.py').read_bytes()) == BASE, 'adapter')
    sys.path.insert(0, str(args.base))
    import business as biz

    with biz.setup(args):
        driver = Driver(biz.base, sources)
        exercise(driver, reference)
        for i in IDS:
            row = dict(driver.objects[i].report(), assemblies=2)
            print(json.dumps(row, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
