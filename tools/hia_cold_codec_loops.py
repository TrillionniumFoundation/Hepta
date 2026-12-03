"""Specialize private codec loops in the fixed 4 MiB cold actors.

The public codec and general copy helpers keep their original domains. These
two actors admit exactly 4 MiB before calling their private codec functions.
Every original encoded-size, token, output-size and distance check remains.
The codec's encoded buffer is 800000..865536 and its decoded buffer is
940000..1005504, so their admitted copies are disjoint. Reading an entire word
for a two/three-byte token field remains inside the same admitted workspace;
only the originally checked low bytes affect the result.
"""
import ast
from hashlib import sha256
import json


# The range proof applies to these exact original functions. A future codec
# change must renew the proof instead of silently inheriting this rewrite.
ORIGINAL_FUNCTIONS = {
    'pack_chunk_rle': '97a1bac8ae3c1a3b7b89f1b8cd5c6bd733ee679671b71613422ebf9f1a1c4d59',
    'chunk_equal': '077229d0ad706381b240f674225d78d1bd0fab4ebc2c7d8e41f407b1409a892b',
    'pack_lz': 'ae4fd4078231e6b692911ca66edda74cef40d79b8636c94e803d628714c33362',
    'pack_chunk': '8db9209609991ac06b5eb12bc68b8acd27946481bcee7a0239a3d5a3398c1e6d',
    'unpack_chunk': '5fe200535403feeecbfdca2253679ad36a7b61e0f655fd4f48ecbc78936ffb9d',
    'copy_forward': '28ae43c7f69c9405e595a33f599d3c5fd97556febd884e6e18314be13242d224',
}


def function_shape(node):
    """Stable across Python AST dump formatting and empty type fields."""
    if isinstance(node, ast.AST):
        fields = []
        for name, value in ast.iter_fields(node):
            if name in ('type_params', 'type_comment'):
                if value is not None and value != []:
                    raise ValueError('unexpected codec generic/type-comment field')
                continue
            fields.append([name, function_shape(value)])
        return [type(node).__name__, fields]
    if isinstance(node, list):
        return [function_shape(value) for value in node]
    return node


class DisjointCopies(ast.NodeTransformer):
    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id == 'copyw':
            if len(node.args) != 4 or node.keywords:
                raise ValueError('private codec copy shape differs')
            node.func.id = 'move_within'
        return self.generic_visit(node)


def decoder_words(function):
    text = ast.unparse(function)
    before = '''        token = byte(w, pos)
        amount = byte(w, pos + 1) | byte(w, pos + 2) << 8'''
    after = '''        token_word = word_load(w, pos)
        token = token_word & 255
        amount = (token_word >> 8) & 65535'''
    distance = '            distance = byte(w, pos) | byte(w, pos + 1) << 8'
    if text.count(before) != 1 or text.count(distance) != 1:
        raise ValueError('private LZ token shape differs')
    text = text.replace(before, after).replace(
        distance, '            distance = word_load(w, pos) & 65535')
    return ast.parse(text).body[0]


def decoder_disjoint_copies(function, *, word_store_enabled=False):
    """Use the already checked private LZ ranges for nonoverlapping copies.

    unpack_chunk has checked 0 < distance <= out and amount <= size - out,
    with size <= 65504.  Its destination is 940000 + out in the fixed 4 MiB
    workspace.  amount <= distance makes both admitted ranges disjoint.
    The overlapping path retains the original forward-copy implementation.

    When the caller already uses word_store, a 1..7-byte literal can use a
    masked word write.  Both wider reads stay inside the admitted workspace;
    the mask preserves every destination byte outside the original literal.
    The original non-word-store profile keeps its existing literal copy.
    """
    text = ast.unparse(function)
    before = '            copy_forward(w, 940000 + out, 940000 + out - distance, amount, distance)'
    after = '''            if amount <= distance:
                move_within(w, 940000 + out, 940000 + out - distance, amount)
            else:
                copy_forward(w, 940000 + out, 940000 + out - distance, amount, distance)'''
    if text.count(before) != 1:
        raise ValueError('private checked LZ copy shape differs')
    text = text.replace(before, after)
    if not word_store_enabled:
        return ast.parse(text).body[0]
    literal = '            copyw(w, 940000 + out, pos, amount)'
    short_literal = '''            if amount < 8:
                mask = (1 << (amount * 8)) - 1
                preserved = word_load(w, 940000 + out) & (mask ^ 18446744073709551615)
                word_store(w, 940000 + out, preserved | (word_load(w, pos) & mask))
            else:
                copyw(w, 940000 + out, pos, amount)'''
    if text.count(literal) != 1:
        raise ValueError('private checked LZ literal shape differs')
    return ast.parse(text.replace(literal, short_literal)).body[0]


