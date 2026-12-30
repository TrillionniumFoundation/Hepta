"""Compare pinned outputs for 441 pairs of text inputs and the other 61 sources."""
import argparse
import ast
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

APP = '57f161dee32fe0cf11e2ae53434e8ed444b82eeec9ba3b276edded28afc4038a'
PAIRS = '271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'
INVENTORY = 'f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1'
LIMITS = 'f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26'
SHORTEN = '1261e161d6e3305abfa89d9eeb09c32110b08fedce10c0dcbac6f3c1e5002910'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, 'unexpected identity for '+str(path))
    return data


def load_shorten(path):
    from hepta.hia_agent_assembly import _BLOCK, _FUNCTION
    raw = pinned(path, SHORTEN)
    fn, = [n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == 'shorten']
    env = dict(Counter=Counter, re=re, _BLOCK=_BLOCK, _FUNCTION=_FUNCTION)
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(path), 'exec'), env)
    return env['shorten']


def frame(mode):
    if mode in (['flat'], ['exec-wide'], ['elf']):
        return b''
    if mode == ['bounded-flat']:
        return b'HBR1'
    if mode == ['v6-elf']:
        return b'HBV1'
    if len(mode) == 3 and mode[0] == 'exports':
        return b'HBE1' + struct.pack('<I', int(mode[1])) + b'exports(' + mode[2].encode('ascii') + b')\n'
    raise ValueError('unrecognized explicit route')


def bind(args):
    global ROOT, NOMINAL, TOOL, SHORT
    ROOT, NOMINAL, TOOL = args.root, args.nominal, args.tool
    sys.path[:0] = [str(args.root), str(args.allocator)]
    pinned(TOOL, APP)
    pinned(args.allocator / 'limits.py', LIMITS)
    SHORT = load_shorten(args.shorten)


def examine(row):
    from limits import limited
    source = ROOT / row['path']
    mode = row['command']
    if 'v1_sha256' in row:
        raw = pinned(source, row['v1_sha256'])
        short, _ = SHORT(raw)
        require(digest(short) == row['v2_sha256'], 'changed spelling '+str(source))
        inputs = [raw, short]
        group, prefix = 'paired', b''
    else:
        raw = pinned(source, row['source_sha256'])
        group, mode = mode[0], mode[1:]
        if group == 'hia-json-core':
            prefix = b'HBJ1'
            group = 'primitive-json'
            if row['profile'].startswith('hepta.hia.composite.'):
                from hepta.hia_program import verify_program
                obj = json.loads(raw)
                ref = verify_program(obj).canonical_bytes
                if (obj['schema'] in ('hepta.hia.composite.v1','hepta.hia.composite.v3')
                        and len(obj['types']) == 1 and obj['types'][0]['kind'] in ('record', 'enum')):
                    require(mode == ['elf'] and digest(ref) == row['payload_sha256'], 'wrong record mode')
                    prefix = b'HBC1'
                    group = obj['types'][0]['kind']+'-json'
                else:
                    raw = pinned(NOMINAL / (source.stem+'.core.json'), row['payload_sha256'])
                    require(raw == ref, 'unexpected pre-lowering')
                    group = 'prelowered-json'
        else:
            require(group == 'hia-x64' and row['profile'] == 'assembly_v2', 'unknown text route')
            prefix, group = b'', 'original-v2'
        if group not in ('record-json','enum-json'):
            require(digest(raw) == row['payload_sha256'], 'changed payload')
        inputs = [raw]
    prefix += frame(mode)
    outputs = []
    for body in inputs:
        child = limited(TOOL, prefix + body, build=True, mib=128)
        require(child.returncode == 0 and not child.stderr and len(child.stdout) == row['bytes']
                and digest(child.stdout) == row['sha256'], (row['path'], mode, child.returncode,
                                                           len(child.stdout), digest(child.stdout)))
        outputs.append(child.stdout)
    require(outputs[0] == outputs[-1], 'different output for shorthand')
    return group, mode[0], len(inputs), len(outputs[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['root', 'allocator', 'tool', 'shorten', 'inventory', 'ledger', 'nominal']:
        parser.add_argument('--'+name, required=True, type=lambda s: Path(s).resolve(strict=True))
    parser.add_argument('--jobs', type=int, default=2, choices=range(1, 5))
    args = parser.parse_args()
    rows = [json.loads(line) for line in pinned(args.ledger, PAIRS).splitlines()]
    require(len(rows) == 441, 'incomplete text corpus')
    rows.extend(json.loads(pinned(args.inventory, INVENTORY))['products'])
    require(len(rows) == len({row['path'] for row in rows}) == 502, 'wrong path count')
    counts, modes, volume = Counter(), Counter(), Counter()
    requests = 0
    with ProcessPoolExecutor(max_workers=args.jobs, initializer=bind, initargs=(args,)) as pool:
        for i, (group, mode, runs, size) in enumerate(pool.map(examine, rows), 1):
            counts[group] += 1
            modes[group+' '+mode] += 1
            volume[group] += size
            requests += runs
            if i % 50 == 0 or i == len(rows):
                print(f'{i} paths and {requests} requests verified', file=sys.stderr, flush=True)
    print(json.dumps(dict(paths=counts, modes=modes, original_output_bytes=volume, requests=requests,
                          paired_inputs_sha256=PAIRS, inventory_sha256=INVENTORY, executable_sha256=APP,
                          application_outputs_executed=False), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
