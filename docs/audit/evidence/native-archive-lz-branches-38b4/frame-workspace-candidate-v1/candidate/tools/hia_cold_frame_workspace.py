"""Private, opt-in fixed-workspace stores for the ordinary cold driver.

All syscall frames, state transitions and original fallbacks remain intact.
Only contiguous put calls whose full extent is already known to fit become
same-order word_store primitives. This module does not execute a product.
"""
import ast
from hashlib import sha256


SOURCE_SHA256 = '3e46c5eecde17bbece909614018a2566aed2a8a319a6343c1f5d2bf94e8ec99f'
FUNCTION_PINS = {
    'advance': '769f19f86b3fc56ef5b5e95188e82cdeac98cede73d6f9032e9efcf88e81aae9',
    'copying': '146353b6e173d94925519790ff3844160dd10cbe159806acc01ea1b11bbf6259',
    'transfer': '78de570e3a3a93b7c969b32bd81446900b64a37bb4bdbe8d827a9bb0094278f8',
    'frame': 'ed24d30fa70b86c7b83d83eb59d758a874df5bded543b9ccdbad625a48616cca',
    'frame_step': '715dcd1905ab8ef4489a3ad8e63040db2fb986105da560fcc5d3595786e57f70',
    'view': '16b83587797c4f567afae0e9fd1712d0b0b5ff9c8095811145a8b1f112083c74',
    'call': 'd6232990b29043acdb134a256679b4727b13948ac8016af8708edc59b7511e58',
    'put': '8b85fc37872b0f9d1e0318bce0e1c9babc4d1f6a8d5a1eead9df507c38af03d7',
}

FRAME = '''def frame(o: mutbuf, w: mutbuf, header: u64, size: u64, parts: u64, count: u64, after: u64) -> u32:
    if count > 128 or size > 65536:
        return finish(o, w, 65)
    put(w, 3080, after)
    put(w, 3088, parts)
    put(w, 3096, count)
    put(w, 3104, 0)
    put(w, 3112, header)
    put(w, 3120, size)
    put(w, 3128, size)
    put(w, 3136, 0)
    return call(o, w, 1600, 319, 600000, 2, 0, 0, 0, 0, 3)'''

COPYING = '''def copying(o: mutbuf, w: mutbuf, source: u64, target: u64, offset: u64, count: u64, resume: u64) -> u32:
    if count == 0:
        put(w, 0, resume)
        put(w, 8, 0)
        return 4
    put(w, 848, source)
    put(w, 856, target)
    put(w, 864, count)
    put(w, 872, offset)
    put(w, 880, resume)
    return call(o, w, 202, 40, target, source, 872, count, 0, 0, 48)'''

VIEW = '''def view(w: mutbuf, index: u64, file: u64, offset: u64, size: u64) -> u64:
    put(w, 330000 + index * 24, file)
    put(w, 330008 + index * 24, offset)
    put(w, 330016 + index * 24, size)
    return 0'''


def _fixed_guard(original, prefix, extent):
    lines = original.splitlines()
    stores = lines[prefix:-1]
    if any(not line.startswith('    put(w, ') for line in stores):
        raise ValueError('fixed workspace contains a non-store')
    fast = ['    if length(w) >= ' + str(extent) + ':']
    fast.extend('    ' + line.replace('put(', 'word_store(', 1)
                for line in stores)
    fast.append('    ' + lines[-1])
    return '\n'.join(lines[:prefix] + fast + lines[prefix:])


REPLACEMENTS = {
    'frame': (FRAME, _fixed_guard(FRAME, 3, 3144)),
    'copying': (COPYING, _fixed_guard(COPYING, 5, 888)),
    'view': (VIEW, VIEW.splitlines()[0] + '''
    if index < 128:
        frame_view_at = 330000 + index * 24
        if length(w) >= frame_view_at + 24:
            word_store(w, frame_view_at, file)
            word_store(w, frame_view_at + 8, offset)
            word_store(w, frame_view_at + 16, size)
            return 0
''' + '\n'.join(VIEW.splitlines()[1:])),
}


def _functions(source):
    if type(source) is not str:
        raise ValueError('complete private source required')
    nodes = ast.parse(source).body
    if len(nodes) != 73 or any(not isinstance(n, ast.FunctionDef) for n in nodes):
        raise ValueError('private driver function inventory changed')
    result = {n.name: ast.get_source_segment(source, n) for n in nodes}
    if len(result) != len(nodes):
        raise ValueError('duplicate private function')
    return result


def _admit(source):
    if sha256(source.encode()).hexdigest() != SOURCE_SHA256:
        raise ValueError('complete original private driver differs')
    functions = _functions(source)
    for name, pin in FUNCTION_PINS.items():
        if name not in functions or sha256(functions[name].encode()).hexdigest() != pin:
            raise ValueError('private source function changed: ' + name)
    if any(isinstance(n, ast.Name) and n.id == 'frame_view_at'
           for n in ast.walk(ast.parse(source))):
        raise ValueError('private local already exists')
    return functions


def original_source(candidate):
    functions = _functions(candidate)
    restored = candidate
    for name, (old, new) in REPLACEMENTS.items():
        if functions.get(name) != new or restored.count(new) != 1:
            raise ValueError('complete workspace inverse differs: ' + name)
        restored = restored.replace(new, old, 1)
    _admit(restored)
    return restored


def guard_frame_workspace(source):
    functions = _admit(source)
    candidate = source
    for name, (old, new) in REPLACEMENTS.items():
        if functions.get(name) != old or candidate.count(old) != 1:
            raise ValueError('original workspace helper differs: ' + name)
        candidate = candidate.replace(old, new, 1)
    if original_source(candidate) != source:
        raise ValueError('complete source inverse differs')
    return candidate
