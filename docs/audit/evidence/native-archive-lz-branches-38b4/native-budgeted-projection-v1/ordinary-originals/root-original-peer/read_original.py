"""Independent standard-library readback of the two original projector calls."""
from pathlib import Path
import hashlib
import json
import os
import stat
import struct
import time
import traceback

D = Path('/tmp/hia-native-budgeted-projection-001')
H = D / 'ordinary-v1'
A = H / 'attempt001'
OUT = Path('/tmp/hia-root-active-38b4/projector-ordinary-peer-v1/results')
FIELDS = ('bytes', 'sha256', 'git_blob')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def stamp(v):
    return [v.st_dev, v.st_ino, v.st_mode, v.st_nlink, v.st_uid, v.st_gid,
            v.st_size, v.st_mtime_ns, v.st_ctime_ns]


def capture(path, tool=False):
    path = Path(path)
    assert path.is_absolute()
    parents = {}
    for parent in path.parents:
        v = parent.lstat()
        assert stat.S_ISDIR(v.st_mode)
        parents[str(parent)] = [v.st_dev, v.st_ino, v.st_mode, v.st_uid, v.st_gid]
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and not before.st_mode & 0o022
    assert 0 <= before.st_size <= 64 << 20
    if tool:
        declaration = json.loads((H / 'HOST_INTERPRETER.json').read_bytes())
        assert str(path) == declaration['path']
        assert stamp(before) == declaration['physical']
    else:
        assert before.st_uid in (0, os.getuid())
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        assert stamp(os.fstat(fd)) == stamp(before)
        parts, size = [], 0
        while size <= before.st_size:
            part = os.read(fd, min(1 << 16, before.st_size + 1 - size))
            if not part:
                break
            parts.append(part)
            size += len(part)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    raw = b''.join(parts)
    assert len(raw) == before.st_size and stamp(after) == stamp(before) == stamp(path.lstat())
    for parent, expected in parents.items():
        v = Path(parent).lstat()
        assert [v.st_dev, v.st_ino, v.st_mode, v.st_uid, v.st_gid] == expected
    observed = {**pin(raw), 'mode': stat.S_IMODE(before.st_mode), 'physical': stamp(before), 'parents': parents}
    if tool:
        assert pin(raw) == declaration['pin']
        observed.update(observation_kind='fixed-configured-host-interpreter',
                        project_input_ownership_exception=False, executed_python_code_attested=False)
    return raw, observed


def read_json(path):
    raw, observed = capture(path)
    return json.loads(raw), raw, observed


def snapshot(root):
    result = {}
    for path in sorted(root.rglob('*')):
        v = path.lstat()
        assert stat.S_ISDIR(v.st_mode) or stat.S_ISREG(v.st_mode)
        if stat.S_ISREG(v.st_mode):
            _, result[str(path.relative_to(root))] = capture(path)
    return result


def equal_pin(raw, expected):
    assert pin(raw) == {key: expected[key] for key in FIELDS}


def check_recorded_snapshot(before, after, root=None):
    assert before == after and not before['errors']
    current = {}
    for name, expected in before['files'].items():
        path = root / name if root is not None else Path(name)
        _, actual = capture(path, expected.get('observation_kind') == 'fixed-configured-host-interpreter')
        assert actual == expected, str(path)
        current[name] = actual
    if root is not None:
        actual_names = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}
        assert actual_names == set(before['files'])
        for name, expected in before['directories'].items():
            assert stamp((root if name == '.' else root / name).lstat()) == expected
    return current


def check_wire(packet, expected_modules):
    assert len(packet) >= 32 and len(packet) <= 8 << 20
    magic, version, count, public = struct.unpack_from('<8sQQQ', packet)
    assert magic == b'HIANBP01' and version == 1 and count == 2 and public == 0
    offset, actual = 32, []
    for wanted in expected_modules:
        assert offset + 8 <= len(packet)
        size = struct.unpack_from('<Q', packet, offset)[0]
        offset += 8
        assert 0 < size <= 8 << 20 and offset + size <= len(packet)
        value = packet[offset:offset + size]
        assert value == wanted
        actual.append(pin(value))
        offset += size
    assert offset == len(packet)
    return actual


