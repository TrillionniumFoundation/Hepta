"""Explicit 58-source retirement over the unchanged public/typed source domain.

Only actual current descriptors are captured. Historical catalog inverses do
not pretend the retired files remain physical. Native production, cold replay,
release-owner consumption and installation remain separate required gates.
"""
from __future__ import annotations
from contextlib import contextmanager
import json
import os
from pathlib import Path
import stat
from tools import hia_public_typed_source_profile as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_retirement_source_profile.py'
DOCUMENT = 'docs/HIA_CORE_NATIVE_RETIREMENT.json'
STAGE_TABLE = 'examples/hia_bootstrap/release_stage_sources.tsv'
PROFILE = 'native-custody-retirement-source-v1'
OPERATOR_PROFILE = 'native-custody-retirement-common-operator-source-v1'
SOURCE_COUNT = 1876
PARENT_SOURCE_COUNT = 1934
AUTHORITY, COLD_FILES, CONTRACT = previous.AUTHORITY, previous.COLD_FILES, previous.CONTRACT
PREVIOUS_PIN = (11268, '4b4081d0fc20532d3b017c865efa0dc16ff0cc0e03b8dbb8360d06cd27c8adcd')
DOCUMENT_PIN = (152793, 'e9a4b0dec3b52dab75a1780718ee37b74d97ddd1fa9336b013a2fa30bb964935')
AUTHORITY_PIN = (112750, 'a0baae33d78ff23197182b9f23914879a7fe9ac73cd4ca2d9e9f7e79acce6ff8')
COLD_PIN = (112728, '13887294e50e0146e756b7dc8ee9f42aea5f4e562075f1ec23981ca363884d6b')
STAGE_TABLE_PIN = (122399, '57ea8d0500c87262044af4e40a0fa6589e0c68bb2aea9881222fb1207b3f11de')
RETIRED = ('examples/hia_bootstrap/core_companion_worker_manifest_tables.hiastd', 'examples/hia_bootstrap/core_host_custody.hiadat', 'examples/hia_bootstrap/release_stage_worker_compat.hiastd', 'examples/hia_bootstrap/source_core_companion_manifest.hepta', 'examples/hia_bootstrap/source_core_companion_stage.hepta', 'examples/hia_bootstrap/source_core_companion_worker_manifest.hepta', 'examples/hia_bootstrap/source_core_host_custody.hepta', 'examples/hia_bootstrap/source_worker_install_bind_v1.hepta', 'examples/hia_bootstrap/source_worker_manifest_compat_v1.hepta', 'examples/hia_bootstrap/source_worker_manifest_current.hepta', 'examples/hia_bootstrap/worker_install_v1_byte_wrapper.hiastd', 'examples/hia_bootstrap/worker_install_v1_core_emitter.hiastd', 'examples/hia_bootstrap/worker_install_v1_core_lowering.hiastd', 'examples/hia_bootstrap/worker_install_v1_dag.hepta', 'examples/hia_bootstrap/worker_install_v1_entry.hepta', 'examples/hia_bootstrap/worker_install_v1_entry.hiastd', 'examples/hia_bootstrap/worker_install_v1_entry_bind.hepta', 'examples/hia_bootstrap/worker_install_v1_entry_packer.hepta', 'examples/hia_bootstrap/worker_install_v1_evaluate_full.hiastd', 'examples/hia_bootstrap/worker_install_v1_evaluate_intake.hiastd', 'examples/hia_bootstrap/worker_install_v1_evaluate_replay.hiastd', 'examples/hia_bootstrap/worker_install_v1_execution_observation.hiastd', 'examples/hia_bootstrap/worker_install_v1_helpers.hiastd', 'examples/hia_bootstrap/worker_install_v1_identity.hiastd', 'examples/hia_bootstrap/worker_install_v1_machine_object.hiastd', 'examples/hia_bootstrap/worker_install_v1_native.hiastd', 'examples/hia_bootstrap/worker_install_v1_owner.hepta', 'examples/hia_bootstrap/worker_install_v1_owner_packer.hepta', 'examples/hia_bootstrap/worker_install_v1_profile.hiastd', 'examples/hia_bootstrap/worker_install_v1_read.hiastd', 'examples/hia_bootstrap/worker_install_v1_readonly.hiastd', 'examples/hia_bootstrap/worker_install_v1_report.hiastd', 'examples/hia_bootstrap/worker_install_v1_service_slot_lease.hiastd', 'examples/hia_bootstrap/worker_install_v2_byte_wrapper.hiastd', 'examples/hia_bootstrap/worker_install_v2_core_emitter.hiastd', 'examples/hia_bootstrap/worker_install_v2_core_lowering.hiastd', 'examples/hia_bootstrap/worker_install_v2_dag.hepta', 'examples/hia_bootstrap/worker_install_v2_entry.hepta', 'examples/hia_bootstrap/worker_install_v2_entry.hiastd', 'examples/hia_bootstrap/worker_install_v2_entry_bind.hepta', 'examples/hia_bootstrap/worker_install_v2_entry_packer.hepta', 'examples/hia_bootstrap/worker_install_v2_evaluate_full.hiastd', 'examples/hia_bootstrap/worker_install_v2_evaluate_intake.hiastd', 'examples/hia_bootstrap/worker_install_v2_evaluate_replay.hiastd', 'examples/hia_bootstrap/worker_install_v2_execution_observation.hiastd', 'examples/hia_bootstrap/worker_install_v2_helpers.hiastd', 'examples/hia_bootstrap/worker_install_v2_identity.hiastd', 'examples/hia_bootstrap/worker_install_v2_machine_object.hiastd', 'examples/hia_bootstrap/worker_install_v2_native.hiastd', 'examples/hia_bootstrap/worker_install_v2_owner.hepta', 'examples/hia_bootstrap/worker_install_v2_owner_packer.hepta', 'examples/hia_bootstrap/worker_install_v2_profile.hiastd', 'examples/hia_bootstrap/worker_install_v2_read.hiastd', 'examples/hia_bootstrap/worker_install_v2_readonly.hiastd', 'examples/hia_bootstrap/worker_install_v2_report.hiastd', 'examples/hia_bootstrap/worker_install_v2_service_slot_lease.hiastd', 'examples/hia_bootstrap/worker_manifest_compat_v1_tables.hiastd', 'examples/hia_bootstrap/worker_manifest_current_tables.hiastd')
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, encoded = previous.require, previous.pin, previous.encoded
SERVICE, common = previous.SERVICE, previous.common
METADATA, CURRENT_METADATA = previous.METADATA, previous.CURRENT_METADATA
operator, RETAINED_RECEIPT = previous.operator, previous.RETAINED_RECEIPT
RECEIPT_PATH = previous.RECEIPT_PATH
metadata_predecessor, checked_receipt = previous.metadata_predecessor, previous.checked_receipt
receipt_function = previous.receipt_function
CAPTURE_PINS = {'tools/hia_native_worker_source_authority.py': (7697, 'd56f76367d941171bd18ba893dbeb888e2dd46aa793e4e427746fd3782f3868b'), 'tools/build_hia_native_distribution.py': (51201, 'da2bb4145aeecd99657edd251a6db5bfe8a3be2c880bce68d0651951d1408174')}
SOURCES = tuple(dict.fromkeys((*previous.SOURCES, SELF, DOCUMENT, STAGE_TABLE, *CAPTURE_PINS)))


