from pathlib import Path
import hashlib
import json
import os
import time
import urllib.request

BASE = Path(__file__).resolve().parent
OUTPUT = Path('/tmp/hia-aa912-plan-data-coalescing-38b4-v1/original.zip')
EXPECTED = {'bytes': 307922874,
            'sha256': 'edbe89b65492ff567a65cc7a0f691418ecf2bff62c39f13643a7c60f4d20b31c',
            'git_blob': '8c07fc4841a19389df3fea55576a872384e96e98'}
started = time.monotonic_ns()
result = {'original_run': 49483320956, 'original_artifact': 16853137678,
          'native_executed': False, 'purpose': 'Recover original plan data after executor reset',
          'expected': EXPECTED}
try:
    reference = json.loads((BASE / 'DOWNLOAD_PRIVATE_REFERENCE.json').read_bytes())
    assert reference['artifact_id'] == 16853137678
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(reference['file_uri']['download_url'], timeout=45) as response, OUTPUT.open('xb') as target:
        size = 0
        while block := response.read(1 << 20):
            size += len(block)
            assert size <= EXPECTED['bytes']
            target.write(block)
        target.flush()
        os.fsync(target.fileno())
    actual_size = OUTPUT.stat().st_size
    full = hashlib.sha256()
    git = hashlib.sha1(b'blob ' + str(actual_size).encode() + b'\0')
    with OUTPUT.open('rb') as source:
        while block := source.read(1 << 20):
            full.update(block)
            git.update(block)
    actual = {'bytes': actual_size, 'sha256': full.hexdigest(), 'git_blob': git.hexdigest()}
    assert actual == EXPECTED
    OUTPUT.chmod(0o400)
    result.update(status='ORIGINAL_BYTES_RECOVERED', actual=actual)
except BaseException as error:
    result.update(status='RECOVERY_FAILED', error_type=type(error).__name__,
                  http_status=getattr(error, 'code', None))
finally:
    result['elapsed_ns'] = time.monotonic_ns() - started
    (BASE / 'ORIGINAL_RECOVERY.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps(result, sort_keys=True))
if result['status'] != 'ORIGINAL_BYTES_RECOVERED':
    raise SystemExit(1)
