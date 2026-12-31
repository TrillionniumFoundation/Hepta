"""Pin the protocol corpus and replay real f0 transitions in the Linux caller."""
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

from chain_math import IDS, GATES, SUPPORT, MORE, checks, compare

ORACLE = '3cecbb5d66fabb0b84d6f856a838e1cadc630964dca657af5441e8f1fe171af6'
PORTABLE = 'b232a6a5e3833d51b741f0a0631fddde037b1ae37ba386c26153e857715d358e'
SCRIPT = '288aded3a94c87dd82ec43628c4dde867423df52879bcefeead39884f33a2a5e'
BEFORE = '6862dc2cd3f81728ec0e313bf1cd27ea7a7f8f488b7aa6d46aff66c2c063a30b'
AFTER = 'e98a5c2a4bf299287255cda72a73a11440c4622d6c013c882d472e1c9e7760d0'
DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
SOURCES = 'd547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}


def restore(segments, capacity):
    result = bytearray(capacity)
    end = 0
    for pos, text in segments:
        data = bytes.fromhex(text)
        need(end <= pos < pos+len(data) <= capacity, 'extent')
        end = pos+len(data)
        result[pos:end] = data
    return result


def transport(frame, output, state, code=0):
    h = sha256(pack('<IIQQQ', code, 0x5aa5544a, len(frame), len(output), len(state)))
    guard = b'HIA-array-guard!'
    for blob in (frame, output, state):
        h.update(guard)
        h.update(blob)
    h.update(guard)
    return h.hexdigest()


def transit(data, driver=None):
    """Replay the same recipes with either static snapshots or live compared buffers."""
    states, frames, outputs, previous, outstanding = {}, {}, {}, {}, set()
    linked = inserted = 0
    for item, expected in zip(data, checks(), strict=True):
        i, label, recipe = item['index'], item['label'], item['recipe']
        before, capacity, workspace = item['size']
        need(0 < before <= 65536 and 0 < capacity <= 512 and 0 < workspace <= 66048, label)
        if recipe.get('reset'):
            states[i] = bytearray(workspace)
            frames.pop(i, None)
        if 'raw' in recipe:
            frames[i] = bytes.fromhex(recipe['raw'])
        elif 'source' in recipe:
            parent, pos, n = recipe['source']
            need(previous[parent] == MORE and (parent, i) not in outstanding, label)
            need(0 <= pos < pos+n <= len(states[parent]), label)
            frames[i] = bytes(states[parent][pos:pos+n])
            outstanding.add((parent, i))
        else:
            need(previous[i] == MORE, label)
        memory = states[i]
        for patch in recipe.get('write', ()):
            pos = patch[0]
            if len(patch) == 2:
                chunk = bytes.fromhex(patch[1])
            else:
                child, n = patch[1:]
                need(0 < previous[child] <= n <= len(outputs[child]), label)
                if child == 214:
                    need(i in (182, 207) and n > 256 and label.endswith('-prepare'), label)
                    inserted += 1
                else:
                    need((i, child) in outstanding, label)
                    outstanding.remove((i, child))
                    linked += 1
                chunk = outputs[child][:n]
            need(0 <= pos < pos+len(chunk) <= workspace, label)
            memory[pos:pos+len(chunk)] = chunk
        frame, blank = frames[i], bytes(capacity)
        need(len(frame) == before and len(memory) == workspace and digest(frame) == item['packet'], label)
        if driver is None:
            out = restore(item['data'], capacity)
            end = restore(item['after'], workspace)
            result = item['result']
            need(digest(out) == item['output'], label)
            item.update(scratch=digest(memory), state=digest(end), initial=transport(frame, blank, memory),
                        readback=transport(frame, out, end, result))
        else:
            need(item['scratch'] == digest(memory), ('actual input', label))
            result, out, end, row = driver.run(i, label, frame, blank, memory, item['role'])
            need(result == item['result'] and digest(out) == item['output']
                 and digest(end) == item['state'], label)
            need(row['steps'] == item['steps']+item['entries'], ('ticks', label))
            row.update(packet_bytes=len(frame), v8_steps=item['steps'], entries=item['entries'],
                       scratch=digest(memory))
        compare(expected, item, frame, memory, result, out, end)
        states[i], outputs[i], previous[i] = end, out, result
    need(not outstanding and linked == 16 and inserted == 4, 'unconsumed results')


