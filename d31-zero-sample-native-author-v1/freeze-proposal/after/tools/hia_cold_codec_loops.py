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
            function = decoder_words(function)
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


# Private-driver-only relation. This does not change the public codec or
# authorize foreign alias views. The complete original driver admits exactly
# four MiB of exclusive workspace; slot 8191 ends at 3293190, inside that view.
# Each word store writes its upper six bytes back unchanged. The dictionary,
# every clear, the slot selector, positions and all match/encoding checks remain.
WORD_DICTIONARY_PARENT_SHA256 = '8c15c7099315806b9faf9b1c04078f5ffe24e9cd68a9f68785b173be56d8956f'
WORD_DICTIONARY_CURRENT_SHA256 = '0b9197d2a82f00cf624fba4c2871ad54fc7aa04c4cd65142dd2c7d8cabeb918b'
_WORD_DICTIONARY_BEFORE = '        previous = byte(w, at) | byte(w, at + 1) << 8\n        store(w, at, pos + 1 & 255)\n        store(w, at + 1, pos + 1 >> 8)'
_WORD_DICTIONARY_AFTER = '        cold_dictionary_word = word_load(w, at)\n        previous = cold_dictionary_word & 65535\n        word_store(w, at, cold_dictionary_word & 18446744073709486080 | pos + 1)'


def guarded_word_dictionary(source):
    if type(source) is not str or sha256(source.encode()).hexdigest() != WORD_DICTIONARY_PARENT_SHA256:
        raise ValueError('complete current private codec policy differs')
    if source.count(_WORD_DICTIONARY_BEFORE) != 1 or 'cold_dictionary_word' in source:
        raise ValueError('private dictionary access preimage differs')
    result = source.replace(_WORD_DICTIONARY_BEFORE, _WORD_DICTIONARY_AFTER, 1)
    if sha256(result.encode()).hexdigest() != WORD_DICTIONARY_CURRENT_SHA256:
        raise ValueError('complete private dictionary successor differs')
    if original_word_dictionary(result) != source:
        raise ValueError('private dictionary complete inverse differs')
    return result


def original_word_dictionary(source):
    if type(source) is not str or sha256(source.encode()).hexdigest() != WORD_DICTIONARY_CURRENT_SHA256:
        raise ValueError('complete private dictionary successor differs')
    if source.count(_WORD_DICTIONARY_AFTER) != 1:
        raise ValueError('private dictionary inverse preimage differs')
    result = source.replace(_WORD_DICTIONARY_AFTER, _WORD_DICTIONARY_BEFORE, 1)
    if sha256(result.encode()).hexdigest() != WORD_DICTIONARY_PARENT_SHA256:
        raise ValueError('complete private dictionary parent differs')
    return result


