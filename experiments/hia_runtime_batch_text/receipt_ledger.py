"""Cumulative path accounting for reviewed Runtime observations. Pure JSONL input."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re

LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
BUSINESS = '484d51d061bed336ff50ce8777f1072e69ed5977ea36b8d27facefcbec3e74ee'
REMAINING = '37a13cf9e51128cd68b656d028e9176f8b9a69b88e7b0cb0f533a7a0ffa7ea83'
TEXT = '9067d812d591344b16eb6d5fbc0c28dd37ec8db21bc7b66b95ca11a823a3c018'
ARRAY = 'd8e444162d2dab51ff7c80c1229095a0e25795758a0cc5f08871e7f7774499b1'
ARRAY_NEW = '973c69f8783c46cfedbba4b0d827789bfcd5296dc60d4acd3e2044c4d934b2ca'


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(blob):
    return sha256(blob).hexdigest()


def encode(rows):
    return ''.join(json.dumps(r, sort_keys=True, separators=(',', ':'))+'\n'
                   for r in rows).encode()


def read(path, stamps):
    raw = path.read_bytes()
    stamp = digest(raw)
    need(stamp in stamps, ('unrecognized input', path.name))
    return stamp, [json.loads(line) for line in raw.splitlines()]


def reviewed_positive(record, legacy=False):
    # The calling batch's review decides its semantic oracle. This checks only
    # the receipt envelope and excludes dependency-only, rejection and control rows.
    positive = False
    checks = record['checks']
    need(bool(checks) and len({c['case'] for c in checks}) == len(checks), 'check labels')
    for c in checks:
        need(type(c['denied']) is bool, 'denial marker')
        need(legacy or 'role' in c, 'unreviewed role')
        role = c.get('role', 'reject' if c['denied'] else 'positive')
        need(role in ('positive', 'dependency', 'table-request', 'control',
                      'handoff', 'reject', 'support'), role)
        if role != 'positive':
            continue
        need(not c['denied'] and c['symbol'] in record['abi'], 'positive ABI')
        need(0 < c['steps'] <= c['budget'] and c['bytes_compared'] > 0, 'empty measurement')
        need(type(c['result']) is int and 0 <= c['result'] < 0xffff0000, 'control status')
        for k in ('initial', 'readback'):
            need(re.fullmatch('[0-9a-f]{64}', c[k]), k)
        positive = True
    return positive


def merge(inventory, remaining, batches):
    need(len(inventory) == len({r['path'] for r in inventory}) == 791, 'inventory')
    todo = {r['index']: r for r in remaining}
    need(len(todo) == len(remaining) == 541, 'base')
    for i, row in todo.items():
        need(type(i) is int and 0 <= i < len(inventory) and row['path'] == inventory[i]['path'],
             ('base path', i))
    tracked = set(todo)
    selected, sources, images = set(), set(), set()
    stages = []
    for stamp, records in batches:
        new, excluded, prior, repeated = [], [], [], []
        start = len(todo)
        for row in records:
            i = row['index']
            need(type(i) is int and 0 <= i < len(inventory), 'index')
            src = inventory[i]
            need((row['path'], row['source'], row['core'], row['image']) ==
                 (src['path'], src['source'], src['core'], src['output']), ('identity', i))
            if not reviewed_positive(row, legacy=stamp == TEXT):
                excluded.append(i)
            elif i not in tracked:
                prior.append(i)
            elif i in selected:
                repeated.append(i)
            else:
                # A historical copy gets its own path only after its own measured receipt.
                # An identical source digest is counted once in the source total.
                need(todo.pop(i)['path'] == row['path'], i)
                new.append(i)
                selected.add(i)
                sources.add(row['source'])
                images.add(row['image'])
        stages.append(dict(events_sha256=stamp, before=start, after=len(todo),
                           added=sorted(new), already_in_prior=sorted(prior),
                           repeated=sorted(repeated), excluded=sorted(excluded),
                           running_distinct_sources=len(sources),
                           running_distinct_images=len(images)))
    gap = [r for r in remaining if r['index'] in todo]
    need(len(gap)+len(selected) == 541, 'conservation')
    return dict(base=541, added_paths=len(selected), added_distinct_sources=len(sources),
                added_distinct_images=len(images), remaining=len(gap),
                groups=Counter(r['group'] for r in gap), batches=stages,
                remaining_sha256=digest(encode(gap))), gap


def cumulative(args):
    _, ledger = read(args.ledger, {LEDGER})
    _, base = read(args.base, {REMAINING})
    batches = [read(args.text, {TEXT}), read(args.array, {ARRAY, ARRAY_NEW})]
    for expected, path in args.batch:
        need(re.fullmatch('[0-9a-f]{64}', expected), 'batch SHA-256')
        batches.append(read(Path(path), {expected}))
    report, gap = merge(ledger, base, batches)
    if args.business:
        _, prior = read(args.business, {BUSINESS})
        previous = {r['index'] for r in prior}
        need(len(previous) == len(prior) == 126 and not previous.intersection(
            r['index'] for r in base), 'business baseline')
        for r in prior:
            src = ledger[r['index']]
            need((r['path'], r['source'], r['core'], r['image']) ==
                 (src['path'], src['source'], src['core'], src['output']), 'business identity')
        selected = previous.union(*(stage['added'] for stage in report['batches']))
        report['including_business'] = dict(paths=len(selected),
            distinct_sources=len({ledger[i]['source'] for i in selected}),
            distinct_images=len({ledger[i]['output'] for i in selected}))
    return report, gap


def main():
    parser = ArgumentParser(description=__doc__)
    for arg in ('ledger', 'base', 'text', 'array'):
        parser.add_argument('--'+arg, type=Path, required=True)
    parser.add_argument('--business', type=Path, help='Optional pinned 126-row events file for combined totals')
    parser.add_argument('--batch', action='append', nargs=2, default=[], metavar=('SHA256', 'EVENTS'))
    parser.add_argument('--summary', action='store_true')
    args = parser.parse_args()
    summary, records = cumulative(args)
    if args.summary:
        print(json.dumps(summary, sort_keys=True, indent=2))
    else:
        print(encode(records).decode(), end='')


if __name__ == '__main__':
    main()
