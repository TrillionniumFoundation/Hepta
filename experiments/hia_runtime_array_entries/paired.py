"""Fixed, local-only Runtime array and regex fixtures. No pattern or input arguments."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vectors import ABI, BAD, cache, deltas, frame, q, unicode_values
from patterns import PATTERNS, SUBJECTS, check, hir, need, tree

LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
SUPPORT = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
BASE = '484d51d061bed336ff50ce8777f1072e69ed5977ea36b8d27facefcbec3e74ee'
GAPS = '37a13cf9e51128cd68b656d028e9176f8b9a69b88e7b0cb0f533a7a0ffa7ea83'
TEXT = '9067d812d591344b16eb6d5fbc0c28dd37ec8db21bc7b66b95ca11a823a3c018'
TABLE = '2f88dcfcd1f679869d98b1ef9aa6569da5a351505905d3e2cd2d805d36182ff0'
NEW = (319, 492, 494, 495, 497, 499, 603)
TABLE_USERS = (497, 492, 494, 499)
OUT = 4096
REGEX = 1_450_000
NORMAL = 3_000_000
COLD = 40_000_000
MORE = 0xffffffe0


def digest(data):
    return sha256(data).hexdigest()


def read(path, stamp):
    raw = path.read_bytes()
    need(digest(raw) == stamp, ('pin', path.name))
    return list(map(json.loads, raw.splitlines()))


def inventory(base, text, ledger):
    primary = read(base/'events.jsonl', BASE)
    extra = read(text/'events.jsonl', TEXT)
    gaps = {r['index']: r for r in read(base/'remaining.jsonl', GAPS)}
    sources = read(ledger, LEDGER)
    need((len(primary), len(extra), len(gaps), len(sources)) == (126, 18, 541, 791), 'scope')
    prior = {}
    for key in ('index', 'path', 'source', 'image'):
        a, b = ({r[key] for r in group} for group in (primary, extra))
        need(not a & b, ('prior overlap', key))
        prior[key] = dict(business=len(a), text=len(b), intersection=len(a & b), union=len(a | b))
    for r in primary+extra:
        entry = sources[r['index']]
        need(entry['source'] == r['source'] and entry['path'] == r['path']
             and entry['output'] == r['image'], 'previous identity')
    for r in extra:
        need(gaps.pop(r['index'])['path'] == r['path'], 'text coverage')
    for i in NEW:
        need(gaps[i]['path'] == sources[i]['path'] and gaps[i]['group'] ==
             ('handoff-only' if i == 497 else 'control-only'), i)
        need(not any(r['source'] == sources[i]['source'] for r in primary+extra), 'recount')
    return prior, gaps, sources


def initial_table_request():
    state = bytearray(REGEX)
    state[:16] = frame(b'HRGOWN01', 1)
    state[256:264] = b'HRGDAT01'
    state[-256:-184] = frame(b'HIACAL01', 1, 11, 2, 256, 8, 2, 8192, 171683)
    return bytes(state)


def attach(state, table):
    need(state == initial_table_request() and digest(table) == TABLE, 'table call')
    data = bytearray(state)
    data[8192:8192+len(table)] = table
    data[-184:-144] = q(0, len(table), 1, 1, 0)
    return bytes(data)


def compare(biz, trials):
    warm = {}
    table = None

    def invoke(i, name, raw, expected, *, state=None, pattern=None, budget=NORMAL, kind='positive'):
        nonlocal table
        t = trials[i]
        if i == 500:
            out, work = 171683, 65536
        else:
            out = OUT
            work = 2048 if i == 603 else 65536 if i == 319 else REGEX
        if i in TABLE_USERS and kind != 'table-request':
            if i not in warm:
                _, pending = invoke(i, 'table-request', raw, MORE, kind='table-request')
                warm[i] = attach(pending, table)
                budget = COLD
            state = warm[i]
        if state is None:
            status, result, workbuf, trace = biz.base.pair(t, name, raw, out, work, budget)
        else:
            need(len(state) == work, 'input state')
            status, result, workbuf, trace = biz.base.prior_state(
                t, name, raw, bytes(out), state, budget)
        if i in TABLE_USERS and kind != 'table-request':
            warm[i] = bytes(workbuf)
        category = 'reject' if expected == BAD else kind
        trace.update(denied=category == 'reject', role=category,
                     input_bytes=len(raw), input_sha256=digest(raw))
        if i == 500:
            need(status == out and digest(result) == TABLE, 'table')
            table = bytes(result)
        elif pattern is not None:
            need(0 < status <= out and not any(result[status:]), 'NFA bytes')
            trace['machine_hex'] = result[:status].hex()
            trace['equivalence'] = check(pattern, result[:status])
        else:
            useful = b'' if type(expected) is int else expected
            value = expected if type(expected) is int else len(expected)
            need(status == value and result == useful.ljust(out, b'\0'), (i, name, 'output'))
        return bytes(result[:status]), bytes(workbuf)

    invoke(500, 'table', b'HRGDAT01', TABLE, budget=COLD, kind='dependency')
    for name, raw, expected in unicode_values():
        invoke(499, name, raw, expected)
    for pos, expr in enumerate(PATTERNS):
        label = 'pattern-'+str(pos)
        text = expr.encode()
        syntax = frame(b'HRGAST02', 2, len(text))+text
        parsed, _ = invoke(497, label, syntax, tree(expr))
        reduced, _ = invoke(492, label, parsed, hir(expr))
        request = frame(b'HRGNFI01', 0, 16384, 1)+reduced
        nfa, _ = invoke(495, label, request, None, pattern=expr)
        for k, text in enumerate(SUBJECTS):
            encoded = text.encode()
            match = frame(b'HRGMAT01', len(nfa), len(encoded))+nfa+encoded
            invoke(494, label+'-'+str(k), match, q(re.search(expr, text) is not None))
    for i, raw in ((497, syntax), (492, parsed), (495, request), (494, match)):
        invoke(i, 'short', raw[:-1], BAD)
    for name, raw, expected in deltas():
        invoke(319, name, raw, expected)
    previous = None
    for name, raw, expected, state in cache():
        _, previous = invoke(603, name, raw, expected, state=previous)
        need(previous == state.ljust(2048, b'\0'), ('cache state', name))


def execute(args):
    _, _, ledger = inventory(args.base, args.text, args.ledger)
    need(digest((args.base/'business.py').read_bytes()) == SUPPORT, 'business adapter')
    sys.path.insert(0, str(args.base))
    import business as biz
    with biz.setup(args):
        trials = {}
        for i in (*NEW, 500):
            need(ledger[i]['route'] == 'plain' and not ledger[i]['elf'], (i, 'route'))
            first, again = (biz.base.prepare(i, {'abi': ABI}) for _ in range(2))
            need(first.body == again.body and first.image == ledger[i]['output']
                 and first.program.canonical_bytes == again.program.canonical_bytes,
                 (i, 'second assembly'))
            trials[i] = first
        compare(biz, trials)
        return [dict(trials[i].report(), assemblies=2) for i in sorted(trials)]


def main():
    parser = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base', 'text'):
        parser.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = parser.parse_args()
    args.part, args.of = 0, 1
    records = execute(args)
    for record in records:
        print(json.dumps(record, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
