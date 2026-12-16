"""Pure data verification of the single 64-call original-owner experiment."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import statistics
import struct

ROOT = Path(__file__).resolve().parent
RUN = ROOT / 'component-experiment-v2'
NATIVE = RUN / 'native'


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def require_pin(raw, expected):
    assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}


outer = json.loads((RUN / 'OWNER-RESULT.json').read_text())
owner = json.loads((RUN / 'owner.json').read_text())
owner_request_raw = (RUN / 'owner.json.request.json').read_bytes()
owner_request = json.loads(owner_request_raw)
result = json.loads((NATIVE / 'RESULT.json').read_text())
plan = json.loads((NATIVE / 'FROZEN-PLAN.json').read_text())
construction = json.loads((NATIVE / 'construction/construction.json').read_text())
calls = construction['calls']
assert outer['passed'] is True and result['passed'] is True
assert owner['status'] == 'OWNED_PROCESS_COMPLETED' and owner['returncode'] == 0
assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
assert owner['cleanup']['leader_reaped'] and owner['cleanup']['remaining_direct_children'] == []
assert not owner['timed_out'] and not owner['cleanup']['deadline_exceeded']
assert owner['request_sha256'] == sha256(owner_request_raw).hexdigest()
assert owner_request['qualification_seconds'] == 180 and owner_request['cleanup_seconds'] == 3
assert owner_request['deadline_ns'] == owner_request['started_ns'] + 180000000000
before_raw = (RUN / 'SOURCE-BEFORE.json').read_bytes()
after_raw = (RUN / 'SOURCE-AFTER.json').read_bytes()
assert before_raw == after_raw
require_pin(before_raw, outer['source_before'])
require_pin(after_raw, outer['source_after'])
snapshots = json.loads(before_raw)
for path, captured in snapshots.items():
    raw = Path(path).read_bytes()
    require_pin(raw, captured['pin'])
    assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == captured['git_blob']
owner_source = ROOT / 'source/tools/hia_selfhost_process_owner.py'
assert owner['implementation_sha256'] == sha256(owner_source.read_bytes()).hexdigest()
assert len(calls) == result['native_calls'] == 64 and result['construction_calls'] == 44
streams = []
for number, row in enumerate(calls):
    prefix = NATIVE / 'construction' / ('call-%04d' % number)
    values = {suffix: prefix.with_suffix('.' + suffix).read_bytes()
              for suffix in ('input', 'stdout', 'stderr', 'receipt', 'request', 'owner-stdout', 'owner-stderr')}
    streams.append(values)
    assert row['call'] == number and row['owner_returncode'] == row['returncode'] == 0
    assert values['stderr'] == values['owner-stdout'] == values['owner-stderr'] == b''
    for suffix in ('input', 'stdout', 'stderr', 'receipt', 'request'):
        require_pin(values[suffix], row[suffix])
    request = values['request']
    assert request[:8] == b'HIASUB01'
    header = list(struct.unpack_from('<16Q', request))
    assert header[2] == row['deadline_ns'] <= owner_request['deadline_ns']
    assert header[11:16] == [16777216, 16777216, 3000000000, 0, 0]
    strings = []
    at = 128
    for _ in range(header[9] + header[10]):
        size = struct.unpack_from('<Q', request, at)[0]
        value = request[at + 8:at + 8 + size]
        assert b'\0' not in value and request[at + 8 + size] == 0
        strings.append(value.decode())
        at += 9 + size
    assert at == len(request)
    assert strings[:header[9]] == ['child', *row['args']]
    assert strings[header[9]:] == ['PATH=', 'LANG=C', 'LC_ALL=C', 'TZ=UTC']
    receipt = values['receipt']
    assert len(receipt) == 128 and receipt[:8] == b'HIASBR01'
    words = list(struct.unpack('<8sq14Q', receipt))[1:]
    assert words == row['receipt_words']
    assert words[0:3] == [0, 0, 0] and words[3] > 0
    assert words[4] == words[5] == len(values['stdout'])
    assert words[6:11] == [0, 0, 0, 0, 0] and words[11:13] == [1, 1] and words[14] == 1
    assert words[13] == row['original_owner_elapsed_ns']


def tool(call, raw):
    require_pin(raw, calls[call]['tool_image'])


def triplet(call, source, machine_emitter):
    assert streams[call]['input'] == source
    assert calls[call]['tool_image']['sha256'] == plan['root_pins']['hia-seed-assembly']
    assert calls[call]['args'] == ['--agent-compact']
    assert calls[call + 1]['tool_image']['sha256'] == plan['root_pins']['hia-seed-projector']
    assert streams[call + 1]['input'] == b'[' + streams[call]['stdout'] + b',"f0",1]'
    assert streams[call + 2]['input'] == streams[call + 1]['stdout']
    assert calls[call + 2]['tool_image']['sha256'] == machine_emitter
    return streams[call + 2]['stdout']


src = ROOT / 'source'
v1 = plan['root_pins']['hia-seed-backend']
cold = triplet(0, (src / 'examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta').read_bytes(), v1)
packer = triplet(3, (src / 'examples/hia_bootstrap/seed_backend_filter_packer.hepta').read_bytes(), v1)
assert calls[6]['tool_image']['sha256'] == plan['root_pins']['hia-seed-filter-pack']
assert streams[6]['input'] == b'HIAFLT01' + struct.pack('<Q', len(packer)) + packer
tool(7, streams[6]['stdout'])
assert streams[7]['input'] == b'HIAFLT01' + struct.pack('<Q', len(cold)) + cold
assembly_flat = triplet(8, (src / 'examples/hia_bootstrap/seed_backend_assembly_packer.hepta').read_bytes(), v1)
assert calls[11]['tool_image']['sha256'] == plan['root_pins']['hia-seed-filter-pack']
assert streams[11]['input'] == b'HIAFLT01' + struct.pack('<Q', len(assembly_flat)) + assembly_flat
backend = sha256(streams[7]['stdout']).hexdigest()
parts = []
for index, role in enumerate(plan['front_order']):
    parts.append(triplet(12 + index * 3, (src / 'examples/hia_bootstrap' / (role + '.hepta')).read_bytes(), backend))


def packed(parts):
    offsets = [48 + sum(map(len, parts[3:3 + i])) for i in range(6)]
    inner = struct.pack('<6Q', *offsets) + b''.join(parts[3:9])
    sections = [*parts[:3], inner]
    return b'HIASBA01' + struct.pack('<4Q', *map(len, sections)) + b''.join(sections)


tool(39, streams[11]['stdout'])
assert streams[39]['input'] == packed(parts)
require_pin(streams[39]['stdout'], plan['expected_original_assembly'])
candidate_part = triplet(40, (src / 'examples/hia_bootstrap/seed_front_cursor/json_canonical.hepta').read_bytes(), backend)
changed_parts = list(parts)
changed_parts[2] = candidate_part
tool(43, streams[11]['stdout'])
assert streams[43]['input'] == packed(changed_parts)
for variant, index in (('original', 39), ('candidate', 43)):
    raw = (NATIVE / 'products' / (variant + '-assembly.elf')).read_bytes()
    assert raw == streams[index]['stdout']
    require_pin(raw, result['products'][variant])
manifest = json.loads((ROOT / 'original-inputs/COMPARISON_INPUTS_LOCAL.json').read_text())
case_rows = {row['name']: row for row in manifest['cases']}
sequence = []
for case in manifest['cases']:
    for pair in range(5):
        variants = ('original', 'candidate') if pair % 2 == 0 else ('candidate', 'original')
        sequence.extend((case['name'], pair, variant) for variant in variants)
assert len(result['comparisons']) == len(sequence) == 20
for number, (row, expected_sequence) in enumerate(zip(result['comparisons'], sequence), 44):
    assert (row['case'], row['pair'], row['variant']) == expected_sequence and row['call'] == number
    case = case_rows[row['case']]
    raw = (ROOT / 'original-inputs' / case['input_file']).read_bytes()
    expected = (ROOT / 'original-inputs' / case['expected_file']).read_bytes()
    assert streams[number]['input'] == raw and streams[number]['stdout'] == expected
    assert row['complete_original_output_equal'] is True and row['complete_stdout_bytes'] == len(expected)
    assert calls[number]['args'] == ['--agent-compact']
    tool(number, streams[39 if row['variant'] == 'original' else 43]['stdout'])

timing = {}
for name, group in result['timing'].items():
    timing[name] = {}
    for metric in ('original_owner_elapsed_ns', 'waited_owner_and_reaped_child_cpu_ns'):
        samples = {}
        for variant in ('original', 'candidate'):
            selected = [calls[row['call']] for row in result['comparisons']
                        if row['case'] == name and row['variant'] == variant]
            samples[variant] = [row[metric] if metric == 'original_owner_elapsed_ns'
                                else row['waited_owner_and_reaped_child_user_ns'] + row['waited_owner_and_reaped_child_system_ns']
                                for row in selected]
            assert samples[variant] == group[variant][metric]
        old, new = samples['original'], samples['candidate']
        median_ratio = statistics.median(new) / statistics.median(old)
        assert median_ratio == group['median_' + metric + '_ratio']
        paired = [b / a for a, b in zip(old, new)]
        timing[name][metric] = dict(samples, original_median=statistics.median(old),
                                   candidate_median=statistics.median(new), median_ratio=median_ratio,
                                   total_time_ratio=sum(new) / sum(old), paired_ratios=paired,
                                   paired_median_ratio=statistics.median(paired),
                                   candidate_faster_pairs=sum(b < a for a, b in zip(old, new)))
summary = {'schema': 'hepta.hia.json-cursor-component-raw-readback.v1',
           'passed': True, 'native_execution': False, 'original_native_calls': 64,
           'complete_raw_capture_files_verified': 448, 'complete_native_receipts_verified': 64,
           'construction_edges_verified': 44, 'complete_original_outputs_equal': 20,
           'complete_observed_stdout_bytes': sum(row['complete_stdout_bytes'] for row in result['comparisons']),
           'physical_snapshot_files_before_after': len(snapshots),
           'original_source_stat_and_hash_before_after_equal': True,
           'outer_original_owner_echild': True, 'whole_cold_qualified': False,
           'native_retries': result['retries'], 'native_elapsed_ns': result['elapsed_ns'],
           'timing': timing,
           'performance_conclusion': 'mixed local measurements; stable speedup not established'}
(ROOT / 'RAW_READBACK_LOCAL.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
print(json.dumps(summary, indent=2))
