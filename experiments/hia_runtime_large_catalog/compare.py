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
from samples import IDS, ALL, exercise, need

DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
PRIOR = 'e2c7cf348fd3253f01f09e8fa91d9a38ed9f92e38136489dea91f5a803bca66e'


def digest(data):
    return sha256(data).hexdigest()


def adapter(large):
    path = large/'large.py'
    need(digest(path.read_bytes()) == DRIVER, path.name)
    return SimpleNamespace(**runpy.run_path(str(path)))


class Pool:
    """Each nonzero page is stored once and reused across modules and cases."""
    def __init__(self):
        self.items = []
        self.seen = {}

    def capture(self, data):
        empty = bytes(4096)
        ranges = []
        for pos in range(0, len(data), 4096):
            block = data[pos:pos+4096]
            if block == empty:
                continue
            page = bytes(block).ljust(4096, b'\0')
            if page == empty:
                continue
            if page not in self.seen:
                self.seen[page] = len(self.items)
                self.items.append(b64encode(compress(page, 9)).decode())
            ranges.append([pos//4096, self.seen[page]])
        return ranges


def read(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path.name)
    return [json.loads(line) for line in data.splitlines()]


def fixed(ledger, prior):
    sources = read(ledger, LEDGER)
    gap = read(prior, PRIOR)
    paths = {r['index']: r['path'] for r in gap}
    need(len(sources) == 791 and len(paths) == len(gap) == 344, 'inventory')
    for i in IDS:
        r = sources[i]
        need(paths[i] == r['path'] and not r['elf'] and r['route'] == 'plain', i)
        need(all(other in paths for other, src in enumerate(sources)
                 if src['source'] == r['source']), ('source previously credited', i))
    return sources


def compare(driver):
    pool = Pool()

    def check(i, label, packet, output, state, role, budget=3_000_000):
        n, out, work, row = driver.run(i, label, packet, output, state, role, budget)
        row.update(return_pages=pool.capture(out), work_pages=pool.capture(work))
        return n, out, work

    exercise(check)
    for i in ALL:
        row = dict(driver.objects[i].report(), assemblies=2)
        if i == ALL[0]:
            row['blocks'] = pool.items
        print(json.dumps(row, sort_keys=True, separators=(',', ':')), flush=True)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base', 'prior', 'large'):
        cli.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    driver = adapter(args.large)
    sources = fixed(args.ledger, args.prior)
    need(digest((args.base/'business.py').read_bytes()) == driver.BASE, 'adapter')
    sys.path.insert(0, str(args.base))
    import business as biz

    with biz.setup(args):
        compare(driver.Driver(biz.base, sources, ALL))


if __name__ == '__main__':
    main()
