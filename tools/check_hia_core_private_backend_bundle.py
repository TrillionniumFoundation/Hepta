"""Check a complete current-Core build bundle as data; never execute its images.

The command binds the fixed source profile and every complete portable file,
checks embedded link objects against the exported objects, then uses the
independent object/image readers. Passing this check grants no execution or
arbitrary pointer authority and does not prove source-to-ISA refinement.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import stat
import struct
import sys


BUILDER_BYTES = 19400
BUILDER_SHA256 = 'b666ccdfcb561445dc39b08ffb4da10672e5a6b144000e20270875cbabbe2356'
LINK_MODULES = {
    'core-private-image': ('core_library', 'core_entry'),
    'producer-private-image': ('core_module_object',),
    'linker-private-image': ('core_module_linker',),
}
OBJECT_LABELS = {
    'core_library': 'core-library-object', 'core_entry': 'core-entry-object',
    'core_module_object': 'producer-own-object', 'core_module_linker': 'linker-own-object',
}
MANIFEST_FIELDS = frozenset((
    'schema', 'profile', 'profile_sha256', 'builder', 'seed', 'source_inputs',
    'native_calls', 'all_products_match_profile', 'selfhost_flat_equals_seed',
    'files', 'entries', 'requires_private_owner_adapter', 'os_entry',
    'whole_tree_release_qualified', 'source_body_to_ISA_refinement_proved',
    'arbitrary_pointer_ownership_proved', 'other_architectures_qualified',
))


def need(value, message):
    if not value:
        raise ValueError(message)


@contextmanager
def checked_builder(root):
    path = root / 'tools/build_hia_core_private_backend.py'

    def identity():
        value = path.lstat()
        need(stat.S_ISREG(value.st_mode) and value.st_nlink == 1
             and not any(part.is_symlink() for part in (path, *path.parents)),
             'builder must be an ordinary bound source file')
        return tuple(getattr(value, field) for field in (
            'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
            'st_size', 'st_mtime_ns', 'st_ctime_ns'))

    before = identity()
    raw = path.read_bytes()
    need(len(raw) == BUILDER_BYTES and sha256(raw).hexdigest() == BUILDER_SHA256
         and identity() == before, 'complete builder source identity differs')
    name = '_hia_private_bundle_checked_builder'
    need(name not in sys.modules, 'bundle checker namespace is already active')
    spec = importlib.util.spec_from_file_location(name, path)
    builder = importlib.util.module_from_spec(spec)
    sys.modules[name] = builder
    try:
        exec(compile(raw, str(path), 'exec'), builder.__dict__)
        yield builder
        need(identity() == before and path.read_bytes() == raw and identity() == before,
             'builder source changed during complete bundle read')
    finally:
        sys.modules.pop(name, None)


def check_bundle(root, bundle):
    root, bundle = Path(root).absolute(), Path(bundle).absolute()
    need('..' not in root.parts and '..' not in bundle.parts, 'bundle path must not traverse a parent')
    need(bundle.is_dir() and not any(part.is_symlink() for part in (bundle, *bundle.parents)),
         'bundle must be a directory without symbolic links')
    with checked_builder(root) as builder:
        bound = []

        def read(path, expected=None):
            value = builder.bind(path, expected)
            bound.append(value)
            return value.raw

        profile_raw = read(root / builder.PROFILE_PATH)
        need(sha256(profile_raw).hexdigest() == builder.PROFILE_SHA256, 'fixed build profile differs')
        profile = builder.unique_json(profile_raw)
        need(profile['schema'] == 'hepta.hia.current-core-build-profile.v1'
             and profile['profile'] == builder.PROFILE
             and {row['path'] for row in profile['inputs']} == builder.INPUT_PATHS,
             'source profile inventory differs')
        inputs = {}
        for row in profile['inputs']:
            value = builder.bind(root / row['path'], {key: row[key] for key in ('bytes', 'sha256')})
            bound.append(value)
            inputs[row['path']] = value
        manifest_raw = read(bundle / 'manifest.json')
        manifest = builder.unique_json(manifest_raw)
        need(type(manifest) is dict and set(manifest) == MANIFEST_FIELDS,
             'bundle manifest field inventory differs')
        need(manifest['schema'] == 'hepta.hia.current-core-private-build-bundle.v1'
             and manifest['profile'] == builder.PROFILE
             and manifest['profile_sha256'] == builder.PROFILE_SHA256
             and manifest['builder'] == {'bytes': BUILDER_BYTES, 'sha256': BUILDER_SHA256}
             and manifest['seed'] == profile['seed'] and manifest['source_inputs'] == profile['inputs'],
             'bundle identity or complete source/seed inventory differs')
        need(type(manifest['native_calls']) is int and manifest['native_calls'] == 10
             and manifest['all_products_match_profile'] is True
             and manifest['selfhost_flat_equals_seed'] is True
             and manifest['requires_private_owner_adapter'] is True and manifest['os_entry'] == 'UD2',
             'bundle completion or private entry contract differs')
        for field in ('whole_tree_release_qualified', 'source_body_to_ISA_refinement_proved',
                      'arbitrary_pointer_ownership_proved', 'other_architectures_qualified'):
            need(manifest[field] is False, 'bundle overstates qualification: ' + field)
        expected = {path: {**profile['products'][label], 'role': label}
                    for label, path in builder.PRODUCT_PATHS.items()}
        expected.update({'packets/' + name + '.packet': {**profile['packets'][name],
                         'role': 'source-module', 'module': name} for name in builder.PACKET_NAMES})
        for label in LINK_MODULES:
            relative = 'links/' + label + '.packet'
            row = manifest['files'].get(relative)
            need(type(row) is dict and set(row) == {'bytes', 'sha256', 'role'}
                 and row['role'] == 'link-input', 'link file metadata differs')
            expected[relative] = row
        need(manifest['files'] == expected and set(manifest['entries']) == set(LINK_MODULES),
             'complete bundle file or entry inventory differs')
        seen_files = set()
        for path in bundle.rglob('*'):
            need(not path.is_symlink(), 'bundle contains a symbolic link')
            if path.is_file():
                seen_files.add(path.relative_to(bundle).as_posix())
            else:
                need(path.is_dir() and path.relative_to(bundle).as_posix()
                     in {'bootstrap', 'objects', 'images', 'packets', 'links'},
                     'bundle contains an unexpected directory or nonregular filesystem entry')
        need(seen_files == set(expected) | {'manifest.json'}, 'bundle has missing or extra files')
        files = {relative: read(bundle / relative, {key: row[key] for key in ('bytes', 'sha256')})
                 for relative, row in expected.items()}
        with builder.dependencies(inputs) as deps:
            packets = {name: files['packets/' + name + '.packet'] for name in builder.PACKET_NAMES}
            core = deps.packet.resolve_packets((packets['core_library'], packets['core_entry']),
                entry=('core_entry', 'f0'), require_all_reachable=True)
            need((core.function_count, core.block_count, core.operation_count) == (127, 1528, 8187),
                 'complete original Core graph differs')
            objects = {}
            for name, label in OBJECT_LABELS.items():
                raw = files[builder.PRODUCT_PATHS[label]]
                deps.elf.decode_private_object(raw, packets[name],
                    expected_sha256=profile['products'][label]['sha256'],
                    expected_packet_sha256=profile['packets'][name]['sha256'])
                objects[name] = raw
            entries = {}
            for label, names in LINK_MODULES.items():
                relative = 'links/' + label + '.packet'
                frame = files[relative]
                need(len(frame) >= 32, 'truncated link frame')
                magic, count, name_size, version = struct.unpack_from('<8s3Q', frame)
                need(magic == b'HIACPL01' and count == len(names) and version == 1
                     and 0 < name_size <= len(frame) - 32, 'link frame inventory differs')
                cursor = 32 + name_size
                for name in names:
                    need(cursor + 8 <= len(frame), 'missing embedded object size')
                    size, = struct.unpack_from('<Q', frame, cursor)
                    cursor += 8
                    need(size == len(objects[name]) and frame[cursor:cursor + size] == objects[name],
                         'embedded link object differs from complete exported object: ' + name)
                    cursor += size
                need(cursor == len(frame), 'trailing link data')
                image = files[builder.PRODUCT_PATHS[label]]
                decoded = deps.image.decode_private_image(image, frame, tuple(packets[name] for name in names),
                    expected_sha256=profile['products'][label]['sha256'],
                    expected_link_sha256=sha256(frame).hexdigest())
                wanted = {'image': builder.PRODUCT_PATHS[label], 'link_input': relative,
                    'source_packets': ['packets/' + name + '.packet' for name in names],
                    'private_symbol': decoded.entry_signature.private_symbol(),
                    'entry_offset': decoded.entry_offset, 'entry_size': decoded.entry_size,
                    'initial_live_budget': decoded.initial_live_budget, 'abi': 'RDI slots / RSI result / RDX budget'}
                need(manifest['entries'][label] == wanted, 'manifest entry differs from its complete decoded image')
                entries[label] = wanted
        for value in bound:
            value.recheck()
        report = {'schema': 'hepta.hia.current-core-private-bundle-check.v1', 'profile': builder.PROFILE,
            'status': 'BOUND_DATA_ONLY', 'native_targets_executed': 0,
            'manifest': builder.pin(manifest_raw), 'portable_files': len(files) + 1,
            'portable_bytes': len(manifest_raw) + sum(len(raw) for raw in files.values()),
            'entries': entries, 'all_embedded_objects_match_exported_objects': True,
            'all_source_object_link_image_relations_checked': True, 'all_complete_inputs_stable': True,
            'execution_authorized': False, 'source_body_to_ISA_refinement_proved': False,
            'arbitrary_pointer_ownership_proved': False, 'whole_tree_release_qualified': False}
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True, help='portable bundle directory containing manifest.json')
    args = parser.parse_args(argv)
    try:
        result = check_bundle(Path(__file__).absolute().parents[1], args.bundle)
    except (ValueError, OSError, KeyError, TypeError, struct.error) as error:
        print(json.dumps({'schema': 'hepta.hia.current-core-private-bundle-error.v1', 'error': str(error)}), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
