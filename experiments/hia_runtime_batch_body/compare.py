"""Compare pinned offline HIA modules, VM first, then direct x86-64."""
from base64 import b64encode
from zlib import compress
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from samples import ABI, ALL, IDS, STREAM, OUT, WORK, exercise, need, load_model

BASE = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
PRIOR = '851266e48c4c0eb5f0b634cec5511b671d6b740b6c0c19e9cd99d21260aea132'


def digest(data):
    return sha256(data).hexdigest()


def read(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path.name)
    return [json.loads(line) for line in data.splitlines()]


def fixed(ledger, prior, model, text):
    sources = read(ledger, LEDGER)
    gap = read(prior, PRIOR)
    paths = {r['index']: r['path'] for r in gap}
    need(len(sources) == 791 and len(paths) == len(gap) == 363, 'inventory')
    for i in IDS:
        r = sources[i]
        need(paths[i] == r['path'] and not r['elf'] and r['route'] == 'plain', i)
        need(all(other in paths for other, src in enumerate(sources)
                 if src['source'] == r['source']), ('source previously credited', i))
    load_model(model, text, prior)
    return sources


class Driver:
    def __init__(self, adapter, ledger):
        self.adapter = adapter
        self.objects = {}
        self.state = {}
        for i in ALL:
            a, b = (adapter.prepare(i, {'abi': ABI}) for _ in range(2))
            need(a.body == b.body and a.image == ledger[i]['output']
                 and a.program.canonical_bytes == b.program.canonical_bytes, ('build', i))
            self.objects[i] = a

    def __call__(self, i, label, raw, number, payload, role='positive', stream=None, start=False, prior=None):
        need((prior is not None) == (i in (259, 260, 266, 269, 402)), i)
        need((i in STREAM) == (stream is not None), i)
        if stream is not None:
            key = (i, stream)
            need(start == (key not in self.state), ('continuation', label))
            old = bytes(WORK[i]) if start else self.state[key]
            if prior is not None:
                need(len(prior) == WORK[i], label)
                old = prior
            n, out, w, c = self.adapter.prior_state(self.objects[i], label, raw, bytes(OUT), old)
            self.state[key] = bytes(w)
            c.update(stream=stream, start=start)
        else:
            n, out, _, c = self.adapter.pair(self.objects[i], label, raw, OUT, WORK[i])
        need(n == number and out == payload.ljust(OUT, b'\0'),
             ('oracle', i, label, n, bytes(out[:128]), payload[:128]))
        c.update(role=role, denied=role == 'reject', packet=digest(raw), payload=digest(payload))
        if prior is not None:
            c['workspace'] = b64encode(compress(bytes(w).rstrip(b'\0'), 9)).decode('ascii')
            return bytes(out[:len(payload)]), bytes(w)
        return bytes(out[:len(payload)])


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base', 'prior', 'model', 'text'):
        cli.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    sources = fixed(args.ledger, args.prior, args.model, args.text)
    need(digest((args.base/'business.py').read_bytes()) == BASE, 'adapter')
    sys.path.insert(0, str(args.base))
    import business as biz

    with biz.setup(args):
        driver = Driver(biz.base, sources)
        exercise(driver)
        for i in ALL:
            row = dict(driver.objects[i].report(), assemblies=2)
            print(json.dumps(row, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
