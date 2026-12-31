"""Review two ABI replays without adding entries to the nonempty ledger."""
from copy import deepcopy
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contracts import build, check, CONTRACTS, GAP, digest, encode, inventory, lines, need, pin, witness


def controls(plan, rows, sources):
    # Each change is made to an in-memory transcript only.
    for i, key in ((1, 'exit_status'), (11, 'words'), (40, 'initial'), (91, 'steps'),
                   (114, 'status'), (328, 'output'), (391, 'state'), (405, 'denied'),
                   (436, 'packet_bytes'), (623, 'capacity')):
        changed = deepcopy(rows)
        c = changed[plan.ids.index(i)]['checks'][0]
        c[key] = None
        try:
            check(plan, changed, sources)
        except ValueError:
            continue
        raise ValueError(('accepted altered record', i, key))


def main():
    runtime, work, previous, first, second, output = map(Path, sys.argv[1:])
    plan = build(runtime)
    sources = inventory(work/'ledger.jsonl')
    events = first.read_bytes()
    need(not first.samefile(second) and events == second.read_bytes(), 'repeat')
    rows = lines(events)
    need(encode(rows) == events, 'canonical rows')
    summary = check(plan, rows, sources)
    controls(plan, rows, sources)
    gap = pin(previous/'remaining.jsonl', GAP)
    need(gap == encode(plan.gap), 'prior inventory')
    state, paths = 0, []
    for r in rows:
        i = r['index']
        k, prior = plan.kind[i], plan.selected[i]
        rec = dict(index=i, path=r['path'], source=r['source'], image=r['image'], abi_class=k,
                   old_group=prior['group'], first_source=prior['first'], calls=len(r['checks']))
        if k == 'state':
            rec['witnesses'] = [c['case'] for c in r['checks'] if witness(c)]
            need(rec['witnesses'], ('no state transition', i))
            state += len(rec['witnesses'])
        paths.append(rec)
    need(len(plan.readers)+len(paths) == len(plan.gap) and
         {r['index'] for r in plan.readers+paths} == {r['index'] for r in plan.gap}, 'partition')
    size = sum(96+c['packet_bytes']+sum(c['capacity']) for row in rows if row['index'] in plan.expected
               for c in row['checks'])
    need(size == 601861713, 'guarded bytes per round')
    summary.update(events_sha256=digest(events), previous_events_sha256=digest((previous/'events.jsonl').read_bytes()),
                   ordered_contracts_sha256=CONTRACTS, repeated_rounds=2, state_witnesses=state,
                   guarded_frame_bytes_per_round=size, control_mutations=10, abi_outstanding=0,
                   scope='fixed ABI examples only, no descriptor dispatch')
    output.mkdir(mode=0o700)
    payloads = {'paths.jsonl': encode(paths), 'events.jsonl': events, 'remaining.jsonl': gap,
                'byte-readers.jsonl': encode(plan.readers),
                'summary.json': (json.dumps(summary, sort_keys=True, indent=2)+'\n').encode()}
    for name, value in payloads.items():
        with (output/name).open('xb') as dest:
            dest.write(value)
    print(payloads['summary.json'].decode(), end='')


if __name__ == '__main__':
    main()
