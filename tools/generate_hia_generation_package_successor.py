"""Author a separate package draft, then record new actual native production.

This author never writes the native contract, current v1 seal, native authority
or preparation selectors. The existing current native preparation must run on
the committed draft before this command can bind a new production record.
"""
from hashlib import sha1, sha256
from pathlib import Path
import argparse
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_generation_package_successor as successor
from tools.generate_hia_f7_package_successor import relation
from tools.generate_hia_current_package_successor import production


def committed_review(root, capture, native_files):
    """Bind pre-production inputs to the actual committed successor tree."""
    def git(*args):
        return subprocess.check_output(['git', '--no-replace-objects', *args],
                                       cwd=root, timeout=30)
    head = git('rev-parse', 'HEAD').decode().strip()
    successor.require(head != successor.BASE_COMMIT,
                      'native generation production requires a committed successor draft')
    def tree(ref):
        result = {}
        for item in git('ls-tree', '-r', '-z', ref).split(b'\0'):
            if item:
                fields, name = item.split(b'\t', 1)
                mode, kind, digest = fields.decode().split()
                result[name.decode()] = (mode, kind, digest)
        return result
    before, selected = tree(successor.BASE_COMMIT), tree('HEAD')
    for name in set(native_files) | {successor.CONTRACT}:
        if name not in successor.REVIEWED_NATIVE:
            successor.require(selected.get(name) == before[name],
                              'committed unreviewed native input differs: ' + name)
    names = set(successor.REVIEWED_INPUTS) | set(successor.ADDITIONAL_SUPPORT) \
        | set(successor.IMMUTABLE_PREDECESSOR) | {successor.MANIFEST, successor.SOURCE_INVENTORY, successor.CALLER}
    for name in names:
        raw = capture.read(name)
        digest = sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        successor.require(selected.get(name) == ('100644', 'blob', digest),
                          'physical generation review differs from committed source: ' + name)
    return head


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--previous-root', type=Path)
    parser.add_argument('--preparation', type=Path)
    parser.add_argument('--preseed', type=Path)
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    successor.require(root == ROOT and (args.preparation is None) == (args.preseed is None),
                      'run from selected source; sealing requires preparation and preseed together')
    prior_root = args.previous_root.resolve(strict=True) if args.previous_root else None
    from tests.hia_current_caller_input_profile import Capture
    capture = Capture(root)
    previous = {}
    def old(name):
        if name not in previous:
            previous[name] = ((prior_root / name).read_bytes() if prior_root is not None else
                subprocess.check_output(['git', '--no-replace-objects', 'show',
                    successor.BASE_COMMIT + ':' + name], cwd=root, timeout=30))
        return previous[name]
    for name, expected in successor.IMMUTABLE_PREDECESSOR.items():
        successor.require(successor.pin(capture.read(name)) == expected,
                          'sealed current source changed: ' + name)
    for name, expected in successor.PREVIOUS_INPUTS.items():
        successor.require(successor.pin(old(name)) == expected,
                          'complete generation predecessor differs: ' + name)
    for name, expected in successor.REVIEWED_INPUTS.items():
        successor.require(successor.pin(capture.read(name)) == expected,
                          'reviewed generation input differs: ' + name)
    successor.validate_catalogs(capture.read, old)
    current = capture.read(successor.CONTRACT)
    old_files = json.loads(old(successor.CONTRACT))['source_identity']['files']
    if args.preparation is None:
        successor.require(current == old(successor.CONTRACT),
                          'changed contract requires actual new native production')
        for name, expected in old_files.items():
            if name not in successor.REVIEWED_NATIVE:
                successor.require(sha256(capture.read(name)).hexdigest() == expected,
                                  'unreviewed native input changed before preparation: ' + name)
        derived = []
        evidence = {'schema': 'hepta.hia.generation-native-contract-production.v1',
                    'status': 'pending_native_contract', 'whole_native_delivery_qualified': False}
        status = 'pending_native_contract'
    else:
        draft_raw = capture.read(successor.PROFILE)
        successor.require(successor.pin(draft_raw) == successor.PROFILE_PIN,
                          'complete pending generation draft differs')
        draft = json.loads(draft_raw)
        successor.require(draft['status'] == 'pending_native_contract'
                          and draft['reviewed_inputs'] == successor.REVIEWED_INPUTS
                          and not draft['derived_native_sources']
                          and set(draft['source_relations']) == set(successor.PREVIOUS_INPUTS),
                          'new native production requires its original explicit pending draft')
        for name, expected in draft['added_source_pins'].items():
            successor.require(successor.pin(capture.read(name)) == expected,
                              'generation support changed during native preparation: ' + name)
        reviewed_head = committed_review(root, capture, old_files)
        successor.validate_contract_successor(old(successor.CONTRACT), current,
                                             capture.read(successor.AUTHORITY))
        actual = production(root, args.preparation.resolve(strict=True),
                            args.preseed.resolve(strict=True), current)
        from tools import hia_generation_native_prepare as entry
        entry.unchanged(root, actual['preparation']['generation_composite_successor'])
        successor.require(actual['preparation']['base_commit'] == reviewed_head,
                          'native producer did not use the committed generation review')
        derived = sorted(actual['preparation']['changed_sources'])
        successor.require(len(derived) == len(set(derived))
                          and set(derived) <= set(old_files) | {successor.CONTRACT},
                          'actual generation preparation changed an undeclared native source')
        evidence = {'schema': 'hepta.hia.generation-native-contract-production.v1',
                    'status': 'native_produced', 'whole_native_delivery_qualified': False,
                    'predecessor_production_record': successor.IMMUTABLE_PREDECESSOR[successor.previous.EVIDENCE],
                    'actual_production': actual}
        status = 'native_contract_bound'
    names = sorted(set(successor.PREVIOUS_INPUTS) | set(derived))
    rows = {}
    for name in names:
        prior = old(name)
        if name not in successor.PREVIOUS_INPUTS:
            successor.require(sha256(prior).hexdigest() == old_files[name],
                              'derived native predecessor differs: ' + name)
        rows[name] = relation(name, prior, capture.read(name))
    evidence_raw = successor.canonical(evidence)
    selected = {
        'schema': 'hepta.hia.generation-package-source-successor.v1', 'status': status,
        'base_commit': successor.BASE_COMMIT,
        'source_relations': rows, 'derived_native_sources': derived,
        'reviewed_inputs': successor.REVIEWED_INPUTS,
        'additional_sdist_support': list(successor.ADDITIONAL_SUPPORT),
        'added_source_pins': {name: successor.pin(capture.read(name))
            for name in successor.ADDITIONAL_SUPPORT
            if name not in (successor.SELF, successor.PROFILE, successor.EVIDENCE)},
        'native_production_record': successor.pin(evidence_raw),
        'native_execution_claimed': False, 'whole_native_delivery_qualified': False,
    }
    retained = successor._retained(capture.read, selected)
    successor.require(successor.previous.source_profile(retained)['status'] == 'native_contract_bound',
                      'complete sealed current predecessor did not replay')
    if args.preparation is not None:
        successor.validate_production(evidence, current, selected, retained, read=capture.read)
    raw = successor.canonical(selected)
    helper = capture.read(successor.SELF)
    replacement, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, 'one complete generation profile binding required')
    capture.verify()
    (root / successor.EVIDENCE).write_bytes(evidence_raw)
    (root / successor.PROFILE).write_bytes(raw)
    (root / successor.SELF).write_bytes(replacement)
    print(json.dumps({'status': status, 'source_relations': len(rows),
        'additional_sdist_support': len(successor.ADDITIONAL_SUPPORT),
        'native_contract_written': False, 'previous_seal_written': False,
        'whole_native_delivery_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
