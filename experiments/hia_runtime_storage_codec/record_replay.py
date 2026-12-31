"""Check the fixed storage codec fixtures, optionally running the reviewed originals."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
LINUX = HERE.parent/'hia_runtime_linux_replay'
sys.path[:0] = [str(HERE), str(LINUX)]
from catalog import digest, pin, need, inventory, ROOT, EXP, lines
from storage import exercise

IDS = (275, 512, 517)
PORTABLE = '5d5ef883ffc49039e1cac9beff0812292f94420a2047cd19706f4f4f701e7a83'
CASES = '3ff900db6d5247596b78d678c565f0066e6456c74ebdff8c9789c473360337e0'
BEFORE = 'add002c216544707483d62c77ea6f771ec1176cddcb95b1703c90603a454fc7f'
AFTER = 'c4a8aa2c49f47999a103607d84b6dc47bd31553dc11247c0060ca3d526ce6f6a'
DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}


def receipts():
    result = json.loads(pin(HERE/'portable.json', PORTABLE))
    cases = {(c['index'], c['label']): c for c in result['calls']}
    need(len(cases) == len(result['calls']) == 30 and len(result['links']) == 3, 'references')
    return cases, result['links']


def check_frames(driver=None):
    # Layout-only mode evaluates independent references and their SHA-256s.
    # It never produces a native transcript.
    pending, links = receipts()

    def check(i, label, role, data, size, state, result, expected=b''):
        key = i, label
        v = pending.pop(key)
        if state is None:
            need(driver is None and i == 512, 'missing state outside preflight')
            width = 4 << 20
        else:
            initial = bytes(state)
            width = len(initial)
            need(digest(initial) == v['scratch'], ('input state', key))
        reply = expected.ljust(size, b'\0')
        need(v['role'] == role and v['size'] == [len(data), size, width]
             and v['packet'] == digest(data) and v['result'] == result
             and len(reply) == size and digest(reply) == v['output'], ('layout', key))
        if driver is None:
            return reply, None
        # Native path always uses the actual updated VM state, byte-checked
        # against Linux. It never copies in a recorded callback.
        n, out, work, row = driver.run(i, label, data, bytes(size), initial, role)
        need(n == result and out == reply and digest(work) == v['state'], ('readback', key))
        need(row['steps'] == v['steps']+v['entries'], ('ticks', key))
        row.update(packet_bytes=len(data), v8_steps=v['steps'], entries=v['entries'], scratch=digest(initial))
        return out, work

    exercise(check, json.loads(pin(HERE/'records.json', CASES)), links)
    need(not pending, 'unobserved cases')


def native(work, scratch):
    args = SimpleNamespace(root=ROOT, runtime=work/'originals', ledger=work/'ledger.jsonl',
           compiler=work/'build/cold/nominal/g3/hia-complete', dispatch=work/'build/hia-linux-x86_64/hia',
           scratch=scratch, first=EXP/'hia_runtime_entries', second=EXP/'hia_runtime_entry_batch',
           part=0, of=1)
    rows = inventory(args.ledger)
    for i in IDS:
        need(rows[i]['route'] == 'plain' and not rows[i]['elf']
             and [j for j, row in enumerate(rows) if row['source'] == rows[i]['source']] ==
             ([275, 627, 633, 638, 648, 655, 674, 681, 736, 757] if i == 275 else [i]), ('original', i))
    source = EXP/'hia_runtime_large_arrays/large.py'
    pin(source, DRIVER)
    module = SimpleNamespace(**runpy.run_path(str(source)))
    base = EXP/'hia_runtime_business_examples'
    pin(base/'business.py', module.BASE)
    sys.path.insert(0, str(base))
    import business as biz
    with biz.setup(args):
        driver = module.Driver(biz.base, rows, IDS)
        check_frames(driver)
        records = [dict(driver.objects[i].report(), assemblies=2) for i in IDS]
        audit(rows, records)
        for record in records:
            print(json.dumps(record, sort_keys=True, separators=(',', ':')))


def audit(rows, records):
    pending, links = receipts()
    need([r['index'] for r in records] == list(IDS), 'indices')
    ticks = size = 0
    counts, credited = Counter(), set()
    for row in records:
        i = row['index']
        src = rows[i]
        need(all(row[k] == src[k] for k in ('path', 'source', 'core'))
             and row['image'] == row['text'] == src['output'], ('identity', i))
        need(row['header'] == '' and row['format'] == 'flat' and row['abi'] == ABI
             and row['assemblies'] == 2 and len({c['adapter'] for c in row['checks']}) == 1, i)
        for c in row['checks']:
            key = i, c['case']
            need(key in pending, key)
            v = pending.pop(key)
            for k in ('role', 'packet', 'result', 'output', 'state', 'scratch', 'entries'):
                need(c[k] == v[k], (k, key))
            need(c['symbol'] == 'f0' and c['denied'] is (v['role']=='reject'), ('ABI', key))
            need(c['v8_steps'] == v['steps'] and c['steps'] == v['steps']+v['entries']
                 and 0 < c['steps'] <= c['budget'] == 3000000, ('budget', key))
            need([c['packet_bytes'], *c['capacity']] == v['size']
                 and c['bytes_sent'] == c['bytes_compared'] == 96+sum(v['size']), ('size', key))
            ticks += c['steps']
            size += c['bytes_compared']
            counts[v['role']] += 1
            if v['role'] == 'positive':
                need(v['size'][0] > 0 and 0 < c['result'] <= c['capacity'][0], ('empty', key))
                credited.add((i, c['packet']))
    need(not pending and len(credited) == 3
         and counts == dict(positive=3, handoff=10, dependency=13, reject=3, control=1)
         and (ticks, size) == (983206, 86052370), 'coverage')
    return dict(indices=list(IDS), roles=counts, calls=sum(counts.values()), vm_steps=ticks,
                bytes_compared=size, rows=4, payload_links=len(links), portable=PORTABLE,
                external_actions=False)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path)
    parser.add_argument('--scratch', type=Path)
    args = parser.parse_args()
    need((args.work is None) == (args.scratch is None), 'both paths required')
    check_frames()
    if args.work:
        native(args.work.resolve(strict=True), args.scratch.resolve(strict=True))
    else:
        print('30 frozen layouts and 3 payload links verified. No native execution.')
