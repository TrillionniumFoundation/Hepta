"""Check the fixed record view fixtures, optionally running the reviewed originals."""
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
from record import exercise

IDS = (374, 380, 382, 462, 468, 542, 544)
PORTABLE = 'eebe78558c1fe43b4d8501c8dd92a608ce1b9e9d7f3d9c0dccec872e3f7a82c5'
CASES = '552c2d1959d649ea65b1eba9652852bdd7a0cb5476a346bd1028a472b2e447f3'
BEFORE = '295cc0edb6ca832036a194e4cea10c62c5cf99d462aeb9fe943051216880224e'
AFTER = 'a1969dcea2c577a8ea48dcefc2c5add47b7839c883233eee76cc93e7e208d71f'
DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}


def receipts():
    result = json.loads(pin(HERE/'portable.json', PORTABLE))
    cases = {(c['index'], c['label']): c for c in result['calls']}
    need(len(cases) == len(result['calls']) == 60 and len(result['links']) == 4, 'references')
    return cases, result['links']


def check_frames(driver=None):
    # Layout-only mode evaluates independent references and their SHA-256s.
    # It never produces a native transcript.
    pending, links = receipts()

    def check(i, label, role, data, size, state, result, expected=b''):
        key = i, label
        v = pending.pop(key)
        initial = bytes(state)
        width = len(initial)
        need(digest(initial) == v['scratch'], ('input state', key))
        reply = expected.ljust(size, b'\0')
        need(v['role'] == role and v['size'] == [len(data), size, width]
             and v['packet'] == digest(data) and v['result'] == result
             and len(reply) == size and digest(reply) == v['output'], ('layout', key))
        if driver is None:
            # For the layout preflight only, restore the interpreter's returned
            # data blocks so the next dependency request can be checked.
            if role != 'handoff':
                return reply, None
            payload = bytearray(width)
            for lo, hex_data in v['spans']:
                block = bytes.fromhex(hex_data)
                need(0 <= lo < lo+len(block) <= width, 'position')
                payload[lo:lo+len(block)] = block
            need(digest(payload) == v['state'], ('frozen callback state', key))
            return reply, payload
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
             ([544, 771] if i == 544 else [i]), ('original', i))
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
    need(not pending and len(credited) == 13
         and counts == dict(positive=13, handoff=13, dependency=17, reject=6, control=11)
         and (ticks, size) == (4204602, 7774367), 'coverage')
    return dict(indices=list(IDS), roles=counts, calls=sum(counts.values()), vm_steps=ticks,
                bytes_compared=size, rows=4, body_links=len(links), portable=PORTABLE,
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
        print('60 frozen layouts and 4 body links verified. No native execution.')
