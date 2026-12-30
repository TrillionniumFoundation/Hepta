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
from compare import digest, fixed, helpers, read
from samples import ALL, IDS, OUTPUT, STATE, SUPPORT, exercise, need

OBSERVED = '285460387ce393701a8c744574948bafd59aadc8486d93268a64ca6659a6630c'


def restore(pages, size):
    data = bytearray(size)
    need(size % 4096 == 0 and len(pages) <= size//4096, 'page count')
    for key, encoded in pages.items():
        offset = int(key)
        need(str(offset) == key and offset % 4096 == 0 and 0 <= offset <= size-4096, 'page')
        stream = zlib.decompressobj()
        block = stream.decompress(b64decode(encoded, validate=True), 4097)
        need(stream.eof and not stream.unused_data and len(block) == 4096 and any(block), 'page size')
        data[offset:offset+4096] = block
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
        self.queue = {}
        self.positive, self.roles = Counter(), Counter()
        self.total = self.steps = self.peak = 0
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

    def __call__(self, i, label, raw, old, number, expected, role):
        tag = i, label
        need(self.queue[i], tag)
        c = self.queue[i].pop()
        need(c['case'] == label and c['role'] == role and c['denied'] is (role == 'reject'), tag)
        need(c['budget'] == 3000000 and 0 < c['steps'] <= c['budget'] and c['symbol'] == 'f0', tag)
        need(c['capacity'] == [OUTPUT[i], STATE[i]], ('capacity', tag))
        need(c['bytes_sent'] == c['bytes_compared'] == 96+len(raw)+OUTPUT[i]+STATE[i], tag)
        need(c['result'] == number and c['packet'] == digest(raw), ('packet', tag))
        output = expected.ljust(OUTPUT[i], b'\0')
        need(c['payload'] == digest(expected) and c['output'] == digest(output), ('output', tag))
        before = bytes(STATE[i]) if old is None else old
        need(c['initial'] == full(self.driver.parts(raw, bytes(OUTPUT[i]), before)), ('input', tag))
        state = restore(c['pages'], STATE[i])
        need(c['state'] == digest(state), ('state', tag))
        need(c['readback'] == full(self.driver.parts(raw, output, state, number)), ('readback', tag))
        if role == 'positive':
            self.positive[i] += 1
        self.roles[role] += 1
        self.total += c['bytes_compared']
        self.steps += c['steps']
        self.peak = max(self.peak, c['steps'])
        return expected, state


def audit(records, ledger, driver, model):
    check = Audit(records, ledger, driver)
    exercise(check, model)
    need(not any(check.queue.values()), 'incomplete replay')
    need(set(check.positive) == set(IDS) and min(check.positive.values()) >= 2, 'coverage')
    samples = {(row['source'], c['packet']) for row in records
               for c in row['checks'] if c['role'] == 'positive'}
    need(len(samples) == sum(check.positive.values()), 'input diversity')
    return dict(max_workspace=max(STATE.values()), self_contained=[], terminal_with_memory_callbacks=list(IDS),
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
    for key in ('ledger', 'prior', 'large', 'chain', 'records'):
        cli.add_argument('--'+key, type=Path, required=True)
    args = cli.parse_args()
    summary = audit(read(args.records, OBSERVED), fixed(args.ledger, args.prior),
                    *helpers(args.large, args.chain))
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
