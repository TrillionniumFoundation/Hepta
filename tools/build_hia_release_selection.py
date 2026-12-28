"""Build explicit source-bound native release selection from a qualified compiler.

This build/custody driver remains hosted. Its produced ELF has no interpreter,
libc, child executable or hosted state/verification decision at runtime.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.generate_hia_release_selection import MAGIC
from tools.qualify_hia_selfhost import compile_stage, invoke
from tools.qualify_hia_selfhost_cli import inspect_executable

SOURCES = (
    'examples/hia_bootstrap/release_install_policy.hepta',
    'examples/hia_bootstrap/sha256_stream.hepta',
    'examples/hia_bootstrap/release_selection_policy.hepta',
    'examples/hia_bootstrap/release_selection_packer.hepta',
    'tools/generate_hia_release_install.py',
    'tools/hia_release_install_syscalls.S',
    'tools/generate_hia_release_selection.py',
    'tools/hia_release_selection_syscalls.S',
    'tools/build_hia_release_selection.py',
)


def build(output: Path, compiler: Path, cold_report: Path, *,
          source_builder_manifest=None, source_builder_manifest_sha256=None):
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('native source-builder manifest and SHA256 must be selected together')
    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    source_bytes = {name: (ROOT/name).read_bytes() for name in SOURCES}
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    if any(admitted.get(name) != sha256(raw).hexdigest() for name, raw in source_bytes.items()):
        raise ValueError('release selection source missing from matching cold contract')
    packing = None
    if source_builder_manifest is not None:
        from tools.build_hia_cli_native import _native_selection
        from tools.hia_release_native_pack import ReleasePack
        selection = _native_selection(source_builder_manifest, source_builder_manifest_sha256,
                                      compiler_bytes, cold_bytes, admitted)
        packing = ReleasePack('selection', selection, admitted)
    output.mkdir(mode=0o700)
    images, receipts = {}, {}
    if packing is None:
        for label, name in zip(('policy', 'sha256', 'selection', 'packer'), SOURCES[:4]):
            image, receipts[label] = compile_stage(output, label, compiler, source_bytes[name])
            images[label] = image, image.read_bytes()
    else:
        parts, receipts = packing.selection_images(output, [source_bytes[name] for name in SOURCES[:4]])
        for label, data in parts.items():
            image = output / (label + '.image.bin')
            with image.open('xb') as stream:
                stream.write(data)
            images[label] = image, data
    payloads = [images[key][1] for key in ('policy', 'sha256', 'selection')]
    if packing is None:
        frame = struct.pack('<4Q', MAGIC, *map(len, payloads)) + b''.join(payloads)
        result, packed = invoke(output, 'selection-pack', images['packer'][0], frame)
        size = result.get('core_u32')
        if result.get('status') != 'returned' or type(size) is not int or not 0 < size <= len(packed):
            raise ValueError('native HIA selection packer refused image frame')
        raw = packed[:size]
    else:
        result, raw = packing.pack(output, source_bytes[SOURCES[3]], payloads)
    inspection = inspect_executable(raw)
    if (compiler.read_bytes() != compiler_bytes or cold_report.read_bytes() != cold_bytes
            or any((ROOT/name).read_bytes() != data for name, data in source_bytes.items())
            or any(path.read_bytes() != data for path, data in images.values())
            or current_sources() != admitted):
        raise ValueError('release selection inputs changed before publication')
    if packing is not None:
        packing.check()
    executable = output/'hia-select'
    with executable.open('xb') as stream:
        stream.write(raw)
    executable.chmod(0o700)
    report = {
        'schema': ('hepta.hia.release-selection-build.v1' if packing is None
                   else 'hepta.hia.release-selection-build.v2'),
        **({'bootstrap_compile_transport': 'sealed-native-source-cli',
            'source_builder_manifest_sha256': source_builder_manifest_sha256,
            'source_builder_image_sha256': result['source_builder_image_sha256'],
            'python_compiler_children_started': 0, 'host_pack_child_retained': False}
           if packing is not None else {}),
        'status': 'NATIVE_RELEASE_SELECTION_BUILT',
        'source_manifest': admitted,
        'source_sha256': {name: sha256(data).hexdigest() for name, data in source_bytes.items()},
        'compiler_sha256': sha256(compiler_bytes).hexdigest(),
        'cold_report_sha256': sha256(cold_bytes).hexdigest(),
        'image_sha256': {name: sha256(data).hexdigest() for name, (_, data) in images.items()},
        'executable_path': executable.name, 'executable_sha256': sha256(raw).hexdigest(),
        'executable': inspection, 'compile_receipts': receipts, 'pack_receipt': result,
        'runtime_python_or_libc_or_child_required': False,
        'host_build_and_code_custody': True,
        'actual_installer_policy_and_verifier_reused': True,
        'operator_expected_sequence_and_current_required': True,
        'kernel_flock_serialization': True,
        'atomic_selection_and_fsync_readback': True,
        'old_release_bytes_overwritten': False,
        'live_service_migration_or_default_cli_cutover': False,
        'automatic_stage_cleanup_or_release_retirement': False,
        'complete_native_build_or_release_lifecycle': False,
        'whole_native_delivery_qualified': False,
    }
    with (output/'build.json').open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('compiler', 'cold-report', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error('source-builder manifest and SHA256 must be selected together')
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))


if __name__ == '__main__':
    main()
