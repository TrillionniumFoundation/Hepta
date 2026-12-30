"""Disjoint tuning and evaluation by file digest. Minimize time for the pair of counts."""
import json
from pathlib import Path
import os
import random
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import ALL, OLD, NEW, Data, libraries, check, digest

CONTEXT = ['files', 'stream', 'snippets']
LEDGER = '271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'


def inputs(root, ledger):
    listing = ledger.read_bytes()
    check(digest(listing) == LEDGER, 'ledger')
    by_hash = {}
    for line in listing.splitlines():
        row = json.loads(line)
        raw = (root/row['path']).read_bytes()
        key = digest(raw)
        check(key == row['v1_sha256'], 'input')
        by_hash[key] = raw
    groups = []
    for n in range(6):
        keys = [k for k in sorted(by_hash) if int(k, 16) % 6 == n]
        docs = [by_hash[k] for k in keys]
        if n//2 == 1:
            docs = [b''.join(docs)]
        elif n//2 == 2:
            raw = b''.join(docs)[:2**20]
            chunks, i = [], 0
            while i < len(raw):
                length = (1, 7, 8, 15, 16, 23, 31, 32, 47, 63, 64, 95, 127)[len(chunks) % 13]
                chunks.append(raw[i:i+length])
                i += length
            docs = chunks
        data = Data(docs)
        data.details.update(source_count=len(keys), source_list=digest(''.join(keys).encode()))
        groups.append(data)
    return groups


def rounds(lib, data, seed, repeats, selected=None):
    rng = random.Random(seed)
    names = ALL + (['policy'] if selected else [])
    def run(name):
        return data.run(lib, selected if name == 'policy' else name)
    samples = {k: [] for k in names}
    for name in names:
        run(name)
    orders = []
    for _ in range(repeats):
        order = names[:]
        rng.shuffle(order)
        offsets = list(range(len(order)))
        rng.shuffle(offsets)
        for i in offsets:
            line = order[i:]+order[:i]
            orders.append(line)
            for name in line:
                samples[name].append(run(name))
    return dict(data=data.details, order_sha256=digest(json.dumps(orders).encode()),
                ns=samples, median_ns={k:median(v) for k,v in samples.items()})


def choice(t):
    old = min(OLD, key=t.get)
    new = min(NEW, key=t.get)
    return new, t[new]*100 <= t[old]*95, old


def main(folder, root, ledger):
    check(len(os.sched_getaffinity(0)) == 1, 'provide a single permitted CPU via taskset')
    lib = libraries(folder)
    data = inputs(root, ledger)
    tune, evaluate, policy = {}, {}, {}
    for index, task in enumerate(CONTEXT):
        tune[task] = rounds(lib, data[index*2], 2670+index, 1)
        policy[task] = choice(tune[task]['median_ns'])
    for index, task in enumerate(CONTEXT):
        evaluate[task] = rounds(lib, data[index*2+1], 8560+index, 2, (policy, task))
    def version(command):
        return subprocess.check_output([command,'--version'], text=True).splitlines()[0]
    print(json.dumps(dict(schema='hia.source-scan.paired.v1',
         target=next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines()
                     if x.startswith('model name')), cpu=list(os.sched_getaffinity(0)),
         rust=version('rustc'), cpp=version('g++'), tuning=tune, proposal=policy, holdout=evaluate,
         compiled={k.name:digest(k.read_bytes()) for k in sorted(folder.glob('*.so'))}),
         sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
