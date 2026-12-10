"""Bind one explicit public/typed native source domain to its full predecessor.

The complete old authority and cold input catalogs are recovered byte for byte.
The original COMMON metadata, construction graph, seven roots, sixty phases,
source limits and owner deadlines remain independently checked. This profile
does not itself grant native production, cold or installed qualification.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
from types import SimpleNamespace

from tools import hia_typed_current_source_profile as previous
from tools import hia_common_operator_successor as common

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_public_typed_source_profile.py'
PROFILE = 'public-typed-native-source-v1'
OPERATOR_PROFILE = 'public-typed-common-operator-source-v1'
AUTHORITY = previous.AUTHORITY
COLD_FILES = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PARENT_SOURCE_COUNT = 1924
SOURCE_COUNT = 1934
PARENT_AUTHORITY_PIN = previous.AUTHORITY_PIN
PARENT_COLD_PIN = (115961, '528ba037e3fa136d49610f92af1d67d5b2061d7d42ac37e873df28711c28341b')
AUTHORITY_PIN = (116577, 'b9a17f7b5741ca22b851f0d13cbf779185eb827b5d0d97160192d87d26558c19')
COLD_PIN = (116555, '5a2d00cb3945dd4eadc75427cd768c107bb00b1775f15df70b2602f98fbe4721')
PREVIOUS_SOURCE_PIN = (6370, 'ecb57fa01c3020ffe6b0539a7189e1bff6786aba5007ea4a0b16ef01fb9af0c8')
COMMON_SOURCE_PIN = (7847, 'f724e20023fb7105399c1c1679e144f2158de3d57aa10c7c137f68da99efa7fd')
ADDITIONS = (
    'docs/HIA_PUBLIC_SELFHOST_CONTAINER.json',
    'examples/hia_bootstrap/core_cli/source_input.hepta',
    'examples/hia_bootstrap/core_public_json_cli_packer.hepta',
    'examples/hia_bootstrap/core_public_json_frontend.hepta',
    'examples/hia_bootstrap/core_public_release_packer.hepta',
    'examples/hia_bootstrap/core_public_selfhost_owner.hepta',
    'examples/hia_bootstrap/core_public_selfhost_owner_packer.hepta',
    'examples/hia_bootstrap/release_stage_public_selfhost.hiastd',
    'examples/hia_bootstrap/worker_candidate_typed.hepta',
    'tools/hia_public_selfhost_owner.S',
)
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, encoded = previous.require, previous.pin, previous.encoded
SERVICE = common.SERVICE
current = previous.current
METADATA, CURRENT_METADATA = common.METADATA, common.CURRENT_METADATA
operator, RETAINED_RECEIPT = common.operator, common.RETAINED_RECEIPT
RECEIPT_PATH = common.RECEIPT_PATH
metadata_predecessor, checked_receipt = common.metadata_predecessor, common.checked_receipt
receipt_function = common.receipt_function
SOURCES = tuple(dict.fromkeys((*common.SOURCES, SELF, COLD_FILES)))


def checked_previous():
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'public/typed source profile differs from its executing bytes')
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_SOURCE_PIN
            and pin(Path(common.__file__).read_bytes()) == COMMON_SOURCE_PIN,
            'complete retained typed/COMMON source reader differs')
    require(ADDITIONS == tuple(sorted(set(ADDITIONS)))
            and SOURCE_COUNT == PARENT_SOURCE_COUNT + len(ADDITIONS),
            'explicit public/typed source addition count or order differs')


def inverse_authority(raw):
    checked_previous()
    require(type(raw) is bytes and pin(raw) == AUTHORITY_PIN,
            'unreviewed complete public/typed native source authority')
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {'schema', 'paths'}
            and value['schema'] == 'hepta.hia.native-source-authority.v1'
            and type(value['paths']) is list and len(value['paths']) == SOURCE_COUNT
            and value['paths'] == sorted(set(value['paths']))
            and encoded(value) == raw and set(ADDITIONS) <= set(value['paths']),
            'public/typed authority canonical closed domain differs')
    parent = encoded(dict(value, paths=[n for n in value['paths'] if n not in ADDITIONS]))
    require(pin(parent) == PARENT_AUTHORITY_PIN
            and len(json.loads(parent)['paths']) == PARENT_SOURCE_COUNT,
            'complete retained 1924-source authority differs')
    previous.inverse_authority(parent)
    replay = encoded(dict(json.loads(parent),
                          paths=sorted([*json.loads(parent)['paths'], *ADDITIONS])))
    require(replay == raw, 'complete public/typed authority forward replay differs')
    return parent


def compose_authority(raw):
    checked_previous()
    require(type(raw) is bytes, 'complete immutable native authority required')
    if pin(raw) == AUTHORITY_PIN:
        inverse_authority(raw)
        return raw
    require(pin(raw) == PARENT_AUTHORITY_PIN, 'explicit complete retained authority required')
    previous.inverse_authority(raw)
    value = json.loads(raw)
    require(not set(ADDITIONS).intersection(value['paths']),
            'public/typed addition already belongs to retained authority')
    result = encoded(dict(value, paths=sorted([*value['paths'], *ADDITIONS])))
    require(inverse_authority(result) == raw, 'public/typed authority inverse differs')
    return result


def inverse_cold(raw):
    checked_previous()
    require(type(raw) is bytes and pin(raw) == COLD_PIN,
            'unreviewed complete public/typed cold input catalog')
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {'schema', 'mode', 'files'}
            and value['schema'] == 'hepta.hia.native-source-files.v1'
            and value['mode'] == 'native_only'
            and type(value['files']) is list and len(value['files']) == SOURCE_COUNT - 1
            and value['files'] == sorted(set(value['files']))
            and encoded(value) == raw and CONTRACT not in value['files']
            and set(ADDITIONS) <= set(value['files']),
            'public/typed cold input canonical closed domain differs')
    parent = encoded(dict(value, files=[n for n in value['files'] if n not in ADDITIONS]))
    require(pin(parent) == PARENT_COLD_PIN, 'complete retained cold input catalog differs')
    authority = encoded({'schema': 'hepta.hia.native-source-authority.v1',
                         'paths': sorted([*value['files'], CONTRACT])})
    require(pin(authority) == AUTHORITY_PIN and inverse_authority(authority),
            'cold inputs do not equal the selected authority minus its generated contract')
    require(encoded(dict(json.loads(parent),
                         files=sorted([*json.loads(parent)['files'], *ADDITIONS]))) == raw,
            'complete cold input catalog forward replay differs')
    return parent


def compose_cold(raw):
    checked_previous()
    require(type(raw) is bytes, 'complete immutable cold input catalog required')
    if pin(raw) == COLD_PIN:
        inverse_cold(raw)
        return raw
    require(pin(raw) == PARENT_COLD_PIN, 'explicit complete retained cold input catalog required')
    value = json.loads(raw)
    require(CONTRACT not in value['files'] and not set(ADDITIONS).intersection(value['files']),
            'retained cold catalog includes an added source or its own generated contract')
    result = encoded(dict(value, files=sorted([*value['files'], *ADDITIONS])))
    require(inverse_cold(result) == raw, 'public/typed cold catalog inverse differs')
    return result


def checked_additions(root=ROOT):
    from tools.hia_native_worker_source_authority import checked_paths, _capture_source_bytes
    import stat
    checked_previous()
    root = Path(root).resolve(strict=True)
    require(root == ROOT and checked_paths(ADDITIONS) == ADDITIONS,
            'public/typed additions require the exact executing source checkout')
    result = {}
    for name in ADDITIONS:
        path = root / name
        require(all(not p.is_symlink() for p in (path, *path.parents) if p != root)
                and path.resolve(strict=True).is_relative_to(root),
                'public/typed source is redirected: ' + name)
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                'public/typed source is not a singly linked regular file: ' + name)
        raw = _capture_source_bytes(path, before=before, follow_symlinks=False)
        require(bool(raw), 'public/typed native source is empty: ' + name)
        result[name] = dict(zip(('bytes', 'sha256'), pin(raw)))
    return result


@contextmanager
def custody(root=ROOT, *, sources=SOURCES):
    checked_previous()
    with common.custody(root, sources=tuple(sources)) as captured:
        require(captured.get(SELF, (EXECUTED_SOURCE,))[0] == EXECUTED_SOURCE,
                'public/typed source selector differs from physical capture')
        yield captured


def _checked_authors(rows):
    """Keep all original author checks; select the complete explicit domain inverse."""
    checked_previous()
    def retained_authority(raw):
        return previous.inverse_authority(inverse_authority(raw))
    typed = SimpleNamespace(**dict(vars(previous), inverse_authority=retained_authority))
    checker = SERVICE.retained_function(common, '_checked_authors', COMMON_SOURCE_PIN,
                                         {'typed': typed})
    checker(rows)
    if COLD_FILES in rows:
        inverse_cold(rows[COLD_FILES][0])
    else:
        # The original producer republishes this derived catalog even when its
        # complete bytes are identical. Check current physical custody here;
        # never label a later rewritten descriptor as an immutable old input.
        with common.custody(ROOT, sources=(COLD_FILES,)) as cold:
            inverse_cold(cold[COLD_FILES][0])


def graph(root=ROOT, *, entry=True):
    with custody(root) as rows:
        _checked_authors(rows)
        return common._graph_scope()['graph'](root, entry=entry)


def construction_function():
    checked_previous()
    borrowed = SimpleNamespace(__file__=operator.retained.__file__,
        PROFILE=operator.retained.PROFILE, graph=graph)
    factory = SERVICE.retained_function(previous.current, 'construction_function',
        previous.CURRENT_PROFILE_PIN, {'borrowed': borrowed,
                                      'compose_authority': compose_authority})
    return factory()


def generate(root=ROOT, entry=True):
    root = Path(root).resolve(strict=True)
    with custody(root) as rows:
        _checked_authors(rows)
        before = checked_additions(root)
        result = construction_function()(root, entry=entry)
        require(checked_additions(root) == before,
                'public/typed native additions changed during construction authoring')
        require(len(result['stages']) == 7 and result['maximum_stage_imports'] <= 64,
                'original construction topology or import limit differs')
        result['public_typed_source_profile'] = PROFILE
        result['public_typed_source_count'] = SOURCE_COUNT
        result['common_operator_workspace_profile'] = OPERATOR_PROFILE
        return result


def main():
    checked_previous()
    return SERVICE.retained_function(common, 'main', COMMON_SOURCE_PIN,
        {'generate': generate, 'graph': graph, 'PROFILE': OPERATOR_PROFILE})()


if __name__ == '__main__':
    main()
