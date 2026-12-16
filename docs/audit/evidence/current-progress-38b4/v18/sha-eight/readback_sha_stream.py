"""Read retained stream observations as data; never load a product or its harness."""
from pathlib import Path
import hashlib
import json
import statistics
import struct

ROOT = Path('/tmp/hia-root-sha-rolling8-38b4/stream-pair')


def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def main():
    observed = {}
    def read(path):
        before = path.stat()
        raw = path.read_bytes()
        after = path.stat()
        fields = ('st_dev', 'st_ino', 'st_size', 'st_mode', 'st_mtime_ns', 'st_ctime_ns')
        assert all(getattr(before, f) == getattr(after, f) for f in fields)
        observed[str(path.relative_to(ROOT))] = pin(raw)
        return raw
    def obj(path):
        return json.loads(read(path))
    config = obj(ROOT / 'INPUTS.json')
    inputs = {}
    for name, row in config['inputs'].items():
        raw = read(Path(row['path']))
        assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
        inputs[name] = raw
    for name, row in config['sources'].items():
        assert pin(read(ROOT / name)) == row
    attempt = ROOT / 'attempt001'
    phase_root = attempt / 'phase'
    outer = obj(attempt / 'RESULT.json')
    phase_raw = read(phase_root / 'RESULT.json')
    phase = json.loads(phase_raw)
    assert outer['phase_result'] == pin(phase_raw)
    assert outer['status'] == phase['status'] == 'VALID_STREAM_COMPONENT_PASS'
    for base, first, second in ((attempt, 'INPUTS_BEFORE.json', 'INPUTS_AFTER.json'),
                                (phase_root, 'INPUTS_BEFORE.json', 'INPUTS_AFTER.json'),
                                (phase_root, 'LOADER_BEFORE.json', 'LOADER_AFTER.json')):
        old, new = obj(base / first), obj(base / second)
        assert old == new and not old['errors']
    owner_raw = read(attempt / 'owner.json')
    owner = json.loads(owner_raw)
    request_raw = read(attempt / 'owner.json.request.json')
    request = json.loads(request_raw)
    assert owner['request_sha256'] == hashlib.sha256(request_raw).hexdigest()
    assert outer['owner']['receipt_sha256'] == hashlib.sha256(owner_raw).hexdigest()
    assert {k: v for k, v in outer['owner'].items()
            if k not in ('receipt_sha256', 'supervisor_returncode')} == owner
    assert outer['owner']['supervisor_returncode'] == 0
    assert owner['returncode'] == 0 and not owner['timed_out']
    assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
    assert owner['cleanup']['remaining_direct_children'] == []
    assert owner['qualification_seconds'] == request['qualification_seconds'] == 180
    assert owner['cleanup_seconds'] == request['cleanup_seconds'] == 3
    assert request['deadline_ns'] - request['started_ns'] == 180_000_000_000
    assert phase['actual_owner_deadline_ns'] == request['deadline_ns']
    raw_frames = read(phase_root / 'TRANSITIONS.bin')
    rows = [json.loads(line) for line in read(phase_root / 'TRANSITIONS.jsonl').splitlines()]
    assert len(rows) == 410 and len(raw_frames) == 410 * 2496
    sizes = [0, 1, 3, 55, 56, 63, 64, 65, 127, 128, 129, 65535, 65536, 65537, 1048576]
    assert config['boundary_sizes'] == sizes
    cases = [('boundary-' + str(n), bytes((i * 37 + 19) & 255 for i in range(n))) for n in sizes]
    cases += [('actual-result-warmup', inputs['sample'])]
    cases += [('actual-result-pair-' + str(i), inputs['sample']) for i in range(9)]
    at = 0
    measured = []
    for ordinal, (label, payload) in enumerate(cases):
        packets = [(0, b'\0', 0, 0)]
        packets.extend((1, b'\1' + payload[start:start+65536], 0, start)
                       for start in range(0, len(payload), 65536))
        packets.append((2, b'\2', 32, len(payload)))
        cpu = {'original': 0, 'candidate': 0}
        wall = {'original': 0, 'candidate': 0}
        for action, packet, returned, offset in packets:
            row = rows[at]
            frame = raw_frames[at * 2496:(at + 1) * 2496]
            values = struct.unpack_from('<8Q', frame)
            assert values[:6] == (at, ordinal, action, offset, len(packet), returned)
            assert row['label'] == label and row['ordinal'] == ordinal
            assert row['action'] == action and row['payload_offset'] == offset
            assert row['packet'] == pin(packet)
            assert (row['frame_offset'], row['frame_bytes']) == (at * 2496, 2496)
            order = ['original', 'candidate'] if ordinal % 2 == 0 else ['candidate', 'original']
            assert row['order'] == order
            assert row['whole_return_output_state_equal'] and row['guards_and_input_unchanged']
            # Both actual full output/state records are present, not just their hashes.
            assert frame[64:1280] == frame[1280:2496]
            assert (row['cpu_ns']['original'], row['cpu_ns']['candidate']) == values[6:]
            for name in cpu:
                assert type(row['cpu_ns'][name]) is int and row['cpu_ns'][name] > 0
                cpu[name] += row['cpu_ns'][name]
                wall[name] += row['wall_ns'][name]
            if action == 2:
                assert frame[64:96] == hashlib.sha256(payload).digest()
                assert frame[1280:1312] == hashlib.sha256(payload).digest()
            at += 1
        case = obj(phase_root / ('CASE_%02d.json' % ordinal))
        assert case == phase['cases'][ordinal]
        assert case['label'] == label and case['source'] == pin(payload)
        assert case['digest_hex'] == hashlib.sha256(payload).hexdigest()
        assert case['cpu_ns'] == cpu and case['wall_ns'] == wall
        assert case['paired_cpu_ratio_original_over_candidate'] == cpu['original'] / cpu['candidate']
        assert case['measured'] == (ordinal >= 16) and case['warmup'] == (ordinal == 15)
        if ordinal >= 16:
            measured.append(case)
    assert at == phase['transition_pairs'] == 410
    assert phase['native_entry_calls'] == config['planned_native_entry_calls'] == 820
    assert measured == phase['measured_pairs'] and len(measured) == 9
    ratios = [row['paired_cpu_ratio_original_over_candidate'] for row in measured]
    summary = phase['cpu_pair_summary']
    assert summary['median_ratio'] == statistics.median(ratios)
    assert summary['minimum_ratio'] == min(ratios) and summary['maximum_ratio'] == max(ratios)
    assert summary['candidate_faster_pairs'] == sum(x > 1 for x in ratios)
    for p in sorted(attempt.rglob('*')):
        if p.is_file() and str(p.relative_to(ROOT)) not in observed:
            read(p)
    report = {
        'schema': 'hepta.cold-sha-eight.retained-stream-independent-readback.v1',
        'status': 'COMPLETE_RETAINED_VALID_STREAM_DATA_PASS',
        'native_calls_executed_by_reader': 0, 'project_modules_imported_by_reader': 0,
        'retained_native_entry_calls': 820, 'complete_output_state_pairs': 410,
        'complete_final_standard_sha256_outputs': 50, 'measured_pairs': 9,
        'original_180_plus_3_owner_and_echild_verified': True,
        'all_retained_inputs_loaders_before_after_equal': True,
        'full_raw_frame_equality_and_cpu_totals_recomputed': True,
        'performance_decision': 'HOLD_KEEP_ORIGINAL_FOUR_ROUND_DEFAULT',
        'reason': 'Nine complete pairs give no sufficiently consistent gain; candidate is larger.',
        'cpu_pair_summary': summary,
        'limits': [
            'The raw record contains full output/state, not copied guard regions or return-register bytes; guard/input/return checks were performed by the original harness.',
            'One host and one actual retained result sample; no universal speed, statistical superiority, full cold, arbitrary-alias or installation qualification.',
            'The reader does not load native images, reproduce a product run, or attest executed Python code.'
        ],
        'observed_original_files': observed,
    }
    output = ROOT.parent / 'SHA_EIGHT_VALID_STREAM_READBACK.json'
    with output.open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({key: report[key] for key in ('status', 'complete_output_state_pairs',
          'measured_pairs', 'performance_decision', 'cpu_pair_summary')}))


if __name__ == '__main__':
    main()
