"""Check native record identities and compare the portable V8 observations."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import PORTABLE, read, fixed, adapter
from samples import IDS, need

OBSERVED = '90f7af39f3a6ce8ed81a7bf76fd53f0ebf6bea22b545ff0a66672af0bde915e8'


def audit(records, ledger, portable):
    expected = {(r['index'], r['label']): r for r in portable}
    need(len(expected) == len(portable) == 63, 'portable list')
    need([r['index'] for r in records] == list(IDS), 'native paths')
    driver = adapter()
    roles, positive, samples = Counter(), Counter(), set()
    size = steps = peak = equal_steps = extended = 0
    for r in records:
        i = r['index']
        pinned = ledger[i]
        need(r['path'] == pinned['path'] and r['source'] == pinned['source']
             and r['core'] == pinned['core'] and r['image'] == r['text'] == pinned['output'], i)
        need(r['abi'] == driver.ABI and r['assemblies'] == 2 and r['format'] == 'flat', i)
        need(len({c['adapter'] for c in r['checks']}) == 1, i)
        for c in r['checks']:
            key = i, c['case']
            need(key in expected, ('unexpected', key))
            v = expected.pop(key)
            for field in ('packet', 'role', 'result', 'budget', 'output', 'state', 'start', 'init'):
                need(c[field] == v[field], (field, key))
            need(c['symbol'] == 'f0' and c['denied'] is (v['role'] == 'reject'), ('kind', key))
            need(c['capacity'] == v['size'][1:], ('extent', key))
            need(c['bytes_sent'] == c['bytes_compared'] == 96+sum(v['size']), ('traffic', key))
            need(c['portable_steps'] == v['steps'] and 0 < c['steps'] <= c['budget'], ('steps', key))
            equal_steps += c['steps'] == v['steps']
            steps += c['steps']
            peak = max(peak, c['steps'])
            extended += c['steps'] > 3000000
            size += c['bytes_compared']
            roles[v['role']] += 1
            if v['role'] == 'positive':
                samples.add((i, v['packet']))
                positive[i] += 1
    need(not expected and len(samples) == sum(positive.values()), 'coverage')
    need(set(positive) == set(IDS) and min(positive.values()) >= 2, 'positive paths')
    return dict(indices=list(IDS), new_paths=len(IDS), distinct_positive_packets=len(samples),
                distinct_new_sources=len({ledger[i]['source'] for i in IDS}),
                distinct_new_images=len({ledger[i]['output'] for i in IDS}),
                calls=sum(roles.values()), roles=roles, positive_calls_by_index=positive,
                self_contained=list(IDS), terminal_with_memory_callbacks=[], dependencies=[],
                historical_test_fixture=[774], self_contained_positive_calls=roles['positive'],
                terminal_callback_calls=0, fresh_assemblies=2*len(IDS), max_workspace=4096,
                portable_equal_steps=equal_steps, vm_steps=steps, extended_calls=extended,
                peak_steps=peak, bytes_compared=size, packed_images_executed=False,
                events_sha256=OBSERVED, portable_sha256=PORTABLE)


def main():
    parser = ArgumentParser(description=__doc__)
    for arg in ('records', 'portable', 'ledger', 'prior'):
        parser.add_argument('--'+arg, type=Path, required=True)
    args = parser.parse_args()
    facts = audit(read(args.records, OBSERVED), fixed(args.ledger, args.prior),
                  read(args.portable, PORTABLE))
    print(json.dumps(facts, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
