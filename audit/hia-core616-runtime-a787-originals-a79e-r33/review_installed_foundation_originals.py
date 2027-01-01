from pathlib import Path, PurePosixPath
import hashlib
import json
import stat
import zipfile

ROOT = Path('/tmp/hia-root-current-blockers-a79e-r33')
ORIGINALS = Path('/tmp/hia-ai395-carrier7a315-normal-source-a79e-r1')


def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def checked_archive(seal_name, relative_zip):
    seal = json.loads((ROOT / seal_name).read_bytes())
    path = ORIGINALS / relative_zip
    raw = path.read_bytes()
    a = seal['archive']
    assert len(raw) == a['bytes'] and pin(raw)['sha256'] == a['sha256']
    z = zipfile.ZipFile(path)
    assert z.testzip() is None
    members = a['members']
    expected = {m['path']: m for m in members}
    assert len(expected) == len(members) == len(z.infolist()) == a['members_count']
    assert set(expected) == set(z.namelist())
    total = 0
    for info in z.infolist():
        assert not PurePosixPath(info.filename).is_absolute()
        assert '..' not in PurePosixPath(info.filename).parts
        m = expected[info.filename]
        data = z.read(info)
        got = pin(data)
        assert all(got[k] == m[k] for k in ['bytes', 'sha256', 'git_blob'])
        mode = info.external_attr >> 16
        assert stat.S_ISREG(mode) and stat.S_IMODE(mode) == m['zip_mode']
        assert stat.S_IMODE(m['native9']['st_mode']) == m['source_mode']
        assert m['native9']['st_size'] == len(data)
        total += len(data)
    assert total == a['uncompressed_bytes']
    return seal, z, {**pin(raw), 'members': len(members), 'uncompressed_bytes': total}


failure, z, failure_archive = checked_archive('installed-foundation-failure-seal.json', 'failure-handoff-r1/ORIGINALS.zip')
admission, az, admission_archive = checked_archive('carrier-7a315-admission-and-foundation-launch.json', 'handoff/ORIGINALS.zip')
pair = {'Carrier': '7a315b9f953510d6b87e9f45f6f0bec41431d95e',
        'Core': 'b9319740f37d115735655490a5f3a89a5132cd19',
        'Runtime': 'db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f'}
assert failure['pair'] == pair
for name, expected in failure['reports'].items():
    got = pin(z.read(name))
    assert got['bytes'] == expected['bytes'] and got['sha256'] == expected['sha256']

load = lambda name: json.loads(z.read(name))
terminal = load('FOUNDATION_TERMINAL_REPORT.json')
assert terminal['status'] == 'FAIL' and terminal['closure'] == []
c = terminal['command']
assert c['returncode'] == 1 and c['timed_out'] is False
assert c['ECHILD'] is True and c['original_group_absent'] is True and c['cleanup_errors'] == []
assert terminal['seconds'] == 13920 and terminal['cleanup_seconds'] == 3
assert terminal['original_owners_changed'] is False and terminal['previous_outcomes_inherited'] is False
cold = load('COLD_REPORT.json')
assert cold['status'] == 'COLD_SELFHOST_REPLAY_PASS' and cold['returncode'] == 0
assert len(cold['checks']) == 11 and all(v is True for v in cold['checks'].values())
assert cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3
assert len(cold['generation_sha256']) == len(cold['modified_generation_sha256']) == 3
owner = cold['process_owner']
assert owner['timed_out'] is False and owner['returncode'] == owner['supervisor_returncode'] == 0
assert owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True
assert owner['cleanup']['remaining_direct_children'] == owner['cleanup']['errors'] == []
common = load('COMMON_REPORT.json')
assert common['status'] == 'FAIL' and common['producer_executions'] == 0 and common['closure'] == []
assert common['error'] == "ValueError('bounded private regular file required')"
assert common['qualification_inherited'] is False
captured = load('CAPTURED_INPUTS.json')
assert sorted(captured['common']) == sorted(failure['cause']['actual_common_captured_paths'])
assert '/usr/bin/git' not in captured['common']
inventory = load('original-system-tool-inventory/REPORT.json')
assert inventory['before'] == inventory['after'] and len(inventory['before']) == 23
git = inventory['before']['/usr/bin/git']
assert git['native9']['st_nlink'] == 2 and git['native9']['st_uid'] == 0
assert git['bytes'] == 4551864 and git['sha256'] == failure['cause']['first_unrecorded_tool']['sha256']
assert inventory['project_executions'] == inventory['system_mutations'] == inventory['security_policy_operations'] == 0
source = json.loads(Path('/tmp/hia-root-recovered-a79e-r31/release-selected-originals/qualification__source-before.json').read_bytes())
core_pins = {row['path']: row for row in source['sources']['hepta']['files']}
for row in failure['original_sources']:
    data = z.read('source-review/' + PurePosixPath(row['path']).name)
    got = pin(data)
    assert all(got[k] == row[k] == core_pins[row['path']][k] for k in ['bytes', 'sha256', 'git_blob'])