def checked_previous():
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'retirement selector differs from executing bytes')
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            'complete public/typed selector differs')
    previous.checked_previous()
    require(RETIRED == tuple(sorted(set(RETIRED))) and len(RETIRED) == 58
            and SOURCE_COUNT == PARENT_SOURCE_COUNT - len(RETIRED)
            and not set(RETIRED).intersection(previous.ADDITIONS),
            'explicit retirement deletion domain differs')


def _current_catalog(value):
    # This independently named retirement endpoint has sorted object keys.
    # The complete historical schema-first endpoint is reconstructed above.
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def _inverse(raw, *, cold):
    checked_previous()
    key, count = ('files', SOURCE_COUNT - 1) if cold else ('paths', SOURCE_COUNT)
    expected = COLD_PIN if cold else AUTHORITY_PIN
    parent_pin = previous.COLD_PIN if cold else previous.AUTHORITY_PIN
    require(type(raw) is bytes and pin(raw) == expected,
            'complete retirement source catalog differs')
    value = json.loads(raw)
    fields = {'schema', 'mode', 'files'} if cold else {'schema', 'paths'}
    schema = 'hepta.hia.native-source-files.v1' if cold else 'hepta.hia.native-source-authority.v1'
    require(type(value) is dict and set(value) == fields and value['schema'] == schema
            and (not cold or value['mode'] == 'native_only')
            and type(value[key]) is list and len(value[key]) == count
            and value[key] == sorted(set(value[key])) and encoded(value) == raw
            and not set(RETIRED).intersection(value[key])
            and (not cold or CONTRACT not in value[key]),
            'retirement canonical closed source domain differs')
    retained_paths = sorted([*value[key], *RETIRED])
    parent_value = ({'schema': value['schema'], 'mode': value['mode'], 'files': retained_paths}
                    if cold else {'schema': value['schema'], 'paths': retained_paths})
    parent = encoded(parent_value)
    require(pin(parent) == parent_pin, 'complete retained public/typed catalog differs')
    (previous.inverse_cold if cold else previous.inverse_authority)(parent)
    require(_current_catalog(dict(json.loads(parent),
                         **{key: [name for name in json.loads(parent)[key] if name not in RETIRED]})) == raw,
            'complete retirement catalog forward replay differs')
    if cold:
        authority = _current_catalog({'schema': 'hepta.hia.native-source-authority.v1',
                             'paths': sorted([*value[key], CONTRACT])})
        require(pin(authority) == AUTHORITY_PIN and inverse_authority(authority),
                'retirement cold domain differs from authority minus its generated contract')
    return parent


