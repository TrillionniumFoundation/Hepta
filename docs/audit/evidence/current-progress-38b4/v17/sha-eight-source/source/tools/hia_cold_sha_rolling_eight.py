"""Candidate eight-round grouping of the private, disjoint-view SHA author.

The existing four-round profile remains the normal product selection. This
separate source transformation changes one bounded compression loop, retaining
all 64 rounds, all ordered state loads/stores, full-u64 input semantics, the
stream API and the independent arbitrary-alias fallback.

Six live schedule words at i are W[i-16], W[i-6], W[i-5], W[i-4], W[i-2],
W[i-1]. Together with a..h, i and w they retain the sixteen-word edge bound.
The wider body reduces loop/address overhead; it makes no speed claim before
ordinary native construction and paired measurements.
"""
import ast
import copy
from hashlib import sha256

from tools.hia_cold_sha_rolling_schedule import _body as retained_body

PARENT_SHA256 = '57bafe88525892a875e2fd088062cf746dd8dd9b0fbc5ed95e758263ba69f1dd'


def _body():
    text = 'round_at = i * 8\nschedule_at = 512 + round_at\ncold_prior = cold_carry_0\n'
    for j in range(8):
        newer = f'cold_carry_{4 + j}' if j < 2 else f'cold_schedule_{j - 2}'
        middle = (
            'word_load(w, schedule_at - 56)', 'cold_carry_1',
            'cold_carry_2', 'cold_carry_3', 'word_load(w, schedule_at - 24)',
            'cold_carry_4', 'cold_carry_5', 'cold_schedule_0',
        )[j]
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
    text += '''cold_carry_0 = x
cold_carry_1 = cold_schedule_2
cold_carry_2 = cold_schedule_3
cold_carry_3 = cold_schedule_4
cold_carry_4 = cold_schedule_6
cold_carry_5 = cold_schedule_7
i = i + 8
'''
    return ast.parse(text).body


def source_program(parent):
    """Select only the exact current four-round compression author."""
    if type(parent) is not str or sha256(parent.encode()).hexdigest() != PARENT_SHA256:
        raise ValueError('fixed four-round SHA parent differs')
    original = ast.parse(parent)
    module = copy.deepcopy(original)
    functions = {node.name: node for node in module.body if isinstance(node, ast.FunctionDef)}
    if len(functions) != len(module.body) or 'compress' not in functions:
        raise ValueError('complete SHA function closure differs')
    compression = functions['compress']
    expected = ast.While(test=ast.parse('i < 64', mode='eval').body,
                         body=retained_body(), orelse=[])
    matches = [index for index, node in enumerate(compression.body)
               if ast.dump(node) == ast.dump(expected)]
    if len(matches) != 1:
        raise ValueError('complete retained four-round loop differs')
    index = matches[0]
    retained = copy.deepcopy(compression.body[index])
    compression.body[index] = ast.While(test=copy.deepcopy(expected.test),
                                        body=_body(), orelse=[])
    inverse = copy.deepcopy(module)
    next(node for node in inverse.body if node.name == 'compress').body[index] = retained
    if ast.dump(inverse) != ast.dump(original):
        raise ValueError('eight-round candidate changed an unrelated expression')
    return ast.unparse(ast.fix_missing_locations(module)) + '\n'
