"""Pin the protocol corpus and replay real f0 transitions in the Linux caller."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
from pathlib import Path
from functools import cache
from types import SimpleNamespace
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'hia_runtime_linux_replay'))
from catalog import digest, pin, need, inventory, ROOT, EXP, lines

PREVIOUS = EXP/'hia_runtime_frame_chain'
pin(PREVIOUS/'chain_math.py', '3cecbb5d66fabb0b84d6f856a838e1cadc630964dca657af5441e8f1fe171af6')
pin(PREVIOUS/'replay.py', 'e3dffbc3b007b6b72411c10b7beb8f162e7bc50ebd1b904eb70e5662377e5ee7')
shared = runpy.run_path(str(PREVIOUS/'replay.py'))
restore, transport = shared['restore'], shared['transport']
DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'
SOURCES = 'd547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}


class Batch:
    """Frozen positive and control examples for plain, buffer-only Runtime sources."""

    def __init__(self, here, oracle, *, portable, script, before, after, counts,
                 steps, compared, previous, copies=None):
        self.here, self.oracle = here, oracle
        self.portable, self.script = portable, script
        self.before, self.after = before, after
        self.counts, self.steps, self.compared = Counter(counts), steps, compared
        self.previous, self.copies = previous, copies or {}
        self.ids = tuple(oracle.IDS)
        need(sorted(set(self.ids)) == list(self.ids), 'ordered paths')
        need(set(oracle.GATES).isdisjoint(oracle.SUPPORT)
             and set(oracle.GATES + oracle.SUPPORT) == set(self.ids), 'roles')

    @cache
    def receipts(self):
        pin(self.here/'cases.mjs', self.script)
        payload = json.loads(pin(self.here/'portable.json', self.portable))
        data, pool = payload['records'], payload['pool']
        for record in data:
            for name in ('data', 'after'):
                record[name] = [(offset, pool[n]) for offset, n in record[name]]
        need({c['index'] for c in data} == set(self.ids), 'indices')
        need(len({(c['index'], c['label']) for c in data}) == len(data), 'labels')
        need(Counter(c['role'] for c in data) == self.counts, 'counts')
        for role, ids in [('positive', self.oracle.GATES), ('dependency', self.oracle.SUPPORT)]:
            need({c['index'] for c in data if c['role'] == role} == set(ids), role)
        self.compare(data)
        return data

    def compare(self, data, driver=None):
        states = {}
        for item, fixture in zip(data, self.oracle.checks(), strict=True):
            i, label, raw, result, answer, role, writes, watch = fixture
            tag = item['label']
            need((i, label, role) == (item['index'], tag.split('-', 1)[1], item['role']), tag)
            recipe = item['recipe']
            length, capacity, work = item['size']
            need(len(raw) == length and 0 < length <= 65536 and 0 < capacity <= 65536
                 and 0 < work <= 65536 and len(answer) <= capacity, tag)
            need(digest(raw) == item['packet'] and raw.hex() == recipe['raw'], tag)
            need(recipe['reset'] is (writes is None), tag)
            memory = bytearray(work) if writes is None else states[i]
            need(len(memory) == work and recipe['write'] == [[p, x.hex()] for p, x in (writes or ())], tag)
            for pos, chunk in (writes or ()):
                need(0 <= pos < pos+len(chunk) <= work, tag)
                memory[pos:pos+len(chunk)] = chunk
            blank = bytes(capacity)
            if driver is None:
                actual = item['result']
                out = restore(item['data'], capacity)
                end = restore(item['after'], work)
                item.update(initial=transport(raw, blank, memory), scratch=digest(memory),
                            state=digest(end), readback=transport(raw, out, end, actual))
            else:
                need(digest(memory) == item['scratch'], ('initial scratch', tag))
                actual, out, end, row = driver.run(i, tag, raw, blank, memory, role)
                need(row['steps'] == item['steps']+item['entries'], ('ticks', tag))
                row.update(packet_bytes=length, v8_steps=item['steps'], entries=item['entries'],
                           scratch=digest(memory))
            need(actual == item['result'] == result, ('return', tag))
            need(digest(end) == item['state'] and digest(out) == item['output'], ('buffers', tag))
            need(out == answer.ljust(capacity, b'\0'), ('math', tag))
            for pos, chunk in watch:
                need(0 <= pos < pos+len(chunk) <= work and end[pos:pos+len(chunk)] == chunk, tag)
            states[i] = end

    def preflight(self, runtime):
        sources = lines(pin(EXP/'hia_runtime_corpus/sources.jsonl', SOURCES))
        for i in self.ids:
            relative, stamp, route = sources[i]
            path = runtime/relative
            need(route == 'plain' and not path.is_symlink()
                 and path.resolve(strict=True).is_relative_to(runtime), i)
            pin(path, stamp)
        self.receipts()

    def native(self, work, scratch):
        args = SimpleNamespace(root=ROOT, runtime=work/'originals', ledger=work/'ledger.jsonl',
               compiler=work/'build/cold/nominal/g3/hia-complete', dispatch=work/'build/hia-linux-x86_64/hia',
               scratch=scratch, first=EXP/'hia_runtime_entries', second=EXP/'hia_runtime_entry_batch',
               part=0, of=1)
        rows = inventory(args.ledger)
        for i in self.ids:
            need(rows[i]['route'] == 'plain' and not rows[i]['elf']
                 and [j for j, row in enumerate(rows) if row['source'] == rows[i]['source']] ==
                 self.copies.get(i, [i]), ('original', i))
        source = EXP/'hia_runtime_large_arrays/large.py'
        pin(source, DRIVER)
        module = SimpleNamespace(**runpy.run_path(str(source)))
        base = EXP/'hia_runtime_business_examples'
        pin(base/'business.py', module.BASE)
        sys.path.insert(0, str(base))
        import business as biz
        with biz.setup(args):
            driver = module.Driver(biz.base, rows, self.ids)
            self.compare(self.receipts(), driver)
            records = [dict(driver.objects[i].report(), assemblies=2) for i in self.ids]
            self.audit(rows, records)
            for record in records:
                print(json.dumps(record, sort_keys=True, separators=(',', ':')))

    def audit(self, rows, records):
        pending = {(c['index'], c['label']): c for c in self.receipts()}
        need([r['index'] for r in records] == list(self.ids), 'indices')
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
        need(not pending and counts == self.counts and len(credited) == counts['positive']
             and (ticks, size) == (self.steps, self.compared), 'coverage')
        gates = self.oracle.GATES
        return dict(indices=list(self.ids), roles=counts, calls=sum(counts.values()), vm_steps=ticks,
                    bytes_compared=size, routes=len(gates), distinct_sources=len({rows[i]['source'] for i in gates}),
                    portable=self.portable, external_actions=False)

    def main(self):
        parser = ArgumentParser(description=__doc__)
        parser.add_argument('runtime', type=Path)
        parser.add_argument('--work', type=Path)
        parser.add_argument('--scratch', type=Path)
        args = parser.parse_args()
        need((args.work is None) == (args.scratch is None), 'both paths required')
        self.preflight(args.runtime.resolve(strict=True))
        if args.work:
            self.native(args.work.resolve(strict=True), args.scratch.resolve(strict=True))
        else:
            print(len(self.receipts()), 'frozen records verified. No native execution.')

    def merge(self):
        import review as linux
        cli = ArgumentParser(description=__doc__)
        for name in ('runtime', 'work', 'suite', *self.previous, 'first', 'second', 'destination'):
            cli.add_argument(name, type=Path)
        a = cli.parse_args()
        ledger = a.work/'ledger.jsonl'
        sources = inventory(ledger)
        self.preflight(a.runtime.resolve(strict=True))
        data = a.first.read_bytes()
        need(not a.first.samefile(a.second) and data == a.second.read_bytes(), 'repeat')
        rows = lines(data)
        summary = self.audit(sources, rows)
        mutations = [('packet', '0'*64), ('role', 'reject'), ('steps', 1), ('output', '0'*64),
                     ('readback', '0'*64), ('state', '0'*64), ('scratch', '0'*64),
                     ('initial', '0'*64), ('entries', -1), ('result', 0), ('symbol', 'f1'),
                     ('bytes_sent', 0), ('v8_steps', 1)]
        for j, (field, value) in enumerate(mutations):
            i = self.ids[j % len(self.ids)]
            changed = deepcopy(rows)
            changed[self.ids.index(i)]['checks'][0][field] = value
            try:
                self.audit(sources, changed)
            except ValueError:
                continue
            raise ValueError(('unrejected difference', i, field))

        # run.sh has revalidated all prior increments in separate directories.
        stages = []
        suite = [a.suite/name for name in ('pages', 'codec', 'view', 'catalog', 'storage')]
        prior_dirs = [getattr(a, name) for name in self.previous]
        for stage in (a.work, *suite, *prior_dirs):
            frame = stage/'result/events.jsonl'
            payload = frame.read_bytes()
            need(payload == (stage/'events-1.jsonl').read_bytes() == (stage/'events-2.jsonl').read_bytes(),
                 'previous transcripts')
            stages.append((digest(payload), frame))
        before = lines(pin(prior_dirs[-1]/'result/remaining.jsonl', self.before))
        stamp = digest(data)
        prior = linux.load('hia_runtime_edit_body/cumulative.py',
                           '6b598120f1868e46665831538b21c98cd735631fa8f45b486d573850c1402e36')
        packing = linux.load('hia_runtime_memory_packing/continue_ledger.py',
                             '13405b017636f127006edd8ab64dc964c6152dc8e0ceda3e419266f4eef99d32')
        merger = linux.load('hia_runtime_batch_text/receipt_ledger.py', prior.SCRIPT)
        business = EXP/'hia_runtime_business_examples'
        batches = [(h, EXP/name/'events.jsonl') for name, h in prior.BATCHES+packing.ADDED]
        opts = SimpleNamespace(ledger=ledger, base=business/'remaining.jsonl',
                               business=business/'events.jsonl',
                               text=EXP/'hia_runtime_text_entries/events.jsonl',
                               array=EXP/'hia_runtime_array_entries/events.jsonl',
                               batch=batches+stages+[(stamp, a.first)])
        counts, gap = merger.cumulative(opts)
        last = counts['batches'][-1]
        need(last['before'] == len(before) and last['after'] == len(before)-len(self.oracle.GATES)
             and last['added'] == list(self.oracle.GATES) and last['excluded'] == list(self.oracle.SUPPORT)
             and counts['remaining_sha256'] == self.after, 'cumulative inventory')
        summary.update(events_sha256=stamp, prior_events_sha256=stages[-1][0],
                       remaining_sha256=self.after, including_business=counts['including_business'])
        a.destination.mkdir(mode=0o700)
        for name, value in [('events.jsonl', data), ('inventory.json', linux.pretty(counts)),
                            ('remaining.jsonl', merger.encode(gap)), ('summary.json', linux.pretty(summary))]:
            with (a.destination/name).open('xb') as stream:
                stream.write(value)
        print(linux.pretty(summary).decode(), end='')
