"""Finite current identity VM and original Service recipe controls.

The generated identity artifacts are explicitly finite grammar fixtures. The
normal author must be run against the final actual native source authority.
No native compiler, Worker, installer, or generated ELF executes here.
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
    path = ROOT / 'tests/test_hia_worker_install_identity_service.py'
    raw = path.read_bytes()
    spec = importlib.util.spec_from_file_location('_worker_install_author_controls', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    actual = unittest.TextTestRunner(verbosity=2).run(suite)
    generated = []
    for name, content in sorted(module.ARTIFACTS.items()):
        target = args.output / 'finite-generated' / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        target.write_bytes(content)
        if target.read_bytes() != content:
            raise ValueError('finite authored artifact readback differs')
        generated.append({'path': str(target), 'bytes': len(content), 'sha256': sha256(content).hexdigest()})
    passed = actual.wasSuccessful() and actual.testsRun == 38 and not actual.skipped
    report = {'schema': 'hepta.hia.worker-install-authors-source-controls.v1',
        'status': 'PASS' if passed else 'FAIL', 'tests': actual.testsRun, 'skips': len(actual.skipped),
        'failures': len(actual.failures), 'errors': len(actual.errors),
        'module': {'path': str(path), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()},
        'generated': generated, 'external_author_commands': [], 'native_product_calls': 0,
        'current_cold_compilations': 0, 'vm_calls': module.VM_CALLS,
        'finite_authority_only': True, 'final_native_authority_required': True,
        'installed_worker_qualified': False, 'historical_control_results_inherited': False}
    encoded = (json.dumps(report, sort_keys=True, indent=2) + '\n').encode()
    target = args.output / 'REPORT.json'
    target.write_bytes(encoded)
    print(json.dumps({'status': report['status'], 'tests': report['tests'], 'report': {
        'path': str(target), 'bytes': len(encoded), 'sha256': sha256(encoded).hexdigest()}}), flush=True)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
