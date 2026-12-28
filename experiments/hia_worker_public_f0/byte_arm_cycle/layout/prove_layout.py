"""Discharge layout obligations from the verified HIA IR. No native tools run."""
from copy import deepcopy
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import sys

import z3 as z


HERE = Path(__file__).resolve().parent.parent
SOURCE = '8a108d0f94d1623b63634f0cd73e6b9a91d659959c2b80de34e1f17cf8fdeac1'
VERIFIED = '3589f86fb37fcd94704f4aa282150df6833e6f8cdcab579e7338c921035e2032'
SIZES = (363645, 493107, 234854, 73353)
CELLS = tuple(range(2048, 2080, 8))
TOTAL = {k: sum(SIZES[:k])+16*k for k in (3, 4)}
PREFIX = {3: 777, 4: 1606}
BODY = 542
S, D, W = 'source', 'destination', 'workspace'


def need(outcome, label):
    if not outcome:
        raise ValueError(label)


def bv(value):
    return z.BitVecVal(value, 64)


def number(value):
    return z.simplify(value).as_long()


class Layout:
    """Translate the selected straight-line blocks and their outgoing values."""
    def __init__(self, functions):
        need([f['name'] for f in functions] == ['f'+str(i) for i in range(9)] and
             [f['entry'] for f in functions] == ['start']+['b0']*5+['start']*3, 'function entries')
        self.blocks = {(f['name'], b['id']): b for f in functions for b in f['blocks']}
        self.n, self.cursor, self.width, self.index, self.room, self.next = z.BitVecs(
            'n cursor width index room next', 64)
        self.slots = z.BitVecs('g c l e', 64)
        self.obligations = []
        self.controls = []

    def prove(self, name, given, goal, control=False):
        solver = z.SolverFor('QF_BV')
        solver.set(timeout=10000)
        solver.add(given)
        need(solver.check() == z.sat, 'unreachable premise '+name)
        solver.add(z.Not(goal))
        status = solver.check()
        need(status != z.unknown, 'solver unknown '+name)
        if control:
            need(status == z.sat, 'undetected error '+name)
            self.controls.append(name)
        else:
            need(status == z.unsat, 'unproved '+name)
            self.obligations.append(name)

    def lookup(self, cell):
        out = bv(0)
        for addr, value in zip(CELLS, self.slots, strict=True):
            out = z.If(cell == addr, value, out)
        return out

    def translate(self, fn, label, *params):
        block = self.blocks[fn, label]
        values = {item['name']: value for item, value in zip(block['params'], params, strict=True)}
        events = []

        def args(node):
            return tuple(values[k] for k in node['args'])

        binary = {'compare.lt': z.ULT, 'compare.gt': z.UGT, 'compare.ge': z.UGE,
                  'compare.le': z.ULE, 'compare.eq': lambda a, b: a == b,
                  'compare.ne': lambda a, b: a != b, 'bool.and': z.And, 'bool.or': z.Or,
                  'int.add.wrap': lambda a, b: a+b, 'int.sub.wrap': lambda a, b: a-b}
        for row in block['ops']:
            op, attrs = row['op'], row['attrs']
            data = args(row)
            if op in binary:
                result = binary[op](*data)
            elif op == 'const':
                result = bv(attrs['value'])
            elif op == 'int.cast':
                need(attrs == {'mode': 'wrap'} and row['out'][0]['type'] in ('u64', 'usize')
                     and data[0].size() in (8, 64), 'cast')
                result = data[0] if data[0].size() == 64 else z.ZeroExt(56, data[0])
            elif op == 'select':
                result = z.If(*data)
            elif op == 'buffer.len':
                result = {S: self.n, D: self.room}[data[0]]
            elif op == 'buffer.load.u64.le':
                events.append((op, *data))
                result = {S: self.width, W: self.lookup(data[1])}[data[0]]
            elif op == 'buffer.load':
                # Only one byte read by f8. Prove the address independently of its value.
                events.append((op, *data))
                result = z.BitVec('loaded_byte', 8)
            elif op in ('buffer.store.u64.le', 'buffer.store', 'buffer.copy_range', 'buffer.fill_range'):
                need(not row['out'], 'unexpected store result')
                events.append((op, *data))
                continue
            elif op == 'call' and attrs == {'function': 'f1'}:
                need((fn, label, data) == ('f0', 'check', (S, D, W)), 'digest inputs')
                result = z.ZeroExt(32, z.BitVec('returned', 32))
                events.append(('f1', result))
            elif op == 'call' and attrs == {'function': 'f6'}:
                need(fn == 'f0' and label in ('check0', 'check1') and data[0] == D, 'approval inputs')
                result = z.BitVec(label+'_answer', 64)
                events.append(('f6', result, *data[1:]))
            elif op == 'call' and attrs == {'function': 'f8'}:
                need(fn == 'f2' and label == 'b1', 'foreign reader')
                events.append(('f8', *data))
                result = z.BitVec('loaded_byte', 8)
            elif op == 'call':
                need(attrs == {'function': 'f7'} and fn == 'f0' and label == 'part', 'foreign call')
                events.append(('f7', *data))
                result = self.next
            else:
                raise ValueError('unmodelled instruction '+op)
            (dest,) = row['out']
            values[dest['name']] = result
        terminator = block['term']
        kind = terminator['op']
        if kind == 'ret':
            (result,) = terminator['values']
            return values[result], events, {}
        if kind == 'jump':
            return True, events, {terminator['target']: args(terminator)}
        need(kind == 'branch', 'unknown control flow')
        yes, no = terminator['then'], terminator['else']
        return values[terminator['cond']], events, {
            'then': yes['target'], 'else': no['target'], yes['target']: args(yes), no['target']: args(no)}

    def branch(self, fn, label, params, yes, no, bad=()):
        cond, events, edges = self.translate(fn, label, *params)
        need((edges['then'], edges['else']) == (yes, no) and edges[no] == bad, 'unexpected control flow')
        return cond, events, edges[yes]

    def acceptance(self):
        n, at, width = self.n, self.cursor, self.width
        size = z.Or(n == TOTAL[3], n == TOTAL[4])
        fit, events, initial = self.branch('f0', 'start', (S, D, W), 'init', 'reject')
        need(not events and initial[:3] == (S, D, W), 'input buffers')
        self.prove('input extents', True, z.And(fit == size, initial[3] == n, initial[4] == (n == TOTAL[4])))
        _, events, jumps = self.translate('f0', 'init', *initial)
        (fill,) = events
        need(fill[:2] == ('buffer.fill_range', W) and tuple(map(number, fill[2:])) == (2048, 32, 0),
             'empty slot initialization')
        loop = jumps['walk']
        need(loop[:3] == (S, D, W) and number(loop[-1]) == 0, 'walk initialization')
        self.prove('cursor initialization', size, z.And(loop[3] == n, loop[4] == (n == TOTAL[4])))
        current = (*loop[:-1], at)
        more, events, edges = self.translate('f0', 'walk', *current)
        need(not events and (edges['then'], edges['else']) == ('part', 'verify') and
             edges['part'] == current and edges['verify'] == current, 'walk edges')
        self.prove('walk guard', size, more == z.ULT(at, n))
        ok, events, back = self.branch('f0', 'part', current, 'walk', 'reject')
        (call,) = events
        need(call[:3] == ('f7', S, W) and back[:-1] == loop[:-1], 'walk call')
        self.prove('advance or reject', size, z.And(call[3] == n, call[4] == at, back[-1] == self.next,
                                                    ok == (self.next != 0)))
        success, events, handoff = self.branch('f0', 'verify', current, 'check', 'reject')
        need(handoff == (S, D, W) and len(events) == 4 and
             all(e[:2] == ('buffer.load.u64.le', W) and number(e[2]) == addr
                 for e, addr in zip(events, CELLS, strict=True)), 'slot checks')
        complete = z.And(at == n, *[v != 0 for v in self.slots[:3]],
                         (self.slots[3] != 0) == (n == TOTAL[4]))
        self.prove('all requested roles present', size, success == complete)
        for fn, label, value in [('f7', 'deny', 0), ('f0', 'reject', 2**32-1)]:
            result, events, edges = self.translate(fn, label)
            need(not events and not edges and number(result) == value, 'failure path')
        active = z.And(size, z.ULT(at, n))
        room, events, params = self.branch('f7', 'start', (S, W, n, at), 'selectpart', 'deny')
        need(not events, 'read before guard')
        self.prove('header fits', active, room == z.UGE(n-at, 120))
        guard, events, args = self.branch('f7', 'selectpart', params, 'keep', 'deny')
        field, slot = events
        need(field[:2] == ('buffer.load.u64.le', S) and slot[:2] == ('buffer.load.u64.le', W),
             'slot read')
        self.prove('all header and table reads stay in bounds', z.And(active, room),
                   z.And(field[2] == at+112, z.UGT(field[2], at), z.ULE(field[2]+8, n),
                         z.Or(*[slot[2] == k for k in CELLS])))
        accept = z.And(room, guard)
        expected = [z.And(width == length, self.slots[j] == 0, z.UGE(n-at, length+16))
                    for j, length in enumerate(SIZES)]
        self.prove('only complete known and fresh roles', active, accept == z.Or(*expected))
        nxt, events, edges = self.translate('f7', 'keep', *args)
        (write,) = events
        need(not edges and write[:2] == ('buffer.store.u64.le', W), 'slot write')
        for j, length in enumerate(SIZES):
            self.prove('store and advance '+str(j), z.And(active, accept, width == length),
                       z.And(slot[2] == CELLS[j], write[2] == CELLS[j], write[3] == at+16,
                             z.UGT(write[3], at), z.ULT(write[3], nxt), nxt == at+length+16, z.ULE(nxt, n)))
        self.prove('wrong header offset', z.And(active, room), field[2] == at+113, True)
        self.prove('omit freshness', z.And(active, width == SIZES[0], self.slots[0] != 0),
                   accept == z.UGE(n-at, SIZES[0]+16), True)

    def read_gate(self):
        i, n, extent = self.index, self.n, z.BitVec('padded_extent', 64)
        guard, events, args = self.branch('f2', 'b0', (S, i, extent, W), 'b1', 'b2', (S, i, extent))
        need(not events, 'early data read')
        result, events, edges = self.translate('f2', 'b1', *args)
        (call,) = events
        need(not edges and call[:2] == ('f8', S) and call[3] == W, 'reader arguments')
        self.prove('canonical reader bounded by file length', True,
                   z.And(guard == z.ULT(i, n), call[2] == i,
                         result == z.ZeroExt(56, z.BitVec('loaded_byte', 8))))
        for (fn, name), block in self.blocks.items():
            if fn == 'f2' and name not in ('b0', 'b1'):
                need(not any(op['op'] == 'call' or op['op'].startswith('buffer.load')
                             for op in block['ops']), 'reader outside file')

    def workspace(self):
        """Track only write addresses and buffer identities in the digest helper."""
        def names(node):
            return [p['name'] for p in node['params']]

        def edges(node):
            term = node['term']
            if term['op'] == 'branch':
                return [term['then'], term['else']]
            if term['op'] == 'jump':
                return [term]
            need(term['op'] == 'ret', 'unknown edge')
            return []

        def inputs(fn, dest, src, count):
            reached = set()
            for (f, name), block in self.blocks.items():
                if f != fn:
                    continue
                for edge in edges(block):
                    if edge['target'] == dest:
                        reached.add(name)
                        need(edge['args'][:count] == names(block)[:count], 'changed index prefix')
            need(reached == set(src), 'unexpected predecessors '+dest)

        def value(block, key):
            defs = {o['out'][0]['name']: o for o in block['ops'] if o['out']}
            def expr(k):
                if k not in defs:
                    need(k in names(block), 'free variable')
                    return z.BitVec(k, 64)
                o = defs[k]
                if o['op'] == 'const':
                    return bv(o['attrs']['value'])
                if o['op'] == 'int.cast':
                    need(o['attrs']['mode'] == 'wrap' and o['out'][0]['type'] == 'usize', 'address cast')
                    return expr(o['args'][0])
                a, b = map(expr, o['args'])
                return {'int.add.wrap': a+b, 'int.mul.wrap': a*b, 'compare.lt': z.ULT(a, b)}[o['op']]
            return expr(key)

        writes = {}
        direct = []
        reader = []
        permitted = {'f1': {'f2', 'f3', 'f4', 'f5'}, 'f2': {'f8'}}
        for (fn, name), block in self.blocks.items():
            if fn not in ('f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f8'):
                continue
            if fn == 'f1':
                need([p['type'] for p in block['params'][:3]] == ['readbuf', 'mutbuf', 'mutbuf']
                     and all(e['args'][:3] == names(block)[:3] for e in edges(block)), 'buffer propagation')
            for o in block['ops']:
                if o['op'] == 'call':
                    callee = o['attrs']['function']
                    need(callee in permitted.get(fn, set()), 'unexpected buffer helper')
                    if callee == 'f5':
                        need(o['args'][0] == names(block)[2], 'table writer role')
                        writes.setdefault(name, []).append(value(block, o['args'][1]))
                    elif callee == 'f2':
                        reader.append((name, o['args'][0] == names(block)[0], o['args'][3] == names(block)[2]))
                elif o['op'].startswith('buffer.') and o['op'] not in (
                        'buffer.len', 'buffer.load', 'buffer.load.u64.le'):
                    need(o['op'] == 'buffer.store', 'unknown memory effect')
                    direct.append((fn, name, names(block).index(o['args'][0])))
        need(direct == [('f1', 'b26', 1), ('f5', 'b2', 0)] and reader == [('b14', True, True)],
             'unmodelled byte access')
        need({name: len(pos) for name, pos in writes.items()} ==
             {'b6': 72, 'b15': 1, 'b17': 1, 'b21': 8}, 'helper write inventory')
        static = writes['b6']+writes['b21']
        need(all(0 <= number(pos) <= 1080 for pos in static), 'fixed table store')

        # The index in parameter 5 is preserved around the inner loop, including
        # its back edge. Both dynamic stores are reached only from the relevant guard.
        for dest, src in [('b11', ['b10']), ('b13', ['b11', 'b14']), ('b14', ['b13']),
                          ('b15', ['b13']), ('b17', ['b16'])]:
            inputs('f1', dest, src, 6)
        for label, target, writer in [('b10', 'b11', 'b15'), ('b16', 'b17', 'b17')]:
            b = self.blocks['f1', label]
            need(b['term']['then']['target'] == target and b['term']['else']['target'] != target,
                 'unguarded store')
            guard = value(b, b['term']['cond'])
            alias = z.BitVec(names(b)[5], 64) == z.BitVec(names(self.blocks['f1', writer])[5], 64)
            self.prove('bounded dynamic store '+writer, z.And(guard, alias),
                       z.ULE(writes[writer][0], 1080))

        # f5 stores a single byte on the guarded path and keeps its base address
        # on re-entry. The caller always supplies a base no larger than 1080.
        inputs('f5', 'b1', ['b0', 'b2'], 2)
        inputs('f5', 'b2', ['b1'], 4)
        test, body = self.blocks['f5', 'b1'], self.blocks['f5', 'b2']
        need(test['term']['then']['target'] == 'b2' and test['term']['else']['target'] != 'b2',
             'unguarded byte store')
        (store,) = [o for o in body['ops'] if o['op'] == 'buffer.store']
        addr = value(body, store['args'][1])
        guard = value(test, test['term']['cond'])
        aliases = [z.BitVec(a, 64) == z.BitVec(b, 64)
                   for a, b in zip(names(test)[1:], names(body)[1:], strict=True)]
        base = z.BitVec(names(test)[1], 64)
        self.prove('workspace writes stop before layout table', z.And(guard, *aliases, z.ULE(base, 1080)),
                   z.And(z.UGE(addr, base), z.ULT(addr, 1088)))

    def handoffs(self):
        buffers = (S, D, W)
        ready, events, args = self.branch('f0', 'check', buffers, 'check0', 'reject')
        (call,) = events
        need(call[0] == 'f1' and args == buffers, 'return from digest')
        self.prove('digest size guard', True, ready == (call[1] == 32))
        pins = ['0bb2c230040276416c90d4d70c28e5a7d0a9263d25d34f3ecbba461477742b15',
                'd97efa7341b4f7102c47bbf99a288b45a21a1950ce4576ed284882783e10c61e']
        for k, pin in enumerate(pins):
            target, fail = ('check1', buffers) if k == 0 else ('reject', ())
            success, events, args = self.branch('f0', 'check'+str(k), buffers,
                                                'capacity'+str(k), target, fail)
            (call,) = events
            need(call[0] == 'f6' and args == buffers and
                 b''.join(number(word).to_bytes(8, 'little') for word in call[2:]).hex() == pin,
                 'wrong approved identity')
            self.prove('approval result '+str(k), True, success == (call[1] == 1))

    def reads(self, count):
        size = TOTAL[count]
        i = self.index
        result, events, edges = self.translate('f8', 'start', S, i, W)
        lookup, read = events
        need(not edges and lookup[:2] == ('buffer.load.u64.le', W)
             and read[:2] == ('buffer.load', S) and z.eq(result, z.BitVec('loaded_byte', 8)), 'byte reader')
        offset = 0
        for j, length in enumerate(SIZES[:count]):
            base = self.slots[j]
            end = offset+length+16
            given = z.And(z.UGE(i, offset), z.ULT(i, end), z.UGE(base, 16), z.ULE(base, size-length))
            location = read[2]
            self.prove(f'canonical address {count}-{j}', given,
                       z.And(lookup[2] == CELLS[j], location == base-16+(i-offset),
                             z.UGE(location, base-16), z.ULT(location, base+length), z.ULT(location, size)))
            if j == 0:
                self.prove(f'wrong separator {count}', given, location == base-15+i, True)
            offset = end
        need(offset == size, 'canonical coverage')

    def copies(self, count):
        k = str(count-3)
        expected = PREFIX[count]+sum(SIZES[:count])-count*BODY
        enough, events, args = self.branch('f0', 'capacity'+k, (S, D, W), 'emit'+k, 'reject')
        need(args == (S, D, W) and not events, 'capacity guard')
        self.prove('exact capacity '+k, True, enough == z.UGE(self.room, expected))
        result, events, edges = self.translate('f0', 'emit'+k, *args)
        need(not edges and number(result) == expected, 'returned length')
        dest, role = 0, 0
        while dest < PREFIX[count]:
            op, target, pos, _ = events.pop(0)
            need(target == D and op in ('buffer.store', 'buffer.store.u64.le') and
                 number(pos) == dest, 'header gap or overlap')
            dest += 1 if op == 'buffer.store' else 8
        need(dest == PREFIX[count], 'header extent')
        for role, length in enumerate(SIZES[:count]):
            read, copy = events.pop(0), events.pop(0)
            need(read[:2] == ('buffer.load.u64.le', W) and number(read[2]) == CELLS[role]
                 and copy[:3] == ('buffer.copy_range', D, S), 'copy operands')
            start, src, size = copy[3:]
            base = self.slots[role]
            given = z.And(enough, z.UGE(base, 16), z.ULE(base, TOTAL[count]-length))
            self.prove(f'body copy {count}-{role}', given,
                       z.And(start == dest, size == length-BODY, src == base+BODY,
                             z.UGT(src, base), z.ULE(src+size, TOTAL[count]), src+size == base+length,
                             z.ULE(start+size, self.room), z.UGT(start+size, start)))
            dest += length-BODY
        need(not events and dest == expected, 'output coverage')

    def enumerate_layouts(self, count):
        # The f7 lemma permits each role exactly once. Evaluate the resulting
        # finite transition system, including prefixes that can never complete.
        seen, accepted = set(), set()
        def visit(path, position):
            seen.add(path)
            if position == TOTAL[count]:
                if set(path) == set(range(count)):
                    accepted.add(path)
                return
            for role in range(4):
                end = position+16+SIZES[role]
                if role not in path and end <= TOTAL[count]:
                    visit((*path, role), end)
        visit((), 0)
        need(accepted == set(permutations(range(count))), 'accepted role sequences')
        return {'visited_prefixes': len(seen), 'accepted_permutations': len(accepted),
                'input_bytes': TOTAL[count], 'output_header_bytes': PREFIX[count]}


