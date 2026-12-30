"""Read-only check of fixed in-memory frame receipts."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import digest, fixed, read
from samples import ABI, ALL, IDS, HEAD, STREAM, SUPPORT, OUT, WORK, exercise, need

OBSERVED = 'a211ec4ce5196eb4eee74d0b446cc70ffc6e9159d4626cb61b2d8aa9f3512f67'


class Audit:
    def __init__(self, records, ledger):
        need([r['index'] for r in records] == list(ALL), 'indices')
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

    def __call__(self, i, label, raw, number, payload, role='positive', prior=None):
        tag = i, label
        need(self.queue[i], tag)
        c = self.queue[i].pop()
        need(c['case'] == label and c['role'] == role and c['denied'] is (role == 'reject'), tag)
        need(c['budget'] == 3000000 and 0 < c['steps'] <= c['budget'] and c['symbol'] == 'f0', tag)
        need(c['capacity'] == [OUT, WORK[i]] and c['bytes_compared'] == OUT+WORK[i]+4, tag)
        output = payload.ljust(OUT, b'\0')
        need(c['result'] == number and c['packet'] == digest(raw), ('packet', tag))
        need(c['payload'] == digest(payload), ('payload', tag))
        if i not in (98, 545):
            need(c['output'] == digest(output), ('output', tag))
            need(c['output_changed'] == OUT-output.count(0), ('output bytes', tag))
        need((prior is not None) == (i in STREAM), tag)
        state = None
        if prior is None:
            need(c['bytes_sent'] == len(raw) and c['initial'] == digest(raw), tag)
            if payload:
                need(c['prefix'] == digest(output[:number]), tag)
        else:
            need(c['packet_bytes'] == len(raw) and c['prior_output'] == digest(bytes(OUT)), tag)
            need(c['bytes_sent'] == len(raw)+OUT+WORK[i], tag)
            need(c['initial'] == digest(raw+bytes(OUT)+prior), tag)
            need(c['prior_state'] == digest(prior), ('prior', tag))
            head = bytes.fromhex(c['head'])
            need(len(head) <= HEAD and not head.endswith(b'\0'), 'state extent')
            state = head.ljust(WORK[i], b'\0')
            need(c['state'] == digest(state), ('state', tag))
        self.totals[i] += 1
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
    samples = {(r['source'], c['initial']) for r in records
               for c in r['checks'] if c['role'] == 'positive'}
    local = [i for i in IDS if i not in STREAM]
    return dict(self_contained=local, terminal_with_memory_callbacks=list(STREAM),
                self_contained_positive_calls=sum(check.positive[i] for i in local),
                terminal_callback_calls=sum(check.positive[i] for i in STREAM),
                indices=list(IDS), new_paths=len(IDS), fresh_assemblies=len(records)*2,
                dependencies=list(SUPPORT), calls_by_index=check.totals,
                distinct_positive_invocations=len(samples),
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
