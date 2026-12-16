"""Pure standard-library byte-store models for the pinned helper source.

No target, syscall, fault process, or installed entry is executed. These
models check complete primitive write traces and every modified backing byte,
including partial writes before bounds errors and arbitrary view aliasing.
They are not a native compiler or proof of native code generation.
"""
from pathlib import Path
import ast
import copy
from functools import lru_cache
import gzip
import hashlib
import json
import time

ROOT = Path(__file__).resolve().parent
MASK = (1 << 64) - 1


class U64(int):
    def __new__(cls, value):
        return int.__new__(cls, int(value) & MASK)

    def __add__(self, other):
        return U64(int(self) + int(other))

    __radd__ = __add__

    def __sub__(self, other):
        return U64(int(self) - int(other))

    def __rsub__(self, other):
        return U64(int(other) - int(self))

    def __mul__(self, other):
        return U64(int(self) * int(other))

    __rmul__ = __mul__


class BoundsError(Exception):
    pass


class Memory:
    def __init__(self):
        self.modified = {}

    def read(self, at):
        return self.modified.get(at, (at * 37 + 11) & 255)


class View:
    def __init__(self, memory, memory_id, offset, length):
        self.memory, self.memory_id = memory, memory_id
        self.offset, self.length = offset, length


@lru_cache(maxsize=2)
def helper_code(source):
    tree = ast.parse(source)
    wanted = {'frame', 'copying', 'view', 'put', 'call', 'finish'}
    nodes = [copy.deepcopy(n) for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
    assert {n.name for n in nodes} == wanted
    for node in nodes:
        node.returns = None
        for arg in node.args.args:
            arg.annotation = None
    return compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), '<fixed-helper-data-model>', 'exec')


