"""Exercise the formal Worker CLI operator pin and its actual installed consumer."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import BUILDERS, ORIGINAL, inputs, need, pin, read
from hepta import hia_native_helpers as authority
from hepta.hia_worker_bundle import WIRE_SELECTOR, REPORT_SELECTOR, REQUEST_SELECTOR
from tests.test_hia_worker_report_native import WorkerReportNativeTests
from tools.build_hia_json_preflight import build as build_candidate


def main(work):
    compiler, cold, options = inputs(work)
    root = work / 'operator'
    root.mkdir(mode=0o700)
    entries = {}
    request = build_candidate(root / 'request', compiler, cold, candidate='worker-request', **options)
    need(not read(request.parent / 'native-source-builder/receipt.json')['python_compile_or_manifest_fallback'],
         'request fallback')
    entries[REQUEST_SELECTOR] = request
    for role in BUILDERS:
        if role not in ('json_wire', 'worker_report'):
            entries['HEPTA_HIA_' + role.upper() + '_MANIFEST'] = work / ('selected-' + role) / 'manifest.json'

    def write(path, value):
        with path.open('xb') as stream:
            stream.write(json.dumps(value, sort_keys=True, indent=2).encode() + b'\n')
        return path

    def base(path, items):
        return write(path, {'schema': authority.SCHEMA, 'target': authority.TARGET, 'abi': authority.ABI,
                            'helpers': [{'selector': k, 'manifest_path': str(v), 'manifest_sha256': pin(v)}
                                        for k, v in sorted(items.items())]})

    helpers = base(root / 'helpers.json', entries)
    output = root / 'report'
    cmd = [sys.executable, '-I', '-B', 'tools/build_hia_worker_report.py',
           '--compiler', str(compiler), '--output', str(output), '--helpers-bundle', str(helpers),
           '--source-builder-manifest', str(options['source_builder_manifest']),
           '--source-builder-manifest-sha256', options['source_builder_manifest_sha256']]
    bad = subprocess.run([*cmd, '--development'], capture_output=True, timeout=20)
    need(bad.returncode == 2 and b'mutually exclusive' in bad.stderr and not output.exists(), 'development override')
    ok = subprocess.run([*cmd, '--cold-report', str(cold)], capture_output=True, check=True, timeout=120)
    report, raw = ok.stdout.splitlines()
    value = json.loads(raw)
    manifest, bundle = output / 'manifest.json', output / 'worker-bundle.json'
    need(not ok.stderr and str(manifest).encode() == report and value == {
        'worker_bundle': str(bundle), 'expected_native_helpers_sha256': pin(bundle), 'production_activated': False},
        'operator pin')
    for name, expected in ORIGINAL['worker_report'].items():
        need(pin(output / name) == expected['sha256'], 'worker bundle child')
    with authority.native_helpers_scope(str(bundle), pin(bundle)) as selected:
        need(set(selected.selections) == set(entries) | {REPORT_SELECTOR, WIRE_SELECTOR}
             and len(selected.images) == 12
             and 'HEPTA_HIA_OWNED_LEASE_TRANSITION_MANIFEST' in selected.selections
             and authority.native_helpers_identity() == {
                 'native_helpers_sha256': pin(bundle)}, 'operator selection')
    need(not authority.native_helpers_identity(), 'unexpected retained bundle')
    refused = ['development-override']

    def reject(name, selected, digest):
        try:
            with authority.native_helpers_scope(str(selected), digest):
                raise AssertionError('admitted ' + name)
        except ValueError:
            refused.append(name)
        need(not authority.native_helpers_identity(), 'authorization leaked')

    reject('missing-pin', bundle, None)
    reject('wrong-pin', bundle, '0'*64)
    reject('child-pin', bundle, pin(helpers))
    for name, remove in [('missing-request', REQUEST_SELECTOR), ('missing-ledger', 'HEPTA_HIA_SLOT_LEDGER_MANIFEST')]:
        child = base(root / (name + '-base.json'), {k: v for k, v in entries.items() if k != remove})
        invalid = write(root / (name + '.json'), {**read(bundle), 'helpers_bundle': str(child),
                                                  'helpers_bundle_sha256': pin(child)})
        reject(name, invalid, pin(invalid))
    for name, selector in [('stale-helpers', 'helpers_bundle_sha256'), ('stale-report', 'report_bundle_sha256')]:
        invalid = write(root / (name + '.json'), {**read(bundle), selector: '0'*64})
        reject(name, invalid, pin(invalid))
    os.environ[WIRE_SELECTOR] = str(output / 'wire/manifest.json')
    try:
        reject('mixed-selector', bundle, pin(bundle))
    finally:
        del os.environ[WIRE_SELECTOR]
    method = 'test_installed_wheel_ordinary_entry_and_both_source_resources'
    case = WorkerReportNativeTests(method)
    case.folder, case.worker_bundle, case.worker_pin, case.manifest = root, bundle, pin(bundle), manifest
    getattr(case, method)()
    print(json.dumps({'schema': 'hepta.hia.native-worker-bundle.v1', 'status': 'PASS',
                      'installed_test': case.id(), 'cold_report_sha256': pin(cold),
                      'selections': sorted(set(entries) | {REPORT_SELECTOR, WIRE_SELECTOR}),
                      'helpers_sha256': pin(helpers), 'operator_sha256': pin(bundle),
                      'installed_source_drift_refused': True, 'refusals': refused,
                      'production_activated': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
