"""Seal the actual A producer evidence and complete B package source inverse.

This author reads the finite exported private evidence archive, validates every
actual owner request, and publishes only the native PATH-empty request. It never
writes a native contract, native manifest or any other native generated output.
"""
from __future__ import annotations

import argparse
import gzip
from io import BytesIO
import json
from pathlib import Path
import re
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_typed_native_package_successor as successor
from tools import hia_typed_native_contract_production as production
from tools.generate_hia_f7_package_successor import relation
from tests.hia_current_caller_input_profile import Capture


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=ROOT, timeout=30)


def compress(raw):
    output = BytesIO()
    with gzip.GzipFile(fileobj=output, mode='wb', filename='', mtime=0, compresslevel=9) as stream:
        stream.write(raw)
    return output.getvalue()


def git_proof(names):
    listing = {}
    for item in git('ls-tree', '-r', '-t', '-z', successor.BASE_COMMIT).split(b'\0'):
        if not item:
            continue
        metadata, name = item.split(b'\t', 1)
        mode, kind, identity = metadata.decode().split()
        listing[name.decode()] = (mode, kind, identity)
    identities = {successor.BASE_COMMIT: 'commit', production.SOURCE_TREE: 'tree'}
    for name in names:
        require = successor.require
        require(production.relative(name) and listing[name][0] in ('100644', '100755'),
                'actual source snapshot is not a regular Git file')
        parts = name.split('/')
        for stop in range(1, len(parts)):
            parent = '/'.join(parts[:stop])
            mode, kind, identity = listing[parent]
            require(mode == '040000' and kind == 'tree', 'actual source Git parent differs')
            identities[identity] = kind
    return {identity: {'kind': kind, 'hex': git('cat-file', kind, identity).hex()}
            for identity, kind in sorted(identities.items())}


