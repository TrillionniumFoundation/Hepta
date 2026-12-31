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

IDS = (217, 261, 264, 344, 346, 591, 592, 597, 598, 604, 608)
PAIRS = ((264, 261), (346, 344), (592, 591), (598, 217), (598, 597), (608, 604))
PORTABLE = '27ad3e7aaefe200d5f89b09bcdbdef76f1bc492914ecc58205dd9ac65fdc9017'
SCRIPT = 'f17679afa6e57a5f3154ccd7cf44f16d8846cba9af024c2532a760f3e6a4f339'
BEFORE = 'c4a8aa2c49f47999a103607d84b6dc47bd31553dc11247c0060ca3d526ce6f6a'
AFTER = '2d4ba7bc38b02c6b98bced7cf5b44cd55cf643ed9a435a4094d2380fc50a86c9'
DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
SCOPE = '5d4788f510095baea27bca54e2992a3f0edb47356a05e0860043b381927d748b'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
MORE, VIEW, GROW = 0xfffffff0, 0xffffffe0, 0xffffffcd


def q(*args):
    return pack('<'+'Q'*len(args), *args)


def read(data, at, count=1):
    return unpack_from('<'+'Q'*count, data, at)


def expected(label):
    word = b'green' if 'story.txt' in label else '青柠与墨'.encode()
    return b'HRCFGM01'+q(0, 0, len(word))+word


def receipts():
    pin(HERE/'cases.mjs', SCRIPT)
    data = json.loads(pin(HERE/'portable.json', PORTABLE))
    need(len(data) == len({(c['index'], c['label']) for c in data}) == 270, 'fixture identity')
    need({c['index'] for c in data} == set(IDS), 'entry set')
    return data


def preflight(runtime):
    scope = {r['index']: r for r in lines(pin(EXP/'hia_runtime_input_scope/paths.jsonl', SCOPE))}
    for i in IDS:
        r = scope[i]
        path = runtime/r['path']
        need(r['usage'] == 'bytes' and r['route'] == 'plain' and not path.is_symlink()
             and path.resolve(strict=True).is_relative_to(runtime), i)
        pin(path, r['source'])
    links, results = Counter(), {}
    silent = digest(bytes(1024))
    for c in receipts():
        i, tag, r = c['index'], c['label'], c['recipe']
        size = c['size']
        need(0 < size[0] < 2048 and size[1:] == [1024, 2097152 if i == 604 else 32768], tag)
        if 'raw' in r:
            raw = bytes.fromhex(r['raw'])
            need(c['packet'] == digest(raw) and size[0] == len(raw) and
                 c['scratch'] == digest(bytes(size[2])), tag)
        if 'source' in r:
            links[r['source'], i, 'child'] += 1
        if 'from' in r:
            links[i, r['from'], 'parent'] += 1
            need(r['length'] == len(expected(tag)) and r['status'] == 32, tag)
        role, result = c['role'], c['result']
        if role == 'positive':
            need(result == 32 and tag.endswith('-result')
                 and c['output'] == digest(expected(tag).ljust(1024, b'\0')), tag)
            results.setdefault(i, set()).add(c['packet'])
        elif role == 'control':
            need(result == 32 and tag.endswith('-init') and c['output'] != silent, tag)
        else:
            need(c['output'] == silent and
                 ((role == 'reject' and result == 0xffffffff and tag.endswith('-short'))
                  or (role == 'handoff' and result in (MORE, VIEW))), tag)
    need(links == {(i, j, stage): 2 for i, j in PAIRS for stage in ('child', 'parent')}, 'bindings')
    need(set(results) == set(IDS) and all(len(v) == 2 for v in results.values()), 'varied final inputs')


