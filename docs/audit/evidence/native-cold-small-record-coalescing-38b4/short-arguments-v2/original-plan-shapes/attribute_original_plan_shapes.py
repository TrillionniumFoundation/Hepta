"""Read all original plan bytes; count candidate shapes without executing plans."""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib
import json
import struct
import time

HERE = Path(__file__).resolve().parent
SOURCE = Path('/tmp/runtime-aa912-journal-component-38b4-v2/source')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def physical(path):
    s = path.stat()
    return [str(getattr(s, key)) for key in
            ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')]


start = time.monotonic_ns()
original = json.loads((HERE / 'PURE_DATA_RESULT.json').read_text())
rows = []
totals = Counter()
by_op = defaultdict(Counter)
assert len(original['phases']) == 60
for row in original['phases']:
    path = SOURCE / row['path'].removeprefix('chain/cold/source/')
    assert path.is_file() and not path.is_symlink() and path.stat().st_nlink == 1
    before = physical(path)
    raw = path.read_bytes()
    assert pin(raw) == row['plan']
    magic, count, first, second = struct.unpack_from('<8s3Q', raw)
    assert magic == b'HIAQPL01' and count == row['nodes'] and first == second == 0
    cursor = 32
    counts = Counter()
    seen = defaultdict(set)
    for _ in range(count):
        op, identifier, argc, payload = struct.unpack_from('<4Q', raw, cursor)
        assert 1 <= op <= 17 and argc <= 128 and payload <= 1048576
        amount = argc * 8 + payload
        body = raw[cursor+32:cursor+32+amount]
        assert len(body) == amount
        cursor += 32 + amount
        fields = ['nodes', 'payload' if payload else 'no_payload']
        if 1 <= amount <= 1024:
            fields.append('original_coalesce')
            fields.append('repeated_exact_small_body' if body in seen[op] else 'first_exact_small_body')
            seen[op].add(body)
        if payload == 0:
            for limit in (16, 32, 64, 1024):
                if 1 <= amount <= limit:
                    fields.append('pure_arguments_le' + str(limit))
        if op != 2 and 1 <= amount <= 1024:
            fields.append('excluding_literal_le1024')
        counts.update(fields)
        by_op[op].update(fields)
    assert cursor == len(raw) and counts['nodes'] == count
    assert physical(path) == before and pin(path.read_bytes()) == row['plan']
    totals.update(counts)
    rows.append({'path': str(path), 'original_artifact_member': row['path'],
                 'pin': row['plan'], 'physical_before_after': before, 'counts': dict(counts)})
assert totals['nodes'] == 479890 and totals['original_coalesce'] == 447178
result = {'schema': 'hepta.audit.small-record-original-plan-shape-attribution.v1',
          'passed': True, 'original_source': 'aa91273099b1b7e4b358d7e4e19bb2b3263753d3',
          'original_artifact': 16853137678, 'original_plan_pins_all_equal': True,
          'native_executed': False, 'plan_operations_executed': False,
          'performance_inferred_from_chunk_counts': False,
          'body_repetition_scope': 'Complete equal bytes within the same opcode and same original plan; not a measured cache hit.',
          'totals': dict(totals), 'by_opcode': {str(k): dict(v) for k, v in sorted(by_op.items())},
          'plans': rows, 'elapsed_ns': time.monotonic_ns() - start}
(HERE / 'ORIGINAL_PLAN_SHAPES.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k != 'plans'}, sort_keys=True))
