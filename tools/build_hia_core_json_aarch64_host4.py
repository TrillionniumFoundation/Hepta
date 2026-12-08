"""Construct the separately declared AArch64-host four-MiB development filter.

The original B3 compiles the new one-site output-envelope author to an x86
construction image. That native HIA image compiles the A64 frontend and itself;
a separately compiled HIA packer then joins their actual bytes. The original
one-MiB failure remains a failure. No installed or cold-source qualification is
inferred from this construction.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_program_selfhost import AARCH64_TARGET, _Selection, _read
from tools.generate_hia_core_json_cli_aarch64_host4 import MAGIC, template
from tools.hia_aarch64_host_child import IMAGE_BYTES, SOURCE_BYTES, profile_value, execution_profile
from tools.hia_aarch64_host_construction import invoke, checked_output
from tools.qualify_hia_selfhost import compile_stage

AUTHORS = (
    'examples/hia_bootstrap/selfhost_aarch64.hepta',
    'examples/hia_bootstrap/selfhost_aarch64_host4.hepta',
    'examples/hia_bootstrap/core_json_frontend.hepta',
    'examples/hia_bootstrap/core_json_cli_aarch64_host4_packer.hepta',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'tools/hia_selfhost_aarch64_codegen.py',
    'tools/hia_selfhost_aarch64_shared_call.py',
    'tools/generate_hia_selfhost_aarch64.py',
    'tools/generate_hia_selfhost_aarch64_host4.py',
    'tools/generate_hia_core_json_cli_aarch64_host4.py',
    'tools/hia_aarch64_host_child.py',
    'tools/hia_aarch64_host_construction.py',
    'tools/build_hia_core_json_aarch64_host4.py',
)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def save(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)


def inspect_packed(raw, frontend, compiler):
    """Independent complete relation for the new native HIA packer output."""
    prefix, holes, _assembly_oracle = template()
    expected = bytearray(prefix)
    size = len(prefix) + len(frontend) + len(compiler)
    if not (0 < len(frontend) <= IMAGE_BYTES and 0 < len(compiler) <= IMAGE_BYTES
            and len(frontend) % 4 == len(compiler) % 4 == 0 and size <= IMAGE_BYTES):
        raise ValueError('A64 flat images exceed the declared four-MiB host packer bounds')
    struct.pack_into('<Q', expected, 96, size)
    struct.pack_into('<Q', expected, 104, size)
    struct.pack_into('<I', expected, holes['profile'], 0x52800006 | (1 << 5))
    entries = {'frontend': len(prefix), 'compiler': len(prefix) + len(frontend)}
    for label, target in entries.items():
        at = holes[label]
        delta = target - at
        if delta % 4 or not -(1 << 27) <= delta < (1 << 27):
            raise ValueError('A64 BL relocation is outside its instruction range')
        struct.pack_into('<I', expected, at, 0x94000000 | ((delta // 4) & 0x3ffffff))
    expected.extend(frontend)
    expected.extend(compiler)
    if raw != bytes(expected):
        raise ValueError('native HIA packer output differs from its complete byte relation')
    if raw[:16] != b'\x7fELF\x02\x01\x01' + bytes(9):
        raise ValueError('invalid A64 executable ELF identity')
    header = struct.unpack_from('<HHIQQQIHHHHHH', raw, 16)
    if header != (2, 183, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0):
        raise ValueError('invalid A64 executable ELF header')
    load = struct.unpack_from('<IIQQQQQQ', raw, 64)
    stack = struct.unpack_from('<IIQQQQQQ', raw, 120)
    if load != (1, 5, 0, 0x400000, 0x400000, size, size, 4096):
        raise ValueError('invalid RX image segment')
    if stack != (0x6474e551, 6, 0, 0, 0, 0, 0, 16):
        raise ValueError('invalid non-executable stack declaration')
    return {'format': 'ELF64', 'type': 2, 'machine': 183,
            'entrypoint': header[3], 'bytes': len(raw),
            'sha256': sha256(raw).hexdigest(), 'entry_offsets': entries,
            'prefix_bytes': len(prefix), 'prefix_sha256': sha256(raw[:len(prefix)]).hexdigest(),
            'complete_native_packer_byte_relation': True}


def build(output, *, bootstrap, cross_image, cross_manifest, cross_manifest_sha256):
    output.mkdir(mode=0o700)
    began = time.monotonic_ns()
    report = {'schema': 'hepta.hia.aarch64-host4-core-json-development-build.v1',
              'profile': profile_value(), 'execution_profile': execution_profile(), 'passed': False,
              'scope': 'NEW_PROFILE_DEVELOPMENT_CONSTRUCTION_ONLY',
              'construction_host_target': 'x86_64-unknown-linux-gnu',
              'compiler_host_target': AARCH64_TARGET, 'output_target': AARCH64_TARGET,
              'matching_source_cold_qualified': False, 'target_native_execution_observed': False,
              'installed_selection_qualified': False, 'mcp_qualified': False,
              'original_one_mib_host_qualified': False,
              'runtime_python_or_host_codegen_required': False,
              'llvm_assembler_or_linker_used_for_construction': False,
              'automatic_retries': 0, 'native_compile_receipts': {}}
    try:
        # Retain the actual original selection admission as provenance. The new
        # cross image is separately derived and never called the old selection.
        selected = _Selection(cross_manifest, cross_manifest_sha256, target=AARCH64_TARGET)
        bootstrap_snapshot = _read(bootstrap, SOURCE_BYTES)
        cross_snapshot = _read(cross_image, SOURCE_BYTES)
        if sha256(bootstrap_snapshot.raw).hexdigest() != selected.value['bootstrap_compiler_sha256']:
            raise ValueError('B3 differs from the admitted original construction provenance')
        if sha256(cross_snapshot.raw).hexdigest() != selected.value['compiler_sha256']:
            raise ValueError('original A64 cross image differs from its actual selection')
        snapshots = {name: _read(ROOT / name, 8 << 20) for name in AUTHORS}
        report['source_inputs'] = {name: pin(value.raw) for name, value in snapshots.items()}
        report['bootstrap'] = pin(bootstrap_snapshot.raw)
        report['original_cross_image'] = pin(cross_snapshot.raw)
        report['original_cross_manifest_sha256'] = cross_manifest_sha256
        host_author = snapshots['examples/hia_bootstrap/selfhost_aarch64_host4.hepta'].raw
        new_cross, cross_receipt = compile_stage(output, 'a64-host4-cross', bootstrap, host_author)
        report['native_compile_receipts']['a64-host4-cross'] = cross_receipt
        new_cross_raw = _read(new_cross, SOURCE_BYTES).raw
        images = {}
        for label, author in (
                ('a64-host4-frontend', 'examples/hia_bootstrap/core_json_frontend.hepta'),
                ('a64-host4-compiler', 'examples/hia_bootstrap/selfhost_aarch64_host4.hepta')):
            receipt, buffer = invoke(output, label, new_cross, snapshots[author].raw)
            report['native_compile_receipts'][label] = receipt
            raw = checked_output(receipt, buffer, image=new_cross_raw, source=snapshots[author].raw)
            if not raw or len(raw) % 4 or raw.startswith(b'\x7fELF'):
                raise ValueError('native compile did not produce an A64 flat image')
            path = output / (label + '.image.bin')
            save(path, raw)
            images[label] = (path, raw)
        packer, receipt = compile_stage(output, 'a64-host4-packer', bootstrap,
            snapshots['examples/hia_bootstrap/core_json_cli_aarch64_host4_packer.hepta'].raw)
        report['native_compile_receipts']['a64-host4-packer'] = receipt
        packer_raw = _read(packer, SOURCE_BYTES).raw
        frontend, compiler = images['a64-host4-frontend'][1], images['a64-host4-compiler'][1]
        frame = struct.pack('<4Q', MAGIC, len(frontend), len(compiler), 1) + frontend + compiler
        result, packed = invoke(output, 'a64-host4-native-pack', packer, frame, pack=True)
        report['native_pack_receipt'] = result
        raw = checked_output(result, packed, image=packer_raw, source=frame, pack=True)
        inspection = inspect_packed(raw, frontend, compiler)
        report.update(frame=pin(frame), executable=inspection)
        executable = output / 'hia-core-json-aarch64-host4'
        save(executable, raw)
        executable.chmod(0o500)
        selection = {
            'schema': 'hepta.hia.program-selfhost-aarch64-host4-development.v1',
            'profile': profile_value(), 'execution_profile': execution_profile(),
            'compiler_host_target': AARCH64_TARGET, 'target': AARCH64_TARGET,
            'output_profile': 'elf', 'executable_path': executable.name,
            'executable_sha256': sha256(raw).hexdigest(), 'executable_bytes': len(raw),
            'compiler_sha256': sha256(compiler).hexdigest(), 'frontend_sha256': sha256(frontend).hexdigest(),
            'packer_sha256': sha256(packer_raw).hexdigest(),
            'source_sha256': {name: sha256(snapshots[name].raw).hexdigest() for name in AUTHORS},
            'cold_report_sha256': None,
            'construction_cross_image_sha256': sha256(new_cross_raw).hexdigest(),
            'original_cross_manifest_sha256': cross_manifest_sha256,
            'bootstrap_compiler_sha256': sha256(bootstrap_snapshot.raw).hexdigest(),
            'bootstrap_cold_report_sha256': None,
        }
        selected.check()
        if (_read(bootstrap, SOURCE_BYTES) != bootstrap_snapshot
                or _read(cross_image, SOURCE_BYTES) != cross_snapshot
                or any(_read(ROOT / name, 8 << 20) != value for name, value in snapshots.items())
                or any(_read(path, IMAGE_BYTES).raw != value for path, value in images.values())
                or _read(new_cross, SOURCE_BYTES).raw != new_cross_raw
                or _read(packer, SOURCE_BYTES).raw != packer_raw or _read(executable, IMAGE_BYTES).raw != raw):
            raise ValueError('native host4 construction inputs changed')
        manifest = output / 'compiler-manifest-host4-development.json'
        save(manifest, canonical(selection))
        report.update(passed=True, source_inventory_equal=True,
                      compiler_manifest=manifest.name, compiler_manifest_pin=pin(manifest.read_bytes()))
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
    report['elapsed_ns_before_terminal_write'] = time.monotonic_ns() - began
    save(output / 'REPORT.json', canonical(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--bootstrap', type=Path, required=True)
    parser.add_argument('--cross-image', type=Path, required=True)
    parser.add_argument('--cross-manifest', type=Path, required=True)
    parser.add_argument('--cross-manifest-sha256', required=True)
    args = parser.parse_args()
    result = build(args.output.absolute(), bootstrap=args.bootstrap.absolute(),
        cross_image=args.cross_image.absolute(), cross_manifest=args.cross_manifest.absolute(),
        cross_manifest_sha256=args.cross_manifest_sha256)
    print(json.dumps({key: result[key] for key in ('passed', 'executable', 'error') if key in result}))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
