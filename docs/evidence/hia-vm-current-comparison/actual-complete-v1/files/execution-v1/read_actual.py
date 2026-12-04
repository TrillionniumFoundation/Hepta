"""Independent data-only readback of the full original comparison-control archive."""
from pathlib import Path
import base64
import gzip
import hashlib
import json
import stat
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parent
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
PINS = {
    'hepta/hia_program_runtime.py': ('54a54bc2268877202063c9a063c7ede7f116dba7', 'ef5847ef2b2f1dfcd8acb2e859686c7a3b390607'),
    'hepta/hia_program_runtime_dispatch.py': ('462d83999d0366ab12b2d2f24dcdd17d954a1ad5', '85c47991146bc4b2d7a4d582f53684a4e8bf9496'),
    'hepta/hia_reference_runtime_sources.py': ('b661a95fac51977cff85ef5cc2e8610ecf0f776d', 'a976b0d5a242c4fb2957a302ad59d1b7d48fb570'),
    'tests/test_hia_program_runtime_opcode_membership.py': ('941db992978fab97934392c33c4a49d88509f922', '7b6ab94e59bf3eea3402cc023070cae106a12447'),
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def tree(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        assert all(part not in ('', '.', '..') for part in parts)
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node and row['mode'] in ('100644', '100755')
        node[parts[-1]] = (row['mode'], row['git_blob'])
    def encode(node):
        entries = []
        for name, value in node.items():
            mode, sha = ('40000', encode(value)) if type(value) is dict else value
            entries.append((name.encode() + (b'/' if mode == '40000' else b''),
                            mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(raw for _, raw in sorted(entries))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return encode(root)


def main():
    started = time.monotonic_ns()
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else ROOT / 'actual-original.zip'
    raw_zip = path.read_bytes()
    assert len(raw_zip) == 5687620
    assert hashlib.sha256(raw_zip).hexdigest() == '177e4ac8b8ceab38db4d4e35ce0f574a4a5a543ad720b555dd4414c9017b0f45'
    original = {}
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)) == 23
        index_raw = archive.read('INDEX.json')
        assert pin(index_raw)['git_blob'] == 'ea532e5b3924343c19db355e8dc50f61e77dcb1d'
        index = json.loads(index_raw)
        assert len(index['files']) == 25
        for row in index['files']:
            value = archive.read(row['archive_member'])
            assert pin(value) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
            assert row['stamp_before'] == row['stamp_after'] and set(row['stamp_before']) == set(FIELDS)
            assert row['path'] not in original
            original[row['path']] = value
        assert set(names) == {'INDEX.json'} | {row['archive_member'] for row in index['files']}
    def doc(name):
        return json.loads(original[name])
    before = doc('materialization/original-source-manifest.json')
    after = doc('materialization/candidate-source-index.json')
    assert len(before) == len(after) == 8603
    assert tree(before) == '54b331580154dbe37902e4cba9ac246a026d9b46'
    assert tree(after) == '6e8a5dd432ef99321f3c060ee3fe98c6a6ee73b0'
    old, new = ({row['path']: row for row in rows} for rows in (before, after))
    assert old.keys() == new.keys()
    assert {name for name in old if old[name] != new[name]} == set(PINS)
    changes = doc('materialization/changes.json')
    assert len(changes) == 4 and {row['path'] for row in changes} == set(PINS)
    for row in changes:
        name = row['path']
        a = base64.b64decode(row['before_base64'], validate=True)
        b = base64.b64decode(row['after_base64'], validate=True)
        assert pin(a) == row['before'] == {k: old[name][k] for k in ('bytes', 'sha256', 'git_blob')}
        assert pin(b) == row['after'] == {k: new[name][k] for k in ('bytes', 'sha256', 'git_blob')}
        assert (pin(a)['git_blob'], pin(b)['git_blob']) == PINS[name]
    payload = doc('materialization/input.json')
    assert payload['head'] == '1d17ce8134866bf737cbdb595f7779a735153e21'
    assert payload['tree'] == tree(before) and len(payload['overlays']) == 4
    assert {row['path'] for row in payload['overlays']} == set(PINS)
    for row in payload['overlays']:
        assert pin(base64.b64decode(row['content_base64'], validate=True)) == row['after']
        assert row['after'] == {k: new[row['path']][k] for k in ('bytes', 'sha256', 'git_blob')}
    for row in payload['original_sources']:
        assert old[row['path']]['git_blob'] == row['git_blob']
    for row in payload['observer_files']:
        value = original['controls/' + row['name']]
        assert value == base64.b64decode(row['content_base64'], validate=True) and pin(value) == row['pin']
    assert pin(original['controls/test_current_comparison.py'])['git_blob'] == '5f46592f7ca410bba86f6f4191a0237da0110976'
    assert pin(original['controls/run_tests.py'])['git_blob'] == '2db0a979679e32c965a73703e79a32417cc2c8d5'
    assert pin(original['controls/run_owned_controls.py'])['git_blob'] == '2316edc5822ee5563dfba9571cc3942aa432761b'
    assert pin(original['inputs/prepare_source.py'])['git_blob'] == '35f9c07d7b420a7074da8dfbe1ea0ba17fdd1884'
    plan = doc('controls/plan.json')
    prefix = 'actual-source-controls-v1/'
    actual_ids = doc(prefix + 'actual-test-ids.json')
    expected_ids = plan['original_source_test_ids'] + plan['new_current_test_ids']
    assert len(actual_ids) == len(set(actual_ids)) == 60 and sorted(actual_ids) == sorted(expected_ids)
    events = doc(prefix + 'test-events.json')
    assert len(events) == 120
    assert [row['id'] for row in events if row['event'] == 'start'] == actual_ids
    assert [row['id'] for row in events if row['event'] == 'stop'] == actual_ids
    for a, b in zip(events[::2], events[1::2]):
        assert a['event'] == 'start' and b['event'] == 'stop' and a['id'] == b['id']
        assert a['monotonic_ns'] < b['monotonic_ns']
    summary = doc(prefix + 'test-summary.json')
    assert summary == {'tests_run': 60, 'failures': [], 'errors': [], 'skipped': [], 'was_successful': True}
    out, err = original[prefix + 'tests.stdout'], original[prefix + 'tests.stderr']
    assert out == b'' and len(err) == 12500 and err.count(b' ... ok\n') == 60
    assert err.endswith(b'\nRan 60 tests in 4.753s\n\nOK\n')
    request_raw = original[prefix + 'tests.owner.json.request.json']
    request = json.loads(request_raw)
    owner_raw = original[prefix + 'tests.owner.json']
    owner = json.loads(owner_raw)
    assert owner['request_sha256'] == hashlib.sha256(request_raw).hexdigest()
    assert request['deadline_ns'] - request['started_ns'] == 60_000_000_000
    assert request['qualification_seconds'] == owner['qualification_seconds'] == 60
    assert request['cleanup_seconds'] == owner['cleanup_seconds'] == 3
    assert request['implementation_sha256'] == owner['implementation_sha256'] == old['tools/hia_selfhost_process_owner.py']['sha256']
    assert old['tools/hia_selfhost_process_owner.py']['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a'
    assert owner['status'] == 'OWNED_PROCESS_COMPLETED' and owner['returncode'] == 0
    assert owner['exit_observed_before_deadline'] and not owner['timed_out'] and not owner['event_overflow']
    assert owner['subreaper_enabled'] and owner['interrupted_signals'] == []
    cleanup = owner['cleanup']
    assert cleanup['complete'] and cleanup['observed_echild'] and cleanup['leader_reaped']
    assert not cleanup['deadline_exceeded'] and cleanup['errors'] == [] and cleanup['remaining_direct_children'] == []
    assert cleanup['elapsed_ns'] < 3_000_000_000
    children = {(row['pid'], row['start_ticks']) for row in owner['direct_and_adopted_children']}
    reaped = {(row['pid'], row['start_ticks']) for row in owner['events'] if row['kind'] == 'owned_child_reaped'}
    assert children == reaped == {(2181748, 44339977)}
    exit_events = [row for row in owner['events'] if row['kind'] == 'qualification_exit_observed']
    assert len(exit_events) == 1 and exit_events[0]['si_status'] == 0
    assert exit_events[0]['monotonic_ns'] < request['deadline_ns']
    assert original[prefix + 'tests.owner.json.stdout.log'] == original[prefix + 'tests.owner.json.stderr.log'] == b''
    materialization_stamps = json.loads(gzip.decompress(original['materialization/reference-stamps.json.gz']))
    references = [json.loads(gzip.decompress(original[prefix + name]))
                  for name in ('reference-before.json.gz', 'reference-after.json.gz')]
    assert materialization_stamps['reference_before'] == materialization_stamps['reference_after'] == references[0] == references[1]
    sources = [json.loads(gzip.decompress(original[prefix + name]))
               for name in ('source-before.json.gz', 'source-after.json.gz')]
    for values, inventory in ((references[0], old), (sources[0], new), (sources[1], new)):
        assert len(values) == 8603 and {row['path'] for row in values} == inventory.keys()
        for row in values:
            expected = inventory[row['path']]
            assert row['pin'] == {k: expected[k] for k in ('bytes', 'sha256', 'git_blob')}
            stamp = row['stamp']
            assert set(stamp) == set(FIELDS) and stat.S_ISREG(stamp['st_mode']) and stamp['st_nlink'] == 1
            assert stamp['st_size'] == expected['bytes']
            assert bool(stamp['st_mode'] & stat.S_IXUSR) == (expected['mode'] == '100755')
    stamp_changes = []
    for a, b in zip(*sources):
        assert a['path'] == b['path'] and a['pin'] == b['pin']
        difference = [field for field in FIELDS if a['stamp'][field] != b['stamp'][field]]
        if difference:
            stamp_changes.append({'path': a['path'], 'fields': difference})
    assert stamp_changes == [{'path': 'hepta/hia_program_runtime.py', 'fields': ['st_mtime_ns', 'st_ctime_ns']}]
    actual = doc(prefix + 'report.json')
    assert actual['status'] == 'PASS_SOURCE_CONTROLS' and actual['test_summary'] == summary
    assert all(actual['owner'][key] == value for key, value in owner.items())
    assert actual['owner']['receipt_sha256'] == hashlib.sha256(owner_raw).hexdigest()
    assert actual['reference_all_bytes_and_nine_stamps_equal'] and actual['candidate_all_content_equal']
    report = {'schema': 'hepta.vm.current-comparison.independent-actual-readback.v1',
              'status': 'PASS_SOURCE_CONTROLS_FULL_DATA_READBACK', 'zip': pin(raw_zip), 'index': pin(index_raw),
              'files': 25, 'decoded_original_bytes': sum(row['bytes'] for row in index['files']),
              'all_crc_sha256_and_git_blobs_checked': True, 'source_files': 8603,
              'original_tree': tree(before), 'candidate_tree': tree(after),
              'original48_and_new12_test_ids': actual_ids, 'test_summary': summary,
              'original_unittest_elapsed_seconds_text': '4.753',
              'original_owner_request': pin(request_raw), 'original_owner_receipt': pin(owner_raw),
              'owner_wrapper_elapsed_ns': actual['stage_elapsed_ns'], 'cleanup_elapsed_ns': cleanup['elapsed_ns'],
              'qualification_seconds': 60, 'cleanup_seconds': 3, 'child_pid_starttime': sorted(children),
              'final_kernel_echild_and_empty_owned_children': True,
              'original_reference_all_bytes_and_nine_stamps_equal': True,
              'candidate_all_bytes_equal': True, 'original_declared_stamp_changes': stamp_changes,
              'new_D27_based_F28_full_qualification_inherited': False, 'source49_pass_claimed': False,
              'source72_pass_claimed': False, 'performance_benefit_claimed': False,
              'reader_product_code_executed': False, 'elapsed_ns': time.monotonic_ns() - started}
    target = ROOT / 'independent-actual-readback.json'
    with target.open('x') as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print(json.dumps({key: value for key, value in report.items() if key != 'original48_and_new12_test_ids'}, sort_keys=True))


if __name__ == '__main__':
    main()
