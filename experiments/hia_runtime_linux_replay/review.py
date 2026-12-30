"""Replay-independent receipt checks and cumulative accounting. No native execution."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
import json
import re
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import EXP, IDS, LITERALS, NEW, AFTER, REFERENCES, digest, inventory, load_refs
from catalog import need, pin, references, role, lines

ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
CALLS = dict(positive=24, dependency=58, control=35, reject=29)


def audit(records, inventory_rows, refs):
    need([row['index'] for row in records] == list(IDS), 'measured paths')
    expected = references(refs)
    totals, positive = Counter(), Counter()
    sent = received = ticks = 0
    packets = set()
    for row in records:
        i = row['index']
        src = inventory_rows[i]
        need(all(row[k] == src[k] for k in ('path', 'source', 'core'))
             and row['image'] == row['text'] == src['output'], ('identity', i))
        need(row['header'] == '' and row['format'] == 'flat' and row['abi'] == ABI
             and row['assemblies'] == 2, ('ABI', i))
        if i not in LITERALS:
            need(len({c['adapter'] for c in row['checks']}) == 1, ('adapter', i))
        for c in row['checks']:
            key = i, c['case']
            need(key in expected, ('duplicate or unknown', key))
            v = expected.pop(key)
            want = role(v['role'])
            need(c['kind'] == v['role'] and c['role'] == want and c['symbol'] == 'f0'
                 and c['denied'] is (want == 'reject'), ('kind', key))
            need(c['packet'] == v['packet'] and c['result'] == v['result']
                 and c['output'] == v['output'], ('wire', key))
            if v.get('pages') is None:
                need(c['state'] == v['state'] and 'pages' not in c, ('state', key))
            else:
                need(c['pages'] == v['pages'] and c['sparse_state'] == v['state'], ('pages', key))
            need(c['steps'] == v['steps'] + v['entries'] and c['v8_steps'] == v['steps']
                 and c['entries'] == v['entries'] and 0 < c['steps'] <= c['budget'] == 3000000,
                 ('budget', key))
            for name in ('initial', 'readback', 'adapter', 'state', 'init'):
                need(re.fullmatch('[a-f0-9]{64}', c[name]), (name, key))
            n, out, work = v['size']
            need([c['packet_bytes'], *c['capacity']] == [n, out, work], ('extent', key))
            initial = bytes([90 if i in LITERALS or i == 615 else 0])*out
            need(c['start'] == digest(initial), ('initial output', key))
            if 'init' in v:
                start = v['init']
            elif i in LITERALS:
                start = digest(bytes([60])*work)
            else:
                start = zero_stamp(work)
            need(c['init'] == start, ('initial state', key))
            if i in LITERALS:
                count_in, count_out = n+out+work, out+work+4
            else:
                count_in = count_out = 96+n+out+work
            need(c['bytes_sent'] == count_in and c['bytes_compared'] == count_out, ('count', key))
            sent += count_in
            received += count_out
            ticks += c['steps']
            totals[want] += 1
            if want == 'positive':
                need(i in NEW and n > 0 and c['result'] == 192, ('projection', key))
                positive[i] += 1
                packets.add((i, v['packet']))
    need(not expected and totals == CALLS and positive == {529: 12, 535: 12}
         and len(packets) == 24, 'calls')
    need((sent, received, ticks) == (2723665365, 2723665405, 14600057), 'totals')
    return dict(indices=list(IDS), new_paths=sorted(NEW), calls=sum(totals.values()),
                roles=totals, bytes_sent=sent, bytes_compared=received, vm_steps=ticks,
                assemblies=2*len(records), references={k: h for k, (_, h) in REFERENCES.items()},
                generated_payloads_executed=False)


@lru_cache(maxsize=32)
def zero_stamp(size):
    return digest(bytes(size))


def negative_tests(rows, inventory_rows, refs):
    for i, field, bad in ((529, 'role', 'dependency'), (535, 'output', '0'*64),
                          (535, 'sparse_state', '0'*64), (540, 'init', '0'*64),
                          (328, 'role', 'positive'), (615, 'role', 'positive'),
                          (623, 'bytes_compared', 0), (537, 'steps', 0),
                          (536, 'packet', '0'*64), (539, 'capacity', [16, 1])):
        changed = deepcopy(rows)
        changed[IDS.index(i)]['checks'][0][field] = bad
        try:
            audit(changed, inventory_rows, refs)
        except ValueError:
            continue
        raise ValueError(('unrejected change', i, field))


def load(relative, stamp):
    path = EXP/relative
    pin(path, stamp)
    return SimpleNamespace(**runpy.run_path(str(path)))


def cumulative(ledger, records, stamp):
    prior = load('hia_runtime_edit_body/cumulative.py',
                 '6b598120f1868e46665831538b21c98cd735631fa8f45b486d573850c1402e36')
    packing = load('hia_runtime_memory_packing/continue_ledger.py',
                   '13405b017636f127006edd8ab64dc964c6152dc8e0ceda3e419266f4eef99d32')
    merger = load('hia_runtime_batch_text/receipt_ledger.py', prior.SCRIPT)
    business = EXP/'hia_runtime_business_examples'
    batches = [(h, EXP/name/'events.jsonl') for name, h in prior.BATCHES + packing.ADDED]
    args = SimpleNamespace(ledger=ledger, base=business/'remaining.jsonl',
                           business=business/'events.jsonl',
                           text=EXP/'hia_runtime_text_entries/events.jsonl',
                           array=EXP/'hia_runtime_array_entries/events.jsonl',
                           batch=batches + [(stamp, records)])
    inventory_data, gap = merger.cumulative(args)
    last = inventory_data['batches'][-1]
    need(last['before'] == 336 and last['after'] == 334 and last['added'] == sorted(NEW)
         and last['excluded'] == sorted(set(IDS)-NEW), 'accounting')
    encoded = merger.encode(gap)
    need(digest(encoded) == inventory_data['remaining_sha256'] == AFTER, 'remaining')
    return inventory_data, encoded


def pretty(obj):
    return (json.dumps(obj, indent=2, sort_keys=True)+'\n').encode()


def main():
    parser = ArgumentParser(description=__doc__)
    for key in ('ledger', 'references', 'records', 'repeat'):
        parser.add_argument('--'+key, required=True, type=Path)
    parser.add_argument('--destination', type=Path, required=True)
    args = parser.parse_args()
    data = args.records.read_bytes()
    need(args.records.stat().st_ino != args.repeat.stat().st_ino and
         data == args.repeat.read_bytes(), 'two distinct matching transcripts')
    rows = lines(data)
    inputs = inventory(args.ledger)
    refs = load_refs(args.references)
    facts = audit(rows, inputs, refs)
    negative_tests(rows, inputs, refs)
    stamp = digest(data)
    counts, gap = cumulative(args.ledger, args.records, stamp)
    facts.update(events_sha256=stamp, remaining_sha256=AFTER, including_business=counts['including_business'])
    out = args.destination
    out.mkdir(mode=0o700)
    for name, raw in [('events.jsonl', data), ('summary.json', pretty(facts)),
                      ('inventory.json', pretty(counts)), ('remaining.jsonl', gap)]:
        with (out/name).open('xb') as f:
            f.write(raw)
    print(pretty(facts).decode(), end='')


if __name__ == '__main__':
    main()
