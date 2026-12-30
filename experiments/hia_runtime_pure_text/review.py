"""Read-only check of fixed in-memory frame receipts."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import digest, fixed, read
from observe import BUILDER, WINDOWS, describe, reference
from samples import ABI, ALL, IDS, STREAM, SUPPORT, OUT, WORK, exercise, need

OBSERVED = '64f29335c9154aab03591d719940c5575db480143647cd8e055ab15e5e2dc5c9'


class Audit:
    def __init__(self, records, ledger):
        need([r['index'] for r in records] == list(ALL), 'indices')
        self.queue = {}
        self.stream = {}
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

    def __call__(self, i, label, raw, number, payload, role='positive', stream=None, start=False):
        tag = i, label
        need(self.queue[i], tag)
        c = self.queue[i].pop()
        need(c['case'] == label and c['role'] == role and c['denied'] is (role == 'reject'), tag)
        need(c['budget'] == 3000000 and 0 < c['steps'] <= c['budget'] and c['symbol'] == 'f0', tag)
        copies = 2 if i in STREAM else 1
        need(c['capacity'] == [OUT, WORK[i]] and c['bytes_compared'] == (OUT+4)*copies+WORK[i], tag)
        if payload is None:
            need(i == 736 and number == 128, 'codec')
            payload = bytes.fromhex(c['opaque'])
        output = payload.ljust(OUT, b'\0')
        need(c['result'] == number and c['packet'] == digest(raw), ('packet', tag))
        need(c['output'] == digest(output) and c['payload'] == digest(payload), ('output', tag))
        if copies == 1:
            need(c['output_changed'] == OUT-output.count(0), ('output bytes', tag))
        need((stream is not None) == (i in STREAM), tag)
        if stream is None:
            need(c['bytes_sent'] == len(raw) and c['initial'] == digest(raw), tag)
            if payload:
                need(c['prefix'] == digest(payload[:number]), tag)
        else:
            key = i, stream
            need(c['start'] is start and c['stream'] == stream, tag)
            need(start == (key not in self.stream), tag)
            need(c['window_builder'] == BUILDER and len(c['parts']) == 2, tag)
            spans = c['ranges']
            need(c['bytes_sent'] == 2*(len(raw)+sum(w for _, w in spans)), tag)
            for j, (offset, width) in enumerate(WINDOWS):
                part = c['parts'][j]
                desc = describe(len(raw), j, spans)
                need(part['descriptor'] == digest(desc) and part['offset'] == offset
                     and part['size'] == width and part['compared'] == width+OUT+4
                     and part['code'] == digest(reference(len(raw), j, spans)), ('window', tag))
            if start:
                need(not spans and c['initial'] == digest(raw), tag)
                need(c['prior_state'] == digest(bytes(WORK[i])), tag)
            else:
                need(c['prior_state'] == self.stream[key], ('stream order', tag))
            self.stream[key] = c['state']
        self.totals[i] += 1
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
    need(not any(check.queue.values()), 'incomplete replay')
    need(set(check.positive) == set(IDS) and min(check.positive.values()) >= 2, 'coverage')
    indexed = {row['index']: row for row in records}
    # A final call to a stateful function alone does not identify a sample.
    # Include the whole ordered packet sequence since its zero state.
    samples = set()
    for i in IDS:
        streams = {}
        for c in indexed[i]['checks']:
            stream = c.get('stream', c['case'])
            seq = streams.setdefault(stream, [])
            seq.append(c['packet'])
            if c['role'] == 'positive':
                samples.add((indexed[i]['source'], tuple(seq)))
    return dict(self_contained=[], terminal_with_memory_callbacks=list(IDS),
                self_contained_positive_calls=0, terminal_callback_calls=sum(check.positive.values()),
                indices=list(IDS), new_paths=len(IDS), fresh_assemblies=len(records)*2,
                dependencies=list(SUPPORT), calls_by_index=check.totals,
                distinct_positive_histories=len(samples),
                distinct_new_sources=len({ledger[i]['source'] for i in IDS}),
                distinct_new_images=len({ledger[i]['output'] for i in IDS}),
                calls=sum(check.roles.values()), roles=check.roles, positive_calls_by_index=check.positive,
                native_runs=sum(check.roles.values())+sum(check.totals[i] for i in STREAM),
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
