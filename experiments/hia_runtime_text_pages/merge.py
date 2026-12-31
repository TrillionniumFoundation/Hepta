"""Extend the pinned Runtime inventory only after two matching measured trials."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import observe as current
from catalog import EXP, digest, inventory, lines, load_refs, need, pin
import review as linux


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ('runtime', 'work', 'first', 'second', 'destination'):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    ledger = a.work/'ledger.jsonl'
    sources = inventory(ledger)
    current.check_frames()
    data = a.first.read_bytes()
    need(not a.first.samefile(a.second) and data == a.second.read_bytes(), 'repeat')
    rows = lines(data)
    summary = current.audit(sources, rows)
    for i, field, value in ((349, 'packet', '0'*64), (418, 'role', 'reject'),
                            (419, 'steps', 1), (419, 'output', '0'*64), (349, 'state', '0'*64)):
        changed = deepcopy(rows)
        changed[current.IDS.index(i)]['checks'][0][field] = value
        try:
            current.audit(sources, changed)
        except ValueError:
            continue
        raise ValueError(('unrejected difference', i, field))

    # Validate the previous measurement before treating its two credits as a base.
    prev = a.work/'result'
    old = prev/'events.jsonl'
    previous = old.read_bytes()
    need(previous == (a.work/'events-1.jsonl').read_bytes() == (a.work/'events-2.jsonl').read_bytes(),
         'previous transcripts')
    pin(prev/'remaining.jsonl', current.BEFORE)
    linux.audit(lines(previous), sources, load_refs(a.runtime))
    old_stamp, stamp = digest(previous), digest(data)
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
                           batch=batches+[(old_stamp, old), (stamp, a.first)])
    counts, gap = merger.cumulative(opts)
    last = counts['batches'][-1]
    need(last['before'] == 334 and last['after'] == 331 and last['added'] == list(current.IDS)
         and counts['remaining_sha256'] == current.AFTER, 'cumulative inventory')
    summary.update(events_sha256=stamp, prior_events_sha256=old_stamp,
                   remaining_sha256=current.AFTER, including_business=counts['including_business'])
    a.destination.mkdir(mode=0o700)
    for name, value in [('events.jsonl', data), ('inventory.json', linux.pretty(counts)),
                        ('remaining.jsonl', merger.encode(gap)), ('summary.json', linux.pretty(summary))]:
        with (a.destination/name).open('xb') as stream:
            stream.write(value)
    print(linux.pretty(summary).decode(), end='')


if __name__ == '__main__':
    main()
