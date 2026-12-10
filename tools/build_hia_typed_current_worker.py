"""Build the explicit typed Worker from one matching current cold/package tuple.

This development entry invokes the ordinary complete native protocol-03 installer. The
three typed coordinator products must already be in that same native release
package, produced by its registered HIASTD01 recipe. It never promotes a
development coordinator manifest or synthesizes a cold receipt. Native HIA
compilation constructs six typed helpers and all eleven nominal semantic images.
Those images must occur uniquely in the same-package nominal executable;
Python writes only their custody metadata. Default discovery and activation
remain separate, and this build does not establish installed request execution.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from hepta import hia_native_helpers as authority
from hepta.hia_nominal_program_native import LEGACY_SELECTORS, SEMANTIC_SOURCES
from hepta.hia_typed_current_worker_bundle import WORKSPACE_SCHEMA, PROGRAM_SCHEMA, STORE_SCHEMA
from hepta.hia_typed_workspace_worker_bundle import REQUIRED, _take
from tools.build_hia_typed_native_coordinator import write_new

TYPED_HELPERS = REQUIRED[:-1]
GROUP_NAMES = ('constructor', 'types', 'functions', 'helpers', 'outer')
CHAIN_EDGES = {
    STORE_SCHEMA: ('base_bundle', ('hepta.hia.core-companion-worker-bundle.v1',
        'hepta.hia.artifact-page-worker-bundle.v1', 'hepta.hia.native-helpers.v3',
        'hepta.hia.native-helpers.v2', authority.SCHEMA)),
    'hepta.hia.core-companion-worker-bundle.v1': ('base_bundle', (
        'hepta.hia.artifact-page-worker-bundle.v1', 'hepta.hia.native-helpers.v3')),
    'hepta.hia.artifact-page-worker-bundle.v1': ('base_bundle', (
        authority.SCHEMA, 'hepta.hia.native-helpers.v2', 'hepta.hia.native-helpers.v3')),
    'hepta.hia.native-helpers.v3': ('base_bundle', (authority.SCHEMA, 'hepta.hia.native-helpers.v2')),
    'hepta.hia.native-helpers.v2': ('helpers_bundle', (authority.SCHEMA,)),
}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def publish_json(path, value):
    raw = encoded(value)
    write_new(path, raw)
    return sha256(raw).hexdigest()


def same_captured(snapshots):
    for original, maximum in snapshots:
        if _take(original.path, maximum) != original:
            raise ValueError('typed build captured inputs changed: ' + str(original.path))


def nominal_groups(program_manifest, *, compiler_sha256, cold_report_sha256):
    """Publish five groups over all eleven actual images of this nominal build."""
    from hepta.hia_nominal_program_native import _Selection
    from tools.build_hia_sqlite_pager import verify_executable
    if not authority._digest(compiler_sha256) or not authority._digest(cold_report_sha256):
        raise ValueError('nominal groups require exact matching compiler/cold identities')
    captured = _take(Path(program_manifest), 32768)
    program = _Selection(captured.path, sha256(captured.raw).hexdigest())
    value = program.value
    if (value['compiler_sha256'] != compiler_sha256 or value['cold_report_sha256'] != cold_report_sha256
            or set(value.get('semantic_image_sha256', {})) != set(SEMANTIC_SOURCES)):
        raise ValueError('nominal groups require the same cold and all eleven actual semantic images')
    root = captured.path.parent
    images, snapshots = {}, [(captured, 32768)]
    for label in SEMANTIC_SOURCES:
        image = _take(root / (label + '.image.bin'), authority.MAX_IMAGE_BYTES)
        if sha256(image.raw).hexdigest() != value['semantic_image_sha256'][label]:
            raise ValueError('nominal semantic image differs from this complete build: ' + label)
        verify_executable(program.executable, image.raw)
        images[label] = image
        snapshots.append((image, authority.MAX_IMAGE_BYTES))
    program.check()
    same_captured(snapshots)
    sources, files, groups = value['source_sha256'], {}, []

    def component(label, schema):
        return {'schema': schema, 'compiler_sha256': compiler_sha256,
                'source_sha256': sources[SEMANTIC_SOURCES[label]],
                'image_path': images[label].path.name,
                'image_sha256': value['semantic_image_sha256'][label]}

    for index, (selector, name) in enumerate(zip(LEGACY_SELECTORS, GROUP_NAMES, strict=True)):
        if index in (1, 3):
            group = component(name, 'hepta.hia.' + (
                'composite-types' if index == 1 else 'task-helpers') + '-native.v1')
        else:
            labels = ({'owner': 'owner', 'render': 'render'} if index == 0 else
                {key: 'function-render' if key == 'render' else key
                 for key in ('admit', 'records', 'advanced', 'terms', 'render')}
                if index == 2 else {'owner': 'outer-owner', 'render': 'outer-render'})
            stem = ('composite-constructor' if index == 0 else
                    'composite-function' if index == 2 else 'composite-outer')
            kernels = {}
            for key, label in labels.items():
                path = name + '-' + key + '.json'
                files[path] = component(label, 'hepta.hia.' + stem + '-' + key + '-native.v1')
                kernels[key] = path
            group = {'schema': 'hepta.hia.' + (
                'composite-functions' if index == 2 else stem) + '-native.v1',
                'kernels': kernels, 'types_source_sha256': sources[SEMANTIC_SOURCES['types']]}
            if index in (2, 4):
                group['helpers_source_sha256'] = sources[SEMANTIC_SOURCES['helpers']]
            if index == 4:
                group['function_sources_sha256'] = {
                    key: sources[SEMANTIC_SOURCES['function-render' if key == 'render' else key]]
                    for key in ('admit', 'records', 'advanced', 'terms', 'render')}
                group['complete_program'] = {'manifest_path': captured.path.name,
                                            'manifest_sha256': program.sha256}
        name = 'nominal-' + name + '.json'
        files[name] = group
        groups.append({'selector': selector, 'manifest_path': name,
                       'manifest_sha256': sha256(encoded(group)).hexdigest()})
    if any((root / name).exists() for name in files):
        raise ValueError('nominal group outputs must be new')
    for name, body in files.items():
        publish_json(root / name, body)
    program.check()
    same_captured(snapshots)
    return groups


def build_typed_helpers(output, compiler, cold_report, admitted_sources):
    from tools.build_hia_source_build import compile_source_batch
    from tools.build_hia_json_preflight import admit_cold_build
    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    if admit_cold_build(compiler_bytes, cold_bytes) != admitted_sources:
        raise ValueError('typed helpers lost the exact original cold source tuple')
    sources, descriptors = {}, {}
    for selector in TYPED_HELPERS:
        module_name, _ = authority.HELPERS[selector]
        module = importlib.import_module('hepta.' + module_name)
        path = module.SOURCE.resolve(strict=True)
        name = path.relative_to(ROOT).as_posix()
        raw = _take(path, authority.MAX_SOURCE_BYTES).raw
        if admitted_sources.get(name) != sha256(raw).hexdigest() or path.name in sources:
            raise ValueError('typed helper source is not one unique admitted HIA input')
        sources[path.name] = raw
        descriptors[selector] = (module.SCHEMA, path.name)
    output.mkdir(mode=0o700)
    images = compile_source_batch(output / 'native-build', compiler, cold_report, sources)
    if (set(images) != set(sources) or compiler.read_bytes() != compiler_bytes
            or cold_report.read_bytes() != cold_bytes
            or admit_cold_build(compiler_bytes, cold_bytes) != admitted_sources):
        raise ValueError('typed helper build inputs or output domain changed')
    manifests = {}
    for selector, (schema, source) in descriptors.items():
        directory = output / selector
        directory.mkdir(mode=0o700)
        image_name = 'image.bin'
        write_new(directory / image_name, images[source])
        value = {'schema': schema, 'source_sha256': sha256(sources[source]).hexdigest(),
                 'compiler_sha256': sha256(compiler_bytes).hexdigest(),
                 'image_path': image_name, 'image_sha256': sha256(images[source]).hexdigest()}
        manifest = directory / 'manifest.json'
        publish_json(manifest, value)
        manifests[selector] = manifest
    return manifests


def publish_nominal_program(output, executable, images, *, compiler_sha256,
                            cold_report_sha256, source_sha256):
    """Bind eleven actual images to one already admitted native release ELF."""
    from hepta.hia_nominal_program_native import SOURCE_FILES, manifest_value
    from tools.build_hia_sqlite_pager import verify_executable
    if (type(images) is not dict or set(images) != set(SEMANTIC_SOURCES)
            or any(type(raw) is not bytes or not 0 < len(raw) <= authority.MAX_IMAGE_BYTES
                   for raw in images.values())
            or type(source_sha256) is not dict or set(source_sha256) != set(SOURCE_FILES)
            or any(not authority._digest(value) for value in source_sha256.values())
            or not authority._digest(compiler_sha256) or not authority._digest(cold_report_sha256)):
        raise ValueError('native nominal binding requires all actual images and exact source/cold identities')
    for raw in images.values():
        verify_executable(executable, raw)
    paths = [output / (label + '.image.bin') for label in images]
    program = output / 'hia-nominal-constructor'
    manifest = output / 'program-manifest.json'
    if any(path.exists() or path.is_symlink() for path in (*paths, program, manifest)):
        raise ValueError('native nominal binding outputs must be new')
    for label, raw in images.items():
        write_new(output / (label + '.image.bin'), raw)
    write_new(program, executable, 0o500)
    value = manifest_value(program, compiler_sha256=compiler_sha256,
        cold_report_sha256=cold_report_sha256, source_sha256=source_sha256,
        semantic_image_sha256={label: sha256(raw).hexdigest() for label, raw in images.items()})
    publish_json(manifest, value)
    return manifest


def build_nominal_binding(output, compiler, cold_report, admitted_sources, product):
    """Compile only through the HIA source builder, retaining its real cold custody."""
    from hepta.hia_nominal_program_native import SOURCE_FILES
    from tools.build_hia_json_preflight import admit_cold_build
    from tools.build_hia_source_build import compile_source_batch
    compiler_before, cold_before = _take(compiler, 1 << 20), _take(cold_report, 8 << 20)
    if admit_cold_build(compiler_before.raw, cold_before.raw) != admitted_sources:
        raise ValueError('nominal binding lost the same current cold source tuple')
    held = {name: _take(ROOT / name, 4 << 20) for name in SOURCE_FILES}
    if any(admitted_sources.get(name) != sha256(item.raw).hexdigest() for name, item in held.items()):
        raise ValueError('nominal binding source differs from the same cold native domain')
    sources = {Path(name).name: held[name].raw for name in SEMANTIC_SOURCES.values()}
    if len(sources) != len(SEMANTIC_SOURCES):
        raise ValueError('nominal semantic compilation names are not unique')
    product.check()
    output.mkdir(mode=0o700)
    compiled = compile_source_batch(output / 'native-build', compiler, cold_report, sources)
    if set(compiled) != set(sources):
        raise ValueError('native nominal compilation returned an incomplete semantic image domain')
    same_captured((*((item, 4 << 20) for item in held.values()),
                   (compiler_before, 1 << 20), (cold_before, 8 << 20)))
    product.check()
    manifest = publish_nominal_program(output, product.nominal_executable,
        {label: compiled[Path(name).name] for label, name in SEMANTIC_SOURCES.items()},
        compiler_sha256=sha256(compiler_before.raw).hexdigest(),
        cold_report_sha256=sha256(cold_before.raw).hexdigest(),
        source_sha256={name: sha256(item.raw).hexdigest() for name, item in held.items()})
    product.check()
    return manifest


def extend_current_chain(worker_manifest, expected_sha256, additions):
    """Clone only bundle metadata edges; preserve every old role and resource."""
    root = worker_manifest.parent.resolve(strict=True)
    if set(additions) != set(TYPED_HELPERS):
        raise ValueError('current typed chain requires exactly its six typed roles')
    chain, seen, expected, allowed = [], set(), expected_sha256, (STORE_SCHEMA,)
    path = worker_manifest
    for _ in range(6):
        captured = _take(path, authority.MAX_BUNDLE_BYTES)
        if (captured.path in seen or captured.path.parent != root
                or not authority._digest(expected) or sha256(captured.raw).hexdigest() != expected):
            raise ValueError('current Worker base chain identity, location or cycle differs')
        seen.add(captured.path)
        value = authority._decode(captured.raw)
        if (type(value) is not dict or value.get('schema') not in allowed
                or value.get('target') != authority.TARGET or value.get('abi') != authority.ABI):
            raise ValueError('current Worker base is outside its closed retained schema graph')
        chain.append((captured, value))
        if value['schema'] == authority.SCHEMA:
            break
        field, allowed = CHAIN_EDGES[value['schema']]
        path = authority._path(value[field], captured.path.parent)
        expected = value[field + '_sha256']
    else:
        raise ValueError('current Worker helper leaf is missing')
    captured, leaf = chain[-1]
    if set(leaf) != {'schema', 'target', 'abi', 'helpers'} or type(leaf['helpers']) is not list:
        raise ValueError('current Worker helper leaf is not its complete original envelope')
    rows, selectors, holds = list(leaf['helpers']), set(), [(item, authority.MAX_BUNDLE_BYTES) for item, _ in chain]
    existing = {}
    for row in rows:
        if (type(row) is not dict or set(row) != {'selector', 'manifest_path', 'manifest_sha256'}
                or row['selector'] in selectors or row['selector'] not in authority.HELPERS):
            raise ValueError('current Worker helper inventory is duplicate or unregistered')
        selectors.add(row['selector'])
        old = _take(authority._path(row['manifest_path'], captured.path.parent), authority.MAX_MANIFEST_BYTES)
        if sha256(old.raw).hexdigest() != row['manifest_sha256']:
            raise ValueError('current Worker retained helper manifest changed')
        holds.append((old, authority.MAX_MANIFEST_BYTES))
        existing[row['selector']] = authority._decode(old.raw)
    for selector in TYPED_HELPERS:
        selected = _take(additions[selector], authority.MAX_MANIFEST_BYTES)
        if not selected.path.is_relative_to(root):
            raise ValueError('typed helper must belong to this new installation')
        holds.append((selected, authority.MAX_MANIFEST_BYTES))
        value = authority._decode(selected.raw)
        if selector in selectors:
            old = existing[selector]
            fields = ('schema', 'compiler_sha256', 'source_sha256', 'image_sha256')
            if any(old.get(name) != value.get(name) for name in fields):
                raise ValueError('typed addition would replace an existing helper identity')
        else:
            rows.append({'selector': selector, 'manifest_path': selected.path.relative_to(root).as_posix(),
                         'manifest_sha256': sha256(selected.raw).hexdigest()})
            selectors.add(selector)
    if not set(REQUIRED) <= selectors:
        raise ValueError('current Worker retains no pinned inspection role')
    same_captured(holds)
    output, digest = None, None
    for captured, value in reversed(chain):
        clone = dict(value)
        if output is None:
            clone['helpers'] = rows
        else:
            field, _ = CHAIN_EDGES[value['schema']]
            clone[field], clone[field + '_sha256'] = output.name, digest
        output = captured.path.with_name(captured.path.stem + '-typed-current.json')
        digest = publish_json(output, clone)
    same_captured(holds)
    return output, digest


def build(output, compiler, cold_report, package, package_sha256, *, readonly_artifact_roots=(),
          native_worker_install=None, native_worker_install_sha256=None):
    from tools.build_hia_json_preflight import admit_cold_build, current_sources
    from tools.hia_typed_current_source_profile import inverse_authority, ADDITIONS
    from tools.hia_typed_current_native_install import install_worker
    from hepta.hia_typed_native_product import NativeTypedCoordinatorProductSelection, MANIFEST_NAME
    compiler, cold_report, package = (Path(path).resolve(strict=True) for path in (compiler, cold_report, package))
    output = Path(output).absolute()
    if output.exists() or output.is_symlink() or not authority._digest(package_sha256):
        raise ValueError('new output and an exact native package pin are required')
    compiler_before = _take(compiler, 1 << 20)
    cold_before = _take(cold_report, 8 << 20)
    sources = admit_cold_build(compiler_before.raw, cold_before.raw)
    inverse_authority((ROOT / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())
    if not set(ADDITIONS) <= set(sources):
        raise ValueError('typed sources are outside the matching current cold contract')
    build_tuple = {'compiler_sha256': sha256(compiler_before.raw).hexdigest(),
                   'cold_report_sha256': sha256(cold_before.raw).hexdigest(),
                   'source_authority_sha256': sources['docs/HIA_NATIVE_SOURCE_AUTHORITY.json'],
                   'source_contract_sha256': sources['docs/HIA_SELFHOST_CORE_SUPPORT.json']}
    # The original bound native entry owns the full protocol-03 source/cold/
    # package installation. Old development builders require Python drivers in
    # their cold maps and cannot be used with this native-only source domain.
    ordinary, ordinary_pin, installation = install_worker(output, compiler, cold_report, package,
        package_sha256, installer=native_worker_install,
        installer_sha256=native_worker_install_sha256, source=ROOT,
        readonly_artifact_roots=readonly_artifact_roots)
    original = authority._decode(_take(ordinary, authority.MAX_BUNDLE_BYTES).raw)
    if original.get('schema') != STORE_SCHEMA:
        raise ValueError('same-cold ordinary builder did not produce the complete current v24 Worker')
    release = authority._path(original['release_path'], ordinary.parent)
    if release != output / 'store' / package_sha256:
        raise ValueError('native ordinary Worker does not bind this exact package release')
    with authority.native_helpers_scope(str(ordinary), ordinary_pin) as binding:
        binding.check()
    manifest = _take(release / MANIFEST_NAME, 32768)
    product = NativeTypedCoordinatorProductSelection(manifest.path, sha256(manifest.raw).hexdigest(),
        **{'expected_' + name: value for name, value in build_tuple.items()})
    program_manifest = build_nominal_binding(output / 'typed-current-nominal',
        compiler, cold_report, sources, product)
    groups = nominal_groups(program_manifest, compiler_sha256=build_tuple['compiler_sha256'],
                            cold_report_sha256=build_tuple['cold_report_sha256'])
    helpers = build_typed_helpers(output / 'typed-current-helpers', compiler, cold_report, sources)
    base, base_pin = extend_current_chain(ordinary, ordinary_pin, helpers)
    workspace = output / 'typed-current-workspace.json'
    workspace_pin = publish_json(workspace, {'schema': WORKSPACE_SCHEMA, 'target': authority.TARGET,
        'abi': authority.ABI, 'worker_bundle': base.name, 'worker_bundle_sha256': base_pin,
        'nominal_manifest': program_manifest.relative_to(output).as_posix(),
        'nominal_manifest_sha256': sha256(program_manifest.read_bytes()).hexdigest(),
        'nominal_groups': [dict(row, manifest_path=(program_manifest.parent / row['manifest_path']).relative_to(output).as_posix())
                           for row in groups]})
    selected = {'manifest_path': manifest.path.relative_to(output).as_posix(),
                'manifest_sha256': product.manifest_sha256, **build_tuple}
    profile = output / 'typed-current-program.json'
    profile_pin = publish_json(profile, {'schema': PROGRAM_SCHEMA, 'target': authority.TARGET,
        'abi': authority.ABI, 'base_bundle': workspace.name, 'base_bundle_sha256': workspace_pin,
        'typed_program': selected})
    product.check()
    same_captured(((compiler_before, 1 << 20), (cold_before, 8 << 20)))
    if current_sources() != sources:
        raise ValueError('matching cold source identity changed during complete typed construction')
    with authority.native_helpers_scope(str(profile), profile_pin) as binding:
        binding.check()
        if binding.typed_program().manifest_sha256 != product.manifest_sha256:
            raise ValueError('current typed Worker selected another complete native product')
    report = {'schema': 'hepta.hia.typed-current-worker-build.v1', 'passed': True,
        'build': build_tuple, 'package_sha256': package_sha256,
        'ordinary_worker_sha256': ordinary_pin, 'typed_program_worker_sha256': profile_pin,
        'nominal_groups': groups, 'typed_helpers': list(TYPED_HELPERS),
        'ordinary_native_protocol': '03', 'ordinary_native_installation': installation,
        'nominal_executable_reused_from_same_native_release': True,
        'eleven_actual_semantic_images_recompiled_and_uniquely_embedded': True,
        'complete_v24_constructor_checked': True, 'source_cold_admitted': True,
        'native_release_product_taken_from_verified_package': True,
        'host_semantic_compiler_or_parser_used': False, 'development_metadata_authoring': True,
        'installed_typed_request_executed': False, 'whole_native_delivery_qualified': False,
        'default_profile_changed': False, 'production_activated': False}
    publish_json(output / 'typed-current-build.json', report)
    return profile, profile_pin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output', 'compiler', 'cold-report', 'package'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--package-sha256', required=True)
    parser.add_argument('--native-worker-install', required=True, type=Path)
    parser.add_argument('--native-worker-install-sha256', required=True)
    parser.add_argument('--readonly-artifact-root', action='append', type=Path, default=[])
    args = parser.parse_args()
    profile, pin = build(args.output, args.compiler, args.cold_report, args.package,
                         args.package_sha256, readonly_artifact_roots=args.readonly_artifact_root,
                         native_worker_install=args.native_worker_install,
                         native_worker_install_sha256=args.native_worker_install_sha256)
    print(json.dumps({'manifest': str(profile), 'sha256': pin, 'production_activated': False}, sort_keys=True))


if __name__ == '__main__':
    main()
