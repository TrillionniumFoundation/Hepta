"""Read retained small originals; never execute an author, product, or remote job."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess


ROOT = Path('/workspace/scratch/b97a4df5e58f')
OUT = ROOT / 'audit-native/collection-stream-binding/ba51-original'
OLD = 'audit-native/runtime9e-common-cold-readback/'
NEW = 'audit-native/collection-stream-binding/ba51-original/'
REFS = {
    'F31d': '31d0243bb21602af401ed578d94c701997ed245c',
    'D67': '67addb8bf0b92e6620da7c7ec7b126ac6464c957',
    'F8b_ba51': '8b284fb584bf9c414b509a1511430e924aed9137',
}
EXPECTED = {
    NEW + 'master.receipt': '9bbbc60a25c1be6fa3c25eba04ab13ad8dd49c6d624dc5b4599ce9ad8466d5f9',
    NEW + 'report.json': '86f841ffac5bb760c951afa46489f53775c5dcebe3d422b414e8e85583e84192',
    NEW + 'final-cold.json': '235e30c16dbeec811b6327fc3b02ec69833f1d4369239e54f4837a5253c76425',
    NEW + 'qualification.json': '3583b9b817c5d6475da2b5a9f3068b0d695f5f15a30e1b7f30ee8849efaec7a1',
    NEW + 'independent-readback.json': 'd42dc6ef916bf0b2fd58808a104c6c786e23c7c9cdb795971fe8985d4fce920c',
    OLD + 'f31d-original-master.receipt': 'c2848ca3ef395634897bac66d1afcb4a580cab62819a50d7300bdff3b853f559',
    OLD + 'd67-original-master.receipt': '52cf79ff8a3b73129c798f86677b3aaae9613eb9294b9f1658cfe2eb6105aeae',
    OLD + 'f31d-original-master-timing-decoded.json': 'c6f9c920f244a1f9591017e91c52e000865cf23fdd341e805d3747a078e95744',
    OLD + 'd67-original-master-timing-decoded.json': '1a534a48f253d507ef7075fc0ae9c3da19a599b5f14533a4a8c21f76f902c851',
}
inputs = {}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(relative):
    raw = (ROOT / relative).read_bytes()
    digest = sha(raw)
    if relative in EXPECTED:
        assert digest == EXPECTED[relative], relative
    value = {'path': relative, 'bytes': len(raw), 'sha256': digest}
    if relative in inputs:
        assert inputs[relative] == value
    inputs[relative] = value
    return raw


def js(relative):
    return json.loads(read(relative))


def git(*args):
    assert args[0] in {'show', 'rev-parse', 'ls-tree', 'diff-tree'}
    return subprocess.run(
        ['git', *args], cwd=ROOT / 'Hepta-current',
        env=dict(os.environ, GIT_NO_LAZY_FETCH='1'),
        check=True, capture_output=True,
    ).stdout


static = js(OLD + 'cold-cost-static-derived.json')
scheduler = js('audit-runtime/cold-master-scheduler-readonly/report.json')
source_rows = scheduler['phase_rows']
plans = {p['phase']: p for p in static['plans']}
assert len(source_rows) == len(plans) == 60
assert sum(p['plan_nodes'] for p in plans.values()) == 479882

new_final = js(NEW + 'final-cold.json')
new_qualification = js(NEW + 'qualification.json')
new_report = js(NEW + 'report.json')
new_readback = js(NEW + 'independent-readback.json')
f31d_qualification = js('audit-native/owner-status-repair/remote-f31d/cold-qualification.json')
d67_final = js('audit-native/owner-status-repair/remote-d67ad/fresh-final-cold.json')
js(NEW + 'master-original-file-info.json')
js(OLD + 'original-master-receipts-root-readback.json')
read('audit-native/runtime7ae-common-cold-readback/COMMON_COLD_COMPARISON.md')


def decode(label, relative):
    raw = read(relative)
    assert len(raw) == 11648 and raw[:8] == b'HIAQMR01'
    h = struct.unpack_from('<16Q', raw)
    assert h[1] == 60 and len(raw) == 128 + h[1] * 192
    assert h[2] < h[3] and h[4:11] == (2, 1, 2, 4, 21, 59, 907)
    assert h[13:] == (0, 0, 0)
    result = {
        'label': label, 'source_commit': REFS[label], 'raw': inputs[relative],
        'start_ns': h[2], 'end_ns': h[3], 'master_elapsed_ns': h[3] - h[2],
        'phase_peak': h[4], 'archive_peak': h[5], 'pending_peak': h[6],
        'unsealed_peak': h[7], 'base_index': h[8], 'root_count': h[9],
        'binding_count': h[10], 'master_pid': h[11], 'master_parent_pid': h[12],
        'phases': [],
    }
    for i, source in enumerate(source_rows):
        offset = 128 + i * 192
        w = struct.unpack_from('<12Q', raw, offset)
        plan = plans[source['id']]
        assert w[:6] == (i, source['kind'], source['family'], source['label'],
                          source['node_count'], plan['plan_bytes'])
        assert w[11] == 0 and w[9] > 0 and w[10] > 0
        assert h[2] <= w[6] <= w[7] <= w[8] <= h[3]
        hashes = [raw[offset + n:offset + n + 32].hex() for n in (96, 128, 160)]
        assert hashes[0] == plan['sha256']
        result['phases'].append({
            'index': i, 'phase': source['id'], 'kind': w[1], 'family': w[2],
            'label': w[3], 'nodes': w[4], 'plan_bytes': w[5],
            'start_ns': w[6], 'driver_completion_ns': w[7],
            'archive_completion_ns': w[8], 'archive_bytes': w[9],
            'archive_members': w[10], 'plan_sha256': hashes[0],
            'journal_sha256': hashes[1], 'archive_sha256': hashes[2],
            'start_relative_ns': w[6] - h[2],
            'driver_completion_relative_ns': w[7] - h[2],
            'archive_completion_relative_ns': w[8] - h[2],
            'driver_recorded_interval_ns': w[7] - w[6],
            'driver_to_archive_completion_ns': w[8] - w[7],
        })
    return result


runs = {
    'F31d': decode('F31d', OLD + 'f31d-original-master.receipt'),
    'D67': decode('D67', OLD + 'd67-original-master.receipt'),
    'F8b_ba51': decode('F8b_ba51', NEW + 'master.receipt'),
}
for tag, label in [('f31d', 'F31d'), ('d67', 'D67')]:
    previous = js(OLD + f'{tag}-original-master-timing-decoded.json')
    current = runs[label]
    for key in ('master_elapsed_ns', 'start_ns', 'end_ns', 'phase_peak', 'archive_peak',
                'pending_peak', 'unsealed_peak', 'base_index', 'root_count',
                'binding_count', 'master_pid', 'master_parent_pid'):
        assert current[key] == previous[key], (label, key)
    for before, now in zip(previous['phases'], current['phases']):
        assert all(now[k] == v for k, v in before.items()), (label, before['index'])


def match_final(run, final):
    assert final['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS'
    assert final['returncode'] == 0
    assert (final['qualification_wall_limit_seconds'], final['cleanup_wall_limit_seconds']) == (180, 3)
    assert len(final['phases']) == 60
    for row, given in zip(run['phases'], final['phases']):
        assert row['phase'] == given['id']
        assert row['nodes'] == given['node_count'] == given['nodes_retained']
        assert given['returncode'] == 0 and given['cleanup_complete'] and given['sealed']
        for key in ('plan_sha256', 'journal_sha256', 'archive_sha256'):
            assert row[key] == given[key]


def match_qualification(run, qualification):
    assert qualification['source_head'] == run['source_commit']
    assert qualification['passed'] and qualification['qualification_nodes'] == 479882
    assert (qualification['qualification_wall_limit_seconds'], qualification['cleanup_wall_limit_seconds']) == (180, 3)
    assert len(qualification['phases']) == 60
    for row, given in zip(run['phases'], qualification['phases']):
        assert row['phase'] == given['id']
        assert row['journal_sha256'] == given['journal']['sha256']
        assert row['archive_sha256'] == given['archive']['sha256']
        assert row['archive_bytes'] == given['archive']['bytes']


match_final(runs['D67'], d67_final)
match_final(runs['F8b_ba51'], new_final)
match_qualification(runs['F31d'], f31d_qualification)
match_qualification(runs['F8b_ba51'], new_qualification)

# Source objects are read, never imported. Equal Git object IDs bind all three
# versions; the shared bytes are additionally SHA-256 hashed here.
source_comparison = []
for previous in static['F31d_D67_selected_source_equality']:
    path = previous['path']
    blobs = {label: git('rev-parse', ref + ':' + path).decode().strip()
             for label, ref in REFS.items()}
    assert blobs['F31d'] == previous['F31d_blob']
    assert blobs['D67'] == previous['D67_blob']
    assert len(set(blobs.values())) == 1, path
    raw = git('show', REFS['F31d'] + ':' + path)
    if path in new_final['source_manifest']:
        assert sha(raw) == new_final['source_manifest'][path]
        assert sha(raw) == d67_final['source_manifest'][path]
    source_comparison.append({'path': path, 'git_blobs': blobs,
                              'bytes': len(raw), 'sha256': sha(raw), 'all_equal': True})

plan_source_comparison = []
plan_trees = {}
for label, ref in REFS.items():
    rows = git('ls-tree', '-r', ref, '--', 'examples/hia_bootstrap/cold_plans').decode().splitlines()
    plan_trees[label] = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2]
                         for line in rows}
for phase in source_rows:
    plan = plans[phase['id']]
    blobs = {label: tree[plan['source_path']] for label, tree in plan_trees.items()}
    assert set(blobs.values()) == {plan['git_blob']}, phase['id']
    plan_source_comparison.append({'phase': phase['id'], 'path': plan['source_path'],
                                  'git_blobs': blobs, 'bytes': plan['plan_bytes'],
                                  'sha256': plan['sha256'], 'all_equal': True})

chain = git('show', REFS['F8b_ba51'] + ':tools/hia_native_cold_chain.py')
assert chain.index(b'if args.stop_after_cold:') < chain.index(b'run("post-bootstrap",')
delta = git('diff-tree', '--no-commit-id', '--name-status', '-r', REFS['F8b_ba51']).decode().splitlines()
parent = git('show', '--no-patch', '--format=%P', REFS['F8b_ba51']).decode().strip()
assert parent == REFS['F31d'] and len(delta) == 5


def intervals(run):
    rows = run['phases']
    points = sorted({run['start_ns'], run['end_ns']} |
                    {r[k] for r in rows for k in ('start_ns', 'driver_completion_ns', 'archive_completion_ns')})
    driver_hist, post_hist = {}, {}
    both = either = driver_covered = post_covered = 0
    for lo, hi in zip(points, points[1:]):
        n_driver = sum(r['start_ns'] <= lo < r['driver_completion_ns'] for r in rows)
        n_post = sum(r['driver_completion_ns'] <= lo < r['archive_completion_ns'] for r in rows)
        width = hi - lo
        driver_hist[n_driver] = driver_hist.get(n_driver, 0) + width
        post_hist[n_post] = post_hist.get(n_post, 0) + width
        both += width if n_driver and n_post else 0
        either += width if n_driver or n_post else 0
        driver_covered += width if n_driver else 0
        post_covered += width if n_post else 0
    assert sum(k * v for k, v in driver_hist.items()) == sum(r['driver_recorded_interval_ns'] for r in rows)
    assert sum(k * v for k, v in post_hist.items()) == sum(r['driver_to_archive_completion_ns'] for r in rows)
    assert max(driver_hist) == 2
    first = min(r['start_relative_ns'] for r in rows)
    base = rows[21]
    family_start = min(r['start_relative_ns'] for r in rows[22:])
    last_reference_archive = max(r['archive_completion_relative_ns'] for r in rows[:21])
    summary = {
        'master_elapsed_ns': run['master_elapsed_ns'],
        'first_phase_start_ns': first,
        'base_start_ns': base['start_relative_ns'],
        'first_family_start_ns': family_start,
        'first_chain_start_ns': min(rows[i]['start_relative_ns'] for i in (28, 29)),
        'sum_driver_recorded_intervals_ns': sum(r['driver_recorded_interval_ns'] for r in rows),
        'sum_driver_to_archive_completion_ns': sum(r['driver_to_archive_completion_ns'] for r in rows),
        'after_last_driver_completion_ns': run['end_ns'] - max(r['driver_completion_ns'] for r in rows),
        'after_last_archive_completion_ns': run['end_ns'] - max(r['archive_completion_ns'] for r in rows),
        'last_reference_archive_completion_ns': last_reference_archive,
        'last_reference_archive_to_base_start_ns': base['start_relative_ns'] - last_reference_archive,
        'base_archive_to_first_family_start_ns': family_start - base['archive_completion_relative_ns'],
        'partition_windows_ns': {
            'shared_start_to_first_driver': first,
            'first_driver_to_base_start': base['start_relative_ns'] - first,
            'base_start_to_first_family_start': family_start - base['start_relative_ns'],
            'first_family_start_to_master_end': run['master_elapsed_ns'] - family_start,
        },
        'recorded_driver_count_duration_ns': driver_hist,
        'recorded_post_driver_interval_count_duration_ns': post_hist,
        'recorded_driver_interval_union_ns': driver_covered,
        'recorded_post_driver_interval_union_ns': post_covered,
        'recorded_driver_and_post_driver_interval_overlap_ns': both,
        'uncovered_by_either_recorded_window_ns': run['master_elapsed_ns'] - either,
        'archive_completion_order': [r['phase'] for r in sorted(rows, key=lambda r: r['archive_completion_ns'])],
        'total_archive_bytes': sum(r['archive_bytes'] for r in rows),
        'total_archive_members': sum(r['archive_members'] for r in rows),
    }
    assert sum(summary['partition_windows_ns'].values()) == run['master_elapsed_ns']
    return summary


for run in runs.values():
    run['summary'] = intervals(run)

phase_comparison = []
for i, source in enumerate(source_rows):
    metrics = {label: {k: run['phases'][i][k] for k in
                      ('start_relative_ns', 'driver_completion_relative_ns',
                       'archive_completion_relative_ns', 'driver_recorded_interval_ns',
                       'driver_to_archive_completion_ns', 'archive_bytes')}
               for label, run in runs.items()}
    phase_comparison.append({
        'index': i, 'phase': source['id'], 'nodes': source['node_count'], 'runs': metrics,
        'new_minus_D67_driver_ns': metrics['F8b_ba51']['driver_recorded_interval_ns'] - metrics['D67']['driver_recorded_interval_ns'],
        'new_minus_D67_post_driver_ns': metrics['F8b_ba51']['driver_to_archive_completion_ns'] - metrics['D67']['driver_to_archive_completion_ns'],
        'new_minus_F31d_driver_ns': metrics['F8b_ba51']['driver_recorded_interval_ns'] - metrics['F31d']['driver_recorded_interval_ns'],
        'new_minus_F31d_post_driver_ns': metrics['F8b_ba51']['driver_to_archive_completion_ns'] - metrics['F31d']['driver_to_archive_completion_ns'],
    })

before = new_report['hardware_before_cold']
after = new_report['hardware_after_cold']
job_paths = [p for p in before['files'] if p.endswith('ba51.service/cpu.stat')]
assert len(job_paths) == 1
cpu_path = job_paths[0]
job_dir = cpu_path.rsplit('/', 1)[0]
cpu_stat = lambda x: {line.split()[0]: int(line.split()[1]) for line in x.splitlines()}
old_stat, new_stat = [cpu_stat(s['files'][cpu_path]) for s in (before, after)]
stat_delta = {k: new_stat[k] - old_stat[k] for k in old_stat}
assert stat_delta == new_readback['job_cgroup_cold_delta'] == new_report['cgroup_cpu_stat_delta'][cpu_path]
assert stat_delta['nr_throttled'] == stat_delta['throttled_usec'] == 0
assert before['affinity'] == after['affinity'] == new_readback['allowed_affinity'] == [2, 3, 4, 5]
assert before['files'][job_dir + '/cpu.max'].strip() == after['files'][job_dir + '/cpu.max'].strip() == '400000 100000'
assert int(before['files'][job_dir + '/memory.max']) == int(after['files'][job_dir + '/memory.max']) == 17179869184
commands = [c for c in new_report['commands'] if c['name'] == '04-complete-native-cold']
assert len(commands) == 1
command = commands[0]
assert command['wait4'] == new_readback['external_cold_observer_wait4']
assert command['observed_wall_ns'] == new_readback['external_cold_observer_wall_ns']
assert command['returncode'] == 0 and not command['timed_out'] and not command['automatic_retry']
assert '--stop-after-cold' in command['argv']
assert new_readback['nested_wall_ns'] == new_final['nested_wall_elapsed_ns'] == 83519818671
assert new_readback['native_cleanup_ns'] == new_final['cleanup_wall_elapsed_ns'] == 18360886
assert runs['F8b_ba51']['start_ns'] == new_readback['native_owner']['complete_words'][4]
resources = {
    'job': new_readback['job'], 'affinity_before_and_after': before['affinity'],
    'visible_cpu_count': before['cpu_count'], 'cpu_model': new_readback['cpu_model'],
    'job_cgroup': job_dir, 'cpu_max_before_and_after': '400000 100000',
    'memory_max_bytes_before_and_after': 17179869184,
    'resource_observations_affect_admission': False,
    'hardware_before_observed_unix_ns': before['observed_ns'],
    'hardware_after_observed_unix_ns': after['observed_ns'],
    'resource_sampling_window_ns': after['observed_ns'] - before['observed_ns'],
    'job_cpu_stat_before': old_stat, 'job_cpu_stat_after': new_stat, 'job_cpu_stat_delta': stat_delta,
    'external_observer_command_wall_ns': command['observed_wall_ns'],
    'external_observer_wait4': command['wait4'],
    'external_observer_wait4_user_plus_sys_seconds': command['wait4']['rusage']['ru_utime'] + command['wait4']['rusage']['ru_stime'],
    'wait4_scope': new_report['wait4_scope'],
    'native_owner_wall_ns': new_final['nested_wall_elapsed_ns'],
    'native_cleanup_wall_ns': new_final['cleanup_wall_elapsed_ns'],
    'final_report_wall_ns': new_final['wall_elapsed_ns'],
    'native_owner_start_to_master_end_ns': runs['F8b_ba51']['master_elapsed_ns'],
    'master_end_to_owner_cleanup_start_ns': new_final['nested_wall_elapsed_ns'] - runs['F8b_ba51']['master_elapsed_ns'],
    'budgets': dict(new_readback['budgets'], continuation_command_timeout_seconds=command['timeout_seconds']),
    'unknown_resource_paths': new_readback['resource_unknowns'],
    'limits': [
        'The job sampling window and external-observer wait4 window are different boundaries.',
        'The wait4 CPU total includes descendants reaped by the observer and is not isolated native-kernel or SHA work.',
        'Zero job-cgroup throttling delta does not prove absence of host contention, scheduler delay, or I/O waits.',
        'Do not apply these ba51 measurements retroactively to old successes or either original GitHub failure.',
        'The 540-second continuation command envelope is separate from unchanged native admission 180+3 and the chain observer 360.',
    ],
}

limitations = [
    'All three master receipts share the inherited owner start timestamp; their end is a scheduler sample before final receipt output.',
    'The driver-start record is sampled by the scheduler before phase preparation/fork, not a per-process CPU clock.',
    'Driver completion and archive completion are parent observations; archive start and exact final seal time are not recorded.',
    'Driver completion to archive completion includes queue, archive execution, and observation latency; those components cannot be separated here.',
    'Recorded phase interval sums overlap. They are not CPU seconds and cannot be subtracted from total cold wall time.',
    'Intervals outside the recorded driver/post-driver windows are not proof of idle CPU or removable overhead.',
    'Equal selected source objects and phase-plan bytes do not prove every actual executable and input of all three jobs is identical.',
    'Old/new journal and archive hashes and sizes are expected to differ for timing-bearing evidence; this comparison does not assert identical payloads.',
    'The local task reads small receipts/reports and source objects only; it does not fetch or independently reverify the remote ba51 lossless archives.',
    'Single uncontrolled executions do not establish a causal performance benefit of the SHA-stream binding or a scheduling change.',
    'The Runtime9e and Runtime7ae original common cold failures remain failures; their actual GitHub CPU/quota/memory/throttling remains unknown.',
    'Whole cold compiler qualification does not qualify installation, installed rebuild, MCP, or the whole native delivery.',
]
comparison = {
    'schema': 'hia.audit.ba51.three-original-master-timing-comparison.v1',
    'scope': 'Pure local read-only decoding and comparison of three retained successful master receipts; no author or product execution.',
    'native_executed': False, 'authors_executed': False, 'remote_requested': False,
    'product_modified': False, 'git_modified': False,
    'input_pins': list(inputs.values()),
    'analysis_source': {'path': str(Path(__file__).relative_to(ROOT)), 'bytes': Path(__file__).stat().st_size, 'sha256': sha(Path(__file__).read_bytes())},
    'checks': {
        'all_three_11648_byte_receipts_fully_decoded': True,
        'all_headers_and_reserved_fields_validated': True,
        'all_60_phase_identities_nodes_plan_lengths_and_SHA_match_verified_exact_source': True,
        'old_receipts_match_entire_previously_decoded_fields': True,
        'new_receipt_matches_all_new_final_and_qualification_phase_hashes': True,
        'all_60_plan_objects_same_in_three_exact_commits': True,
        'seven_selected_author_generated_source_objects_same_in_three_exact_commits': True,
        'native_180_and_cleanup_3_and_scheduler_2_1_2_4_preserved': True,
        'all_inputs_unchanged_at_end': True,
    },
    'layout': {
        'author': 'tools/generate_hia_cold_master.py', 'source_commit': REFS['F8b_ba51'],
        'author_sha256': '05e4480577ce1c856f3e292b5bc77e1e04cdc7614f4e80d11649b9d0920c54c3',
        'header_bytes': 128, 'phase_bytes': 192,
        'header_u64_offsets': {'magic': 0, 'phase_count': 8, 'inherited_owner_start': 16, 'master_end_sample': 24,
            'phase_peak': 32, 'archive_peak': 40, 'pending_peak': 48, 'unsealed_peak': 56,
            'base_index': 64, 'root_count': 72, 'bindings': 80, 'master_pid': 88, 'master_parent_pid': 96},
        'phase_offsets': {'index': 0, 'kind': 8, 'family': 16, 'label': 24, 'nodes': 32, 'plan_bytes': 40,
            'driver_start_recorded': 48, 'driver_completion_recorded': 56, 'archive_completion_recorded': 64,
            'archive_bytes': 72, 'archive_members': 80, 'reserved_zero': 88,
            'plan_SHA256': 96, 'journal_SHA256': 128, 'archive_SHA256': 160},
        'source_locations': {'sample_clock': 'scheduler phases 300-302', 'record_driver_start': 'phase 408 before fork in phase 409',
                             'record_completions': 'phase 302', 'receipt_encoding': 'complete phase 900, author lines 858-905'},
    },
    'source_comparison': source_comparison, 'plan_source_comparison': plan_source_comparison,
    'runs': runs, 'phase_comparison': phase_comparison,
    'resources_ba51': resources,
    'patch_relation': {
        'F8b_parent': parent, 'F8b_changed_paths': delta,
        'chain_source': {'path': 'tools/hia_native_cold_chain.py', 'bytes': len(chain), 'sha256': sha(chain)},
        'stop_after_cold_used': True,
        'post_bootstrap_not_executed_by_this_command': True,
        'source_basis': 'The stop_after_cold return at lines 510-516 precedes the post-bootstrap invocation at 518-520.',
        'causal_performance_improvement_proven': False,
    },
    'qualification_scope': {'whole_cold_compiler': True, 'whole_native_delivery': False,
                            'installed_whole_source_rebuild': False, 'new_GitHub_common_PASS': False},
    'prior_failure_context': {
        'basis': 'Prior retained readback findings; not newly replayed or redecoded in this small task.',
        'Runtime9e': {'run': 47412421372, 'job': 145319190595, 'native_qualification_limit_seconds': 180, 'status': 'FAIL_TIMEOUT'},
        'Runtime7ae': {'run': 47426049987, 'job': 145366722020, 'native_qualification_limit_seconds': 180, 'status': 'FAIL_TIMEOUT'},
        'actual_GitHub_cpu_quota_memory_and_throttling': 'unknown',
    },
    'limitations': limitations,
}

seconds = lambda n: f'{n / 1_000_000_000:.9f}'
labels = ['F31d', 'D67', 'F8b_ba51']
lines = [
    '# ba51 与两次既有成功 cold 的原主控收据比较', '',
    '本次只读取三份各 11,648 字节的原主控收据、现有小报告与精确 Git 源码对象。没有执行作者或产品，没有重跑 cold，没有远程请求，也没有读取新一轮大 journal。', '',
    '**结论：exact F8b 的 ba51 是一次新的完整 cold compiler PASS；它在原 180+3 秒预算和 2/1/2/4 调度上限下，完成相同的 60 阶段、479,882 节点。此次主控收据区间为 83.513746567 秒，外层 native owner 区间为 83.519818671 秒，随后 cleanup 为 18.360886 毫秒。该结果没有证明 SHA-stream binding 导致加速，也没有改变两次原 GitHub common FAIL 或 whole native delivery 尚未通过的状态。**', '',
    '## 证据与可比范围', '',
    '三份原收据均按 exact F31d/F8b 共用的 HIAQMR01 布局完整解码：128 字节头部、60 个 192 字节阶段记录。所有保留字为零；阶段索引、kind/family/label、节点数、plan 长度与 SHA 均匹配既有精确源码。新收据全部 plan/journal/archive SHA 与新 final-cold 和 qualification 原报告一致，归档长度也逐项一致。旧收据重新解出的每个既有字段与已保存的完整旧解码一致。', '',
    '三版的 60 个 plan Git 对象完全相同。七项已核核心源码对象——master/archive/driver 三个作者、三个生成的 .hepta 文件以及 toolchain build 作者——也完全相同。完整对象、字节数和 SHA 见 JSON。这些相等域支持比较同一阶段计划的时点，但不能据此宣称三个运行的全部实际工具字节、运行输入或环境均相同。', '',
    '| 原收据 | 字节数 | SHA-256 |', '|---|---:|---|',
]
for label in labels:
    pin = runs[label]['raw']
    lines.append(f"| {label} | {pin['bytes']} | `{pin['sha256']}` |")
lines += ['', '## 时间口径', '',
    '头部 +16 为从请求继承的 owner 起点，新原件也与 owner 收据起点逐值相等；+24 为主控完成时的调度器采样，发生在最终收据写出之前。因此下表主控区间不是一个单独 master 进程的 CPU 时间。', '',
    '每阶段 +48 的 driver 起点取自准备/fork 前的调度器采样；+56 和 +64 分别是父进程观察到 driver、archive 完成时的记录。源码未记录 archive 开始时间和最终 seal 的精确时刻。`driver 完成→archive 完成`包含排队、归档执行及观察延迟，不能拆成这些部分。多个阶段重叠，区间总和不能当 CPU，不能从 cold 总 wall 中直接扣除。', '',
    '## 三次成功的同口径摘要', '',
    '以下单位均为秒，起点均为各自收据中的共享 owner 起点。', '',
    '| 指标 | F31d | D67 | F8b ba51 |', '|---|---:|---:|---:|',
]
summary_fields = [
    ('主控收据区间', 'master_elapsed_ns'), ('首 driver 起点', 'first_phase_start_ns'),
    ('base 起点', 'base_start_ns'), ('首 qualification family 起点', 'first_family_start_ns'),
    ('首 chain 起点', 'first_chain_start_ns'), ('driver 记录区间总和（重叠）', 'sum_driver_recorded_intervals_ns'),
    ('driver 完成→archive 完成总和（重叠）', 'sum_driver_to_archive_completion_ns'),
    ('最后 driver 完成→主控结束', 'after_last_driver_completion_ns'),
    ('最后 archive 完成→主控结束', 'after_last_archive_completion_ns'),
    ('driver 与归档完成前区间同时存在的时间', 'recorded_driver_and_post_driver_interval_overlap_ns'),
]
for name, key in summary_fields:
    lines.append('| ' + name + ' | ' + ' | '.join(seconds(runs[label]['summary'][key]) for label in labels) + ' |')
lines += ['', '归档与后续 driver 的重叠在三份原件中都已存在，不能把已有重叠描述为新优化。上表的重叠依据记录区间集合交集计算；它没有测到 archive CPU 实际开始、队列独占时间或父验收单独成本。', '',
    '按阶段边界分割主控区间，可得到不重叠的四段。这只描述进度，不能把段内时间归因于某个函数或补丁。', '',
    '| 进度窗口 | F31d | D67 | F8b ba51 |', '|---|---:|---:|---:|',
]
for name, key in [('共享起点→首 driver', 'shared_start_to_first_driver'),
                  ('首 driver→base 起点', 'first_driver_to_base_start'),
                  ('base 起点→首 family', 'base_start_to_first_family_start'),
                  ('首 family→主控结束', 'first_family_start_to_master_end')]:
    lines.append('| ' + name + ' | ' + ' | '.join(seconds(runs[label]['summary']['partition_windows_ns'][key]) for label in labels) + ' |')
new_summary = runs['F8b_ba51']['summary']
d67_summary = runs['D67']['summary']
lines += ['',
    f"ba51 相比 D67 的主控区间少 {seconds(d67_summary['master_elapsed_ns'] - new_summary['master_elapsed_ns'])} 秒；base 起点反而晚 {seconds(new_summary['base_start_ns'] - d67_summary['base_start_ns'])} 秒。这组非均匀差异本身不能证明统一的源码提速。三次不是受控配对性能实验。", '',
    '## ba51 实际资源与采样窗口', '',
    '| 项目 | 原记录 | 范围 |', '|---|---|---|',
    '| CPU 亲和性 | 2、3、4、5 | cold 前后相同；32 是可见 CPU 数，不代表获准使用全部 32 个 |',
    '| job cpu.max | `400000 100000` | 实际 ba51 job cgroup；每周期最多四个 CPU 的时间额度 |',
    '| job memory.max | 17,179,869,184 字节（16 GiB） | cold 前后相同 |',
    '| CPU 型号 | AMD RYZEN AI MAX+ 395 w/ Radeon 8060S | ba51 资源原记录 |',
    f"| cpu.stat 采样窗口 | {seconds(resources['resource_sampling_window_ns'])} 秒 | cold 前后外部采样 |",
    '| job 节流增量 | nr_throttled = 0；throttled_usec = 0 | 仅此 job 的该窗口；不排除主机竞争、调度等待或 I/O 等待 |',
    '| job CPU 计数增量 | usage 210.628277 秒；user 185.546210 秒；system 25.082067 秒 | job cgroup 采样范围 |',
    '| 外部 observer wait4 | user 189.855785 秒；system 17.921921 秒；合计 207.777706 秒 | 原外 observer 及其已回收子树；不是单个内核或 SHA 代码的 CPU |',
    '| 外部 observer wall | 100.537218845 秒 | 与该 wait4 对应的外部命令窗口 |',
    '| final 报告 wall | 98.450278594 秒 | final 报告自身窗口；不同于外部命令和内层 owner |',
    '| native owner / cleanup | 83.519818671 秒 / 0.018360886 秒 | admission 仍为 180+3 秒 |',
    '| 外围期限 | 原 chain observer 360 秒；continuation 命令 envelope 540 秒 | 均不能替换 native admission 的 180+3 秒 |', '',
    '两个 CPU 统计来自不同边界，不要求 user/system 明细相等，也不应拿 207.777706 秒除以内层 83.519818671 秒来声称 native 实际核数。资源观测不参与 admission。原始报告中根/部分祖先 cgroup 路径和 cpuset 文件的不可读项仍完整保留在 JSON；实际 job 的已读值不抹掉这些 unknown。', '',
    '## 为什么不能归因 SHA-stream binding', '',
    'F8b 的直接父提交就是 F31d。该次五个变更文件属于 collection source-bootstrap author/plan/recipe 与支持元数据；上述七个 cold 核心源码对象和全部 cold phase plan 未变。实际命令使用 `--stop-after-cold`，chain 源码在 post-bootstrap 命令之前返回。因此本次没有执行修改后的 post-bootstrap 构造阶段。更快的单次 wall 不构成该 SHA-stream binding 对 cold 的因果收益证据。', '',
    '原 Runtime9e run 47412421372 / job 145319190595 与 Runtime7ae run 47426049987 / job 145366722020 的 common cold 在原 180 秒期限失败；此处保留原结论。本次 ba51 的资源数值不回填到这两个 GitHub runner。两者的实际 CPU 配额、内存与节流仍 unknown，也未用一次新 PASS 替换两次 FAIL。', '',
    '新结果只闭合此次精确源码的完整 cold compiler gate。安装、安装后整源码重建、MCP 接入和 whole native delivery 仍各有独立 gate。本报告没有作这些 PASS 声明。', '',
    '## 全部 60 阶段记录区间', '',
    '下表每格为 `driver 记录区间 / driver 完成→archive 完成`，单位秒。完整起点、终点、plan/journal/archive SHA、归档长度、来源 pins 和所有差值保存在同目录 master-timing-comparison.json。', '',
    '| ID | 阶段 | 节点 | F31d | D67 | F8b ba51 |', '|---:|---|---:|---:|---:|---:|',
]
for row in phase_comparison:
    cells = [f"{seconds(row['runs'][label]['driver_recorded_interval_ns'])} / {seconds(row['runs'][label]['driver_to_archive_completion_ns'])}" for label in labels]
    lines.append(f"| {row['index']} | {row['phase']} | {row['nodes']} | " + ' | '.join(cells) + ' |')
lines += ['', '## 只读校验与交付边界', '',
    '分析脚本会重新核对三份原收据全 SHA、全部字段、既有解码、精确 Git 对象关系、两份新报告的所有阶段 SHA/长度以及资源记录；写出结果前再次全 SHA 核对所有已读本地输入保持不变。仅写本次派生脚本/JSON/说明，不修改原件或仓库。没有解码 ba51 的远端 lossless archives；该 gate 的原检查和 retained 原报告由独立读回记录绑定。本小任务到此完成，不增加新 journal 提取或产品执行。', '']

for relative, pin in inputs.items():
    raw = (ROOT / relative).read_bytes()
    assert len(raw) == pin['bytes'] and sha(raw) == pin['sha256'], relative

json_path = OUT / 'master-timing-comparison.json'
md_path = OUT / 'MASTER_TIMING_COMPARISON.md'
json_path.write_text(json.dumps(comparison, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
md_path.write_text('\n'.join(lines))
for path in (Path(__file__), json_path, md_path):
    raw = path.read_bytes()
    print(json.dumps({'path': str(path.relative_to(ROOT)), 'bytes': len(raw), 'sha256': sha(raw)}, ensure_ascii=False))
print(json.dumps({'verified': comparison['checks'], 'summaries': {k: v['summary'] for k, v in runs.items()}}, ensure_ascii=False))
