"""Build the pinned current Core, object producer and linker as private modules.

Run with Python -I -S -B. This ordinary build has ten bounded native calls and
requires the exact retained seed for this source profile. --check-inputs is
data only. The build creates a new output directory, preserves every process
record, and writes a portable bundle manifest only after complete success.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import struct
import sys
import time
import traceback
import types


PROFILE = 'hia.core-private-slots-budget.v1-linux-x86_64'
PROFILE_PATH = 'tools/hia_core_private_build_profile.json'
PROFILE_SHA256 = '0157a5b7ef9f3eefb8b8704eb8971da04223aaab6f63e55435a7c854a9666bb6'
NATIVE_CALLS = 10
MINIMUM_FREE_BYTES = 192 << 20
CORE_SOURCE = 'examples/hia_bootstrap/selfhost.hepta'
OBJECT_SOURCE = 'examples/hia_bootstrap/core_private_module_object.hepta'
LINKER_SOURCE = 'examples/hia_bootstrap/core_private_module_linker.hepta'
INPUT_PATHS = frozenset((
    CORE_SOURCE, OBJECT_SOURCE, LINKER_SOURCE,
    'hepta/hia_core_private_module_packet.py', 'hepta/hia_core_private_elf.py',
    'hepta/hia_core_private_image.py', 'tools/hia_selfhost_module_cut.py',
    'tools/hia_selfhost_process_owner.py', 'tools/hia_core_private_module_child.py',
    'tools/qualify_hia_core_private_modules.py',
))
PRODUCT_PATHS = {
    'bootstrap-module-object': 'bootstrap/module-object.flat',
    'bootstrap-module-linker': 'bootstrap/module-linker.flat',
    'core-library-object': 'objects/core-library.o',
    'core-entry-object': 'objects/core-entry.o',
    'producer-own-object': 'objects/module-producer.o',
    'linker-own-object': 'objects/module-linker.o',
    'core-private-image': 'images/core.hiacpb',
    'producer-private-image': 'images/module-producer.hiacpb',
    'linker-private-image': 'images/module-linker.hiacpb',
    'private-core-self-roundtrip': 'bootstrap/selfhost.flat',
}
PACKET_NAMES = ('core_library', 'core_entry', 'core_module_object', 'core_module_linker')


def need(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    value = path.lstat()
    need(stat.S_ISREG(value.st_mode) and value.st_nlink == 1
         and not any(part.is_symlink() for part in (path, *path.parents)),
         'input must be an ordinary single-link file without symbolic links')
    return tuple(getattr(value, field) for field in (
        'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
        'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def absolute(path):
    path = Path(path)
    need('..' not in path.parts, 'parent traversal is not a build input path')
    return path.absolute()


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


@dataclass(frozen=True)
class BoundInput:
    path: Path
    raw: bytes
    physical: tuple

    def recheck(self):
        need(identity(self.path) == self.physical and self.path.read_bytes() == self.raw
             and identity(self.path) == self.physical,
             'complete build input changed after preflight: ' + str(self.path))


def bind(path, expected=None):
    path = absolute(path)
    before = identity(path)
    need(0 < before[6] <= 1 << 20, 'build input exceeds its fixed one MiB bound')
    raw = path.read_bytes()
    need(identity(path) == before and len(raw) == before[6], 'build input changed during read')
    need(expected is None or pin(raw) == expected, 'complete build input pin differs: ' + str(path))
    return BoundInput(path, raw, before)


def unique_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate build profile field')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)


def check_platform():
    need(sys.platform == 'linux' and platform.machine().lower() == 'x86_64'
         and struct.calcsize('P') == 8 and sys.version_info >= (3, 11),
         'this build profile requires Linux x86-64 and Python 3.11 or newer')


def check_output(path):
    path = absolute(path)
    need(not path.exists() and not path.is_symlink(), 'build output must be a new directory')
    need(path.parent.is_dir() and not any(part.is_symlink() for part in path.parents),
         'build output parent must exist without symbolic links')
    free = shutil.disk_usage(path.parent).free
    need(free >= MINIMUM_FREE_BYTES, 'build output needs at least 192 MiB free for retained records')
    return path, free


@contextmanager
def dependencies(inputs, *, native=False):
    """Execute only complete pinned Python bodies in a private import namespace."""
    namespace = '_hia_core_build_' + format(id(inputs), 'x')
    need(namespace not in sys.modules, 'build module namespace is already in use')
    package = types.ModuleType(namespace)
    package.__path__ = []
    sys.modules[namespace] = package
    loaded = [namespace]

    def load(name, relative):
        item = inputs[relative]
        item.recheck()
        full_name = namespace + '.' + name
        spec = importlib.util.spec_from_file_location(full_name, item.path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[full_name] = module
        loaded.append(full_name)
        exec(compile(item.raw, str(item.path), 'exec'), module.__dict__)
        item.recheck()
        return module

    try:
        packet = load('hia_core_private_module_packet', 'hepta/hia_core_private_module_packet.py')
        elf = load('hia_core_private_elf', 'hepta/hia_core_private_elf.py')
        image = load('hia_core_private_image', 'hepta/hia_core_private_image.py')
        cut = load('cut', 'tools/hia_selfhost_module_cut.py')
        result = types.SimpleNamespace(packet=packet, elf=elf, image=image, cut=cut)
        if native:
            result.owner = load('owner', 'tools/hia_selfhost_process_owner.py')
            result.calls = load('calls', 'tools/qualify_hia_core_private_modules.py')
        yield result
    finally:
        for name in reversed(loaded):
            sys.modules.pop(name, None)


@dataclass(frozen=True)
class PreparedBuild:
    root: Path
    seed: BoundInput
    profile_file: BoundInput
    implementation: BoundInput
    profile: dict
    inputs: dict
    packets: dict
    output: Path | None
    free_bytes: int | None

    def recheck(self):
        for item in (self.seed, self.profile_file, self.implementation, *self.inputs.values()):
            item.recheck()


def prepare(root, seed, output=None):
    """Check complete source/seed identities and packet interfaces; no target calls."""
    check_platform()
    root = absolute(root)
    implementation = bind(root / 'tools/build_hia_core_private_backend.py')
    profile_file = bind(root / PROFILE_PATH)
    need(sha256(profile_file.raw).hexdigest() == PROFILE_SHA256, 'build profile identity differs')
    profile = unique_json(profile_file.raw)
    need(profile['schema'] == 'hepta.hia.current-core-build-profile.v1'
         and profile['profile'] == PROFILE and profile['target'] == 'linux-x86_64'
         and profile['native_calls'] == NATIVE_CALLS
         and set(profile['products']) == set(PRODUCT_PATHS)
         and set(profile['packets']) == set(PACKET_NAMES), 'build profile inventory differs')
    rows = profile['inputs']
    need(len(rows) == len(INPUT_PATHS) and {row['path'] for row in rows} == INPUT_PATHS,
         'build profile source inventory differs')
    inputs = {row['path']: bind(root / row['path'], {key: row[key] for key in ('bytes', 'sha256')})
              for row in rows}
    seed = bind(seed, profile['seed'])
    with dependencies(inputs) as deps:
        functions, library, entry, imports, packets = deps.cut.closed_cut(
            inputs[CORE_SOURCE].raw, pin(inputs[CORE_SOURCE].raw)['sha256'])
        need((len(functions), len(library), len(entry), len(imports)) == (127, 90, 37, 46),
             'complete current Core partition differs')
        for name, path in (('core_module_object', OBJECT_SOURCE), ('core_module_linker', LINKER_SOURCE)):
            raw = inputs[path].raw
            functions = deps.cut.inspect_source(raw, pin(raw)['sha256'])
            packets[name] = deps.cut.pack_module(name, functions, (), ('f0',))
        for name, raw in packets.items():
            need(pin(raw) == profile['packets'][name], 'newly framed source packet differs: ' + name)
            deps.packet.decode_packet(raw, expected_sha256=profile['packets'][name]['sha256'])
        graph = deps.packet.resolve_packets((packets['core_library'], packets['core_entry']),
            entry=('core_entry', 'f0'), require_all_reachable=True)
        need((graph.function_count, graph.block_count, graph.operation_count) == (127, 1528, 8187),
             'resolved complete Core graph differs')
        for name in ('core_module_object', 'core_module_linker'):
            deps.packet.resolve_packets((packets[name],), entry=(name, 'f0'))
    output, free = check_output(output) if output is not None else (None, None)
    prepared = PreparedBuild(root, seed, profile_file, implementation, profile, inputs, packets, output, free)
    prepared.recheck()
    return prepared


def public_preflight(prepared):
    return {'schema': 'hepta.hia.current-core-build-preflight.v1', 'profile': PROFILE,
            'status': 'INPUTS_CHECKED_DATA_ONLY', 'native_calls_started': 0,
            'source_files': len(prepared.inputs), 'seed': pin(prepared.seed.raw),
            'profile_sha256': PROFILE_SHA256, 'builder': pin(prepared.implementation.raw),
            'packets': {name: pin(raw) for name, raw in prepared.packets.items()},
            'output_capacity_checked': prepared.output is not None,
            'minimum_free_bytes': MINIMUM_FREE_BYTES, 'observed_free_bytes': prepared.free_bytes,
            'whole_tree_release_qualified': False, 'source_body_to_ISA_refinement_proved': False}


def build(prepared):
    need(prepared.output is not None, 'an explicit new build output is required')
    prepared.recheck()
    output, _ = check_output(prepared.output)
    output.mkdir(mode=0o700)
    records = output / 'records'
    records.mkdir(mode=0o700)
    (records / 'artifacts').mkdir(mode=0o700)
    started = time.monotonic_ns()
    report = {'schema': 'hepta.hia.current-core-build-result.v1', 'profile': PROFILE,
              'passed': False, 'no_retries': True, 'native_calls_expected': NATIVE_CALLS,
              'whole_tree_release_qualified': False, 'source_body_to_ISA_refinement_proved': False}
    with dependencies(prepared.inputs, native=True) as deps:
        calls = deps.calls
        # Reuse the reviewed positive call functions, never its qualification
        # main() or an invented authorization plan. This separate build is fixed.
        calls.MAX_NATIVE_CALLS = NATIVE_CALLS
        calls.OUT, calls.SOURCE_ROOT = records, prepared.root
        calls.owner, calls.cut, calls.packet = deps.owner, deps.cut, deps.packet
        calls.elf, calls.image_reader, calls.modules = deps.elf, deps.image, prepared.packets
        products = {}

        def checked(label, operation):
            prepared.recheck()
            path = operation()
            calls.read(path, prepared.profile['products'][label])
            products[label] = path
            prepared.recheck()
            return path

        try:
            calls.json_write(records / 'PREFLIGHT.json', public_preflight(prepared))
            for item in (prepared.seed, prepared.profile_file, prepared.implementation,
                         *prepared.inputs.values()):
                calls.read(item.path, pin(item.raw))
            for name, raw in prepared.packets.items():
                calls.write(records / (name + '.packet'), raw, readonly=True)
            producer = checked('bootstrap-module-object', lambda: calls.invoke(
                'bootstrap-module-object', prepared.seed.path, prepared.inputs[OBJECT_SOURCE].raw, 'bootstrap-flat'))
            linker = checked('bootstrap-module-linker', lambda: calls.invoke(
                'bootstrap-module-linker', prepared.seed.path, prepared.inputs[LINKER_SOURCE].raw, 'bootstrap-flat'))
            objects = {}
            for label, name in (('core-library-object', 'core_library'), ('core-entry-object', 'core_entry'),
                                ('producer-own-object', 'core_module_object'), ('linker-own-object', 'core_module_linker')):
                objects[name] = checked(label, lambda label=label, name=name:
                    calls.emit_object(label, producer, name))
            linked = {}
            for label, names, entry in (
                ('core-private-image', ('core_library', 'core_entry'), 'core_entry'),
                ('producer-private-image', ('core_module_object',), 'core_module_object'),
                ('linker-private-image', ('core_module_linker',), 'core_module_linker')):
                linked[label] = checked(label, lambda label=label, names=names, entry=entry:
                    calls.emit_link(label, linker, tuple((name, objects[name]) for name in names), entry))
            rebuilt = checked('private-core-self-roundtrip', lambda: calls.invoke(
                'private-core-self-roundtrip', linked['core-private-image'], prepared.inputs[CORE_SOURCE].raw,
                'private-core'))
            need(calls.read(rebuilt) == prepared.seed.raw and len(calls.CASES) == NATIVE_CALLS,
                 'ordinary build did not reproduce its complete starting compiler')
            prepared.recheck()
            for path, expected in tuple(calls.SEEN.items()):
                calls.read(Path(path), expected)
            bundle = output / 'bundle'
            bundle.mkdir(mode=0o700)
            for directory in ('bootstrap', 'objects', 'images', 'packets', 'links'):
                (bundle / directory).mkdir(mode=0o700)
            files = {}
            for label, path in products.items():
                relative, raw = PRODUCT_PATHS[label], calls.read(path, prepared.profile['products'][label])
                calls.write(bundle / relative, raw, readonly=True)
                files[relative] = {**pin(raw), 'role': label}
            for name, raw in prepared.packets.items():
                relative = 'packets/' + name + '.packet'
                calls.write(bundle / relative, raw, readonly=True)
                files[relative] = {**pin(raw), 'role': 'source-module', 'module': name}
            entries = {}
            for label, path in linked.items():
                frame, module_packets = calls.PRIVATE_BINDINGS[str(path)]
                # Fresh full relationship checks before publishing each bundle entry.
                decoded = deps.image.decode_private_image(calls.read(path), frame, module_packets)
                relative = 'links/' + label + '.packet'
                calls.write(bundle / relative, frame, readonly=True)
                files[relative] = {**pin(frame), 'role': 'link-input'}
                names = [deps.packet.decode_packet(raw).module for raw in module_packets]
                entries[label] = {'image': PRODUCT_PATHS[label], 'link_input': relative,
                    'source_packets': ['packets/' + name + '.packet' for name in names],
                    'private_symbol': decoded.entry_signature.private_symbol(),
                    'entry_offset': decoded.entry_offset, 'entry_size': decoded.entry_size,
                    'initial_live_budget': decoded.initial_live_budget, 'abi': 'RDI slots / RSI result / RDX budget'}
            for relative, expected in files.items():
                calls.read(bundle / relative, {key: expected[key] for key in ('bytes', 'sha256')})
            prepared.recheck()
            manifest = {'schema': 'hepta.hia.current-core-private-build-bundle.v1', 'profile': PROFILE,
                'profile_sha256': PROFILE_SHA256, 'builder': pin(prepared.implementation.raw),
                'seed': prepared.profile['seed'], 'source_inputs': prepared.profile['inputs'],
                'native_calls': NATIVE_CALLS, 'all_products_match_profile': True,
                'selfhost_flat_equals_seed': True, 'files': files, 'entries': entries,
                'requires_private_owner_adapter': True, 'os_entry': 'UD2',
                'whole_tree_release_qualified': False, 'source_body_to_ISA_refinement_proved': False,
                'arbitrary_pointer_ownership_proved': False, 'other_architectures_qualified': False}
            report.update(passed=True, bundle_manifest='bundle/manifest.json',
                          all_products_match_profile=True, selfhost_flat_equals_seed=True)
        except BaseException:
            report['error'] = traceback.format_exc()
        finally:
            stable = True
            try:
                prepared.recheck()
                for path, expected in tuple(calls.SEEN.items()):
                    calls.read(Path(path), expected)
            except BaseException:
                stable = False
                report['postflight_error'] = traceback.format_exc()
            report.update(all_complete_inputs_stable=stable, native_calls_started=len(calls.CASES),
                          native_calls_passed=sum(row['passed'] for row in calls.CASES),
                          elapsed_ns=time.monotonic_ns() - started)
            report['passed'] = report['passed'] and stable
            calls.json_write(records / 'INPUTS.private.json', calls.SEEN)
            calls.json_write(records / 'RESULT.json', {**report, 'cases': calls.CASES})
            calls.json_write(output / 'BUILD_RESULT.json', report)
        if report['passed']:
            # The portable completion marker is created last. A failed postflight
            # or incomplete directory never has a successful bundle manifest.
            calls.json_write(bundle / 'manifest.json', manifest)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=Path, required=True, help='exact retained current compiler flat image')
    parser.add_argument('--output', type=Path, help='new output directory; retained records and portable bundle')
    parser.add_argument('--check-inputs', action='store_true', help='check full source/seed/packet data; make no native call')
    args = parser.parse_args(argv)
    try:
        need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
             'run this build with Python -I -S -B')
        need(args.check_inputs or args.output is not None, '--output is required for a native build')
        prepared = prepare(Path(__file__).absolute().parents[1], args.seed, args.output)
        if args.check_inputs:
            result = public_preflight(prepared)
        else:
            result = build(prepared)
        print(json.dumps(result, sort_keys=True), flush=True)
        return 0 if args.check_inputs or result['passed'] else 1
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({'schema': 'hepta.hia.current-core-build-error.v1', 'error': str(error)}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
