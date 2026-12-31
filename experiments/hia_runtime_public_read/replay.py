"""Pin the protocol corpus and replay real f0 transitions in the Linux caller."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from struct import pack, unpack_from
from types import SimpleNamespace
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'hia_runtime_linux_replay')]
from catalog import digest, pin, need, inventory, ROOT, EXP, lines

IDS = (274, 279, 433, 446, 447, 455, 474, 475, 485, 545)
GATES = (433, 446, 455, 474, 485)
SUPPORT = (274, 279, 447, 475, 545)
PORTABLE = '2edf2b2c55caef245b35db74e2ccec2cc74d56eeb06a72309ce516bbd82803fb'
SCRIPT = '3ad41942a12815a4ad4b22c7e1fe3cc3b27eac3484899a6d74354741c1320bba'
BEFORE = '2d4ba7bc38b02c6b98bced7cf5b44cd55cf643ed9a435a4094d2380fc50a86c9'
AFTER = '62bf8e0bf3aeec8add966176bf5d4bf8992fc37265002f231140931ceb48af75'
DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
SOURCES = 'd547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
MORE, GROW = 0xfffffff0, 0xffffffcd


def q(*args):
    return pack('<'+'Q'*len(args), *args)


def read(data, at, count=1):
    return unpack_from('<'+'Q'*count, data, at)


def expected(label):
    gateway, variant = map(int, label.split('-')[:2])
    if gateway in (433, 446):
        word = {1: 'manifest', 3: '说明', 12: 'slot'}[variant]
        suffix = (',"result":{"content":[{"type":"text","text":"'+word+'"}]}}').encode()
        return b'HRCATR02'+q(0, len(suffix), 0)+suffix
    word = {1: b'green', 2: b'amber'}[variant]
    data = b'{"text":"'+word+b'"}'
    return b'HRCFGM01'+q(0, 0, len(data))+data


def receipts():
    pin(HERE/'cases.mjs', SCRIPT)
    data = json.loads(pin(HERE/'portable.json', PORTABLE))
    need(len(data) == len({(c['index'], c['label']) for c in data}) == 142, 'fixture identity')
    need({c['index'] for c in data} == set(IDS), 'entry set')
    return data


def preflight(runtime):
    sources = lines(pin(EXP/'hia_runtime_corpus/sources.jsonl', SOURCES))
    for i in IDS:
        relative, stamp, route = sources[i]
        path = runtime/relative
        need(route == 'plain' and not path.is_symlink()
             and path.resolve(strict=True).is_relative_to(runtime), i)
        pin(path, stamp)
    sent, received, results = Counter(), Counter(), Counter()
    silent = digest(bytes(1024))
    for c in receipts():
        i, tag, r = c['index'], c['label'], c['recipe']
        size, role, result = c['size'], c['role'], c['result']
        need(0 < size[0] < 2048 and size[1:] ==
             ([1024, 32768] if i in GATES else [8192, 131072]), tag)
        if 'raw' in r:
            raw = bytes.fromhex(r['raw'])
            need(c['packet'] == digest(raw) and size[0] == len(raw) and
                 c['scratch'] == digest(bytes(size[2])) and i in GATES, tag)
        if 'source' in r:
            need(role == 'dependency' and i in SUPPORT and c['scratch'] == digest(bytes(size[2])), tag)
            sent[r['source'], i] += 1
        if 'from' in r:
            received[i, r['from']] += 1
        if role == 'positive':
            need(i in GATES and result == 32 and tag.endswith('-result')
                 and c['output'] == digest(expected(tag).ljust(1024, b'\0')), tag)
            results[i] += 1
        elif role == 'dependency':
            need('source' in r and 0 < result <= r['length'] <= 8192, tag)
        else:
            need(c['output'] == silent and
                 ((role == 'reject' and result == 0xffffffff and tag.endswith('-bad'))
                  or (role == 'handoff' and result == MORE)), tag)
    wanted = {(433, 447): 6, (446, 447): 4}
    for i in (455, 474, 485):
        wanted.update({(i, 279): 2, (i, 274): 4, (i, 475): 4, (i, 545): 2})
    need(sent == received == wanted, 'bindings')
    need(results == {433: 3, 446: 2, 455: 2, 474: 2, 485: 2}, 'positive routes')


def drive(driver):
    states, frames, linked, previous = {}, {}, {}, {}
    for c in receipts():
        i, label, recipe = c['index'], c['label'], c['recipe']
        before, capacity, workspace = c['size']
        if 'raw' in recipe:
            states[i] = bytes(workspace)
            frames[i] = bytes.fromhex(recipe['raw'])
        elif 'source' in recipe:
            parent = recipe['source']
            need(previous[parent] == MORE and (parent, i) not in linked, label)
            outer = states[parent]
            pos, length = read(outer, 288, 2)
            need(4096 <= pos < pos+length <= len(outer), label)
            states[i] = bytes(workspace)
            frames[i] = outer[pos:pos+length]
        else:
            need(previous[i] == MORE, label)
            current = bytearray(states[i])
            serial, = read(current, 264)
            pos, cap = read(current, 304, 2)
            need(4096 <= pos < pos+cap <= workspace, label)
            if 'grow' in recipe:
                need(cap < recipe['grow'] <= 2048, label)
                current[320:368] = q(serial, GROW, 0, 0, recipe['grow'], 0)
            else:
                if 'from' in recipe:
                    child = recipe['from']
                    n, data = linked.pop((i, child))
                    need(n == recipe['status'] and len(data) == recipe['length'], label)
                else:
                    data = bytes.fromhex(recipe['data'])
                need(len(data) <= cap, label)
                current[320:368] = q(serial, recipe['status'], 0, 0, len(data), 0)
                current[pos:pos+len(data)] = data
            states[i] = bytes(current)
        frame, memory = frames[i], states[i]
        need(len(frame) == before and digest(frame) == c['packet']
             and len(memory) == workspace and digest(memory) == c['scratch'], ('initial bytes', label))
        n, out, state, row = driver.run(i, label, frame, bytes(capacity), memory, c['role'])
        need(n == c['result'] and digest(out) == c['output'] and digest(state) == c['state'], label)
        need(row['steps'] == c['steps']+c['entries'], ('ticks', label))
        if c['role'] == 'positive':
            need(out == expected(label).ljust(capacity, b'\0'), ('result body', label))
        if 'source' in recipe:
            linked[recipe['source'], i] = n, bytes(out[:recipe['length']])
        row.update(packet_bytes=len(frame), v8_steps=c['steps'], entries=c['entries'], scratch=digest(memory))
        states[i], previous[i] = bytes(state), n
    need(not linked, 'unconsumed result')


def native(work, scratch):
    args = SimpleNamespace(root=ROOT, runtime=work/'originals', ledger=work/'ledger.jsonl',
           compiler=work/'build/cold/nominal/g3/hia-complete', dispatch=work/'build/hia-linux-x86_64/hia',
           scratch=scratch, first=EXP/'hia_runtime_entries', second=EXP/'hia_runtime_entry_batch',
           part=0, of=1)
    rows = inventory(args.ledger)
    for i in IDS:
        need(rows[i]['route'] == 'plain' and not rows[i]['elf']
             and [j for j, row in enumerate(rows) if row['source'] == rows[i]['source']] ==
             {274: [274, 751], 545: [545, 753]}.get(i, [i]), ('original', i))
    source = EXP/'hia_runtime_large_arrays/large.py'
    pin(source, DRIVER)
    module = SimpleNamespace(**runpy.run_path(str(source)))
    base = EXP/'hia_runtime_business_examples'
    pin(base/'business.py', module.BASE)
    sys.path.insert(0, str(base))
    import business as biz
    with biz.setup(args):
        driver = module.Driver(biz.base, rows, IDS)
        drive(driver)
        records = [dict(driver.objects[i].report(), assemblies=2) for i in IDS]
        audit(rows, records)
        for record in records:
            print(json.dumps(record, sort_keys=True, separators=(',', ':')))


def audit(rows, records):
    pending = {(c['index'], c['label']): c for c in receipts()}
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
    need(not pending and len(credited) == 11
         and counts == dict(positive=11, handoff=80, reject=5, dependency=46)
         and (ticks, size) == (3080856, 9684046), 'coverage')
    return dict(indices=list(IDS), roles=counts, calls=sum(counts.values()), vm_steps=ticks,
                bytes_compared=size, routes=11, nested_round_trips=46, portable=PORTABLE,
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
        print('142 frozen records and 46 helper links verified. No native execution.')
