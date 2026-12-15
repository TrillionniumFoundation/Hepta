"""Pure byte-model checks of journal prefixes; never runs plan operations.

Original HIA-author function bodies are interpreted as Python with explicit
byte-buffer helpers. The unchanged archive author's journal_bytes function
checks both stream segmentations. Native timing/qualification is separate.
"""
from pathlib import Path
import ast
import collections
import hashlib
import json
import struct
import time
import zipfile
import hia_cold_small_record_coalescing as candidate

BASE = Path(__file__).resolve().parent
ARCHIVE = Path('/tmp/hia-aa912-plan-data-coalescing-38b4-v1/original.zip')
WORKSPACE = 4194304

def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}

def stamp(path):
    s = path.stat()
    return [str(v) for v in (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_mode)]

def get(w, at):
    assert 0 <= at <= len(w) - 8
    return struct.unpack_from('<Q', w, at)[0]

def put(w, at, value):
    assert 0 <= at <= len(w) - 8
    struct.pack_into('<Q', w, at, value & ((1 << 64) - 1))

def copyw(w, target, source, size):
    assert 0 <= target <= len(w) and 0 <= source <= len(w)
    assert 0 <= size <= len(w) - target and size <= len(w) - source
    assert target + size <= source or source + size <= target or size == 0
    w[target:target + size] = w[source:source + size]

