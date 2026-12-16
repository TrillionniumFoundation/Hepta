"""Independent full data readback of the one normal compiler observation."""
from pathlib import Path
import hashlib
import json
import stat
import struct

ROOT = Path('/tmp/hia-current-core-compiler-observation-001')
CONFIG = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-core-compiler-observation-001/INPUTS.json')
OUT = Path('/tmp/root-current-core-compiler-peer-38b4')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]

def read(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1, str(path)
    raw = path.read_bytes()
    assert stamp(before) == stamp(path.lstat()) and len(raw) == before.st_size, str(path)
    return raw, before

def object_pairs(rows):
    value = {}
    for key, item in rows:
        assert key not in value, key
        value[key] = item
    return value

def parse(raw):
    return json.loads(raw, object_pairs_hook=object_pairs)

def verify_snapshot(snapshot, base):
    assert not snapshot['errors']
    for name, expected in snapshot['files'].items():
        path = Path(name) if base is None else base / name
        raw, observed = read(path)
        assert pin(raw) == {key: expected[key] for key in pin(raw)}, str(path)
        assert stat.S_IMODE(observed.st_mode) == expected['mode'], str(path)
        assert stamp(observed) == expected['physical'], str(path)
        for parent, parent_stamp in expected['parents'].items():
            s = Path(parent).lstat()
            assert [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid] == parent_stamp, parent
    return len(snapshot['files'])

def main():
    members = {}
    originals = {}
    for path in sorted(ROOT.rglob('*')):
        if path.is_dir():
            assert not path.is_symlink()
            continue
        raw, s = read(path)
        name = path.relative_to(ROOT).as_posix()
        members[name] = {**pin(raw), 'mode': stat.S_IMODE(s.st_mode)}
        originals[name] = raw
    assert len(members) == 53 and sum(x['bytes'] for x in members.values()) == 6337277
    result = parse(originals['RESULT.json'])
    assert result['status'] == 'FINITE_NORMAL_COMPILATION_OBSERVED' and result['success'] is True
    assert result['completed_native_component_calls'] == 1 and result['target_executed'] is True
    assert result['emitted_output_executed'] is False and result['whole_compiler_qualified'] is False
    assert not result['finally_errors'] and not result['complete_output_read_errors']
    config = parse(read(CONFIG)[0])
    assert pin(read(CONFIG)[0]) == result['inputs_pin']
    source_before = parse(originals['SOURCE_INITIAL.json'])
    frozen_before = parse(originals['FROZEN_INITIAL.json'])
    assert source_before == parse(originals['SOURCE_FINAL.json'])
    assert frozen_before == parse(originals['FROZEN_FINAL.json'])
    source_count = verify_snapshot(source_before, Path(config['source_root']))
    frozen_count = verify_snapshot(frozen_before, None)
    for i, phase in enumerate(('prepare', 'compile', 'inspect')):
        prefix = str(i).zfill(2) + '-' + phase + '/'
        process = parse(originals[prefix + 'PROCESS.json'])
        child = parse(originals[prefix + 'CHILD_RESULT.json'])
        assert process == result['phases'][i]
        assert process['phase'] == phase and process['returncode'] == 0 and process['success'] is True
        assert process['timed_out'] is False and process['root_reaped'] is True
        assert process['group_absent_after_cleanup'] is True and process['echild_after_reap'] is True
        assert not process['finally_errors'] and not process['output_read_errors']
        assert child['success'] is True and child['native_component_calls'] == (1 if phase == 'compile' else 0)
        assert child['emitted_output_executed'] is False and not child['finally_errors']
        assert parse(originals[prefix + 'SOURCE_BEFORE.json']) == source_before
        assert parse(originals[prefix + 'SOURCE_AFTER.json']) == source_before
        assert parse(originals[prefix + 'FROZEN_BEFORE.json']) == frozen_before
        assert parse(originals[prefix + 'FROZEN_AFTER.json']) == frozen_before
        assert parse(originals[prefix + 'INPUTS_BEFORE.json']) == parse(originals[prefix + 'INPUTS_AFTER.json'])
    source = read(Path(config['source_root']) / config['actual_input']['path'])[0]
    expected = read(Path(config['reference_path']))[0]
    assert pin(source) == {k: config['actual_input'][k] for k in pin(source)}
    assert pin(expected) == config['reference']['expected']
    assert originals['01-compile/source.before.bin'] == source == originals['01-compile/source.after.bin']
    assert originals['01-compile/compiled.bin'] == expected
    assert originals['01-compile/output.bin'] == expected + b'\xa5' * ((1 << 20) - len(expected))
    assert len(originals['01-compile/workspace.bin']) == 1 << 20
    assert originals['01-compile/result.bin'] == struct.pack('<Q', len(expected)) + b'\xa5' * 8
    slots_raw = originals['01-compile/slots.before.bin']
    assert slots_raw == originals['01-compile/slots.after.bin'] and len(slots_raw) == 48
    slots = struct.unpack('<6Q', slots_raw)
    assert slots[1::2] == (477114, 1 << 20, 1 << 20)
    ranges = [(slots[i], slots[i] + slots[i + 1]) for i in (0, 2, 4)]
    assert all(0 < a < b < 1 << 64 for a, b in ranges)
    assert all(max(a[0], b[0]) >= min(a[1], b[1]) for i, a in enumerate(ranges) for b in ranges[i+1:])
    result_out = {'schema': 'hepta.audit.root-current-core-compilation-readback.v1',
                  'status': 'ALL_ORIGINAL_DATA_PASS', 'original_result': pin(originals['RESULT.json']),
                  'members': members, 'members_count': len(members), 'original_bytes': sum(x['bytes'] for x in members.values()),
                  'source_files': source_count, 'frozen_files': frozen_count,
                  'full_source_and_frozen_physical_maps_equal': True,
                  'actual_input': pin(source), 'actual_output': pin(expected),
                  'whole_output_tail_and_slots_checked': True, 'all_three_phases_clean': True,
                  'original_native_calls': 1, 'new_native_calls': 0, 'project_imports': 0,
                  'emitted_output_executed': False, 'whole_compiler_refinement_proved': False,
                  'whole_release_qualified': False}
    (OUT / 'ACTUAL_READBACK.json').write_text(json.dumps(result_out, indent=2, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in result_out.items() if k != 'members'}))

if __name__ == '__main__':
    main()
