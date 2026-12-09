"""Register optional Apple sources above a separately sealed native package.

Only the manifest, full source inventory, explicit caller reader, new profile
and this successor's own profile binding may be written. No native contract,
authority, generation seal or preparation evidence is produced or rewritten.
"""
import argparse
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_apple_package_successor as successor
from tools.generate_hia_f7_package_successor import relation
from tests.hia_current_caller_input_profile import Capture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--previous-root', type=Path)
    parser.add_argument('--register', action='store_true')
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    successor.require(root == ROOT, 'run the author from the selected source root')
    successor.bound_predecessor()
    prior_root = args.previous_root.resolve(strict=True) if args.previous_root else None
    prior_capture = Capture(prior_root) if prior_root else None
    if prior_root:
        head = subprocess.check_output(['git', '--no-replace-objects', 'rev-parse', 'HEAD'],
                                       cwd=prior_root, text=True, timeout=30).strip()
        successor.require(head == successor.BASE_COMMIT, 'previous root is not the exact sealed base')
    previous = {}
    def old(name):
        if name not in previous:
            previous[name] = (prior_capture.read(name) if prior_capture else
                subprocess.check_output(['git', '--no-replace-objects', 'show',
                    successor.BASE_COMMIT + ':' + name], cwd=root, timeout=30))
        return previous[name]
    originals = {**successor.PREVIOUS_INPUTS, **successor.IMMUTABLE_GENERATION, **successor.DEFAULT_INPUTS}
    for name, expected in originals.items():
        successor.require(successor.pin(old(name)) == expected,
                          'complete sealed source predecessor differs: ' + name)
    selected_before = successor.previous.profile(old)
    successor.require(selected_before['status'] == 'native_contract_bound'
                      and successor.pin(successor.canonical(selected_before)) ==
                          successor.IMMUTABLE_GENERATION[successor.previous.PROFILE],
                      'Apple support requires its completed generation seal')
    expected_catalogs = successor.compose_catalogs(old)
    if args.register:
        initial = Capture(root)
        current = {name: initial.read(name) for name in expected_catalogs}
        successor.require(all(current[name] == old(name) for name in current)
                          or current == expected_catalogs,
                          'Apple source registration found a mixed or unreviewed catalog')
        for name, expected in {**successor.IMMUTABLE_GENERATION, **successor.DEFAULT_INPUTS,
                               **successor.PAYLOAD_PINS}.items():
            successor.require(successor.pin(initial.read(name)) == expected,
                              'immutable source changed before optional registration: ' + name)
        initial.verify()
        for name, raw in expected_catalogs.items():
            if current[name] != raw:
                (root / name).write_bytes(raw)
    capture = Capture(root)
    successor.validate_catalogs(capture.read, old)
    for name, expected in {**successor.IMMUTABLE_GENERATION, **successor.DEFAULT_INPUTS,
                           **successor.PAYLOAD_PINS}.items():
        successor.require(successor.pin(capture.read(name)) == expected,
                          'immutable source changed after optional registration: ' + name)
    rows = {name: relation(name, old(name), capture.read(name))
            for name in successor.PREVIOUS_INPUTS}
    selected = {
        'schema': 'hepta.hia.apple-optional-source-package-successor.v1',
        'status': 'source_support_bound', 'base_commit': successor.BASE_COMMIT,
        'source_relations': rows,
        'added_source_pins': {name: successor.pin(capture.read(name))
            for name in successor.ADDITIONAL_SUPPORT if name not in (successor.SELF, successor.PROFILE)},
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT),
        'payload_source_pins': successor.PAYLOAD_PINS,
        'predecessor_profile': successor.IMMUTABLE_GENERATION[successor.previous.PROFILE],
        'unchanged_native_inputs': successor.DEFAULT_INPUTS,
        'native_contract_written': False, 'native_execution_claimed': False,
        'whole_native_delivery_qualified': False,
    }
    retained = successor._retained(capture.read, selected)
    successor.require(successor.previous.profile(retained) == selected_before,
                      'complete generation source inverse differs')
    raw = successor.canonical(selected)
    helper = capture.read(successor.SELF)
    replacement, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one complete Apple profile binding required')
    capture.verify()
    if prior_capture:
        prior_capture.verify()
    (root / successor.PROFILE).write_bytes(raw)
    (root / successor.SELF).write_bytes(replacement)
    print(json.dumps({'status': 'source_support_bound', 'source_relations': len(rows),
        'additional_sdist_support': len(successor.ADDITIONAL_SUPPORT),
        'native_contract_written': False, 'generation_seal_written': False,
        'whole_native_delivery_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
