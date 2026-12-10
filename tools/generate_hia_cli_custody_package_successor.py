"""Author the source-only CLI custody repair from its exact committed base."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_cli_custody_package_successor as successor
from tools.generate_hia_f7_package_successor import relation
from tests.hia_current_caller_input_profile import Capture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--register', action='store_true')
    args = parser.parse_args()
    previous = {}
    def old(name):
        if name not in previous:
            previous[name] = subprocess.check_output([
                'git', '--no-replace-objects', 'show', successor.BASE_COMMIT + ':' + name],
                cwd=ROOT, timeout=30)
        return previous[name]
    for name, expected in {**successor.PREVIOUS_INPUTS, **successor.IMMUTABLE_APPLE,
                           **successor.DEFAULT_INPUTS}.items():
        successor.require(successor.pin(old(name)) == expected,
                          'CLI custody committed predecessor differs: ' + name)
    prior_profile = successor.previous.profile(old)
    expected = successor.compose_sources(old)
    if args.register:
        initial = Capture(ROOT)
        actual = {name: initial.read(name) for name in expected}
        successor.require(actual == expected or all(actual[name] == old(name) for name in actual),
                          'CLI custody registration found mixed or unreviewed source')
        for name, endpoint in {**successor.IMMUTABLE_APPLE, **successor.DEFAULT_INPUTS}.items():
            successor.require(successor.pin(initial.read(name)) == endpoint,
                              'CLI custody immutable input changed before registration: ' + name)
        initial.verify()
        for name, raw in expected.items():
            if actual[name] != raw:
                (ROOT / name).write_bytes(raw)
    capture = Capture(ROOT)
    successor.require({name: capture.read(name) for name in expected} == expected,
                      'CLI custody source differs from exact repair')
    for name, endpoint in {**successor.IMMUTABLE_APPLE, **successor.DEFAULT_INPUTS}.items():
        successor.require(successor.pin(capture.read(name)) == endpoint,
                          'CLI custody immutable input changed after registration: ' + name)
    selected = {
        'schema': 'hepta.hia.cli-custody-source-package-successor.v1',
        'status': 'source_support_bound', 'base_commit': successor.BASE_COMMIT,
        'source_relations': {name: relation(name, old(name), capture.read(name)) for name in expected},
        'added_source_pins': {name: successor.pin(capture.read(name))
                             for name in (successor.TEST, successor.AUTHOR)},
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT),
        'predecessor_profile': successor.IMMUTABLE_APPLE[successor.previous.PROFILE],
        'unchanged_native_inputs': successor.DEFAULT_INPUTS,
        'native_contract_written': False, 'native_execution_claimed': False,
        'whole_native_delivery_qualified': False,
    }
    retained = successor._retained(capture.read, selected)
    successor.require(successor.previous.profile(retained) == prior_profile,
                      'CLI custody complete Apple inverse differs')
    raw = successor.canonical(selected)
    helper = capture.read(successor.SELF)
    replacement, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one CLI custody profile binding required')
    capture.verify()
    (ROOT / successor.PROFILE).write_bytes(raw)
    (ROOT / successor.SELF).write_bytes(replacement)
    print(json.dumps({'status': 'source_support_bound', 'source_relations': len(expected),
                     'native_contract_written': False, 'whole_native_delivery_qualified': False}))


if __name__ == '__main__':
    main()
