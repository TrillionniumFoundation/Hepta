"""Re-derive all independent expected outputs and check the frozen receipts offline."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from text_entries import OUT, WORK, BUDGET, catalog, digest, handoff, need, oracle, pinned

OBSERVED = '9067d812d591344b16eb6d5fbc0c28dd37ec8db21bc7b66b95ca11a823a3c018'
SUPPLEMENTAL = {394, 395, 647, 654, 777, 778}


def validate(remaining, ledger, groups, records):
    need([r['index'] for r in records] == sorted(groups), 'coverage')
    positives, negatives = Counter(), Counter()
    comparisons = steps = linked = 0
    accepted = set()
    for record in records:
        i = record['index']
        support = ledger[i]
        name, fixtures = groups[i]
        need(remaining[i]['path'] == record['path'] == support['path'], i)
        need(record['image'] == support['output'] == record['text']
             and record['source'] == support['source'] and record['core'] == support['core']
             and record['format'] == 'flat' and not support['elf'], (i, 'identity'))
        need(record['category'] == name and record['abi'] == {
            'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}, (i, 'ABI'))
        checks = record['checks']
        need([c['case'] for c in checks] == list(fixtures), (i, 'labels'))
        for c in checks:
            x = fixtures[c['case']]
            status, prefix = oracle(x)
            upstream = handoff(x)
            if upstream:
                parent = groups[upstream[0]][1][upstream[1]]
                need(c['from_case'] == list(upstream) and x.data.endswith(parent.expected), x.label)
                linked += 1
            else:
                need('from_case' not in c, x.label)
            need(c['initial'] == digest(x.data) and c['bytes_sent'] == len(x.data), x.label)
            need(c['denied'] is x.denied and c['symbol'] == 'f0' and c['result'] == status, x.label)
            need(c['oracle_bytes'] == len(prefix) and c['oracle_sha256'] == digest(prefix), x.label)
            need(c['output'] == digest(prefix.ljust(OUT, b'\0'))
                 and c['output_changed'] == len(prefix)-prefix.count(0), x.label)
            if prefix:
                need(c['prefix'] == digest(prefix[:status]), x.label)
            need(c['capacity'] == [OUT, WORK] and c['bytes_compared'] == OUT+WORK+4, x.label)
            need(0 < c['steps'] <= c['budget'] == BUDGET, x.label)
            comparisons += c['bytes_compared']
            steps += c['steps']
            if x.denied:
                negatives[name] += 1
            else:
                positives[name] += 1
                accepted.add((record['source'], c['initial']))

    primary = sorted(set(groups)-SUPPLEMENTAL)
    need(set(groups) >= SUPPLEMENTAL and set(primary).isdisjoint(SUPPLEMENTAL), 'scope')
    return dict(prior_inventory=len(remaining), paths=len(records),
                unique_sources=len({r['source'] for r in records}),
                supplementary_indices=sorted(SUPPLEMENTAL), primary_indices=primary,
                primary_unique_sources=len({ledger[i]['source'] for i in primary}),
                primary_positive_calls=sum(not x.denied for j in primary for x in groups[j][1].values()),
                primary_refusals=sum(x.denied for j in primary for x in groups[j][1].values()),
                linked_calls=linked,
                positive_calls=sum(positives.values()), refusals=sum(negatives.values()),
                unique_positive_source_input_pairs=len(accepted),
                positive_by_group=positives, refused_by_group=negatives, compared_bytes=comparisons,
                paired_vm_steps=steps, records_sha256=OBSERVED)


def main():
    parser = ArgumentParser(description=__doc__)
    for arg in ('ledger', 'prior', 'records'):
        parser.add_argument('--'+arg, type=Path, required=True)
    parser.add_argument('--primary', action='store_true', help='emit only non-overlapping paths')
    args = parser.parse_args()
    resources = catalog(args.prior, args.ledger)
    events = list(map(json.loads, pinned(args.records, OBSERVED).splitlines()))
    summary = validate(*resources, events)
    if args.primary:
        for row in events:
            if row['index'] in summary['primary_indices']:
                print(json.dumps(row, sort_keys=True, separators=(',', ':')))
    else:
        print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