def main():
    OUT.mkdir(mode=0o700)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.native-budgeted-projector.ordinary-original-readback.v1',
        'passed': False, 'new_native_calls': 0, 'product_calls_repeated': 0, 'project_imports': 0,
        'hosted_whole_core_admission': True, 'normal_component_production': False,
        'whole_cold_qualified': False, 'whole_hia_closure_claimed': False}
    inventories = {}
    try:
        config, _, _ = read_json(H / 'INPUTS.json')
        originals = snapshot(A)
        outer, outer_raw, _ = read_json(A / 'RESULT.json')
        phase, phase_raw, _ = read_json(A / 'phase/RESULT.json')
        owner, owner_raw, _ = read_json(A / 'owner.json')
        assert outer['status'] == phase['status'] == 'NATIVE_BUDGETED_PROJECTOR_TWO_INPUTS_PASS'
        assert outer['observed_completed_projector_calls'] == phase['completed_native_component_calls'] == 2
        assert outer['phase_result'] == pin(phase_raw)
        assert outer['complete_input_bytes_and_physical_identity_unchanged']
        assert phase['complete_input_bytes_and_physical_identity_unchanged'] and not phase['finally_errors']
        returned = dict(outer['owner'])
        assert returned.pop('receipt_sha256') == hashlib.sha256(owner_raw).hexdigest()
        assert returned.pop('supervisor_returncode') == 0 and returned == owner
        assert owner['status'] == 'OWNED_PROCESS_COMPLETED' and owner['returncode'] == 0
        assert owner['timed_out'] is False and owner['exit_observed_before_deadline']
        assert owner['qualification_seconds'] == 180 and owner['cleanup_seconds'] == 3
        assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
        assert not owner['cleanup']['errors'] and not owner['cleanup']['remaining_direct_children']
        outer_before = read_json(A / 'INPUTS_BEFORE.json')[0]
        outer_after = read_json(A / 'INPUTS_AFTER.json')[0]
        assert outer_before == outer['inputs_before'] and outer_after == outer['inputs_after']
        inventories['outer_inputs'] = check_recorded_snapshot(outer_before, outer_after)
        source_before = read_json(A / 'phase/SOURCE_BEFORE.json')[0]
        source_after = read_json(A / 'phase/SOURCE_AFTER.json')[0]
        inventories['source'] = check_recorded_snapshot(source_before, source_after, Path(config['source_root']))
        assert len(inventories['source']) == 188
        frozen_before = read_json(A / 'phase/FROZEN_BEFORE.json')[0]
        frozen_after = read_json(A / 'phase/FROZEN_AFTER.json')[0]
        inventories['frozen'] = check_recorded_snapshot(frozen_before, frozen_after)
        assert len(phase['cases']) == 2 and config['case_order'] == ['inline8724', 'capacity8262']
        cases = []
        for index, name in enumerate(config['case_order']):
            case = config['cases'][name]
            folder = A / 'phase' / name
            process, process_raw, _ = read_json(folder / 'PROCESS.json')
            child, child_raw, child_observed = read_json(folder / 'CHILD_RESULT.json')
            captured, captured_raw, _ = read_json(folder / 'CAPTURE.json')
            spec, spec_raw, _ = read_json(folder / 'SPEC.json')
            assert process == phase['cases'][index]
            assert process['success'] and process['returncode'] == 0 and not process['timed_out']
            assert process['budget_seconds'] == 30 and process['term_seconds'] == process['kill_seconds'] == 3
            assert process['root_reaped'] and process['group_absent_after_cleanup'] and process['echild_after_reap']
            assert process['group_present_after_wait'] is False and not process['finally_errors']
            assert not process['output_read_errors'] and process['child_success']
            assert process['completed_native_component_calls'] == 1
            assert process['CHILD_RESULT.json'] == child_observed
            assert child['phase'] == 'compile' and child['case_name'] == name and child['success']
            assert child['target_executed'] and child['native_component_calls'] == 1 and child['projector_api_call_attempted']
            assert not child['emitted_output_executed'] and not child['installed_entry_executed']
            assert not child['whole_cold_qualified'] and not child['normal_component_production']
            assert not child['finally_errors'] and child['no_ambient_selection_before'] and child['no_ambient_selection_after']
            assert spec['input'] == case['input'] and spec['payload'] == config['build']['flat']
            assert spec['reference'] == case['expected_packet']
            for filename in ['stdout', 'stderr', 'SPEC.json']:
                raw, actual = capture(folder / filename)
                assert actual == process[filename]
                if filename == 'stderr':
                    assert raw == b''
            assert captured['all_returned_buffer_bytes_retained']
            assert captured['initial_output_fill'] == 165 and captured['initial_workspace_fill'] == 0
            assert captured['output_tail_is_decoder_scratch'] and not captured['output_tail_unchanged_asserted']
            for filename, expected in child['observation_files'].items():
                _, actual = capture(folder / filename)
                assert actual == expected
            input_raw, _ = capture(Path(case['input']['path']))
            equal_pin(input_raw, case['input'])
            for filename in ['source.before.bin', 'source.after.bin']:
                actual, _ = capture(folder / filename)
                assert actual == input_raw
                assert captured[filename.split('.')[0] + '_' + filename.split('.')[1]] == pin(actual)
            output, _ = capture(folder / 'output.after.bin')
            assert len(output) == 16 << 20 and pin(output) == captured['output_after']
            packet, packet_observed = capture(folder / 'packet.bin')
            expected_packet, _ = capture(Path(case['expected_packet']['path']))
            equal_pin(expected_packet, case['expected_packet'])
            assert packet == expected_packet and packet_observed == child['packet_file']
            assert captured['status'] == len(packet) and output[:len(packet)] == packet
            modules = []
            for i, expected in enumerate(case['modules']):
                actual, observed = capture(folder / ('module%02d.json' % i))
                wanted, _ = capture(Path(expected['path']))
                equal_pin(wanted, expected)
                assert actual == wanted and observed == child['request_files'][i]
                modules.append(actual)
            request_pins = check_wire(packet, modules)
            assert child['module_count'] == 2 and child['public_module_index'] == 0
            assert child['output_profiles'] == ['elf', 'flat']
            total = 75874440
            sha = hashlib.sha256()
            git = hashlib.sha1(b'blob ' + str(total).encode() + b'\0')
            offset = 0
            assert len(captured['workspace_parts']) == 3
            for i, expected in enumerate(captured['workspace_parts']):
                assert expected['name'] == 'workspace.after.part%02d.bin' % i and expected['offset'] == offset
                raw, _ = capture(folder / expected['name'])
                assert len(raw) == [33554432, 33554432, 8765576][i]
                equal_pin(raw, expected)
                if i == 0:
                    assert struct.unpack_from('<Q', raw, 48)[0] == 0
                    assert struct.unpack_from('<Q', raw, 56)[0] == len(packet)
                sha.update(raw)
                git.update(raw)
                offset += len(raw)
            workspace_pin = {'bytes': offset, 'sha256': sha.hexdigest(), 'git_blob': git.hexdigest()}
            assert offset == total and workspace_pin == captured['workspace']
            for label, row in child['retained_inputs'].items():
                _, actual = capture(Path(row['path']))
                assert row['unchanged'] and actual == row['before'] == row['after'], label
            for before_name, after_name, expected in (
                    ('INPUTS_BEFORE.json', 'INPUTS_AFTER.json', None),
                    ('FROZEN_BEFORE.json', 'FROZEN_AFTER.json', frozen_before),
                    ('SOURCE_BEFORE.json', 'SOURCE_AFTER.json', source_before)):
                before = read_json(folder / before_name)[0]
                after = read_json(folder / after_name)[0]
                assert before == after and not before['errors']
                if expected is not None:
                    assert before == expected
            cases.append({'name': name, 'process': pin(process_raw), 'child_result': pin(child_raw),
                'capture': pin(captured_raw), 'input': pin(input_raw), 'packet': pin(packet),
                'requests': request_pins, 'workspace': workspace_pin, 'output': pin(output),
                'process_elapsed_ns': process['elapsed_ns'], 'child_elapsed_ns': child['elapsed_ns'],
                'all_full_buffers_and_module_requests_read': True, 'native_calls_observed': 1})
        for label, row in phase['retained_inputs'].items():
            _, actual = capture(Path(row['path']))
            assert row['unchanged'] and actual == row['before'] == row['after'], label
        assert snapshot(A) == originals
        inventories['actual_originals'] = originals
        result.update(passed=True, original_member_count=len(originals),
            original_expanded_bytes=sum(row['bytes'] for row in originals.values()),
            source_files=len(inventories['source']), frozen_files=len(inventories['frozen']),
            outer_input_files=len(inventories['outer_inputs']), actual_native_calls=2,
            original_owner180_cleanup3_complete_ECHILD=True, all_child30_term3_kill3=True,
            complete_current_source_and_frozen_physical_identity_equal=True,
            original_outer_wall_ns=outer['wall_ns'], original_phase_wall_ns=phase['wall_ns'],
            source_commit=config['source_commit'], producer_source_commit=config['producer_source_commit'],
            outer_result=pin(outer_raw), phase_result=pin(phase_raw), cases=cases)
    except BaseException as error:
        result['error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        result['elapsed_ns'] = time.monotonic_ns() - started
        for name, value in [('READBACK.json', result), ('FILES.json', inventories)]:
            raw = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
            with (OUT / name).open('xb') as stream:
                stream.write(raw)
            assert (OUT / name).read_bytes() == raw
        print(json.dumps(result, sort_keys=True))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
