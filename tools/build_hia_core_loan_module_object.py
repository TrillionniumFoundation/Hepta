"""Build the explicit HCL1 object producer from a matching full-source cold run.

This builder is independent of the old output profiles. It never admits a new
source against an older cold manifest, emits with Python, or activates a service.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE_RELATIVE = 'examples/hia_bootstrap/core_loan_module_object.hepta'
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))


def build(output: Path, compiler: Path, cold_report: Path, *,
          source_builder_manifest=None, source_builder_manifest_sha256=None) -> Path:
    from tools.build_hia_json_preflight import admit_cold_build, current_sources
    from tools.qualify_hia_selfhost import compile_stage
    from hepta.hia_core_loan_module_object_native import PROFILE, SCHEMA

    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('Core loan object requires the native source-builder manifest and SHA256 together')
    if source_builder_manifest is not None:
        from tools.hia_core_loan_module_native_build import LoanBuild
        native = LoanBuild(compiler, cold_report, source_builder_manifest, source_builder_manifest_sha256)
        return native.build(output, 'core-loan-module-object', SOURCE_RELATIVE, SCHEMA, PROFILE)

    compiler_raw = compiler.read_bytes()
    cold_raw = cold_report.read_bytes()
    sources = admit_cold_build(compiler_raw, cold_raw)
    if SOURCE_RELATIVE not in sources:
        raise ValueError('Core loan object source is absent from the matching cold contract')
    source_path = ROOT / SOURCE_RELATIVE
    source_raw = source_path.read_bytes()
    if sha256(source_raw).hexdigest() != sources[SOURCE_RELATIVE]:
        raise ValueError('Core loan object source changed after cold admission')
    output.mkdir(mode=0o700)
    image_path, receipt = compile_stage(output, 'core-loan-module-object', compiler, source_raw)
    image_raw = image_path.read_bytes()
    if (compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold_raw
            or source_path.read_bytes() != source_raw or current_sources() != sources
            or image_path.read_bytes() != image_raw):
        raise ValueError('Core loan object build inputs changed')
    manifest = {'schema': SCHEMA, 'source_sha256': sha256(source_raw).hexdigest(),
                'image_path': image_path.name, 'image_sha256': sha256(image_raw).hexdigest(),
                'compiler_sha256': sha256(compiler_raw).hexdigest()}
    path = output / 'manifest.json'
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    (output / 'build.json').write_text(json.dumps({
        'schema': 'hepta.hia.core-loan-module-object-build.v1',
        'status': 'NATIVE_CANDIDATE_BUILT', 'profile': PROFILE,
        'source_manifest': sources, 'manifest': manifest,
        'cold_report_sha256': sha256(cold_raw).hexdigest(),
        'native_compile_receipt': receipt, 'production_activated': False,
        'all_input_equivalence_proved': False, 'compiler_limits_changed': False,
        'host_codegen_used': False,
    }, indent=2, sort_keys=True) + '\n')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--cold-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-builder-manifest', type=Path, help='select the native v3 build')
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))


if __name__ == '__main__':
    main()
