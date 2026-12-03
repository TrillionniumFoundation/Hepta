"""Keep the private SHA schedule in six live words across each source edge.

The input is the exact retained scheduled nonalias author. Only compress and
its three private helpers change. Stream validation, padding, byte copies and
foreign-view dispatch stay in their original owners. All 64 schedule words
are still written, in order, and the complete 1184-byte final state is kept.
The temporary chaining-slot traffic between the old helpers is replaced by
locals within this one call; no observer or public return occurs between it.
"""
import ast
import copy
from hashlib import sha256

PARENT_SHA256 = '0423b6505fe15715732e09522a287aa14d3b89295d27db9325fabbb4fb66be5e'
HELPERS = ('cold_rounds_16', 'cold_rounds_32', 'cold_rounds_48')
CHAIN = 'abcdefgh'


def _body():
    # Six live words stay within the source compiler's sixteen-argument edges.
    # At each iteration they hold W[i-16], W[i-6], W[i-5], W[i-4], W[i-2], W[i-1].
    text = 'schedule_at = 512 + i * 8\nround_at = i * 8\ncold_prior = cold_carry_0\n'
    for j in range(4):
        newer = f'cold_carry_{4 + j}' if j < 2 else f'cold_schedule_{j - 2}'
        middle = 'word_load(w, schedule_at - 56)' if j == 0 else f'cold_carry_{j}'
        text += f'''x = word_load(w, schedule_at - {120 - j * 8})
y = {newer}
cold_x = x * 4294967297
cold_y = y * 4294967297
sx = (cold_x >> 7) ^ (cold_x >> 18) ^ (x >> 3)
sy = (cold_y >> 17) ^ (cold_y >> 19) ^ (y >> 10)
cold_schedule_{j} = (cold_prior + sx + {middle} + sy) & 4294967295
word_store(w, schedule_at + {j * 8}, cold_schedule_{j})
cold_prior = x
cold_e = e * 4294967297
s1 = (cold_e >> 6) ^ (cold_e >> 11) ^ (cold_e >> 25)
choose_bits = g ^ (e & (f ^ g))
cold_t1_load_0 = word_load(w, round_at + {j * 8})
t1 = h + s1 + choose_bits + cold_t1_load_0 + cold_schedule_{j}
cold_a = a * 4294967297
s0 = (cold_a >> 2) ^ (cold_a >> 13) ^ (cold_a >> 22)
majority = (a & b) | (c & (a | b))
t2 = s0 + majority
h = g
g = f
f = e
e = (d + t1) & 4294967295
d = c
c = b
b = a
a = (t1 + t2) & 4294967295
'''
    text += 'cold_carry_0 = x\ncold_carry_1 = cold_carry_4\ncold_carry_2 = cold_carry_5\ncold_carry_3 = cold_schedule_0\ncold_carry_4 = cold_schedule_2\ncold_carry_5 = cold_schedule_3\n'
    return ast.parse(text + 'i = i + 4\n').body


def source_program(parent):
    """Apply the fixed private schedule transform, keeping the old author."""
    if sha256(parent.encode()).hexdigest() != PARENT_SHA256:
        raise ValueError('fixed scheduled SHA parent source differs')
    original = ast.parse(parent)
    module = copy.deepcopy(original)
    functions = {node.name: node for node in module.body}
    if len(functions) != len(module.body) or any(name not in functions for name in HELPERS):
        raise ValueError('fixed SHA helper closure differs')
    compression = functions['compress']
    saved_chain = ast.parse('\n'.join(
        f'cold_chain_{name} = word_load(w, {1024 + k * 8})'
        for k, name in enumerate(CHAIN))).body
    if [ast.dump(node) for node in compression.body[:8]] != [ast.dump(node) for node in saved_chain]:
        raise ValueError('fixed SHA original chaining capture differs')
    compression.body = compression.body[8:]
    expected_calls = []
    for helper in HELPERS:
        expected_calls += ast.parse(
            helper + '(w, ' + ', '.join(CHAIN) + ')\n'
            + '\n'.join(f'{name} = word_load(w, {1024 + k * 8})'
                        for k, name in enumerate(CHAIN))).body
    matches = [i for i in range(len(compression.body) - len(expected_calls) + 1)
               if all(ast.dump(compression.body[i + j]) == ast.dump(node)
                      for j, node in enumerate(expected_calls))]
    if len(matches) != 1:
        raise ValueError('fixed SHA helper call and return sequence differs')
    at = matches[0]

    class RetainedLocals(ast.NodeTransformer):
        restored_chain_reads = 0

        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id.startswith('cold_chain_'):
                name = node.id[len('cold_chain_'):]
                if name not in CHAIN or len(name) != 1:
                    raise ValueError('fixed SHA chaining local differs')
                self.restored_chain_reads += 1
                return ast.copy_location(ast.parse(
                    f'word_load(w, {1024 + CHAIN.index(name) * 8})', mode='eval').body, node)
            if node.id in ('cold_t1_load_0', 'cold_t1_load_1'):
                node.id = node.id.replace('cold_t1_load_', 'cold_t1_ordered_')
            return node

    restore = RetainedLocals()
    restore.visit(compression)
    if restore.restored_chain_reads != 8:
        raise ValueError('fixed SHA final chaining reads differ')
    preload = ast.parse('\n'.join(
        f'cold_carry_{k} = word_load(w, {512 + index * 8})'
        for k, index in enumerate((0, 10, 11, 12, 14, 15)))).body
    loop = ast.While(test=ast.parse('i < 64', mode='eval').body, body=_body(), orelse=[])
    compression.body[at:at + len(expected_calls)] = preload + [loop]
    module.body = [node for node in module.body if node.name not in HELPERS]
    # All six carried words map to the documented offsets at i=16. The four
    # recurrences preserve the ordered schedule stores; the final six moves
    # establish the same offsets at i+4 without changing the state ABI.
    old_functions = {node.name: node for node in original.body}
    inverse = copy.deepcopy(module)
    inverse.body = [copy.deepcopy(old_functions[node.name]) if node.name == 'compress' else node
                    for node in inverse.body]
    inverse.body += [copy.deepcopy(old_functions[name]) for name in HELPERS]
    if ast.dump(inverse) != ast.dump(original):
        raise ValueError('rolling SHA transform changed an unrelated function')
    return ast.unparse(ast.fix_missing_locations(module)) + '\n'
