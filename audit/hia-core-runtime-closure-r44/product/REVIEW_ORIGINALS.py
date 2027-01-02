from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parent
CORE = 'bd9bf30047abc05bb349a21d9fe914924d36a95f'
RUNTIME = '4d19b5f48cf70aa8626cc667460483282a00094b'
SOURCES = {
    'hepta': {'commit': CORE, 'tree': 'ceb73f92ab08f97523ef63a63a79d983428d43f3'},
    'runtime': {'commit': RUNTIME, 'tree': '781a7038c3762259b4a2a1ecbcda88adc1ba3b74'},
}

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def baseline():
    parent = Path('/tmp/hia-main-bd9-integration-a79e-r1')
    rows = json.loads((parent / 'PREAUTHOR_SOURCE_ROWS.json').read_bytes())
    rows = {name: {'path': name, **{k: r[k] for k in ('mode', 'bytes', 'sha256', 'git_blob')}} for name, r in rows.items()}
    spec = json.loads((parent / 'ai-maintenance-r1/SOURCE_INPUT.json').read_bytes())
    for item in spec['payload']:
        if item['before'] is None:
            del rows[item['path']]
        else:
            rows[item['path']] = item['before']
    ordered = sorted(rows.values(), key=lambda r: r['path'])
    raw = (json.dumps(ordered, sort_keys=True, separators=(',', ':')) + '\n').encode()
    assert len(ordered) == 7453
    assert sha(raw) == spec['baseline_manifest_sha256']
    return rows

BASELINE = baseline()
REPORT = {'schema': 'hepta.audit.bd9-4d19-common-audited-original-review.v1',
          'status': 'FAIL', 'sources': SOURCES, 'run_id': 53225549663,
          'product_reexecuted': False, 'originals': [], 'profiles': {},
          'scope': 'Two original Linux profile artifacts; distinct independent runners',
          'full_release_qualified': False, 'whole_worker_native': False,
          'operator_sealed_worker_qualified': False, 'machine_refinement_proved': False}

def all_checks(value):
    assert isinstance(value, dict) and value
    assert all(v is True for v in value.values()), [k for k, v in value.items() if v is not True]
    return len(value)

