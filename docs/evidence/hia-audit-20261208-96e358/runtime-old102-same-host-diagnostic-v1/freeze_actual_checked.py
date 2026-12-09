"""Bind actual old102 diagnostic preparation receipts; never launch a process."""
from pathlib import Path
from hashlib import sha256
import argparse, copy, json, os

HERE = Path(__file__).resolve().parent


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def owner_complete(row):
    require(row.get('complete') is True and row.get('observed_echild') is True
            and not row.get('live_children_killed') and not row.get('remaining_direct_children')
            and not row.get('errors') and not row.get('interrupted_signals')
            and not row.get('external_operator_unit_cleanup_required'), 'data owner did not close')


EXPECTED_FIXED = {'BASELINE.template.json': {'bytes': 15294, 'sha256': 'cf10a9ce6a67defa51deae8d15c7fc58ab70d234d7dde2a14daa4b2fe055289d'}, 'FUNCTIONAL-REQUEST.template.json': {'bytes': 867, 'sha256': '9fc57c88ac575d0513080223f3de027d2d508540520d9afe934bc0565046c7d6'}, 'PREPARATION-REQUEST.json': {'bytes': 933, 'sha256': 'bc741ae8bb3a3e28f30fd3df40b0518453c2f34079d13070bbc053e69c6c3787'}, 'PREPARATION-CONFIGURATION.json': {'bytes': 5288, 'sha256': 'e6a73824259bb44f1c66588306f86af134fc69b29e2c0d41375b2448c352bd41'}}


def fixed_bytes(name):
    raw = (HERE / name).read_bytes()
    require(pin(raw) == EXPECTED_FIXED[name], 'fixed local template bytes differ: ' + name)
    return raw


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--result', type=Path, required=True)
    parser.add_argument('--authority', type=Path, required=True)
    parser.add_argument('--launch', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw = {key: getattr(args, key).read_bytes() for key in ('result', 'authority', 'launch')}
    result, authority, launch = (json.loads(raw[k]) for k in ('result', 'authority', 'launch'))
    template_raw = fixed_bytes('BASELINE.template.json')
    template = json.loads(template_raw)
    request_template = json.loads(fixed_bytes('FUNCTIONAL-REQUEST.template.json'))
    preparation_request = json.loads(fixed_bytes('PREPARATION-REQUEST.json'))
    configuration = json.loads(fixed_bytes('PREPARATION-CONFIGURATION.json'))
    require(template['state'] == 'WAITING_FOR_ACTUAL_PREPARATION'
            and all(template[k] is None for k in ('preparation_result', 'preparation_authority',
                                                 'preparation_job', 'prepared_source_map')),
            'unfrozen exact diagnostic template required')
    require(result['schema'] == 'hia.runtime.v3.controls102-same-host-preparation-result.v1'
            and result['passed'] is True and result['diagnostic_only'] is True
            and result['selected_files'] == template['selected_files'] == 3768
            and result['selected_bytes'] == template['selected_bytes'] == 163845202
            and result['selected_source'] == template['source']
            and result['selected_manifest'] == {k: template['selected_manifest'][k] for k in ('bytes', 'sha256')}
            and result['elapsed_seconds'] <= result['data_budget_seconds'] == 180
            and result['selected_source_before_after_identical'] is True
            and result['original_selected_source_before_after_identical'] is True
            and result['inputs_before'] == result['inputs_after']
            and result['selected_source_map_before'] == result['selected_source_map_after']
            and result['origin_selected_map_before'] == result['origin_selected_map_after']
            and result['replaced_paths'] == configuration['replaced_paths']
            and result['omitted_paths'] == configuration['omitted_paths']
            and not result['errors'] and not result['terminal_errors'], 'complete actual preparation required')
    owner_complete(result['cleanup_before_readback'])
    owner_complete(result['terminal_owner'])
    require(launch['reused'] is False and launch['audit_recorded'] is True
            and launch['local_record_pending'] is False and launch['launch']['ok'] is True,
            'actual unique preparation launch required')
    job = launch['job']
    require(job['host'] == preparation_request['host'] == 'desktop'
            and job['idempotency_key'] == preparation_request['idempotency_key']
            and job['executable'] == preparation_request['executable']
            and job['args'] == preparation_request['args']
            and job['cwd'] == preparation_request['cwd'] and job['env_keys'] == []
            and job['execution_mode'] == 'operator' and job['launch_state'] == 'launched'
            and job['launch_error'] is None, 'actual preparation request differs')
    require(authority['job_id'] == job['id'] and authority['state'] == 'succeeded'
            and authority['exit_code'] == 0 and authority['output_complete'] is True
            and authority['output_durable'] is True and authority['terminal_publication_confirmed'] is True
            and not authority['cancelled'] and not authority['timed_out'], 'actual preparation terminal differs')
    baseline = copy.deepcopy(template)
    parent = str(Path(template['source']).parent)
    remote = str(Path(template['selected_manifest']['path']).parent)
    baseline.update(state='FROZEN', preparation_job=job['id'],
        preparation_result={'path': parent + '/RESULT.json', **pin(raw['result'])},
        preparation_authority={'path': remote + '/PREPARATION-AUTHORITY.actual.json', **pin(raw['authority'])},
        prepared_source_map={'path': parent + '/SELECTED-before.json', **result['selected_source_map_before']})
    baseline_raw = encoded(baseline)
    request = copy.deepcopy(request_template)
    require(request['args'][-1] == 'ACTUAL_BASELINE_SHA256_PENDING', 'functional request template differs')
    request['args'][-1] = pin(baseline_raw)['sha256']
    os.umask(0o077)
    args.output.mkdir(mode=0o700, parents=False, exist_ok=False)
    files = {'BASELINE.actual.json': baseline_raw, 'FUNCTIONAL-REQUEST.actual.json': encoded(request),
             'PREPARATION-AUTHORITY.actual.json': raw['authority']}
    for name, body in files.items():
        with (args.output / name).open('xb') as stream:
            stream.write(body)
        require((args.output / name).read_bytes() == body, 'complete frozen output readback differs')
    report = {'schema': 'hia.runtime.old102-diagnostic-actual-freeze.v1',
              'actual_preparation_job': job['id'], 'actual_request_digest': job['request_digest'],
              'actual_request_fingerprint': job['request_fingerprint'],
              'template': pin(template_raw), 'actual_inputs': {k: pin(v) for k, v in raw.items()},
              'files': {k: pin(v) for k, v in files.items()},
              'only_five_baseline_fields_changed': sorted(k for k in template if template[k] != baseline[k]),
              'only_request_baseline_sha256_changed': True,
              'launches_performed': 0, 'diagnostic_only': True}
    require(report['only_five_baseline_fields_changed'] == sorted(('state', 'preparation_job',
            'preparation_result', 'preparation_authority', 'prepared_source_map')), 'baseline domain changed')
    with (args.output / 'FREEZE-RESULT.json').open('xb') as stream:
        stream.write(encoded(report))
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
