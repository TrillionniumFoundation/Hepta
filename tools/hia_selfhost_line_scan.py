"""Exact-parent, reversible newline scanning for the self-host compiler.

Only the line-discovery function changes. A word is read only when eight bytes
remain. A word without a newline advances by eight; every other word and the
short tail are handled by the original byte loop. All tokenization, declaration
admission, code generation, error paths, limits, and function order remain.
Constants 0, 1, 8 and the immutable source length are bound once in that same
function. The unused pre-loop scan initialization is removed: the original
outer body assigns scan before any read. These scalar changes keep the whole
compiler inside its original 8192-instruction and 16-block-parameter bounds.

The zero-byte predicate is used only as a Boolean. Borrow propagation can set
extra high bits after an actual zero; it cannot introduce a positive result in
a word with no zero byte. ``zero_byte_proof`` checks all reachable borrow states
for all 256 byte values at each of eight positions, covering all 2**64 words.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
from pathlib import Path

from tools import generate_hia_selfhost as original

PARENT_SOURCE_SHA256 = 'fac5d637f04841f12e6e52752bb715cf74cf72bcbb6c88562b3960a7631400d3'
PARENT_AUTHOR_SHA256 = '87c9da8680311da05243e62e4652d006f6cbd89d862cf5b5319f0f5b4aff64d1'
PARENT_HIA_SHA256 = '4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359'
PARENT_HIA_BYTES = 474960
MASK = (1 << 64) - 1
REPEATED_ONE = 0x0101010101010101
REPEATED_NEWLINE = 0x0a0a0a0a0a0a0a0a
HIGH_BITS = 0x8080808080808080

BYTE_LOOP = '''while scan < length(s) and byte(s, scan) != 10:
    scan = scan + 1
'''
WORD_PREFIX = '''word_end = length(s)
while scan <= word_end and word_end - scan >= 8:
    scanned_word = word_load(s, scan) ^ 723401728380766730
    if ((scanned_word - 72340172838076673) & (scanned_word ^ 18446744073709551615) & 9259542123273814144) == 0:
        scan = scan + 8
    else:
        word_end = scan
'''
SCALAR_PREFIX = '''scan_eight = 8
scan_zero = 0
scan_one = 1
source_end = length(s)
'''
SCALAR_NAMES = {0: 'scan_zero', 1: 'scan_one', 8: 'scan_eight'}


def ast_key(node):
    return ast.dump(node, include_attributes=False)


def parent_program():
    author = Path(original.__file__).read_bytes()
    if sha256(author).hexdigest() != PARENT_AUTHOR_SHA256:
        raise ValueError('line-scan fixed original author differs')
    parent = original.source_program()
    if sha256(parent.encode()).hexdigest() != PARENT_SOURCE_SHA256:
        raise ValueError('line-scan complete expanded parent differs')
    return parent


def _site(module):
    functions = [n for n in module.body if isinstance(n, ast.FunctionDef)]
    if len(functions) != 127 or len(module.body) != 127:
        raise ValueError('line-scan original function inventory differs')
    matches = [n for n in functions if n.name == 'discover_blocks']
    if len(matches) != 1:
        raise ValueError('line-scan original discovery function differs')
    loops = [n for n in matches[0].body if isinstance(n, ast.While)]
    if len(loops) != 1:
        raise ValueError('line-scan original discovery loop differs')
    loop = loops[0]
    expected = ast_key(ast.parse(BYTE_LOOP).body[0])
    sites = [i for i, n in enumerate(loop.body) if ast_key(n) == expected]
    if len(sites) != 1:
        raise ValueError('line-scan exact original byte loop differs')
    return loop, sites[0]


def bind_scan_scalars(function):
    """Bind total constants/length; no source byte or workspace access is hoisted."""
    class Bind(ast.NodeTransformer):
        def visit_Constant(self, node):
            if type(node.value) is int and node.value in SCALAR_NAMES:
                return ast.copy_location(ast.Name(id=SCALAR_NAMES[node.value], ctx=ast.Load()), node)
            return node

        def visit_Call(self, node):
            if ast_key(node) == ast_key(ast.parse('length(s)', mode='eval').body):
                return ast.copy_location(ast.Name(id='source_end', ctx=ast.Load()), node)
            return self.generic_visit(node)

    Bind().visit(function)
    function.body[0:0] = ast.parse(SCALAR_PREFIX).body


def _forward(before):
    after = copy.deepcopy(before)
    function = next(n for n in after.body if n.name == 'discover_blocks')
    loop, at = _site(after)
    loop.body[at:at] = ast.parse(WORD_PREFIX).body
    initial = ast_key(ast.parse('scan = 0').body[0])
    indices = [i for i, n in enumerate(function.body) if ast_key(n) == initial]
    if len(indices) != 1 or not isinstance(function.body[indices[0] + 1], ast.While):
        raise ValueError('line-scan unused original scan initialization differs')
    del function.body[indices[0]]
    bind_scan_scalars(function)
    return after


def _restore(after, before):
    restored = copy.deepcopy(after)
    function = next(n for n in restored.body if n.name == 'discover_blocks')
    scalars = ast.parse(SCALAR_PREFIX).body
    if [ast_key(n) for n in function.body[:len(scalars)]] != [ast_key(n) for n in scalars]:
        raise ValueError('line-scan complete scalar binding prefix differs')
    del function.body[:len(scalars)]
    inverse_names = {name: value for value, name in SCALAR_NAMES.items()}

    class Unbind(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in inverse_names:
                return ast.copy_location(ast.Constant(value=inverse_names[node.id]), node)
            if isinstance(node.ctx, ast.Load) and node.id == 'source_end':
                return ast.copy_location(ast.parse('length(s)', mode='eval').body, node)
            return node

    Unbind().visit(function)
    loop, at = _site(restored)
    prefix = ast.parse(WORD_PREFIX).body
    if [ast_key(n) for n in loop.body[at-len(prefix):at]] != [ast_key(n) for n in prefix]:
        raise ValueError('line-scan complete word prefix differs')
    del loop.body[at-len(prefix):at]
    outer_indices = [i for i, n in enumerate(function.body) if isinstance(n, ast.While)]
    if len(outer_indices) != 1:
        raise ValueError('line-scan original outer loop differs')
    function.body[outer_indices[0]:outer_indices[0]] = ast.parse('scan = 0').body
    if ast_key(restored) != ast_key(before):
        raise ValueError('line-scan full original AST inverse differs')
    return restored


def line_scan_program(parent):
    if type(parent) is not str or sha256(parent.encode()).hexdigest() != PARENT_SOURCE_SHA256:
        raise ValueError('line-scan fixed complete parent differs')
    before = ast.parse(parent)
    private = {*SCALAR_NAMES.values(), 'source_end', 'word_end', 'scanned_word'}
    if any(isinstance(n, ast.Name) and n.id in private for n in ast.walk(before)):
        raise ValueError('line-scan private scalar names collide')
    after = _forward(before)
    _restore(after, before)
    return ast.unparse(ast.fix_missing_locations(after)) + '\n'


def inverse(candidate):
    """Accept only the registered complete candidate, then remove its prefix."""
    parent = parent_program()
    expected = line_scan_program(parent)
    candidate_ast = ast.parse(candidate)
    if ast_key(candidate_ast) != ast_key(ast.parse(expected)):
        raise ValueError('line-scan complete candidate AST differs')
    restored = _restore(candidate_ast, ast.parse(parent))
    return ast.unparse(ast.fix_missing_locations(restored)) + '\n'


def lower(program):
    """Use exactly the original fixed author's lowering and CFG compaction."""
    nodes = ast.parse(program).body
    original.strip_redundant_store_masks(nodes)
    original.fold_authoring_literals(nodes)
    names = original._source_function_names(nodes)
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id)
                  for n in nodes}
    total = original.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = original.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(p) for p in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return original.compact_authoring_cfg({'schema': 'hepta.hia.program.v9',
        'module': 'selfhost', 'functions': functions}), names


