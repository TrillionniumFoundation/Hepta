"""Count logical calls and terminal cases for the 21 cohorts after typed_text."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
INITIAL = '013fbb8a42919456189e9c52506e6dcef40a6dc5e11c8e808f21017ded9373c9'
FINAL = '1d682bf2d75e4fba6e990e31c6eb7c223e907ef96f826e11375f2d7022a3797d'
# Local/callback assignments describe the particular examples of the cohort.
# A self-contained case can maintain its own state, e.g. the lexical stack.
BATCHES = (
    ('hia_runtime_protocol_groups', '360b2ce7a10c7e6f20bcecde3da5443a81652c630d9d49c917b55af4ddcd2a4f',
     (696, 701, 705, 706), (702,)),
    ('hia_runtime_bundle_replay', '2e1ccb79e2fa1b172244431ab60d6f8b245f503d664ca919fdc093e3c994a2e3',
     (), (720, 723, 742)),
    ('hia_runtime_lexical_metadata', '0abae1f09d58f3f4e90295c10518c3efac39d02ec22cbf5d2dc7ca9e5685814b',
     (318, 509, 517), ()),
    ('hia_runtime_symbol_sets', 'a211ec4ce5196eb4eee74d0b446cc70ffc6e9159d4626cb61b2d8aa9f3512f67',
     (98,), (284,)),
    ('hia_runtime_hex_frames', '5e5585e5c479d97b68389abeb536e45153e2bc32dad850e101013101e8e0a301',
     (), (780, 782)),
    ('hia_runtime_bundle_fields', '06c15e3f751732e2d8113e4ac7a4ce1b1112d922c4a2afaa5bd89aed98f5b195',
     (), (31, 32, 734)),
    ('hia_runtime_body_envelope', '90e546053a4415ce22a58673150a94b03831196808eaacc1b6da9c3d18030d5b',
     (), (744,)),
    ('hia_runtime_binary_arrays', '1436138e477a14526b963c3367732d19f3c3575330846c93b8b7dcd2bf6ea20a',
     (), (424, 719, 727, 746, 760, 763)),
    ('hia_runtime_plan_envelope', '7969c6425e338d5bc05ff278862d5597510f021381d76e91d19bdd920f38119e',
     (), (422, 766)),
    ('hia_runtime_arithmetic', 'b857bb7857328db0f631d39d0a2aa769525f10d46afb0628c4905f9673cc9adf',
     (), (661,)),
    ('hia_runtime_pure_text', '64f29335c9154aab03591d719940c5575db480143647cd8e055ab15e5e2dc5c9',
     (), (595,)),
    ('hia_runtime_edit_body', 'd52a950f44e3458a825d12b8a0b847f526836ecefc376a76332a2ed3d189044a',
     (), (404,)),
    ('hia_runtime_line_projection', '6e351e5da3f8724325b50f11df68fa28c89c9f39dd843e5a3ba480b69f37751f',
     (), (342,)),
    ('hia_runtime_byte_views', '195223a0cc72af9ea3885ac82c4c957e3d02f97c2aeeb85af93120cdad494528',
     (), (402,)),
    ('hia_runtime_batch_body', '2c79df5e0854de3f9bc1ef5e6ceee34f74b7d271ded23395298379f61402526f',
     (), (269,)),
    ('hia_runtime_protocol_frames', 'f5fbc792b210cd31d28da2274289530769a7274798ae70cbf3149179bb739fdb',
     (254, 256), ()),
    ('hia_runtime_label_sources', '3f90cb6667d9564ea6d49458bb3899b9bf600a6822c115581b79e5eefa9ba8ce',
     (416,), (283, 396)),
    ('hia_runtime_composed_arrays', '9f187ad87d0df5502a4de3774276a992e925c12e9b6d6b24d041eebd4b9d4c49',
     (), (397, 399)),
    ('hia_runtime_further_arrays', '9226e74998bb953dc90c25544c0b39504405028f4a53d4766c74a02a1083e674',
     (), (625,)),
    ('hia_runtime_memory_tree', '7f53cd5690e895993ad3b220fbe95563a59d89e20ac14dd294e06bdb82eb1473',
     (), (321, 362)),
    ('hia_runtime_document_arrays', '3be189f7fa66ee8ef0f274da8f8e397bccd0f1fe26532749bfef1982d06ea708',
     (781,), ()),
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
    before = positions(root/'hia_runtime_typed_text/remaining.jsonl', INITIAL, ledger)
    after = positions(root/'hia_runtime_document_arrays/remaining.jsonl', FINAL, ledger)
    need(len(before) == 395 and len(after) == 351, 'range')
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
                need(role in ('positive', 'control', 'handoff', 'dependency', 'reject'), name)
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
