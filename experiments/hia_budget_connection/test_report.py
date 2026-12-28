"""Verify both SQLite environments, the original gates and unchanged product bytes."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_worker_build.test_report import tests, fingerprint, need, pin, read
from experiments.hia_native_worker_build.audit import inputs, ORIGINAL

BASE = 'tests.test_hia_execution_budget_native.ExecutionBudgetNativeTests.test_'
NEW = {BASE + method for method in (
    'closed_handles_fail_before_start_on_owner_and_other_threads',
    'close_before_commit_leaves_no_owner_on_either_connection',
    'preexisting_transaction_on_either_connection_survives_claim_refusal')}
HISTORICAL = '1a12f18ade85ab1fbc5354e169a3dd30cb893af85f424bb88d55a4873e8eab07'
HISTORICAL_SELECTED = '52779b66de630256d0f9e182c9abe99e06311309811c3757845215a71162a762'


def main(work, replay_root):
    compiler, cold, options = inputs(work)
    profiles, evidence = {}, {}
    probes = [json.loads(row) for row in (work / 'probe.jsonl').read_text().splitlines()]
    need(len(probes) == 4, 'incomplete microprobe')
    for role in ('execution_budget', 'retirement_state'):
        for path, identity in ORIGINAL[role].items():
            left = work / ('ordinary-' + role) / path
            right = work / ('selected-' + role) / path
            need(left.read_bytes() == right.read_bytes() and pin(left) == identity['sha256'], 'historical bytes')
        proof = read(work / ('selected-' + role) / 'native-pack/receipt.json')
        need(proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and not proof['hosted_manifest_fallback'] and not proof['python_compiler_children_started'],
             'selection')
    for version in ('312', '314'):
        source = work / ('effects' + version + '.err')
        replay = replay_root / ('replay-effects' + version + '.err')
        original, selected = tests(source), tests(replay)
        need(NEW <= selected <= original and len(original) == 59 and len(selected) == 47
             and fingerprint(original - NEW) == HISTORICAL
             and fingerprint(selected - NEW) == HISTORICAL_SELECTED, 'different original gates')
        repeated_file = work / ('verified' + version + '.json')
        track_file = replay_root / ('replay-effects' + version + '.json')
        repeated, track = read(repeated_file), read(track_file)
        need(repeated['status'] == track['status'] == 'PASS'
             and repeated['cold_report_sha256'] == track['cold_report_sha256'] == pin(cold)
             and track['tests'] == 47 and not track['production_activated']
             and set(track['selected']) == {'execution_budget', 'retirement_state'}
             and 'agent-journal' in track['candidate_roles'], 'missing consumer')
        need([row['source_builder_selected'] for row in repeated['observations']] == [False, True]
             and all(row['tests'] == 8 and row['manifest_sha256'] == ORIGINAL['execution_budget']['manifest.json']['sha256']
                     for row in repeated['observations']), 'incomplete contention')
        identity = (repeated['python'], repeated['sqlite'])
        need(''.join(identity[0].split('.')[:2]) == version, 'wrong Python runtime')
        rows = {p['probe']: p for p in probes if (p['python'], p['sqlite']) == identity}
        need(set(rows) == {'cursor', 'legacy'} and all(p['closed_refused'] for p in rows.values())
             and not rows['cursor']['blocked_at_5s'] and rows['cursor']['ordinary_rows'] == 1, 'failed cursor check')
        profiles[identity[1]] = {'python': identity[0], 'original_tests': len(original),
            'historical_tests': len(original - NEW), 'selected_replays': len(selected),
            'contention_repeats': 16, 'ids_sha256': fingerprint(original),
            'selected_ids_sha256': fingerprint(selected), 'legacy_probe_blocked': rows['legacy']['blocked_at_5s']}
        evidence[repeated_file.name] = pin(repeated_file)
        evidence[track_file.name] = pin(track_file)
    need(len(profiles) == 2, 'distinct SQLite versions required')
    evidence['probe.jsonl'] = pin(work / 'probe.jsonl')
    print(json.dumps({'status': 'PASS', 'schema': 'hepta.hia.budget-connection-qualification.v1',
                      'cold_report_sha256': pin(cold), 'cold_checks': 11, 'cold_wall_ns': read(cold)['wall_elapsed_ns'],
                      'compiler_sha256': pin(compiler), 'profiles': profiles, 'reports': evidence,
                      'tests_per_interpreter': 59, 'selected_replays_per_interpreter': 47,
                      'new_test_methods': sorted(NEW), 'production_activated': False,
                      'transaction_limits_changed': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve(strict=True)
    main(root, Path(sys.argv[2]).resolve(strict=True) if len(sys.argv) > 2 else root)
