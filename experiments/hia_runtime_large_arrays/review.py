"""Read-only check of fixed in-memory frame receipts."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import digest, fixed, read
from samples import IDS, STATE, OUT, exercise
from large import ABI, need, parts
from hashlib import sha256
from functools import lru_cache

OBSERVED = '884e3d4c6022be596cecbed507d84fe9581c2eda4c40b7c84b29767ac3bea72d'


ADAPTERS = {
    539: 'fc946a8fe26c816c49e00fb10b9909f912e375a85bc163b6c6a6eda4c7b41116',
    602: '6e346f03f5ba2bc677d27c1acc04f1b06e615891d9ae6c7726cd954bd4ac45ea',
    770: '33fca825bc92b32ae785d3b583a69d8ca6ec83657556e6a1300aac8db4b7ac2d',
}


def framed(raw, width, status):
    signature = sha256()
    for span in parts(raw, bytes(OUT), bytes(width), status):
        signature.update(span)
    return signature.hexdigest()


@lru_cache(maxsize=2)
def empty(size):
    return digest(bytes(size))


class Audit:
    def __init__(self, records, ledger):
        need([r['index'] for r in records] == list(IDS), 'indices')
        self.queue = {}
        self.totals = Counter()
        self.positive, self.roles = Counter(), Counter()
        self.total = self.steps = self.peak = 0
        for r in records:
            i = r['index']
            source = ledger[i]
            need(r['path'] == source['path'] and r['source'] == source['source']
                 and r['core'] == source['core'] and r['image'] == r['text'] == source['output'], i)
            need(r['abi'] == ABI and r['assemblies'] == 2 and r['format'] == 'flat', i)
            labels = [c['case'] for c in r['checks']]
            need(labels and len(labels) == len(set(labels)), i)
            self.queue[i] = list(reversed(r['checks']))

    def __call__(self, i, label, raw, width, number, expected, role):
        tag = i, label
        need(self.queue[i], tag)
        c = self.queue[i].pop()
        need(c['case'] == label and c['role'] == role and c['denied'] is (role == 'reject'), tag)
        need(c['budget'] == 3000000 and 0 < c['steps'] <= c['budget'] and c['symbol'] == 'f0', tag)
        need(c['adapter'] == ADAPTERS[i] and c['capacity'] == [OUT, width], ('adapter', tag))
        need(c['bytes_sent'] == c['bytes_compared'] == 96+len(raw)+OUT+width, tag)
        output = expected.ljust(OUT, b'\0')
        need(c['result'] == number and c['packet'] == digest(raw), ('packet', tag))
        need(c['payload'] == digest(expected) and c['output'] == digest(output), ('output', tag))
        need(c['initial'] == framed(raw, width, 0), ('initial', tag))
        if role == 'reject':
            need(c['state'] == empty(width) and c['readback'] == framed(raw, width, number), tag)
        else:
            need(c['state'] != empty(width) and c['initial'] != c['readback'], tag)
            self.positive[i] += 1
        self.totals[i] += 1
        self.roles[role] += 1
        self.total += c['bytes_compared']
        self.steps += c['steps']
        self.peak = max(self.peak, c['steps'])


def audit(records, ledger):
    check = Audit(records, ledger)
    exercise(check)
    need(not any(check.queue.values()), 'incomplete replay')
    need(set(check.positive) == set(IDS) and min(check.positive.values()) >= 2, 'coverage')
    samples = {(row['source'], c['packet']) for row in records
               for c in row['checks'] if c['role'] == 'positive'}
    need(len(samples) == sum(check.positive.values()), 'input diversity')
    return dict(max_workspace=STATE, historical_test_fixture=[770],
                self_contained=list(IDS), terminal_with_memory_callbacks=[],
                self_contained_positive_calls=sum(check.positive.values()), terminal_callback_calls=0,
                indices=list(IDS), new_paths=len(IDS), fresh_assemblies=len(records)*2,
                dependencies=[], calls_by_index=check.totals,
                distinct_positive_histories=len(samples),
                distinct_new_sources=len({ledger[i]['source'] for i in IDS}),
                distinct_new_images=len({ledger[i]['output'] for i in IDS}),
                calls=sum(check.roles.values()), roles=check.roles, positive_calls_by_index=check.positive,
                bytes_compared=check.total,
                vm_steps=check.steps, peak_steps=check.peak, events_sha256=OBSERVED)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('ledger', 'prior', 'records'):
        cli.add_argument('--'+key, type=Path, required=True)
    args = cli.parse_args()
    summary = audit(read(args.records, OBSERVED), fixed(args.ledger, args.prior))
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
