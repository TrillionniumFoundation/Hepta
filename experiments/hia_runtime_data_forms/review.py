"""Read-only check of fixed text, numeric and history receipts."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import digest, fixed, read
from samples import ABI, BAD, IDS, OUT, WORK, exercise, need

OBSERVED = '073dffb368e26faefd010721e4e7338bf5e183df408d2ed29c59edee1ba74d09'


class Audit:
    def __init__(self, records, ledger):
        need([r['index'] for r in records] == list(IDS), 'indices')
        self.queue = {}
        self.positive, self.roles = Counter(), Counter()
        self.total = self.steps = self.peak = 0
        self.previous = bytes(WORK[368])
        for r in records:
            i = r['index']
            source = ledger[i]
            need(r['path'] == source['path'] and r['source'] == source['source']
                 and r['core'] == source['core'] and r['image'] == r['text'] == source['output'], i)
            need(r['abi'] == ABI and r['assemblies'] == 2 and r['format'] == 'flat', i)
            labels = [c['case'] for c in r['checks']]
            need(labels and len(labels) == len(set(labels)), i)
            self.queue[i] = list(reversed(r['checks']))

    def __call__(self, i, label, raw, answer, role='positive', before=None, after=None):
        tag = i, label
        need(self.queue[i], tag)
        c = self.queue[i].pop()
        need(c['case'] == label and c['role'] == role and c['denied'] is (role == 'reject'), tag)
        need(c['budget'] == 3000000 and 0 < c['steps'] <= c['budget'] and c['symbol'] == 'f0', tag)
        need(c['capacity'] == [OUT, WORK[i]] and c['bytes_compared'] == OUT+WORK[i]+4, tag)
        payload = b'' if answer == BAD else answer
        output = payload.ljust(OUT, b'\0')
        number = BAD if answer == BAD else len(payload)
        need(c['result'] == number and c['packet'] == digest(raw), ('packet', tag))
        need(c['output'] == digest(output) and c['payload'] == digest(payload), ('output', tag))
        need(c['output_changed'] == OUT-output.count(0), ('output bytes', tag))
        if i == 368:
            need(self.previous == before and c['prior_state'] == digest(before), ('work input', tag))
            need(c['packet_bytes'] == len(raw) and c['prior_output'] == digest(bytes(OUT)), tag)
            need(c['bytes_sent'] == len(raw)+OUT+len(before) and
                 c['initial'] == digest(raw+bytes(OUT)+before), tag)
            need(c['state'] == digest(after) and c['work_changed'] ==
                 sum(a != b for a, b in zip(before, after, strict=True)), ('work output', tag))
            need(c['readback'] == digest(output+after+number.to_bytes(4, 'little')), tag)
            self.previous = after
        else:
            need(c['bytes_sent'] == len(raw) and c['initial'] == digest(raw), tag)
            if payload:
                need(c['prefix'] == digest(payload), tag)
        self.roles[role] += 1
        if role == 'positive':
            self.positive[i] += 1
        self.total += c['bytes_compared']
        self.steps += c['steps']
        self.peak = max(self.peak, c['steps'])
        return payload


def audit(records, ledger):
    check = Audit(records, ledger)
    exercise(check)
    need(not any(check.queue.values()) and not any(check.previous), 'incomplete replay')
    need(set(check.positive) == set(IDS) and min(check.positive.values()) >= 2, 'coverage')
    return dict(indices=list(IDS), new_paths=len(IDS), fresh_assemblies=len(IDS)*2,
                distinct_new_sources=len({ledger[i]['source'] for i in IDS}),
                distinct_new_images=len({ledger[i]['output'] for i in IDS}),
                calls=sum(check.roles.values()), roles=check.roles, positive_calls_by_index=check.positive,
                history_states_compared=len(records[0]['checks']), bytes_compared=check.total,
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
