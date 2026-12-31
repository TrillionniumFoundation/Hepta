"""Exercise actual Typed coordinator source and real transport boundaries in one finite owner.

Three fixed native transport fixtures execute; no HIA compiler or constructed product executes here.
Native transport fixtures are isolated from actual constructor source parsing.
"""
import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

MODULES = (('test_hia_current_worker_typed.py', 22),)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if (args.baseline_root.resolve(strict=True) != args.baseline_root
            or args.output.parent.resolve(strict=True) != args.output.parent
            or os.path.lexists(args.output)):
        raise ValueError('canonical original source and fresh finite output required')
    args.output.mkdir(mode=0o700)
    results, failures = [], []
    for index, (filename, count) in enumerate(MODULES):
        path = ROOT / 'tests' / filename
        raw = path.read_bytes()
        spec = importlib.util.spec_from_file_location(f'_service_source_tests_{index}', path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        actual = unittest.TextTestRunner(verbosity=2).run(suite)
        item = {'path': str(path), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                'expected_tests': count, 'tests': actual.testsRun, 'skips': len(actual.skipped),
                'failures': len(actual.failures), 'errors': len(actual.errors)}
        results.append(item)
        if not actual.wasSuccessful() or actual.testsRun != count or actual.skipped:
            failures.append(filename)
    generated = []
    generation = None
    if not failures:
        from tools import generate_hia_current_worker_typed_manifest as author
        raw, generation = author.generated(ROOT)
        target = args.output / 'current_worker_typed_manifest.hepta'
        with target.open('xb') as stream:
            stream.write(raw); os.fchmod(stream.fileno(), 0o400)
        if target.read_bytes() != raw:
            raise ValueError('complete native manifest author writeback differs')
        generated.append({'path': str(target), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()})
    report = {'schema': 'hepta.hia.current-worker-typed-source-controls.v1',
        'status': 'FAIL' if failures else 'PASS', 'tests': sum(x['tests'] for x in results),
        'skips': sum(x['skips'] for x in results), 'modules': results, 'failed_modules': failures,
        'generated': generated, 'generation': generation, 'external_author_commands': [], 'native_product_calls': 0, 'native_transport_fixture_calls': 3,
        'current_cold_compilations': 0, 'installed_worker_qualified': False,
        'historical_control_results_inherited': False}
    encoded = (json.dumps(report, sort_keys=True, indent=2) + '\n').encode()
    path = args.output / 'REPORT.json'
    path.write_bytes(encoded)
    print(json.dumps({'status': report['status'], 'tests': report['tests'], 'report': {
        'path': str(path), 'bytes': len(encoded), 'sha256': sha256(encoded).hexdigest()}}), flush=True)
    return 1 if failures else 0

if __name__ == '__main__':
    raise SystemExit(main())
