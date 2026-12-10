"""Bind the complete capacity repair over the exact ab53 C native predecessor.

This author writes only source-package support and full endpoint relations.
It never writes native source products, contract output or qualification flags.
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
from tools import hia_worker_compat_capacity_package_successor as successor
from tools.generate_hia_f7_package_successor import relation
from tests.hia_current_caller_input_profile import Capture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--register', action='store_true')
    args = parser.parse_args()
    previous = {}

    def old(name):
        if name not in previous:
            previous[name] = subprocess.check_output(['git', '--no-replace-objects', 'show',
                successor.BASE_COMMIT + ':' + name], cwd=ROOT, timeout=30)
        return previous[name]

    expected = successor.compose_registration(old)
    actual = {name: (ROOT / name).read_bytes() for name in expected}
    successor.require(actual == expected or actual == {name: old(name) for name in expected},
                      'capacity registration contains mixed or unreviewed edits')
    if args.register:
        for name, raw in expected.items():
            if actual[name] != raw:
                (ROOT / name).write_bytes(raw)
    else:
        successor.require(actual == expected, 'capacity package source registration is pending')

    capture = Capture(ROOT)
    rows = {name: relation(name, old(name), capture.read(name)) for name in successor.RELATION_PATHS}

    def retained(name):
        raw = capture.read(name)
        return successor.roundtrip(raw, rows[name]) if name in rows else raw

    predecessor = successor.previous.profile(retained)
    selected = {
        'schema': successor.SCHEMA, 'status': successor.STATUS,
        'base_commit': successor.BASE_COMMIT, 'repair_commit': successor.REPAIR_COMMIT,
        'predecessor_profile': {'path': successor.previous.PROFILE, **successor.previous.PROFILE_PIN},
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT), 'source_relations': rows,
        'support_source_pins': {name: successor.pin(capture.read(name))
            for name in successor.ADDITIONAL_SUPPORT if name not in (successor.SELF, successor.PROFILE)},
        'author_relation': successor.author_relation(capture.read, retained),
        'component_evidence': successor.component_evidence(capture.read, retained),
        'alias_relation': successor.alias_relation(capture.read, retained),
        'native_state': successor.native_state(capture.read, retained, predecessor),
        'checkout_only_sources_read': [], 'physical_capture_rewritten': False,
        'native_execution_claimed': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False,
    }
    successor.require(not set(capture.rows).intersection(successor.CHECKOUT_ONLY),
                      'checkout observer leaked into capacity package capture')
    raw, helper = successor.canonical(selected), capture.read(successor.SELF)
    rendered, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one complete capacity package profile binding required')
    capture.verify()
    if args.register:
        (ROOT / successor.PROFILE).write_bytes(raw)
        (ROOT / successor.SELF).write_bytes(rendered)
    else:
        successor.require((ROOT / successor.PROFILE).read_bytes() == raw and helper == rendered,
                          'complete capacity package source binding is not reproducible')
    print(json.dumps({'status': successor.STATUS, 'source_relations': len(rows),
        'additional_support': len(successor.ADDITIONAL_SUPPORT), 'physical_sources': len(capture.rows),
        'changed_native_sources': selected['native_state']['reviewed_changed_native_sources'],
        'changed_nonnative_aliases': selected['native_state']['reviewed_changed_nonnative_aliases'],
        'retained_C_production_head': selected['native_state']['retained_C_production']['source_head'],
        'retained_C_native_outputs': sorted(selected['native_state']['retained_C_native_outputs']),
        'native_outputs_written': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