metadata = []
for name, commands, domains in [('REPORT.json', 28, 58), ('CLONE_REPORT.json', 35, 63)]:
    report = json.loads(az.read(name))
    assert report['status'] == 'PASS_METADATA_ONLY' and report['closure'] == []
    assert len(report['commands']) == commands and len(report['domains']) == domains
    for command in report['commands']:
        assert command['returncode'] == 0 and command['timed_out'] is False
        assert command['ECHILD'] is True and command['original_group_absent'] is True
    metadata.append({'report': name, 'commands': commands, 'domains': domains, 'seconds': report['elapsed_seconds']})
physical = json.loads(az.read('physical-originals/child/REPORT.json'))
assert physical['status'] == 'PASS_BOUNDED_GIT_PHYSICAL_PREPARATION' and physical['closure'] == []
assert physical['object_count'] == 7903 and physical['project_executions'] == physical['cargo_commands'] == 0

review = {
    'schema': 'hia.installed-foundation.originals.root-review.v1', 'status': 'PASS_ORIGINALS_REVIEW',
    'pair': pair, 'archives': {'failure': failure_archive, 'admission': admission_archive},
    'terminal': {'status': 'FAIL', 'returncode': 1, 'timed_out': False,
                 'seconds': (c['finished_ns'] - c['started_ns']) / 1e9,
                 'owner_seconds': 13920, 'cleanup_seconds': 3, 'ECHILD': True, 'closure': []},
    'cold': {'status': cold['status'], 'checks': 11, 'original_generations': 3, 'modified_generations': 3,
             'original_owner_seconds': 180, 'seconds': cold['wall_elapsed_ns'] / 1e9},
    'common': {'status': 'FAIL', 'producer_executions': 0, 'error': common['error'],
               'captured_common_paths': sorted(captured['common']),
               'first_uncaptured_tool_inferred_from_exact_order': '/usr/bin/git',
               'earlier_full_tool_inventory_nlink': 2,
               'qualification_inherited': False},
    'original_source_bindings_checked': len(failure['original_sources']),
    'admission_metadata': metadata, 'physical_object_count': physical['object_count'],
    'remote_large_custody_not_in_these_archives': failure['remote_complete_large_custody_not_in_this_packet'],
    'whole_installed_foundation_qualified': False, 'new_core_pair_qualified': False,
    'review_project_executions': 0, 'review_system_mutations': 0,
}
out = ROOT / 'installed-foundation-originals-root-review.json'
out.write_text(json.dumps(review, indent=2, sort_keys=True) + '\n')
print(json.dumps({'status': review['status'], 'path': str(out), **pin(out.read_bytes()),
                  'original_members_checked': failure_archive['members'] + admission_archive['members'],
                  'foundation_status': 'FAIL', 'cold_status': cold['status'], 'producer_executions': 0}))
