"""Extend the pinned Runtime inventory only after two matching measured trials."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as current
from catalog import EXP, digest, inventory, lines, need, pin
import review as linux


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ('runtime', 'work', 'suite', 'text', 'public', 'state', 'archive', 'wire', 'numeric', 'segment', 'first', 'second', 'destination'):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    ledger = a.work/'ledger.jsonl'
    sources = inventory(ledger)
    current.preflight(a.runtime.resolve(strict=True))
    data = a.first.read_bytes()
    need(not a.first.samefile(a.second) and data == a.second.read_bytes(), 'repeat')
    rows = lines(data)
    summary = current.audit(sources, rows)
    for i, field, value in ((182, 'packet', '0'*64), (184, 'role', 'reject'),
                            (189, 'steps', 1), (191, 'output', '0'*64),
                            (207, 'readback', '0'*64), (208, 'state', '0'*64),
                            (210, 'scratch', '0'*64), (212, 'initial', '0'*64),
                            (214, 'entries', -1), (463, 'result', 0),
                            (470, 'symbol', 'f1')):
        changed = deepcopy(rows)
        changed[current.IDS.index(i)]['checks'][0][field] = value
        try:
            current.audit(sources, changed)
        except ValueError:
            continue
        raise ValueError(('unrejected difference', i, field))

    # run.sh has just revalidated segment_projection and prior increments in a new directory.
    stages = []
    for stage in (a.work, *(a.suite/name for name in ('pages', 'codec', 'view', 'catalog', 'storage')), a.text, a.public, a.state, a.archive, a.wire, a.numeric, a.segment):
        frame = stage/'result/events.jsonl'
        payload = frame.read_bytes()
        need(payload == (stage/'events-1.jsonl').read_bytes() == (stage/'events-2.jsonl').read_bytes(),
             'previous transcripts')
        stages.append((digest(payload), frame))
    pin(a.segment/'result/remaining.jsonl', current.BEFORE)
    stamp = digest(data)
    prior = linux.load('hia_runtime_edit_body/cumulative.py',
                       '6b598120f1868e46665831538b21c98cd735631fa8f45b486d573850c1402e36')
    packing = linux.load('hia_runtime_memory_packing/continue_ledger.py',
                         '13405b017636f127006edd8ab64dc964c6152dc8e0ceda3e419266f4eef99d32')
    merger = linux.load('hia_runtime_batch_text/receipt_ledger.py', prior.SCRIPT)
    business = EXP/'hia_runtime_business_examples'
    batches = [(h, EXP/name/'events.jsonl') for name, h in prior.BATCHES+packing.ADDED]
    opts = SimpleNamespace(ledger=ledger, base=business/'remaining.jsonl',
                           business=business/'events.jsonl',
                           text=EXP/'hia_runtime_text_entries/events.jsonl',
                           array=EXP/'hia_runtime_array_entries/events.jsonl',
                           batch=batches+stages+[(stamp, a.first)])
    counts, gap = merger.cumulative(opts)
    last = counts['batches'][-1]
    need(last['before'] == 268 and last['after'] == 260
         and last['added'] == list(current.GATES) and last['excluded'] == list(current.SUPPORT)
         and counts['remaining_sha256'] == current.AFTER, 'cumulative inventory')
    summary.update(events_sha256=stamp, prior_events_sha256=stages[-1][0],
                   remaining_sha256=current.AFTER, including_business=counts['including_business'])
    a.destination.mkdir(mode=0o700)
    for name, value in [('events.jsonl', data), ('inventory.json', linux.pretty(counts)),
                        ('remaining.jsonl', merger.encode(gap)), ('summary.json', linux.pretty(summary))]:
        with (a.destination/name).open('xb') as stream:
            stream.write(value)
    print(linux.pretty(summary).decode(), end='')


if __name__ == '__main__':
    main()
