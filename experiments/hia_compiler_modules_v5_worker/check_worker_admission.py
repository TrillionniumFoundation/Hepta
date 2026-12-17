"""No-native administrator selection controls for the explicit module worker."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def run(output, r3_archive):
    import zipfile
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    with zipfile.ZipFile(r3_archive) as z:
        for leaf in ('module-manifest.json', 'compiler-manifest.json'):
            name = 'native-build/installation/' + leaf
            (output / ('r3-' + leaf)).write_bytes(z.read(name))
    report = {'schema': 'hepta.audit.module-worker-administrator-controls.v1',
        'status': 'PENDING', 'native_artifact_executions': 0,
        'source_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'calls': [], 'controls': {}}
    def invoke(name, flags, *, success=False, message=None):
        argv = [sys.executable, '-B', '-E', '-s', '-m', 'hepta.hia_agent_worker', *flags]
        result = subprocess.run(argv, cwd=ROOT, env={'PATH': os.defpath},
            stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
        (output / (name + '.stdout')).write_bytes(result.stdout)
        (output / (name + '.stderr')).write_bytes(result.stderr)
        row = {'name': name, 'argv': argv, 'returncode': result.returncode,
            'stdout_sha256': sha256(result.stdout).hexdigest(),
            'stderr_sha256': sha256(result.stderr).hexdigest()}
        report['calls'].append(row)
        if success:
            assert result.returncode == 0, row
            value = json.loads(result.stdout)
            assert set(value) == {'worker_sha256', 'backend_sha256', 'catalog_sha256'}
            report['default_installation'] = value
        else:
            assert result.returncode == 2 and not result.stdout, row
            assert message is None or message.encode() in result.stderr, (row,result.stderr)
        report['controls'][name] = True
    module = output / 'r3-module-manifest.json'
    classic = output / 'r3-compiler-manifest.json'
    module_flags = ['--selfhost-module-profile', 'module-built-classic-object-development-v1']
    pinned = ['--selfhost-compiler-manifest', str(module),
        '--selfhost-compiler-sha256', sha256(module.read_bytes()).hexdigest()]
    try:
        invoke('default_manifest', ['--installation-manifest'], success=True)
        invoke('missing_module_manifest', [*module_flags, '--installation-manifest'],
            message='requires both administrator manifest pins')
        invoke('unknown_module_profile', ['--selfhost-module-profile', 'other'],
            message='invalid choice')
        invoke('module_with_delivery', [*module_flags, *pinned,
            '--selfhost-delivery-profile', 'scalar-shared-v1', '--installation-manifest'],
            message='exclusive with other producer')
        invoke('module_with_native_helpers', [*module_flags, *pinned,
            '--native-helpers-manifest', '/does-not-exist',
            '--expected-native-helpers-sha256', '0' * 64, '--installation-manifest'],
            message='exclusive with other producer')
        invoke('module_manifest_not_implicitly_selected', [*pinned, '--installation-manifest'])
        invoke('classic_manifest_not_module_manifest', [*module_flags,
            '--selfhost-compiler-manifest', str(classic),
            '--selfhost-compiler-sha256', sha256(classic.read_bytes()).hexdigest(),
            '--installation-manifest'], message='invalid explicit module installation manifest')
        invoke('module_pin_mismatch', [*module_flags,
            '--selfhost-compiler-manifest', str(module),
            '--selfhost-compiler-sha256', '0' * 64, '--installation-manifest'],
            message='differs from its operator pin')
        report['status'] = 'ADMINISTRATOR_SELECTION_CONTROLS_PASS'
    except BaseException as exc:
        report.update(status='FAIL', error={'type':type(exc).__name__, 'message':str(exc)})
        raise
    finally:
        (output / 'report.json').write_text(json.dumps(report, sort_keys=True, indent=2)+'\n')
        print(json.dumps({'status':report['status'],'checks':len(report['controls']),
            'native_artifact_executions':0}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--r3-archive', type=Path, required=True)
    args=parser.parse_args()
    run(args.output.resolve(), args.r3_archive.resolve())