class Machine:
    def __init__(self, source, work_length, output_length, output_offset):
        self.wm = Memory()
        self.om = self.wm if output_offset is not None else Memory()
        self.w = View(self.wm, 0, 0, work_length)
        self.o = View(self.om, 0 if self.om is self.wm else 1,
                      0 if output_offset is None else output_offset, output_length)
        self.trace = []
        self.put_calls = 0
        self.length_calls = 0
        self.env = {'length': self.length, 'store': self.store, 'word_store': self.word_store}
        exec(helper_code(source), self.env)
        original_put = self.env['put']

        def counted_put(*args):
            self.put_calls += 1
            return original_put(*args)

        self.env['put'] = counted_put

    def length(self, view):
        self.length_calls += 1
        return view.length

    def store(self, view, at, value):
        at = int(at)
        if at >= view.length:
            raise BoundsError((view.memory_id, view.offset, view.length, at, 1))
        value = int(value) & 255
        view.memory.modified[view.offset + at] = value
        self.trace.append(['byte', view.memory_id, view.offset + at, value])

    def word_store(self, view, at, value):
        at = int(at)
        if at > view.length or 8 > view.length - at:
            raise BoundsError((view.memory_id, view.offset, view.length, at, 8))
        value = int(value) & MASK
        for i in range(8):
            view.memory.modified[view.offset + at + i] = (value >> (i * 8)) & 255
        self.trace.append(['word', view.memory_id, view.offset + at, str(value)])

    def run(self, name, args):
        parameters = ([self.w] if name == 'view' else [self.o, self.w]) + [U64(x) for x in args]
        try:
            result = {'return': int(self.env[name](*parameters))}
        except BoundsError as exc:
            result = {'bounds_error': list(exc.args[0])}
        result['writes'] = self.trace
        result['modified'] = [sorted(self.wm.modified.items())]
        if self.om is not self.wm:
            result['modified'].append(sorted(self.om.modified.items()))
        return result


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def main():
    begin = time.monotonic_ns()
    paths = [ROOT / 'source/original-policy.py.txt', ROOT / 'candidate/candidate-policy.py.txt',
             ROOT / 'candidate/tools/hia_cold_frame_workspace.py', Path(__file__)]
    before = {str(p.relative_to(ROOT)): pin(p.read_bytes()) for p in paths}
    original, candidate = (p.read_text() for p in paths[:2])
    functions = []
    fixed_edges = [0, 8, 16, 64, 848, 856, 864, 872, 880, 888,
                   3080, 3088, 3096, 3104, 3112, 3120, 3128, 3136, 3144,
                   330000, 330008, 330016, 330024, 330048, 333048, 333072]
    lengths = sorted({n + delta for n in fixed_edges for delta in (-1, 0, 1) if n + delta >= 0} | {4194304})
    wrap_index = ((-41250) * pow(3, -1, 1 << 61)) % (1 << 61)
    for length in lengths:
        for output_length, output_offset in [(0, None), (7, None), (8, None), (15, None),
                                             (63, None), (64, None), (128, None),
                                             (128, 0), (128, 840), (128, 3072), (128, 330000)]:
            for count, size in [(0, 0), (1, 64), (128, 65536), (129, 0), (1, 65537), (MASK, MASK)]:
                functions.append(('frame', length, output_length, output_offset, [MASK, size, 330000, count, MASK - 1]))
            for count in [0, 1, 65536, MASK]:
                functions.append(('copying', length, output_length, output_offset, [MASK, 3, MASK - 1, count, 1603]))
        for index in [0, 1, 127, 128, 129, MASK, wrap_index, wrap_index + (1 << 61)]:
            functions.append(('view', length, 0, None, [index, MASK, MASK - 1, MASK - 2]))
    rows = []
    totals = {'frame': 0, 'copying': 0, 'view': 0, 'bounds_errors': 0, 'fast_put_savings_cases': 0,
              'old_put_calls': 0, 'new_put_calls': 0, 'old_length_calls': 0, 'new_length_calls': 0}
    for ordinal, (name, length, olen, offset, args) in enumerate(functions):
        old = Machine(original, length, olen, offset)
        new = Machine(candidate, length, olen, offset)
        left, right = old.run(name, args), new.run(name, args)
        assert left == right, ('full byte/write-prefix mismatch', ordinal, name, length, olen, offset, args, left, right)
        totals[name] += 1
        totals['bounds_errors'] += 'bounds_error' in left
        totals['fast_put_savings_cases'] += old.put_calls > new.put_calls
        totals['old_put_calls'] += old.put_calls
        totals['new_put_calls'] += new.put_calls
        totals['old_length_calls'] += old.length_calls
        totals['new_length_calls'] += new.length_calls
        serialized = json.dumps(left, sort_keys=True, separators=(',', ':')).encode()
        rows.append({'ordinal': ordinal, 'function': name, 'work_length': length, 'output_length': olen,
                     'output_offset': offset, 'args': [str(x) for x in args], 'complete_equal': True,
                     'observation_sha256': hashlib.sha256(serialized).hexdigest(),
                     'complete_observation': left,
                     'write_count': len(left['writes']), 'result': {k: v for k, v in left.items() if k not in ('writes', 'modified')},
                     'put_calls': [old.put_calls, new.put_calls], 'length_calls': [old.length_calls, new.length_calls]})
    after = {str(p.relative_to(ROOT)): pin(p.read_bytes()) for p in paths}
    assert after == before
    cases_raw = (json.dumps(rows, sort_keys=True, separators=(',', ':')) + '\n').encode()
    cases_gzip = gzip.compress(cases_raw, mtime=0)
    (ROOT / 'MODEL_CASES.json.gz').write_bytes(cases_gzip)
    result = {'scope': 'pure AST/source byte-store test double; zero target or OS syscall execution',
              'passed': True, 'cases': len(rows), 'totals': totals, 'source_pins': before,
              'source_bytes_unchanged': True, 'full_modified_backings_and_ordered_primitive_writes_compared': True,
              'arbitrary_u64_wrapping_view_indices_included': True,
              'no_native_codegen_or_full_cold_qualification': True,
              'elapsed_ns': time.monotonic_ns() - begin,
              'complete_cases_expanded': pin(cases_raw), 'complete_cases_gzip': pin(cases_gzip)}
    raw = (json.dumps(result, indent=2) + '\n').encode()
    (ROOT / 'MODEL_READBACK.json').write_bytes(raw)
    print(json.dumps({'passed': True, 'cases': len(rows), 'totals': totals, 'readback': pin(raw),
                      'elapsed_ns': result['elapsed_ns'], 'native_calls': 0}, sort_keys=True))


if __name__ == '__main__':
    main()
