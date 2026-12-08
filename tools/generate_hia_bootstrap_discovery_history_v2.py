"""Record current discovery and its original-reference entry as whole files.

The v1 fixture and generator remain unchanged evidence. This v2 relation adds
the explicit reference preparer successor and grants no semantic qualification.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))
from tools import generate_hia_bootstrap_discovery_history as original

SELF = 'tools/generate_hia_bootstrap_discovery_history_v2.py'
DESTINATION = 'tests/fixtures/hia_bootstrap_discovery_successor_v2.json'
PREPARATION = 'tests/hia_behavior_original_preparation.py'
PREPARATION_PRIOR = 'bd7bd67b309a414e95b5225acc24599d88041dcbb2bc8568df43dbf8f4273f2d'
ADDITIONAL_INPUTS = (
    'tools/generate_hia_bootstrap_discovery_history.py',
    'tests/fixtures/hia_bootstrap_discovery_successor_v1.json',
    'tools/hia_bootstrap_discovery_control_view.py',
)


def document(previous, current=ROOT):
    value = original.document(previous, current)
    old, new = (previous / PREPARATION).read_bytes(), (current / PREPARATION).read_bytes()
    if original.identity(old)['sha256'] != PREPARATION_PRIOR or old == new:
        raise ValueError('original reference preparation predecessor or successor differs')
    value['schema'] = 'hepta.hia.bootstrap-discovery-source-successor.v2'
    value['entries'][PREPARATION] = {'prior': original.identity(old), 'current': original.identity(new),
                                     'record': original.relation(old, new)}
    value['approved_inputs'].update({name: original.identity((current / name).read_bytes())
                                     for name in ADDITIONAL_INPUTS})
    value['generator'] = {'path': SELF, **original.identity((current / SELF).read_bytes())}
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous-source', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = (json.dumps(document(args.previous_source.resolve()), sort_keys=True, indent=2) + '\n').encode()
    target = ROOT / DESTINATION
    if args.check:
        if target.read_bytes() != raw:
            raise ValueError('complete discovery v2 successor differs from declared inputs')
    else:
        target.write_bytes(raw)
    print(json.dumps({'path': DESTINATION, **original.identity(raw)}, sort_keys=True))


if __name__ == '__main__':
    main()
