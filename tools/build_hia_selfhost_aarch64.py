"""Build an explicitly selected x86-hosted native HIA compiler for A64 output.

The original native bootstrap executes the HIA frontend, A64 encoder and ELF
packer authors. The selected executable owns JSON admission, semantic checking,
machine code and object emission. Python owns this development build and its
receipts. No matching-source cold or installed-delivery qualification is claimed.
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

from hepta.hia_program_selfhost import (AARCH64_SOURCE_FILES, AARCH64_TARGET,
                                        manifest_value)
from tools.generate_hia_core_json_cli import MAGIC, LIMIT
from tools.build_hia_source_build import _check_pack_output
from tools.qualify_hia_selfhost import compile_stage, invoke
from tools.qualify_hia_selfhost_cli import inspect_executable

AUTHOR_FILES = (
    'tools/generate_hia_selfhost_aarch64.py',
    'tools/hia_selfhost_aarch64_codegen.py',
    'tools/hia_selfhost_aarch64_shared_call.py',
    'tools/build_hia_selfhost_aarch64.py',
    'hepta/hia_program_selfhost.py',
)


def build_development(output: Path, bootstrap: Path, *, bootstrap_sha256: str) -> Path:
    bootstrap_raw = bootstrap.read_bytes()
    if (type(bootstrap_sha256) is not str or len(bootstrap_sha256) != 64
            or sha256(bootstrap_raw).hexdigest() != bootstrap_sha256):
        raise ValueError('bootstrap bytes differ from the explicit development input pin')
    captured = {name: (ROOT / name).read_bytes()
                for name in (*AARCH64_SOURCE_FILES, *AUTHOR_FILES)}
    output.mkdir(mode=0o700)
    images, receipts = {}, {}
    for label, name in (
            ('a64-compiler', 'examples/hia_bootstrap/selfhost_aarch64.hepta'),
            ('core-frontend', 'examples/hia_bootstrap/core_json_frontend.hepta'),
            ('elf-packer', 'examples/hia_bootstrap/core_json_cli_packer.hepta')):
        images[label], receipts[label] = compile_stage(output, label, bootstrap, captured[name])
    compiler_raw = images['a64-compiler'].read_bytes()
    frontend_raw = images['core-frontend'].read_bytes()
    packer_raw = images['elf-packer'].read_bytes()
    frame = struct.pack('<4Q', MAGIC, len(frontend_raw), len(compiler_raw), 1)
    frame += frontend_raw + compiler_raw
    if len(frame) > LIMIT:
        raise ValueError('current compiler images exceed the unchanged packer capacity')
    result, packed = invoke(output, 'native-A64-pack', images['elf-packer'], frame)
    executable_raw = _check_pack_output(result, packed, artifact=packer_raw,
                                        source=frame, capacity=LIMIT)
    inspection = inspect_executable(executable_raw)
    executable = output / 'hia-core-json-aarch64'
    with executable.open('xb') as stream:
        stream.write(executable_raw)
    executable.chmod(0o500)
    selection = manifest_value(executable, target=AARCH64_TARGET,
        compiler_sha256=sha256(compiler_raw).hexdigest(),
        frontend_sha256=sha256(frontend_raw).hexdigest(),
        packer_sha256=sha256(packer_raw).hexdigest(),
        source_sha256={name: sha256(captured[name]).hexdigest() for name in AARCH64_SOURCE_FILES},
        cold_report_sha256=None, bootstrap_compiler_sha256=bootstrap_sha256,
        bootstrap_cold_report_sha256=None)
    if (bootstrap.read_bytes() != bootstrap_raw
            or any((ROOT / name).read_bytes() != raw for name, raw in captured.items())
            or images['a64-compiler'].read_bytes() != compiler_raw
            or images['core-frontend'].read_bytes() != frontend_raw
            or images['elf-packer'].read_bytes() != packer_raw
            or executable.read_bytes() != executable_raw):
        raise ValueError('development compiler inputs changed during actual native construction')
    manifest = output / 'compiler-manifest.json'
    manifest.write_text(json.dumps(selection, sort_keys=True, indent=2) + '\n')
    report = {'schema': 'hepta.hia.selfhost-aarch64-development-build.v1',
        'status': 'NATIVE_AARCH64_OUTPUT_COMPILER_BUILT',
        'scope': 'DEVELOPMENT_ONLY_NOT_MATCHING_SOURCE_COLD',
        'compiler_host_target': 'x86_64-unknown-linux-gnu', 'output_target': AARCH64_TARGET,
        'bootstrap_sha256': bootstrap_sha256, 'bootstrap_cold_report_sha256': None,
        'new_compiler_cold_report_sha256': None,
        'captured_sources': {name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
                             for name, raw in captured.items()},
        'native_compile_receipts': receipts, 'native_pack_receipt': result,
        'frame_sha256': sha256(frame).hexdigest(), 'executable': inspection,
        'executable_sha256': sha256(executable_raw).hexdigest(),
        'manifest_sha256': sha256(manifest.read_bytes()).hexdigest(),
        'runtime_python_machine_emitter_required': False,
        'llvm_assembler_or_linker_used': False, 'hosted_cli_and_publication': True,
        'native_only_delivery_qualified': False, 'production_activated': False}
    (output / 'build.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bootstrap-compiler', type=Path, required=True)
    parser.add_argument('--bootstrap-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(build_development(args.output.resolve(), args.bootstrap_compiler.resolve(),
                            bootstrap_sha256=args.bootstrap_sha256))


if __name__ == '__main__':
    main()
