"""Seal reviewed public/typed source support without writing native outputs."""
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
from tools import hia_public_typed_native_package_successor as successor
from tools.generate_hia_f7_package_successor import relation
from tests.hia_current_caller_input_profile import Capture

RETAINED_PENDING_REVISION = 'fb9436e858849ddfa5e844579dddf7829ff13840'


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

    expected = successor.compose_registration(old)
    actual = {name: (ROOT / name).read_bytes() for name in successor.REGISTRATION}
    baseline = {name: old(name) for name in successor.REGISTRATION}
    wire = 'examples/hia_bootstrap/worker_candidate_typed.hepta'
    anchor = b"    'examples/hia_bootstrap/worker_candidate_json_ingress.hepta',\n"
    insertion = anchor + ('    ' + repr(wire) + ',\n').encode()
    component = dict(baseline)
    successor.require(component[successor.INVENTORY].count(anchor) == 1,
                      'original complete wire registration differs')
    component[successor.INVENTORY] = component[successor.INVENTORY].replace(anchor, insertion)
    # A prior published pending revision has the original 61-member support
    # registration. Admit that complete four-file group only by its immutable
    # Git identity when adding the new history fixture. Mixed groups refuse.
    retained_pending = {
        name: subprocess.check_output(
            ['git', '--no-replace-objects', 'show', RETAINED_PENDING_REVISION + ':' + name],
            cwd=ROOT, timeout=30)
        for name in successor.REGISTRATION
    }
    successor.require(actual == expected or actual == baseline or actual == component
                      or actual == retained_pending,
                      'public/typed registration contains mixed or unreviewed edits')
    if args.register:
        for name, raw in expected.items():
            if actual[name] != raw:
                (ROOT / name).write_bytes(raw)
    else:
        successor.require(actual == expected, 'public/typed source registration is pending')

    captured = Capture(ROOT)
    rows = {name: relation(name, old(name), captured.read(name))
            for name in successor.RELATION_PATHS}

    def retained(name):
        raw = captured.read(name)
        return successor.roundtrip(raw, rows[name]) if name in rows else raw

    predecessor = successor.previous.profile(retained)
    selected = {
        'schema': successor.SCHEMA, 'status': successor.STATUS,
        'base_commit': successor.BASE_COMMIT,
        'predecessor_profile': {'path': successor.previous.PROFILE, **successor.previous.PROFILE_PIN},
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT),
        'source_relations': rows,
        'support_source_pins': {name: successor.pin(captured.read(name))
            for name in successor.ADDITIONAL_SUPPORT if name not in (successor.SELF, successor.PROFILE)},
        'native_state': successor.native_state(captured.read, retained, predecessor),
        'checkout_only_sources_read': [],
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    successor.require(not set(captured.rows).intersection(successor.CHECKOUT_ONLY),
                      'checkout observer leaked into public/typed package')
    raw = successor.canonical(selected)
    helper = captured.read(successor.SELF)
    rendered, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one complete public/typed package binding required')
    captured.verify()
    if args.register:
        (ROOT / successor.PROFILE).write_bytes(raw)
        (ROOT / successor.SELF).write_bytes(rendered)
    else:
        successor.require((ROOT / successor.PROFILE).read_bytes() == raw and helper == rendered,
                          'complete public/typed source binding is not reproducible')
    print(json.dumps({
        'status': successor.STATUS, 'source_relations': len(rows),
        'additional_support': len(successor.ADDITIONAL_SUPPORT),
        'physical_sources': len(captured.rows),
        'native_authority_count': selected['native_state']['authority_count'],
        'changed_native_sources': selected['native_state']['reviewed_changed_native_sources'],
        'added_native_sources': list(successor.domain.ADDITIONS),
        'retained_CP_production_head': selected['native_state']['retained_CP_production']['source_head'],
        'native_outputs_written': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False,
    }, sort_keys=True))


if __name__ == '__main__':
    main()

