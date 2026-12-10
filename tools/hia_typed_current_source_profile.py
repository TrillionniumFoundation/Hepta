"""Select twelve explicit typed sources over the complete current 1912 domain.

This separate 1924-source profile keeps every current source and every retained
construction phase. It writes neither the default authority nor a contract on
import. The native contract producer and a fresh cold run remain mandatory.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools import hia_current_native_source_profile as current

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'typed-current-worker-source-1924-v1'
AUTHORITY = current.AUTHORITY
SELF = 'tools/hia_typed_current_source_profile.py'
CURRENT_PROFILE_PIN = (4201, '8de6b8edd0069c3baba2111df85c3fdbf266b4824f9fa743ff0794dd67548425')
PARENT_AUTHORITY_PIN = (115217, '9c91ed2a76c82c997815ff449ad5e5a47f5cc1806ecff1e549027675b6d2809f')
AUTHORITY_PIN = (115983, '07b69e011a3861d861e13505714cdb822c65ab3a03979abe906e8d6f6e2f2efd')
ADDITIONS = (
    'examples/hia_bootstrap/core_chain_workspace.hepta',
    'examples/hia_bootstrap/core_chain_workspace_json.hepta',
    'examples/hia_bootstrap/core_chain_workspace_materializer.hepta',
    'examples/hia_bootstrap/core_chain_workspace_projector.hepta',
    'examples/hia_bootstrap/core_typed_workspace.hepta',
    'examples/hia_bootstrap/core_typed_workspace_json.hepta',
    'examples/hia_bootstrap/core_typed_workspace_materializer.hepta',
    'examples/hia_bootstrap/core_typed_workspace_projector.hepta',
    'examples/hia_bootstrap/release_stage_typed_coordinator_v6.hiastd',
    'examples/hia_bootstrap/typed_native_coordinator_manifest.hepta',
    'examples/hia_bootstrap/typed_native_coordinator_packer.hepta',
    'tools/hia_typed_native_coordinator.S',
)
require, pin, encoded = current.require, current.pin, current.encoded
EXECUTED_SOURCE = Path(__file__).read_bytes()


def inverse_authority(raw):
    require(type(raw) is bytes and pin(raw) == AUTHORITY_PIN,
            'unreviewed complete typed current native source authority')
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {'schema', 'paths'}
            and value['schema'] == 'hepta.hia.native-source-authority.v1'
            and type(value['paths']) is list and len(value['paths']) == 1924
            and value['paths'] == sorted(set(value['paths'])) and encoded(value) == raw
            and set(ADDITIONS) <= set(value['paths']),
            'typed current native authority canonical domain differs')
    parent = encoded(dict(value, paths=[name for name in value['paths'] if name not in ADDITIONS]))
    require(pin(parent) == PARENT_AUTHORITY_PIN, 'complete 1912-source parent differs')
    current.inverse_authority(parent)
    require(encoded(dict(json.loads(parent), paths=sorted([*json.loads(parent)['paths'], *ADDITIONS]))) == raw,
            'complete typed authority forward replay differs')
    return parent


def compose_authority(raw):
    require(type(raw) is bytes, 'complete immutable source authority required')
    if pin(raw) == AUTHORITY_PIN:
        inverse_authority(raw)
        return raw
    require(pin(raw) == PARENT_AUTHORITY_PIN, 'explicit complete current 1912-source authority required')
    current.inverse_authority(raw)
    value = json.loads(raw)
    require(not set(ADDITIONS).intersection(value['paths']), 'typed addition already belongs to parent')
    result = encoded(dict(value, paths=sorted([*value['paths'], *ADDITIONS])))
    require(inverse_authority(result) == raw, 'typed authority complete inverse differs')
    return result


def checked_additions(root=ROOT):
    from tools.hia_native_worker_source_authority import checked_paths, _capture_source_bytes
    import stat
    root = Path(root).resolve(strict=True)
    require(checked_paths(ADDITIONS) == ADDITIONS, 'typed native source addition domain differs')
    result = {}
    for name in ADDITIONS:
        path = root / name
        require(all(not item.is_symlink() for item in (path, *path.parents) if item != root)
                and path.resolve(strict=True).is_relative_to(root), 'typed native source is redirected: ' + name)
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode), 'typed native source is not regular: ' + name)
        raw = _capture_source_bytes(path, before=before, follow_symlinks=False)
        require(bool(raw), 'typed native source is empty: ' + name)
        result[name] = dict(zip(('bytes', 'sha256'), pin(raw)))
    return result


def construction_function():
    # The complete old factory checks its own complete frozen dependencies.
    # Only its explicitly bound authority composition is selected here.
    factory = current.service.retained_function(current, 'construction_function',
        CURRENT_PROFILE_PIN, {'compose_authority': compose_authority})
    return factory()


def generate(root=ROOT, entry=True):
    root = Path(root).resolve(strict=True)
    inverse_authority((root / AUTHORITY).read_bytes())
    before = checked_additions(root)
    result = construction_function()(root, entry=entry)
    require(checked_additions(root) == before, 'typed native inputs changed during construction authoring')
    result['typed_current_source_profile'] = PROFILE
    result['typed_current_source_count'] = 1924
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--output-authority', type=Path,
                        help='write a new authority file for review; never overwrite the default')
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    parent = (root / AUTHORITY).read_bytes()
    raw = compose_authority(parent)
    additions = checked_additions(root)
    if args.output_authority is not None:
        with args.output_authority.open('xb') as stream:
            stream.write(raw)
    print(json.dumps({'schema': 'hepta.hia.typed-current-source-composition.v1',
        'profile': PROFILE, 'parent_source_count': 1912, 'source_count': 1924,
        'source_authority': dict(zip(('bytes', 'sha256'), pin(raw))),
        'native_additions': additions, 'default_authority_selected': parent == raw,
        'native_contract_produced': False, 'matching_source_cold_qualified': False,
        'production_activated': False}, sort_keys=True))


if __name__ == '__main__':
    main()