def repeat_groups(function):
    """Group only long RLE runs; the first mismatch and old tail stay exact."""
    text = ast.unparse(function)
    before = '''            while pos + count * 8 + 8 <= size and word_load(w, 700000 + pos + count * 8) == value:
                count = count + 1'''
    # Driver word loads are already inlined by its original author.
    if text.count(before) != 1:
        raise ValueError('private RLE run scan differs')
    grouped = '            while pos + count * 8 + 64 <= size'
    grouped += ''.join(
        f' and word_load(w, 700000 + pos + (count + {i}) * 8) == value'
        for i in range(8))
    grouped += ':\n                count = count + 8\n'
    return ast.parse(text.replace(before, grouped + before)).body[0]


def equality_groups(function):
    """Compare every original word in the original order, then the old tail."""
    text = ast.unparse(function)
    before = '''    while i + 8 <= size:
        if word_load(w, 700000 + i) != word_load(w, 940000 + i):
            return 0
        i = i + 8'''
    if text.count(before) != 1:
        raise ValueError('private raw-chunk comparison differs')
    grouped = '    while i + 64 <= size:\n        if '
    grouped += ' or '.join(
        f'word_load(w, 700000 + i + {i * 8}) != word_load(w, 940000 + i + {i * 8})'
        for i in range(8))
    grouped += ':\n            return 0\n        i = i + 64\n'
    return ast.parse(text.replace(before, grouped + before)).body[0]


def specialize(source, *, packing=False):
    tree = ast.parse(source)
    entry = tree.body[0]
    if (not isinstance(entry, ast.FunctionDef) or entry.name != 'advance'
            or not isinstance(entry.body[0], ast.If)
            or ast.unparse(entry.body[0].test)
            != 'length(o) != 128 or length(w) != 4194304'
            or ast.dump(ast.Module(body=entry.body[0].body, type_ignores=[]))
            != ast.dump(ast.parse('return 0'))):
        raise ValueError('private cold codec requires the original 4 MiB entry guard')
    put = next((node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == 'put'), None)
    word_store_enabled = put is not None and any(
        isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        and node.func.id == 'word_store' for node in ast.walk(put))
    changed = set()
    for index, function in enumerate(tree.body):
        if not isinstance(function, ast.FunctionDef):
            raise ValueError('unexpected cold author top-level statement')
        name = function.name
        if name in ORIGINAL_FUNCTIONS:
            digest = sha256(json.dumps(function_shape(function), separators=(',', ':'),
                                      ensure_ascii=True).encode()).hexdigest()
            if digest != ORIGINAL_FUNCTIONS[name]:
                raise ValueError('original private codec function changed: ' + name)
        if name == 'unpack_chunk':
            # RLE decoding remains unchanged. LZ literal ranges are disjoint.
            function = decoder_disjoint_copies(
                decoder_words(function), word_store_enabled=word_store_enabled)
            DisjointCopies().visit(function)
            changed.add(name)
        elif name == 'copy_forward':
            guarded = function.body[0]
            expected = ('distance != 0 and to >= source and to - source == distance '
                        'and to <= length(w) and size <= length(w) - to')
            if (not isinstance(guarded, ast.If)
                    or ast.dump(guarded.test) != ast.dump(ast.parse(expected, mode='eval').body)):
                raise ValueError('private forward-copy range guard differs')
            # first <= distance and every doubled copy <= written: each
            # individual copy is disjoint. Keep the old fallback untouched.
            DisjointCopies().visit(guarded)
            changed.add(name)
        elif packing and name == 'pack_chunk_rle':
            function = repeat_groups(function)
            DisjointCopies().visit(function)
            changed.add(name)
        elif packing and name in ('pack_lz', 'pack_chunk'):
            # Raw source 700000..765504, RLE 800000..865544, and LZ
            # 880000..945504 are mutually disjoint for these copy pairs.
            DisjointCopies().visit(function)
            changed.add(name)
        elif packing and name == 'chunk_equal':
            function = equality_groups(function)
            changed.add(name)
        tree.body[index] = function
    expected = {'unpack_chunk', 'copy_forward'}
    if packing:
        expected.update(('pack_chunk_rle', 'pack_lz', 'pack_chunk', 'chunk_equal'))
    if changed != expected:
        raise ValueError('private cold codec function set differs')
    return ast.unparse(ast.fix_missing_locations(tree)) + '\n'


