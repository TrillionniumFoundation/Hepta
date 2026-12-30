"""Read-only check of the Bellman serialization receipts."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import fixed, read
from contract import (ABI, IDS, LIMIT, MORE, OUT, PRIMARY, START, WORK, digest,
                      exercise, examples, key_orders, load_reference, need)

OBSERVED = '34e5590ec6dc407895df7fe0aa8b1eb07d34665608f79d98f18aee1ae6e72409'


class Audit:
    def __init__(self, records, ledger):
        need([r['index'] for r in records] == list(IDS), 'indices')
        self.queue = {}
        self.positive, self.roles = Counter(), Counter()
        self.total = self.steps = self.peak = 0
        self.turns = {}
        for r in records:
            i = r['index']
            source = ledger[i]
            need(r['path'] == source['path'] and r['source'] == source['source']
                 and r['core'] == source['core'] and r['image'] == r['text'] == source['output'], i)
            need(r['abi'] == ABI and r['assemblies'] == 2 and r['format'] == 'flat', i)
            labels = [c['case'] for c in r['checks']]
            need(labels and len(labels) == len(set(labels)), i)
            self.queue[i] = list(reversed(r['checks']))

    def __call__(self, i, label, raw, payload, role, status=None, before=None):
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
        if i in (659, 669):
            need(c['packet_bytes'] == len(raw) and c['prior_output'] == digest(bytes(OUT)), tag)
            need(c['bytes_sent'] == len(raw)+OUT+WORK[i], tag)
            if role == 'control':
                need(c['initial'] == digest(raw+bytes(OUT+WORK[i]))
                     and c['prior_state'] == digest(bytes(WORK[i])), tag)
            if before is not None:
                need(before == c['prior_state'], ('prior state', tag))
            if role == 'handoff':
                need('write' in c, ('missing write', tag))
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
        return payload, c


def check_tokens(io, dags, i, tag, data, record):
    # Read completed HIA observations in order. Actual scratch values during
    # each resume are checked on live replay, not regenerated from their hashes.
    init = dags.frame(b'HBTCIN01', 11, START, 1, 0, 0, 0, 0)
    response = dags.frame(b'HBTCIR01', 64, 11, START, LIMIT, 0, 0, 0)
    _, start = io(i, tag+'-init', init, response, 'control')
    cursor, seq = 0, 0
    while cursor < len(record)-128:
        seq += 1
        _, event = io(i, tag+f'-turn-{seq}', data, b'', 'handoff', MORE,
                      start['state'] if seq == 1 else None)
        step, offset, size = event['write']
        need(step == seq and offset == cursor and 1 <= size <= 32, (tag, 'span', seq))
        cursor += size
    need(cursor == len(record)-128 and seq > 1, 'typed extent')
    io.turns[tag] = seq
    actual, _ = io(i, tag+'-final', data, record, 'positive')
    return actual


def audit(records, ledger, dags):
    check = Audit(records, ledger)
    exercise(check, dags, check_tokens)
    need(not any(check.queue.values()), 'incomplete replay')
    need(set(check.positive) == set(PRIMARY) and min(check.positive.values()) >= 2, 'coverage')
    return dict(indices=PRIMARY, new_paths=len(PRIMARY), fresh_assemblies=len(IDS)*2,
                distinct_new_sources=len({ledger[i]['source'] for i in PRIMARY}),
                distinct_new_images=len({ledger[i]['output'] for i in PRIMARY}),
                calls=sum(check.roles.values()), roles=check.roles, positive_calls_by_index=check.positive,
                full_chains_per_route=len(list(examples(dags))), writes=check.turns,
                branch_permutations_per_route=len(list(key_orders(dags))),
                bytes_compared=check.total, vm_steps=check.steps, peak_steps=check.peak,
                events_sha256=OBSERVED)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('ledger', 'prior', 'records', 'vectors'):
        cli.add_argument('--'+key, type=Path, required=True)
    args = cli.parse_args()
    summary = audit(read(args.records, OBSERVED), fixed(args.ledger, args.prior), load_reference(args.vectors))
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
