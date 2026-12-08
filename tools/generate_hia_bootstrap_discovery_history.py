"""Record the complete, explicit Bootstrap discovery source successor.

The predecessor is the fixed D source, not a generated expected test result.
This file relation grants no semantic or execution qualification.
"""
from __future__ import annotations
import argparse
from difflib import SequenceMatcher
from hashlib import sha1, sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = 'tests/fixtures/hia_bootstrap_discovery_successor_v1.json'
PREDECESSOR_COMMIT = 'd5e29598a4834e65e283099c20b3cfb6cb69c0e2'
PREDECESSORS = {
    'hepta/hia_agent_service.py': '7351b80e8f8d46c6cf1988a56b5eb0d2acb5c31727e3d5e63bf5b6355d1e4525',
    'hepta/hia_service_bootstrap_native.py': '728f0dd36e2c0fee43bf0e1912444f7aec4c0fda80aacdfff90084eb0f9b74fa',
}
APPROVED_INPUTS = (
    'hepta/hia_agent_discovery_native.py',
    'hepta/hia_agent_describe_answer_native.py',
    'tools/generate_hia_agent_discovery.py',
    'examples/hia_bootstrap/agent_discovery.hepta',
    'examples/hia_bootstrap/agent_describe_answer.hepta',
    'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
    'tests/test_hia_service_bootstrap_discovery.py',
    'tests/test_hia_agent_tool_discovery.py',
)


def identity(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def relation(old, new):
    old_lines, new_lines = old.splitlines(keepends=True), new.splitlines(keepends=True)
    old_at, new_at = [0], [0]
    for row in old_lines:
        old_at.append(old_at[-1] + len(row))
    for row in new_lines:
        new_at.append(new_at[-1] + len(row))
    hunks = [{'old_offset': old_at[a], 'new_offset': new_at[c],
              'old_hex': b''.join(old_lines[a:b]).hex(), 'new_hex': b''.join(new_lines[c:d]).hex()}
             for op, a, b, c, d in SequenceMatcher(None, old_lines, new_lines, autojunk=False).get_opcodes()
             if op != 'equal']
    return {'old_bytes': len(old), 'new_bytes': len(new),
            'old_sha256': sha256(old).hexdigest(), 'new_sha256': sha256(new).hexdigest(), 'hunks': hunks}


def document(previous, current=ROOT):
    entries = {}
    for name, expected in PREDECESSORS.items():
        old, new = (previous / name).read_bytes(), (current / name).read_bytes()
        if sha256(old).hexdigest() != expected or old == new:
            raise ValueError('explicit complete D predecessor or successor differs: ' + name)
        entries[name] = {'prior': identity(old), 'current': identity(new), 'record': relation(old, new)}
    return {'schema': 'hepta.hia.bootstrap-discovery-source-successor.v1',
            'scope': 'HISTORICAL_FIVE_BODY_COMPATIBILITY_WITH_EXPLICIT_CURRENT_DISCOVERY',
            'predecessor_commit': PREDECESSOR_COMMIT, 'entries': entries,
            'approved_inputs': {name: identity((current / name).read_bytes()) for name in APPROVED_INPUTS},
            'generator': {'path': 'tools/generate_hia_bootstrap_discovery_history.py',
                          **identity((current / 'tools/generate_hia_bootstrap_discovery_history.py').read_bytes())},
            'qualification_granted': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous-source', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = (json.dumps(document(args.previous_source.resolve()), sort_keys=True, indent=2) + '\n').encode()
    target = ROOT / DESTINATION
    if args.check:
        if target.read_bytes() != raw:
            raise ValueError('complete discovery source successor differs from its declared inputs')
    else:
        target.write_bytes(raw)
    print(json.dumps({'path': DESTINATION, **identity(raw)}, sort_keys=True))


if __name__ == '__main__':
    main()
