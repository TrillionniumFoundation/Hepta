"""Read-only check of the finite planning receipts."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import digest, fixed, read
from stages import ABI, IDS, OUT, PRIMARY, WORK, exercise, need
from dags import GRAPHS, enumerate_choices, solve, sweep

OBSERVED = '028ac461790fda78dd66bed444884c0094a1405be6885e64ef6875709e17de61'


class Audit:
    def __init__(self, records, ledger):
        need([r['index'] for r in records] == list(IDS), 'indices')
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

    def __call__(self, i, label, raw, payload, role='positive', status=None, before=None, tail=None):
        tag = i, label
        need(self.queue[i], tag)
        c = self.queue[i].pop()
        need(c['case'] == label and c['role'] == role and c['denied'] is (role == 'reject'), tag)
        need(c['budget'] == 3000000 and 0 < c['steps'] <= c['budget'] and c['symbol'] == 'f0', tag)
        need(c['capacity'] == [OUT, WORK[i]] and c['bytes_compared'] == OUT+WORK[i]+4, tag)
        output = payload.ljust(OUT, b'\0')
        number = len(payload) if status is None else status
        need(c['result'] == number and c['packet'] == digest(raw), ('packet', tag))
        need(c['output'] == digest(output) and c['payload'] == digest(payload), ('output', tag))
        need(c['output_changed'] == OUT-output.count(0), ('output bytes', tag))
        after = None
        if before is not None:
            need(i in (660, 670) and c['prior_state'] == digest(before), ('work input', tag))
            words = c['words']
            memory = bytearray(WORK[i]-512)
            last = -1
            for pos, value in words:
                need(last < pos < len(memory)//8 and 0 < value < 1 << 64, 'sparse words')
                last = pos
                memory[8*pos:8*pos+8] = value.to_bytes(8, 'little')
            after = bytes(memory)+tail
            need(c['packet_bytes'] == len(raw) and c['prior_output'] == digest(bytes(OUT)), tag)
            need(c['bytes_sent'] == len(raw)+OUT+len(before) and
                 c['initial'] == digest(raw+bytes(OUT)+before), tag)
            need(c['state'] == digest(after) and c['work_changed'] ==
                 sum(a != b for a, b in zip(before, after, strict=True)), ('work output', tag))
            need(c['readback'] == digest(output+after+number.to_bytes(4, 'little')), tag)
        else:
            need(c['bytes_sent'] == len(raw) and c['initial'] == digest(raw), tag)
            if i in (272, 666) and role == 'positive':
                after = payload.ljust(WORK[i], b'\0')
                need(c['state'] == digest(after) and
                     c['readback'] == digest(output+after+number.to_bytes(4, 'little')), tag)
            if payload:
                need(c['prefix'] == digest(payload), tag)
        self.roles[role] += 1
        if role == 'positive':
            self.positive[i] += 1
        self.total += c['bytes_compared']
        self.steps += c['steps']
        self.peak = max(self.peak, c['steps'])
        return payload, after


def audit(records, ledger):
    check = Audit(records, ledger)
    exercise(check)
    need(not any(check.queue.values()), 'incomplete replay')
    need(set(check.positive) == set(PRIMARY) and min(check.positive.values()) >= 2, 'coverage')
    graphs = list(GRAPHS.values())+[s for _, s in sweep()]
    choices = sum(enumerate_choices(s, solve(s)[1]) for s in graphs)
    return dict(indices=PRIMARY, new_paths=len(PRIMARY), fresh_assemblies=len(IDS)*2,
                distinct_new_sources=len({ledger[i]['source'] for i in PRIMARY}),
                distinct_new_images=len({ledger[i]['output'] for i in PRIMARY}),
                calls=sum(check.roles.values()), roles=check.roles, positive_calls_by_index=check.positive,
                graphs=len(graphs), full_chains_per_route=len(GRAPHS), assignments=choices,
                states=sum(map(len, graphs)), bytes_compared=check.total,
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
