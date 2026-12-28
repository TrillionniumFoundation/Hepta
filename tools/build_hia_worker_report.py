"""Build matching-source HIA worker report/control and native wire companions."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__ in {None, ''}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.build_hia_json_preflight import ROOT, admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage

SOURCES = {'policy': 'examples/hia_bootstrap/worker_report.hepta',
           'wire': 'examples/hia_bootstrap/json_wire.hepta'}
SCHEMAS = {'policy': 'hepta.hia.worker-report-native.v1', 'wire': 'hepta.hia.json-wire-native.v1'}


def _build(output, compiler, *, cold_report=None,
           source_builder_manifest=None, source_builder_manifest_sha256=None):
    compiler_raw = compiler.read_bytes()
    cold_raw = cold_report.read_bytes() if cold_report is not None else None
    sources = admit_cold_build(compiler_raw, cold_raw) if cold_raw is not None else None
    inputs = {name: (ROOT / path).read_bytes() for name, path in SOURCES.items()}
    if sources is not None and any(sources.get(SOURCES[name]) != sha256(raw).hexdigest() for name, raw in inputs.items()):
        raise ValueError('worker report bundle sources are outside current cold closure')

    def build_record(bundle, receipts):
        return {
            'schema': 'hepta.hia.worker-report-build.v1',
            'scope': 'MATCHING_SOURCE_COLD_BUILD' if cold_raw is not None else 'DEVELOPMENT_ONLY_NOT_MATCHING_SOURCE_COLD',
            'source_manifest': sources, 'compiler_sha256': sha256(compiler_raw).hexdigest(),
            'cold_report_sha256': sha256(cold_raw).hexdigest() if cold_raw is not None else None,
            'children': receipts, 'bundle': bundle, 'production_activated': False,
            'request_admission_independently_selected': True, 'unselected_request_admission_is_hosted': True,
            'service_journal_installation_IO_and_runtime_process_owner_remain_foreign': True,
            'whole_worker_native': False,
        }

    if source_builder_manifest is not None:
        if cold_report is None or sources is None:
            raise ValueError('native source builder requires the matching cold report')
        from tools.hia_worker_native_build import build_worker
        return build_worker('worker_report', output, compiler, cold_report,
                            compiler_raw, cold_raw, sources,
                            {SOURCES[k]: value for k, value in inputs.items()},
                            build_record, source_builder_manifest, source_builder_manifest_sha256)
    output.mkdir(mode=0o700)
    bundle = {'schema': 'hepta.hia.worker-report-bundle.v1'}
    receipts = {}
    for name, raw in inputs.items():
        directory = output / name
        directory.mkdir(mode=0o700)
        protocol = 'worker-report' if name == 'policy' else 'json-wire'
        image, receipt = compile_stage(directory, protocol, compiler, raw)
        manifest = {'schema': SCHEMAS[name], 'source_sha256': sha256(raw).hexdigest(),
                    'image_path': image.name, 'image_sha256': sha256(image.read_bytes()).hexdigest(),
                    'compiler_sha256': sha256(compiler_raw).hexdigest()}
        target = directory / 'manifest.json'
        target.write_text(json.dumps(manifest, sort_keys=True, indent=2) + '\n')
        bundle[name + '_manifest'] = name + '/manifest.json'
        bundle[name + '_manifest_sha256'] = sha256(target.read_bytes()).hexdigest()
        receipts[name] = {'manifest': manifest, 'native_compile_receipt': receipt}
    if (compiler.read_bytes() != compiler_raw
            or any((ROOT / SOURCES[name]).read_bytes() != raw for name, raw in inputs.items())
            or (cold_report is not None and (cold_report.read_bytes() != cold_raw or current_sources() != sources))):
        raise ValueError('worker report bundle build inputs changed')
    target = output / 'manifest.json'
    target.write_text(json.dumps(bundle, sort_keys=True, indent=2) + '\n')
    (output / 'build.json').write_text(json.dumps(build_record(bundle, receipts), sort_keys=True, indent=2) + '\n')
    return target


def build(output, compiler, cold_report, *, source_builder_manifest=None,
          source_builder_manifest_sha256=None):
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('source builder manifest and SHA256 must be selected together')
    return _build(Path(output), Path(compiler), cold_report=Path(cold_report),
                  source_builder_manifest=source_builder_manifest,
                  source_builder_manifest_sha256=source_builder_manifest_sha256)


def build_development(output, compiler):
    return _build(Path(output), Path(compiler))


def bind_worker_bundle(output, helpers_bundle, report_bundle):
    """Create an explicit v2 operator pin; never activate the resulting worker."""
    from hepta.hia_native_helpers import ABI, TARGET, MAX_BUNDLE_BYTES, _read, _path
    from hepta.hia_worker_bundle import NativeWorkerBundleBinding, SCHEMA
    helpers = _read(_path(str(Path(helpers_bundle).resolve(strict=True))), MAX_BUNDLE_BYTES)
    report = _read(_path(str(Path(report_bundle).resolve(strict=True))), 8192)
    value = {'schema': SCHEMA, 'target': TARGET, 'abi': ABI,
             'helpers_bundle': str(helpers.path), 'helpers_bundle_sha256': sha256(helpers.raw).hexdigest(),
             'report_bundle': str(report.path), 'report_bundle_sha256': sha256(report.raw).hexdigest()}
    target = Path(output)
    with target.open('xb') as stream:
        stream.write((json.dumps(value, sort_keys=True, indent=2) + '\n').encode())
    target.chmod(0o600)
    captured = _read(_path(str(target.resolve(strict=True))), MAX_BUNDLE_BYTES)
    pin = sha256(captured.raw).hexdigest()
    binding = NativeWorkerBundleBinding(captured, pin)
    binding.check_files()
    return target, pin


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--cold-report', type=Path)
    choice.add_argument('--development', action='store_true')
    parser.add_argument('--helpers-bundle', type=Path,
                        help='wrap the report with this pinned v1 native-request helper bundle')
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error('source builder manifest and SHA256 must be selected together')
    if args.development and args.source_builder_manifest is not None:
        parser.error('development and matching-cold source-builder selection are mutually exclusive')
    manifest = (build_development(args.output, args.compiler) if args.development
                else build(args.output, args.compiler, args.cold_report,
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))
    print(manifest)
    if args.helpers_bundle is not None:
        target, pin = bind_worker_bundle(args.output / 'worker-bundle.json', args.helpers_bundle, manifest)
        print(json.dumps({'worker_bundle': str(target), 'expected_native_helpers_sha256': pin,
                          'production_activated': False}))
