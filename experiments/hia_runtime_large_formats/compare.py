"""Compare pinned offline HIA modules, VM first, then direct x86-64."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from base64 import b64encode
import runpy
from types import SimpleNamespace
from zlib import compress
from samples import IDS, ALL, STATE, OUTPUT, exercise, need

DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
MODEL = '3f475096410223a6596de7cd5d15aa8877e9269e25df28e6117956087336a5b2'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
PRIOR = '57a8873d145e4a596187bd5584409571cfd9b42e39d1571140b5cc4db1a947f7'


def digest(data):
    return sha256(data).hexdigest()


def helpers(large, chain):
    modules = []
    for path, stamp in [(large/'large.py', DRIVER), (chain/'samples.py', MODEL)]:
        need(digest(path.read_bytes()) == stamp, path.name)
        modules.append(SimpleNamespace(**runpy.run_path(str(path))))
    return modules


def pages(data):
    empty = bytes(4096)
    chunks = {}
    for pos in range(0, len(data), 4096):
        page = data[pos:pos+4096]
        if page != empty:
            chunks[str(pos)] = b64encode(compress(page, 9)).decode()
    return chunks


def read(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path.name)
    return [json.loads(line) for line in data.splitlines()]


def fixed(ledger, prior):
    sources = read(ledger, LEDGER)
    gap = read(prior, PRIOR)
    paths = {r['index']: r['path'] for r in gap}
    need(len(sources) == 791 and len(paths) == len(gap) == 348, 'inventory')
    for i in IDS:
        r = sources[i]
        need(paths[i] == r['path'] and not r['elf'] and r['route'] == 'plain', i)
        need(all(other in paths for other, src in enumerate(sources)
                 if src['source'] == r['source']), ('source previously credited', i))
    return sources


def compare(driver, model):
    def check(i, label, raw, old, number, expected, role):
        before = bytes(STATE[i]) if old is None else old
        n, out, state, record = driver.run(i, label, raw, bytes(OUTPUT[i]), before, role)
        need(n == number and out == expected.ljust(OUTPUT[i], b'\0'),
             ('projection', i, label, n, out[:230], expected[:230]))
        record.update(payload=digest(expected), pages=pages(state))
        return bytes(out[:len(expected)]), state

    exercise(check, model)
    for i in ALL:
        row = dict(driver.objects[i].report(), assemblies=2)
        print(json.dumps(row, sort_keys=True, separators=(',', ':')), flush=True)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base', 'prior', 'large', 'chain'):
        cli.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    driver, model = helpers(args.large, args.chain)
    sources = fixed(args.ledger, args.prior)
    need(digest((args.base/'business.py').read_bytes()) == driver.BASE, 'adapter')
    sys.path.insert(0, str(args.base))
    import business as biz

    with biz.setup(args):
        compare(driver.Driver(biz.base, sources, ALL), model)


if __name__ == '__main__':
    main()
