"""Compare selected pure text entries with independent fixtures, VM and x64."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cases

BASE = '37a13cf9e51128cd68b656d028e9176f8b9a69b88e7b0cb0f533a7a0ffa7ea83'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
SUPPORT = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
OUT, WORK, BUDGET = 4096, 65536, 3_000_000


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(blob):
    return sha256(blob).hexdigest()


def pinned(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path.name)
    return data


def catalog(prior, ledger):
    remaining = {r['index']: r for r in map(json.loads, pinned(prior, BASE).splitlines())}
    inventory = list(map(json.loads, pinned(ledger, LEDGER).splitlines()))
    need(len(remaining) == 541 and len(inventory) == 791, 'inventory')
    groups = {}
    for group in (cases.edit, cases.lines, cases.diagnostic, cases.matches, cases.extract,
                  cases.diffs, cases.render, cases.batch_json):
        for x in group():
            i = x.index
            need(i in remaining and remaining[i]['group'] == 'control-only'
                 and remaining[i]['path'] == inventory[i]['path'], i)
            need(x.data and x.expected and (x.denied or isinstance(x.expected, bytes)), x.label)
            key, fixtures = groups.setdefault(i, (group.__name__, {}))
            need(key == group.__name__ and x.label not in fixtures, x.label)
            fixtures[x.label] = x

    for i, (_, fixtures) in groups.items():
        pos = {digest(x.data) for x in fixtures.values() if not x.denied}
        need(len(pos) >= 2 and any(x.denied for x in fixtures.values()), i)
    return remaining, inventory, groups


def oracle(x):
    if type(x.expected) is int:
        need(x.denied and x.expected == cases.BAD, 'expected refusal')
        return x.expected, b''
    return x.returned or len(x.expected), x.expected


def handoff(x):
    if x.denied:
        return None
    if x.index in (329, 775) and x.label == 'from-extract':
        return (345, 'to-editor')
    if x.index == 347:
        return (345, x.label)
    if x.index == 600:
        return (599, x.label)
    return None


def execute(args):
    _, _, groups = catalog(args.base/'remaining.jsonl', args.ledger)
    pinned(args.base/'business.py', SUPPORT)
    sys.path.insert(0, str(args.base))
    import business as biz

    records = []
    observed = {}
    with biz.setup(args):
        for i in sorted(groups, key=lambda j: (j != 345, j)):
            category, fixtures = groups[i]
            t = biz.trial(i, category)
            for x in fixtures.values():
                expected, prefix = oracle(x)
                key, data = handoff(x), x.data
                if key:
                    payload = observed[key]
                    data = x.data[:-len(payload)] + payload
                    need(payload and data == x.data, (i, x.label, 'upstream payload'))
                status, (_, out, work), steps = t.reference(
                    'f0', [data, bytes(OUT), bytes(WORK)], BUDGET)
                need(status == expected and out == prefix.ljust(OUT, b'\0'),
                     (i, x.label, 'oracle versus VM'))
                n, a, b, trace = biz.call(i, category, x.label, data, OUT, WORK, deny=x.denied)
                need((n, a, b, trace['steps']) == (status, out, work, steps), (i, x.label))
                if key:
                    trace['from_case'] = list(key)
                observed[i, x.label] = bytes(a[:len(prefix)])
                trace.update(oracle_bytes=len(prefix), oracle_sha256=digest(prefix))
            records.append(biz.report(t))
    return sorted(records, key=lambda row: row['index'])


def main():
    cli = ArgumentParser(description=__doc__)
    for k in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch', 'first', 'second', 'base'):
        cli.add_argument('--'+k, type=lambda x: Path(x).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    for row in execute(args):
        print(json.dumps(row, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
