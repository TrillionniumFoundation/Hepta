"""Replay the input, independent framing, output, complete state and five window receipts."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from struct import pack
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import BUILDER, MAX, describe, digest, fixed, independent, read, split
from samples import ABI, BUDGET, IDS, OUTPUT, STATE, WINDOWS, exercise, need

OBSERVED = '5e5585e5c479d97b68389abeb536e45153e2bc32dad850e101013101e8e0a301'


def audit(records, ledger):
    need([r['index'] for r in records] == list(IDS), 'indices')
    roles = Counter()
    biggest = traffic = cost = 0
    for row in records:
        i = row['index']
        source = ledger[i]
        need(row['path'] == source['path'] and row['source'] == source['source']
             and row['core'] == source['core'] and row['image'] == row['text'] == source['output'], i)
        need(row['abi'] == ABI and row['assemblies'] == 2 and row['format'] == 'flat', i)
        queue = list(reversed(row['checks']))

        def check(label, raw, old, number, message, after, role):
            nonlocal biggest, traffic, cost
            tag = i, label
            need(queue, tag)
            c = queue.pop()
            wire, ranges = split(raw, old)
            out = message.ljust(OUTPUT, b'\0')
            word = pack('<I', number)
            need(c['symbol'] == 'f0' and c['case'] == label and c['role'] == role, tag)
            need(c['denied'] is (role == 'reject') and c['result'] == number, tag)
            need(c['budget'] == BUDGET and 0 < c['steps'] <= BUDGET, tag)
            need(c['packet'] == digest(raw) and c['initial'] == digest(wire), tag)
            need(c['prior_state'] == digest(old) and c['state'] == digest(after), tag)
            need(c['output'] == digest(out) and c['readback'] == digest(out+after+word), tag)
            need(c['ranges'] == ranges and c['capacity'] == [OUTPUT, STATE], tag)
            need(c['observer'] == BUILDER and c['native_passes'] == 2, tag)
            need(c['bytes_sent'] == len(wire)*len(WINDOWS) and len(wire) <= MAX, tag)
            need(len(c['parts']) == len(WINDOWS), tag)
            total = end = 0
            for j, (offset, width) in enumerate(WINDOWS):
                part = c['parts'][j]
                need(offset == end and width > 0, 'window gap')
                end += width
                expected = out+after[offset:end]+word
                need(part['offset'] == offset and part['width'] == width, tag)
                need(part['descriptor'] == digest(describe(len(raw), j, ranges)), tag)
                need(part['code'] == digest(independent(len(raw), j, ranges)), tag)
                need(part['compared'] == len(expected) <= MAX, tag)
                need(part['readback'] == digest(expected), tag)
                total += len(expected)
            need(end == STATE and c['bytes_compared'] == total, tag)
            roles[role] += 1
            biggest = max(biggest, c['steps'])
            cost += c['steps']
            traffic += total
            return after

        exercise(i, check)
        need(not queue, i)
    calls = sum(roles.values())
    need(roles == dict(positive=2, reject=2, handoff=2), roles)
    return dict(self_contained=[], terminal_with_memory_callbacks=list(IDS),
                self_contained_positive_calls=0, terminal_callback_calls=2,
                indices=list(IDS), new_paths=len(IDS), fresh_assemblies=len(records)*2,
                distinct_new_sources=len({ledger[i]['source'] for i in IDS}),
                distinct_new_images=len({ledger[i]['output'] for i in IDS}),
                calls=calls, roles=roles, native_invocations=2*calls*len(WINDOWS),
                logical_bytes_compared=calls*(STATE+OUTPUT+4),
                bytes_compared_per_pass=traffic, native_passes=2,
                vm_steps=cost, peak_steps=biggest, events_sha256=OBSERVED)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('ledger', 'prior', 'records'):
        cli.add_argument('--'+key, type=Path, required=True)
    args = cli.parse_args()
    summary = audit(read(args.records, OBSERVED), fixed(args.ledger, args.prior))
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
