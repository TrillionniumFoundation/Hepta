"""Count logical calls and terminal cases for the four large-memory cohorts."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
INITIAL = '1d682bf2d75e4fba6e990e31c6eb7c223e907ef96f826e11375f2d7022a3797d'
FINAL = '7ab4b600e1b5f581172c8b3b57a78158cd0c6152f18b783f8caf0b942bc678a3'
# Local/callback assignments describe the particular examples of the cohort.
# A self-contained case can maintain its own state, e.g. the lexical stack.
BATCHES = (
    ('hia_runtime_large_arrays', '884e3d4c6022be596cecbed507d84fe9581c2eda4c40b7c84b29767ac3bea72d', (539, 602, 770), ()),
    ('hia_runtime_large_formats', '285460387ce393701a8c744574948bafd59aadc8486d93268a64ca6659a6630c', (), (513, 538)),
    ('hia_runtime_regex_arrays', '8b77f3ab76d18b69db0598b206c0ceff3147789735cb7038478013c4847bb345', (), (491, 612)),
    ('hia_runtime_large_catalog', 'fb05d37b2a16852f6cf11f5b8b69eb0de239b748850e8c71cbab6cb0bf304686', (), (367,)),
)


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(path, expected):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == expected, path)
    return [json.loads(row) for row in raw.splitlines()]


def positions(path, stamp, ledger):
    rows = read(path, stamp)
    need(all(ledger[r['index']]['path'] == r['path'] for r in rows), path)
    unique = {r['index'] for r in rows}
    need(len(unique) == len(rows), path)
    return unique


def aggregate(root, ledger):
    before = positions(root/'hia_runtime_document_arrays/remaining.jsonl', INITIAL, ledger)
    after = positions(root/'hia_runtime_large_catalog/remaining.jsonl', FINAL, ledger)
    need(len(before) == 351 and len(after) == 343, 'range')
    roles = Counter()
    credited = {}
    for name, stamp, local, callback in BATCHES:
        records = read(root/name/'events.jsonl', stamp)
        completed = Counter()
        frame = Counter()
        allowed = set(local) | set(callback)
        need(len(allowed) == len(local) + len(callback), name)
        need(allowed <= before and allowed.isdisjoint(credited), name)
        for row in records:
            i = row['index']
            fixed = ledger[i]
            need(row['source'] == fixed['source'] and row['image'] == fixed['output']
                 and row['core'] == fixed['core'] and row['path'] == fixed['path'], name)
            for check in row['checks']:
                role = check['role']
                need(role in ('positive', 'control', 'handoff', 'dependency', 'table-request', 'reject'), name)
                need(check['denied'] is (role == 'reject'), name)
                frame[role] += 1
                if role == 'positive':
                    completed[i] += 1
        metadata = json.loads((root/name/'summary.json').read_text())
        need(set(completed) == allowed and metadata['roles'] == frame, name)
        need(set(metadata['self_contained']) == set(local), name)
        need(set(metadata['terminal_with_memory_callbacks']) == set(callback), name)
        for i in allowed:
            path = ledger[i]['path']
            credited[i] = dict(index=i, self_contained=i in local, positive_calls=completed[i],
                               test_path=path.startswith('hia/tests/'), cohort=name, path=path)
        roles.update(frame)
    need(after == before - set(credited), 'final positions')

    def count(indices):
        ids = sorted(indices)
        return dict(paths=len(ids), indices=ids,
                    positive_calls=sum(credited[i]['positive_calls'] for i in ids),
                    sources=len({ledger[i]['source'] for i in ids}),
                    images=len({ledger[i]['output'] for i in ids}))

    return dict(before=len(before), after=len(after), batches=len(BATCHES),
                logical_calls=sum(roles.values()), roles=roles,
                added=count(credited),
                self_contained=count(i for i in credited if credited[i]['self_contained']),
                terminal_callbacks=count(i for i in credited if not credited[i]['self_contained']),
                test_paths=count(i for i in credited if credited[i]['test_path']),
                other_paths=count(i for i in credited if not credited[i]['test_path']),
                detail=[credited[i] for i in sorted(credited)])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--experiments', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    print(json.dumps(aggregate(args.experiments, read(args.ledger, LEDGER)), sort_keys=True, indent=2))
