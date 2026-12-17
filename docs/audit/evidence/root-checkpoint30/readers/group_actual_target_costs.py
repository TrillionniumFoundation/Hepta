"""Bind actual child CPU notices to plan image handles and full journal records."""
from pathlib import Path
import ast
import collections
import hashlib
import json
import re
import struct
import zipfile

ROOT = Path('/workspace/scratch/38b49c2e4241')
DIAG = ROOT / 'native-cold-diagnosis-v29'
PEER = Path('/dev/shm/hia-cold-root-complete-38b4-v29')
CURRENT = ROOT / 'native-cold-actual-v29/ORIGINALS.zip'
PRIOR = ROOT / 'native-construct-actual-v29/ORIGINALS.zip'
MANIFEST = ROOT / 'native-construct-readback-v29/ARCHIVE_MANIFEST.json'
HELPER = DIAG / 'read_failure_costs_v2.py'

def pin(path):
    before = path.stat()
    h = hashlib.sha256()
    with path.open('rb') as f:
        while b := f.read(8 << 20):
            h.update(b)
    after = path.stat()
    keys = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    physical = [getattr(before, k) for k in keys]
    assert physical == [getattr(after, k) for k in keys]
    return {'bytes': before.st_size, 'sha256': h.hexdigest(), 'physical': physical}