def mutant_checks(functions):
    # Change verified-IR copies in memory only. The original text and tools stay untouched.
    cases = [
        ('f7', 'selectpart', 'marker', 'value', 113, 'acceptance', (), 'all header and table reads stay in bounds'),
        ('f7', 'selectpart', 'legal', 'op', 'bool.or', 'acceptance', (), 'only complete known and fresh roles'),
        ('f1', 'b16', 'v347', 'value', 128, 'workspace', (), 'bounded dynamic store b17'),
        ('f2', 'b0', 'v5', 'op', 'compare.le', 'read_gate', (), 'canonical reader bounded by file length'),
        ('f8', 'start', 'position1', 'value', 363662, 'reads', (3,), 'canonical address 3-1'),
        ('f0', 'emit1', 'skip1_4', 'value', 543, 'copies', (4,), 'body copy 4-3'),
    ]
    checked = []
    for fn, block, name, kind, value, method, args, expected in cases:
        model = Layout(deepcopy(functions))
        (op,) = [o for o in model.blocks[fn, block]['ops'] if o['out'] and o['out'][0]['name'] == name]
        if kind == 'value':
            op['attrs']['value'] = value
        else:
            op['op'] = value
        try:
            getattr(model, method)(*args)
        except ValueError as error:
            need(str(error) == 'unproved '+expected, 'unexpected mutation outcome '+str(error))
            checked.append(fn+'.'+block+'.'+name)
        else:
            raise ValueError('missed mutation '+name)
    return checked


