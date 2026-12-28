"""Compare the native slot records from the Rust controller and the Linux Worker."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from check_cross_4a import check, encoded, private_checks, public_checks


def read(name):
    return json.loads((ROOT / name).read_bytes())


def pin(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def verify(controller, receipts, linux):
    reference, ledger = read('cross_4a.json'), read('cross_4a_receipts.json')
    public_checks(reference, ledger)
    check(controller['production'] is False and linux['production_deployed'] is False and
          linux['authority_granted'] is False and linux['independent_snapshot_equal'] is True and
          linux['sources'] == reference['sources'], 'scope')
    check(controller['config_sha256'] == linux['config_sha256'] and
          controller['trial_sha256'] == receipts['trial_sha256'] and
          controller['controller_sha256'] == reference['controller_sha256'] and
          controller['catalog_sha256'] == reference['catalog_sha256'] and
          receipts['profile_sha256'] == linux['worker_profile_sha256'], 'identity')
    check(receipts['unchanged_inventory'] is True and receipts['first_five_raw_receipts_match'] is True
          and receipts['restored_baseline'] is True, 'restart or baseline')
    for field in ['tool_counts', 'status_counts', 'initial_adoption', 'rollback', 'terminal_job_count']:
        check(ledger[field] == receipts[field], field)
    rows = receipts['ordered_reports']
    check(len(rows) == controller['unchanged_owner_count'] == controller['scripted_v2_calls'] == 42
          and controller['scripted_v2_tool_count'] == 12
          and linux['outcomes'] == receipts['status_counts'], 'job coverage')
    check([(row['tool'], row['status']) for row in rows] ==
          [(row['tool'], row['status']) for row in ledger['ordered_reports']], 'call order')
    reports = sorted(row['report_sha256'] for row in rows)
    check(len(set(reports)) == 42 and all(pin(x) for x in reports)
          and sha256(encoded(reports)).hexdigest() == linux['worker_receipts_sha256'], 'retained jobs')
    check(controller['replayed'] == [
        dict(tool=rows[i]['tool'], report_sha256=rows[i]['report_sha256']) for i in (2, 7, 22, 24, 41)],
        'replay inventory')
    check(linux['native_slot_report_sha256'] == rows[-1]['report_sha256'] and
          linux['restored'] == receipts['rollback'] and linux['tool'] == rows[-1]['tool'] and
          [linux['journal_ordinal'], linux['journal_stage'], linux['journal_action'],
           linux['ledger_opcode']] == [13, 5, 1, 2], 'native provenance')
    check(set(linux['verified_components']) == {'journal', 'slot_ledger'}, 'missing native owner')
    for component in linux['verified_components'].values():
        check(set(component) == {'image_sha256', 'manifest_sha256', 'source_sha256'}
              and all(pin(value) for value in component.values()), 'component identity')
    for field in ('cold_report_sha256', 'compiler_sha256', 'native_helpers_sha256',
                  'ledger_receipt_sha256', 'candidate_sha256', 'source_pair_sha256'):
        check(pin(linux[field]), field)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private-root', type=Path)
    args = p.parse_args()
    controller = read('native_slots_controller.json')
    receipts = read('native_slots_receipts.json')
    linux = read('native_slots_worker.json')
    verify(controller, receipts, linux)
    if args.private_root:
        private_checks(args.private_root, controller, receipts)
        profile = json.loads((args.private_root / 'runtime-hosted.json').read_bytes())['hia_worker']
        check(profile['native_helpers_sha256'] == linux['native_helpers_sha256'], 'helper selection')
        trial = json.loads((args.private_root / 'trial4.json').read_bytes())
        observed = trial['calls'][-1]['response']['result']['native_observation']
        for role, pins in linux['verified_components'].items():
            check(all(observed[role][k] == value for k, value in pins.items()), 'original component')
        check(observed['slot_ledger']['receipt_sha256'] == linux['ledger_receipt_sha256'],
              'original ledger receipt')
    print(json.dumps(dict(public_consistency=True, controller_logs_checked=args.private_root is not None)))


if __name__ == '__main__':
    main()
