"""Derive original B0/B1/B2/B3 and observer from four unchanged native seeds.

This is a bounded component construction. All frontend, projection, backend,
packing, self compilation and observer emission calls execute native programs.
It is not the original sixty-phase cold campaign or an installed-package proof.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))
from tools.hia_native_seed_test_support import NativeSeeds
from tools import qualify_hia_selfhost as qualification
from tools.generate_hia_native_observer import reference_image
from tools.hia_selfhost_line_scan import PARENT_HIA_SHA256, parent_program

B3_SHA = 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def build(bootstrap, output):
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    parent_program()
    source = qualification.SOURCE.read_bytes()
    if len(source) != 474960 or sha256(source).hexdigest() != PARENT_HIA_SHA256:
        raise ValueError('complete original selfhost source differs')
    observer_source = (ROOT / 'examples/hia_bootstrap/native_observer_packer.hepta').read_bytes()
    expected_observer = reference_image()
    seeds = NativeSeeds(ROOT, Path(bootstrap), output / 'seeds')
    report = {'schema': 'hepta.hia.line-scan-original-input-construction.v1',
              'passed': False, 'whole_cold_qualified': False, 'source': pin(source),
              'observer_packer_source': pin(observer_source), 'calls': []}
    try:
        b0 = seeds.compile(source, 'v1')
        if not 0 < len(b0) <= 4 << 20:
            raise ValueError('original B0 exceeds the unchanged flat image domain')
        current = output / 'B0.flat'
        current.write_bytes(b0)
        report['B0'] = pin(b0)
        packer = seeds.compile(observer_source, 'v1')
        executable = seeds.invoke(seeds.output / 'hia-seed-filter-pack', b'HIAFLT01' + struct.pack('<Q', len(packer)) + packer)
        packer_path = output / 'native-observer-packer.elf'
        packer_path.write_bytes(executable)
        packer_path.chmod(0o500)
        actual_observer = seeds.invoke(packer_path, b'')
        if actual_observer != expected_observer:
            raise ValueError('complete native-emitted original observer differs')
        observer_path = output / 'native-observer.elf'
        observer_path.write_bytes(actual_observer)
        observer_path.chmod(0o500)
        report['observer'] = pin(actual_observer)
        qualification.NATIVE_OBSERVER = observer_path
        products = []
        for name in ('B1', 'B2', 'B3'):
            current, receipt = qualification.compile_stage(output, name, current, source,
                workspace_fill=0x5a if name == 'B3' else 0, output_extension='.flat')
            products.append(current.read_bytes())
            report['calls'].append(receipt)
        if not products[0] == products[1] == products[2] or sha256(products[-1]).hexdigest() != B3_SHA:
            raise ValueError('actual three-stage original self compilation differs')
        if qualification.SOURCE.read_bytes() != source or (ROOT / 'examples/hia_bootstrap/native_observer_packer.hepta').read_bytes() != observer_source:
            raise ValueError('original native construction inputs changed')
        report.update(B3=pin(products[-1]), B1_B2_B3_complete_bytes_equal=True, passed=True)
    finally:
        seeds.save()
        (output / 'RESULT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bootstrap', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--worker', action='store_true')
    args = parser.parse_args()
    if args.worker:
        result = build(args.bootstrap, args.output)
        print(json.dumps({k: v for k, v in result.items() if k != 'calls'}, sort_keys=True))
        return 0
    from tools.hia_selfhost_process_owner import run_owned
    out = args.output.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    result = run_owned([sys.executable, str(Path(__file__).resolve()), '--worker',
        '--bootstrap', str(args.bootstrap.resolve()), '--output', str(out / 'native')], cwd=ROOT,
        env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'PYTHONPATH': str(ROOT), 'PYTHONDONTWRITEBYTECODE': '1',
             'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TMPDIR': str(out)},
        stdout_path=out / 'stdout.log', stderr_path=out / 'stderr.log', receipt_path=out / 'owner.json',
        qualification_seconds=180, cleanup_seconds=3)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get('status') == 'OWNED_PROCESS_COMPLETED' and result.get('returncode') == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
