"""Read-only check of fixed in-memory frame receipts."""
from base64 import b64decode
from zlib import decompress
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import digest, fixed, read
from samples import ABI, ALL, IDS, STREAM, SUPPORT, OUT, WORK, exercise, need

OBSERVED = '9226e74998bb953dc90c25544c0b39504405028f4a53d4766c74a02a1083e674'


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
            need(r['abi'] == ABI[i] and r['assemblies'] == 2 and r['format'] == 'flat', i)
            labels = [c['case'] for c in r['checks']]
            need(labels and len(labels) == len(set(labels)), i)
            self.queue[i] = list(reversed(r['checks']))

    def __call__(self, i, label, raw, number, payload, role='positive', stream=None, start=False, prior=None):
        need((prior is not None) == (i in (397, 402, 625)), i)
        tag = i, label
        need(self.queue[i], tag)
        c = self.queue[i].pop()
        need(c['case'] == label and c['role'] == role and c['denied'] is (role == 'reject'), tag)
        need(c['budget'] == 3000000 and 0 < c['steps'] <= c['budget'] and c['symbol'] in ABI[i], tag)
        need(c['capacity'] == [OUT, WORK[i]] and c['bytes_compared'] == OUT+WORK[i]+4, tag)
        output = payload.ljust(OUT, b'\0')
        need(c['result'] == number and c['packet'] == digest(raw), ('packet', tag))
        need(c['output'] == digest(output) and c['payload'] == digest(payload), ('output', tag))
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
            need(c['packet_bytes'] == len(raw) and c['prior_output'] == digest(bytes(OUT)), tag)
            need(c['bytes_sent'] == len(raw)+OUT+WORK[i], tag)
            if start:
                need(c['initial'] == digest(raw+bytes(OUT+WORK[i])), tag)
                need(c['prior_state'] == digest(bytes(WORK[i])), tag)
            elif prior is not None:
                need(c['prior_state'] == digest(prior), ('reply', tag))
                need(c['initial'] == digest(raw+bytes(OUT)+prior), ('reply bytes', tag))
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
        if prior is not None:
            work = decompress(b64decode(c['workspace'], validate=True)).ljust(WORK[i], b'\0')
            need(len(work) == WORK[i] and c['state'] == digest(work), ('workspace', tag))
            return payload, work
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
            seq.append((c['packet'], c.get('prior_state')))
            if c['role'] == 'positive':
                samples.add((indexed[i]['source'], tuple(seq)))
    return dict(self_contained=[], terminal_with_memory_callbacks=list(IDS),
                self_contained_positive_calls=0,
                terminal_callback_calls=sum(check.positive[i] for i in STREAM),
                indices=list(IDS), new_paths=len(IDS), fresh_assemblies=len(records)*2,
                dependencies=list(SUPPORT), calls_by_index=check.totals,
                distinct_positive_histories=len(samples),
                distinct_new_sources=len({ledger[i]['source'] for i in IDS}),
                distinct_new_images=len({ledger[i]['output'] for i in IDS}),
                calls=sum(check.roles.values()), roles=check.roles, positive_calls_by_index=check.positive,
                bytes_compared=check.total,
                vm_steps=check.steps, peak_steps=check.peak, events_sha256=OBSERVED)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('ledger', 'prior', 'records', 'model'):
        cli.add_argument('--'+key, type=Path, required=True)
    args = cli.parse_args()
    summary = audit(read(args.records, OBSERVED), fixed(args.ledger, args.prior, args.model))
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