def main():
    dest = DIAG / 'TARGET_IMAGE_COSTS.json'
    assert not dest.exists()
    inputs = {str(p): pin(p) for p in (CURRENT, PRIOR, MANIFEST, HELPER, PEER / 'PHASE_READBACKS.json')}
    assert inputs[str(CURRENT)]['sha256'] == 'aa9e01d52c431451d3a5c8093011a4dffb4ce85efb4d1ea2c1ee95b605c7a2b0'
    assert inputs[str(PRIOR)]['sha256'] == '9f6c344535b16640c978d0251fd48258deaaa31e925c2e2f453689ec9a816ddf'
    assert inputs[str(HELPER)]['sha256'] == 'a03dfa3b5abbdf0cab876473a9a4d7266e2df56f11d58ef59dadafc4cff764e4'
    source = ast.parse(HELPER.read_text())
    nodes = [n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == 'parse_plan']
    assert len(nodes) == 1
    space = {'struct': struct}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), 'fixed-pure-data-plan-parser', 'exec'), space)
    paths_by_hash = collections.defaultdict(list)
    for row in json.loads(MANIFEST.read_text()):
        paths_by_hash[row['sha256']].append(row['path'])
    phases = json.loads((PEER / 'PHASE_READBACKS.json').read_text())
    groups, total, all_pids = {}, 0, set()
    with zipfile.ZipFile(CURRENT) as current, zipfile.ZipFile(PRIOR) as prior:
        trace = current.read('chain/full-cold.exec.trace').decode()
        notices = {}
        for line in trace.splitlines():
            m = re.match(r'^\s*(\d+)\s+--- SIGCHLD .*si_pid=(\d+).*si_utime=(\d+)(?: /\*.*?\*/)?(?:,| )+si_stime=(\d+)', line)
            if m:
                pid = int(m[2])
                assert pid not in notices
                notices[pid] = {'parent': int(m[1]), 'user_ticks': int(m[3]), 'system_ticks': int(m[4])}
        for phase in phases:
            if 'records' not in phase:
                continue
            record_path = PEER / ('phase-records/' + phase['id'] + '.json')
            inputs[str(record_path)] = pin(record_path)
            assert inputs[str(record_path)]['sha256'] == phase['records']['sha256']
            records = json.loads(record_path.read_text())
            plan_raw = prior.read(phase['plan_sources'][0])
            assert hashlib.sha256(plan_raw).hexdigest() == phase['declared']['plan_sha256']
            plan = space['parse_plan'](plan_raw)
            assert len(records) == len(plan)
            handles = {}
            for node, record in zip(plan, records, strict=True):
                assert all(node[k] == record[k] for k in ('index', 'operation', 'target')) and record['status'] == 0
                op = node['operation']
                args = list(struct.unpack_from('<' + str(node['argc']) + 'Q', node['input']))
                payload = node['input'][node['argc'] * 8:]
                assert len(payload) == node['payload_bytes']
                origin = 'operation-' + str(op)
                if op == 1:
                    origin = 'import:' + payload.decode('ascii')
                elif op == 3:
                    origin = 'slice:' + handles[args[0]]['origin']
                elif op == 4:
                    origin = 'concat:' + '|'.join(dict.fromkeys(handles[x]['origin'] for x in args))
                elif op == 14:
                    origin = 'part' + str(args[1]) + ':' + handles[args[0]]['origin']
                elif op == 5:
                    image, input_data = handles[args[0]], handles[args[1]]
                    observation = record['native_call']
                    assert observation['mode'] == 0
                    pid = observation['receipt_header'][4]
                    assert pid not in all_pids and pid in notices
                    all_pids.add(pid)
                    key = image['sha256']
                    if key not in groups:
                        groups[key] = {'image_sha256': key, 'image_bytes': image['bytes'],
                            'known_original_paths': paths_by_hash.get(key, []), 'origin_examples': [],
                            'calls': 0, 'user_ticks': 0, 'system_ticks': 0, 'receipt_wall_ns_sum': 0,
                            'source_bytes_sum': 0, 'stdout_bytes_sum': 0, 'shared_bytes_sum': 0,
                            'phase_counts': collections.Counter(), 'input_magic_counts': collections.Counter()}
                    group = groups[key]
                    assert group['image_bytes'] == image['bytes']
                    if image['origin'] not in group['origin_examples'] and len(group['origin_examples']) < 4:
                        group['origin_examples'].append(image['origin'])
                    group['calls'] += 1
                    group['user_ticks'] += notices[pid]['user_ticks']
                    group['system_ticks'] += notices[pid]['system_ticks']
                    group['receipt_wall_ns_sum'] += observation['receipt_header'][14]
                    group['source_bytes_sum'] += input_data['bytes']
                    group['stdout_bytes_sum'] += observation['stdout_bytes']
                    group['shared_bytes_sum'] += observation['shared_bytes']
                    group['phase_counts'][phase['id']] += 1
                    group['input_magic_counts'][input_data['prefix'][:8].hex()] += 1
                    origin = 'run:' + key[:16]
                    total += 1
                if op == 11:
                    for target in args:
                        assert target in handles
                        del handles[target]
                elif node['target']:
                    assert node['target'] not in handles
                    handles[node['target']] = {'bytes': record['result']['bytes'],
                        'sha256': record['result']['sha256'], 'prefix': bytes.fromhex(record['result_prefix']),
                        'origin': origin[:2048]}
    groups = sorted(groups.values(), key=lambda r: (r['user_ticks'] + r['system_ticks'], r['receipt_wall_ns_sum']), reverse=True)
    result = {'status': 'ACTUAL_TARGET_IMAGE_COST_DATA_ONLY', 'native_calls_executed_by_reader': 0,
              'complete_journal_calls_grouped': total, 'target_images': len(groups), 'groups': groups,
              'not_grouped': 'Two failed names journals lack a complete strict-record output; their 1326 calls remain in overall trace totals.',
              'no_function_level_cpu_samples': True,
              'ticks_are_raw_sigchld_observations_with_finite_granularity': True,
              'receipt_wall_ns_sums_may_overlap_between_phase_workers': True,
              'current_input_files': len(inputs), 'current_input_bytes': sum(v['bytes'] for v in inputs.values()),
              'whole_cold_qualified': False}
    assert total == 12431
    assert {p: pin(Path(p)) for p in inputs} == inputs
    result['current_input_postflight_equal'] = True
    dest.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    (DIAG / 'TARGET_IMAGE_COST_INPUTS.private.json').write_text(json.dumps(inputs, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': result['status'], 'calls': total, 'target_images': len(groups),
                      'inputs': len(inputs), 'bytes': result['current_input_bytes'],
                      'top': [{k: r[k] for k in ('image_sha256', 'calls', 'user_ticks', 'system_ticks', 'known_original_paths')} for r in groups[:12]]}, sort_keys=True))

if __name__ == '__main__':
    main()