# Complete non-memo driver views before/after the two checked-copy branches.
# These are historical comparison inputs only; current authoring and native
# execution continue to consume the complete physical current driver.
_CHECKED_DRIVER_HISTORY = {
    'cf80c2a4e70446b1973148eadb3033ee5625ce19ff57f9ff3162f7140eadd568':
        (63639, False, 63504, '8c6089f65e036dd09c71054bf291e948ec0e76ff9f2efe197763e5ba92f63aed'),
    '1f024a3b462f6e8bb7077ce474a5bf61112148f23de89085aa3fa07890c6ad47':
        (64330, True, 63932, '9f24a9b96115a6ce59d13a0c58878fd948b7972b501d58bc1004497f8649d593'),
}


def original_checked_driver_source(source):
    """Invert this exact copy layer for the two complete historical views.

    Both endpoints are full-source byte identities. No changed guard, helper,
    whitespace, duplicate function or already historical source is admitted.
    The new physical source is never returned as a historical qualification.
    """
    raw = source.encode('utf-8')
    identity = _CHECKED_DRIVER_HISTORY.get(sha256(raw).hexdigest())
    if identity is None or len(raw) != identity[0]:
        raise ValueError('checked driver history requires a complete pinned current view')
    _, word_store_enabled, previous_size, previous_digest = identity
    tree = ast.parse(source)
    matches = [node for node in tree.body
               if isinstance(node, ast.FunctionDef) and node.name == 'unpack_chunk']
    if len(matches) != 1:
        raise ValueError('checked driver history requires one complete decoder')
    expected = {
        'amount <= distance': '''if amount <= distance:
    move_within(w, 940000 + out, 940000 + out - distance, amount)
else:
    copy_forward(w, 940000 + out, 940000 + out - distance, amount, distance)
''',
        'amount < 8': '''if amount < 8:
    mask = (1 << (amount * 8)) - 1
    preserved = word_load(w, 940000 + out) & (mask ^ 18446744073709551615)
    word_store(w, 940000 + out, preserved | (word_load(w, pos) & mask))
else:
    move_within(w, 940000 + out, pos, amount)
''',
    }
    counts = {name: 0 for name in expected}

    class Restore(ast.NodeTransformer):
        def visit_If(self, node):
            condition = ast.unparse(node.test)
            if condition in expected:
                if ast.dump(node) != ast.dump(ast.parse(expected[condition]).body[0]):
                    raise ValueError('checked driver history copy branch differs: ' + condition)
                counts[condition] += 1
                return node.orelse[0]
            return self.generic_visit(node)

    Restore().visit(matches[0])
    if counts != {'amount <= distance': 1, 'amount < 8': int(word_store_enabled)}:
        raise ValueError('checked driver history copy layer count differs')
    previous = ast.unparse(ast.fix_missing_locations(tree)) + '\n'
    raw = previous.encode('utf-8')
    if len(raw) != previous_size or sha256(raw).hexdigest() != previous_digest:
        raise ValueError('checked driver history complete predecessor differs')
    return previous
