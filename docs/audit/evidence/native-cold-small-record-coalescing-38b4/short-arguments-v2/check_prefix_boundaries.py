"""Finite byte model of the original and candidate journal, with no native execution."""
from pathlib import Path
import ast
import hashlib
import json
import struct
import time
import hia_cold_small_record_coalescing as transform

BASE = Path(__file__).resolve().parent
WORKSPACE = 4194304

def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}

def get(w, at):
    assert 0 <= at <= len(w) - 8
    return struct.unpack_from('<Q', w, at)[0]

def put(w, at, value):
    assert 0 <= at <= len(w) - 8
    struct.pack_into('<Q', w, at, value)

copies, chunks = [], []
def copyw(w, target, source, size):
    assert target == 62064 and source == 2097152 and 1 <= size <= 32
    assert target + size <= source and source + size <= len(w)
    copies.append((target, source, size))
    w[target:target + size] = w[source:source + size]

def archive(s, o, w, start, size, phase):
    assert 0 <= start <= len(w) and 0 <= size <= len(w) - start
    chunks.append(bytes(w[start:start + size]))
    return phase

def journal(source):
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == 'journal']
    assert len(nodes) == 1
    assert not any(isinstance(n, (ast.Import, ast.ImportFrom, ast.Attribute)) for n in ast.walk(nodes[0]))
    namespace = {'readbuf': bytes, 'mutbuf': bytearray, 'u64': int, 'u32': int,
                 'word_load': get, 'put': put, 'copyw': copyw,
                 'failed': lambda value: value >= 1 << 63,
                 'finish': lambda o, w, code: ('finish', code),
                 'archive_memory': archive}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<fixed-journal-byte-model>', 'exec'), namespace)
    return namespace['journal']

started = time.monotonic_ns()
original = (BASE / 'ORIGINAL_POLICY.py').read_text()
candidate = (BASE / 'CANDIDATE_POLICY.py').read_text()
assert transform.coalesce_small_records(original) == candidate
assert transform.original_source(candidate) == original
old, new = journal(original), journal(candidate)
work = bytearray(WORKSPACE)
pattern = bytes((i * 73 + 19) & 255 for i in range(1049600))
count = selected = 0
stream_digest = hashlib.sha256()
for argc in range(129):
    for payload in (0, 1, 8, 31, 32, 33, 1024, 16383, 16384, 16385, 1048576):
        size = argc * 8 + payload
        work[2097152:2097152 + size] = pattern[:size]
        for result_length in (0, 1, 16777216, 9223372036853726207):
            for at, value in ((1500008, count), (1500016, 5), (1500024, 1),
                              (1500032, argc), (1500040, payload), (1500080, 0),
                              (144, 3), (152, result_length), (1500064, 1), (1500072, 0)):
                put(work, at, value)
            outputs, paths = [], []
            for fn in (old, new):
                chunks.clear()
                copies.clear()
                phase = fn(b'', bytearray(128), work, 1000, 0)
                first_phase = phase
                if phase == 1001:
                    phase = fn(b'', bytearray(128), work, 1001, 0)
                assert phase == 1002
                outputs.append(b''.join(chunks))
                paths.append((first_phase, tuple(copies)))
            fast = payload == 0 and 1 <= argc <= 4
            assert outputs[0] == outputs[1]
            assert len(outputs[0]) == 64 + size and outputs[0][64:] == pattern[:size]
            assert paths[0] == (1001, ())
            assert paths[1] == ((1002, ((62064, 2097152, size),)) if fast else (1001, ()))
            stream_digest.update(outputs[0])
            count += 1
            selected += fast
guards = 0
for phase in (1000, 1001, 1002, 1003, 1004, 1050, 1051, 1052, 1053):
    for result in (1 << 63, (1 << 64) - 1):
        for fn in (old, new):
            chunks.clear()
            copies.clear()
            before = hashlib.sha256(work).digest()
            assert fn(b'', bytearray(128), work, phase, result) == ('finish', 74)
            assert not chunks and not copies and before == hashlib.sha256(work).digest()
        guards += 1
rejected = []
for label, changed in (
        ('duplicate', candidate),
        ('workspace', original.replace('length(w) != 4194304', 'length(w) != 4194303')),
        ('node-argc', original.replace('n > 128', 'n > 129')),
        ('chunk-bound', original.replace('minimum(16384, remaining)', 'minimum(16383, remaining)')),
        ('journal-phase', original.replace('62000, 64, 1001', '62000, 64, 1002'))):
    assert changed != original
    try:
        transform.coalesce_small_records(changed)
    except ValueError:
        rejected.append(label)
    else:
        raise AssertionError(label)
result = {'schema': 'hepta.audit.short-argument-prefix-boundaries.v1',
          'status': 'FINITE_PREFIX_MODEL_PASS_NATIVE_PENDING',
          'scope': 'All admitted argument counts; eleven payload boundary lengths; four result-length headers. Result bytes and plan operations are not executed.',
          'cases': count, 'selected_cases': selected, 'first_failure_guard_pairs': guards,
          'rejected_source_changes': rejected, 'native_executed': False,
          'candidate': pin(candidate.encode()), 'original': pin(original.encode()),
          'transform': pin(Path(transform.__file__).read_bytes()),
          'script': pin(Path(__file__).read_bytes()),
          'selected_scratch_exclusive_bounds': [62064, 62096],
          'logical_prefix_sha256': stream_digest.hexdigest(),
          'elapsed_ns': time.monotonic_ns() - started}
(BASE / 'PREFIX_BOUNDARIES.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
print(json.dumps(result, sort_keys=True))
