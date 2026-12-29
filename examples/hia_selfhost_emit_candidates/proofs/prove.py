"""Execute the actual v9 helper CFGs symbolically, stopping at the first failed bound."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import z3

sys.path.insert(0, str(Path.cwd()))
from hepta.hia_agent_assembly import assemble_program

PIN = 'd83499936633546a446e38785032c92587c3c600a37d3c603a6c4b15a470e33f'
WIDTH = {'usize': 64, 'u64': 64, 'u8': 8}
HELPERS = {'f23', 'f24', 'f25', 'f26', 'f38', 'f39', 'f45'}
CMP = {'compare.lt': z3.ULT, 'compare.le': z3.ULE, 'compare.ge': z3.UGE, 'compare.gt': z3.UGT,
       'compare.eq': lambda a, b: a == b}


def require(value, message):
    if not value:
        raise ValueError(message)


def word(value):
    return z3.BitVecVal(value, 64)


def low(value, index):
    return z3.Extract(index * 8 + 7, index * 8, value)


def read(buffer, offset, width):
    return z3.Concat(*[z3.Select(buffer, offset + i) for i in reversed(range(width))])


def write(buffer, offset, value, width):
    for i in range(width):
        buffer = z3.Store(buffer, offset + i, low(value, i))
    return buffer


def query(solver, predicate):
    solver.push()
    solver.add(z3.simplify(predicate, blast_select_store=True, sort_store=True))
    status = solver.check()
    solver.pop()
    require(status in (z3.sat, z3.unsat), 'solver did not decide')
    return status


class Bounds(Exception):
    pass


class PathExecutor:
    """Every chosen branch and every memory check must be forced by the case."""

    def __init__(self, program, solver, data, state, n, m):
        self.program, self.solver = program, solver
        self.buffers = {'data': data, 'state': state}
        self.sizes = {'data': n, 'state': m}

    def forced(self, expr):
        expr = z3.simplify(expr)
        if z3.is_true(expr) or z3.is_false(expr):
            return z3.is_true(expr)
        if query(self.solver, z3.Not(expr)) == z3.unsat:
            return True
        require(query(self.solver, expr) == z3.unsat, 'ambiguous path')
        return False

    def operation(self, op, args, depth):
        key, attr = op['op'], op['attrs']
        if key == 'const':
            return z3.BitVecVal(attr['value'], WIDTH[op['out'][0]['type']])
        if key == 'int.cast':
            require(attr == {'mode': 'wrap'}, 'unsupported cast')
            width = WIDTH[op['out'][0]['type']]
            a, = args
            if width > a.size():
                return z3.ZeroExt(width - a.size(), a)
            return z3.Extract(width - 1, 0, a)
        if key in CMP:
            return CMP[key](*args)
        if key == 'int.add.wrap':
            return args[0] + args[1]
        if key == 'int.sub.wrap':
            return args[0] - args[1]
        if key == 'bit.or':
            return args[0] | args[1]
        if key == 'bit.and':
            return args[0] & args[1]
        if key in ('int.shl.checked', 'int.shr.checked'):
            a, shift = args
            require(self.forced(z3.ULT(shift, a.size())), 'invalid shift')
            return a << shift if key == 'int.shl.checked' else z3.LShR(a, shift)
        if key == 'call':
            return self.run(attr['function'], args, depth + 1)
        if key == 'buffer.len':
            return self.sizes[args[0]]
        if key in ('buffer.load', 'buffer.store', 'buffer.load.u64.le', 'buffer.store.u64.le'):
            name, at = args[:2]
            size, original = self.sizes[name], self.buffers[name]
            width = 8 if key.endswith('.u64.le') else 1
            if not self.forced(z3.And(z3.UGE(size, width), z3.ULE(at, size - width))):
                raise Bounds()
            if key.startswith('buffer.load'):
                return read(original, at, 8) if width == 8 else z3.Select(original, at)
            require(not op['out'] and args[2].size() == width * 8, 'wrong store width')
            self.buffers[name] = write(original, at, args[2], width)
            return None
        raise ValueError('unmodeled instruction ' + key)

    def run(self, fn, args, depth=0):
        require(fn in HELPERS and depth <= 12, 'unsupported call or depth')
        definition = self.program[fn]
        blocks = {b['id']: b for b in definition['blocks']}
        block = blocks[definition['entry']]
        for _ in range(48):
            env = {p['name']: v for p, v in zip(block['params'], args, strict=True)}
            for op in block['ops']:
                value = self.operation(op, [env[a] for a in op['args']], depth)
                if value is not None:
                    out, = op['out']
                    env[out['name']] = z3.simplify(value)
            term = block['term']
            if term['op'] == 'ret':
                result, = term['values']
                return env[result]
            if term['op'] == 'branch':
                edge = term['then' if self.forced(env[term['cond']]) else 'else']
            else:
                require(term['op'] == 'jump', 'unsupported terminator')
                edge = term
            args = [env[name] for name in edge['args']]
            block = blocks[edge['target']]
        raise ValueError('unresolved loop')


def ranges(position, length, width, domain):
    cases = [(-1, z3.UGT(position, length))]
    for available in range(width + 1):
        rest = length - position
        space = z3.UGE(rest, width) if available == width else rest == available
        cases.append((available, z3.And(z3.ULE(position, length), space)))
    cover = z3.Or(*(condition for _, condition in cases))
    require(query(domain, z3.Not(cover)) == z3.unsat, 'uncovered capacity')
    return cases


def check(program):
    data, state = (z3.Array(name, z3.BitVecSort(64), z3.BitVecSort(8)) for name in ('data', 'state'))
    value, offset, n, m = z3.BitVecs('value offset n m', 64)
    cursor = z3.BitVec('cursor', 32)
    pos = z3.ZeroExt(32, cursor)
    solver = z3.Solver()
    solver.set(timeout=5000)
    counts = Counter()

    def compare(name, args, pre, workspace, expected_data, expected_state, expected):
        solver.push()
        solver.add(pre)
        require(solver.check() == z3.sat, 'empty input domain')
        machine = PathExecutor(program, solver, data, workspace, n, m)
        try:
            actual = machine.run(name, args)
        except Bounds:
            actual = None
        require((actual is None) == (expected is None), 'trap status differs')
        # A mismatch anywhere has a witness index. Both arrays are total
        # bit-vector maps and this fresh index is unconstrained.
        index = z3.BitVec('witness', 64)
        differs = [machine.buffers['data'][index] != expected_data[index],
                   machine.buffers['state'][index] != expected_state[index]]
        if actual is not None:
            differs.append(actual != expected)
        require(query(solver, z3.Or(*differs)) == z3.unsat, 'return or complete arrays differ')
        counts[name] += 1
        counts['bounds' if actual is None else 'returned'] += 1
        solver.pop()

    # Every LP64 offset, capacity, word and initial data array. Split at eight
    # bytes to force the optional masked load, even for a four-byte read.
    for available, pre in ranges(offset, n, 8, solver):
        written = max(0, min(4, available))
        for name in ('f26', 'f38'):
            compare(name, ['data', offset, value], pre, state,
                    write(data, offset, value, written), state, word(0) if available >= 4 else None)
        compare('f39', ['data', offset], pre, state, data, state,
                z3.ZeroExt(32, read(data, offset, 4)) if available >= 4 else None)

    # Phases of the compiler's bounded private emission ABI. The cursor is
    # independently symbolic, including past-end values and full 32-bit wrap.
    solver.add(z3.UGE(m, 64), z3.ULE(n, 1 << 20))
    for phase in range(3):
        workspace = z3.Store(write(state, word(56), cursor, 4), word(48), z3.BitVecVal(phase, 8))
        for width in range(9):
            entries = [('f45', ['data', 'state', value, word(width)])]
            if width in (4, 8):
                entries.append(('f23' if width == 8 else 'f24', ['data', 'state', value]))
            cases = ranges(pos, n, width, solver) if phase == 2 and width else [(0, z3.BoolVal(True))]
            for available, pre in cases:
                written = max(available, 0)
                advanced = width if phase == 1 else written
                expected_state = write(workspace, word(56), cursor + advanced, 4)
                expected_data = write(data, pos, value, written)
                result = None if phase == 2 and written < width else word(0)
                for name, args in entries:
                    compare(name, args, pre, workspace, expected_data, expected_state, result)
    return dict(counts)


def verify(native):
    pins = (native / 'output.sha256').read_bytes()
    require(sha256(pins).hexdigest() == PIN, 'unexpected pins')
    expected = {name: digest for digest, name in (line.split() for line in pins.decode().splitlines())}
    rows = {}
    for label in ('control', 'emit', 'state'):
        name = label + '.hepta'
        source = (native / name).read_bytes()
        require(sha256(source).hexdigest() == expected[name], 'unexpected source')
        core = assemble_program(source)
        fns = {fn['name']: fn for fn in core.as_dict()['functions']}
        rows[label] = {'source_sha256': expected[name], 'core_sha256': core.sha256,
                       'partitions': check(fns)}
    return {'schema': 'hepta.hia.selfhost-emit-symbolic.v1', 'script_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
            'z3': z3.get_version_string(), 'variants': rows, 'input_domains_satisfiable': True,
            'capacity_partitions_cover_domain': True, 'all_branches_and_bounds_forced': True,
            'trap_return_or_buffer_disagreement': 'unsat', 'compiler_or_machine_code_proved': False}


if __name__ == '__main__':
    directory, = sys.argv[1:]
    print(json.dumps(verify(Path(directory)), indent=2, sort_keys=True))
