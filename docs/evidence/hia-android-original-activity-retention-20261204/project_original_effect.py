#!/usr/bin/env python3
"""Project two complete private original reports without publishing device identifiers.

This reader performs no ADB, native, model, or network operation. The projection
preserves the original UNKNOWN and separately observed effect. It does not mint
a successful device/LAN qualification or renew the original work interval.
"""
import argparse
import hashlib
import json
from pathlib import Path


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def raw_file(path, expected=None):
    before = path.stat()
    raw = path.read_bytes()
    after = path.stat()
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
              'st_size', 'st_mtime_ns', 'st_ctime_ns')
    assert all(getattr(before, k) == getattr(after, k) for k in fields)
    if expected is not None:
        assert pin(raw) == expected
    return raw


def owner(path, expected_code):
    names = ('request.json', 'owner-intent.json', 'child.json', 'started.json',
             'exit.json', 'exit.witness.json', 'launch.json', 'stdout.log', 'stderr.log')
    assert sorted(p.name for p in path.iterdir()) == sorted(names)
    rows = {n: raw_file(path / n) for n in names}
    doc = {n: json.loads(b) for n, b in rows.items() if n.endswith('.json')}
    req, start, end, witness = (doc[n] for n in
                              ('request.json', 'started.json', 'exit.json', 'exit.witness.json'))
    assert start == doc['owner-intent.json']
    for k in ('job_id', 'launch_nonce'):
        assert req[k] == start[k] == end[k] == witness[k]
    assert type(end['exit_code']) is int and end['exit_code'] == expected_code
    assert end['timed_out'] is False and end['cancelled'] is False
    assert end['output_complete'] is True and end['output_durable'] is True
    assert witness['exit_sha256'] == pin(rows['exit.json'])['sha256']
    for stream in ('stdout', 'stderr'):
        assert end['log_errors'][stream] is None
        assert end['log_truncated'][stream] is False
        assert end['log_synced'][stream] is True
        size = len(rows[stream + '.log'])
        assert end['log_bytes'][stream] == {'seen': size, 'stored': size}
    return {'job_id': req['job_id'], 'exit_code': end['exit_code'],
            'cancelled': False, 'timed_out': False, 'output_complete': True,
            'output_durable': True, 'original_files': {n: pin(b) for n, b in rows.items()}}, rows


def interval(d):
    names = ('entry_ns', 'ended_ns', 'original_deadline_ns', 'original_work_ns', 'cleanup_ns')
    assert all(type(d[k]) is int and d[k] >= 0 for k in names)
    assert d['original_deadline_ns'] == d['entry_ns'] + d['original_work_ns']
    assert d['entry_ns'] <= d['ended_ns'] <= d['original_deadline_ns']
    return {**{k: d[k] for k in names}, 'elapsed_ns': d['ended_ns'] - d['entry_ns']}


