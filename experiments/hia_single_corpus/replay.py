"""Replay direct HIA text through one static executable with an empty environment."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import json
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROGRAM = "8930a1e604d9833e3b89a96c3ef670921cfa15920b49d406ae609351e6a5eaf1"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def identity(blob):
    return sha256(blob).hexdigest()


def pinned(p, expected):
    b = p.read_bytes()
    check(identity(b) == expected, p)
    return b


def run(a):
    pinned(a.assembler, PROGRAM)
    listing = pinned(a.pairs, '271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681')
    main = [json.loads(line) for line in listing.splitlines()]
    rest = json.loads(pinned(a.products, 'f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1'))
    live = [x for x in main if x['command'][0] != 'v6-elf']
    more = [x for x in rest['products'] if x['profile'] == 'assembly_v2']
    extra = json.loads((HERE/'extra.json').read_bytes())
    check([len(x) for x in [live, more, extra]] == [437, 5, 7], 'totals')
    paths = live + more + extra
    check(len(set(x['path'] for x in paths)) == 449, 'paths')
    sys.path[:0] = [str(a.root), str(a.pipeline)]
    import check as pipeline
    shorten = pipeline.load_shorten(a.shorten)
    def replay(x):
        path = x['path']
        root = a.pipeline.parent.parent if path.startswith('experiments/hia_native_pipeline/') else a.delta if x in extra else a.root
        raw = pinned(root/path, x.get('v1_sha256') or x['source_sha256'])
        args = x['command']
        if args[0] == 'hia-x64':
            args = args[1:]
        head = b''
        if args[0] == 'exports':
            head = b'HBE1'+struct.pack('<I', int(args[1]))+b'exports('+args[2].encode()+b')\n'
        elif args[0] == 'bounded-flat':
            head = b'HBR1'
        else:
            check(args[0] in ('elf', 'flat', 'exec-wide'), path)
        inputs = [raw]
        if 'v1_sha256' in x:
            short, _ = shorten(raw)
            check('v2_sha256' not in x or identity(short) == x['v2_sha256'], path)
            inputs.append(short)
        for payload in inputs:
            c = subprocess.run([a.assembler], input=head+payload, capture_output=True, env={}, timeout=90)
            check(c.returncode == 0 and not c.stderr and len(c.stdout) == x['bytes']
                  and identity(c.stdout) == x['sha256'], (path, c.returncode, len(c.stdout), len(inputs)))
        return dict(path=path, source=[identity(s) for s in inputs], mode=args[0],
                    bytes=x['bytes'], result=x['sha256'])
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        rows = []
        for r in pool.map(replay, paths):
            rows.append(r)
            if len(rows) % 50 == 0:
                print(len(rows), file=sys.stderr, flush=True)
    pinned(a.assembler, PROGRAM)
    return dict(schema='hia.single.replay.v1', assembler_sha256=PROGRAM,
                modes=dict(Counter(x['mode'] for x in rows)), base=len(live)+len(more),
                additions=len(extra), paired=sum(len(x['source'])==2 for x in rows),
                requests=sum(len(x['source']) for x in rows), output_bytes=sum(x['bytes'] for x in rows),
                paths=len(rows), ledger_sha256=identity(json.dumps(rows,sort_keys=True).encode()),
                deferred=dict(v6=4, primitive_json=51, composite_json=5))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for key in ['root','pairs','products','assembler','pipeline','shorten','delta']:
        p.add_argument('--'+key, type=lambda v:Path(v).resolve(strict=True), required=True)
    p.add_argument('--jobs', type=int, choices=range(1,5), default=2)
    print(json.dumps(run(p.parse_args()), indent=2, sort_keys=True))
