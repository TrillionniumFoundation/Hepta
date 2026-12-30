"""Reconstruct sparse test states and compare every input frame and full expected result."""
from argparse import ArgumentParser
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import digest, fixed, adapter, read
from samples import ALL, IDS, STATE, SUPPORT, exercise, need

OBSERVED = 'fb05d37b2a16852f6cf11f5b8b69eb0de239b748850e8c71cbab6cb0bf304686'


def block(encoded):
    stream = zlib.decompressobj()
    data = stream.decompress(b64decode(encoded, validate=True), 4097)
    need(stream.eof and not stream.unused_data and len(data) == 4096 and any(data), 'page size')
    return data


def restore(indices, size, pool):
    data = bytearray(size)
    last = -1
    for pos, key in indices:
        need(type(pos) is int and last < pos and pos*4096 < size, 'page order')
        need(type(key) is int and 0 <= key < len(pool), 'page index')
        item = pool[key]
        limit = min(size-pos*4096, 4096)
        need(not any(item[limit:]), 'tail')
        data[pos*4096:pos*4096+limit] = item[:limit]
        last = pos
    return data


def full(parts):
    result = sha256()
    for part in parts:
        result.update(part)
    return result.hexdigest()


class Audit:
    def __init__(self, records, ledger, driver):
        self.driver = driver
        need([r['index'] for r in records] == list(ALL), 'indices')
        self.pool = [block(x) for x in records[0]['blocks']]
        need(len(self.pool) == len(set(self.pool)), 'pool')
        self.used = set()
        self.queue = {}
        self.positive, self.roles = Counter(), Counter()
        self.total = self.steps = self.peak = self.extended = 0
        for r in records:
            i = r['index']
            source = ledger[i]
            need(r['path'] == source['path'] and r['source'] == source['source']
                 and r['core'] == source['core'] and r['image'] == r['text'] == source['output'], i)
            need(r['abi'] == driver.ABI and r['assemblies'] == 2 and r['format'] == 'flat', i)
            labels = [c['case'] for c in r['checks']]
            need(labels and len(labels) == len(set(labels)), i)
            need(len({c['adapter'] for c in r['checks']}) == 1, i)
            self.queue[i] = list(reversed(r['checks']))

    def __call__(self, i, label, packet, output, state, role, budget=3_000_000):
        tag = i, label
        need(self.queue[i], tag)
        c = self.queue[i].pop()
        need(c['case'] == label and c['role'] == role and c['denied'] is (role == 'reject'), tag)
        need(c['budget'] == budget and 0 < c['steps'] <= budget and c['symbol'] == 'f0', tag)
        need(c['capacity'] == [len(output), len(state)], ('capacity', tag))
        need(c['bytes_sent'] == c['bytes_compared'] == 96+len(packet)+len(output)+len(state), tag)
        need(c['packet'] == digest(packet), ('packet', tag))
        n = c['result']
        need(c['initial'] == full(self.driver.parts(packet, output, state)), ('input', tag))
        out = restore(c['return_pages'], len(output), self.pool)
        after = restore(c['work_pages'], len(state), self.pool)
        self.used.update(k for _, k in c['return_pages']+c['work_pages'])
        need(c['output'] == digest(out) and c['state'] == digest(after), ('state', tag))
        need(c['readback'] == full(self.driver.parts(packet, out, after, n)), ('readback', tag))
        if role == 'positive':
            self.positive[i] += 1
        self.roles[role] += 1
        self.total += c['bytes_compared']
        self.steps += c['steps']
        self.peak = max(self.peak, c['steps'])
        self.extended += c['steps'] > 3_000_000
        return n, out, after


def audit(records, ledger, driver):
    check = Audit(records, ledger, driver)
    exercise(check)
    need(check.used == set(range(len(check.pool))), 'unused pages')
    need(not any(check.queue.values()), 'incomplete replay')
    need(set(check.positive) == set(IDS) and min(check.positive.values()) >= 2, 'coverage')
    samples = {(row['source'], c['packet']) for row in records
               for c in row['checks'] if c['role'] == 'positive'}
    need(len(samples) == sum(check.positive.values()), 'input diversity')
    return dict(max_workspace=STATE, synthetic_catalog_callback=True,
                unique_pages=len(check.pool), extended_calls=check.extended, self_contained=[], terminal_with_memory_callbacks=list(IDS),
                self_contained_positive_calls=0, terminal_callback_calls=sum(check.positive.values()),
                indices=list(IDS), new_paths=len(IDS), fresh_assemblies=len(records)*2,
                dependencies=list(SUPPORT), distinct_positive_packets=len(samples),
                distinct_new_sources=len({ledger[i]['source'] for i in IDS}),
                distinct_new_images=len({ledger[i]['output'] for i in IDS}),
                calls=sum(check.roles.values()), roles=check.roles, positive_calls_by_index=check.positive,
                bytes_compared=check.total, vm_steps=check.steps, peak_steps=check.peak,
                events_sha256=OBSERVED)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('ledger', 'prior', 'large', 'records'):
        cli.add_argument('--'+key, type=Path, required=True)
    args = cli.parse_args()
    summary = audit(read(args.records, OBSERVED), fixed(args.ledger, args.prior),
                    adapter(args.large))
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
