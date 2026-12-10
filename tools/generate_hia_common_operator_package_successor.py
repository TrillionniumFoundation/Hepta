"""Bind complete COMMON/operator package sources without authoring native output.

The frozen B Git objects supply the complete predecessor. The independently
reviewed C inventory edit is preserved before registering the new source-only
support. An actual same-source native producer remains a separate next step.
"""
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
from tools import hia_common_operator_package_successor as successor
from tools.generate_hia_f7_package_successor import relation
from tests.hia_current_caller_input_profile import Capture


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', *args],
                                   cwd=ROOT, timeout=30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--register', action='store_true')
    args = parser.parse_args()
    previous = {}

    def old(name):
        if name not in previous:
            previous[name] = git('show', successor.BASE_COMMIT + ':' + name)
        return previous[name]

    feature = {name: git('show', successor.FEATURE_COMMIT + ':' + name)
               for name in successor.REGISTRATION}
    successor.require(all(feature[name] == old(name) for name in feature
        if name != successor.INVENTORY), 'C feature changed another registration input')
    inventory = relation(successor.INVENTORY, old(successor.INVENTORY),
                         feature[successor.INVENTORY])
    successor.require(bool(inventory['edits']), 'C semantic inventory edit is missing')
    expected = successor.compose_registration(old, inventory)
    actual = {name: (ROOT / name).read_bytes() for name in expected}
    successor.require(actual == expected or actual == feature,
                      'C package registration contains mixed or unreviewed edits')
    if args.register:
        for name, raw in expected.items():
            if actual[name] != raw:
                (ROOT / name).write_bytes(raw)
    else:
        successor.require(actual == expected, 'C package source registration is pending')

    capture = Capture(ROOT)
    rows = {name: relation(name, old(name), capture.read(name))
            for name in successor.RELATION_PATHS}

    def retained(name):
        raw = capture.read(name)
        return successor.roundtrip(raw, rows[name]) if name in rows else raw

    # Validate the original B profile through complete inverses. Neither its
    # production record nor the physical current capture is relabelled as C.
    predecessor = successor.previous.profile(retained)
    successor.require(predecessor['status'] == successor.previous.STATUS,
                      'complete B package predecessor is not its actual production record')
    selected = {
        'schema': successor.SCHEMA, 'status': successor.STATUS,
        'base_commit': successor.BASE_COMMIT, 'feature_commit': successor.FEATURE_COMMIT,
        'predecessor_profile': {'path': successor.previous.PROFILE,
                                **successor.previous.PROFILE_PIN},
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT),
        'source_relations': rows, 'feature_inventory_relation': inventory,
        'support_source_pins': {name: successor.pin(capture.read(name))
            for name in successor.ADDITIONAL_SUPPORT
            if name not in (successor.SELF, successor.PROFILE)},
        'native_state': successor.native_state(capture.read, retained),
        'checkout_only_sources_read': [], 'physical_capture_rewritten': False,
        'native_execution_claimed': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False,
    }
    successor.require(not set(capture.rows).intersection(successor.CHECKOUT_ONLY),
                      'checkout observer leaked into C package capture')
    raw, helper = successor.canonical(selected), capture.read(successor.SELF)
    rendered, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one complete C package profile binding required')
    capture.verify()
    if args.register:
        (ROOT / successor.PROFILE).write_bytes(raw)
        (ROOT / successor.SELF).write_bytes(rendered)
    else:
        successor.require((ROOT / successor.PROFILE).read_bytes() == raw and helper == rendered,
                          'C complete package source binding is not reproducible')
    print(json.dumps({'status': successor.STATUS, 'source_relations': len(rows),
        'additional_support': len(successor.ADDITIONAL_SUPPORT),
        'physical_sources': len(capture.rows), 'changed_native_sources':
        selected['native_state']['reviewed_changed_native_sources'],
        'native_outputs_written': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
