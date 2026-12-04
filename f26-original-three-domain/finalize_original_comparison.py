"""Read original F26 receipts and logs as data; execute no repository product."""
from pathlib import Path
import hashlib
import json
import re
import struct
import zlib

ROOT = Path(__file__).resolve().parent
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
SOURCE_PINS = {
    'generate_hia_cold_replay_owner.py': '37283df71cac4ed842bd8545f56c7ee159452094',
    'generate_hia_cold_cli.py': '567086857a63d843b19482dd4d61dc928221ae42',
    'generate_hia_cold_master.py': '66a9d1d9eaaaf99e92ed1ccef3fddde907a9125d',
    'generate_hia_subprocess.py': '0a62c83f75cd09333f9bb6ff453811253786df85',
    'HIA_COLD_PLAN_CATALOG.json': 'a57e2217dd35339db03d71ff9ba224d4f18bf59f',
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wrapper(path, stdout, stderr):
    raw = path.read_bytes()
    assert len(raw) == 128 and raw[:8] == b'HIASBR01'
    q = struct.unpack('<16Q', raw)
    signed = q[1] - (1 << 64) if q[1] >= (1 << 63) else q[1]
    code = -(q[3] & 127) if q[3] & 127 else q[3] >> 8
    assert signed == code and q[4] > 0
    assert q[2] == q[9] == q[10] == q[11] == 0
    assert q[5] == q[6] == len(stdout)
    assert q[7] == q[8] == len(stderr)
    assert q[12:14] == (1, 1) and q[15] == 1
    return {'raw': pin(raw), 'all16_original_words': list(q), 'returncode': signed,
            'subprocess_pid': q[4], 'elapsed_ns': q[14],
            'stop_reason': q[2], 'original_timer_expired': False,
            'complete_stdout_stderr': True, 'both_capture_files_synced': True,
            'leader_reaped': True,
            'process_group_absence_not_encoded_in_this_wrapper_receipt': True}


def failure_map(kind, job, log):
    failed = [s for s in job['steps'] if s.get('conclusion') == 'failure']
    lines = log.splitlines()
    indexes = [i for i, line in enumerate(lines) if '##[error]' in line]
    assert len(indexes) == len(failed), (kind, len(indexes), len(failed))
    answer = []
    previous = -1
    for step, index in zip(failed, indexes):
        section = lines[previous+1:index+1]
        exceptions = [line for line in section if
                      'FileNotFoundError:' in line or 'ValueError:' in line]
        original_error = lines[index]
        cause = exceptions[-1] if exceptions else original_error
        if step['number'] == 7:
            classification = 'independent-original-inner-cold-180-second-timeout'
            assert 'native product construction failed: native-owner' in cause
        else:
            assert kind == 'native'
            assert 'FileNotFoundError:' in cause or 'No files were found' in cause
            classification = ('dependency-cold-report-missing-before-test-body'
                              if 'hia-cold.json' in cause else
                              'dependency-successor-evidence-not-produced')
        answer.append({'step': step, 'classification': classification,
                       'original_cause_line': cause, 'original_error_line': original_error,
                       'log_line_1based': index+1})
        previous = index
    return answer


def main():
    report = {'schema': 'hepta.f26.original-three-domain-complete-selected-comparison.v1',
              'source_head': HEAD, 'domains': {}, 'native_executed': False,
              'new_gate_started': False, 'original_budgets_changed': False,
              'all_archive_member_raw_bytes_claimed': False,
              'natural_ci_runner_variation_is_not_an_optimization_comparison': True,
              'official_sources': {}}
    for name, expected in SOURCE_PINS.items():
        item = pin((ROOT/'official-source'/name).read_bytes())
        assert item['git_blob'] == expected
        report['official_sources'][name] = item
    owners = json.loads((ROOT/'owner-comparison.json').read_bytes())
    assert owners['all_three_complete_1897_source_manifests_byte_equal']
    assert owners['all_three_complete_toolchain_manifests_byte_equal']
    report['owner_comparison'] = pin((ROOT/'owner-comparison.json').read_bytes())
    report['all_three_complete_1897_source_manifests_byte_equal'] = True
    report['all_three_complete_47_tool_manifests_byte_equal'] = True
    for kind, stem in [('formal','hia-formal-cold'),('native','hia-cold'),('verified','verified-native-cold')]:
        base = ROOT/kind
        selected = base/'selected'
        inner = selected/(stem+'.native-cold')
        original = json.loads((base/'selected-readback.json').read_bytes())
        more = json.loads((base/'selected-additional.json').read_bytes())
        rows = original['selected'] + more
        assert len({r['path'] for r in rows}) == len(rows)
        for row in rows:
            raw = (selected/row['path']).read_bytes()
            assert pin(raw) == {k:row[k] for k in ('bytes','sha256','git_blob')}
            assert '%08x' % zlib.crc32(raw) == row['original_zip_crc32']
        jobraw = (base/'job-api.json').read_bytes()
        job = json.loads(jobraw)['job']
        artifacts = json.loads((base/'artifacts-api.json').read_bytes())['artifacts']
        container = json.loads((base/'container-readback.json').read_bytes())
        artifact = next(a for a in artifacts if a['id'] == container['artifact_id'])
        assert artifact['workflow_run']['head_sha'] == HEAD
        assert artifact['workflow_run']['id'] == job['run_id']
        assert artifact['size_in_bytes'] == container['observed_bytes'] == container['expected_bytes']
        assert artifact['digest'] == 'sha256:'+container['observed_sha256']
        inventory = json.loads((base/'all-members.json').read_bytes())
        assert len(inventory) == container['member_count']
        assert pin((base/'all-members.json').read_bytes()) == container['inventory']
        lograw = (base/'job.log').read_bytes()
        log = lograw.decode('utf-8')
        assert HEAD in log and container['observed_sha256'] in log
        item = {'job_api':pin(jobraw), 'full_job_log':pin(lograw),
                'artifact_id':artifact['id'], 'run_id':job['run_id'], 'job_id':job['id'],
                'actual_job_conclusion':job['conclusion'],
                'container':container, 'complete_selected_count':len(rows),
                'complete_selected_bytes':sum(r['bytes'] for r in rows),
                'complete_selected_members':rows,
                'expected_missing_in_original_zip':original['expected_missing_in_original_zip'],
                'cold_owner':owners['domains'][kind]['cold'],
                'bootstrap_owner':owners['domains'][kind]['bootstrap'],
                'outer_observer':owners['domains'][kind]['outer_observer'],
                'failed_steps':failure_map(kind,job,log),
                'skipped_steps':[s for s in job['steps'] if s.get('conclusion')=='skipped']}
        for phase in ('00-bootstrap','01-cold'):
            item[phase+'_subprocess'] = wrapper(inner/(phase+'.receipt'),
                                                 (inner/(phase+'.stdout')).read_bytes(),
                                                 (inner/(phase+'.stderr')).read_bytes())
        assert item['00-bootstrap_subprocess']['returncode'] == 0
        assert item['01-cold_subprocess']['returncode'] == (0 if kind=='formal' else 1)
        report['domains'][kind] = item
    formal = ROOT/'formal/selected/hia-formal-cold.native-cold/cold'
    final = json.loads((formal/'final-cold.json').read_bytes())
    catalog = json.loads((ROOT/'official-source/HIA_COLD_PLAN_CATALOG.json').read_bytes())
    assert len(catalog) == len(final['phases']) == 60
    raw = (formal/'master.receipt').read_bytes()
    assert raw[:8] == b'HIAQMR01' and len(raw)==128+60*192
    q = struct.unpack_from('<16Q',raw)
    assert q[1] == 60 and q[13:] == (0,0,0)
    assert q[4:8] == (2,1,2,4)
    rows = []
    for index, (expected, phase) in enumerate(zip(catalog,final['phases'])):
        assert {k:phase[k] for k in expected} == expected
        assert phase['returncode']==0 and phase['nodes_retained']==phase['node_count']
        assert phase['sealed'] and phase['cleanup_complete']
        offset=128+index*192
        fields=struct.unpack_from('<12Q',raw,offset)
        assert fields[0]==index and fields[4]==phase['node_count'] and fields[11]==0
        assert q[2] <= fields[6] <= fields[7] <= fields[8] <= q[3]
        assert raw[offset+96:offset+128].hex()==phase['plan_sha256']
        assert raw[offset+128:offset+160].hex()==phase['journal_sha256']
        assert raw[offset+160:offset+192].hex()==phase['archive_sha256']
        rows.append({'id':phase['id'],'node_count':fields[4],'plan_bytes':fields[5],
                     'start_ns':fields[6],'driver_done_ns':fields[7],'archive_done_ns':fields[8],
                     'driver_span_ns':fields[7]-fields[6],
                     'after_driver_span_ns_including_queue':fields[8]-fields[7],
                     'archive_bytes':fields[9],'archive_chunks':fields[10],
                     'raw_first12_words':list(fields),
                     'plan_sha256':phase['plan_sha256'],'journal_sha256':phase['journal_sha256'],
                     'archive_sha256':phase['archive_sha256']})
    assert sum(r['node_count'] for r in rows)==479882
    assert final['scheduler']==dict(zip(
        ('phase_workers','archive_workers','max_pending_archives','max_unsealed_phases',
         'peak_phase_workers','peak_archive_workers','peak_pending_archives','peak_unsealed_phases'),
        (2,1,2,4,2,1,2,4)))
    formal_log=(ROOT/'formal/job.log').read_text()
    assert 'Ran 87 tests in 23.003s' in formal_log
    assert '{"ok": true, "status": "passed", "cases": 3, "elapsed_seconds": 5.818603622000012, "error": null}' in formal_log
    report['formal_original_following_gates']={
        'tests':87,'unittest_elapsed_seconds':23.003,
        'following_cases':3,'following_elapsed_seconds':5.818603622000012,
        'original_full_job_log_preserved':True}
    report['formal_original_complete_master_catalog']={
        'master_receipt':pin(raw), 'all16_original_header_words':list(q),
        'phase_count':60,'nodes':479882,'master_span_ns':q[3]-q[2],
        'every_original_catalog_field_matches':True,
        'all60_plan_journal_archive_digests_match':True,
        'all60_returncodes_zero_sealed_cleanup_complete':True,
        'after_driver_span_is_not_pure_archive_cpu':True,'phases':rows}
    output=ROOT/'complete-selected-comparison.json'
    data=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode()
    output.write_bytes(data)
    print(json.dumps({'output':str(output),**pin(data),'formal_phases':60,'formal_nodes':479882,
                      'formal_master_span_ns':q[3]-q[2],
                      'selected_counts':{k:v['complete_selected_count'] for k,v in report['domains'].items()},
                      'failure_counts':{k:len(v['failed_steps']) for k,v in report['domains'].items()},
                      'skipped_counts':{k:len(v['skipped_steps']) for k,v in report['domains'].items()}},sort_keys=True))


if __name__ == '__main__':
    main()