def document():
    from hepta.hia_agent_assembly import render_assembly
    parent = parent_program()
    candidate = line_scan_program(parent)
    restored = inverse(candidate)
    before, before_names = lower(restored)
    original_bytes = render_assembly(before).encode()
    if (len(original_bytes) != PARENT_HIA_BYTES
            or sha256(original_bytes).hexdigest() != PARENT_HIA_SHA256
            or original_bytes != (original.ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()):
        raise ValueError('line-scan full inverse does not reproduce the original HIA bytes')
    result, names = lower(candidate)
    if names != before_names:
        raise ValueError('line-scan compiler function order changed')
    changed = [a['name'] for a, b in zip(before['functions'], result['functions'], strict=True) if a != b]
    if changed != [names['discover_blocks']]:
        raise ValueError('line-scan changed non-target HIA functions')
    if (sum(len(b['ops']) for f in result['functions'] for b in f['blocks']) > 8192
            or sum(len(f['blocks']) for f in result['functions']) > 1536
            or max(len(b['params']) for f in result['functions'] for b in f['blocks']) > 16
            or max(sum(len(b['params']) + sum(len(o['out']) for o in b['ops'])
                       for b in f['blocks']) for f in result['functions']) > 2048):
        raise ValueError('line-scan exceeds an original native compiler bound')
    return result, names


def zero_byte_proof():
    """Exact finite-state proof of the Boolean predicate for all u64 words.

    A state records the borrow into the next byte and whether a real zero or a
    detector bit has appeared. Future transitions depend only on these three
    facts, so merging equal states loses no relevant information. Every byte
    value is considered at every position; final overflow is discarded exactly
    as in the HIA u64 wrapping subtraction. XOR with repeated newline is a
    bijection and transfers the result to newline detection.
    """
    states = {(0, False, False)}
    levels = []
    transitions = 0
    for position in range(8):
        following = set()
        for borrow, any_zero, detected in states:
            for byte in range(256):
                difference = byte - 1 - borrow
                flag = bool((difference & 255) & (byte ^ 255) & 128)
                following.add((int(difference < 0), any_zero or byte == 0, detected or flag))
                transitions += 1
        states = following
        levels.append({'bytes': position + 1, 'reachable_states': [list(s) for s in sorted(states)]})
    if any(any_zero != detected for _, any_zero, detected in states):
        raise AssertionError('u64 Boolean zero-byte detector has a counterexample')
    return {'covered_words': str(1 << 64), 'positions': 8, 'values_per_position': 256,
        'transitions': transitions, 'levels': levels, 'boolean_predicate_equivalent': True,
        'exact_zero_positions_claimed': False, 'wrapping_subtraction': True}
