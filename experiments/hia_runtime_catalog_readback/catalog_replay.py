"""Check the fixed catalog fixtures, optionally running the reviewed originals."""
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
from static_catalog import exercise, NAMES, WIDTH

IDS = (483, 531, 536, 537)
PORTABLE = '89ef1142c6e4838ecdb363e2604e628a59d40468ff462d3c4066fecb61eb4f56'
CASES = 'ea52f293e45f35ca27034572878ff006cd75786681cc78d94d0882e162394886'
BEFORE = 'a1969dcea2c577a8ea48dcefc2c5add47b7839c883233eee76cc93e7e208d71f'
AFTER = 'add002c216544707483d62c77ea6f771ec1176cddcb95b1703c90603a454fc7f'
DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}


def receipts():
    result = json.loads(pin(HERE/'portable.json', PORTABLE))
    cases = {(c['index'], c['label']): c for c in result['calls']}
    need(len(cases) == len(result['calls']) == 23 and len(result['links']) == 4
         and result['names'] == NAMES, 'references')
    return cases, result['links']


def sparse(state):
    # Full dense VM vs native comparison has already taken place.
    # Compare every nonzero page with the compact V8 reference.
    need(len(state) in (WIDTH, WIDTH-1), 'extent')
    pages = []
    zero = bytes(4096)
    for pos in range(0, len(state), 4096):
        data = state[pos:pos+4096]
        if data != zero[:len(data)]:
            pages.append([pos//4096, digest(data)])
    raw = json.dumps([len(state), pages], separators=(',', ':')).encode()
    return len(pages), digest(raw)


def check_frames(runtime, driver=None):
    pending, links = receipts()

    def check(i, label, role, data, size, initial, result, expected=b''):
        key = i, label
        v = pending.pop(key)
        reply = expected.ljust(size, b'\0')
        if i == 483:
            need(type(initial) is int and initial in (WIDTH, WIDTH-1), 'fresh zero state')
            width = initial
        else:
            if driver is None and isinstance(initial, str):
                # Layout-only mode carries forward the previous state digest.
                need(i == 531 and initial == v['initial'], ('chain', key))
                width = 65536
            else:
                width = len(initial)
                need(digest(initial) == v['initial'], ('chain', key))
        need(v['role'] == role and v['size'] == [len(data), size, width]
             and v['packet'] == digest(data) and v['result'] == result
             and len(reply) == size and digest(reply) == v['output'], ('layout', key))
        if driver is None:
            return reply, v['state']
        work = bytes(initial)
        n, out, state, row = driver.run(i, label, data, bytes(size), work, role)
        need(n == result and out == reply, ('readback', key))
        need(row['steps'] == v['steps']+v['entries'], ('ticks', key))
        row.update(packet_bytes=len(data), v8_steps=v['steps'], entries=v['entries'])
        if i == 483:
            pages, stamp = sparse(state)
            need(pages == v['pages'] and stamp == v['state'], ('pages', key))
            row.update(pages=pages, sparse_state=stamp)
        else:
            need(digest(state) == v['state'], ('state', key))
            row['prior_state'] = digest(work)
        return out, state if i == 531 else None

    exercise(check, runtime, json.loads(pin(HERE/'records.json', CASES)), links)
    need(not pending, 'unobserved cases')


def native(runtime, work, scratch):
    args = SimpleNamespace(root=ROOT, runtime=work/'originals', ledger=work/'ledger.jsonl',
           compiler=work/'build/cold/nominal/g3/hia-complete', dispatch=work/'build/hia-linux-x86_64/hia',
           scratch=scratch, first=EXP/'hia_runtime_entries', second=EXP/'hia_runtime_entry_batch',
           part=0, of=1)
    rows = inventory(args.ledger)
    for i in IDS:
        need(rows[i]['route'] == 'plain' and not rows[i]['elf']
             and sum(row['source'] == rows[i]['source'] for row in rows) == 1, ('original', i))
    source = EXP/'hia_runtime_large_arrays/large.py'
    pin(source, DRIVER)
    module = SimpleNamespace(**runpy.run_path(str(source)))
    base = EXP/'hia_runtime_business_examples'
    pin(base/'business.py', module.BASE)
    sys.path.insert(0, str(base))
    import business as biz
    with biz.setup(args):
        driver = module.Driver(biz.base, rows, IDS)
        check_frames(runtime, driver)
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
            if i == 483:
                need(c['pages'] == v['pages'] and c['sparse_state'] == v['state'], ('pages', key))
            else:
                need(c['prior_state'] == v['initial'] and c['state'] == v['state'], ('state', key))
            for k in ('role', 'packet', 'result', 'output', 'entries'):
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
    need(not pending and len(credited) == 2
         and counts == dict(positive=2, dependency=16, reject=3, control=2)
         and (ticks, size) == (2339537, 1880150733), 'coverage')
    return dict(indices=list(IDS), roles=counts, calls=sum(counts.values()), vm_steps=ticks,
                bytes_compared=size, fixed_tools=NAMES, response_links=len(links), portable=PORTABLE,
                external_actions=False)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('--work', type=Path)
    parser.add_argument('--scratch', type=Path)
    args = parser.parse_args()
    need((args.work is None) == (args.scratch is None), 'both paths required')
    check_frames(args.runtime)
    if args.work:
        native(args.runtime, args.work.resolve(strict=True), args.scratch.resolve(strict=True))
    else:
        print('23 frozen layouts and 4 response links verified. No native execution.')