@cache
def receipts():
    pin(HERE/'cases.mjs', SCRIPT)
    pin(HERE/'chain_math.py', ORACLE)
    payload = json.loads(pin(HERE/'portable.json', PORTABLE))
    data, pool = payload['records'], payload['pool']
    for c in data:
        for key in ('after', 'data'):
            c[key] = [(pos, pool[idx]) for pos, idx in c[key]]
    need(len(data) == len({(c['index'], c['label']) for c in data}) == 98, 'fixture identity')
    need({c['index'] for c in data} == set(IDS), 'entry set')
    need({c['index'] for c in data if c['role']=='positive'} == set(GATES), 'terminal set')
    need(Counter(c['index'] for c in data if c['role']=='reject')
         == Counter((*GATES, 189, 189, 210, 210)), 'rejections')
    need({c['index'] for c in data if c['role']=='dependency'} == set(SUPPORT), 'dependencies')
    for c in data:
        if c['role'] == 'reject':
            need(c['result'] in (0xffffffff, 0xfffffff9) and not c['data'], c['label'])
        elif c['role'] == 'handoff':
            need(c['result'] == MORE, c['label'])
        else:
            need(0 <= c['result'] <= c['size'][1], c['label'])
    transit(data)
    return data


def preflight(runtime):
    sources = lines(pin(EXP/'hia_runtime_corpus/sources.jsonl', SOURCES))
    for i in IDS:
        relative, stamp, route = sources[i]
        path = runtime/relative
        need(route == 'plain' and not path.is_symlink()
             and path.resolve(strict=True).is_relative_to(runtime), i)
        pin(path, stamp)
    receipts()


def native(work, scratch):
    args = SimpleNamespace(root=ROOT, runtime=work/'originals', ledger=work/'ledger.jsonl',
           compiler=work/'build/cold/nominal/g3/hia-complete', dispatch=work/'build/hia-linux-x86_64/hia',
           scratch=scratch, first=EXP/'hia_runtime_entries', second=EXP/'hia_runtime_entry_batch',
           part=0, of=1)
    rows = inventory(args.ledger)
    copies = {j: pair for pair in ([191, 463], [212, 470]) for j in pair}
    for i in IDS:
        need(rows[i]['route'] == 'plain' and not rows[i]['elf']
             and [j for j, row in enumerate(rows) if row['source'] == rows[i]['source']] ==
             copies.get(i, [i]), ('original', i))
    source = EXP/'hia_runtime_large_arrays/large.py'
    pin(source, DRIVER)
    module = SimpleNamespace(**runpy.run_path(str(source)))
    base = EXP/'hia_runtime_business_examples'
    pin(base/'business.py', module.BASE)
    sys.path.insert(0, str(base))
    import business as biz
    with biz.setup(args):
        driver = module.Driver(biz.base, rows, IDS)
        transit(receipts(), driver)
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
    need(not pending and len(credited) == 12
         and counts == dict(handoff=62, dependency=12, positive=12, reject=12)
         and (ticks, size) == (834561, 1781161), 'coverage')
    return dict(indices=list(IDS), roles=counts, calls=sum(counts.values()), vm_steps=ticks,
                bytes_compared=size, routes=8, distinct_sources=6, nested_round_trips=16,
                parser_slices=4, portable=PORTABLE,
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
        print('98 frozen records, 16 links and 4 parser slices verified. No native execution.')
