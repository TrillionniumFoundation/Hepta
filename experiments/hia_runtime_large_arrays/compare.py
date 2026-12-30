"""Compare pinned offline HIA modules, VM first, then direct x86-64."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from large import BASE, LEDGER, ABI, Driver, need, digest
from samples import IDS, OUT, exercise

PRIOR = '1d682bf2d75e4fba6e990e31c6eb7c223e907ef96f826e11375f2d7022a3797d'


def read(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path.name)
    return [json.loads(line) for line in data.splitlines()]


def fixed(ledger, prior):
    sources = read(ledger, LEDGER)
    gap = read(prior, PRIOR)
    paths = {r['index']: r['path'] for r in gap}
    need(len(sources) == 791 and len(paths) == len(gap) == 351, 'inventory')
    for i in IDS:
        r = sources[i]
        need(paths[i] == r['path'] and not r['elf'] and r['route'] == 'plain', i)
        need(all(other in paths for other, src in enumerate(sources)
                 if src['source'] == r['source']), ('source previously credited', i))
    return sources


def compare(driver):
    def check(i, label, raw, width, number, expected, role):
        n, out, state, record = driver.run(i, label, raw, bytes(OUT), bytes(width), role)
        need(n == number and out == expected.ljust(OUT, b'\0'), ('model', i, label, n, out[:128]))
        if role == 'reject':
            need(state == bytes(width), 'early return')
        record['payload'] = digest(expected)

    exercise(check)
    for i in IDS:
        row = dict(driver.objects[i].report(), assemblies=2)
        print(json.dumps(row, sort_keys=True, separators=(',', ':')), flush=True)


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
        compare(Driver(biz.base, sources, IDS))


if __name__ == '__main__':
    main()