def commands(d, labels, expected_codes):
    assert len(d['commands']) == len(labels) == len(expected_codes)
    rows = []
    for i, (v, label, code) in enumerate(zip(d['commands'], labels, expected_codes)):
        assert type(v['returncode']) is int and v['returncode'] == code
        assert v['terminal_echild'] is True and v['process_group_empty'] is True
        assert v['timed_out'] is False and v['error'] is None
        assert v['client_fork_limit'] == 0 and v['cleanup_seconds'] == 3
        assert all(type(v[k]) is int for k in ('started_ns', 'ended_ns', 'deadline_ns', 'elapsed_ns'))
        assert d['entry_ns'] <= v['started_ns'] <= v['ended_ns'] <= v['deadline_ns'] <= d['original_deadline_ns']
        assert v['elapsed_ns'] == v['ended_ns'] - v['started_ns']
        rows.append({'sequence': i, 'label': label,
            **{k: v[k] for k in ('started_ns', 'ended_ns', 'deadline_ns', 'elapsed_ns',
                'returncode', 'terminal_echild', 'process_group_empty', 'timed_out',
                'mutation', 'client_fork_limit', 'cleanup_seconds', 'max_seconds')},
            'stdout': {k: v['stdout'][k] for k in ('bytes', 'sha256')},
            'stderr': {k: v['stderr'][k] for k in ('bytes', 'sha256')}})
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument('private_originals', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    old_raw = raw_file(a.private_originals / 'activity-unknown-RESULT.json', {
        'bytes': 420123, 'sha256': 'b0483f554291cba7f0461013a93515094e34682ab5a3d6dc34d8be8d50e460f4'})
    effect_raw = raw_file(a.private_originals / 'activity-effect-RESULT.json', {
        'bytes': 11996, 'sha256': '54d2dfa9bd1a8c52e265b0b770a2110e113cf945b2d3fa819acfd53a2dd9419b'})
    old, effect = json.loads(old_raw), json.loads(effect_raw)
    old_owner, _ = owner(a.private_originals / 'activity-unknown-owner', 1)
    effect_owner, _ = owner(a.private_originals / 'activity-effect-owner', 0)
    assert old['status'] == 'UNKNOWN'
    assert old['error'] == 'UnknownOutcome: original mutating ADB result unconfirmed: activity-status'
    assert old['lan_exchanges'] == [] and set(old['checks']) == {'finite'}
    assert all(x is False for x in old['claims'].values())
    assert old['original_work_ns'] == 600000000000 and old['cleanup_ns'] == 3000000000
    assert effect['status'] == 'PASS_READ_ONLY_EFFECT_CAPTURE'
    assert effect['original_work_ns'] == 12000000000 and effect['cleanup_ns'] == 3000000000
    assert effect['original_unknown_job'] == old_owner['job_id']
    assert {k: effect['original_unknown_report'][k] for k in ('bytes', 'sha256')} == pin(old_raw)
    assert effect['prior_original_deadline_ns'] == old['original_deadline_ns']
    assert effect['source_before'] == old['source']
    assert effect['adb_server'] == old['adb_server'] and effect['adb_binary'] == old['adb_binary']
    assert effect['claims'] == old['claims'] and effect['lan_exchanges'] == []
    assert all(type(effect[k]) is int and effect[k] == 0 for k in ('mutation_calls', 'finite_calls', 'lan_calls'))
    old_labels = ('existing-devices', 'property-ro-product-cpu-abi', 'property-ro-product-model',
        'property-ro-product-device', 'property-ro-build-version-sdk', 'property-ro-kernel-qemu',
        'selinux', 'installed-package-path', 'read-installed-apk', 'read-installed-elf', 'activity-status')
    effect_labels = ('existing-client-version', 'original-package-pid', 'original-effect-latest.json',
        'original-effect-state.json', 'original-effect-lan-session.json', 'original-effect-lan-session-private.json')
    old_commands = commands(old, old_labels, [0] * 10 + [-6])
    effect_commands = commands(effect, effect_labels, [0] * 6)
    observed = []
    for i, label in enumerate(effect_labels):
        b = raw_file(a.private_originals / 'effect-outputs' / (f'{i:03}-' + label + '.stdout'),
                     effect_commands[i]['stdout'])
        observed.append(b)
    latest, state = json.loads(observed[2]), json.loads(observed[3])
    assert latest == {'operation': 'status', 'status': 'READY',
        'bundle_sha256': 'aa6678811737a97b7681e4ad8c1bd76a816e43391d16e2b0bed5a0adbd1289cc',
        'version': 9, 'generation': 0, 'completed_requests': 0}
    assert state['version'] == 9 and state['generation'] == 0 and state['requests'] == {}
    assert observed[4] == b'cat: files/lan-session.json: No such file or directory\n'
    assert observed[5] == b'cat: files/lan-session-private.json: No such file or directory\n'
    report = {'schema': 'hepta.android.original-startup-unknown-effect-public-projection.v1',
        'scope': 'complete original report and owner readback; later READY effect is not a reclassification of UNKNOWN',
        'source_parent': '18ac13a2d6f7e2a5238de2694dfa118c4446f7c5',
        'unknown': {'status': old['status'], 'error': old['error'], 'report': pin(old_raw),
            'owner': old_owner, 'interval': interval(old), 'commands': old_commands,
            'lan_exchanges': 0, 'original_claims': old['claims'],
            'retained_installation': old['retained_installation']['original_result'],
            'retained_finite': old['retained_finite']['original_result']},
        'effect': {'status': effect['status'], 'report': pin(effect_raw), 'owner': effect_owner,
            'interval': interval(effect), 'commands': effect_commands,
            'observed_ready': latest, 'completed_requests': 0, 'both_lan_session_files_absent': True,
            'activity_mutations': 0, 'finite_calls': 0, 'lan_calls': 0},
        'cost_rule': 'Keep each original interval and failure. Any subsequent never-started LAN work uses a distinct charged owner; no deadline/session is renewed.',
        'claims': {'old_unknown_preserved': True, 'installation_reissued': False,
                   'finite_reexecuted': False, 'initial_activity_reissued': False,
                   'new_lan_execution': False, 'app_restart_qualified': False,
                   'device_os_reboot_qualified': False, 'whole_runtime_pair': False},
        'private_fields_published': False,
        'projection_operations': {'device_calls': 0, 'native_calls': 0, 'model_calls': 0}}
    raw = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('xb') as f:
        f.write(raw)
    print(json.dumps({'output': str(a.output), **pin(raw)}, sort_keys=True))


if __name__ == '__main__':
    main()
