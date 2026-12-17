"""Emit one HIA artifact through a checked current-Core private backend bundle.

Operations assemble/object/link select three fixed pinned compiler entries.
All arguments are files; the unchanged owner/child allocate and retain buffers.
The command never executes the newly emitted artifact and changes no defaults.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shutil
import stat
import sys
import time
import traceback
import types


CHECKER_BYTES = 11489
CHECKER_SHA256 = '4dcefec9cad70f2009a57b7e245e001e5168e819d2ab1dd797f040318a33f530'
OPERATIONS = {
    'assemble': ('core-private-image', 'private-core', 1 << 20),
    'object': ('producer-private-image', 'private-module-object', 1 << 20),
    'link': ('linker-private-image', 'private-module-linker', 8 << 20),
}
MINIMUM_FREE_BYTES = 64 << 20


def need(value, message):
    if not value:
        raise ValueError(message)


@contextmanager
def checked_consumer(root):
    path = root / 'tools/check_hia_core_private_backend_bundle.py'

    def identity():
        value = path.lstat()
        need(stat.S_ISREG(value.st_mode) and value.st_nlink == 1
             and not any(item.is_symlink() for item in (path, *path.parents)),
             'bundle consumer must be an ordinary bound source file')
        return tuple(getattr(value, name) for name in (
            'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
            'st_size', 'st_mtime_ns', 'st_ctime_ns'))

    before, raw = identity(), path.read_bytes()
    need(identity() == before and len(raw) == CHECKER_BYTES and sha256(raw).hexdigest() == CHECKER_SHA256,
         'complete bundle consumer source identity differs')
    name = '_hia_private_emit_checked_consumer'
    need(name not in sys.modules, 'emitter consumer namespace is already active')
    spec = importlib.util.spec_from_file_location(name, path)
    consumer = importlib.util.module_from_spec(spec)
    sys.modules[name] = consumer
    try:
        exec(compile(raw, str(path), 'exec'), consumer.__dict__)
        yield consumer
        need(identity() == before and path.read_bytes() == raw and identity() == before,
             'complete bundle consumer source changed')
    finally:
        sys.modules.pop(name, None)


def output_path(builder, value):
    output = builder.absolute(value)
    need(not output.exists() and not output.is_symlink(), 'emit output must be a new directory')
    need(output.parent.is_dir() and not any(path.is_symlink() for path in output.parents),
         'emit output parent must exist without symbolic links')
    need(shutil.disk_usage(output.parent).free >= MINIMUM_FREE_BYTES,
         'emit output needs at least 64 MiB free for complete retained records')
    return output


def prepare(builder, root, args, checked_bundle):
    """Bind the already checked bundle and source data; never load a native target."""
    builder.check_platform()
    need(args.operation in OPERATIONS, 'unsupported explicit backend operation')
    need(type(args.module_packet) in (list, tuple), 'module-packet arguments require a bounded sequence')
    if args.operation == 'link':
        need(1 <= len(args.module_packet) <= 64, 'link requires one to 64 source module packets')
    else:
        need(not args.module_packet, 'this operation accepts no module-packet arguments')
    bound = []

    def read(path, expected=None, *, limit=1 << 20):
        path = builder.absolute(path)
        before = builder.identity(path)
        need(0 < before[6] <= limit, 'input exceeds this operation fixed file bound')
        raw = path.read_bytes()
        need(builder.identity(path) == before and len(raw) == before[6], 'complete emitter input changed during read')
        need(expected is None or builder.pin(raw) == expected, 'complete emitter input pin differs')
        value = builder.BoundInput(path, raw, before)
        bound.append(value)
        return value

    profile_file = read(root / builder.PROFILE_PATH)
    need(sha256(profile_file.raw).hexdigest() == builder.PROFILE_SHA256, 'fixed build profile changed')
    profile = builder.unique_json(profile_file.raw)
    inputs = {row['path']: read(root / row['path'], {key: row[key] for key in ('bytes', 'sha256')})
              for row in profile['inputs']}
    implementation = read(root / 'tools/emit_hia_core_private_backend.py')
    read(root / 'tools/build_hia_core_private_backend.py', checked_bundle['builder'])
    read(root / 'tools/check_hia_core_private_backend_bundle.py',
         {'bytes': CHECKER_BYTES, 'sha256': CHECKER_SHA256})
    bundle = builder.absolute(args.bundle)
    manifest_file = read(bundle / 'manifest.json', checked_bundle['manifest'])
    manifest = builder.unique_json(manifest_file.raw)
    bundle_files = {relative: read(bundle / relative, {key: row[key] for key in ('bytes', 'sha256')})
                    for relative, row in manifest['files'].items()}
    label, child_profile, input_limit = OPERATIONS[args.operation]
    entry = manifest['entries'][label]
    target = bundle_files[entry['image']]
    compiler_link = bundle_files[entry['link_input']].raw
    compiler_packets = tuple(bundle_files[path].raw for path in entry['source_packets'])
    source = read(args.input, limit=input_limit)
    modules, remaining_module_bytes = [], 8 << 20
    for path in args.module_packet:
        need(remaining_module_bytes > 0, 'link source packets exceed the existing eight MiB aggregate bound')
        # _link_inputs already imposes this aggregate bound. Check the remaining
        # allowance from file metadata before opening the next payload.
        module = read(path, limit=min(1 << 20, remaining_module_bytes))
        remaining_module_bytes -= len(module.raw)
        modules.append(module)
    modules = tuple(modules)
    with builder.dependencies(inputs) as deps:
        # The pinned bundle is a representation precondition. The explicit
        # assemble/object/link request supplies the operation, never pointers.
        deps.image.decode_private_image(target.raw, compiler_link, compiler_packets,
            expected_sha256=builder.pin(target.raw)['sha256'],
            expected_link_sha256=builder.pin(compiler_link)['sha256'])
        if args.operation == 'assemble':
            need(not modules and source.raw.startswith(b'hia-asm.v1 '),
                 'assemble requires HIA assembly text and no module-packet arguments')
        elif args.operation == 'object':
            need(not modules, 'object input already contains its complete source packet')
            deps.packet.decode_packet(source.raw)
        else:
            need(1 <= len(modules) <= 64, 'link requires one source module packet for each object')
            # These two data functions belong to the exact pinned image reader.
            # They check complete objects, typed entry/import resolution and
            # bounded placement without emitting or executing a machine image.
            _, entry_name, objects = deps.image._link_inputs(
                source.raw, tuple(module.raw for module in modules), builder.pin(source.raw)['sha256'])
            deps.image._placements(objects, entry_name)
    output = output_path(builder, args.output) if args.output is not None else None
    prepared = types.SimpleNamespace(root=root, operation=args.operation, source=source,
        source_modules=modules, inputs=inputs, bound=bound, profile=profile, target=target,
        compiler_link=compiler_link, compiler_packets=compiler_packets, child_profile=child_profile,
        manifest=manifest_file, implementation=implementation, output=output)
    recheck(prepared)
    return prepared


def recheck(prepared):
    for item in prepared.bound:
        item.recheck()


def preflight_result(builder, prepared):
    return {'schema': 'hepta.hia.private-backend-emit-preflight.v1', 'status': 'INPUTS_CHECKED_DATA_ONLY',
        'operation': prepared.operation, 'input': builder.pin(prepared.source.raw),
        'compiler_image': builder.pin(prepared.target.raw), 'bundle_manifest': builder.pin(prepared.manifest.raw),
        'source_module_packets': len(prepared.source_modules), 'native_targets_executed': 0,
        'new_artifact_execution_authorized': False, 'source_body_to_ISA_refinement_proved': False}


def emit(builder, prepared):
    need(prepared.output is not None, 'an explicit new emit output is required')
    recheck(prepared)
    output = output_path(builder, prepared.output)
    output.mkdir(mode=0o700)
    records = output / 'records'
    records.mkdir(mode=0o700)
    (records / 'artifacts').mkdir(mode=0o700)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.hia.private-backend-emit-result.v1', 'operation': prepared.operation,
        'passed': False, 'input': builder.pin(prepared.source.raw), 'compiler_image': builder.pin(prepared.target.raw),
        'bundle_manifest': builder.pin(prepared.manifest.raw), 'no_retries': True,
        'new_artifact_executed': False, 'new_artifact_execution_authorized': False,
        'source_body_to_ISA_refinement_proved': False, 'whole_tree_release_qualified': False}
    with builder.dependencies(prepared.inputs, native=True) as deps:
        calls = deps.calls
        calls.MAX_NATIVE_CALLS = 1
        calls.OUT, calls.SOURCE_ROOT = records, prepared.root
        calls.owner, calls.cut, calls.packet = deps.owner, deps.cut, deps.packet
        calls.elf, calls.image_reader = deps.elf, deps.image
        calls.PRIVATE_BINDINGS[str(prepared.target.path)] = (prepared.compiler_link, prepared.compiler_packets)
        try:
            calls.json_write(records / 'PREFLIGHT.json', preflight_result(builder, prepared))
            for item in prepared.bound:
                calls.read(item.path, builder.pin(item.raw))
            recheck(prepared)
            # invoke() repeats the full compiler object/link/source/image check
            # immediately before the original owned private-entry child call.
            artifact = calls.invoke('emit-' + prepared.operation, prepared.target.path,
                                    prepared.source.raw, prepared.child_profile)
            raw = calls.read(artifact)
            representation = 'complete native Core output; machine semantics not independently proved'
            if prepared.operation == 'object':
                decoded = deps.elf.decode_private_object(raw, prepared.source.raw)
                calls.json_write(records / 'OUTPUT_OBJECT_DATA.json', asdict(decoded))
                representation = 'HCP1 object checked against complete source module packet'
            elif prepared.operation == 'link':
                decoded = deps.image.decode_private_image(raw, prepared.source.raw,
                    tuple(module.raw for module in prepared.source_modules))
                calls.json_write(records / 'OUTPUT_IMAGE_DATA.json', asdict(decoded))
                representation = 'HIACPAB1 private image checked against complete source/object/link inputs'
            recheck(prepared)
            calls.write(output / 'artifact.bin', raw, readonly=True)
            calls.read(output / 'artifact.bin', builder.pin(raw))
            result.update(passed=True, artifact='artifact.bin', artifact_identity=builder.pin(raw),
                          representation_check=representation)
        except BaseException:
            result['error'] = traceback.format_exc()
        finally:
            stable = True
            try:
                recheck(prepared)
                for path, expected in tuple(calls.SEEN.items()):
                    calls.read(Path(path), expected)
            except BaseException:
                stable = False
                result['postflight_error'] = traceback.format_exc()
            result.update(all_complete_inputs_stable=stable, native_calls_started=len(calls.CASES),
                native_calls_passed=sum(row['passed'] for row in calls.CASES),
                elapsed_ns=time.monotonic_ns() - started)
            result['passed'] = result['passed'] and stable and len(calls.CASES) == 1
            calls.json_write(records / 'INPUTS.private.json', calls.SEEN)
            calls.json_write(records / 'RESULT.json', {**result, 'cases': calls.CASES})
            calls.json_write(output / 'EMIT_RESULT.json', result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--operation', choices=tuple(OPERATIONS), required=True)
    parser.add_argument('--input', type=Path, required=True, help='HIA text, HIACPR01 source packet, or HIACPL01 link packet')
    parser.add_argument('--module-packet', type=Path, action='append', default=[], help='source packet for each link object, in order')
    parser.add_argument('--output', type=Path, help='new output directory for artifact and complete owned process records')
    parser.add_argument('--check-inputs', action='store_true', help='check complete representations as data; execute no target')
    args = parser.parse_args(argv)
    try:
        need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, 'run this command with Python -I -S -B')
        need(args.check_inputs or args.output is not None, '--output is required for native emission')
        root = Path(__file__).absolute().parents[1]
        with checked_consumer(root) as consumer:
            checked = consumer.check_bundle(root, args.bundle)
            # The checker intentionally returns no execution authority. Bind its
            # exact source profile separately for this explicit owned operation.
            checked['builder'] = {'bytes': consumer.BUILDER_BYTES, 'sha256': consumer.BUILDER_SHA256}
            with consumer.checked_builder(root) as builder:
                prepared = prepare(builder, root, args, checked)
                result = preflight_result(builder, prepared) if args.check_inputs else emit(builder, prepared)
        print(json.dumps(result, sort_keys=True), flush=True)
        return 0 if args.check_inputs or result['passed'] else 1
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({'schema': 'hepta.hia.private-backend-emit-error.v1', 'error': str(error)}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