def inverse_authority(raw):
    return _inverse(raw, cold=False)


def inverse_cold(raw):
    return _inverse(raw, cold=True)


def _compose(raw, *, cold):
    checked_previous()
    key = 'files' if cold else 'paths'
    expected = COLD_PIN if cold else AUTHORITY_PIN
    parent_pin = previous.COLD_PIN if cold else previous.AUTHORITY_PIN
    inverse = inverse_cold if cold else inverse_authority
    require(type(raw) is bytes, 'complete immutable retirement catalog required')
    if pin(raw) == expected:
        inverse(raw)
        return raw
    require(pin(raw) == parent_pin, 'complete retained public/typed catalog required')
    (previous.inverse_cold if cold else previous.inverse_authority)(raw)
    value = json.loads(raw)
    require(set(RETIRED) <= set(value[key]), 'predecessor lacks a named retired source')
    result = _current_catalog(dict(value, **{key: [name for name in value[key] if name not in RETIRED]}))
    require(inverse(result) == raw, 'retirement catalog inverse differs')
    return result


def compose_authority(raw):
    return _compose(raw, cold=False)


def compose_cold(raw):
    return _compose(raw, cold=True)


def inverse_stage_table(raw, document):
    checked_previous()
    require(type(document) is bytes and pin(document) == DOCUMENT_PIN,
            'complete retirement relation document differs')
    value = json.loads(document)
    require(encoded(value) == document
            and value['schema'] == 'hepta.hia.native-custody-retirement.v1'
            and tuple(row['path'] for row in value['deleted_native_sources']) == RETIRED,
            'complete deleted source identity inventory differs')
    require(pin(raw) == STAGE_TABLE_PIN, 'complete retirement stage table differs')
    retained = value['original_source_table']
    parent = retained['utf8'].encode()
    require(pin(parent) == (retained['bytes'], retained['sha256']),
            'complete original 37-stage table differs')
    from tools.generate_hia_release_extension_catalog import generated_table
    replay, report = generated_table(ROOT, source_table=parent)
    require(replay == raw and report['stages'] == 36 and report['publications'] == 152,
            'complete 37-to-36 source table forward replay differs')
    return parent


@contextmanager
def custody(root=ROOT, *, sources=SOURCES):
    checked_previous()
    with common.custody(root, sources=tuple(sources)) as rows:
        require(rows.get(SELF, (EXECUTED_SOURCE,))[0] == EXECUTED_SOURCE,
                'retirement selector differs from actual capture')
        yield rows


