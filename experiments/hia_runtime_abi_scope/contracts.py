"""Disjoint ABI evidence for the 324-path gap after the storage replay."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'hia_runtime_linux_replay'))
from catalog import EXP, ROOT, PRIOR, SOURCE, digest, inventory, lines, load_refs, need, pin, references

SCOPE = '5d4788f510095baea27bca54e2992a3f0edb47356a05e0860043b381927d748b'
ABI = '6c1ae05e952817c0d81b43931a9ff13400b64e560da94bf10cb63cba067f2983'
GAP = 'c4a8aa2c49f47999a103607d84b6dc47bd31553dc11247c0060ca3d526ce6f6a'
READERS = '2523f3afb37fe3ce5a10029a75cfeda92333e18d9a0c72534f055ff3e9198133'
CONTRACTS = '44dca01c9416a04c347e05a8b81a2026213918878cd54f3fcefb1979f45bad0b'
PORTABLE = 'f8971332592a2754d279c2675a798c4cc8468b7cd844ae4e8082f97dbfb17ac8'
DONE = {349, 374, 380, 418, 419, 462, 468, 475, 483, 512, 529, 535}
ARCHIVE = {
    'driver': '3bb3f1c259b9b71fa0081599d7d3cf9ebc5ec107a8e0a0c598822407450604e3',
    'coverage': '2248aee9e4f24e4a7c28fe8c5234be0a15d61f9c031e8622f2d16b3e7b79df55',
    'protocol': 'b1fed04b95c2a05ff93d5bcbcb244c1054349ec644fd932b1976be9f975f7572',
    'scaled': '9b1f0195372bb1c33fc13cd4446e14864d1fd290560c0356d38058588c25f434',
    'runtime': 'ba7bed4e44a368a79bec8f2ce00ebb706c952e467fd34646103c7f43f02d3c3c'}
TRIPLE = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
KEYS = 'case denied status capacity initial initial_output output state steps'.split()
TOTALS = {'state': 93, 'prefix': 2, 'nullary': 1, 'wide': 1}


def encode(records):
    return b''.join((json.dumps(r, sort_keys=True, separators=(',', ':'))+'\n').encode() for r in records)


@lru_cache(maxsize=16)
def zero(n):
    need(0 < n <= 48 << 20, 'zero witness bound')
    return digest(bytes(n))


def state_case(raw):
    if 'vm_steps' in raw:  # 48 MiB compatibility frame from the scaled caller
        raw = dict(raw, steps=raw['vm_steps'], initial=raw['initial'][1],
                   initial_output=raw['initial'][0], state=raw['work'])
    item = {key: raw[key] for key in KEYS}
    item.update(packet_bytes=0, packet=digest(b''))
    return item


def witness(c):
    return (not c['denied'] and c['initial'] != zero(c['capacity'][1])
            and (c['state'] != c['initial'] or c['output'] != c['initial_output']))


def build(runtime):
    scope = lines(pin(EXP/'hia_runtime_input_scope/paths.jsonl', SCOPE))
    paths = lines(pin(EXP/'hia_runtime_entries/paths.jsonl', ABI))
    sources = lines(pin(EXP/'hia_runtime_corpus/sources.jsonl', SOURCE))
    gap = [r for r in lines(pin(EXP/'hia_runtime_memory_packing/remaining.jsonl', PRIOR))
           if r['index'] not in DONE]
    need(len(gap) == 324 and digest(encode(gap)) == GAP, 'storage checkpoint')
    use = {r['index']: r for r in scope}
    readers = [r for r in gap if use[r['index']]['usage'] == 'bytes']
    need(len(readers) == 227 and digest(encode(readers)) == READERS, 'static byte readers')
    archive = {key: {r['path']: r for r in lines(pin(EXP/f'hia_{key}_entries/observed.jsonl', stamp))}
               for key, stamp in ARCHIVE.items()}
    portable = json.loads(pin(HERE/'portable.json', PORTABLE))
    fresh = portable['records']
    refs = load_refs(runtime)
    literals = references(refs)
    expected, scalar, original, kind, selected = {}, {}, {}, {}, {}
    for row in gap:
        i = row['index']
        s, a = use[i], paths[i]
        need(row['path'] == s['path'] == a['path'] and row['group'] == s['group']
             and sources[i] == [s['path'], s['source'], s['route']], ('source', i))
        if s['usage'] == 'bytes':
            continue
        pin(runtime/s['path'], s['source'])
        selected[i] = s
        if i in (1, 11):
            k = 'nullary' if i == 1 else 'wide'
            t = scalar[i] = archive['runtime'][s['path']]
            need(s['usage'] == 'non-buffer' and a['abi'] == t['abi']
                 and t['index'] == i and t['source'] == s['source'], ('scalar', i))
            kind[i] = k
            continue
        need(a['abi'] == TRIPLE and s['form'] == 'flat', ('ABI', i))
        if i in (328, 623):
            need(s['usage'] == 'length' and s['reads'] == ['buffer.len'], 'length')
            kind[i] = 'prefix'
            cases = []
            for (j, label), v in literals.items():
                if j != i:
                    continue
                size, out, width = v['size']
                cases.append(dict(case=label, denied=v['role'] == 'reject', capacity=[out, width],
                                  status=v['result'], steps=v['steps']+v['entries'],
                                  packet_bytes=size, packet=v['packet'], output=v['output'],
                                  initial_output=digest(bytes([90])*out), state=v['state'], initial=v['state']))
        else:
            need(s['usage'] == 'none' and not s['reads'], 'state')
            kind[i] = 'state'
            if row['group'] == 'prior.zero-readbuf':
                label, usage = a['history'].split('.')
                old = archive[label][a['previous']]
                need(usage == 'zero-readbuf' and all(c['bytes'] == 0 and c['packet'] == digest(b'')
                     for c in old['checks']), ('historic state', i))
                original[i] = old['object']
                cases = [state_case(c) for c in old['checks']]
            else:
                cases = [state_case(c) for c in fresh if c['index'] == i]
            need(any(map(witness, cases)), ('missing nonzero transition', i))
        need(cases and len(cases) == len({c['case'] for c in cases}), ('case labels', i))
        expected[i] = cases
    need(Counter(kind.values()) == TOTALS and len(original) == 78 and len(fresh) == 59
         and len({s['source'] for s in selected.values()}) == 60, 'ABI population')
    need(not {s['source'] for s in selected.values()} & {use[r['index']]['source'] for r in readers},
         'overlap with byte readers')
    all_state = [c for i in expected if kind[i] == 'state' for c in expected[i]]
    need(len(all_state) == 463 and sum(c['denied'] for c in all_state) == 84
         and sum(c['steps'] for c in all_state) == 141301, 'state reference set')
    need(scalar[1]['abi'] == {'work': ['u8']} and [c['match'] for c in scalar[1]['checks']] == [True, False],
         'nullary controls')
    wide = scalar[11]
    need([w['arity'] for w in portable['wide']] == [128, 108], 'integer ABI')
    for w in portable['wide']:
        symbol, n = w['name'], w['arity']
        need(wide['abi'][symbol] == ['u32']*(n+1)
             and [c['result'] for c in wide['checks'] if c['symbol'] == symbol] == w['values'],
             ('wide oracle', symbol))
    transcript = [dict(index=i, kind=kind[i], checks=scalar[i]['checks'] if i in scalar else expected[i])
                  for i in sorted(selected)]
    need(digest(encode(transcript)) == CONTRACTS, 'ordered reference transcript')
    return SimpleNamespace(selected=selected, kind=kind, expected=expected, original=original, scalar=scalar,
                           refs=refs, gap=gap, readers=readers, ids=sorted(selected))


def check(plan, rows, sources):
    need([r['index'] for r in rows] == plan.ids, 'missing, duplicate or out-of-order path')
    roles, states, adapters = Counter(), Counter(), {}
    for r in rows:
        i = r['index']
        s, k, source = plan.selected[i], plan.kind[i], sources[i]
        need(r['path'] == s['path'] == source['path'] and r['source'] == s['source'] == source['source']
             and r['core'] == source['core'], ('source and Core', i))
        if i in plan.scalar:
            need(encode([r]) == encode([plan.scalar[i]]), ('scalar and allocation transcript', i))
            roles[k] += len(r['checks'])
            continue
        header = '48425231' if s['route'] == 'bounded' else ''
        need(s['route'] in ('bounded', 'plain') and r['header'] == header
             and r['image'] == r['text'] == source['output'] == plan.original.get(i, r['image'])
             and r['abi'] == TRIPLE and r['format'] == 'flat', ('machine image', i))
        need(re.fullmatch('[0-9a-f]{64}', r['adapter'])
             and adapters.setdefault(r['image'], r['adapter']) == r['adapter'], ('caller', i))
        for c, ref in zip(r['checks'], plan.expected[i], strict=True):
            need(encode([c]) == encode([ref]) and 0 < c['steps'] <= 3_000_000, ('full case', i, ref['case']))
            if k == 'state':
                states['control' if c['denied'] else str(c['status'])] += 1
            roles[k] += 1
    need(roles == dict(state=463, prefix=12, nullary=2, wide=6), 'call accounting')
    return dict(abi_paths=97, abi_sources=60, per_abi=TOTALS, calls=dict(roles), state_status=dict(states),
                nonempty_gap=324, nonempty_added=0, nonempty_gap_sha256=GAP,
                static_byte_readers_in_gap=227, byte_readers_sha256=READERS)


if __name__ == '__main__':
    test = build(Path(sys.argv[1]).resolve(strict=True))
    print(json.dumps(dict(plan=TOTALS, contracts_sha256=CONTRACTS, state_references=463,
                          native_calls=0, nonempty_added=0)))
