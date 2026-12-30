"""Compare pinned offline HIA modules, VM first, then direct x86-64."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import runpy
from types import SimpleNamespace
from samples import IDS, exercise, need

PORTABLE = 'af32067c5cc443b0c93b7d73b4a8fdfaac18d0f6fc6cdabfe65938817e146f56'
DRIVER = '5c44e25911406dd72fb7d6f7daa7a8476999c830e6dcb095415f9118bd4bf783'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
PRIOR = '7ab4b600e1b5f581172c8b3b57a78158cd0c6152f18b783f8caf0b942bc678a3'


def digest(data):
    return sha256(data).hexdigest()


def adapter():
    path = HERE/'bounded.py'
    need(digest(path.read_bytes()) == DRIVER, path.name)
    return SimpleNamespace(**runpy.run_path(str(path)))


def read(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path.name)
    return [json.loads(line) for line in data.splitlines()]


def fixed(ledger, prior):
    sources = read(ledger, LEDGER)
    gap = read(prior, PRIOR)
    paths = {r['index']: r['path'] for r in gap}
    need(len(sources) == 791 and len(paths) == len(gap) == 343, 'inventory')
    for i in IDS:
        r = sources[i]
        need(paths[i] == r['path'] and not r['elf'] and r['route'] == 'plain', i)
        need(all(other in paths for other, src in enumerate(sources)
                 if src['source'] == r['source']), ('source previously credited', i))
    return sources


def compare(driver, portable):
    cross = {(row['index'], row['label']): row for row in portable}
    need(len(cross) == len(portable) == 63, 'portable keys')

    def check(i, label, packet, output, state, role, budget=3_000_000):
        n, out, work, row = driver.run(i, label, packet, output, state, role, budget)
        key = i, label
        expected = cross.pop(key)
        need(expected['size'] == [len(packet), len(output), len(state)], ('portable size', key))
        need(expected['start'] == digest(output) and expected['init'] == digest(state),
             ('portable initial state', key))
        for field in ('packet', 'role', 'result', 'budget', 'output', 'state'):
            need(row[field] == expected[field], ('portable comparison', key, field))
        row.update(portable_steps=expected['steps'], start=digest(output), init=digest(state))
        return n, out, work

    exercise(check)
    need(not cross, 'unused portable keys')
    for i in IDS:
        row = dict(driver.objects[i].report(), assemblies=2)
        print(json.dumps(row, sort_keys=True, separators=(',', ':')), flush=True)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base', 'prior', 'portable'):
        cli.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    driver = adapter()
    sources = fixed(args.ledger, args.prior)
    need(digest((args.base/'business.py').read_bytes()) == driver.BASE, 'adapter')
    sys.path.insert(0, str(args.base))
    import business as biz

    with biz.setup(args):
        compare(driver.Driver(biz.base, sources, IDS), read(args.portable, PORTABLE))


if __name__ == '__main__':
    main()