def _checked_authors(rows):
    checked_previous()
    def to_retained_typed(raw):
        return previous.inverse_authority(inverse_authority(raw))
    SERVICE.retained_function(previous, '_checked_authors', PREVIOUS_PIN,
        {'checked_previous': checked_previous, 'inverse_authority': to_retained_typed,
         'inverse_cold': inverse_cold})(rows)
    inverse_stage_table(rows[STAGE_TABLE][0], rows[DOCUMENT][0])
    for name, expected in CAPTURE_PINS.items():
        require(pin(rows[name][0]) == expected, 'complete retained native capture program differs: ' + name)


def current_physical_sources(root=ROOT):
    root = Path(root).resolve(strict=True)
    require(root == ROOT, 'retirement capture requires its actual executing checkout')
    with custody(root) as rows:
        _checked_authors(rows)
        paths = tuple(json.loads(rows[AUTHORITY][0])['paths'])
        # The original 1-MiB preparation selector remains unchanged above.
        # Whole native sources use the original full descriptor capture and
        # its existing 64-MiB per-file cold-source ceiling.
        from tools.hia_native_worker_source_authority import checked_paths, _capture_source_bytes
        require(checked_paths(paths) == paths, 'native source path domain differs')
        def read(root, name):
            path = root / name
            require(not any(item.is_symlink() for item in (path, *path.parents)),
                    'current native source is redirected: ' + name)
            before = path.lstat()
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                    and before.st_uid == os.geteuid() and 0 <= before.st_size <= 67108864,
                    'current native source is not one bounded owned regular file: ' + name)
            raw = _capture_source_bytes(path, before=before, follow_symlinks=False)
            stamp = (before.st_dev, before.st_ino, before.st_mode, before.st_uid,
                     before.st_gid, before.st_nlink, before.st_size,
                     before.st_mtime_ns, before.st_ctime_ns)
            return raw, stamp
        absent = lambda: not any((root / name).exists() or (root / name).is_symlink() for name in RETIRED)
        require(absent(), 'a retired source remains physical')
        result = {}
        for name in paths:
            raw, identity = read(root, name)
            result[name] = {'bytes': len(raw), 'sha256': pin(raw)[1], 'identity': identity}
        expected = previous.checked_additions(root)
        require(expected == {name: {'bytes': result[name]['bytes'], 'sha256': result[name]['sha256']}
                             for name in previous.ADDITIONS},
                'the original public/typed physical addition controls differ')
        for name in paths:
            raw, identity = read(root, name)
            require(result[name] == {'bytes': len(raw), 'sha256': pin(raw)[1], 'identity': identity},
                    'retirement source changed at terminal readback: ' + name)
        require(absent(), 'a retired source appeared during capture')
        return result


def graph(root=ROOT, *, entry=True):
    with custody(root) as rows:
        _checked_authors(rows)
        return common._graph_scope()['graph'](root, entry=entry)


def construction_function():
    return SERVICE.retained_function(previous, 'construction_function', PREVIOUS_PIN,
        {'checked_previous': checked_previous, 'graph': graph,
         'compose_authority': compose_authority})()


def generate(root=ROOT, entry=True):
    selected = SERVICE.retained_function(previous, 'generate', PREVIOUS_PIN,
        {'custody': custody, '_checked_authors': _checked_authors,
         'construction_function': construction_function, 'PROFILE': PROFILE,
         'SOURCE_COUNT': SOURCE_COUNT, 'OPERATOR_PROFILE': OPERATOR_PROFILE})
    result = selected(root, entry=entry)
    result['native_retirement_source_profile'] = result.pop('public_typed_source_profile')
    result['native_retirement_source_count'] = result.pop('public_typed_source_count')
    return result


def main():
    checked_previous()
    return SERVICE.retained_function(common, 'main', previous.COMMON_SOURCE_PIN,
        {'generate': generate, 'graph': graph, 'PROFILE': OPERATOR_PROFILE})()


if __name__ == '__main__':
    main()