def drive(driver):
    states, frames, outputs, previous = {}, {}, {}, {}
    for c in receipts():
        i, label, recipe = c['index'], c['label'], c['recipe']
        before, capacity, workspace = c['size']
        if 'raw' in recipe:
            states[i] = bytes(workspace)
            frames[i] = bytes.fromhex(recipe['raw'])
        current = bytearray(states[i])
        if 'source' in recipe:
            parent = recipe['source']
            need(previous[parent] == MORE and previous[i] == 32, label)
            outer = states[parent]
            pos, length = read(outer, 288, 2)
            need(4096 <= pos < pos+length <= len(outer), label)
            frames[i] = outer[pos:pos+length]
        elif 'view' in recipe:
            need(i == 604 and previous[i] == VIEW and current[512:520] == b'HVCLFX01', label)
            seq, group, kind, owner, pos, length, limit = read(current, 520, 7)
            data = bytes.fromhex(recipe['view'])
            dst = limit if kind == 2 else 2048
            need(kind in (1, 2, 3) and 2048 <= dst <= dst+len(data) <= workspace and
                 (len(data) == length if kind == 2 else len(data) <= 1024), label)
            current[576:608] = q(seq, group, recipe['status'], len(data))
            current[dst:dst+len(data)] = data
        elif 'raw' not in recipe:
            need(previous[i] == MORE, label)
            serial, = read(current, 264)
            pos, cap = read(current, 304, 2)
            need(4096 <= pos < pos+cap <= workspace, label)
            if 'grow' in recipe:
                need(cap < recipe['grow'] <= 2048, label)
                current[320:368] = q(serial, GROW, 0, 0, recipe['grow'], 0)
            else:
                if 'from' in recipe:
                    child = recipe['from']
                    data = outputs[child][:recipe['length']]
                    need(previous[child] == 32 and data == expected(label), label)
                else:
                    data = bytes.fromhex(recipe['data'])
                need(len(data) <= cap, label)
                current[320:368] = q(serial, recipe['status'], 0, 0, len(data), 0)
                current[pos:pos+len(data)] = data
        frame, memory = frames[i], bytes(current)
        need(len(frame) == before and digest(frame) == c['packet']
             and len(memory) == workspace and digest(memory) == c['scratch'], ('initial bytes', label))
        n, out, state, row = driver.run(i, label, frame, bytes(capacity), memory, c['role'])
        need(n == c['result'] and digest(out) == c['output'] and digest(state) == c['state'], label)
        need(row['steps'] == c['steps']+c['entries'], ('ticks', label))
        if c['role'] == 'positive':
            need(out == expected(label).ljust(capacity, b'\0'), ('result body', label))
        row.update(packet_bytes=len(frame), v8_steps=c['steps'], entries=c['entries'], scratch=digest(memory))
        # The driver checked every byte against the Linux caller before returning.
        outputs[i], states[i], previous[i] = bytes(out), bytes(state), n


def native(work, scratch):
    args = SimpleNamespace(root=ROOT, runtime=work/'originals', ledger=work/'ledger.jsonl',
           compiler=work/'build/cold/nominal/g3/hia-complete', dispatch=work/'build/hia-linux-x86_64/hia',
           scratch=scratch, first=EXP/'hia_runtime_entries', second=EXP/'hia_runtime_entry_batch',
           part=0, of=1)
    rows = inventory(args.ledger)
    for i in IDS:
        need(rows[i]['route'] == 'plain' and not rows[i]['elf']
             and [j for j, row in enumerate(rows) if row['source'] == rows[i]['source']] ==
             ([217, 597] if i in (217, 597) else [i]), ('original', i))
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
    need(not pending and len(credited) == 22
         and counts == dict(positive=24, handoff=222, reject=12, control=12)
         and (ticks, size) == (3145549, 73182770), 'coverage')
    return dict(indices=list(IDS), roles=counts, calls=sum(counts.values()), vm_steps=ticks,
                bytes_compared=size, routes=6, nested_round_trips=12, portable=PORTABLE,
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
        print('270 frozen input records and 12 paired terminal replies verified. No native execution.')