def function(text, name, extra):
    selected = [n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(selected) == 1
    node = selected[0]
    assert not any(isinstance(n, (ast.Import, ast.ImportFrom, ast.Attribute)) for n in ast.walk(node))
    namespace = {'readbuf': bytes, 'mutbuf': bytearray, 'u64': int, 'u32': int,
                 'word_load': get, 'get': get, 'put': put, 'copyw': copyw,
                 'minimum': min, 'failed': lambda r: r >= (1 << 63), **extra}
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<fixed-author-byte-model>', 'exec'), namespace)
    return namespace[name]

def main():
    started = time.monotonic_ns()
    before = stamp(ARCHIVE)
    original = (BASE / 'FOUR_FUNCTIONS_BEFORE.py').read_text()
    transformed = candidate.coalesce_small_records(original)
    assert candidate.original_source(transformed) == original
    old_nodes = {n.name: ast.get_source_segment(original, n) for n in ast.parse(original).body}
    new_nodes = {n.name: ast.get_source_segment(transformed, n) for n in ast.parse(transformed).body}
    assert [name for name in old_nodes if old_nodes[name] != new_nodes[name]] == ['journal']
    rejected = []
    for name, changed in (
            ('duplicate-transform', transformed),
            ('workspace-admission', original.replace('length(w) != 4194304', 'length(w) != 4194303')),
            ('node-argument-bound', original.replace('n > 128', 'n > 129')),
            ('chunk-bound', original.replace('minimum(16384, remaining)', 'minimum(16383, remaining)')),
            ('journal-phase', original.replace('62000, 64, 1001', '62000, 64, 1002'))):
        try:
            candidate.coalesce_small_records(changed)
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError('changed author admitted: ' + name)
    emitted = []
    def archive_memory(s, o, w, buffer, size, after):
        assert 0 <= buffer <= len(w) and 0 <= size <= len(w) - buffer
        for offset in range(0, size, 16384):
            emitted.append(bytes(w[buffer + offset:buffer + min(size, offset + 16384)]))
        return after
    journal_old = function(original, 'journal', {'archive_memory': archive_memory})
    journal_new = function(transformed, 'journal', {'archive_memory': archive_memory})
    raw = (BASE / 'inputs/archive.py').read_bytes()
    assert pin(raw)['git_blob'] == 'b68a8f9fca2a69b9e6ed68b082785dde0a71d298'
    tree = ast.parse(raw)
    source = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign)
                                 and any(isinstance(t, ast.Name) and t.id == 'SOURCE' for t in n.targets)))
    source = source.replace('@JOURNAL@', str(int.from_bytes(b'HIAQJL01', 'little')))
    reader_source = source[source.index('def journal_bytes('):source.index('\ndef inventory(')]
    reader = function(reader_source, 'journal_bytes', {})
    driver, old_reader, new_reader = (bytearray(WORKSPACE) for _ in range(3))
    totals, phases, whole = collections.Counter(), [], hashlib.sha256()
    def execute_prefix(fn):
        emitted.clear()
        phase = fn(b'', bytearray(128), driver, 1000, 0)
        if phase == 1001:
            phase = fn(b'', bytearray(128), driver, 1001, 0)
        assert phase == 1002
        return tuple(emitted)
    def observe(chunks, work):
        for chunk in chunks:
            assert 0 < len(chunk) <= 16384
            work[940000:940000 + len(chunk)] = chunk
            assert reader(work, len(chunk)) == 1
    with zipfile.ZipFile(ARCHIVE) as archive:
        paths = sorted(n for n in archive.namelist() if '/source/examples/hia_bootstrap/cold_plans/' in n and n.endswith('.hiacases'))
        assert len(paths) == 60
        for ordinal, path in enumerate(paths):
            raw = archive.read(path)
            magic, count, reserved1, reserved2 = struct.unpack_from('<8s3Q', raw)
            assert magic == b'HIAQPL01' and reserved1 == reserved2 == 0
            for work in (old_reader, new_reader):
                for at in (2040, 2048, 2056):
                    put(work, at, 0)
            cursor, counts = 32, collections.Counter()
            for index in range(count):
                op, identity, argc, payload = struct.unpack_from('<4Q', raw, cursor)
                assert 1 <= op <= 17 and argc <= 128 and payload <= 1048576
                size = argc * 8 + payload
                cursor += 32
                body = raw[cursor:cursor + size]
                assert len(body) == size
                cursor += size
                for at, value in ((1500008, index), (1500016, op), (1500024, identity),
                                  (1500032, argc), (1500040, payload), (1500080, 0),
                                  (144, 0), (152, 0), (1500064, 0), (1500072, 0)):
                    put(driver, at, value)
                driver[2097152:2097152 + size] = body
                old, new = execute_prefix(journal_old), execute_prefix(journal_new)
                original_bytes = b''.join(old)
                assert original_bytes == b''.join(new) and original_bytes[64:] == body
                fast = 0 < size <= 1024
                assert len(old) - len(new) == int(fast)
                assert (len(new) == 1) if fast else (old == new)
                observe(old, old_reader)
                observe(new, new_reader)
                for work in (old_reader, new_reader):
                    assert tuple(get(work, at) for at in (2040, 2048, 2056)) == (index + 1, 0, 0)
                counts['body_zero' if size == 0 else ('small_nonzero_body_le1024' if fast else 'larger_body')] += 1
                counts['old_prefix_chunks'] += len(old)
                counts['new_prefix_chunks'] += len(new)
                whole.update(original_bytes)
            assert cursor == len(raw)
            totals.update(counts)
            totals['nodes'] += count
            phases.append({'path': path, 'plan': pin(raw), 'nodes': count, **dict(counts)})
            print(json.dumps({'phase': ordinal + 1, 'nodes_checked': totals['nodes'],
                              'saved_prefix_chunks': totals['old_prefix_chunks'] - totals['new_prefix_chunks']}), flush=True)
    assert totals['nodes'] == 479890 and totals['small_nonzero_body_le1024'] == 447178
    assert stamp(ARCHIVE) == before
    result = {
        'schema': 'hepta.audit.small-journal-prefix-pure-data-controls.v1',
        'status': 'PURE_DATA_CONTROLS_PASS_NATIVE_MEASUREMENT_PENDING',
        'original_source_head': 'aa91273099b1b7e4b358d7e4e19bb2b3263753d3',
        'original_run': 49483320956, 'original_artifact': 16853137678,
        'native_product_executed': False, 'original_cold_gate_passed': False,
        'model_scope': 'Original plan headers/bodies with zero result length; no plan operation execution.',
        'complete_author_view_executed': False, 'native_performance_gain_proved': False,
        'unchanged_native_archive_function_modeled': pin(reader_source.encode()),
        'original_journal_function': pin(old_nodes['journal'].encode()),
        'changed_journal_function': pin(new_nodes['journal'].encode()),
        'transform_source': pin(Path(candidate.__file__).read_bytes()),
        'all_other_four_view_functions_unchanged': True, 'complete_four_view_inverse_equal': True,
        'changed_author_rejections': rejected,
        'original_archive_physical_before': before, 'original_archive_physical_after': stamp(ARCHIVE),
        'logical_prefix_stream_sha256': whole.hexdigest(),
        'totals': dict(totals), 'phases': phases, 'elapsed_ns': time.monotonic_ns() - started,
    }
    (BASE / 'PURE_DATA_RESULT.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'phases'}, sort_keys=True))

if __name__ == '__main__':
    main()
