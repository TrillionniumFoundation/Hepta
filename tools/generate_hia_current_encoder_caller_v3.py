"""Seal a distinct merged caller domain without changing older authorities."""
from __future__ import annotations

import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools import generate_hia_native_final_consumer_successor as author
from tools import hia_current_encoder_caller_v3 as current
from tools import hia_native_continuation_source as native


def generate(*, source_base=None, write=False, replace_pending=False):
    require, pin = current.require, current.pin
    require(not replace_pending or write, 'pending caller replacement requires explicit write mode')
    profile_path = ROOT / current.PROFILE
    previous = None
    if profile_path.exists():
        raw = profile_path.read_bytes()
        if current.PROFILE_PIN is None:
            require(raw == current.canonical(current.PENDING),
                    'unsealed merged caller template differs')
        else:
            require(pin(raw) == current.PROFILE_PIN,
                    'complete existing merged caller profile differs')
            previous = json.loads(raw)
            if source_base is None and not replace_pending:
                source_base = previous['source_base']['head']
    source_git = author.git_index(source_base or 'HEAD')
    index = source_git['entries']
    capture = current.package.Capture(ROOT)

    def committed(name):
        raw = capture.take(name)
        require(name in index and current.package.lineage.git_hash('blob', raw) == index[name]['blob']
                and stat.S_IMODE((ROOT / name).stat().st_mode) == int(index[name]['mode'], 8) & 0o777,
                'merged caller input differs from the committed source: ' + name)
        return raw

    retained = {}
    for name, expected in current.RETAINED_PROFILES.items():
        raw = committed(name)
        require(pin(raw) == expected, 'complete original caller authority differs: ' + name)
        retained[name] = json.loads(raw, object_pairs_hook=current.encoder.unique)
    original = retained['tests/fixtures/hia_current_encoder_caller_v2.json']
    original_v1 = retained['tests/fixtures/hia_current_encoder_caller_v1.json']
    require(all(original[field] == original_v1[field] for field in current.PLAN_FIELDS),
            'the two original complete caller plans differ')
    reader = capture.take(current.SELF)
    require(current.SELF in index
            and current.encoder.template(reader) == current.encoder.template(author.blob(index[current.SELF]['blob'])),
            'complete merged caller reader template differs from its committed source')

    selected = native.SourceInputs(ROOT, read=capture.take)
    require(selected.spec['release']['stages'] == current.RELEASE_STAGES,
            'merged caller requires the exact current native release stage')
    paths, cold = native.complete_native(capture.take(native.AUTHORITY), capture.take(native.COLD))
    require((len(paths), len(cold)) == current.SOURCE_PROFILES[current.SOURCE_PROFILE]
            and selected.spec['native']['authority_paths'] == paths
            and selected.spec['native']['cold_paths'] == cold,
            'merged caller requires the complete current native and cold catalogs')
    require(current.SELF in selected.base,
            'native source freeze must include the complete merged caller reader')
    native_reader_base = author.blob(selected.base[current.SELF]['blob'])
    require(current.encoder.template(native_reader_base) == current.encoder.template(reader)
            and current.package.lineage.git_hash('blob', native_reader_base)
                == selected.base[current.SELF]['blob'],
            'merged reader differs from the native Git base outside its profile declaration')
    manifest = current.package.manifest_names(committed(current.package.MANIFEST))
    inventory = current.package.lineage.literal_inventory(
        committed(current.package.INVENTORY), 'SOURCE_FILES')
    require(all(manifest.count(name) == inventory.count(name) == 1 for name in current.SUPPORT),
            'merged caller support must be explicitly registered exactly once')

    contract = committed(current.caller.CONTRACT)
    roles = current.resource_roles(contract)
    resources = current.resource_paths(roles)
    current.check_resource_registration(resources, manifest, inventory)
    require(set(roles['NATIVE_SOURCE_FILES']) <= set(paths),
            'complete merged resource registration differs')
    package_profile_raw = committed(current.package.PROFILE)
    require(pin(package_profile_raw) == current.package.PROFILE_PIN,
            'retained package profile changed')
    package_profile = json.loads(package_profile_raw)
    packed = committed(current.package.HISTORY)
    require(pin(packed) == package_profile['history']['compressed'],
            'complete retained package history differs')
    history = json.loads(current.package._inflate(packed, package_profile['history']['raw']))
    original_index = current.package.lineage.checked_git_index(history['source_base_git'])
    original_contract = author.blob(original_index[current.caller.CONTRACT]['blob'])
    require(current.package.lineage.git_hash('blob', original_contract)
            == original_index[current.caller.CONTRACT]['blob'],
            'complete retained contract Git endpoint differs')

    parents = set(original['parents']) | {'tools/hia_current_encoder_caller.py'}
    value = {
        'schema': current.SCHEMA,
        'scope': current.SCOPE,
        'source_base': {key: source_git[key] for key in ('head', 'tree')},
        'source_profile': current.SOURCE_PROFILE,
        'reader_template': pin(current.encoder.template(reader)),
        'support': {name: pin(committed(name)) for name in current.BOUND_SUPPORT},
        'parents': {name: pin(committed(name)) for name in sorted(parents)},
        'agent_relation': author.relation(current.caller.CONTRACT, original_contract, contract),
        **{field: deepcopy(original[field]) for field in current.PLAN_FIELDS},
        'test_sources': {name: pin(committed(name)) for name in original['test_sources']},
        'native_source': current.native_binding(selected),
        'native_reader_base': {
            'blob': selected.base[current.SELF]['blob'], **pin(native_reader_base),
            'base64': base64.b64encode(native_reader_base).decode('ascii')},
        'resource_roles': {name: list(values) for name, values in roles.items()},
        'retained_profiles': deepcopy(current.RETAINED_PROFILES),
        'qualification': deepcopy(current.QUALIFICATION),
    }
    raw = current.canonical(value)
    selected.verify()
    capture.verify()
    if write:
        if previous is not None:
            require(replace_pending and previous['schema'] == current.SCHEMA
                    and previous['qualification'] == value['qualification']
                    and previous['retained_profiles'] == value['retained_profiles']
                    and previous['agent_relation']['before'] == value['agent_relation']['before']
                    and all(previous[field] == value[field] for field in current.PLAN_FIELDS),
                    'pending merged caller replacement changed an original authority or plan')
        updated, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
            ('PROFILE_PIN = ' + repr(pin(raw))).encode(), reader)
        require(count == 1, 'one complete merged caller profile declaration required')
        profile_path.write_bytes(raw)
        (ROOT / current.SELF).write_bytes(updated)
    else:
        require(profile_path.read_bytes() == raw, 'complete merged caller profile regeneration differs')
    return {
        'profile': pin(raw), 'source_base': value['source_base'],
        'native_source_base': value['native_source']['source_base'],
        'native_sources': len(paths), 'cold_sources': len(cold),
        'release_stages': current.RELEASE_STAGES, 'resources': len(resources),
        'original_plan': len(value['test_ids']), 'ordinary_plan': len(value['ordinary_ids']),
        'older_authorities_rewritten': False, 'qualification': current.QUALIFICATION,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-base')
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--replace-pending', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(source_base=args.source_base, write=args.write,
                              replace_pending=args.replace_pending), sort_keys=True))
