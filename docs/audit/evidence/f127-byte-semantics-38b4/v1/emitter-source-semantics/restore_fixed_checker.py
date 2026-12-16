"""Restore the existing locked mathematical checker in an exclusive directory."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import time
import urllib.parse

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/workspace/scratch/38b49c2e4241/platform-f127-formal-001/pinned-source')
OUT = ROOT / 'checker-restoration-001'
DESTINATION = Path('/tmp/hia-emitter-lean419-001')


def pin(path):
    data = path.read_bytes()
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def main():
    OUT.mkdir(mode=0o700, exist_ok=False)
    assert not DESTINATION.exists()
    required = 343842845 + 1112172193 + 256 * 1024 * 1024
    free = shutil.disk_usage('/tmp').free
    assert free >= required, (free, required)
    paths = sorted(p for p in SOURCE.rglob('*') if p.is_file())
    before = {p.relative_to(SOURCE).as_posix(): pin(p) for p in paths}
    (OUT / 'SOURCE_BEFORE.json').write_text(json.dumps(before, indent=2, sort_keys=True) + '\n')
    module_path = SOURCE / 'tools/hia_selfhost_process_owner.py'
    spec = importlib.util.spec_from_file_location('fixed_math_owner', module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    env = {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C', 'PYTHONDONTWRITEBYTECODE': '1'}
    for key in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY', 'http_proxy', 'https_proxy', 'all_proxy', 'no_proxy'):
        value = os.environ.get(key)
        if value:
            if key.lower() != 'no_proxy':
                parsed = urllib.parse.urlsplit(value)
                assert not parsed.username and not parsed.password
            env[key] = value
    certificate = Path('/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem')
    assert os.environ.get('SSL_CERT_FILE') == str(certificate)
    certificate_pin = pin(certificate)
    assert certificate_pin['sha256'] == '1cb1a36410848165e3c37309280d5a95e54c0c682f290e076024d84c28662e6c'
    env['SSL_CERT_FILE'] = str(certificate)
    command = [sys.executable, '-I', '-S', '-B', str(SOURCE / 'tools/install_hia_proof_checker.py'),
               '--destination', str(DESTINATION)]
    result = {'schema': 'hepta.audit.fixed-lean-restoration.v1', 'command': command,
              'purpose': 'verification dependency restoration only; no HIA or machine-code target execution',
              'exclusive_destination': str(DESTINATION), 'free_before': free,
              'minimum_space': required, 'started_ns': time.time_ns(),
              'existing_system_proxy_ca': {'path': str(certificate), **certificate_pin},
              'restoration_reason': 'The former temporary Lean directory disappeared during environment replacement. Fresh files and physical identities will be checked; no historical identity is inherited.'}
    try:
        result['owner'] = module.run_owned(command, cwd=SOURCE, env=env,
            stdout_path=OUT / 'stdout.txt', stderr_path=OUT / 'stderr.txt',
            receipt_path=OUT / 'OWNER.json', qualification_seconds=180, cleanup_seconds=3)
        owner = result['owner']
        result['passed'] = (owner.get('status') == 'OWNED_PROCESS_COMPLETED' and
                            owner.get('returncode') == 0 and not owner.get('timed_out') and
                            owner.get('cleanup', {}).get('complete') and
                            owner.get('cleanup', {}).get('observed_echild'))
        if result['passed']:
            result['installation'] = json.loads((DESTINATION / 'installation.json').read_bytes())
    finally:
        after = {p.relative_to(SOURCE).as_posix(): pin(p) for p in paths}
        result['source_unchanged'] = before == after
        result['existing_system_proxy_ca_unchanged'] = pin(certificate) == certificate_pin
        result['finished_ns'] = time.time_ns()
        result['free_after'] = shutil.disk_usage('/tmp').free
        (OUT / 'SOURCE_AFTER.json').write_text(json.dumps(after, indent=2, sort_keys=True) + '\n')
        (OUT / 'RESULT.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'passed': result.get('passed'), 'source_unchanged': result['source_unchanged'],
                      'free_after': result['free_after']}))
    return 0 if result.get('passed') and result['source_unchanged'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
