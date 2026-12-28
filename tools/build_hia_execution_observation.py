"""Build the complete HIA execution-observation bundle after matching-source cold admission."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))


def build(output: Path, compiler: Path, cold_report: Path, *,
          source_builder_manifest=None, source_builder_manifest_sha256=None) -> Path:
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('native source-builder manifest and SHA256 must be selected together')
    from hepta.hia_execution_observation_selection import ABI_SOURCE, SCHEMA, UNIT_SCHEMA, checked_abi
    from tools.build_hia_json_preflight import admit_cold_build, current_sources
    from tools.hia_selfhost_contract import PROFILE
    from tools.qualify_hia_selfhost import compile_stage

    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    sources = admit_cold_build(compiler_bytes, cold_bytes)
    abi_raw = (ROOT / ABI_SOURCE).read_bytes()
    abi = checked_abi(abi_raw)
    names = ('execution_observation_pool', *abi['units'])
    inputs = {ABI_SOURCE: abi_raw}
    for name in names:
        relative = 'examples/hia_bootstrap/' + name + '.hepta'
        inputs[relative] = (ROOT / relative).read_bytes()
    for relative, raw in inputs.items():
        if sources.get(relative) != sha256(raw).hexdigest():
            raise ValueError('execution-observation source differs from admitted cold: ' + relative)
    compiler_sha = sha256(compiler_bytes).hexdigest()

    def record(bundle, receipts):
        return {
            'schema': 'hepta.hia.execution-observation-build.v1', 'status': 'NATIVE_CANDIDATE_BUILT',
            'profile': PROFILE, 'source_manifest': sources,
            'cold_report_sha256': sha256(cold_bytes).hexdigest(),
            'compiler_sha256': compiler_sha, 'bundle': bundle,
            'abi_sha256': sha256(abi_raw).hexdigest(), 'units': receipts,
            'expected_unit_count': len(names), 'actual_unit_count': len(receipts),
            'complete_public_functions': 1, 'complete_private_closures': 1, 'complete_shared_helpers': 1,
            'hosted_object_primitive_kinds': 18,
            'ordinary_entry_requires_explicit_selector': True,
            'object_primitives_and_VM_execution_still_hosted': True,
            'native_persistence_or_linking_claimed': False,
            'whole_stack_rewritten_in_hia': False, 'production_activated': False,
        }

    if source_builder_manifest is not None:
        from tools.hia_machine_native_build import build_machine
        return build_machine('execution_observation', output, compiler, cold_report, compiler_bytes, cold_bytes, sources,
                             inputs, names, ABI_SOURCE, record,
                             source_builder_manifest, source_builder_manifest_sha256)
    # Every source and ABI is admitted before this create-only output mutation.
    output.mkdir(mode=0o700)
    receipts, manifests, images = [], {}, []
    manifest_inputs = []
    for name in names:
        folder = output / name
        folder.mkdir(mode=0o700)
        relative = 'examples/hia_bootstrap/' + name + '.hepta'
        image, receipt = compile_stage(folder, name, compiler, inputs[relative])
        image_raw = image.read_bytes()
        manifest = {
            'schema': UNIT_SCHEMA, 'source_sha256': sha256(inputs[relative]).hexdigest(),
            'image_path': image.name, 'image_sha256': sha256(image_raw).hexdigest(),
            'compiler_sha256': compiler_sha,
        }
        manifest_path = folder / 'manifest.json'
        manifest_raw = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
        with manifest_path.open('xb') as stream:
            stream.write(manifest_raw)
        manifest_inputs.append((manifest_path, manifest_raw))
        manifests[name] = name + '/manifest.json'
        receipts.append({'name': name, 'source': relative, 'manifest': manifest,
                         'native_compile_receipt': receipt})
        images.append((image, image_raw))
    if (compiler.read_bytes() != compiler_bytes or cold_report.read_bytes() != cold_bytes
            or current_sources() != sources
            or any((ROOT / relative).read_bytes() != raw for relative, raw in inputs.items())
            or any(path.read_bytes() != raw for path, raw in (*images, *manifest_inputs))):
        raise ValueError('execution-observation complete build inputs or images changed')
    bundle = {
        'schema': SCHEMA, 'abi_sha256': sha256(abi_raw).hexdigest(),
        'compiler_sha256': compiler_sha, 'unit_manifests': manifests,
    }
    manifest_path = output / 'manifest.json'
    with manifest_path.open('xb') as stream:
        stream.write((json.dumps(bundle, sort_keys=True, indent=2) + '\n').encode())
    report = record(bundle, receipts)
    with (output / 'build.json').open('xb') as stream:
        stream.write((json.dumps(report, sort_keys=True, indent=2) + '\n').encode())
    return manifest_path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--compiler', required=True, type=Path)
    parser.add_argument('--cold-report', required=True, type=Path)
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error('native source-builder manifest and SHA256 must be selected together')
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))