def public_record(evidence, terminal_manifest, old, current):
    capture, manifest_capture = Capture(evidence), Capture(terminal_manifest.parent)
    index = production.unique(capture.read('INDEX.json'))
    # The export is an exact finite transport. The producer and all private
    # requests are checked from real descriptors before any record is sealed.
    for name, expected in index['members'].items():
        raw = capture.read(name)
        # The private download intentionally materializes every member as 0600.
        # That transport permission is not the remote production file mode.
        # Original Git modes and observed descriptor modes remain in the exact
        # A records and are independently checked by the production reader.
        local_mode = stat.S_IMODE((evidence / name).stat().st_mode)
        successor.require(production.relative(name) and production.content(expected) == successor.pin(raw)
            and expected['mode'] in (0o400, 0o500, 0o600, 0o644, 0o755)
            and local_mode in (0o600, expected['mode']),
            'actual exported evidence member changed: ' + name)
    files = {name: capture.read(name).hex() for name in production.PUBLIC_FILES
             if name != 'native-source-manifest-after.hiasxm'}
    files['native-source-manifest-after.hiasxm'] = manifest_capture.read(terminal_manifest.name).hex()
    obs = production.unique(capture.read('observation/observation.json'))
    prep = production.unique(capture.read('observation/preparation/report.json'))
    seed = production.unique(capture.read('observation/preseed/report.json'))
    names = set(obs['source_inputs']) | set(seed['sources']) | {
        'tools/export_hia_native_cold_bootstrap.py', 'tools/hia_native_prepare_process.py',
        'tools/hia_selfhost_process_owner.py',
    }
    for key in ('typed_current_source_successor', 'borrowed_u64_successor',
                'generation_composite_successor', 'background_bridge_successor'):
        names.update(prep[key]['selection_sources'])
    snapshots = {name: old(name) for name in sorted(names)}
    for name in successor.NATIVE_OUTPUTS:
        successor.require(capture.read('before/' + name) == old(name)
            and capture.read('after/' + name) == current(name),
            'complete actual native output/predecessor differs: ' + name)
    parent = next(row['pid'] for row in obs['commands'] if row['label'] == 'preparation')
    request_pins = {}
    for row in prep['calls']:
        prefix = 'observation/preparation/' + row['label']
        request = capture.read(prefix + '.owner.json.request.json')
        production.owner_request(request, capture.read(prefix + '.owner.json'), row,
            source=obs['source'], directory=obs['output'] + '/preparation', parent_pid=parent,
            implementation=snapshots['tools/hia_selfhost_process_owner.py'])
        request_pins[row['label']] = successor.pin(request)
    authority = production.unique(current(successor.AUTHORITY))['paths']
    value = {
        'schema': production.SCHEMA, 'status': 'native_produced',
        'producer_source_commit': production.SOURCE_HEAD, 'producer_source_tree': production.SOURCE_TREE,
        'raw_files': dict(sorted(files.items())),
        'source_snapshots': {name: raw.hex() for name, raw in snapshots.items()},
        'source_snapshot_pins': {name: {**successor.pin(raw), 'git_blob': production.blob(raw)}
                                 for name, raw in snapshots.items()},
        'source_git_objects': git_proof(set(authority) | names),
        'private_request_pins': request_pins,
        'native_contract_provenance_only': True, 'historical_qualification_reused': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    capture.verify()
    manifest_capture.verify()
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--after-manifest', type=Path, required=True)
    parser.add_argument('--register', action='store_true')
    args = parser.parse_args()
    previous = {}

    def old(name):
        if name not in previous:
            previous[name] = git('show', successor.BASE_COMMIT + ':' + name)
        return previous[name]

    original = successor.previous.profile(old)
    expected = successor.compose_registration(old)
    actual = {name: (ROOT / name).read_bytes() for name in expected}
    successor.require(actual == expected or all(actual[name] == old(name) for name in actual),
        'native package registration found mixed or unreviewed source edits')
    if args.register:
        for name, raw in expected.items():
            if actual[name] != raw:
                (ROOT / name).write_bytes(raw)
    else:
        successor.require(actual == expected, 'native package source registration is pending')
    capture = Capture(ROOT)
    rows = {name: relation(name, old(name), capture.read(name)) for name in successor.RELATION_PATHS}

    def retained(name):
        raw = capture.read(name)
        return successor.roundtrip(raw, rows[name]) if name in rows else raw

    successor.require(successor.previous.profile(retained) == original, 'complete pending package replay differs')
    value = public_record(args.evidence.resolve(), args.after_manifest.resolve(), old, capture.read)
    produced = production.validate(value, capture.read, retained, original)
    successor.require(produced['changed_sources'] == list(successor.NATIVE_OUTPUTS),
        'actual native output scope differs from the complete source inverse')
    archive = compress(successor.canonical(value))
    selected = {
        'schema': successor.SCHEMA, 'status': successor.STATUS, 'base_commit': successor.BASE_COMMIT,
        'predecessor_profile': {'path': successor.previous.PROFILE, **successor.previous.PROFILE_PIN},
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT), 'source_relations': rows,
        'support_source_pins': {name: successor.pin(capture.read(name)) for name in successor.ADDITIONAL_SUPPORT
            if name not in (successor.SELF, successor.PROFILE, successor.EVIDENCE)},
        'production_evidence': {'path': successor.EVIDENCE, **successor.pin(archive)},
        'native_production': produced, 'checkout_only_sources_read': [],
        'physical_capture_rewritten': False, 'historical_qualification_reused': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    successor.require(not set(capture.rows).intersection(successor.CHECKOUT_ONLY),
        'checkout observer leaked into current package input capture')
    raw, helper = successor.canonical(selected), capture.read(successor.SELF)
    rendered, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one complete native package profile binding required')
    capture.verify()
    if args.register:
        path = ROOT / successor.EVIDENCE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(archive)
        (ROOT / successor.PROFILE).write_bytes(raw)
        (ROOT / successor.SELF).write_bytes(rendered)
    else:
        successor.require((ROOT / successor.PROFILE).read_bytes() == raw and helper == rendered
            and (ROOT / successor.EVIDENCE).read_bytes() == archive, 'native package source binding is not reproducible')
    print(json.dumps({'status': successor.STATUS, 'relations': len(rows),
        'additional_support': len(successor.ADDITIONAL_SUPPORT), 'physical_sources': len(capture.rows),
        'native_production': produced, 'native_outputs_written': False,
        'ordinary_private_requests_published': False}, sort_keys=True))


if __name__ == '__main__':
    main()
