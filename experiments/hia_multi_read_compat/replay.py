"""Closed-fixture differential replay. No calls to the named resources."""
from argparse import ArgumentParser
from collections import Counter
from copy import copy
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import RAW_SHA, CORE_SHA, FLAT_SHA, digest, need, read, variant

FIXTURE = '5d0933e2949bdcb5ebce6ab8a23058c4b8d8fdb447a48ad7575d5f7811a58912'
BASE = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'


def stamp(obj):
    return digest(json.dumps(obj, sort_keys=True, separators=(',', ':')).encode())


def normalized(function):
    # Inline pure literal definitions only. Preserve instruction order, type,
    # target block identities, operands, attributes, effects and terminal edges.
    names = {}
    def bind(values):
        out = []
        for value in values:
            name = value['name']
            need(set(value) == {'name', 'type'}, value)
            token = ('param', len(out), value['type'])
            if name in names:
                need(names[name] == token, name)
            names[name] = token
            out.append(token)
        return out
    def edge(item):
        if isinstance(item, list):
            return [edge(v) for v in item]
        if isinstance(item, dict):
            return {k: edge(v) for k, v in item.items()}
        if isinstance(item, str) and item.startswith('v') and item[1:].isdigit():
            return names[item]
        return item
    result = dict(function, params=bind(function['params']), blocks=[])
    for block in function['blocks']:
        names = {}
        ops = []
        params = bind(block['params'])
        for ins in block['ops']:
            args = [names[k] for k in ins['args']]
            out = ins['out']
            need(all(set(x) == {'name', 'type'} for x in out), 'outputs')
            if ins['op'] == 'const':
                need(len(out) == 1 and not args and set(ins['attrs']) == {'value'}, 'literal')
                names[out[0]['name']] = ('literal', out[0]['type'], ins['attrs']['value'])
                continue
            step = len(ops)
            for j, var in enumerate(out):
                need(var['name'] not in names, 'ssa')
                names[var['name']] = ('step', step, j)
            ops.append(dict(ins, args=args, out=[x['type'] for x in out]))
        result['blocks'].append(dict(block, ops=ops, params=params, term=edge(block['term'])))
    return result


def shape(before, after, official):
    old, patched, current = [d['functions'] for d in (before, after, official)]
    need(all(len(f) == 53 for f in (old, patched, current)), 'function count')
    need(dict(before, functions=[]) == dict(after, functions=[]) == dict(official, functions=[]),
         'module')
    need([i for i in range(53) if old[i] != patched[i]] == [15], 'change set')
    need([i for i in range(53) if old[i] != current[i]] == [15], 'upstream change set')
    ops = old[15]['blocks'][1]['ops']
    changed = patched[15]['blocks'][1]['ops']
    need(ops[17] == {'args': ['v9', 'v32'], 'attrs': {'function': 'f25'}, 'op': 'call',
                     'out': [{'name': 'v33', 'type': 'u64'}]}, 'old expression')
    need(changed[17] == {'args': [], 'attrs': {'value': 0}, 'op': 'const',
                         'out': ops[17]['out']}, 'new expression')
    need(changed[:17]+[ops[17]]+changed[18:] == ops, 'only one expression')
    need(normalized(patched[15]) == normalized(current[15]), 'alpha and literal equivalence')
    need(normalized(patched[15]) != normalized(old[15]), 'reference differs')
    return stamp(normalized(patched[15]))


def prepare_all(biz, s, sources, raws):
    api = biz.base
    trials = {}
    for i in s.ALL:
        a, b = (api.prepare(i, {'abi': s.ABI}) for _ in range(2))
        need(a.body == b.body and a.image == sources[i]['output'] and
             a.program.canonical_bytes == b.program.canonical_bytes, ('fresh build', i))
        trials[i] = a
    old, new, official = raws
    need(trials[656].raw == old and trials[649].raw == official, 'bodies')
    from hepta.hia_agent_assembly import assemble_program

    ir = assemble_program(new)
    standard = trials[649]
    proof = shape(trials[656].program.as_dict(), ir.as_dict(), standard.program.as_dict())
    need(digest(new) == RAW_SHA and digest(ir.canonical_bytes) == CORE_SHA, 'candidate IR')
    ops = {op['op'] for f in ir.as_dict()['functions'] for b in f['blocks'] for op in b['ops']}
    need(ops <= api.PURE and 'exports' not in ir.as_dict(), 'operation set')
    bodies = [api.e.entry.build(api.rt.tool, new) for _ in range(2)]
    need(bodies[0] == bodies[1] and digest(bodies[0]) == FLAT_SHA, 'candidate image')
    need(bodies[0].startswith(api.e.entry.PROLOGUE), 'entry')
    obj = copy(trials[656])
    obj.raw, obj.program, obj.body, obj.image, obj.checks = new, ir, bodies[0], FLAT_SHA, []
    obj.row = dict(obj.row, source=RAW_SHA, core=CORE_SHA, output=FLAT_SHA,
                   output_bytes=len(obj.body), path='compatibility.hepta')
    locations = [i for i, (a, b) in enumerate(zip(obj.body, standard.body, strict=True)) if a != b]
    need((len(locations), min(locations), max(locations)) == (659, 131960, 138333), 'image delta')
    details = dict(source=RAW_SHA, core=CORE_SHA, image=FLAT_SHA, bytes=len(obj.body),
                   normalized_f15=proof, unchanged_functions=52, compared_image=standard.image,
                   original_image=trials[656].image, changed_image_bytes=len(locations),
                   first_difference=min(locations), last_difference=max(locations))
    return trials, obj, details


