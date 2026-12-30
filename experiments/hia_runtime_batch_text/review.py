"""Independent offline audit of the fixed text-pipeline receipts."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from oracle import (ABI, BAD, MORE, EXAMPLES, OUT, WORK, dependencies, difference,
                    formatted, frame, packets, q, result)
from pipeline import IDS, NEW, ROUTES
from receipt_ledger import LEDGER, digest, encode, need, read

OBSERVED = '488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466'


class Audit:
    def __init__(self, ledger, records):
        need([r['index'] for r in records] == IDS, 'indices')
        self.pending = {}
        self.roles = Counter()
        self.positive = Counter()
        self.total = self.steps = self.peak = 0
        for r in records:
            i, trace = r['index'], r['checks']
            src = ledger[i]
            need(src['path'] == r['path'] and src['source'] == r['source']
                 and src['output'] == r['image'] == r['text'] and src['core'] == r['core'], i)
            need(r['format'] == 'flat' and r['abi'] == ABI and r['assemblies'] == 2, i)
            need(trace and len({c['case'] for c in trace}) == len(trace), 'labels')
            for c in trace:
                tag = i, c['case']
                cap, size = c['capacity']
                need(0 < cap <= OUT and size == WORK and c['bytes_compared'] == cap+size+4, tag)
                need(c['symbol'] == 'f0' and c['budget'] == 3000000 and 0 < c['steps'] <= c['budget'], tag)
                self.pending[tag] = c
                self.roles[c['role']] += 1
                if c['role'] == 'positive':
                    self.positive[i] += 1
                self.total += c['bytes_compared']
                self.steps += c['steps']
                self.peak = max(self.peak, c['steps'])

    def helper(self, i, tag, data, expected, returned=None):
        need((i, tag) in self.pending and i not in NEW, (i, tag))
        c = self.pending.pop((i, tag))
        cap = c['capacity'][0]
        count = returned or len(expected)
        need(c['role'] == 'dependency' and c['denied'] is False, tag)
        need(c['initial'] == c['packet'] == digest(data) and len(data) == c['bytes_sent'], tag)
        need(c['result'] == count and count <= len(expected) <= cap, tag)
        need(c['payload'] == digest(expected) and c['prefix'] == digest(expected[:count])
             and c['output'] == digest(expected.ljust(cap, b'\0')), tag)

    def parent(self, ex, route, name, number, raw, expected, denied):
        _, plan, edit, endpoint, verify, editor = route
        i = plan if number == 1 else edit
        by_slot = {2: endpoint, 3: verify, 5: editor}
        calls = [] if expected == BAD else list(dependencies(ex, number))
        output = bytes(OUT)
        context = bytes(WORK-136)+q(3, number)+bytes(120)
        for k, invocation in enumerate(calls+[None], 1):
            tag = f'{name}-{i}-{k}'
            need((i, tag) in self.pending, tag)
            c = self.pending.pop((i, tag))
            need(c['sequence'] == k and c['fixture'] == name and c['capacity'][0] == OUT, tag)
            need(c['packet'] == digest(raw) and c['packet_bytes'] == len(raw)
                 and c['bytes_sent'] == len(raw)+OUT+WORK and c['prior_output'] == digest(output), tag)
            if k == 1:
                need(c['prior_state'] == digest(context) and c['initial'] == digest(raw+output+context), tag)
            if invocation is not None:
                slot, request, reply = invocation
                child = by_slot[slot]
                need(c['role'] == 'handoff' and c['denied'] is False and c['result'] == MORE, tag)
                need(c['output'] == digest(output) and c['child'] == child, tag)
                need(c['child_input'] == digest(request) and c['child_output'] == digest(reply), tag)
                self.helper(child, tag, request, reply)
            else:
                need(c['role'] == ('reject' if denied else 'positive') and c['denied'] is denied, tag)
                payload = b'' if expected == BAD else expected
                need(c['result'] == (BAD if expected == BAD else len(expected))
                     and c['payload'] == digest(payload) and c['output'] == digest(payload.ljust(OUT, b'\0')), tag)

    def trace(self, key, route, ex):
        prep, _, _, _, _, editor = route
        name = key+'-'+ex.name
        packet, unit, bundle, parsed, plan = packets(ex)
        self.helper(263, name, packet, unit, 64)
        self.helper(265, name, packet, bundle, 128)
        before = ex.before
        text = formatted(b'HEDRES01', before, 0, True)
        self.helper(editor, name, frame(b'HEDIT001', 1, len(before), 0, 0, 0)+before, text)
        self.helper(prep, name, frame(b'HBPIQ002', 1, len(unit), len(text), 0, 0, 0, 0)+unit+text, parsed, 64)
        self.parent(ex, route, name, 1, parsed[64:], plan, ex.stale)
        if ex.stale:
            return 'stale'
        apply = frame(b'HBACT001', 0, len(before), len(plan), 0, 0, 0, 0)+before+plan
        answer = result(ex)
        self.parent(ex, route, name, 4, apply, answer, ex.conflict)
        if ex.conflict:
            return 'conflict'
        after = answer[80:]
        lengths = len(before), len(after), len(plan)
        body = before+after+plan
        current, legacy = difference(ex, after)
        self.helper(262, name, frame(b'HBDFQ002', 0, *lengths, 0, 0, 0)+body, current, 64)
        self.helper(268, name, frame(b'HBDIFF01', *lengths, 0, 0, 0, 0)+body, legacy)
        if ex.name == 'insert':
            self.parent(ex, route, name+'-short', 1, parsed[64:-1], BAD, True)
            self.parent(ex, route, name+'-short', 4, apply[:-1], BAD, True)
        return 'rendered'


def audit(ledger, records):
    evidence = Audit(ledger, records)
    outcomes = {key: Counter(evidence.trace(key, route, ex) for ex in EXAMPLES)
                for key, route in ROUTES.items()}
    need(not evidence.pending and set(evidence.positive) == set(NEW), 'unconsumed evidence')
    return dict(indices=list(NEW), new_paths=len(NEW),
                distinct_new_sources=len({ledger[i]['source'] for i in NEW}),
                distinct_new_images=len({ledger[i]['output'] for i in NEW}),
                fresh_assemblies=2*len(records), positive_calls_by_index=evidence.positive,
                route_outcomes=outcomes, truncated=2*len(ROUTES), calls=sum(evidence.roles.values()),
                roles=evidence.roles, bytes_compared=evidence.total, vm_steps=evidence.steps,
                peak_steps=evidence.peak, events_sha256=OBSERVED)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--records', type=Path, required=True)
    parser.add_argument('--new-only', action='store_true')
    args = parser.parse_args()
    _, ledger = read(args.ledger, {LEDGER})
    _, records = read(args.records, {OBSERVED})
    summary = audit(ledger, records)
    if args.new_only:
        print(encode(r for r in records if r['index'] in NEW).decode(), end='')
    else:
        print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
