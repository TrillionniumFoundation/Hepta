"""Check the fresh two-host campaign after fixing summary serialization."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from native_lease_check import observe, private
from matrix_terminals import digest, require


def read(name):
    return json.loads((ROOT / name).read_bytes())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--private-root', type=Path)
    args = parser.parse_args()
    first = read('native_lease_controller.json')
    controller = read('lease_repeat_controller.json')
    worker = read('lease_repeat_worker.json')
    observe(controller, worker, read('native_slots_worker.json'))
    for key in ('config_sha256', 'profile_sha256', 'receipts_sha256', 'trial_sha256', 'journal_sha256'):
        require(controller[key] != first[key], key + ' reused')
    for key in ('controller_sha256', 'native_helpers_sha256', 'sources', 'observed_invocations'):
        require(controller[key] == first[key], key + ' changed')
    require(type(controller['elapsed_ns']) is int and controller['elapsed_ns'] > 0 and
            'summary_reconstructed_from_original_records' not in controller, 'independent direct summary')
    require(digest((ROOT / 'native_lease_driver.py').read_bytes()) ==
            '2b65051cb062e1f07eac4a7d93ea5d48e616522e93a40b199076b108ed8d0c01', 'driver identity')
    if args.private_root:
        private(args.private_root, controller)
        require(digest((args.private_root / 'native_lease_driver.py').read_bytes()) ==
                digest((ROOT / 'native_lease_driver.py').read_bytes()), 'original driver identity')
    print(json.dumps(dict(public_consistency=True, controller_logs_checked=args.private_root is not None)))
