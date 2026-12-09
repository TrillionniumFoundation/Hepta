"""Freeze only actual completed cache receipts; no source, cache or product execution."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import stat

ROOT = Path('/home/agent/hia-runtime-current21-preparation-96e358')
AUTHOR = ROOT / 'current-rust42-owner-v1'
OUT = ROOT / 'current-rust42-product-inputs-v1'
REMOTE = '/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign'
SOURCE_JOB = '1a25c188898-e37d-242a6'
CACHE_JOB = '1a25c44df9a-e37d-24488'
CACHE_DIGEST = '466e28996a12f512dcc40dfcb63144aefff7ffd72b1433f826316b78f2880532'
CACHE_FINGERPRINT = 5075038469467862290
TREE = 'ecab2a5a4237d5a309cf34b83d80635bdaf8b44a'
MAP = {'bytes': 12841521, 'sha256': '272812c5625a0e385765e8e6fbced3946ce239f8d7d144bd9d85409deb3ca834'}
OWNER = (85378, '8bedd227839be70de8bbce636066a7a3ae50078860aa7051ba185a02b611f962')
TEMPLATE = (713, '73d0d4d7c51b2a4f0ad471255618c87c26ecd5ec9f4707eed3cc3883828e7623')
REQUEST = (663, '11d2160d4e6a256949b7f06c89ac4b936ae79f604d188bac1e4432d4090aeb3f')
ROOT_REVIEW = (2808, '0491be82c976214000b9e2aa837899c1b7a334753c0621f46462a395c938e8ad')
RECORD_PATHS = {
    'result': ROOT / 'CURRENT-CACHE-RESULT.original.json',
    'authority': ROOT / 'CURRENT-CACHE-AUTHORITY.original.json',
    'launch': ROOT / 'CURRENT-CACHE-LAUNCH.original.json',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def stamp(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_mode, info.st_nlink,
            info.st_uid, info.st_gid, info.st_mtime_ns, info.st_ctime_ns]


def read(path, expected=None):
    require(path.is_absolute() and path.resolve(strict=True) == path, 'literal regular input path required')
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and not before.st_mode & 0o022,
            'input file permissions or link count invalid: ' + str(path))
    require(before.st_size <= 4 * 1024 * 1024, 'input file exceeds data limit')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        require(stamp(os.fstat(fd)) == stamp(before), 'input rebound before reading')
        parts = []
        while True:
            block = os.read(fd, 65536)
            if not block:
                break
            parts.append(block)
        raw = b''.join(parts)
        require(stamp(os.fstat(fd)) == stamp(before) == stamp(path.lstat()), 'input changed while reading')
    finally:
        os.close(fd)
    actual = pin(raw)
    require(actual['bytes'] == before.st_size, 'input extent changed')
    if expected is not None:
        require(actual == dict(zip(('bytes', 'sha256'), expected)), 'input pin mismatch: ' + str(path))
    return raw, {'pin': actual, 'physical': stamp(before)}


def strict_json(raw):
    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    def nonfinite(value):
        raise ValueError('nonfinite JSON number: ' + value)
    return json.loads(raw, object_pairs_hook=object_pairs, parse_constant=nonfinite)


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def owner_complete(value):
    require(value['complete'] is True and value['observed_echild'] is True
            and value['cleanup_budget_seconds'] == 3 and 0 <= value['elapsed_seconds'] <= 3
            and value['external_operator_unit_cleanup_required'] is False,
            'cache owner cleanup is not complete and strict')
    for field in ('errors', 'interrupted_signals', 'live_children_killed', 'remaining_direct_children'):
        require(value[field] == [], 'cache owner cleanup has forbidden state: ' + field)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-sha256', required=True)
    parser.add_argument('--records', type=Path, required=True)
    parser.add_argument('--records-sha256', required=True)
    args = parser.parse_args()
    os.umask(0o077)
    inputs = {}
    def take(path, expected=None):
        raw, record = read(path, expected)
        require(str(path) not in inputs or inputs[str(path)] == record, 'input identity rebound')
        inputs[str(path)] = record
        return raw
    own = take(Path(__file__).resolve(strict=True))
    require(pin(own)['sha256'] == args.self_sha256, 'reviewed freezer SHA mismatch')
    config_raw = take(args.records)
    require(pin(config_raw)['sha256'] == args.records_sha256, 'actual input table SHA mismatch')
    config = strict_json(config_raw)
    require(type(config) is dict and set(config) == {'schema', 'result', 'authority', 'launch'}
            and config['schema'] == 'hia.audit.current42-actual-cache-receipt-files.v1', 'receipt table schema differs')
    records = {}
    raw_records = {}
    for key, path in RECORD_PATHS.items():
        row = config[key]
        require(type(row) is dict and set(row) == {'path', 'bytes', 'sha256'} and row['path'] == str(path)
                and type(row['bytes']) is int and row['bytes'] > 0, 'receipt record path or extent differs')
        raw_records[key] = take(path, (row['bytes'], row['sha256']))
        records[key] = strict_json(raw_records[key])
    take(AUTHOR / 'run-current-v6-warm-rust42-v1.py', OWNER)
    take(AUTHOR / 'ROOT-STATIC-REVIEW.json', ROOT_REVIEW)
    baseline = strict_json(take(AUTHOR / 'BASELINE.template.json', TEMPLATE))
    request = strict_json(take(AUTHOR / 'REQUEST.template.json', REQUEST))
    cache_request = strict_json(take(ROOT / 'CURRENT-CACHE-REQUEST-v1.json',
        (869, 'fe1f549ec7a5aa9e9cbcb4e9312aa8ce118b952c81bc97bc2a6900ae381046e4')))
    source_result = strict_json(take(ROOT / 'SOURCE-MATERIALIZER-RESULT.original.json',
        (70205, '281374bb35869b0efc08a965a86d3101b355e6fa2d0414edeb37c336ab7c6be0')))
    result, authority, launch = (records[k] for k in ('result', 'authority', 'launch'))
    job = launch['job']
    require(launch['audit_recorded'] is True and launch['local_record_pending'] is False
            and launch['reused'] is False and launch['launch']['ok'] is True, 'actual initial cache launch is incomplete')
    require(job['id'] == CACHE_JOB and job['request_digest'] == CACHE_DIGEST
            and type(job['request_fingerprint']) is int and job['request_fingerprint'] == CACHE_FINGERPRINT
            and job['launch_state'] == 'launched' and job['launch_error'] is None
            and job['host'] == 'desktop' and job['env_keys'] == [], 'cache actual identity differs')
    for key in ('executable', 'args', 'cwd', 'idempotency_key'):
        require(job[key] == cache_request[key], 'actual cache command mismatch: ' + key)
    require(authority['job_id'] == CACHE_JOB and authority['state'] == 'succeeded'
            and authority['exit_code'] == 0 and authority['cancelled'] is False and authority['timed_out'] is False
            and authority['output_complete'] is True and authority['output_durable'] is True
            and authority['terminal_publication_confirmed'] is True, 'cache has no successful complete terminal')
    require(result['schema'] == 'hepta.audit.runtime-current21-warm-cache-preparation.v1'
            and result['status'] == 'READY_COMPLETE_DECLARED_WARM_CACHE_INPUTS_ONLY'
            and result['source'] == REMOTE + '/runtime-current-v6-source-materialization-v1/source'
            and result['output'] == REMOTE + '/runtime-current-v6-warm-cache-preparation-v1'
            and result['data_budget_seconds'] == 3600 and result['failed_evidence_seconds'] == 300
            and 0 < result['elapsed_seconds'] < 3600 and result['failures'] == []
            and result['first_failure_after_seconds'] is None, 'cache result identity, status or budget differs')
    for key in ('retained_cache_unchanged', 'cache_copies_unchanged', 'complete_source_unchanged',
                'copies_use_new_independent_inodes', 'mtime_preserved_on_new_copies',
                'copies_created_without_product_execution'):
        require(result[key] is True, 'cache terminal closure missing: ' + key)
    require(result['source_before'] == result['source_after'] == MAP
            and source_result['source_before'] == source_result['source_after'] == MAP
            and result['source_directories_before'] == result['source_directories_after']
            and result['inputs_before'] == result['inputs_after'], 'cache complete before/after input maps differ')
    require(result['current_source_preparation']['job_id'] == SOURCE_JOB
            and result['current_source_preparation']['current_tree'] == TREE
            and result['complete_source_files'] == 31012 and result['complete_source_bytes'] == 1226423159,
            'cache source identity differs')
    require(result['rust_contract_executions'] == 0 and result['warm_rust_contract_qualified'] is False
            and result['fresh_build_qualified'] is False and result['native_or_external_mcp_qualified'] is False,
            'data result cannot grant product qualification')
    require(set(result['copies']) == {'all-features', 'no-default-features'}, 'cache feature copies differ')
    for mode, row in result['copies'].items():
        require(row['path'] == REMOTE + '/runtime-current-v6-warm-cache-preparation-v1/targets/' + mode
                and row['snapshot'] == row['terminal_snapshot'], 'cache copy terminal snapshot differs')
    owner_complete(result['cleanup_before_source_readback'])
    owner_complete(result['terminal_process_ownership'])
    require(baseline['state'] == 'WAITING_FOR_ACTUAL_CACHE_PREPARATION', 'only fixed unfilled baseline accepted')
    for field in ('preparation_result', 'preparation_authority', 'preparation_launch', 'preparation_job_id',
                  'preparation_request_digest', 'preparation_request_fingerprint'):
        require(baseline[field] is None, 'baseline already contains a receipt')
    baseline.update(preparation_result=pin(raw_records['result']), preparation_authority=pin(raw_records['authority']),
                    preparation_launch=pin(raw_records['launch']), preparation_job_id=CACHE_JOB,
                    preparation_request_digest=CACHE_DIGEST, preparation_request_fingerprint=CACHE_FINGERPRINT,
                    state='FROZEN')
    baseline_raw = encoded(baseline)
    require(request['args'][-1] == 'ACTUAL_BASELINE_SHA256_PENDING', 'request template already populated')
    request['args'][-1] = pin(baseline_raw)['sha256']
    require(request['timeout_seconds'] == 2130 and request['memory_max_bytes'] == 8589934592
            and request['cpu_quota_percent'] == 200, 'product resource profile drifted')
    request_raw = encoded(request)
    for path, before in inputs.items():
        _, after = read(Path(path), (before['pin']['bytes'], before['pin']['sha256']))
        require(after == before, 'freezer input changed before publication')
    require(OUT.parent.resolve(strict=True) == OUT.parent, 'output parent is not literal')
    OUT.mkdir(mode=0o700, exist_ok=False)
    def publish(name, raw):
        with (OUT / name).open('xb') as target:
            target.write(raw); target.flush(); os.fsync(target.fileno())
    publish('BASELINE.json', baseline_raw)
    publish('REQUEST.json', request_raw)
    after_inputs = {}
    for path, before in inputs.items():
        _, after = read(Path(path), (before['pin']['bytes'], before['pin']['sha256']))
        after_inputs[path] = after
        require(after == before, 'freezer input changed after publication')
    require(read(OUT / 'BASELINE.json')[0] == baseline_raw and read(OUT / 'REQUEST.json')[0] == request_raw,
            'published exact baseline or request changed')
    report = {'schema': 'hia.audit.current42-actual-cache-baseline-freeze.v1', 'status': 'FROZEN_FROM_ACTUAL_COMPLETE_CACHE_ONLY',
              'baseline': pin(baseline_raw), 'request': pin(request_raw), 'inputs_before': inputs, 'inputs_after': after_inputs,
              'cache_job': CACHE_JOB, 'source_job': SOURCE_JOB, 'source_tree': TREE,
              'Rust_executions': 0, 'Worker_or_external_MCP_qualified': False,
              'remote_source_or_cache_bodies_reread_by_this_local_freezer': False,
              'future_owner_must_independently_reread_full_remote_inputs': True,
              'old19_or_source105_failures_replaced': False}
    publish('FREEZE-RESULT.json', encoded(report))
    print(json.dumps({'status': report['status'], 'output': str(OUT), 'baseline': report['baseline'], 'request': report['request']}, sort_keys=True))


if __name__ == '__main__':
    main()
