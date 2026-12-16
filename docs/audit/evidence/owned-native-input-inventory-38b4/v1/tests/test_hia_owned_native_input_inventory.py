"""Data-only fixtures: no source is compiled and no image/installer is run."""
from hashlib import sha256
import json
import struct
import unittest
from tools import hia_owned_native_input_inventory as subject

def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()

def identity(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def source_packet(files):
    return b'HIASXM01' + struct.pack('<3Q', len(files), 1, 0) + b''.join(
        struct.pack('<2Q', len(name.encode()), len(raw)) + sha256(raw).digest() + name.encode()
        for name, raw in sorted(files.items()))

def collection(files):
    """Independently serialize a small one-volume normal HIASET01 envelope."""
    volume = bytearray(b'HIAREL01' + struct.pack('<2Q', len(files), 0))
    rows = []
    for name, (mode, raw) in sorted(files.items()):
        name = name.encode('ascii')
        volume.extend(struct.pack('<3Q', len(name), mode, len(raw)) + name)
        relative = len(volume)
        rows.append(struct.pack('<5Q', len(name), mode, len(raw), 0, relative)
                    + sha256(raw).digest() + name)
        volume.extend(raw)
    index = b''.join(rows)
    start = 128 + len(index)
    total = start + len(volume)
    header = struct.pack('<8s7Q', b'HIASET01', 1, 1, len(files), start, total,
                         sum(len(raw) for _, raw in files.values()), 0)
    descriptor = struct.pack('<4Q', start, len(volume), 0, len(files)) + sha256(volume).digest()
    return header + descriptor + index + volume

def refresh_receipts(data, chain, construction):
    data['chain_raw'] = encoded(chain)
    data['chain_sha256'] = sha256(data['chain_raw']).hexdigest()
    data['construction_raw'] = encoded(construction)
    data['construction_sha256'] = sha256(data['construction_raw']).hexdigest()

def refresh_sources(data):
    chain, construction = map(json.loads, (data['chain_raw'], data['construction_raw']))
    raw = source_packet(data['source_bytes'])
    data['source_manifest_raw'] = raw
    construction['source_manifest'] = identity(raw)
    chain['post_bootstrap']['source_manifest'] = identity(raw)
    cold = json.loads(data['cold_raw'])
    cold['source_manifest'] = {name: sha256(buf).hexdigest()
                               for name, buf in data['source_bytes'].items()}
    data['cold_raw'] = encoded(cold)
    chain['cold'] = identity(data['cold_raw'])
    refresh_receipts(data, chain, construction)

def fixture():
    authority, contract_name = subject.AUTHORITY, subject.CONTRACT
    hia = 'examples/hia_bootstrap/data-only.hepta'
    sources = {authority: encoded({'schema': 'hepta.hia.native-source-authority.v1',
                                   'paths': sorted([authority, contract_name, hia])}),
               hia: b'data-only source; never compiled\n'}
    sources[contract_name] = encoded({
        'profile': 'data-only-protocol-fixture',
        'source_identity': {'files': {name: sha256(raw).hexdigest() for name, raw in sources.items()}},
        'native_cold_qualification': {'schema': 'hepta.hia.selfhost-cold-replay.v2',
                                    'qualification_wall_limit_seconds': 180,
                                    'cleanup_wall_limit_seconds': 3}})
    compiler = b'data-only B3 bytes, never executed'
    exporter = b'data-only exporter bytes, never executed'
    tools = {name: (0o500, ('data-only image: ' + name).encode())
             for name in ('hia-source-build', 'hia-release-build', 'hia-release-set')}
    package = collection(tools)
    checks = {name: True for name in (
        'export_manifest_matches_qualification', 'native_hia_toolchain_only',
        'nested_full_qualification_pass', 'nested_process_exit_zero',
        'no_ancestor_git_identity', 'no_bytecode_cache_created', 'fresh_home_and_tmp',
        'no_inherited_target_or_successor_images', 'origin_hashes_preserved',
        'owned_process_tree_cleanup_confirmed', 'source_export_hashes_preserved',
        'all_independent_references_before_B0', 'lossless_phase_archives_verified',
        'all_19_families_both_compilers')}
    cold = encoded({'schema': 'hepta.hia.selfhost-cold-replay.v2',
        'status': 'NATIVE_COLD_SELFHOST_REPLAY_PASS', 'returncode': 0,
        'profile': 'data-only-protocol-fixture', 'checks': checks,
        'source_manifest': {name: sha256(raw).hexdigest() for name, raw in sources.items()},
        'generation_sha256': [sha256(compiler).hexdigest()] * 3,
        'qualification_wall_limit_seconds': 180, 'cleanup_wall_limit_seconds': 3,
        'nested_wall_elapsed_ns': 123, 'cleanup_wall_elapsed_ns': 0})
    source_map = source_packet(sources)
    head = 'a' * 40
    construction = {'schema': 'hepta.hia.public-native-production-construction.v1',
        'passed': True, 'current_source_hashes_preserved': True,
        'target_or_successor_compiler_used': False, 'source_head': head,
        'source_manifest': identity(source_map), 'source_count': len(sources),
        'installed': {'hia-cold-source-export': identity(exporter)}}
    chain = {'schema': 'hepta.hia.current-native-production-chain.v1',
        'passed': True, 'whole_cold_qualified': True, 'source_pins_preserved': True,
        'native_product_construction_installation_and_rebuild': True,
        'installed_whole_source_rebuild_passed': True, 'source_head': head,
        'source_count': len(sources), 'generations': {name: identity(compiler) for name in ('B1','B2','B3')},
        'cold': identity(cold),
        'post_bootstrap': {'source_manifest': identity(source_map),
                          'installed': {name: dict(mode=mode, **identity(raw))
                                        for name, (mode, raw) in tools.items()}},
        'ordinary_release': dict(**identity(package), files=len(tools), source_attested=True),
        'installation': {'all_member_bytes_modes_and_identities_match': True,
                         'member_count': len(tools)}}
    data = dict(source_manifest_raw=source_map, source_bytes=sources, cold_raw=cold,
                compiler_raw=compiler, exporter_raw=exporter, package_raw=package)
    refresh_receipts(data, chain, construction)
    return data

class OwnedNativeInputDataTests(unittest.TestCase):
    def test_complete_layout_is_content_only_and_preserves_domains(self):
        data = fixture()
        before = dict(data, source_bytes=dict(data['source_bytes']))
        raw = subject.bind_inventory(**data)
        result = json.loads(raw)
        self.assertEqual(data, before)
        self.assertEqual(raw, subject.bind_inventory(**data))
        self.assertEqual(result['source_count'], 3)
        self.assertEqual(result['package']['members'], 3)
        self.assertEqual(result['owned_file_count'], 12)
        self.assertEqual(set(result['files']),
            set(subject.CONTROL_PATHS.values())
            | {'project/source/' + name for name in data['source_bytes']}
            | {result['native_root'] + '/' + name for name in (
                'hia-source-build', 'hia-release-build', 'hia-release-set')})
        self.assertEqual(result['ordinary_collection_member_limit'], 384)
        self.assertEqual(result['worker_package_byte_limit'], 536870912)
        self.assertEqual((result['qualification_seconds'], result['cleanup_seconds'],
                          result['native_rebuild_timeout_seconds']), (1830, 3, 1800))
        for key in ('physical_installation_observed', 'owned_input_rebuild_observed',
                    'target_executed', 'production_activated'):
            self.assertIs(result[key], False)

    def test_complete_sources_reject_missing_extra_or_changed_bytes(self):
        for kind in ('missing', 'extra', 'changed'):
            with self.subTest(kind=kind):
                data = fixture()
                name = 'examples/hia_bootstrap/data-only.hepta'
                if kind == 'missing':
                    del data['source_bytes'][name]
                elif kind == 'extra':
                    data['source_bytes']['docs/unselected.log'] = b'external log'
                else:
                    data['source_bytes'][name] += b'changed'
                with self.assertRaises(ValueError):
                    subject.bind_inventory(**data)

    def test_support_identity_is_checked_after_outer_pins_are_rebound(self):
        data = fixture()
        contract = json.loads(data['source_bytes'][subject.CONTRACT])
        contract['source_identity']['files']['examples/hia_bootstrap/data-only.hepta'] = '0' * 64
        data['source_bytes'][subject.CONTRACT] = encoded(contract)
        refresh_sources(data)
        with self.assertRaisesRegex(ValueError, 'support does not bind'):
            subject.bind_inventory(**data)

    def test_external_receipt_commitment_and_completed_chain_are_required(self):
        data = fixture()
        data['chain_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'commitment differs'):
            subject.bind_inventory(**data)
        for key in ('passed', 'whole_cold_qualified', 'source_pins_preserved',
                    'native_product_construction_installation_and_rebuild',
                    'installed_whole_source_rebuild_passed'):
            with self.subTest(flag=key):
                data = fixture()
                chain, construction = map(json.loads, (data['chain_raw'], data['construction_raw']))
                chain[key] = False
                refresh_receipts(data, chain, construction)
                with self.assertRaisesRegex(ValueError, 'complete original native chain'):
                    subject.bind_inventory(**data)

    def test_cold_pair_complete_obligations_and_original_time_bounds(self):
        data = fixture()
        data['compiler_raw'] += b'other generation'
        with self.assertRaisesRegex(ValueError, 'cold generations'):
            subject.bind_inventory(**data)
        for field, value in (('returncode', False), ('nested_wall_elapsed_ns', True),
                             ('nested_wall_elapsed_ns', 180000000001),
                             ('cleanup_wall_elapsed_ns', 3000000001),
                             ('checks', {'nested_full_qualification_pass': True})):
            with self.subTest(field=field, value=value):
                data = fixture()
                cold = json.loads(data['cold_raw'])
                cold[field] = value
                data['cold_raw'] = encoded(cold)
                chain, construction = map(json.loads, (data['chain_raw'], data['construction_raw']))
                chain['cold'] = identity(data['cold_raw'])
                refresh_receipts(data, chain, construction)
                with self.assertRaises(ValueError):
                    subject.bind_inventory(**data)

    def test_full_collection_bytes_not_only_outer_digest_are_checked(self):
        data = fixture()
        raw = bytearray(data['package_raw'])
        raw[-1] ^= 1
        data['package_raw'] = bytes(raw)
        chain, construction = map(json.loads, (data['chain_raw'], data['construction_raw']))
        chain['ordinary_release'].update(identity(data['package_raw']))
        refresh_receipts(data, chain, construction)
        with self.assertRaisesRegex(ValueError, 'volume digest'):
            subject.bind_inventory(**data)

    def test_exporter_and_installed_tools_keep_actual_producer_binding(self):
        data = fixture()
        data['exporter_raw'] += b'other exporter'
        with self.assertRaisesRegex(ValueError, 'construction-owned native exporter'):
            subject.bind_inventory(**data)
        for name in ('hia-source-build', 'hia-release-build', 'hia-release-set'):
            with self.subTest(name=name):
                data = fixture()
                chain, construction = map(json.loads, (data['chain_raw'], data['construction_raw']))
                chain['post_bootstrap']['installed'][name]['sha256'] = '0' * 64
                refresh_receipts(data, chain, construction)
                with self.assertRaisesRegex(ValueError, 'post-bootstrap producer'):
                    subject.bind_inventory(**data)

    def test_original_binary_domains_and_no_trailing_source_data(self):
        data = fixture()
        data['source_manifest_raw'] += b'unclaimed'
        with self.assertRaisesRegex(ValueError, 'invalid complete source map'):
            subject.bind_inventory(**data)
        data = fixture()
        raw = bytearray(data['package_raw'])
        struct.pack_into('<Q', raw, 24, 385)
        data['package_raw'] = bytes(raw)
        chain, construction = map(json.loads, (data['chain_raw'], data['construction_raw']))
        chain['ordinary_release'].update(identity(data['package_raw']))
        refresh_receipts(data, chain, construction)
        with self.assertRaisesRegex(ValueError, 'member domain'):
            subject.bind_inventory(**data)

if __name__ == '__main__':
    unittest.main(verbosity=2)
