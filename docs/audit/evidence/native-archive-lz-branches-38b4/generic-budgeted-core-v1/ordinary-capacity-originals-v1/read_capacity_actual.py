"""Independent complete-data readback for the one valid capacity slot call."""
from pathlib import Path
import hashlib
import json
import stat
import struct
import time
import traceback

BASE = Path('/tmp/hia-generic-budgeted-core-001/ordinary-semantic-v1')
ROOT = BASE / 'observation/attempt001'
CONFIG = BASE / 'observation/INPUTS.json'
OUT = BASE / 'readback-v1'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def read(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    raw = path.read_bytes()
    assert stamp(before) == stamp(path.lstat()) and len(raw) == before.st_size
    return raw, before


def object_pairs(rows):
    value = {}
    for key, item in rows:
        assert key not in value
        value[key] = item
    return value


def parse(raw):
    return json.loads(raw, object_pairs_hook=object_pairs)


def verify_snapshot(snapshot, base):
    assert not snapshot['errors']
    for name, expected in snapshot['files'].items():
        path = Path(name) if base is None else base / name
        raw, observed = read(path)
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256', 'git_blob')}
        assert stat.S_IMODE(observed.st_mode) == expected['mode']
        assert stamp(observed) == expected['physical']
        for parent, parent_stamp in expected['parents'].items():
            s = Path(parent).lstat()
            assert [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid] == parent_stamp
    return len(snapshot['files'])


def independent_numeric_result(core, seed):
    """Inspect every specialized witness operation and derive its affine sum."""
    functions = core['functions']
    assert [f['name'] for f in functions] == ['f' + str(i) for i in range(65)]
    additions = {}
    for index, f in enumerate(functions[1:], 1):
        assert f['params'] == [{'name': 'v0', 'type': 'u64'}] and f['returns'] == ['u64']
        assert len(f['blocks']) == 1 and f['entry'] == 'b0'
        block = f['blocks'][0]
        assert block['params'] == f['params'] and block['id'] == 'b0'
        operations = block['ops']
        assert len(operations) == 128
        assert operations[0] == {'op': 'const', 'args': [], 'attrs': {'value': index},
                                  'out': [{'name': 'v1', 'type': 'u64'}]}
        previous = 'v0'
        for number, op in enumerate(operations[1:], 2):
            assert op == {'op': 'int.add.wrap', 'args': [previous, 'v1'], 'attrs': {},
                          'out': [{'name': 'v' + str(number), 'type': 'u64'}]}
            previous = 'v' + str(number)
        assert block['term'] == {'op': 'ret', 'values': [previous]}
        additions[f['name']] = index * 127
    f = functions[0]
    assert f['params'] == [{'name': 'v0', 'type': 'readbuf'}, {'name': 'v1', 'type': 'mutbuf'}, {'name': 'v2', 'type': 'mutbuf'}]
    assert f['returns'] == ['u32'] and len(f['blocks']) == 1
    b = f['blocks'][0]
    assert b['params'] == f['params'] and b['id'] == f['entry'] == 'b0'
    ops = b['ops']
    assert len(ops) == 70
    assert ops[:3] == [
        {'op': 'const', 'args': [], 'attrs': {'value': 0}, 'out': [{'name': 'v3', 'type': 'u64'}]},
        {'op': 'int.cast', 'args': ['v3'], 'attrs': {'mode': 'wrap'}, 'out': [{'name': 'v4', 'type': 'usize'}]},
        {'op': 'buffer.load.u64.le', 'args': ['v0', 'v4'], 'attrs': {}, 'out': [{'name': 'v5', 'type': 'u64'}]}]
    actual = int.from_bytes(seed, 'little')
    previous = 'v5'
    for index, op in enumerate(ops[3:67], 1):
        name = 'f' + str(index)
        assert op == {'op': 'call', 'args': [previous], 'attrs': {'function': name},
                      'out': [{'name': 'v' + str(index + 5), 'type': 'u64'}]}
        actual = (actual + additions[name]) % (1 << 64)
        previous = 'v' + str(index + 5)
    assert ops[67:] == [
        {'op': 'buffer.store.u64.le', 'args': ['v1', 'v4', previous], 'attrs': {}, 'out': []},
        {'op': 'const', 'args': [], 'attrs': {'value': 8}, 'out': [{'name': 'v70', 'type': 'u64'}]},
        {'op': 'int.cast', 'args': ['v70'], 'attrs': {'mode': 'wrap'}, 'out': [{'name': 'v71', 'type': 'u32'}]}]
    assert b['term'] == {'op': 'ret', 'values': ['v71']}
    assert 70 + 64 * 128 == 8262 and sum(additions.values()) == 264160
    assert actual == (int.from_bytes(seed, 'little') + 127 * sum(range(1, 65))) % (1 << 64)
    return actual.to_bytes(8, 'little')


def main():
    OUT.mkdir(mode=0o700)
    started = time.monotonic_ns()
    review = {'schema': 'hepta.audit.capacity-slot-independent-readback.v1', 'status': 'FAIL',
              'native_calls_run': 0, 'project_imports': 0, 'original_call_repeated': False}
    members, originals = {}, {}
    try:
        for path in sorted(ROOT.rglob('*')):
            if path.is_dir():
                assert not path.is_symlink()
                continue
            raw, s = read(path)
            name = path.relative_to(ROOT).as_posix()
            members[name] = {**pin(raw), 'mode': stat.S_IMODE(s.st_mode)}
            originals[name] = raw
        expected = {'FROZEN_FINAL.json', 'FROZEN_INITIAL.json', 'SOURCE_FINAL.json', 'SOURCE_INITIAL.json',
                    'ORIGINAL_INPUT_DATA.json', 'OUTPUT_MANIFEST.json', 'RESULT.json'}
        common = {'CHILD_RESULT.json', 'FROZEN_AFTER.json', 'FROZEN_BEFORE.json', 'INPUTS_AFTER.json',
                  'INPUTS_BEFORE.json', 'OUTPUTS.json', 'PROCESS.json', 'SOURCE_AFTER.json',
                  'SOURCE_BEFORE.json', 'SPEC.json', 'stdout', 'stderr'}
        for index, phase in enumerate(('prepare', 'compile', 'inspect')):
            expected.update(str(index).zfill(2) + '-' + phase + '/' + name for name in common)
        expected.add('00-prepare/compiler.manifest.json')
        expected.update('01-compile/' + name for name in ['OBSERVATION.json', 'compiled.bin', 'output.bin',
                        'result.bin', 'slots.after.bin', 'slots.before.bin', 'source.after.bin', 'source.before.bin', 'workspace.bin'])
        assert set(members) == expected and len(members) == 53
        result = parse(originals['RESULT.json'])
        assert result['status'] == 'FINITE_GENERIC_CAPACITY_SEMANTICS_OBSERVED' and result['success'] is True
        assert result['completed_native_component_calls'] == 1 and result['target_executed'] is True
        assert result['emitted_output_executed'] is result['installed_entry_executed'] is result['whole_compiler_qualified'] is False
        assert result['performance_claimed'] is False and not result['finally_errors'] and not result['complete_output_read_errors']
        config_raw, _ = read(CONFIG)
        config = parse(config_raw)
        assert pin(config_raw) == result['inputs_pin']
        before = parse(originals['SOURCE_INITIAL.json'])
        frozen = parse(originals['FROZEN_INITIAL.json'])
        assert before == parse(originals['SOURCE_FINAL.json']) and frozen == parse(originals['FROZEN_FINAL.json'])
        source_count = verify_snapshot(before, Path(config['source_root']))
        frozen_count = verify_snapshot(frozen, None)
        assert source_count == 167
        for index, phase in enumerate(('prepare', 'compile', 'inspect')):
            prefix = str(index).zfill(2) + '-' + phase + '/'
            process = parse(originals[prefix + 'PROCESS.json'])
            child = parse(originals[prefix + 'CHILD_RESULT.json'])
            assert process == result['phases'][index]
            assert process['phase'] == phase and process['returncode'] == 0 and process['success'] is True
            assert process['budget_seconds'] == (30 if phase == 'compile' else 60)
            assert process['term_seconds'] == process['kill_seconds'] == 3
            assert process['timed_out'] is False and process['root_reaped'] is True
            assert process['group_present_after_wait'] is False and process['group_absent_after_cleanup'] is True
            assert process['echild_after_reap'] is True and not process['finally_errors'] and not process['output_read_errors']
            assert child['success'] is True and child['native_component_calls'] == (1 if phase == 'compile' else 0)
            assert not child['finally_errors'] and child['installed_entry_executed'] is child['emitted_output_executed'] is False
            for name in ('SOURCE_BEFORE.json', 'SOURCE_AFTER.json'):
                assert parse(originals[prefix + name]) == before
            for name in ('FROZEN_BEFORE.json', 'FROZEN_AFTER.json'):
                assert parse(originals[prefix + name]) == frozen
            dynamic = parse(originals[prefix + 'INPUTS_BEFORE.json'])
            assert dynamic == parse(originals[prefix + 'INPUTS_AFTER.json'])
            verify_snapshot(dynamic, None)
            for name in ('stdout', 'stderr', 'SPEC.json', 'CHILD_RESULT.json'):
                assert pin(originals[prefix + name]) == {key: process[name][key] for key in ('bytes', 'sha256', 'git_blob')}
        seed = read(Path(config['actual_input']['path']))[0]
        assert seed == (((1 << 64) - 1) - 100).to_bytes(8, 'little')
        core = parse(read(Path(config['source_root']) / config['witness_core']['path'])[0])
        reference = independent_numeric_result(core, seed)
        assert reference == (264059).to_bytes(8, 'little') == read(Path(config['reference_path']))[0]
        assert pin(seed) == {key: config['actual_input'][key] for key in ('bytes', 'sha256', 'git_blob')}
        assert originals['01-compile/source.before.bin'] == seed == originals['01-compile/source.after.bin']
        assert originals['01-compile/compiled.bin'] == reference
        assert originals['01-compile/output.bin'] == reference + b'\xa5' * ((1 << 20) - 8)
        assert originals['01-compile/workspace.bin'] == bytes(1 << 20)
        assert originals['01-compile/result.bin'] == struct.pack('<Q', 8) + b'\xa5' * 8
        slots_raw = originals['01-compile/slots.before.bin']
        assert slots_raw == originals['01-compile/slots.after.bin'] and len(slots_raw) == 48
        slots = struct.unpack('<6Q', slots_raw)
        assert slots[1::2] == (8, 1 << 20, 1 << 20)
        ranges = [(slots[i], slots[i] + slots[i + 1]) for i in (0, 2, 4)]
        assert all(0 < a < b < 1 << 64 for a, b in ranges)
        assert all(max(a[0], b[0]) >= min(a[1], b[1]) for i, a in enumerate(ranges) for b in ranges[i + 1:])
        observation = parse(originals['01-compile/OBSERVATION.json'])
        assert observation['abi_status'] == 0 and observation['core_status'] == 8
        review.update(status='COMPLETE_ORIGINAL_CAPACITY_CALL_READBACK_PASS', original_result=pin(originals['RESULT.json']),
                      original_native_calls=1, original_phases=3, source_files=source_count, frozen_files=frozen_count,
                      members=len(members), expanded_bytes=sum(row['bytes'] for row in members.values()),
                      all_source_and_frozen_physical_maps_equal=True, independently_checked_source_operations=8262,
                      independently_checked_helper_calls=64, numeric_output_u64='264059', actual_input=pin(seed),
                      actual_output=pin(reference), full_workspace=pin(originals['01-compile/workspace.bin']),
                      whole_output_tail_and_slots_checked=True, original_elapsed_ns=result['wall_ns'],
                      whole_compiler_refinement_proved=False, whole_release_qualified=False)
    except BaseException as error:
        review['error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        review['elapsed_ns'] = time.monotonic_ns() - started
        (OUT / 'MANIFEST.json').write_text(json.dumps(members, sort_keys=True, indent=2) + '\n')
        (OUT / 'READBACK.json').write_text(json.dumps(review, sort_keys=True, indent=2) + '\n')
        print(json.dumps(review, sort_keys=True))
    return 0 if review['status'] == 'COMPLETE_ORIGINAL_CAPACITY_CALL_READBACK_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
