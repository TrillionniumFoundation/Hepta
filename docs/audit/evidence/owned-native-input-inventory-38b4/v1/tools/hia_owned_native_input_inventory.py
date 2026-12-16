"""Pure-data contract for an installation-owned native input layout.

Bind actual source, B3/cold, exporter and ordinary collection bytes to original
receipts. No installation, image execution, namespace or rebuild occurs here.
The normal installer must materialize this inventory and verify physical files;
this document is never an installation or owned-input rebuild receipt.
"""
from __future__ import annotations
from hashlib import sha256
import json
import re
from tools.hia_native_cold_chain import collection_members, manifest

SCHEMA = 'hepta.hia.owned-native-input-inventory.v1'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
MAX_FILE = 67108864
MAX_PACKAGE = 536870912
MAX_MANIFEST = 1048576
MEMBER_LIMIT = 384
CONTROL_PATHS = {
    'compiler': 'inputs/B3.flat', 'cold': 'inputs/final-cold.json',
    'source_manifest': 'inputs/source.manifest.hiasxm',
    'chain_receipt': 'inputs/chain-receipt.json',
    'construction_receipt': 'inputs/construction-receipt.json',
    'exporter': 'bin/hia-cold-source-export',
}
COLD_CHECKS = frozenset({
    'export_manifest_matches_qualification', 'native_hia_toolchain_only',
    'nested_full_qualification_pass', 'nested_process_exit_zero',
    'no_ancestor_git_identity', 'no_bytecode_cache_created', 'fresh_home_and_tmp',
    'no_inherited_target_or_successor_images', 'origin_hashes_preserved',
    'owned_process_tree_cleanup_confirmed', 'source_export_hashes_preserved',
    'all_independent_references_before_B0', 'lossless_phase_archives_verified',
    'all_19_families_both_compilers',
})

def require(condition, message):
    if not condition:
        raise ValueError('owned native input inventory: ' + message)

def pin(raw):
    require(type(raw) is bytes, 'complete immutable bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def _integer(value, lower, upper):
    return type(value) is int and lower <= value <= upper

def _digest(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None

def _pairs(items):
    result = {}
    for name, value in items:
        require(name not in result, 'duplicate JSON member')
        result[name] = value
    return result

def _document(raw, maximum=MAX_FILE):
    require(type(raw) is bytes and 1 <= len(raw) <= maximum, 'JSON extent differs')
    def invalid(value):
        raise ValueError('owned native input inventory: non-JSON number ' + value)
    result = json.loads(raw, object_pairs_hook=_pairs, parse_constant=invalid)
    require(type(result) is dict, 'JSON object required')
    return result

def _record_pin(record):
    require(type(record) is dict and _integer(record.get('bytes'), 0, 1 << 40)
            and _digest(record.get('sha256')), 'receipt content pin differs')
    return {name: record[name] for name in ('bytes', 'sha256')}

def _same(raw, record, label):
    require(pin(raw) == _record_pin(record), label + ' complete bytes differ')

def _canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'),
                       ensure_ascii=True, allow_nan=False) + '\n').encode('ascii')

