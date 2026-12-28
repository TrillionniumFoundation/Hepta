"""Build an explicit syscall-only workspace JSON linker with a cold compiler."""
from pathlib import Path
from hashlib import sha256
import argparse, json, struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.generate_hia_core_workspace_json_cli import MAGIC
from tools.build_hia_json_preflight import (admit_cold_build, current_sources,
                                           build as build_kernel)
from tools.qualify_hia_selfhost import compile_stage, invoke
from tools.qualify_hia_selfhost_cli import inspect_executable
from tools.hia_selfhost_contract import CONTRACT_PATH, PROFILE, validate_contract

PACKER_SOURCE = ROOT / 'examples/hia_bootstrap/core_workspace_json_packer.hepta'


def build(output, compiler, cold_report, *, source_builder_manifest=None,
          source_builder_manifest_sha256=None):
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('native source-builder manifest and SHA256 must be selected together')
    inputs = {p: p.read_bytes() for p in [compiler, cold_report, PACKER_SOURCE,
        ROOT / 'examples/hia_bootstrap/core_workspace_json.hepta']}
    qualification = json.loads(inputs[cold_report])
    if type(qualification) is not dict or qualification.get('status') != 'COLD_SELFHOST_REPLAY_PASS':
        raise ValueError('a completed matching native cold qualification is required')
    contract = validate_contract()
    expected_sources = {**contract['source_identity']['files'],
                        CONTRACT_PATH: sha256((ROOT / CONTRACT_PATH).read_bytes()).hexdigest()}
    if qualification.get('profile') != PROFILE or qualification.get('source_manifest') != expected_sources:
        raise ValueError('cold qualification source identity does not match current source')
    admitted_sources = admit_cold_build(inputs[compiler], inputs[cold_report])
    if any(admitted_sources.get(p.relative_to(ROOT).as_posix()) != sha256(raw).hexdigest()
           for p, raw in inputs.items() if p not in (compiler, cold_report)):
        raise ValueError('native workspace JSON source differs from admitted cold source')

    def record(inspection, packed, executable, application, compiled):
        return {
            'schema': 'hepta.hia.core-workspace-json-cli-build.v1', 'status': 'NATIVE_WORKSPACE_JSON_LINKER_BUILT',
            'executable': inspection, 'executable_sha256': sha256(executable).hexdigest(),
            'input_sha256': {str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else p.name: sha256(raw).hexdigest() for p, raw in inputs.items()},
            'kernel_image_sha256': sha256(application).hexdigest(), 'native_packer_compile_receipt': compiled,
            'native_pack_receipt': packed, 'runtime_foreign_JSON_decoder_or_second_executable_required': False,
            'native_general_Core_verifier': False, 'output_requires_general_Core_verification': True,
            'host_build_and_custody_driver': True, 'whole_native_delivery_qualified': False,
            'production_activated': False}

    if source_builder_manifest is not None:
        from tools.hia_filter_native_build import build_filter
        return build_filter('core-workspace-json', output, compiler, cold_report, inputs, admitted_sources,
                            source_builder_manifest, source_builder_manifest_sha256, record)
    output.mkdir(mode=0o700)
    manifest = build_kernel(output / 'kernel', compiler, cold_report, candidate='core-workspace-json')
    manifest_raw = manifest.read_bytes()
    metadata = json.loads(manifest_raw); image = manifest.parent / metadata['image_path']
    application = image.read_bytes()
    if sha256(application).hexdigest() != metadata['image_sha256']:
        raise ValueError('native workspace JSON kernel image identity changed')
    packer, receipt = compile_stage(output, 'workspace-json-packer', compiler, inputs[PACKER_SOURCE])
    packer_raw = packer.read_bytes()
    frame = struct.pack('<QQ', MAGIC, len(application)) + application
    actual, packed = invoke(output, 'workspace-json-pack', packer, frame)
    size = actual['core_u32']
    if not 0 < size <= 1 << 20:
        raise ValueError('native workspace JSON packer refused image frame')
    executable = packed[:size]; inspection = inspect_executable(executable)
    if (any(p.read_bytes() != raw for p, raw in inputs.items()) or image.read_bytes() != application
            or packer.read_bytes() != packer_raw or manifest.read_bytes() != manifest_raw
            or current_sources() != admitted_sources):
        raise ValueError('native workspace JSON build inputs changed')
    path = output / 'hia-workspace-json'; path.write_bytes(executable); path.chmod(0o700)
    (output / 'build.json').write_text(json.dumps(record(inspection, actual, executable, application, receipt), indent=2, sort_keys=True) + '\n')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--cold-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error('native source-builder manifest and SHA256 must be selected together')
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))


if __name__ == '__main__':
    main()
