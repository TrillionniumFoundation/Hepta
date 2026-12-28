"""Compare the Mac controller's lease trial to the Linux terminal inventory."""
import argparse
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from matrix_terminals import digest, require, wire


def observe(controller, linux, source):
    for key in ['native_helpers_sha256', 'source_pair_sha256']:
        require(linux[key] == source[key], 'source pair')
    for key in ['config_sha256', 'profile_sha256', 'receipts_sha256', 'native_helpers_sha256', 'snapshots']:
        require(wire(controller[key]) == wire(linux[key]), 'two independent observations')
    require(controller['sources'] == source['sources'] and controller['production'] is False
            and controller['unchanged_owner_inventory'] is True and
            controller['owner_count'] == linux['terminal_jobs'] == 46 and
            linux['outcomes'] == {'completed': 45, 'rejected': 1}, 'terminal state')
    require(controller['tool_counts'] == json.loads(
        (ROOT / 'native_slots_receipts.json').read_bytes())['tool_counts'], 'scripted calls')
    require(controller['conflict'] == 'HIA_OWNER_UNAVAILABLE' and
            controller['replayed_snapshots_after_restart'] == 4 and
            controller['release_count'] == 2 and controller['release_refusal'] == 'E_HIA_LEASE',
            'conflict, replay or release')
    cases = {'missing': (False, '0', '0', 0), 'held': (True, '1', '1', 1),
             'restored': (True, '0', '2', 1), 'released': (True, '0', '2', 0)}
    require(set(controller['snapshots']) == set(cases), 'snapshots')
    for name, (present, generation, epoch, count) in cases.items():
        row = controller['snapshots'][name]
        require(row['present'] is present and row['version'] == dict(generation=generation, epoch=epoch)
                and type(row['held']) is int and row['held'] == count and
                all(re.fullmatch('[a-f0-9]{64}', row[k]) for k in ('ledger', 'journal')), name)
    require(wire(controller['observed_invocations']) == wire({
        name: dict(generation=generation, termination_confirmed=True, values=[16])
        for name, generation in [('before', '1'), ('retained', '1'), ('following', '0')]}),
        'invocations')


def private(root, controller):
    for name, key in [('lease-trial.json', 'trial_sha256'), ('lease-journal.jsonl', 'journal_sha256'),
                      ('runtime-config.json', 'config_sha256'),
                      ('fast-target/debug/hepta-runtime', 'controller_sha256')]:
        require(digest((root / name).read_bytes()) == controller[key], name)
    trial = json.loads((root / 'lease-trial.json').read_bytes())
    profile = json.loads((root / 'runtime-config.json').read_bytes())['hia_worker']
    pin = digest(wire(profile))
    require(pin == controller['profile_sha256'], 'profile')
    files = []
    for row in [*trial['calls'], *[dict(tool='hia_slot_status', **s) for s in trial['observations'].values()]]:
        req = dict(schema='hia-agent-worker-request-v1', profile_sha256=pin,
                   tool=row['tool'], arguments=row['arguments'], catalog_sha256=profile['catalog_sha256'])
        key = digest(wire(req))
        raw = (root / 'retained' / (key + '.json')).read_bytes()
        report = json.loads(raw)
        require(report['complete'] is True and report['request_sha256'] == key and
                report['profile_sha256'] == pin and report['response'] == row['response'] and
                report['tool'] == row['tool'], 'retained raw response')
        files.append(digest(raw))
    require(len(files) == len(set(files)) == 46 and
            digest(wire(sorted(files))) == controller['receipts_sha256'], 'retained inventory')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private-root', type=Path)
    args = p.parse_args()
    c, w, source = [json.loads((ROOT / name).read_bytes()) for name in
                    ('native_lease_controller.json', 'native_lease_worker.json', 'native_slots_worker.json')]
    observe(c, w, source)
    if args.private_root:
        private(args.private_root, c)
    print(json.dumps(dict(public_consistency=True, controller_logs_checked=args.private_root is not None)))
