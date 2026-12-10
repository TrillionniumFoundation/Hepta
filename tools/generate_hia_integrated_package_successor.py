"""Register and verify the exact current integration's package source relation.

The native contract is an input from the original producer, never authored here.
Historical whole-file inverses use the already declared Git source endpoints.
"""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import pprint
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_integrated_package_successor as successor
from tools.generate_hia_f7_package_successor import relation
from tools.hia_frozen_component_sources import history_inverse
from tests.hia_current_caller_input_profile import Capture

RETAINED = 'tests/hia_borrowed_u64_retained_inputs.py'
RETAINED_TEST = 'tests/test_hia_retained_fixture_ndu_reader_source.py'
REPORT_ONLY = {
    'docs/HIA_CLI_CUSTODY_REPAIR_20261209.md',
    'docs/HIA_TYPED_V6_CONVERGENCE_20261209.md',
    'docs/HIA_TYPED_V6_CONVERGENCE_20261209.json',
}


def git_bytes(commit, name):
    return subprocess.check_output(['git', '--no-replace-objects', 'show', commit + ':' + name],
                                   cwd=ROOT, timeout=30)


def fixture_relation(name, expected):
    old = git_bytes(successor.TRACE_COMMIT, name)
    current = (ROOT / name).read_bytes()
    successor.require(successor.pin(old) == expected, 'fixed retained Git source differs: ' + name)
    row = relation(name, old, current)
    value = {'old_bytes': len(old), 'old_sha256': sha256(old).hexdigest(),
             'new_bytes': len(current), 'new_sha256': sha256(current).hexdigest(),
             'hunks': row['edits']}
    successor.require(history_inverse(current, value, expected) == old,
                      'current retained fixture replay differs: ' + name)
    return value


def refresh_retained(write):
    path = ROOT / RETAINED
    raw = path.read_text()
    assignments = {target.id: node for node in ast.parse(raw).body if isinstance(node, ast.Assign)
                   for target in node.targets if isinstance(target, ast.Name)}
    inventory = ast.literal_eval(assignments['HISTORICAL_INPUTS'].value)
    current = ast.literal_eval(assignments['CURRENT_RELATIONS'].value)
    integrated = ast.literal_eval(assignments['INTEGRATION_RELATIONS'].value)
    successor.require(len(inventory) == 544 and len(integrated) == 12,
                      'retained input or integration domain changed')
    for name in integrated:
        integrated[name] = fixture_relation(name, {key: inventory[name][key] for key in ('bytes', 'sha256')})
    current[RETAINED_TEST] = fixture_relation(RETAINED_TEST,
        {key: inventory[RETAINED_TEST][key] for key in ('bytes', 'sha256')})
    lines = raw.splitlines(keepends=True)
    for name, value in sorted((('CURRENT_RELATIONS', current), ('INTEGRATION_RELATIONS', integrated)),
                              key=lambda pair: assignments[pair[0]].lineno, reverse=True):
        node = assignments[name]
        lines[node.lineno - 1:node.end_lineno] = [name + ' = ' + pprint.pformat(value, width=110, sort_dicts=True) + '\n']
    expected = ''.join(lines)
    expected = re.sub(r"(?m)^INTEGRATION_(?:SOURCE|BASE)_COMMIT = [^\n]+$",
                      'INTEGRATION_BASE_COMMIT = ' + repr(successor.BASE_COMMIT), expected)
    if write:
        path.write_text(expected)
    else:
        successor.require(raw == expected, 'retained source relations need explicit registration')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--register', action='store_true')
    args = parser.parse_args()
    before = {}
    def old(name):
        if name not in before:
            before[name] = git_bytes(successor.BASE_COMMIT, name)
        return before[name]
    successor.previous.profile(old)
    expected = successor.compose_registration(old)
    actual = {name: (ROOT / name).read_bytes() for name in expected}
    successor.require(actual == expected or all(actual[name] == old(name) for name in actual),
                      'integration registration found mixed or unreviewed inputs')
    if args.register:
        for name, raw in expected.items():
            if actual[name] != raw:
                (ROOT / name).write_bytes(raw)
    else:
        successor.require(actual == expected, 'integration package registration is pending')
    refresh_retained(args.register)
    capture = Capture(ROOT)
    base_names = set(subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', successor.BASE_COMMIT],
                                            cwd=ROOT, text=True, timeout=30).splitlines())
    names = set(subprocess.check_output(['git', 'diff', '--name-only', successor.BASE_COMMIT, '--'],
                                       cwd=ROOT, text=True, timeout=30).splitlines())
    names = (names & base_names) - REPORT_ONLY
    names.update(successor.REGISTRATION)
    rows = {name: relation(name, old(name), capture.read(name)) for name in sorted(names)
            if old(name) != capture.read(name)}
    predecessor = lambda name: successor.roundtrip(capture.read(name), rows[name]) if name in rows else capture.read(name)
    successor.previous.profile(predecessor)
    successor.validate_native_record(capture.read, predecessor)
    from tools.hia_release_contract import validate_release_contract
    successor.require(validate_release_contract(ROOT) == json.loads(capture.read(successor.CONTRACT)),
                      'current complete native contract source identity differs')
    selected = {
        'schema': 'hepta.hia.integrated-package-source-successor.v1',
        'status': 'source_support_bound', 'base_commit': successor.BASE_COMMIT,
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT),
        'source_relations': rows,
        'support_source_pins': {name: successor.pin(capture.read(name))
            for name in successor.ADDITIONAL_SUPPORT if name not in (successor.SELF, successor.PROFILE)},
        'trace_relation': relation(successor.TRACE, git_bytes(successor.TRACE_COMMIT, successor.TRACE),
                                   capture.read(successor.TRACE)),
        'native_source_inputs': {name: successor.pin(capture.read(name))
                                for name in successor.previous.DEFAULT_INPUTS},
        'native_domain': {'authority': 1912, 'cold': 1911},
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_native_delivery_qualified': False,
    }
    raw = successor.canonical(selected)
    helper = capture.read(successor.SELF)
    rendered, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one integration profile binding required')
    capture.verify()
    if args.register:
        (ROOT / successor.PROFILE).write_bytes(raw)
        (ROOT / successor.SELF).write_bytes(rendered)
    else:
        successor.require((ROOT / successor.PROFILE).read_bytes() == raw and helper == rendered,
                          'complete integration profile is not reproducible')
    print(json.dumps({'status': 'source_support_bound', 'relations': len(rows),
                      'additional_support': len(successor.ADDITIONAL_SUPPORT),
                      'native_contract_written_by_this_author': False,
                      'whole_native_delivery_qualified': False}))


if __name__ == '__main__':
    main()
