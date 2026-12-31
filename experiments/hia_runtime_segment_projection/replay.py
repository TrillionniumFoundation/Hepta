"""Compare fixed text and segmented projections. Never load or dispatch data produced by a fixture."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from struct import pack
from hashlib import sha256
from functools import cache
from types import SimpleNamespace
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'hia_runtime_linux_replay')]
from catalog import digest, pin, need, inventory, ROOT, EXP, lines

from segment_math import IDS, examples

PORTABLE = 'c731a1d00adb02e90e8f559537cce41ee2059d8d2a9028ab111a9ab145bd8069'
SCRIPT = '77e9435bde8215e4c1f405a097bff0262f56d6ce18d9d8ef25a6ec10e070f814'
ORACLE = '4f7765ce36c562897358b2ea37df9ed8cfab08112e4f8dff5b95ce5d1bcfd1c5'
BEFORE = '41473be04bd4aa79dd38df10773e70c6610497f61034ae450f1251adc9eec6ab'
AFTER = '6862dc2cd3f81728ec0e313bf1cd27ea7a7f8f488b7aa6d46aff66c2c063a30b'
DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
SOURCES = 'd547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}


def transport(frame, output, state, code=0):
    h = sha256(pack('<IIQQQ', code, 0x5aa5544a, len(frame), len(output), len(state)))
    guard = b'HIA-array-guard!'
    for blob in (frame, output, state):
        h.update(guard)
        h.update(blob)
    h.update(guard)
    return h.hexdigest()


@cache
def receipts():
    pin(HERE/'cases.mjs', SCRIPT)
    pin(HERE/'segment_math.py', ORACLE)
    payload = json.loads(pin(HERE/'portable.json', PORTABLE))
    records = []
    for row, raw, output, state, work in examples(payload):
        label, i = row['label'], row['index']
        need(row['output'] == digest(output) and row['state'] == digest(state)
             and row['scratch'] == digest(work), ('arrays', i, label))
        need(row['initial'] == transport(raw, bytes(len(output)), work)
             and row['readback'] == transport(raw, output, state, row['result']), ('wire', i, label))
        need(0 < row['steps']+row['entries'] <= 3000000, ('steps', i, label))
        records.append((row, raw, output, state, work))
    need(len(records) == 132, 'matrix')
    return records


def transit(driver):
    for item, raw, expected, memory, work in receipts():
        i, label = item['index'], item['label']
        actual, output, state, row = driver.run(i, label, raw, bytes(len(expected)),
                                                work, item['role'])
        need(actual == item['result'] and output == expected and state == memory, (i, label))
        need(row['steps'] == item['steps']+item['entries'], ('ticks', i, label))
        row.update(packet_bytes=len(raw), v8_steps=item['steps'], entries=item['entries'],
                   scratch=digest(work))


def preflight(runtime):
    sources = lines(pin(EXP/'hia_runtime_corpus/sources.jsonl', SOURCES))
    for i in IDS:
        relative, stamp, route = sources[i]
        path = runtime/relative
        need(route == ('bounded' if i == 168 else 'plain') and not path.is_symlink()
             and path.resolve(strict=True).is_relative_to(runtime), i)
        pin(path, stamp)
    receipts()


def native(work, scratch):
    args = SimpleNamespace(root=ROOT, runtime=work/'originals', ledger=work/'ledger.jsonl',
           compiler=work/'build/cold/nominal/g3/hia-complete', dispatch=work/'build/hia-linux-x86_64/hia',
           scratch=scratch, first=EXP/'hia_runtime_entries', second=EXP/'hia_runtime_entry_batch',
           part=0, of=1)
    rows = inventory(args.ledger)
    for i in IDS:
        need(rows[i]['route'] == ('bounded' if i == 168 else 'plain') and not rows[i]['elf']
             and [j for j, row in enumerate(rows) if row['source'] == rows[i]['source']] == [i], ('original', i))
    source = EXP/'hia_runtime_large_arrays/large.py'
    pin(source, DRIVER)
    module = SimpleNamespace(**runpy.run_path(str(source)))
    base = EXP/'hia_runtime_business_examples'
    pin(base/'business.py', module.BASE)
    sys.path.insert(0, str(base))
    import business as biz
    with biz.setup(args):
        driver = module.Driver(biz.base, rows, IDS)
        transit(driver)
        records = [dict(driver.objects[i].report(), assemblies=2) for i in IDS]
        audit(rows, records)
        for record in records:
            print(json.dumps(record, sort_keys=True, separators=(',', ':')))


def audit(rows, records):
    pending = {(c['index'], c['label']): c for c, *_ in receipts()}
    need([r['index'] for r in records] == list(IDS), 'indices')
    ticks = size = 0
    counts, credited = Counter(), set()
    for row in records:
        i = row['index']
        src = rows[i]
        need(all(row[k] == src[k] for k in ('path', 'source', 'core'))
             and row['image'] == row['text'] == src['output'], ('identity', i))
        need(row['header'] == ('48425231' if i == 168 else '')
             and row['format'] == 'flat' and row['abi'] == ABI
             and row['assemblies'] == 2 and len({c['adapter'] for c in row['checks']}) == 1, i)
        for c in row['checks']:
            key = i, c['case']
            need(key in pending, key)
            v = pending.pop(key)
            for k in ('role', 'packet', 'result', 'output', 'state', 'scratch', 'entries', 'initial', 'readback'):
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
                credited.add((i, c['packet'], c['scratch']))
    need(not pending and len(credited) == 93
         and counts == dict(positive=93, control=5, reject=34)
         and (ticks, size) == (500875, 6343201), 'coverage')
    need({i for i, _, _ in credited} == set(IDS)-{615}, 'strict role accounting')
    return dict(indices=list(IDS), roles=counts, calls=sum(counts.values()), vm_steps=ticks,
                bytes_compared=size, routes=8, distinct_sources=8, portable=PORTABLE,
                measured_paths=9, controls_only=[615],
                external_actions=False)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('--work', type=Path)
    parser.add_argument('--scratch', type=Path)
    args = parser.parse_args()
    need((args.work is None) == (args.scratch is None), 'both paths required')
    preflight(args.runtime.resolve(strict=True))
    if args.work:
        native(args.work.resolve(strict=True), args.scratch.resolve(strict=True))
    else:
        print('132 static array tests verified. No native execution.')
