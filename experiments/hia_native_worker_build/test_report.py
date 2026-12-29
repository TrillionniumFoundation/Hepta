"""Account for exact original IDs, observed HIA routes and the installed consumer."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def need(predicate, description):
    if not predicate:
        raise ValueError(description)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def tests(path):
    text = path.read_text()
    ids = re.findall(r'^test_\w+ \((tests\..+?)\) \.\.\. ok$', text, re.MULTILINE)
    need(text.strip().endswith('OK') and len(ids) == len(set(ids))
         and re.search(r'Ran ' + str(len(ids)) + r' tests in ', text), path.name)
    return set(ids)


def fingerprint(ids):
    return sha256(('\n'.join(sorted(ids))+'\n').encode()).hexdigest()


def main(work):
    cold = read(work / 'cold1.json')
    qualification = pin(work / 'cold1.json')
    need(cold['status'] == 'COLD_SELFHOST_REPLAY_PASS' and len(cold['checks']) == 11
         and all(v is True for v in cold['checks'].values())
         and type(cold.get('wall_elapsed_ns')) is int and 0 < cold['wall_elapsed_ns'] < 180_000_000_000 and cold['qualification_wall_limit_seconds'] == 180,
         'cold admission')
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
    groups, ids, exercised = {}, set(), set()
    for group, label, total, replayed in (('reg', 'reg', 100, 0), ('worker', 'worker', 77, 68),
            ('effects', 'effects4', 59, 47), ('ledger', 'ledger', 61, 25), ('agent', 'agent', 41, 25),
            ('integration', 'integration2', 13, 13)):
        original_ids = tests(work / (label + '.err'))
        need(not ids.intersection(original_ids) and len(original_ids) == total, group)
        ids.update(original_ids)
        entry = groups[group] = {'original': total, 'ids_sha256': fingerprint(original_ids),
                                 'selected_replay': replayed}
        if replayed:
            replay = 'replay-' + (group if group == 'integration' else label)
            selected_ids = tests(work / (replay + '.err'))
            expected = {case for case in original_ids if 'Native' in case.rsplit('.', 2)[1]}
            evidence['replay-' + group] = work / (replay + '.json')
            proof = read(evidence['replay-' + group])
            need(selected_ids == expected and len(selected_ids) == replayed == proof['tests']
                 and proof['cold_report_sha256'] == qualification and proof['status'] == 'PASS'
                 and not proof['production_activated'] and proof['group'] == group, 'replay ' + group)
            if group == 'agent':
                need(len(proof['independent_fixture_matches']) == 5, 'missing independent B2 evidence')
            exercised.update(proof['selected'])
            entry['replayed_ids_sha256'] = fingerprint(selected_ids)
    # The owner tests select through the original fixture environment at
    # import time. Run them in fresh interpreters on each ledger route.
    role = 'owned_lease_transition'
    owner_ids = tests(work / 'transition-ordinary.err')
    need(len(owner_ids) == 21 and not ids.intersection(owner_ids), 'owner test coverage')
    for path in ('transition-selected', 'owners-ordinary', 'owners-selected'):
        need(tests(work / (path + '.err')) == owner_ids, 'changed owner test inventory')
    for route in ('ordinary', 'selected'):
        for key in (role, 'slot_ledger'):
            directory = work / (route + '-' + key)
            need(all(pin(directory / path) == value['sha256'] for path, value in original[key].items()),
                 'owner product changed ' + key)
    ids.update(owner_ids)
    groups['transition'] = {'original': 21, 'ids_sha256': fingerprint(owner_ids),
                            'selected_replay': 21, 'replayed_ids_sha256': fingerprint(owner_ids)}
    need(exercised == set(original) - {role} and len(ids) == 372, 'not all profiles exercised')
    print(json.dumps({'schema': 'hepta.hia.native-worker-evidence.v1', 'status': 'PASS',
        'cold_report_sha256': qualification, 'cold_checks': 11, 'cold_wall_ns': cold['wall_elapsed_ns'],
        'original_tests': len(ids), 'selected_replays': sum(row['selected_replay'] for row in groups.values()),
        'combined_ledger_transition_runs': 42, 'test_groups': groups, 'identity_files': sum(len(rows) for rows in original.values()),
        'sealed_commands': sum(p['sealed_children'] for p in profiles.values()),
        'rejections': len(control['refused']), 'bounds': len(bounds['cases']),
        'installed_selections': len(operator['selections']), 'operator_refusals': len(operator['refusals']),
        'reports': {name: pin(path) for name, path in evidence.items()}, 'production_activated': False,
        'hosted_authority_and_publication': True, 'whole_toolchain_native': False,
        'scope': 'All listed gates on the selected interpreters. Other SQLite builds require separate qualification.'},
        sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