def bind_inventory(*, chain_raw, chain_sha256, construction_raw,
                   construction_sha256, source_manifest_raw, source_bytes,
                   cold_raw, compiler_raw, exporter_raw, package_raw):
    """Read full content and return a layout; perform no filesystem/execution IO.

    Receipt hashes are external caller commitments. A complete original chain
    is required, but its pass is not upgraded to installation-owned closure.
    """
    require(__debug__, 'retained parser assertions must remain enabled')
    require(_digest(chain_sha256) and _digest(construction_sha256),
            'external original receipt commitments required')
    require(pin(chain_raw)['sha256'] == chain_sha256
            and pin(construction_raw)['sha256'] == construction_sha256,
            'original receipt commitment differs')
    chain = _document(chain_raw, MAX_MANIFEST)
    construction = _document(construction_raw, MAX_MANIFEST)
    require(chain.get('schema') == 'hepta.hia.current-native-production-chain.v1'
            and all(chain.get(name) is True for name in (
                'passed', 'whole_cold_qualified', 'source_pins_preserved',
                'native_product_construction_installation_and_rebuild',
                'installed_whole_source_rebuild_passed')),
            'complete original native chain is required')
    head = chain.get('source_head')
    require(type(head) is str and re.fullmatch('[0-9a-f]{40}', head) is not None,
            'complete source commit is required')
    require(construction.get('schema') == 'hepta.hia.public-native-production-construction.v1'
            and construction.get('passed') is True
            and construction.get('current_source_hashes_preserved') is True
            and construction.get('target_or_successor_compiler_used') is False
            and construction.get('source_head') == head,
            'construction receipt does not bind the same complete source')
    require(type(source_manifest_raw) is bytes and len(source_manifest_raw) <= MAX_MANIFEST,
            'complete native source manifest exceeds its original bound')
    try:
        sources = manifest(source_manifest_raw)
    except (AssertionError, UnicodeError, ValueError) as error:
        raise ValueError('owned native input inventory: invalid complete source map') from error
    require(type(source_bytes) is dict and set(source_bytes) == set(sources),
            'all and only declared source buffers are required')
    captured_sources = dict(source_bytes)
    for name, expected in sources.items():
        raw = captured_sources[name]
        require(type(raw) is bytes and len(raw) <= MAX_FILE, 'native source file bound differs')
        require(not raw.startswith(b'\x7fELF')
                and name.rsplit('.', 1)[-1].lower() not in (
                    'py', 'pyc', 'rs', 'flat', 'so', 'o', 'elf', 'whl'),
                'native source map contains a target or host program')
        _same(raw, expected, 'source ' + name)
    require(AUTHORITY in sources and CONTRACT in sources,
            'complete authority and support contract are required')
    authority = _document(captured_sources[AUTHORITY])
    contract = _document(captured_sources[CONTRACT])
    require(set(authority) == {'schema', 'paths'}
            and authority['schema'] == 'hepta.hia.native-source-authority.v1'
            and authority['paths'] == sorted(sources),
            'authority does not equal the complete source map')
    expected_identity = {name: row['sha256'] for name, row in sources.items() if name != CONTRACT}
    require(type(contract.get('source_identity')) is dict
            and contract['source_identity'].get('files') == expected_identity,
            'support does not bind all non-self source bytes')
    cold_policy = contract.get('native_cold_qualification')
    require(type(cold_policy) is dict
            and cold_policy.get('schema') == 'hepta.hia.selfhost-cold-replay.v2'
            and type(cold_policy.get('qualification_wall_limit_seconds')) is int
            and cold_policy['qualification_wall_limit_seconds'] == 180
            and type(cold_policy.get('cleanup_wall_limit_seconds')) is int
            and cold_policy['cleanup_wall_limit_seconds'] == 3,
            'source contract cold budget differs')
    post = chain.get('post_bootstrap')
    require(type(post) is dict, 'completed post-bootstrap receipt is required')
    _same(source_manifest_raw, post.get('source_manifest'), 'post-bootstrap source map')
    _same(source_manifest_raw, construction.get('source_manifest'), 'construction source map')
    require(_integer(chain.get('source_count'), 1, 4096)
            and _integer(construction.get('source_count'), 1, 4096)
            and chain['source_count'] == construction['source_count'] == len(sources),
            'complete source counts differ')
    for name, raw in (('compiler', compiler_raw), ('exporter', exporter_raw), ('cold', cold_raw)):
        require(type(raw) is bytes and 1 <= len(raw) <= MAX_FILE,
                name + ' exceeds its original per-file bound')
    cold = _document(cold_raw)
    require(cold.get('schema') == 'hepta.hia.selfhost-cold-replay.v2'
            and cold.get('status') == 'NATIVE_COLD_SELFHOST_REPLAY_PASS'
            and type(cold.get('returncode')) is int and cold['returncode'] == 0
            and type(contract.get('profile')) is str
            and cold.get('profile') == contract['profile']
            and cold.get('source_manifest') == {name: row['sha256'] for name, row in sources.items()},
            'cold report does not bind the complete owned source map')
    checks = cold.get('checks')
    require(type(checks) is dict and set(checks) == COLD_CHECKS
            and all(value is True for value in checks.values()),
            'all original cold obligations are required')
    require(type(cold.get('qualification_wall_limit_seconds')) is int
            and cold['qualification_wall_limit_seconds'] == 180
            and type(cold.get('cleanup_wall_limit_seconds')) is int
            and cold['cleanup_wall_limit_seconds'] == 3
            and _integer(cold.get('nested_wall_elapsed_ns'), 1, 180000000000)
            and _integer(cold.get('cleanup_wall_elapsed_ns'), 0, 3000000000),
            'original completed cold timing bounds differ')
    compiler_pin = pin(compiler_raw)
    require(cold.get('generation_sha256') == [compiler_pin['sha256']] * 3,
            'cold generations do not equal the actual owned compiler')
    generations = chain.get('generations')
    require(type(generations) is dict, 'original generation pins are required')
    for generation in ('B1', 'B2', 'B3'):
        require(_record_pin(generations.get(generation)) == compiler_pin,
                'original generation differs from owned B3')
    _same(cold_raw, chain.get('cold'), 'original cold report')
    construction_tools = construction.get('installed')
    require(type(construction_tools) is dict, 'constructed tool inventory is required')
    _same(exporter_raw, construction_tools.get('hia-cold-source-export'),
          'construction-owned native exporter')
    release = chain.get('ordinary_release')
    installation = chain.get('installation')
    require(type(release) is dict and release.get('source_attested') is True
            and type(installation) is dict
            and installation.get('all_member_bytes_modes_and_identities_match') is True,
            'original ordinary release and installation receipts are required')
    require(type(package_raw) is bytes and 64 <= len(package_raw) <= MAX_PACKAGE,
            'ordinary release exceeds the original 512 MiB package bound')
    _same(package_raw, release, 'ordinary collection')
    members, collection = collection_members(package_raw, release['sha256'])
    require(_integer(release.get('files'), 1, MEMBER_LIMIT)
            and _integer(installation.get('member_count'), 1, MEMBER_LIMIT)
            and release['files'] == installation['member_count'] == len(members),
            'ordinary collection and installation member counts differ')
    installed_tools = post.get('installed')
    require(type(installed_tools) is dict, 'post-bootstrap tool inventory is required')
    for name in ('hia-source-build', 'hia-release-build', 'hia-release-set'):
        member = members.get(name)
        require(type(member) is dict and member.get('mode') == 0o500,
                'required native package tool is absent: ' + name)
        require(_record_pin(member) == _record_pin(installed_tools.get(name)),
                'installed tool differs from its post-bootstrap producer: ' + name)
    controls = {
        'compiler': compiler_raw, 'cold': cold_raw,
        'source_manifest': source_manifest_raw, 'chain_receipt': chain_raw,
        'construction_receipt': construction_raw, 'exporter': exporter_raw,
    }
    native_root = 'depot/' + release['sha256']
    files = {CONTROL_PATHS[name]: dict(mode=0o500 if name == 'exporter' else 0o400,
                                      **pin(raw)) for name, raw in controls.items()}
    files.update({'project/source/' + name: dict(mode=0o400, **row)
                  for name, row in sources.items()})
    files.update({native_root + '/' + name: {key: row[key] for key in ('mode', 'bytes', 'sha256')}
                  for name, row in members.items()})
    require(len(files) == len(controls) + len(sources) + len(members),
            'owned layout contains overlapping paths')
    result = {
        'schema': SCHEMA, 'kind': 'complete-content-inventory', 'source_head': head,
        'basis': {'chain_receipt': pin(chain_raw), 'construction_receipt': pin(construction_raw)},
        'source_root': 'project/source', 'native_root': native_root,
        'source_manifest': pin(source_manifest_raw), 'source_count': len(sources),
        'controls': {name: CONTROL_PATHS[name] for name in controls},
        'package': dict(**pin(package_raw), members=len(members), volumes=collection['volumes']),
        'files': dict(sorted(files.items())), 'owned_file_count': len(files),
        'owned_bytes': sum(row['bytes'] for row in files.values()),
        'ordinary_collection_member_limit': MEMBER_LIMIT, 'worker_package_byte_limit': MAX_PACKAGE,
        'qualification_seconds': 1830, 'cleanup_seconds': 3,
        'native_rebuild_timeout_seconds': 1800,
        'physical_installation_observed': False, 'owned_input_rebuild_observed': False,
        'target_executed': False, 'production_activated': False,
    }
    require(source_bytes == captured_sources, 'source dictionary changed during data admission')
    raw = _canonical(result)
    require(len(raw) <= MAX_MANIFEST, 'complete inventory exceeds original 1 MiB bound')
    return raw
