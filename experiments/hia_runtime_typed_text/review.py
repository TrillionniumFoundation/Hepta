"""Read-only check of fixed in-memory conversions receipts."""
from argparse import ArgumentParser
from base64 import b64decode
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import digest, fixed, read
from samples import ABI, ALL, IDS, SUPPORT, OUT, WORK, exercise, need

OBSERVED = 'd8fcfa066303916c800d199245fd981159f5a23a9011808d6bb57a81083fecf6'


class Audit:
    def __init__(self, records, ledger):
        need([r['index'] for r in records] == list(ALL), 'indices')
        self.queue = {}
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

    def __call__(self, i, label, raw, number, payload, before, role='positive'):
        tag = i, label
        need(self.queue[i], tag)
        c = self.queue[i].pop()
        need(c['case'] == label and c['role'] == role and c['denied'] is (role == 'reject'), tag)
        need(c['budget'] == 3000000 and 0 < c['steps'] <= c['budget'] and c['symbol'] == 'f0', tag)
        need(c['capacity'] == [OUT, WORK[i]] and c['bytes_compared'] == OUT+WORK[i]+4, tag)
        output = payload.ljust(OUT, b'\0')
        need(c['result'] == number and c['packet'] == digest(raw), ('packet', tag))
        need(c['payload'] == digest(payload), ('payload', tag))
        need(c['output'] == digest(output), ('output', tag))
        need(c['output_changed'] == OUT-output.count(0), ('output bytes', tag))
        state = None
        if i in IDS:
            state = b64decode(c['workspace'], validate=True).ljust(WORK[i], b'\0')
            need(len(state) == WORK[i] and digest(state) == c['state'], ('next workspace', tag))
            need(c['work_changed'] == sum(x != y for x, y in zip(before, state)), tag)
        need(c['packet_bytes'] == len(raw) and c['prior_output'] == digest(bytes(OUT)), tag)
        need(c['bytes_sent'] == len(raw)+OUT+WORK[i] and c['initial'] == digest(raw+bytes(OUT)+before), tag)
        need(c['prior_state'] == digest(before), ('workspace', tag))
        self.roles[role] += 1
        if role == 'positive':
            self.positive[i] += 1
        self.total += c['bytes_compared']
        self.steps += c['steps']
        self.peak = max(self.peak, c['steps'])
        return payload, state


def audit(records, ledger):
    check = Audit(records, ledger)
    exercise(check)
    need(not any(check.queue.values()), 'incomplete replay')
    need(set(check.positive) == set(IDS) and min(check.positive.values()) >= 2, 'coverage')
    unique = {(row['source'], c['packet']) for row in records
              for c in row['checks'] if c['role'] == 'positive'}
    return dict(indices=list(IDS), dependencies=list(SUPPORT), distinct_positive_inputs=len(unique),
                new_paths=len(IDS), fresh_assemblies=len(records)*2,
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
