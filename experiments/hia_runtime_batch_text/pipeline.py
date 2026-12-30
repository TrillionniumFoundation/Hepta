"""Exercise only fixed, local arithmetic and text modules from the Runtime ledger."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from oracle import (ABI, BAD, MORE, EXAMPLES, OUT, WORK, TITLE, difference, formatted,
                    frame, dependencies, packets, q, result, words)
from receipt_ledger import LEDGER, digest, need, read

BASE = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
ROUTES = dict(current=(267, 266, 259, 394, 395, 329), history=(767, 773, 772, 777, 778, 775))
NEW = (259, 266, 772, 773)
IDS = sorted({262, 263, 265, 268}.union(*ROUTES.values()))


class Driver:
    def __init__(self, biz, ledger):
        self.adapter = biz.base
        self.by_id = {}
        for i in IDS:
            need(not ledger[i]['elf'] and ledger[i]['route'] == 'plain', i)
            t, second = (self.adapter.prepare(i, {'abi': ABI}) for _ in range(2))
            need(t.image == ledger[i]['output'] and t.body == second.body and
                 t.program.canonical_bytes == second.program.canonical_bytes, ('assembly', i))
            self.by_id[i] = t

    def direct(self, i, name, data, expected=None, returned=None, cap=OUT):
        need(i not in NEW and 0 < cap <= OUT, 'fixed helper')
        n, out, _, receipt = self.adapter.pair(self.by_id[i], name, data, cap, WORK)
        need(0 < n <= cap, (i, name, 'helper result', n))
        if expected is not None:
            need(out == expected.ljust(cap, b'\0') and n == (returned or len(expected)),
                 (i, name, 'independent oracle'))
        seen = bytes(out[:n if expected is None else len(expected)])
        receipt.update(role='dependency', packet=digest(data), payload=digest(seen))
        return seen

    def resolve(self, ex, scope, route, i, data, expected, denied=False):
        # Local ABI context for a child call. 1 and 4 identify the two text modules.
        _, plan, apply, endpoint, line, editor = route
        need(i in (plan, apply), 'text parent')
        number = 1 if i == plan else 4
        helpers = {2: endpoint, 3: line} if i == plan else {5: editor}
        calls = [] if expected == BAD else list(dependencies(ex, number))
        state = bytearray(WORK)
        state[-136:-120] = q(3, number)
        output = bytes(OUT)
        for step in range(1, 14):
            label = scope+'-'+str(i)+'-'+str(step)
            n, output, work, receipt = self.adapter.prior_state(
                self.by_id[i], label, data, output, bytes(state))
            receipt.update(packet=digest(data), fixture=scope, sequence=step)
            if n != MORE:
                need(step == len(calls)+1, 'missing child')
                value = expected if type(expected) is int else len(expected)
                payload = b'' if type(expected) is int else expected
                need(n == value and output == payload.ljust(OUT, b'\0'), (i, scope, 'final', n))
                receipt.update(denied=denied, role='reject' if denied else 'positive',
                               payload=digest(payload))
                return bytes(output[:len(payload)])

            state = bytearray(work)
            need(state[-256:-248] == b'HIACAL01' and state[-136:-120] == q(3, number), 'local call')
            seq, slot, src, at, size, dst, target, cap = words(state, WORK-248, 8)
            need(seq == step and src == dst == 2 and slot in helpers
                 and state[-184:-144] == bytes(40), 'child declaration')
            need(24576 <= at < at+size <= target < target+cap <= WORK-256 and cap <= OUT, 'slices')
            request = bytes(state[at:at+size])
            need(step <= len(calls), 'extra child')
            wanted, packet, reply = calls[step-1]
            need(slot == wanted and request == packet, (scope, step, 'child input'))
            answer = self.direct(helpers[slot], label, request, reply, cap=cap)
            receipt.update(role='handoff', child=helpers[slot], child_input=digest(request),
                           child_output=digest(answer))
            state[target:target+len(answer)] = answer
            state[-184:-144] = q(0, len(answer), seq, 1, 0)
        raise ValueError('fixture depth')

    def run(self, route_name, route, ex):
        prep, plan_id, apply_id, _, _, editor = route
        name = route_name+'-'+ex.name
        packet, params, wrapped, packed, expected = packets(ex)
        unit = self.direct(263, name, packet, params, 64)
        bundle = self.direct(265, name, packet, wrapped, 128)
        need(unit == bundle[128+len(TITLE):], 'nested JSON unit')
        before = ex.before
        text = self.direct(editor, name, frame(b'HEDIT001', 1, len(before), 0, 0, 0)+before,
                           formatted(b'HEDRES01', before, 0, True))
        req = frame(b'HBPIQ002', 1, len(unit), len(text), 0, 0, 0, 0)+unit+text
        parsed = self.direct(prep, name, req, packed, 64)
        plan = self.resolve(ex, name, route, plan_id, parsed[64:], expected, ex.stale)
        if ex.stale:
            return
        apply = frame(b'HBACT001', 0, len(before), len(plan), 0, 0, 0, 0)+before+plan
        edited = self.resolve(ex, name, route, apply_id, apply, result(ex), ex.conflict)
        if ex.conflict:
            return
        after = edited[80:]
        lengths = (len(before), len(after), len(plan))
        body = before+after+plan
        current, legacy = difference(ex, after)
        a = self.direct(262, name, frame(b'HBDFQ002', 0, *lengths, 0, 0, 0)+body, current, 64)
        b = self.direct(268, name, frame(b'HBDIFF01', *lengths, 0, 0, 0, 0)+body, legacy)
        need(a[64:] == b[32:], name)
        if ex.name == 'insert':
            self.resolve(ex, name+'-short', route, plan_id, parsed[64:-1], BAD, True)
            self.resolve(ex, name+'-short', route, apply_id, apply[:-1], BAD, True)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base'):
        cli.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    _, ledger = read(args.ledger, {LEDGER})
    need(digest((args.base/'business.py').read_bytes()) == BASE, 'adapter')
    sys.path.insert(0, str(args.base))
    import business as biz

    with biz.setup(args):
        driver = Driver(biz, ledger)
        for key, route in ROUTES.items():
            for ex in EXAMPLES:
                driver.run(key, route, ex)
        for i, trial in sorted(driver.by_id.items()):
            row = dict(trial.report(), assemblies=2)
            print(json.dumps(row, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
