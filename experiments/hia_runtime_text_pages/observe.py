"""Check the fixed page fixtures, optionally running the reviewed originals."""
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
from pages import exercise

IDS = (349, 418, 419)
PORTABLE = '57e0e80d462c232c5e420a9461efee812a3ba147677ce6ced42ddaf52f890aa3'
CASES = '02b4818da88f2efddcf37a90641807f45642e451ececa08cb41e43628c07299d'
BEFORE = '368a88107f92e2b9220e6f6495bbf663b1a58fc458801d77298c2fd60b78c9fb'
AFTER = '20ab9d5d814996527224fa7b9db6ff23e41b98d6d713f535ccddf6455ebefb4b'
DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}


def receipts():
    result = json.loads(pin(HERE/'portable.json', PORTABLE))
    cases = {(c['index'], c['label']): c for c in result['calls']}
    need(len(cases) == len(result['calls']) == 51 and len(result['links']) == 5, 'references')
    return cases, result['links']


def check_frames(driver=None):
    # Layout-only mode evaluates independent references and their SHA-256s.
    # It never produces a native transcript.
    pending, links = receipts()

    def check(i, label, role, data, size, width, result, expected=b''):
        key = i, label
        v = pending.pop(key)
        reply = expected.ljust(size, b'\0')
        need(v['role'] == role and v['size'] == [len(data), size, width]
             and v['packet'] == digest(data) and v['result'] == result
             and len(reply) == size and digest(reply) == v['output'], ('layout', key))
        if driver is None:
            return reply
        n, out, work, row = driver.run(i, label, data, bytes(size), bytes(width), role)
        need(n == result and out == reply and digest(work) == v['state'], ('readback', key))
        need(row['steps'] == v['steps']+v['entries'], ('ticks', key))
        row.update(packet_bytes=len(data), v8_steps=v['steps'], entries=v['entries'])
        return out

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
             and sum(r['source'] == rows[i]['source'] for r in rows) == 1, ('original', i))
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
            for k in ('role', 'packet', 'result', 'output', 'state', 'entries'):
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
    need(not pending and len(credited) == 39 and counts == dict(positive=39, reject=8, control=4)
         and (ticks, size) == (4822932, 1066455), 'coverage')
    return dict(indices=list(IDS), roles=counts, calls=sum(counts.values()), vm_steps=ticks,
                bytes_compared=size, rows=12, cursor_links=len(links), portable=PORTABLE,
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
        print('51 frozen layouts and 5 cursor links verified. No native execution.')
