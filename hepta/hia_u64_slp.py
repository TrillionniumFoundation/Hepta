"""Bounded two-lane scheduling for ordinary, verified u64 SSA expressions.

Only total arithmetic is combined. Input loads retain their original scalar
accesses and checks, and no group crosses a write, call or ownership operation.
The whole block schedule and register allocation are admitted before any bytes
are emitted. This is a dataflow optimization, independent of function names,
source fingerprints, scan predicates, buffer sizes or benchmark profiles.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache

from .hia_opcodes import SCALARS, WORD_LOADS
from .hia_simd_x64 import SSE2, supported_code

MAX_BLOCK_OPERATIONS = 512
MAX_PAIR_NODES = 64
MAX_PAIR_ATTEMPTS = 256
VECTOR_REGISTERS = tuple(range(8))
SCRATCH = 15
_BINARY = {'bit.and': 'and', 'bit.or': 'or', 'bit.xor': 'xor',
           'int.add.wrap': 'add', 'int.sub.wrap': 'sub'}
_TOTAL = frozenset({'const', 'select', 'bit.and', 'bit.or', 'bit.xor', 'bit.not',
                    'bool.not', 'bool.and', 'bool.or', 'compare.eq', 'compare.ne',
                    'compare.lt', 'compare.le', 'compare.gt', 'compare.ge',
                    'int.add.wrap', 'int.sub.wrap', 'int.mul.wrap'})
_SCALAR = _TOTAL | {'int.cast', 'int.neg.checked', 'int.add.checked',
                    'int.sub.checked', 'int.mul.checked', 'int.div.checked',
                    'int.rem.checked', 'int.shl.checked', 'int.shr.checked'}


@dataclass(frozen=True)
class Node:
    values: tuple[str, str]
    action: str
    arguments: tuple[int, ...] = ()
    count: int = 0


@dataclass(frozen=True)
class Group:
    nodes: tuple[Node, ...]
    definitions: frozenset[str]
    leaves: frozenset[str]
    omitted: frozenset[int]
    materialize: tuple[frozenset[str], ...]
    at: int
    allocation: tuple[int, ...]


def _action(ins, types, constants):
    if (len(ins['out']) != 1 or ins['out'][0]['type'] != 'u64'
            or any(types[name] != 'u64' for name in ins['args'])):
        return None
    op = ins['op']
    if op in _BINARY:
        return _BINARY[op], 0
    if op == 'bit.not':
        return 'not', 0
    if op in {'int.shl.checked', 'int.shr.checked'}:
        count = constants.get(ins['args'][1])
        if type(count) is int and 0 <= count < 64:
            return ('shl' if op == 'int.shl.checked' else 'shr'), count
    return None


def _total(ins, types, constants):
    if (any(types[name] not in SCALARS for name in ins['args'])
            or any(value['type'] not in SCALARS for value in ins['out'])):
        return False
    return (ins['op'] in _TOTAL
            or ins['op'] == 'int.cast' and ins['attrs']['mode'] == 'wrap'
            or _action(ins, types, constants) is not None)


def _barrier(ins):
    return ins['op'] not in _SCALAR | {'buffer.len', 'buffer.load'} | WORD_LOADS.keys()


def _term_values(term):
    if term['op'] == 'ret':
        return tuple(term['values'])
    if term['op'] == 'jump':
        return tuple(term['args'])
    if term['op'] == 'branch':
        return (term['cond'], *term['then']['args'], *term['else']['args'])
    return ()


def _allocate(nodes):
    """Allocate the complete postorder DAG; materialization happens eagerly."""
    remaining = Counter(argument for node in nodes for argument in node.arguments)
    registers, free, result = {}, set(VECTOR_REGISTERS), []
    for index, node in enumerate(nodes):
        consumed = Counter(node.arguments)
        left = node.arguments[0] if node.arguments else None
        reusable = left is not None and remaining[left] == consumed[left]
        if reusable:
            destination = registers[left]
        elif free:
            destination = min(free)
            free.remove(destination)
        else:
            return None
        for argument, uses in consumed.items():
            remaining[argument] -= uses
            if remaining[argument] == 0 and registers[argument] != destination:
                free.add(registers[argument])
        registers[index] = destination
        result.append(destination)
        if remaining[index] == 0:
            free.add(destination)
    return tuple(result)


def _pair(left, right, operations, definitions, actions, users):
    nodes, memo, used, leaves = [], {}, set(), set()
    visited = 0

    def visit(a, b):
        nonlocal visited
        key = a, b
        if key in memo:
            return memo[key]
        # Count discovery before recursion, not only completed postorder nodes.
        # A long valid scalar chain must hit the finite budget before consuming
        # the host recursion limit while the postorder output is still empty.
        visited += 1
        if visited > MAX_PAIR_NODES:
            raise ValueError('bounded pair graph')
        action = actions.get(a)
        internal = a != b and action is not None and action == actions.get(b)
        if internal:
            if a in used or b in used:
                raise ValueError('one scalar definition has incompatible pairings')
            used.update((a, b))
            left_op, right_op = operations[definitions[a]], operations[definitions[b]]
            arity = 1 if action[0] in {'not', 'shl', 'shr'} else 2
            arguments = tuple(visit(x, y) for x, y in
                              zip(left_op['args'][:arity], right_op['args'][:arity]))
            node = Node(key, action[0], arguments, action[1])
        else:
            leaves.update(key)
            node = Node(key, 'leaf')
        if len(nodes) >= MAX_PAIR_NODES:
            raise ValueError('bounded pair graph')
        memo[key] = len(nodes)
        nodes.append(node)
        return memo[key]

    try:
        visit(left, right)
    except ValueError:
        return None
    if used & leaves:
        return None
    omitted = frozenset(definitions[value] for value in used)
    if not omitted:
        return None
    materialize = tuple(frozenset(value for value in node.values
        if node.action != 'leaf' and any(user not in omitted for user in users[value]))
        for node in nodes)
    internal = sum(node.action != 'leaf' for node in nodes)
    # Conservative local instruction estimate; no timing data or tuned workload
    # constants enter admission. Tiny pairs retain the ordinary scalar path.
    if internal < 3 or 8 * internal <= 5 * (len(nodes) - internal) + 2 * internal + 8 * sum(map(bool, materialize)):
        return None
    allocation = _allocate(nodes)
    if allocation is None:
        return None
    return Group(tuple(nodes), frozenset(used), frozenset(leaves), omitted,
                 materialize, max(omitted), allocation)


def plan_block(block, types):
    """Return an admitted scalar/group schedule, or None for the original path."""
    operations = block['ops']
    if not 6 <= len(operations) <= MAX_BLOCK_OPERATIONS:
        return None
    definitions = {value['name']: index for index, ins in enumerate(operations) for value in ins['out']}
    constants = {ins['out'][0]['name']: ins['attrs']['value'] for ins in operations if ins['op'] == 'const'}
    actions, heights, bins, users = {}, {}, defaultdict(list), defaultdict(set)
    for index, ins in enumerate(operations):
        for name in ins['args']:
            users[name].add(index)
        action = _action(ins, types, constants)
        if action is not None:
            name = ins['out'][0]['name']
            actions[name] = action
            heights[name] = 1 + max((heights.get(arg, 0) for arg in ins['args']), default=0)
            bins[action, heights[name]].append(name)
    for name in _term_values(block['term']):
        users[name].add(len(operations))
    candidates, attempts = [], 0
    for key in sorted(bins, key=lambda key: (-key[1], key[0])):
        values = bins[key]
        for index, left in enumerate(values):
            for right in values[index + 1:index + 5]:
                if attempts == MAX_PAIR_ATTEMPTS:
                    break
                attempts += 1
                group = _pair(left, right, operations, definitions, actions, users)
                if group is not None and not any(_barrier(ins) for ins in operations[min(group.omitted):group.at + 1]):
                    candidates.append(group)
            if attempts == MAX_PAIR_ATTEMPTS:
                break
        if attempts == MAX_PAIR_ATTEMPTS:
            break
    groups, removed, inputs = [], set(), set()
    for group in sorted(candidates, key=lambda group: (-len(group.omitted), group.at)):
        if group.definitions & (removed | inputs) or group.leaves & removed:
            continue
        groups.append(group)
        removed.update(group.definitions)
        inputs.update(group.leaves)
    if not groups:
        return None
    omitted = set().union(*(group.omitted for group in groups))
    triggers = {group.at: group for group in groups}
    available = set(types) - definitions.keys()
    pending, schedule = [], []

    def flush():
        while True:
            changed = False
            for index in tuple(pending):
                ins = operations[index]
                if set(ins['args']) <= available:
                    schedule.append(index)
                    available.update(value['name'] for value in ins['out'])
                    pending.remove(index)
                    changed = True
            if not changed:
                break

    for index, ins in enumerate(operations):
        if index not in omitted:
            if set(ins['args']) <= available:
                schedule.append(index)
                available.update(value['name'] for value in ins['out'])
                flush()
            elif _total(ins, types, constants):
                pending.append(index)
            else:
                return None
        if index in triggers:
            group = triggers[index]
            if not group.leaves <= available:
                return None
            schedule.append(group)
            available.update(value for row in group.materialize for value in row)
            flush()
    if pending or not set(_term_values(block['term'])) <= available:
        return None
    return tuple(schedule)


def emit_group(function, group):
    """Emit a pre-admitted group without touching source memory or caller ABI."""
    simd = SSE2(function.c)
    for index, node in enumerate(group.nodes):
        destination = group.allocation[index]
        if node.action == 'leaf':
            function.load(node.values[0])
            simd.from_gpr(destination, 'rax')
            if node.values[0] == node.values[1]:
                simd.pack_low(destination, destination)
            else:
                function.load(node.values[1])
                simd.from_gpr(SCRATCH, 'rax')
                simd.pack_low(destination, SCRATCH)
        else:
            left = group.allocation[node.arguments[0]]
            if destination != left:
                simd.move(destination, left)
            if node.action == 'not':
                simd.ones(SCRATCH)
                simd.binary('xor', destination, SCRATCH)
            elif node.action in {'shl', 'shr'}:
                simd.shift(node.action, destination, node.count)
            else:
                simd.binary(node.action, destination, group.allocation[node.arguments[1]])
        if node.values[0] in group.materialize[index]:
            simd.to_gpr('rax', destination)
            function.store(node.values[0])
        if node.values[1] in group.materialize[index]:
            simd.move(SCRATCH, destination)
            simd.high_to_low(SCRATCH)
            simd.to_gpr('rax', SCRATCH)
            function.store(node.values[1])


def _emit_block(function, block):
    schedule = plan_block(block, function.types)
    if schedule is None:
        for ins in block['ops']:
            function.operation(ins)
        return
    capture = getattr(function.parent, '_source_map_capture', None)
    for item in schedule:
        if type(item) is int:
            function.operation(block['ops'][item])
        elif capture is None:
            emit_group(function, item)
        else:
            instructions = tuple(block['ops'][index] for index in sorted(item.omitted))
            capture.u64_slp_group(function, instructions, lambda: emit_group(function, item))


def function_class(base, parent, fn):
    """Add a scheduling owner only where the complete old path is not selected."""
    from .hia_program_native import _Emitter
    if (type(parent) is not _Emitter or getattr(parent, '_u64_slp', None) != 'sse2'
            or not supported_code(parent.c)
            or (parent.machine_plan or {}).get('value_registers', {}).get(fn['name'])):
        return base
    types = {value['name']: value['type'] for block in fn['blocks']
             for value in block['params'] + [v for ins in block['ops'] for v in ins['out']]}
    if not any(plan_block(block, types) is not None for block in fn['blocks']):
        return base
    return _function_class(base)


@lru_cache(maxsize=1)
def _function_class(base):
    class SLPFunction(base):
        def render(self):
            from .hia_program_native import _prologue, _words, _reject, MAX_TEXT_BYTES
            c = self.c
            begin = len(c.data)
            _prologue(c, self.frame)
            for register, slot in self.saved_registers.items():
                c.store("rbp", slot, register)
            c.store("rbp", -8, "rsi")
            n = 0
            for param in self.fn["params"]:
                for word in range(_words(param["type"])):
                    c.load("rax", "rdi", n * 8); self.store(param["name"], word=word); n += 1
            c.jmp(self.block_label(self.fn["entry"]))
            for block in self.parent.ordered_blocks(self.fn):
                c.label(self.block_label(block["id"]))
                _emit_block(self, block)
                term = block["term"]
                if term["op"] == "jump":
                    self.edge(term["target"], term["args"])
                elif term["op"] == "branch":
                    other = self.label("branch_else")
                    self.load(term["cond"]); c.test("rax", "rax"); c.jcc("e", other)
                    self.edge(term["then"]["target"], term["then"]["args"])
                    c.label(other); self.edge(term["else"]["target"], term["else"]["args"])
                elif term["op"] == "trap":
                    c.jmp(self.trap)
                elif term["op"] == "ret":
                    c.load("r10", "rbp", -8)
                    n = 0
                    for arg in term["values"]:
                        for word in range(_words(self.types[arg])):
                            self.load(arg, word=word); c.store("r10", n * 8, "rax"); n += 1
                    for register, slot in self.saved_registers.items():
                        c.load(register, "rbp", slot)
                    c.leave(); c.ret()
                else:
                    _reject("unknown native terminator")
                if len(c.data) > MAX_TEXT_BYTES:
                    _reject("direct code exceeds the 16 MiB text budget", "E_HIA_PROGRAM_LIMIT")
            c.label(self.trap); c.call("abort"); c.ud2()
            self.parent.symbols.append({"name": self.parent.function_symbol(self.fn["name"]),
                                        "offset": begin, "size": len(c.data) - begin, "global": False})
            self.parent.frames.append((self.fn["name"], self.frame))
    return SLPFunction