# This relation applies only to the complete private driver policy above.
# The six sampled words are a fast-miss predicate, never cache identity or
# integrity authority. Every skipped preindex still performs the original
# pack/unpack/full comparison. Cache-admissible encodings calculate the exact
# old whole-raw FNV before storing. Physical keys and all SHA checks are intact.
# The two original identical backref headers share one private helper solely to
# retain the original Core capacity bound. Both length branches, every write,
# and the original register-read position are retained exactly.
# 1501288..1501296 is an unused aligned private slot between the original raw
# fingerprint and physical-read registers. Every >=64 raw chunk overwrites it
# with the complete sample predicate; zero means preindex was skipped.
# The original raw/encoded >=64 guards precede its only consumption. Deferred
# FNV is a local value; the prior raw-fingerprint slot need not be updated.
# Each admitted chunk calls raw_cache_store at most once, before the next1101.
ZERO_SAMPLE_RAW_PARENT_SHA256 = '0b9197d2a82f00cf624fba4c2871ad54fc7aa04c4cd65142dd2c7d8cabeb918b'
ZERO_SAMPLE_RAW_CURRENT_SHA256 = '72a673d13fb5f8135bf03063e2117546279ea2231a834b9c95300f3824836d47'
_ZERO_SAMPLE_RAW_CHANGES = (('    if phase == 1101:\n        count = word_load(w, 1500288)\n        if count >= 64:\n            fingerprint = chunk_fingerprint(w, 700000, count)', '    if phase == 1101:\n        count = word_load(w, 1500288)\n        if count >= 64:\n            slot = count - 16 >> 1 & 18446744073709551608\n            fingerprint = count & 7 | word_load(w, 700000) | word_load(w, 700008) | word_load(w, 700000 + slot) | word_load(w, 700008 + slot) | word_load(w, 700000 + count - 16) | word_load(w, 700000 + count - 8)\n            word_store(w, 1501288, fingerprint)\n            if fingerprint == 0:\n                return resume(s, o, w, 1140)\n            fingerprint = chunk_fingerprint(w, 700000, count)'), ('def raw_cache_store(w: mutbuf, offset: u64, amount: u64) -> u64:\n    if word_load(w, 1500288) < 64 or amount < 64:\n        return 0\n    fingerprint = word_load(w, 1501280)', 'def raw_cache_store(w: mutbuf, offset: u64, amount: u64) -> u64:\n    if word_load(w, 1500288) < 64 or amount < 64:\n        return 0\n    fingerprint = word_load(w, 1501280)\n    if word_load(w, 1501288) == 0:\n        fingerprint = chunk_fingerprint(w, 700000, word_load(w, 1500288))'), ('        if length(w) >= 1501112:\n            word_store(w, 800000, 3688547331399043400)\n            word_store(w, 800008, word_load(w, 1500288))\n            word_store(w, 800016, 8)\n            word_store(w, 800024, 3)\n            word_store(w, 800032, word_load(w, 1501296))\n            word_store(w, 1500296, 40)\n            word_store(w, 1501104, 0)\n        else:\n            put(w, 800000, 3688547331399043400)\n            put(w, 800008, word_load(w, 1500288))\n            put(w, 800016, 8)\n            put(w, 800024, 3)\n            put(w, 800032, word_load(w, 1501296))\n            put(w, 1500296, 40)\n            put(w, 1501104, 0)', '        raw_backref_header(w, 1501296)'), ('        if length(w) >= 1501112:\n            word_store(w, 800000, 3688547331399043400)\n            word_store(w, 800008, word_load(w, 1500288))\n            word_store(w, 800016, 8)\n            word_store(w, 800024, 3)\n            word_store(w, 800032, word_load(w, 1501120))\n            word_store(w, 1500296, 40)\n            word_store(w, 1501104, 0)\n        else:\n            put(w, 800000, 3688547331399043400)\n            put(w, 800008, word_load(w, 1500288))\n            put(w, 800016, 8)\n            put(w, 800024, 3)\n            put(w, 800032, word_load(w, 1501120))\n            put(w, 1500296, 40)\n            put(w, 1501104, 0)', '        raw_backref_header(w, 1501120)'), ('def constants(w: mutbuf) -> u64:\n    if length(w) >= 600136:\n        word_store(w, 600000, 7236281173031348584)\n        word_store(w, 600008, 474080899117)\n        word_store(w, 600024, 7236281173031348584)\n        word_store(w, 600032, 110416787694381)\n        word_store(w, 600048, 0)\n        word_store(w, 600064, 263206486352)\n        word_store(w, 600080, 6137917272620941644)\n        word_store(w, 600088, 942491220)\n        word_store(w, 600104, 4845112664518509388)\n        word_store(w, 600112, 61767104615726)\n        word_store(w, 600128, 74029486398036)\n    else:\n        put(w, 600000, 7236281173031348584)\n        put(w, 600008, 474080899117)\n        put(w, 600024, 7236281173031348584)\n        put(w, 600032, 110416787694381)\n        put(w, 600048, 0)\n        put(w, 600064, 263206486352)\n        put(w, 600080, 6137917272620941644)\n        put(w, 600088, 942491220)\n        put(w, 600104, 4845112664518509388)\n        put(w, 600112, 61767104615726)\n        put(w, 600128, 74029486398036)\n    return 0\n', 'def constants(w: mutbuf) -> u64:\n    if length(w) >= 600136:\n        word_store(w, 600000, 7236281173031348584)\n        word_store(w, 600008, 474080899117)\n        word_store(w, 600024, 7236281173031348584)\n        word_store(w, 600032, 110416787694381)\n        word_store(w, 600048, 0)\n        word_store(w, 600064, 263206486352)\n        word_store(w, 600080, 6137917272620941644)\n        word_store(w, 600088, 942491220)\n        word_store(w, 600104, 4845112664518509388)\n        word_store(w, 600112, 61767104615726)\n        word_store(w, 600128, 74029486398036)\n    else:\n        put(w, 600000, 7236281173031348584)\n        put(w, 600008, 474080899117)\n        put(w, 600024, 7236281173031348584)\n        put(w, 600032, 110416787694381)\n        put(w, 600048, 0)\n        put(w, 600064, 263206486352)\n        put(w, 600080, 6137917272620941644)\n        put(w, 600088, 942491220)\n        put(w, 600104, 4845112664518509388)\n        put(w, 600112, 61767104615726)\n        put(w, 600128, 74029486398036)\n    return 0\n\ndef raw_backref_header(w: mutbuf, offset_register: u64) -> u64:\n    if length(w) >= 1501112:\n        word_store(w, 800000, 3688547331399043400)\n        word_store(w, 800008, word_load(w, 1500288))\n        word_store(w, 800016, 8)\n        word_store(w, 800024, 3)\n        word_store(w, 800032, word_load(w, offset_register))\n        word_store(w, 1500296, 40)\n        word_store(w, 1501104, 0)\n    else:\n        put(w, 800000, 3688547331399043400)\n        put(w, 800008, word_load(w, 1500288))\n        put(w, 800016, 8)\n        put(w, 800024, 3)\n        put(w, 800032, word_load(w, offset_register))\n        put(w, 1500296, 40)\n        put(w, 1501104, 0)\n    return 0\n'))


def guarded_zero_sample_raw_miss(source):
    if type(source) is not str or sha256(source.encode()).hexdigest() != ZERO_SAMPLE_RAW_PARENT_SHA256:
        raise ValueError('complete private raw fast-miss parent differs')
    result = source
    for before, after in _ZERO_SAMPLE_RAW_CHANGES:
        if result.count(before) != 1:
            raise ValueError('private raw fast-miss preimage differs')
        result = result.replace(before, after, 1)
    if sha256(result.encode()).hexdigest() != ZERO_SAMPLE_RAW_CURRENT_SHA256:
        raise ValueError('complete private raw fast-miss successor differs')
    if original_zero_sample_raw_miss(result) != source:
        raise ValueError('private raw fast-miss complete inverse differs')
    return result


def original_zero_sample_raw_miss(source):
    if type(source) is not str or sha256(source.encode()).hexdigest() != ZERO_SAMPLE_RAW_CURRENT_SHA256:
        raise ValueError('complete private raw fast-miss successor differs')
    result = source
    for before, after in reversed(_ZERO_SAMPLE_RAW_CHANGES):
        if result.count(after) != 1:
            raise ValueError('private raw fast-miss inverse preimage differs')
        result = result.replace(after, before, 1)
    if sha256(result.encode()).hexdigest() != ZERO_SAMPLE_RAW_PARENT_SHA256:
        raise ValueError('complete private raw fast-miss parent differs')
    return result
