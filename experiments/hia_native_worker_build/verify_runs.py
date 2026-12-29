"""Verify the archived reports without depending on live worker credentials or logs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def need(predicate, description):
    if not predicate:
        raise ValueError(description)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


ROOT = Path(__file__).resolve().parent
RUNS = {
    "67e4f77": "758feaa4e9ab7f6de9692e624d9e02f68f24c9a322eec92fd7a5407d3086079a",
}
GROUPS = dict(reg=(100, 0), worker=(77, 68), effects=(59, 47), ledger=(61, 25),
              agent=(41, 25), integration=(13, 13), transition=(21, 21))


def check(work, expected):
    need(pin(work / 'tests.json') == expected, 'test record')
    summary = read(work / 'tests.json')
    need(summary['schema'] == 'hepta.hia.native-worker-evidence.v1'
         and summary['status'] == 'PASS' and summary['cold_checks'] == 11
         and 0 < summary['cold_wall_ns'] < 180_000_000_000
         and summary['hosted_authority_and_publication'] is True
         and summary['production_activated'] is summary['whole_toolchain_native'] is False,
         'qualification scope')
    qualification = summary['cold_report_sha256']
    roles = set(GROUPS) - {'reg', 'transition'}
    reports = {'audit', 'bounds', 'controls', 'operator'} | {'replay-' + k for k in roles}
    need(set(summary['reports']) == reports | {'original'}, 'report inventory')
    for name in reports | {'original'}:
        path = (ROOT if name == 'original' else work) / (name + '.json')
        need(pin(path) == summary['reports'][name], name)
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds', 'operator')}
    audit, control, bounds, operator = [read(path) for path in evidence.values()]
    evidence['original'] = Path(__file__).with_name('original.json')
    original = read(evidence['original'])
    profiles = audit['profiles']
    need(all(item['status'] == 'PASS' for item in (audit, control, bounds, operator))
         and audit['cold_report_sha256'] == operator['cold_report_sha256'] == qualification
         and not audit['compile_or_pack_fallback'] and not audit['production_activated']
         and audit['hosted_validation_and_publication'] and set(profiles) == set(original) and len(original) == 11,
         'wrong qualification')
    for name, rows in original.items():
        count = 19 if name == 'worker_report' else 10
        need(profiles[name]['sealed_children'] == count
             and profiles[name]['products'] == {key: row['sha256'] for key, row in rows.items()}
             and all(control['refused'][name + '-changed-' + str(i)]['starts'] == i for i in range(1, count+1)),
             'incomplete observation ' + name)
    need(len(control['refused']) == 451 and control['total_starts'] == 1949
         and sum(v['starts'] == 0 for v in control['refused'].values()) == 221
         and control['competitors_preserved'] and control['own_publications_withdrawn']
         and control['native_child_diagnostics_retained'], 'refusals')
    need(Counter(row['returncode'] for row in bounds['cases']) == {0: 47, 2: 120, 3: 12, 64: 12}
         and len({row['role'] for row in bounds['cases']}) == 12, 'native bounds')
    need(operator['installed_source_drift_refused'] and not operator['production_activated']
         and len(set(operator['selections'])) == 12 and len(set(operator['refusals'])) == 9, 'installed release')
    counts = dict(identity_files=sum(map(len, original.values())),
                  sealed_commands=sum(item['sealed_children'] for item in profiles.values()),
                  rejections=len(control['refused']), bounds=len(bounds['cases']),
                  installed_selections=len(operator['selections']), operator_refusals=len(operator['refusals']))
    need(all(summary[key] == value for key, value in counts.items()), 'report totals')
    groups = summary['test_groups']
    need({k: (v['original'], v['selected_replay']) for k, v in groups.items()} == GROUPS
         and sum(g[0] for g in GROUPS.values()) == summary['original_tests'] == 372
         and sum(g[1] for g in GROUPS.values()) == summary['selected_replays'] == 199
         and summary['combined_ledger_transition_runs'] == 42
         and groups['transition']['ids_sha256'] == groups['transition']['replayed_ids_sha256'],
         'coverage or managed ledger')
    used = {'owned_lease_transition'}
    for role in roles:
        proof = read(work / ('replay-' + role + '.json'))
        need(proof['status'] == 'PASS' and proof['production_activated'] is False
             and proof['group'] == role and proof['cold_report_sha256'] == qualification
             and proof['tests'] == GROUPS[role][1], role)
        if role == 'agent':
            need(len(proof['independent_fixture_matches']) == 5, 'independent builds')
        used.update(proof['selected'])
    need(used == set(original), 'profiles')
    print(work.name, 'passed', counts)


if __name__ == '__main__':
    for revision, digest in RUNS.items():
        check(ROOT / revision, digest)
