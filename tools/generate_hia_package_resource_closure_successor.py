"""Register complete resource declarations and unchanged original custody controls."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_package_resource_closure_successor as successor
from tools.generate_hia_f7_package_successor import relation
from tests.hia_current_caller_input_profile import Capture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--register', action='store_true')
    args = parser.parse_args()
    originals = {}
    def old(name):
        if name not in originals:
            originals[name] = subprocess.check_output(
                ['git', '--no-replace-objects', 'show', successor.BASE_COMMIT + ':' + name],
                cwd=ROOT, timeout=30)
        return originals[name]
    target = (ROOT / successor.TARGET).read_bytes()
    feature = subprocess.check_output(
        ['git', '--no-replace-objects', 'show', successor.FEATURE_COMMIT + ':' + successor.TARGET],
        cwd=ROOT, timeout=30)
    successor.require(target == feature, 'actual primitive feature commit bytes differ')
    successor.validate_feature(old(successor.TARGET), target)
    for name in successor.FEATURE_SUPPORT:
        expected_support = subprocess.check_output(
            ['git', '--no-replace-objects', 'show', successor.FEATURE_COMMIT + ':' + name],
            cwd=ROOT, timeout=30)
        successor.require((ROOT / name).read_bytes() == expected_support,
                          'complete original custody support differs: ' + name)
    expected = successor.compose_registration(old)
    actual = {name: (ROOT / name).read_bytes() for name in successor.REGISTRATION}
    baseline = {name: old(name) for name in successor.REGISTRATION}
    preflight = dict(baseline)
    preflight[successor.MANIFEST] += b''.join(
        ('include ' + name + '\n').encode() for name in successor.ADDITIONAL_RESOURCES)
    successor.require(actual == baseline or actual == preflight or actual == expected,
                      'package resource closure registration contains mixed source edits')
    if args.register:
        for name, raw in expected.items():
            if actual[name] != raw:
                (ROOT / name).write_bytes(raw)
    else:
        successor.require(actual == expected, 'package resource closure registration is pending')
    capture = Capture(ROOT)
    rows = {name: relation(name, old(name), capture.read(name))
            for name in successor.RELATION_PATHS}
    def retained(name):
        raw = capture.read(name)
        return successor.roundtrip(raw, rows[name]) if name in rows else raw
    predecessor = successor.previous.profile(retained)
    successor.require(predecessor['status'] == successor.previous.STATUS,
                      'complete current native package predecessor differs')
    selected = {
        'schema': successor.SCHEMA, 'status': successor.STATUS,
        'base_commit': successor.BASE_COMMIT, 'feature_commit': successor.FEATURE_COMMIT,
        'predecessor_profile': {'path': successor.previous.PROFILE, **successor.previous.PROFILE_PIN},
        'additional_sdist_resources': list(successor.ADDITIONAL_RESOURCES),
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT),
        'additional_source_inventory': list(successor.ADDITIONAL_INVENTORY),
        'source_relations': rows,
        'support_source_pins': {name: successor.pin(capture.read(name))
            for name in successor.ADDITIONAL_SUPPORT
            if name not in (successor.SELF, successor.PROFILE)},
        'resource_state': successor.resource_state(capture.read),
        'native_state': successor.native_state(capture.read, retained),
        'checkout_only_sources_read': [], 'physical_capture_rewritten': False,
        'native_execution_claimed': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False,
    }
    successor.require(not set(capture.rows).intersection(successor.CHECKOUT_ONLY),
                      'checkout observer leaked into package resource closure package')
    raw, helper = successor.canonical(selected), capture.read(successor.SELF)
    rendered, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one complete package resource closure profile binding required')
    capture.verify()
    if args.register:
        (ROOT / successor.PROFILE).write_bytes(raw)
        (ROOT / successor.SELF).write_bytes(rendered)
    else:
        successor.require((ROOT / successor.PROFILE).read_bytes() == raw and helper == rendered,
                          'package resource closure source binding is not reproducible')
    print(json.dumps({
        'status': successor.STATUS, 'source_relations': len(rows),
        'additional_support': len(successor.ADDITIONAL_SUPPORT),
        'physical_sources': len(capture.rows), 'native_authority_count': 1934,
        'changed_native_sources': [], 'native_outputs_written': False,
        'native_production_record_relabelled': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }, sort_keys=True))


if __name__ == '__main__':
    main()