def verify(root):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    source = (HERE/'pack.hepta').read_bytes()
    need(sha256(source).hexdigest() == SOURCE, 'source identity')
    ir = assemble_program(source)
    need(ir.sha256 == VERIFIED, 'verified HIA identity')
    functions = json.loads(ir.canonical_bytes)['functions']
    unit = Layout(functions)
    unit.acceptance()
    unit.read_gate()
    unit.workspace()
    unit.handoffs()
    records = {}
    for count in (3, 4):
        unit.reads(count)
        unit.copies(count)
        records[str(count)] = unit.enumerate_layouts(count)
    return {'schema': 'hia.public-f0.arm-cycle.layout.v1', 'source': SOURCE, 'verified_program': VERIFIED,
            'layout': records, 'unsat': unit.obligations, 'sat_controls': unit.controls,
            'rejected_ir_mutations': mutant_checks(functions),
            'logic': 'QF_BV', 'word_bits': 64, 'scratch_table': [2048, 2080],
            'conditional_on': ['fixed non-aliasing buffers', 'workspace >= 2080 bytes',
                               'approved digest selects its matching arity'],
            'native_code_proof': False, 'digest_proof': False}


if __name__ == '__main__':
    if len(sys.argv) != 2 or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise SystemExit(2)
    print(json.dumps(verify(Path(sys.argv[1])), indent=2, sort_keys=True))