class Trace:
    def __init__(self, api, s, trials, body):
        self.api, self.s, self.trials, self.body = api, s, trials, body
        self.frames, self.work, self.markers = [], {}, []
        self.steps, self.size = 0, 0
        self.by_id = Counter()

    def __call__(self, i, label, raw, answer, role='positive', stream=None, start=False):
        s = self.s
        main = i in s.IDS
        t = self.body if main else self.trials[i]
        if stream is not None:
            key = i, stream
            need((i in s.STREAM) and start == (key not in self.work), label)
            initial = bytes(s.WORK[i]) if start else self.work[key]
            n, out, state, c = self.api.prior_state(t, label, raw, bytes(s.OUT), initial)
            self.work[key] = bytes(state)
        else:
            n, out, state, c = self.api.pair(t, label, raw, s.OUT, s.WORK[i])
        payload = b'' if answer == s.BAD else answer
        number = s.BAD if answer == s.BAD else (64 if stream is not None else len(payload))
        need(n == number and out == payload.ljust(s.OUT, b'\0'), ('oracle', label, n))
        # Both historical copies of each child have identical source and images.
        kid = {656: 649, 647: 654, 655: 648}.get(i, i)
        if i != kid and not main:
            need(self.trials[kid].image == t.image and self.trials[kid].raw == t.raw, 'child copies')
        self.frames.append([kid, digest(raw), c['initial'], c['readback'], n, role])
        if main and payload[64:72] == b'HRCODEC1':
            begin = int.from_bytes(state[304:312], 'little') + 66048
            need(payload[64:] == state[begin:begin+len(payload)-64], 'embedded message')
            self.markers.append((len(self.frames)-1, bytes(out), bytes(state), begin))
        self.steps += c['steps']
        self.size += c['bytes_compared']
        self.by_id[i] += 1
        return bytes(out[:len(payload)])

    def result(self):
        return dict(calls=len(self.frames), bytes_compared=self.size, vm_steps=self.steps,
                    trace_sha256=stamp(self.frames), calls_by_index=dict(self.by_id))


def inspect_old(legacy, corrected, size):
    # Until the first old non-empty digest request every preceding return,
    # workspace, message and input is identical. Only the reserved u64 differs
    # in the outgoing request and the retained packet at this transition.
    n0, out0, before, base0 = legacy.markers[0]
    n1, out1, after, base1 = corrected.markers[0]
    need(n0 == n1 and base0 == base1 and legacy.frames[:n0] == corrected.frames[:n1], 'prefix')
    need(legacy.frames[n0][:3] == corrected.frames[n1][:3], 'same input')
    changed = []
    for left, right, at in ((out0, out1, 64+16), (before, after, base0+16)):
        need(left[:at] == right[:at] and left[at+8:] == right[at+8:], 'other bytes')
        need(left[at:at+8] == size.to_bytes(8, 'little') and right[at:at+8] == bytes(8), 'word')
        changed.append([k for k in range(8) if left[at+k] != right[at+k]])
    need(changed[0] == changed[1], 'word copies')
    need(len(legacy.frames) == n0+4 and
         [c[4] for c in legacy.frames[n0+1:]] == [0xffffffff]*3, 'two children and failed resume')
    return dict(equal_frames=n0, word_before=size, word_after=0, changed_word_bytes=changed[0])


def replay(api, s, trials, obj):
    cases = (('alpha', s.LATIN, 64), ('two', s.MIXED, 64),
             ('one', (('single', b'x'),), 1), ('wide', (('wide', b'z'*256),), 256),
             ('empty', s.EMPTY, 64), ('pair', s.TWO_EMPTY, 64),
             ('ceiling', s.TOO_LONG, 4), ('utf8', s.BROKEN, 8))
    results = []
    for name, items, limit in cases:
        row = {'case': name}
        traces, outputs = [], []
        for title, i, body in (('legacy', 656, trials[656]), ('official', 649, trials[649]),
                               ('patched', 649, obj)):
            trace = Trace(api, s, trials, body)
            # Sequence's 649 contract expects zero at the codec edge. Trace routes
            # every main call to the selected immutable object. No donor frames.
            data = s.Sequence(trace, i, name, items, limit).run()
            traces.append(trace)
            outputs.append(data)
            row[title] = trace.result()
        old, current, changed = traces
        need(current.frames == changed.frames and outputs[1] == outputs[2], ('same calls', name))
        if name in ('alpha', 'two', 'one', 'wide'):
            need(outputs[0] is None and outputs[2] == s.json_result(items), ('corrected', name))
            row['delta'] = inspect_old(old, changed, len(items[0][1]))
        else:
            need(old.frames == current.frames and outputs[0] == outputs[1], ('unchanged', name))
            need((outputs[0] is None) == (name in ('ceiling', 'utf8')), ('outcome', name))
        row['final_json'] = None if outputs[2] is None else digest(outputs[2])
        results.append(row)
    return results


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base', 'fixtures'):
        cli.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    sources = [json.loads(l) for l in read(args.ledger, LEDGER).splitlines()]
    raws = variant(args.runtime)
    read(args.base/'business.py', BASE)
    read(args.fixtures/'samples.py', FIXTURE)
    sys.path[:0] = [str(args.fixtures), str(args.base)]
    import samples as s
    import business as biz

    with biz.setup(args):
        trials, obj, details = prepare_all(biz, s, sources, raws)
        cases = replay(biz.base, s, trials, obj)
    all_runs = [case[k] for case in cases for k in ('legacy', 'official', 'patched')]
    print(json.dumps(dict(builds=2*(len(trials)+1), candidate=details, cases=cases,
                          total_calls=sum(run['calls'] for run in all_runs),
                          total_bytes=sum(run['bytes_compared'] for run in all_runs)),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
