"""Author exact current source lineage, then seal actual native producer output.

This author never writes the native support contract. The current native
preparation entry produces it with the original HIA executable and deadlines.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_package_successor as successor
from tools.generate_hia_f7_package_successor import relation


def previous_bytes(root, previous_root, name, expected):
    raw = ((previous_root / name).read_bytes() if previous_root is not None else
           subprocess.check_output(['git', 'show', successor.BASE_COMMIT + ':' + name],
                                   cwd=root, timeout=30))
    successor.require(successor.pin(raw) == expected, 'complete current-package predecessor differs: ' + name)
    return raw


def production(root, preparation, preseed, current):
    from tests.hia_current_caller_input_profile import _read
    read = lambda path: _read(path)[0]
    report_raw, seed_raw = read(preparation / 'report.json'), read(preseed / 'report.json')
    report, seed = json.loads(report_raw), json.loads(seed_raw)
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True, timeout=30).strip()
    successor.require(report['source'] == str(root) and report['base_commit'] == head,
                      'native preparation is not this selected source and committed head')
    from tools import hia_current_native_prepare as entry
    entry.unchanged(root, report['current_native_source_successor'])
    entry.borrowed.selection.unchanged(root, report['borrowed_u64_successor'])
    product = report['native_producer']
    executable = read(Path(product['path']))
    successor.require(executable.startswith(b'\x7fELF')
                      and successor.pin(executable) == {key: product[key] for key in ('bytes', 'sha256')},
                      'actual current native producer executable differs')
    native_output = read(preparation / 'native-contract-producer.stdout')
    producer_input = read(preparation / 'native-contract-producer.input')
    successor.require(native_output == current
                      and producer_input == read(preparation / 'contract-producer-input.hiascg')
                      and producer_input.startswith(b'HIASCG01'),
                      'actual current native stdout or complete producer input differs')
    for name, expected in seed['sources'].items():
        successor.require(successor.pin(read(root / name)) == expected,
                          'current preseed source changed: ' + name)
    before_raw = read(preparation / 'before-source-pins.json')
    after_raw = read(preparation / 'after-source-pins.json')
    after = json.loads(after_raw)
    for name in json.loads(read(root / successor.AUTHORITY))['paths']:
        successor.require(successor.pin(read(root / name)) == after[name],
                          'current native preparation terminal source changed: ' + name)
    from tools.hia_release_contract import validate_release_contract
    successor.require(validate_release_contract(root) == json.loads(current),
                      'native-produced current contract does not match its complete source closure')
    return {
        'schema': 'hepta.hia.current-native-contract-production.v1', 'status': 'native_produced',
        'whole_native_delivery_qualified': False,
        'preparation': report, 'preseed': seed,
        'preparation_record': successor.pin(report_raw), 'preseed_record': successor.pin(seed_raw),
        'before_sources': json.loads(before_raw), 'after_sources': after,
        'before_sources_record': successor.pin(before_raw), 'after_sources_record': successor.pin(after_raw),
        'producer_input': successor.pin(producer_input),
        'producer_owner_hex': read(preparation / 'native-contract-producer.owner.json').hex(),
        'producer_request_hex': read(preparation / 'native-contract-producer.owner.json.request.json').hex(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--previous-root', type=Path)
    parser.add_argument('--preparation', type=Path)
    parser.add_argument('--preseed', type=Path)
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    successor.require(root == ROOT and (args.preparation is None) == (args.preseed is None),
                      'run from the selected source; a native seal needs preparation and preseed together')
    prior_root = args.previous_root.resolve(strict=True) if args.previous_root else None
    from tests.hia_current_caller_input_profile import Capture
    capture = Capture(root)
    expected = successor.baseline_inputs(capture.read)
    previous = {name: previous_bytes(root, prior_root, name, pin) for name, pin in expected.items()}
    rows = {name: relation(name, previous[name], capture.read(name)) for name in expected}
    successor.validate_catalogs(capture.read, previous)
    current = capture.read(successor.CONTRACT)
    native_names = (*successor.REVIEWED_NATIVE_CHANGES, successor.ADDED_NATIVE)
    if args.preparation is None:
        successor.require(current == previous[successor.CONTRACT],
                          'a changed current native contract requires actual producer evidence')
        reviewed = {name: successor.pin(capture.read(name)) for name in native_names}
        old_native = json.loads(previous[successor.CONTRACT])['source_identity']['files']
        for name, digest in old_native.items():
            if name not in reviewed:
                successor.require(sha256(capture.read(name)).hexdigest() == digest,
                                  'unreviewed native source changed before preparation: ' + name)
        evidence = {'schema': 'hepta.hia.current-native-contract-production.v1',
                    'status': 'pending_native_contract', 'whole_native_delivery_qualified': False}
        state = 'pending_native_contract'
    else:
        draft_raw = capture.read(successor.PROFILE)
        successor.require(successor.pin(draft_raw) == successor.PROFILE_PIN,
                          'complete previously reviewed current-package draft differs')
        draft = json.loads(draft_raw)
        successor.require(draft['status'] == 'pending_native_contract'
                          and set(draft['reviewed_native_inputs']) == set(native_names),
                          'native current-package sealing requires its original pending input review')
        for name, expected_pin in draft['added_source_pins'].items():
            successor.require(successor.pin(capture.read(name)) == expected_pin,
                              'reviewed package support changed during native preparation: ' + name)
        reviewed = draft['reviewed_native_inputs']
        successor.validate_contract_successor(previous[successor.CONTRACT], current, capture.read(successor.AUTHORITY))
        evidence = production(root, args.preparation.resolve(strict=True), args.preseed.resolve(strict=True), current)
        state = 'native_contract_bound'
    evidence_raw = successor.canonical(evidence)
    value = {
        'schema': 'hepta.hia.current-package-source-successor.v1', 'status': state,
        'base_commit': successor.BASE_COMMIT,
        'native_execution_claimed': False, 'whole_native_delivery_qualified': False,
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT),
        'source_relations': rows, 'reviewed_native_inputs': reviewed,
        'added_source_pins': {name: successor.pin(capture.read(name)) for name in successor.ADDITIONAL_SUPPORT
                              if name not in (successor.SELF, successor.PROFILE, successor.EVIDENCE)},
        'native_production_record': successor.pin(evidence_raw),
    }
    if args.preparation is not None:
        successor.validate_production(evidence, current, value, previous, read=capture.read)
    raw = successor.canonical(value)
    helper = capture.read(successor.SELF)
    replacement, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
                                ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one current-package profile pin required')
    capture.verify()
    # All production contract bytes were read above. This author writes only
    # its own source relation, evidence record and reader profile binding.
    (root / successor.EVIDENCE).write_bytes(evidence_raw)
    (root / successor.PROFILE).write_bytes(raw)
    (root / successor.SELF).write_bytes(replacement)
    print(json.dumps({'status': state, 'source_relations': len(rows),
                      'additional_sdist_support': len(successor.ADDITIONAL_SUPPORT),
                      'native_contract_written': False, 'whole_native_delivery_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
