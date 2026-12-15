"""Coalesce short argument-only journal records; preserve every byte.

This private author transform applies after the existing word/codec rewrites.
Only a zero-payload body of 1..32 bytes is selected. Payload records retain
separate framing and the original codec cache. No execution result is cached.
The source of the original journal, entry guard, node admission and chunk bound
is pinned. The complete input source is recovered by the inverse transform.
"""
import ast
from hashlib import sha256


ORIGINAL_FUNCTIONS = {
    'advance': '769f19f86b3fc56ef5b5e95188e82cdeac98cede73d6f9032e9efcf88e81aae9',
    'node': '56c3f6fab0581f7e9ad2d9179e4c5bf919d9c1c43388a1a4d00f3bf5f06d8b3a',
    'journal': '73b75c93994d42f83ab6eb71c816a31f475aab48f1dc83e630fe4f03782cc294',
    'archive_count': '3f79cc2632550a6ec7e0fffa1cb73fea44cf05b151270cec2ad22fdbf56bf5da',
}
ORIGINAL = '        return archive_memory(s, o, w, 62000, 64, 1001)'
REPLACEMENT = '''        journal_body_size = word_load(w, 1500032) * 8 + word_load(w, 1500040)
        if word_load(w, 1500040) == 0 and journal_body_size != 0 and journal_body_size <= 32:
            copyw(w, 62064, 2097152, journal_body_size)
            return archive_memory(s, o, w, 62000, 64 + journal_body_size, 1002)
        return archive_memory(s, o, w, 62000, 64, 1001)'''


def _functions(source):
    if type(source) is not str:
        raise ValueError('complete private author source required')
    tree = ast.parse(source)
    if any(not isinstance(node, ast.FunctionDef) for node in tree.body):
        raise ValueError('private author must contain only function definitions')
    functions = {node.name: node for node in tree.body}
    if len(functions) != len(tree.body):
        raise ValueError('duplicate private author function')
    return functions


def original_source(current):
    functions = _functions(current)
    if 'journal' not in functions:
        raise ValueError('private journal missing')
    node = functions['journal']
    text = ast.get_source_segment(current, node)
    if text.count(REPLACEMENT) != 1:
        raise ValueError('complete small-record inverse differs')
    restored = text.replace(REPLACEMENT, ORIGINAL, 1)
    if sha256(restored.encode()).hexdigest() != ORIGINAL_FUNCTIONS['journal']:
        raise ValueError('original journal preimage differs')
    if current.count(text) != 1:
        raise ValueError('private journal occurrence differs')
    result = current.replace(text, restored, 1)
    _admit(result)
    return result


def _admit(source):
    functions = _functions(source)
    for name, expected in ORIGINAL_FUNCTIONS.items():
        if name not in functions:
            raise ValueError('private source function missing: ' + name)
        text = ast.get_source_segment(source, functions[name])
        if sha256(text.encode()).hexdigest() != expected:
            raise ValueError('private source function changed: ' + name)
    if any(isinstance(node, ast.Name) and node.id == 'journal_body_size'
           for node in ast.walk(functions['journal'])):
        raise ValueError('private journal local already exists')
    return functions


def coalesce_small_records(source):
    functions = _admit(source)
    old = ast.get_source_segment(source, functions['journal'])
    if old.count(ORIGINAL) != 1:
        raise ValueError('original small-record transition differs')
    new = old.replace(ORIGINAL, REPLACEMENT, 1)
    if source.count(old) != 1:
        raise ValueError('private journal occurrence differs')
    result = source.replace(old, new, 1)
    if original_source(result) != source:
        raise ValueError('complete private source inverse differs')
    return result