for kind in ('common', 'audited'):
    directory = ROOT / kind
    original = json.loads((directory / 'DOWNLOAD_REPORT.json').read_bytes())
    archive = next(directory.glob('*.zip'))
    assert archive.stat().st_size == original['bytes']
    digest = hashlib.sha256()
    with archive.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    assert digest.hexdigest() == original['sha256']
    index = {r['path']: r for r in original['entries']}
    profile = {'artifact_bytes': original['bytes'], 'artifact_sha256': original['sha256'],
               'member_count': len(index), 'reports': [], 'workers': []}
    with zipfile.ZipFile(archive) as z:
        assert len(index) == len([r for r in z.infolist() if not r.is_dir()])
        def read(name):
            raw = z.read(name)
            row = index[name]
            assert len(raw) == row['bytes'] and sha(raw) == row['sha256'], name
            return raw
        def report(name):
            raw = read(name)
            value = json.loads(raw)
            profile['reports'].append({'path': name, 'bytes': len(raw), 'sha256': sha(raw),
                                       'schema': value.get('schema'), 'status': value.get('status')})
            return value
        def manifest(value):
            assert value
            assert all(k in BASELINE and BASELINE[k]['sha256'] == v for k, v in value.items())
            return len(value)
        for role, prefix in (('hepta', 'hepta'), ('runtime', 'runtime')):
            for field in ('commit', 'tree'):
                assert read(f'hia-common-stage/{prefix}-{field}.txt').decode().strip() == SOURCES[role][field]
        selection = report('hia-common-stage/source-pair-selection.json')
        assert selection['default_source_pair_selected'] is True
        assert selection['hepta_source_sha'] == selection['manifest_hepta_source_sha'] == CORE
        assert selection['qualification_inherited'] is False
        stage = report('hia-common-stage/stage-outcomes.json')
        assert stage['status'] == 'PASS'
        assert stage['hepta_source'] == CORE and stage['runtime_source'] == RUNTIME
        assert stage['cold_wall_seconds'] == 180 and stage['cold_cleanup_seconds'] == 3
        assert stage['production_activated'] is False and stage['whole_worker_native'] is False
        expected = stage.get('required_original_outcomes', {})
        for key in ('original_stage_outcomes', 'typed_stage_outcomes', 'complete_pipeline_stage_outcomes'):
            for label, outcome in stage.get(key, {}).items():
                assert outcome == 'success' or (kind == 'audited' and label == 'integration' and outcome == 'skipped')
        assert all(v == 'success' for v in expected.values())
        cold_raw = read('hia-common-cold.json')
        cold = report('hia-common-cold.json')
        assert cold['status'] == 'COLD_SELFHOST_REPLAY_PASS' and cold['returncode'] == 0
        assert cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3
        assert 0 < cold['wall_elapsed_ns'] < 183 * 10**9
        profile['cold'] = {'checks': all_checks(cold['checks']), 'wall_seconds': cold['wall_elapsed_ns'] / 10**9,
                           'selected_source_files': manifest(cold['source_manifest'])}
        nested_raw = read('hia-common-cold.cold/qualification.json')
        assert sha(nested_raw) == cold['nested_report_sha256']
        nested = report('hia-common-cold.cold/qualification.json')
        assert nested['status'] == 'SELF_HOSTED_FIXED_CORE_PASS'
        profile['cold']['nested_checks'] = all_checks(nested['checks'])
        assert nested['source_manifest'] == cold['source_manifest']
        language_raw = read('hia-common-language.json')
        language = report('hia-common-language.json')
        assert language['status'] == 'SELFHOST_LANGUAGE_COVERAGE_PASS'
        profile['language'] = {'checks': all_checks(language['checks']),
                               'counts': language['counts'], 'claims': language['claims'],
                               'selected_source_files': manifest(language['source_manifest'])}
        assertions = report('hia-common-language.assertions.json')
        assert assertions['passed'] is True and assertions['report_sha256'] == sha(language_raw)
        assert not assertions['failures'] and not assertions['errors'] and not assertions['skipped']
        assert assertions['tests_run'] == 10
        for prefix in ('hia-typed-workspace-installed', 'hia-typed-workspace-agent'):
            selected = report(prefix + '/selection.json')
            assert selected['cold_report_sha256'] == sha(cold_raw)
            assert selected['source_manifest'] == cold['source_manifest']
            assert selected['target_execution_requested'] is False
        if kind == 'audited':
            group = report('hia-common-stage/profile-group.json')
            assert group['status'] == 'PASS' and group['sources'] == SOURCES
            assert group['run_id'] == '53225549663' and group['run_attempt'] == '1'
            assert group['stage_report']['sha256'] == sha(read('hia-common-stage/stage-outcomes.json'))
            assert group['whole_worker_native'] is False and group['production_activated'] is False
            for ref in group['reports']:
                raw = read(ref['path'])
                assert len(raw) == ref['bytes'] and sha(raw) == ref['sha256']
                value = report(ref['path'])
                assert value['status'] == 'PASS' and value['sources'] == value['sources_after'] == SOURCES
                assert not value['cleanup_errors']
                all_checks(value['checks'])
                assert value['selection']['complete_pipeline_source_cold_report_sha256'] == sha(cold_raw)
                assert value['cold_source_binding']['nested_report_sha256'] == sha(nested_raw)
                assert value['scope']['production_deployed'] is False
                assert value['scope']['machine_refinement_proved'] is False
                assert value['scope']['whole_worker_native'] is False
                for label, worker in value['original_workers'].items():
                    status = worker['status']
                    assert status['state'] == 'succeeded' and status['exit_code'] == 0
                    assert status['output_complete'] is True and status['output_durable'] is True
                    assert status['terminal_publication_confirmed'] is True
                    assert status['automatic_retry'] is False and status['timed_out'] is False
                    assert not status['cancelled']
                    assert worker['capture']['status'] == 'COMPLETE' and worker['worker']['complete'] is True
                    profile['workers'].append({'report': ref['path'], 'tool': label, 'job_id': status['job_id'],
                                               'terminal': status['state'], 'returncode': status['exit_code']})
                if 'external_object_consumer' in value:
                    consumer = value['external_object_consumer']
                    assert consumer['status'] == 'PASS' and consumer['cases_passed'] == len(consumer['cases']) == 3
                    assert consumer['generated_object_executed'] is True
                    assert not consumer['external_host_assembler_used'] and not consumer['external_host_linker_used']
                    cases = []
                    for case in consumer['cases']:
                        execution = case['execution']; binding = case['binding']
                        assert execution['status'] == 'PASS' and execution['returncode'] == execution['expected_exit']
                        assert execution['leader_reaped'] and execution['owned_process_group_cleanup_returned']
                        assert execution['exact_sealed_bytes_before_and_after'] is True
                        assert binding['final_sha256'] == execution['final_sha256']
                        assert binding['whole_final_file_checked'] and binding['exact_original_text_bound']
                        assert binding['object_sha256'] == consumer['object_sha256']
                        members = [r['path'] for r in index.values() if r['sha256'] == binding['final_sha256']]
                        assert members, case['entry']
                        cases.append({'entry': case['entry'], 'returncode': execution['returncode'],
                                      'final_sha256': binding['final_sha256'], 'retained_members': members})
                    profile['consumer'] = {'cases': cases, 'generated_object_executed': True,
                                           'scope': value['scope'], 'producer_receipt_rewritten': consumer['source_receipt_rewritten']}
            assert len(profile['workers']) == 6
        profile['status'] = 'PASS'
    REPORT['profiles'][kind] = profile
REPORT['status'] = 'PASS'
(ROOT / 'ORIGINAL_PRODUCT_REVIEW.json').write_text(json.dumps(REPORT, sort_keys=True, indent=2) + '\n')
print(json.dumps({'status': REPORT['status'], 'profiles': {k: {'reports': len(v['reports']), 'workers': len(v['workers']),
      'cold_seconds': v['cold']['wall_seconds'], 'cold_checks': v['cold']['nested_checks'],
      'language_checks': v['language']['checks'], 'consumer_cases': len(v.get('consumer', {}).get('cases', []))}
      for k, v in REPORT['profiles'].items()}, 'full_release_qualified': False}, sort_keys=True))
